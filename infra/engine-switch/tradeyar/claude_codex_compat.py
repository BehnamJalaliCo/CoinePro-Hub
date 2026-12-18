"""TradeYar codex-bridge API answered by Claude (hub-engine, Claude mode; owner 2026-12-18).

In Codex mode the service `codex-bridge` is the real Codex bridge and `claude-bridge` is
legacy_codex_bridge.py (the Claude API relayed to Codex). In Claude mode the two flip:
`claude-bridge` is the original Claude bridge (claude -p, the hub's Claude account) and this
file answers on the `codex-bridge` name, so every app image that calls CODEX_BRIDGE_URL keeps
working, unchanged, on Claude.

The contract is the Codex bridge's (scripts/codex_bridge_server.py in tradeyar/codex-bridge):
    GET  /health, /auth-status
    POST /chat         {prompt, model: fast|balanced|deep, timeout_sec?, session_scope?, session_id?}
                       -> {ok, reply, model, reasoning_effort, session_id, took_ms} (errors: ok false)
    POST /chat/stream  the same as server-sent events: start, text {delta}, done | error
Session ids keep the Codex shape (cx1.<uuid>.<hmac>, 105 chars, bound to the scope); the uuid is
the Claude session. The stream is made from one /chat call (tools stay off, as on /chat).
"""

import asyncio
import hmac
import json
import math
import os
import re
import time
import uuid

from aiohttp import ClientError, ClientSession, ClientTimeout, web

SECRET = os.environ.get("CODEX_BRIDGE_SECRET", "")
UPSTREAM = os.environ.get("CLAUDE_BRIDGE_URL", "http://claude-bridge:8765")
UPSTREAM_SECRET = os.environ.get("CLAUDE_BRIDGE_SECRET", "")
MODELS = {  # Codex profile -> Claude model (the old Claude bridge ran everything on Sonnet)
    "fast": os.environ.get("CLAUDE_FAST_MODEL", "claude-sonnet-5-5"),
    "balanced": os.environ.get("CLAUDE_BALANCED_MODEL", "claude-sonnet-5-5"),
    "deep": os.environ.get("CLAUDE_DEEP_MODEL", "claude-sonnet-5-5"),
}
MAX_PROMPT_LEN = 64 * 1024
MAX_PENDING = 4
ADMIN_SCOPE = re.compile(r"admin:[1-9][0-9]{0,19}")
DEFAULT_TIMEOUT = float(os.environ.get("CODEX_BRIDGE_TIMEOUT_SEC", "180"))
HTTP = web.AppKey("http", ClientSession)
ACTIVE = web.AppKey("active", set)


class BridgeError(Exception):
    pass


def _token(scope: str, sid: str) -> str:
    sig = hmac.digest(SECRET.encode(), f"cx1\0{scope}\0{sid}".encode(), "sha256").hex()
    return f"cx1.{sid}.{sig}"


def _sid_from(scope: str, token: str) -> str:
    try:
        version, sid, _ = token.split(".")
        if version != "cx1" or str(uuid.UUID(sid)) != sid:
            raise ValueError
        if not hmac.compare_digest(token.encode(), _token(scope, sid).encode()):
            raise ValueError
    except ValueError as exc:
        raise BridgeError("invalid_session") from exc
    return sid


def _parse(payload):
    if not isinstance(payload, dict):
        raise BridgeError("invalid_json")
    prompt = payload.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > MAX_PROMPT_LEN:
        raise BridgeError("invalid_prompt")
    scope = payload.get("session_scope", "")
    token = payload.get("session_id")
    if not isinstance(scope, str) or (scope and not ADMIN_SCOPE.fullmatch(scope)):
        raise BridgeError("invalid_session")
    if token is not None and (not scope or not isinstance(token, str) or len(token) != 105):
        raise BridgeError("invalid_session")
    sid = _sid_from(scope, token) if token is not None else None
    profile = payload.get("model", "balanced")
    if not isinstance(profile, str) or profile not in MODELS:
        raise BridgeError("invalid_model")
    timeout = payload.get("timeout_sec", DEFAULT_TIMEOUT)
    if type(timeout) not in (int, float) or not 1 <= timeout <= 600 or not math.isfinite(timeout):
        raise BridgeError("invalid_timeout")
    return prompt, scope, sid, profile, float(timeout)


@web.middleware
async def authenticate(request, handler):
    if request.path != "/health":
        if not SECRET:
            return web.json_response({"ok": False, "error": "bridge_not_configured"}, status=503)
        if not hmac.compare_digest(SECRET.encode(), request.headers.get("X-Bridge-Secret", "").encode()):
            return web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    return await handler(request)


async def _upstream_health(app) -> dict:
    try:
        async with app[HTTP].get(UPSTREAM + "/health", timeout=ClientTimeout(total=5)) as r:
            data = await r.json()
            return data if isinstance(data, dict) else {}
    except (ClientError, TimeoutError, ValueError):
        return {}


async def _status(request) -> dict:
    up = await _upstream_health(request.app)
    ok = bool(SECRET) and bool(up.get("ok"))
    return {"ok": ok, "service": "codex-bridge", "engine": "claude", "model": MODELS["balanced"],
            "credentials_present": bool(up.get("credentials_present") or up.get("ok")),
            "cli_available": bool(up), "configured": bool(SECRET), "auth_method": "claude"}


async def health(request):
    s = await _status(request)
    return web.json_response(s, status=200 if s["ok"] else 503)


async def auth_status(request):
    s = await _status(request)
    return web.json_response({**s, "authenticated": s["ok"]}, status=200 if s["ok"] else 503)


async def _turn(app, prompt, scope, sid, profile, timeout) -> dict:
    """One Claude turn through the Claude bridge. Returns the Codex 'done' or 'error' body."""
    started = time.monotonic()
    new_sid = sid or (str(uuid.uuid4()) if scope else None)
    payload = {"prompt": prompt, "model": MODELS[profile], "timeout_sec": timeout}
    if new_sid:
        payload["session_id"] = new_sid
    headers = {"X-Bridge-Secret": UPSTREAM_SECRET} if UPSTREAM_SECRET else {}
    try:
        async with app[HTTP].post(UPSTREAM + "/chat", json=payload, headers=headers,
                                  timeout=ClientTimeout(total=timeout + 15)) as r:
            data = await r.json(content_type=None)
    except TimeoutError:
        return {"ok": False, "error": "timeout"}
    except (ClientError, ValueError):
        return {"ok": False, "error": "claude_unavailable"}
    if not isinstance(data, dict) or not data.get("ok"):
        err = str((data or {}).get("error") or "claude_request_failed") if isinstance(data, dict) else "claude_request_failed"
        return {"ok": False, "error": "timeout" if err.startswith("timeout") else err[:200]}
    reply = str(data.get("reply") or "")
    if not reply.strip():
        return {"ok": False, "error": "empty_reply"}
    return {"ok": True, "reply": reply, "model": MODELS[profile], "reasoning_effort": profile,
            "input_tokens": None, "output_tokens": None,
            "session_id": _token(scope, new_sid) if scope and new_sid else None,
            "took_ms": int((time.monotonic() - started) * 1000)}


async def respond(request, *, stream: bool):
    if not SECRET:
        return web.json_response({"ok": False, "error": "bridge_not_configured"}, status=503)
    try:
        prompt, scope, sid, profile, timeout = _parse(await request.json())
    except (ValueError, UnicodeError):
        return web.json_response({"ok": False, "error": "invalid_json"}, status=400)
    except BridgeError as exc:
        return web.json_response({"ok": False, "error": str(exc)}, status=400)
    active = request.app[ACTIVE]
    job = sid or object()
    if job in active or len(active) >= MAX_PENDING:
        return web.json_response({"ok": False, "error": "bridge_busy"}, status=429)
    active.add(job)
    try:
        if not stream:
            return web.json_response(await _turn(request.app, prompt, scope, sid, profile, timeout))
        response = web.StreamResponse(headers={"Content-Type": "text/event-stream; charset=utf-8",
                                               "Cache-Control": "no-store", "X-Accel-Buffering": "no"})
        await response.prepare(request)

        async def send(event, body):
            await response.write(f"event: {event}\ndata: {json.dumps(body, ensure_ascii=False)}\n\n".encode())

        try:
            await send("start", {"model": MODELS[profile], "reasoning_effort": profile})
            body = await _turn(request.app, prompt, scope, sid, profile, timeout)
            if body.get("ok"):
                await send("text", {"delta": body["reply"]})
                await send("done", body)
            else:
                await send("error", body)
            await response.write_eof()
        except (ConnectionResetError, asyncio.CancelledError):
            pass
        return response
    finally:
        active.discard(job)


async def chat(request):
    return await respond(request, stream=False)


async def chat_stream(request):
    return await respond(request, stream=True)


async def client(app):
    async with ClientSession() as session:
        app[HTTP] = session
        yield


def create_app():
    app = web.Application(middlewares=[authenticate], client_max_size=512 * 1024)
    app[ACTIVE] = set()
    app.cleanup_ctx.append(client)
    app.router.add_get("/health", health)
    app.router.add_get("/auth-status", auth_status)
    app.router.add_post("/chat", chat)
    app.router.add_post("/chat/stream", chat_stream)
    return app


if __name__ == "__main__":
    web.run_app(create_app(), host="0.0.0.0", port=8765, access_log=None, handler_cancellation=True)  # noqa: S104

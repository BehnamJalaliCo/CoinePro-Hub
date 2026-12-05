"""The provider calls, as the worker makes them (contract §32.5).

The worker reads the provider's key from OpenBao (`kv/hq/voice/<provider>`) for this one call,
sends it with the call to egress (channel `gemini-tts`, host generativelanguage.googleapis.com
only) and drops it; the key is never kept, logged, returned or stored by the hub. A speech call's
answer (raw PCM) is encoded to Ogg/Opus here and stored as a file, so what goes back through
Temporal is a file id and the provider's own token counts.
"""

from __future__ import annotations

import asyncio
import base64
import binascii
import hashlib
import logging
import re
import time
from datetime import datetime, timedelta
from typing import Any, Protocol
from zoneinfo import ZoneInfo

import httpx

from hq_api.voice import audio, catalog
from hq_common.openbao import OpenBaoError, SecretNotFound

log = logging.getLogger("hq_api.voice.remote")

TIMEOUT_S = 45.0
CHANNEL = "gemini-tts"
RATE = re.compile(r"rate=(\d{4,6})")
# ⟨2026-11-18⟩ the owner's spare keys, each from its own Google project (a quota is a project's):
# kv/hq/voice/<provider>-more {secrets: [...]}. A refused key hands the call to the next one; a key
# whose quota is spent is left until Google's day turns (midnight, Pacific) — the 11-18 morning ran
# out at 03:20Z and every voice waited (one reel went out silent)
NEXT_KEY_CODES = frozenset({"quota", "rate_limited", "billing_off", "bad_key", "no_model_access"})
# ⟨2026-12-05⟩ Google's per-minute cap (10 a minute per project and model): that key and model rest a
# minute, never the rest of the day; a call that finds every model resting waits for the minute to pass
MINUTE_REST_S = 61.0
MINUTE_WAITS = (31.0, 31.0)
SPENT: dict[str, float] = {}  # a key's sha256 (never the key) -> when it may be asked again
GOOGLE_DAY = ZoneInfo("America/Los_Angeles")
# speech models tried in this order once the asked one is spent (all answered 200 on 12-05)
SPEECH_FALLBACK = (
    "gemini-3.8-flash-lite-tts",
    "gemini-3.1-flash-tts-preview",
    "gemini-2.5-pro-preview-tts",
    "gemini-2.5-flash-preview-tts",
)
FALLBACK_ON = True  # False = the old wait for midnight Pacific


class Egress(Protocol):
    async def call(self, hub: Any, body: dict[str, Any]) -> dict[str, Any]: ...


class EgressVoice:
    """POST /v1/voice/gemini on egress (the worker is on hq-egress-api)."""

    async def call(self, hub: Any, body: dict[str, Any]) -> dict[str, Any]:
        url = hub.settings.support_egress_url.rstrip("/") + "/v1/voice/gemini"
        try:
            async with httpx.AsyncClient(timeout=TIMEOUT_S) as http:
                resp = await http.post(url, json=body)
            out = resp.json()
        except (httpx.HTTPError, ValueError) as exc:
            log.warning("voice egress call failed", extra={"error": type(exc).__name__})
            return {"outcome": "error", "code": "upstream_error", "data": None}
        return (
            out
            if isinstance(out, dict)
            else {"outcome": "error", "code": "upstream_error", "data": None}
        )


OVERRIDE: Egress | None = None  # tests put a fake egress here


def egress() -> Egress:
    return OVERRIDE or EgressVoice()


async def key_of(hub: Any, provider: str) -> str | None:
    """The provider's key for one call; None when it was never given or was removed."""
    path = catalog.load().providers[provider].kv_path
    bao = getattr(hub, "bao", None)
    if not path or bao is None:
        return None
    try:
        data = await bao.read_kv(path)
    except SecretNotFound:
        return None
    except OpenBaoError:
        log.warning("openbao could not be read for a voice call")
        return None
    value = str(data.get("secret") or "").strip()
    return value or None


async def keys_of(hub: Any, provider: str) -> list[str]:
    """The provider's key, then its spares (`<kv_path>-more`), each once; [] when none was given."""
    out: list[str] = []
    main = await key_of(hub, provider)
    if main:
        out.append(main)
    path = catalog.load().providers[provider].kv_path
    bao = getattr(hub, "bao", None)
    if path and bao is not None:
        # ⟨2026-12-01⟩ `-pool`: the owner's further keys (3 given 12-01), beside the 11-18 spares
        for suffix in ("-more", "-pool"):
            try:
                more = (await bao.read_kv(f"{path}{suffix}")).get("secrets") or []
            except SecretNotFound:
                more = []
            except OpenBaoError:
                log.warning(
                    "openbao could not be read for the spare voice keys", extra={"list": suffix}
                )
                more = []
            for k in more if isinstance(more, list) else []:
                k = str(k or "").strip()
                if k and k not in out:
                    out.append(k)
    return out


TURN = [0]  # ⟨2026-12-01⟩ the owner: every key in turn («همشون به نوبت استفاده بشوند»)


def _mark(key: str, model: str = "") -> str:
    """A key's day per model (Google counts a project's quota per model)."""
    return hashlib.sha256(f"{model}|{key}".encode()).hexdigest()


def next_turn(now: float) -> float:
    """When Google's quota day turns after `now`: the next midnight in Pacific time."""
    local = datetime.fromtimestamp(now, GOOGLE_DAY)
    nxt = datetime.combine(local.date() + timedelta(days=1), datetime.min.time(), GOOGLE_DAY)
    return nxt.timestamp()


def _fail(code: str) -> dict[str, Any]:
    return {"outcome": "error", "code": code, "data": None}


def _rate_of(mime: str) -> int:
    m = RATE.search(mime)
    return int(m.group(1)) if m else audio.PCM_RATE


async def run(hub: Any, op: str, args: dict[str, Any]) -> dict[str, Any]:
    """One provider call: {outcome, code, data} (the egress answer, speech already stored); a call
    refused only by Google's per-minute cap waits for its minute (MINUTE_WAITS) and is asked again."""
    out = await _run_once(hub, op, args)
    for wait in MINUTE_WAITS:
        if out.get("code") != "rate_limited":
            break
        log.info(
            "every key at its per-minute cap; asked again after a pause", extra={"wait_s": wait}
        )
        await asyncio.sleep(wait)
        out = await _run_once(hub, op, args)
    return out


async def _run_once(hub: Any, op: str, args: dict[str, Any]) -> dict[str, Any]:
    """One pass over the models and keys."""
    cat = catalog.load()
    provider = str(args.get("provider") or "")
    if provider != "google" or provider not in cat.providers:
        return _fail("op_not_allowed")
    keys = await keys_of(hub, provider)
    if not keys:
        return _fail("no_key")
    now = time.time()
    model0 = str(args.get("model") or "")
    # ⟨2026-12-05⟩ owner: «منتظر ۱۱:۳۰ نباش … وقتی کلید هستش … بزن تمومش کن». Google's speech quota is
    # PER PROJECT PER MODEL (100 requests/day on Tier 1, proven from its 429 body) and the owner's keys
    # share one project: when every key is spent on the asked model, the call goes on with the next
    # speech model (each has its own day quota) instead of waiting for midnight Pacific.
    more = [m for m in SPEECH_FALLBACK if m != model0] if op == "speak" and FALLBACK_ON else []
    models = [model0, *more]
    out: dict[str, Any] = {"outcome": "error", "code": "no_key", "data": None}
    for mi, model in enumerate(models):
        last_model = mi == len(models) - 1
        live = [k for k in keys if SPENT.get(_mark(k, model), 0.0) <= now]
        if not live:
            if not last_model:
                continue  # this model's day is spent on every key: the next model
            live = keys  # all spent everywhere: all are asked (a day may turn early)
        # each call starts at the next key, so the day's requests spread over all of them
        start = TURN[0] % len(live)
        TURN[0] += 1
        live = live[start:] + live[:start]
        moved = False
        for n, key in enumerate(live, 1):
            body: dict[str, Any] = {"channel": CHANNEL, "op": op, "model": model, "key": key}
            if op == "speak":
                body |= {"voice": args.get("voice"), "text": args.get("text")}
            out = await egress().call(hub, body)
            del body
            code = out.get("code")
            if out.get("outcome") == "ok":
                SPENT.pop(_mark(key, model), None)
                if model != model0:
                    log.info("speech made by a fallback model", extra={"model": model})
                break
            if code == "quota":
                SPENT[_mark(key, model)] = next_turn(now)
            elif code == "rate_limited":
                SPENT[_mark(key, model)] = time.time() + MINUTE_REST_S
            if code not in NEXT_KEY_CODES:
                break
            if n == len(live):
                moved = code in ("quota", "rate_limited") and not last_model
                break
            log.info("voice key refused; the next key is asked", extra={"code": code, "key_n": n})
        if out.get("outcome") == "ok" or not moved:
            break
        log.info("every key spent on this speech model; the next model", extra={"model": model})
    del keys
    if out.get("outcome") != "ok":
        return {"outcome": out.get("outcome", "error"), "code": out.get("code"), "data": None}
    if op != "speak":
        return {"outcome": "ok", "code": None, "data": out.get("data")}
    return await _stored(hub, out.get("data") or {}, args)


async def _stored(hub: Any, data: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    try:
        pcm = base64.b64decode(str(data.get("audio_b64") or ""), validate=True)
    except (binascii.Error, ValueError):
        return _fail("no_audio")
    mime = str(data.get("mime") or "")
    if not pcm or _rate_of(mime) != audio.PCM_RATE:
        return _fail("no_audio")  # only 24 kHz 16-bit mono PCM is understood
    rate = float(args.get("rate") or 1.0)
    blob, out_mime, seconds = await audio.encode(pcm, rate)
    holding = await hub.companies.holding()
    ext = "ogg" if out_mime == audio.OGG else "wav"
    name = f"{str(args.get('name') or 'voice')[:100]}.{ext}"
    file_id = await audio.store(hub, holding.id, blob, name=name, mime=out_mime, seconds=seconds)
    usage = data.get("usage") or {}
    return {
        "outcome": "ok",
        "code": None,
        "data": {
            "file_id": str(file_id),
            "mime": out_mime,
            "seconds": round(seconds, 3),
            "text_tokens": int(usage.get("text_tokens") or 0),
            "audio_tokens": int(usage.get("audio_tokens") or 0),
        },
    }

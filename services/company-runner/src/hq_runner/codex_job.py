"""Codex executor for the holding workshop's existing job and outbox protocol."""

from __future__ import annotations

import asyncio
import base64
import functools
import json
import os
import time
from pathlib import Path
from typing import Any
from uuid import UUID

from hq_runner import outbox, tools_bridge, workspace
from hq_runner.hub import HubError
from hq_runner.jobs import JobContext, JobError, JobResult, _timeout
from hq_runner.proc import run_streamed

MODEL = "gpt-6.2-sol"
EFFORTS = ("low", "medium", "high", "xhigh")
BIN = Path("/opt/hq-codex/bin/codex")
AUTH = Path("/var/lib/hq-codex")
PREFIX = "codex:"
CONTINUED = (
    "این کار پیش‌تر در نشست دیگری اجرا شده است. وضعیت را از فایل‌های همین پوشه بخوان "
    "و ادامه بده. خروجی کامل را طبق قرارداد موجود در out/ بگذار و انتشار را به هاب بسپار.\n\n"
)


def home() -> Path:
    return AUTH / Path.home().name


def available() -> bool:
    """A missing or expiring service session must not claim new jobs."""
    try:
        cache = json.loads((home() / "auth.json").read_bytes())
        payload = cache["tokens"]["access_token"].split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        return os.access(BIN, os.X_OK) and int(claims["exp"]) > time.time() + 180
    except (OSError, KeyError, ValueError, IndexError, TypeError):
        return False


def resume_id(value: Any) -> str | None:
    if not isinstance(value, str) or not value.startswith(PREFIX):
        return None
    try:
        return str(UUID(value[len(PREFIX) :]))
    except ValueError:
        return None


def options(cwd: Path, temp: Path, effort: str) -> list[str]:
    protected = {
        str(AUTH): "deny",
        str(Path.home() / ".claude"): "deny",
        str(Path.home() / ".config" / "hq-runner"): "deny",
        str(Path.home() / ".ssh"): "deny",
        str(workspace.root()): "deny",
        str(cwd): "write",
        str(temp): "write",
    }
    filesystem = "{" + ",".join(
        f"{json.dumps(path)}={json.dumps(mode)}" for path, mode in protected.items()
    ) + "}"
    settings = (
        f"model_reasoning_effort={json.dumps(effort)}",
        'approval_policy="never"',
        'default_permissions="hq-media"',
        'permissions.hq-media.extends=":workspace"',
        f"permissions.hq-media.filesystem={filesystem}",
        "permissions.hq-media.network.enabled=true",
        f"shell_environment_policy.exclude={json.dumps([tools_bridge.KEY_ENV, tools_bridge.SOCK_ENV])}",
    )
    return [arg for setting in settings for arg in ("-c", setting)]


async def run_codex(ctx: JobContext) -> JobResult:
    args = ctx.args
    ref = args.get("workspace")
    brief = args.get("brief")
    if not isinstance(ref, str) or not isinstance(brief, str) or not brief.strip():
        raise JobError("اجرای Codex به پوشهٔ کار و شرح کار نیاز دارد.")
    if not available():
        raise JobError("ورود سرویس Codex در دسترس نیست.")
    try:
        cwd = await asyncio.to_thread(workspace.prepare, ref, ctx.cfg_path)
        await outbox.fetch(ctx, cwd, args.get("inputs"))
    except (workspace.WorkspaceError, HubError) as exc:
        raise JobError("آماده‌سازی پوشه یا دریافت فایل‌های ورودی Codex انجام نشد.") from exc

    job = home() / "jobs" / str(UUID(str(ctx.id)))
    job.mkdir(parents=True, mode=0o700, exist_ok=True)
    temp = cwd / ".codex-tmp"
    if temp.is_symlink() or (temp.exists() and not temp.is_dir()):
        raise JobError("مسیر موقت کارگاه Codex معتبر نیست.")
    temp.mkdir(mode=0o700, exist_ok=True)
    resume_raw = args.get("session_id") or args.get("resume")
    resume = resume_id(resume_raw)
    if resume_raw and resume is None:
        brief = CONTINUED + brief
    brief = (
        "اجرای این نوبت با OpenAI Codex است. راهنمای ساخت کیت و قرارداد out/ را رعایت کن. "
        "اگر سفارش خودکار ستاد تحویل را مجاز کرده، خروجی تأییدشدهٔ کیت را در out/ تحویل بده. "
        "زمان‌بندی و انتشار با خود ستاد است. انتشار مستقیم، پیام بیرونی یا تغییر محیط تولید مجاز نیست.\n\n"
        + brief
    )

    env = dict(ctx.env)
    env.update(CODEX_HOME=str(home()), TMPDIR=str(temp))
    for k in ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "HQ_RUNNER_CONFIG", "OPENAI_API_KEY", "CODEX_API_KEY"):
        env.pop(k, None)
    argv = [str(BIN), "exec"]
    if resume:
        argv += ["resume"]
    argv += ["--json", "--ignore-user-config", "--skip-git-repo-check", "-m", MODEL]
    requested_effort = args.get("effort")
    effort = requested_effort if requested_effort in EFFORTS else "xhigh"
    argv += options(cwd, temp, effort)

    bridge = None
    if args.get("tools") == "hub":
        import secrets

        key = secrets.token_urlsafe(24)
        sock = job / "tools.sock"
        spec = next(iter(tools_bridge.mcp_config(sock, key)["mcpServers"].values()))
        env.update(spec["env"])
        base = f"mcp_servers.{tools_bridge.SERVER}"
        # The key is inherited only by the MCP server and is excluded from agent commands.
        argv += [
            "-c", f"{base}.command={json.dumps(spec['command'])}",
            "-c", f"{base}.args={json.dumps(spec['args'])}",
            "-c", f"{base}.env_vars={json.dumps(list(spec['env']))}",
            "-c", f"{base}.tool_timeout_sec=170",
            "-c", f"{base}.startup_timeout_sec=45",
            "-c", f"{base}.required=true",
            # The Hub gateway still authorizes each job-scoped tool and enforces owner seals.
            "-c", f'{base}.default_tools_approval_mode="approve"',
        ]

        async def list_tools() -> dict[str, Any]:
            return await tool_request("GET", "tools")

        async def call_tool(name: str, values: dict[str, Any]) -> dict[str, Any]:
            return await tool_request("POST", "tools/call", {"name": name, "args": values})

        async def tool_request(method: str, path: str, data: Any = None) -> dict[str, Any]:
            try:
                reply = await ctx.hub.request(
                    method, f"/runners/jobs/{ctx.id}/{path}", json=data,
                    job_scoped=True, job_id=ctx.id, read_timeout=170.0,
                )
                body = reply.json()
                return body if isinstance(body, dict) else dict(tools_bridge.UNREACHABLE)
            except HubError:
                return dict(tools_bridge.UNREACHABLE)

        bridge = await tools_bridge.serve(sock, list_tools, call_tool, key)
    if resume:
        argv.append(resume)
    argv.append("-")

    sid = PREFIX + resume if resume else None
    answer = ""
    complete = False
    counters: dict[str, Any] = {}
    error = ""

    def event(kind: str, summary: str, data: dict[str, Any]) -> None:
        ctx.sink.emit("session_event", {
            "type": kind, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "summary_fa": summary, "data": ctx.masker.value(data),
        })

    def on_stdout(line: str) -> None:
        nonlocal sid, complete, counters, answer, error
        try:
            row = json.loads(line)
        except ValueError:
            return
        if not isinstance(row, dict):
            return
        typ = row.get("type")
        if typ == "thread.started":
            thread = resume_id(PREFIX + str(row.get("thread_id", "")))
            if thread:
                sid = PREFIX + thread
            event("state", "نشست Codex آغاز شد.", {"state": "working", "session_id": sid, "model": MODEL, "effort": effort})
        elif typ == "turn.completed":
            complete = True
            counters = row.get("usage") or {}
        elif typ in ("turn.failed", "error"):
            error = ctx.masker.text(str(row.get("error") or row.get("message") or ""))[:400]
        elif typ == "item.completed":
            item = row.get("item") or {}
            if item.get("type") == "agent_message":
                answer = ctx.masker.text(str(item.get("text", "")))[:64000]
                event("message", "پیام Codex", {"role": "assistant", "text": answer})

    try:
        proc = await run_streamed(
            argv, cwd=str(cwd), env=env, limit_s=_timeout(args, 3600, 14400),
            cancel=ctx.cancel, on_stdout=on_stdout, on_stderr=ctx.line_sink("stderr"),
            stdin_data=brief.encode("utf-8"), max_line=8 * 1024 * 1024,
        )
    finally:
        if bridge is not None:
            bridge.close()
            await bridge.wait_closed()
            (job / "tools.sock").unlink(missing_ok=True)

    code = proc.exit_code or (0 if complete else 1)
    output = {"session_id": sid, "result_fa": answer, "executor": "codex", "model": MODEL,
              "effort": effort, "workspace": {"ref": ref, "path": str(cwd)}, "stop_reason": proc.reason}
    if error and code:
        output["error_detail"] = error
    usage = {
        "input_tokens": counters.get("input_tokens", 0), "output_tokens": counters.get("output_tokens", 0),
        "cache_read_tokens": counters.get("cached_input_tokens", 0), "executor": "codex", "model": MODEL,
        "session_id": sid,
    }
    after_post = None
    if code == 0 and not ctx.cancel.is_set():
        files, skipped, marks = await outbox.send(ctx, cwd, ref)
        output.update(files=files, files_skipped=skipped)
        if marks:
            after_post = functools.partial(workspace.mark_sent, ref, marks, "", ctx.cfg_path)
    summary = "نشست Codex روی کارگاه تمام شد." if code == 0 else "اجرای Codex کامل نشد."
    return JobResult(code, summary, usage=usage, output=output, after_post=after_post)

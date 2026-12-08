"""⟨0.4.0⟩ A workshop turn on Antigravity (agy, Gemini 4 Hydrogen): the executor chosen by the
model, agy's argv, its stream-json mapped to the hub's SessionEvents, the hub's tools over MCP,
resume across executors, usage under the agy model, and agy-build (the builder command)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest
from conftest import FAKE_CLAUDE, TESTING, FakeHub, make_route, run
from test_run import drive

from hq_runner import agy_build, agy_job
from hq_runner.config import Config, save
from hq_runner.hub import Hub
from hq_runner.mask import Masker
from hq_runner.runner import Runner

FAKE_AGY = TESTING / "fake_agy.py"
CID = "c5279625-8fda-4363-b907-2136c41372b7"


@pytest.fixture
def agy_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """This server's own agy login (in the runner user's home) and the fake CLI."""
    home = tmp_path / "home"
    login = home / ".gemini" / "antigravity-cli"
    login.mkdir(parents=True)
    (login / "antigravity-oauth-token").write_text("{}")
    (login / "conversations").mkdir()
    (login / "conversations" / "other-company.pb").write_text("secret talk")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("HQ_RUNNER_AGY_BIN", str(FAKE_AGY))
    monkeypatch.setenv("HQ_RUNNER_WORKSPACES", str(tmp_path / "hq-workspace"))
    agy_job._INSTALLED[:] = [0.0, False]
    return home


def test_argv_has_no_print_flag_and_takes_the_brief_on_stdin() -> None:
    argv = agy_build.argv_for("/x/agy", model="gemini-4-hydrogen-xhigh", resume=CID, timeout_s=600)
    assert argv[:5] == ["/x/agy", "--input-format", "stream-json", "--output-format", "stream-json"]
    assert "-p" not in argv and "--print" not in argv
    assert argv[argv.index("--model") + 1] == "gemini-4-hydrogen-xhigh"
    assert argv[argv.index("--conversation") + 1] == CID
    assert argv[argv.index("--print-timeout") + 1] == "600s"
    assert argv[-1] == "--dangerously-skip-permissions"
    assert "--conversation" not in agy_build.argv_for("a", model=None, resume=None, timeout_s=None)
    line = json.loads(agy_build.user_line("- a Markdown list"))
    assert line == {"event": "user", "message": {"role": "user", "content": "- a Markdown list"}}


def test_executor_and_resume_rules() -> None:
    assert agy_job.is_agy("gemini-4-hydrogen-xhigh") and not agy_job.is_agy("claude-opus-5-5")
    assert not agy_job.is_agy(None)
    assert agy_job.conversation_of(f"agy:{CID}") == CID
    assert agy_job.conversation_of("0b0e…claude-session") is None
    assert agy_job.conversation_of("agy:../../x") is None
    assert agy_job.conversation_of(None) is None


REAL = [
    {"event": "init", "conversation_id": CID,
     "init": {"model": "gemini-4-hydrogen-low", "cwd": "/w", "tools": []}},
    {"event": "step_update", "step_update": {"conversation_id": CID, "step_index": 2, "state": "ACTIVE",
     "step_type": "tool", "tool_name": "write_file",
     "tool_info": {"name": "write_file", "parameters": {"Path": "/w/out/hello.txt"}}}},
    {"event": "step_update", "step_update": {"conversation_id": CID, "step_index": 4, "state": "ACTIVE",
     "step_type": "tool", "tool_name": "run_command",
     "tool_info": {"name": "run_command", "parameters": {"CommandLine": "cat hello.txt"}}}},
    {"event": "step_update", "step_update": {"conversation_id": CID, "step_index": 4, "state": "DONE",
     "step_type": "tool", "tool_name": "run_command", "tool_info": {"name": "run_command",
     "parameters": {"CommandLine": "cat hello.txt"}, "output": "hydrogen DB_PASSWORD=hunter2"}}},
    {"event": "step_update", "step_update": {"conversation_id": CID, "step_index": 5, "state": "ACTIVE",
     "step_type": "subagent", "tool_name": "invoke_subagent"}},
    {"event": "step_update", "step_update": {"conversation_id": CID, "step_index": 6, "state": "ACTIVE",
     "step_type": "agent_response", "text_delta": "DO"}},
    {"event": "step_update", "step_update": {"conversation_id": CID, "step_index": 6, "state": "DONE",
     "step_type": "agent_response", "text_delta": "NE\n", "usage": {"input_tokens": 2311,
     "output_tokens": 16, "thinking_tokens": 11, "cache_read_tokens": 8300}}},
    {"event": "result", "result": {"conversation_id": CID, "status": "SUCCESS", "response": "DONE\n",
     "duration_seconds": 4.9, "num_turns": 1, "usage": {"input_tokens": 22832, "output_tokens": 178,
     "thinking_tokens": 82, "cache_read_tokens": 8300, "total_tokens": 23010}}},
]  # fmt: skip


def test_the_stream_becomes_the_hubs_session_events() -> None:
    masker = Masker(literals=["hunter2"])
    text: dict[int, str] = {}
    events = [e for obj in REAL for e in agy_job.session_events(obj, masker, text)]
    types = [e["type"] for e in events]
    assert types == ["state", "file_change", "command", "progress", "progress", "message", "state"]
    assert (
        events[0]["data"]["session_id"] == f"agy:{CID}" and events[0]["data"]["executor"] == "agy"
    )
    assert (
        events[1]["data"]["path"] == "/w/out/hello.txt"
        and events[1]["data"]["tool"] == "write_file"
    )
    assert events[2]["data"] == {"cmd": "cat hello.txt", "tool_use_id": "agy-4"}
    assert events[3]["data"]["tool_use_id"] == "agy-4" and "hunter2" not in json.dumps(events)
    assert events[4]["data"]["tool"] == "invoke_subagent"
    assert events[5]["data"]["text"] == "DONE\n"
    assert events[6]["data"]["state"] == "done" and events[6]["data"]["duration_ms"] == 4900
    meter = agy_job.AgyMeter()
    stream = agy_build.Stream()
    for obj in REAL:
        meter.add(obj)
        stream.add(obj)
    assert meter.total == 2311 + 16 + 11
    u = agy_job.usage_of(stream.result, meter, "gemini-4-hydrogen-low", f"agy:{CID}")
    assert u == {"input_tokens": 22832, "output_tokens": 178, "cache_read_tokens": 8300,
                 "cache_write_tokens": 0, "thinking_tokens": 82, "cost_usd": 0.0,
                 "model": "gemini-4-hydrogen-low", "session_id": f"agy:{CID}", "executor": "agy"}  # fmt: skip
    assert stream.files == ["/w/out/hello.txt"] and stream.response == "DONE\n"
    assert stream.total_tokens == 23010


def test_a_gemini_turn_runs_on_agy_with_the_hubs_tools(
    fake_hub: FakeHub, cfg: Config, cfg_path: Path, tmp_path: Path, agy_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:  # fmt: skip
    record = tmp_path / "agy.json"
    monkeypatch.setenv("FAKE_AGY_RECORD", str(record))
    monkeypatch.setenv("HQ_RUNNER_SANDBOX", "off")
    cfg.claude_bin = str(FAKE_CLAUDE)  # never started for a Gemini turn
    save(cfg, cfg_path)
    fake_hub.tools = [
        {"name": "order_ask", "description": "ask", "input_schema": {"type": "object"}}
    ]
    fake_hub.tool_answer = lambda body: {"outcome": "ok", "class": "A1", "code": None, "ref": None,
                                         "result": {"asked": True}}  # fmt: skip
    brief = '- build it [[cmd:echo hi]] [[write:out/a.txt]] [[tool:order_ask:{"q": 1}]]'
    fake_hub.jobs.append(
        {"id": "ag1", "kind": "claude",
         "args": {"brief": brief, "workspace": "W-000901", "model": "gemini-4-hydrogen-xhigh",
                  "effort": "max", "tools": "hub", "sandbox": "auto", "session_id": f"agy:{CID}",
                  "allowed_tools": ["Bash"]}}
    )  # fmt: skip
    runner = Runner(cfg, make_route(fake_hub), cfg_path=cfg_path, persist_state=False)
    run(drive(runner, lambda: "ag1" in fake_hub.results, within=60))
    got = fake_hub.results["ag1"]
    assert got["exit_code"] == 0, got
    rec = json.loads(record.read_text())
    argv = rec["argv"]
    assert argv[argv.index("--model") + 1] == "gemini-4-hydrogen-xhigh"
    assert argv[argv.index("--conversation") + 1] == CID
    assert rec["brief"] == brief and brief not in argv
    work = tmp_path / "hq-workspace" / "W-000901"
    assert rec["cwd"] == str(work) and (work / "out" / "a.txt").is_file()
    # its own home with this server's login, never the shared ~/.gemini (other turns' talks)
    assert rec["home"] == str(tmp_path / "hq-workspace" / ".hq" / "W-000901" / "home")
    assert rec["login"] is True
    assert not (Path(rec["home"]) / ".gemini" / "antigravity-cli" / "conversations").exists()
    assert list(rec["mcp"]["mcpServers"]) == ["hq"] and "type" not in rec["mcp"]["mcpServers"]["hq"]
    out = got["data"]
    assert out["executor"] == "agy" and out["session_id"] == f"agy:{CID}"
    assert out["tool_calls"] == 1 and "call order_ask -> error=False" in out["result_fa"]
    assert any(p.endswith("out/a.txt") for p in out["files_changed"])
    assert got["usage"]["model"] == "gemini-4-hydrogen-xhigh" and got["usage"]["executor"] == "agy"
    assert got["usage"]["input_tokens"] == 100 and got["usage"]["cost_usd"] == 0.0
    events = [e["data"] for e in fake_hub.events["ag1"] if e["type"] == "session_event"]
    assert [e["data"]["cmd"] for e in events if e["type"] == "command"] == ["echo hi"]
    assert "Hydrogen" in got["summary_fa"]
    # the turn's MCP config (its key) is not left behind
    assert not (Path(rec["home"]) / ".gemini/config/mcp_config.json").exists()


def test_resume_across_executors_starts_afresh_in_the_same_folder(
    fake_hub: FakeHub, cfg: Config, cfg_path: Path, tmp_path: Path, agy_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:  # fmt: skip
    rec_agy, rec_claude = tmp_path / "agy.json", tmp_path / "claude.json"
    monkeypatch.setenv("FAKE_AGY_RECORD", str(rec_agy))
    monkeypatch.setenv("FAKE_CLAUDE_RECORD", str(rec_claude))
    repo = tmp_path / "repo"
    repo.mkdir()
    cfg.claude_bin = str(FAKE_CLAUDE)
    save(cfg, cfg_path)
    # a Claude session's id on an agy turn: no --conversation, the brief says why
    fake_hub.jobs.append({"id": "x1", "kind": "claude", "args": {
        "brief": "go on", "cwd": str(repo), "model": "gemini-4-hydrogen-high", "resume": "sess-claude"}})  # fmt: skip
    # an agy conversation on a Claude turn (back on Claude after a fallback): no --resume
    fake_hub.jobs.append({"id": "x2", "kind": "claude", "args": {
        "brief": "go on", "cwd": str(repo), "model": "claude-opus-5-5", "resume": f"agy:{CID}"}})  # fmt: skip
    runner = Runner(cfg, make_route(fake_hub), cfg_path=cfg_path, persist_state=False)
    run(drive(runner, lambda: {"x1", "x2"} <= set(fake_hub.results), within=60))
    a = json.loads(rec_agy.read_text())
    assert "--conversation" not in a["argv"] and a["brief"].startswith(agy_job.CONTINUED_FA)
    c = json.loads(rec_claude.read_text())
    assert "--resume" not in c["argv"]
    assert fake_hub.results["x1"]["exit_code"] == 0 and fake_hub.results["x2"]["exit_code"] == 0


def test_an_agy_error_fails_the_turn_with_its_reason(
    fake_hub: FakeHub, cfg: Config, cfg_path: Path, tmp_path: Path, agy_home: Path
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    save(cfg, cfg_path)
    fake_hub.jobs.append({"id": "e1", "kind": "claude", "args": {
        "brief": "[[fake:error]]", "cwd": str(repo), "model": "gemini-4-hydrogen-xhigh"}})  # fmt: skip
    runner = Runner(cfg, make_route(fake_hub), cfg_path=cfg_path, persist_state=False)
    run(drive(runner, lambda: "e1" in fake_hub.results, within=60))
    got = fake_hub.results["e1"]
    assert got["exit_code"] == 1 and "model request failed" in got["summary_fa"]
    assert got["data"]["error_detail"] == "model request failed"


def test_the_runner_tells_the_hub_it_can_run_agy(
    agy_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    hub = Hub(make_route(FakeHub()), lambda: None)
    assert hub.headers(False)["X-HQ-Runner-Agy"] == "1"
    monkeypatch.setenv("HQ_RUNNER_AGY", "off")
    agy_job._INSTALLED[:] = [0.0, False]
    assert "X-HQ-Runner-Agy" not in hub.headers(False)
    monkeypatch.delenv("HQ_RUNNER_AGY")
    (agy_home / ".gemini/antigravity-cli/antigravity-oauth-token").unlink()
    agy_job._INSTALLED[:] = [0.0, False]
    assert "X-HQ-Runner-Agy" not in hub.headers(False)


def test_agy_build_runs_a_build_and_reports_its_conversation(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    work = tmp_path / "w"
    work.mkdir()
    brief = work / "brief.md"
    brief.write_text("[[cmd:echo built]] [[write:coin.txt]]")
    code = agy_build.main([str(work), str(brief), "--agy", str(FAKE_AGY), "--timeout", "60"])
    out = capsys.readouterr().out
    assert code == 0 and "AGY_STATUS=SUCCESS" in out and "tool run_command: echo built" in out
    cid = next(ln.split("=", 1)[1] for ln in out.splitlines() if "AGY_CONVERSATION_ID=" in ln)
    assert cid and (work / "coin.txt").is_file()
    state = json.loads((work / ".agy" / "state.json").read_text())
    assert state["status"] == "SUCCESS" and state["conversation_id"] == cid
    assert agy_build.main(["--status", str(work)]) == 0
    # a review round on the same conversation
    notes = work / "notes.md"
    notes.write_text("fix the colour")
    assert agy_build.main([str(work), str(notes), "--resume", cid, "--agy", str(FAKE_AGY)]) == 0
    assert f"AGY_CONVERSATION_ID={cid}" in capsys.readouterr().out
    # an error ends non-zero
    brief.write_text("[[fake:error]]")
    assert agy_build.main([str(work), str(brief), "--agy", str(FAKE_AGY)]) == 1


def test_agy_build_detached_is_followed_with_wait(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    work = tmp_path / "w"
    work.mkdir()
    brief = work / "brief.md"
    brief.write_text("[[cmd:echo detached]]")
    assert agy_build.main([str(work), str(brief), "--agy", str(FAKE_AGY), "--detach"]) == 0
    assert agy_build.main(["--wait", str(work), "--max", "60"]) == 0
    out = capsys.readouterr().out
    assert "echo detached" in out and "AGY_STATUS=SUCCESS" in out
    assert sys.executable  # the child ran this same file with this Python


def _login(d: Path, name: str) -> Path:
    a = d / name
    (a / ".gemini" / "antigravity-cli").mkdir(parents=True)
    (a / ".gemini" / "antigravity-cli" / "antigravity-oauth-token").write_text("{}")
    return a


def test_agy_build_moves_to_the_next_google_account_when_a_quota_is_used_up(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """⟨2026-11-29⟩ the owner's second Google AI Pro: account 1 used up → the same brief on account
    2 at once; account 1 rests until Google's reset time; every run booked; high → medium."""
    accts = tmp_path / "accts"
    _login(accts, "pro1")
    _login(accts, "pro2")
    (accts / "order").write_text("pro1\npro2\n")
    monkeypatch.setenv("AGY_ACCOUNTS", str(accts))
    monkeypatch.delenv("AGY_ALLOW_HIGH", raising=False)
    work = tmp_path / "w"
    work.mkdir()
    brief = work / "brief.md"
    brief.write_text("[[fake:quota:pro1]] [[write:coin.txt]]")
    code = agy_build.main([str(work), str(brief), "--agy", str(FAKE_AGY), "--model",
                           "gemini-4-hydrogen-xhigh", "--timeout", "60"])  # fmt: skip
    out = capsys.readouterr().out
    assert code == 0 and "AGY_STATUS=SUCCESS" in out and (work / "coin.txt").is_file()
    assert "account pro1: quota used up" in out and "on account pro2" in out
    assert "gemini-4-hydrogen-medium" in out and "xhigh" not in out
    rest_s = float((accts / "pro1" / "limited_until").read_text()) - __import__("time").time()
    assert 4 * 3600 < rest_s < 4 * 3600 + 400
    state = json.loads((work / ".agy" / "state.json").read_text())
    assert state["status"] == "SUCCESS" and state["account"] == "pro2"
    booked = [json.loads(x) for x in (accts / "usage.log").read_text().splitlines()]
    assert [(b["account"], b["status"]) for b in booked] == [("pro1", "QUOTA"), ("pro2", "SUCCESS")]
    # pro1 rests: the next build goes straight to pro2; a resume of a pro2 conversation stays there
    brief.write_text("again")
    assert agy_build.main([str(work), str(brief), "--agy", str(FAKE_AGY), "--resume",
                           state["conversation_id"]]) == 0  # fmt: skip
    out = capsys.readouterr().out
    assert "on account pro2 resume" in out and "pro1" not in out
    # both used up: QUOTA with the first time one is back
    (accts / "pro1" / "limited_until").write_text("0")
    brief.write_text("[[fake:quota:pro1,pro2]]")
    assert agy_build.main([str(work), str(brief), "--agy", str(FAKE_AGY)]) == 1
    out = capsys.readouterr().out
    assert "AGY_STATUS=QUOTA" in out and "every Google account" in out
    assert json.loads((work / ".agy" / "state.json").read_text())["status"] == "QUOTA"


def test_agy_build_a_resume_from_a_resting_account_starts_afresh_with_a_note(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    accts = tmp_path / "accts"
    _login(accts, "pro1")
    _login(accts, "pro2")
    (accts / "pro1" / "limited_until").write_text(str(__import__("time").time() + 3600))
    monkeypatch.setenv("AGY_ACCOUNTS", str(accts))
    rec = tmp_path / "rec.txt"
    monkeypatch.setenv("FAKE_AGY_RECORD", str(rec))
    work = tmp_path / "w"
    (work / ".agy").mkdir(parents=True)
    (work / ".agy" / "state.json").write_text(json.dumps({"status": "SUCCESS", "account": "pro1"}))
    notes = work / "notes.md"
    notes.write_text("make the title bigger")
    assert agy_build.main([str(work), str(notes), "--agy", str(FAKE_AGY), "--resume", CID]) == 0
    out = capsys.readouterr().out
    assert "on account pro2" in out and f"resume {CID}" not in out
    seen = rec.read_text()
    assert "--conversation" not in seen and "another Google account" in seen
    # ⟨2026-12-08⟩ every build is told: no image tool (pictures ONLY by ChatGPT)
    assert "NEVER use generate_image" in seen


# ⟨0.4.1⟩ the runner's agy turn (the Hydrogen fallback) on the same Google accounts as agy-build
def _accounts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *names: str) -> Path:
    accts = tmp_path / "accts"
    for n in names:
        _login(accts, n)
        (accts / n / ".gemini/antigravity-cli/antigravity-oauth-token").write_text(
            f'{{"who": "{n}"}}'
        )
    (accts / "order").write_text("".join(f"{n}\n" for n in names))
    monkeypatch.setenv("AGY_ACCOUNTS", str(accts))
    return accts


def _turn(
    fake_hub: FakeHub, cfg: Config, cfg_path: Path, job: str, brief: str, **extra: object
) -> dict:
    save(cfg, cfg_path)
    fake_hub.jobs.append({"id": job, "kind": "claude", "args": {
        "brief": brief, "workspace": "W-000902", "model": "gemini-4-hydrogen-high", **extra}})  # fmt: skip
    runner = Runner(cfg, make_route(fake_hub), cfg_path=cfg_path, persist_state=False)
    run(drive(runner, lambda: job in fake_hub.results, within=60))
    return fake_hub.results[job]


def test_a_turn_runs_on_the_first_account_that_is_not_resting(
    fake_hub: FakeHub, cfg: Config, cfg_path: Path, tmp_path: Path, agy_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:  # fmt: skip
    """pro2 rests (the reset Google gave), pro3 has quota: the turn takes pro3's login, never the
    plain ~/.gemini one; an account left out of `order` (pro1, on standby) is never used."""
    accts = _accounts(tmp_path, monkeypatch, "pro2", "pro3")
    _login(accts, "pro1")
    (accts / "pro2" / "limited_until").write_text(str(__import__("time").time() + 3600))
    rec = tmp_path / "agy.json"
    monkeypatch.setenv("FAKE_AGY_RECORD", str(rec))
    monkeypatch.setenv("HQ_RUNNER_SANDBOX", "off")
    got = _turn(fake_hub, cfg, cfg_path, "r1", "[[write:out/a.txt]] [[fake:quota:pro1,pro2]]")
    assert got["exit_code"] == 0, got
    assert got["data"]["account"] == "pro3" and "accounts_refused" not in got["data"]
    home = Path(json.loads(rec.read_text())["home"])
    token = (home / ".gemini/antigravity-cli/antigravity-oauth-token").read_text()
    assert token == '{"who": "pro3"}' and agy_job.home_account(home) == "pro3"
    booked = [json.loads(x) for x in (accts / "usage.log").read_text().splitlines()]
    assert [(b["account"], b["status"], b["job"]) for b in booked] == [("pro3", "SUCCESS", "r1")]


def test_a_quota_answer_rests_the_account_and_the_same_turn_runs_on_the_next(
    fake_hub: FakeHub, cfg: Config, cfg_path: Path, tmp_path: Path, agy_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:  # fmt: skip
    accts = _accounts(tmp_path, monkeypatch, "pro2", "pro3")
    rec = tmp_path / "agy.json"
    monkeypatch.setenv("FAKE_AGY_RECORD", str(rec))
    monkeypatch.setenv("HQ_RUNNER_SANDBOX", "off")
    brief = "[[write:out/a.txt]] [[fake:quota:pro2]]"
    got = _turn(fake_hub, cfg, cfg_path, "q1", brief)
    assert got["exit_code"] == 0, got
    assert got["data"]["account"] == "pro3" and got["data"]["accounts_refused"] == ["pro2"]
    rest_s = float((accts / "pro2" / "limited_until").read_text()) - __import__("time").time()
    assert 4 * 3600 < rest_s < 4 * 3600 + 400  # «Resets in 4h2m10s»
    seen = json.loads(rec.read_text())
    assert seen["brief"] == brief and "--conversation" not in seen["argv"]  # no resume: as it was
    home = Path(seen["home"])
    assert (
        home / ".gemini/antigravity-cli/antigravity-oauth-token"
    ).read_text() == '{"who": "pro3"}'
    booked = [json.loads(x) for x in (accts / "usage.log").read_text().splitlines()]
    assert [(b["account"], b["status"]) for b in booked] == [("pro2", "QUOTA"), ("pro3", "SUCCESS")]
    # the hub never sees pro2's refusal as the turn's end, only that it moved on
    events = fake_hub.events["q1"]
    states = [e["data"]["data"]["state"] for e in events
              if e["type"] == "session_event" and e["data"]["type"] == "state"]  # fmt: skip
    assert "failed" not in states and states[-1] == "done"
    assert any("Google quota used up" in str(e["data"].get("text")) for e in events
               if e["type"] == "progress")  # fmt: skip
    # the next turn resumes its conversation on pro3, the account that holds it
    cid = got["data"]["session_id"]
    got = _turn(fake_hub, cfg, cfg_path, "q2", "go on", session_id=cid)
    seen = json.loads(rec.read_text())
    assert (
        got["exit_code"] == 0 and seen["argv"][seen["argv"].index("--conversation") + 1] == cid[4:]
    )


def test_a_resume_from_a_resting_account_starts_afresh_on_the_next_with_a_note(
    fake_hub: FakeHub, cfg: Config, cfg_path: Path, tmp_path: Path, agy_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:  # fmt: skip
    accts = _accounts(tmp_path, monkeypatch, "pro2", "pro3")
    rec = tmp_path / "agy.json"
    monkeypatch.setenv("FAKE_AGY_RECORD", str(rec))
    monkeypatch.setenv("HQ_RUNNER_SANDBOX", "off")
    # the work's last conversation lived on pro2 …
    assert _turn(fake_hub, cfg, cfg_path, "s1", "first")["data"]["account"] == "pro2"
    # … and pro2 rests now: pro3 takes the turn afresh, told why
    (accts / "pro2" / "limited_until").write_text(str(__import__("time").time() + 3600))
    got = _turn(fake_hub, cfg, cfg_path, "s2", "go on", session_id=f"agy:{CID}")
    assert got["exit_code"] == 0 and got["data"]["account"] == "pro3"
    seen = json.loads(rec.read_text())
    assert "--conversation" not in seen["argv"] and seen["brief"] == agy_build.SWITCH_NOTE + "go on"


def test_every_account_resting_fails_the_turn_with_the_quota_reason(
    fake_hub: FakeHub, cfg: Config, cfg_path: Path, tmp_path: Path, agy_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:  # fmt: skip
    accts = _accounts(tmp_path, monkeypatch, "pro2", "pro3")
    monkeypatch.setenv("HQ_RUNNER_SANDBOX", "off")
    (accts / "pro3" / "limited_until").write_text(str(__import__("time").time() + 7200))
    # pro2 answers with Google's quota, pro3 already rests: nothing is left
    got = _turn(fake_hub, cfg, cfg_path, "z1", "[[fake:quota:pro2]]")
    assert got["exit_code"] == 1 and got["data"]["stop_reason"] == "QUOTA"
    assert got["data"]["accounts_refused"] == ["pro2"] and "Hydrogen" in got["summary_fa"]
    assert "pro2" in got["summary_fa"] and got["data"]["quota_until"] in got["summary_fa"]
    # now both rest: the turn does not start at all
    got = _turn(fake_hub, cfg, cfg_path, "z2", "anything")
    assert got["exit_code"] == 1 and got["data"]["stop_reason"] == "QUOTA"
    assert "اجرا نشد" in got["summary_fa"]
    booked = [json.loads(x) for x in (accts / "usage.log").read_text().splitlines()]
    assert [(b["account"], b["status"]) for b in booked] == [("pro2", "QUOTA")]


def test_without_an_accounts_folder_the_turn_uses_the_plain_login_as_before(
    fake_hub: FakeHub, cfg: Config, cfg_path: Path, tmp_path: Path, agy_home: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:  # fmt: skip
    monkeypatch.setenv("AGY_ACCOUNTS", str(tmp_path / "none"))
    rec = tmp_path / "agy.json"
    monkeypatch.setenv("FAKE_AGY_RECORD", str(rec))
    monkeypatch.setenv("HQ_RUNNER_SANDBOX", "off")
    got = _turn(fake_hub, cfg, cfg_path, "p1", "[[fake:quota:home]]")
    home = Path(json.loads(rec.read_text())["home"])
    assert got["exit_code"] == 1 and "account" not in got["data"]
    assert "stop_reason" in got["data"] and got["data"]["stop_reason"] != "QUOTA"
    assert (home / ".gemini/antigravity-cli/antigravity-oauth-token").read_text() == "{}"
    assert agy_job.home_account(home) is None
    assert not (tmp_path / "none").exists()


def test_the_accounts_folder_is_closed_to_a_walled_agy_turn(
    tmp_path: Path, agy_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The walled turn's home links the real home's entries except the closed ones: other
    accounts' logins and agy-build's conversations are never in it."""
    from hq_runner import sandbox

    accts = agy_home / ".agy-accounts"
    _login(accts, "pro3")
    monkeypatch.delenv("AGY_ACCOUNTS", raising=False)
    assert agy_build.accounts_dir() == accts
    home = tmp_path / "turn-home"
    sandbox.make_home(agy_home, home, [str(agy_home / ".gemini"), str(accts)])
    assert not os.path.lexists(home / ".agy-accounts") and not os.path.lexists(home / ".gemini")

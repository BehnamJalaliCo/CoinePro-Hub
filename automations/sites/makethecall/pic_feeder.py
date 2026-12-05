#!/usr/bin/env python3
"""Make The Call: THE PICTURE FEEDER's host pass (stdlib only; makethecall-pic-feeder.timer, every 3 minutes, user Hub).

⟨2026-12-05⟩ The owner: the ChatGPT picture seat must never sit idle. Every long's picture call is placed by its own
Claude session on workshop 1, and those turns wait QUEUED for hours behind the workshop's few Claude slots: nobody
asks a picture, the seat idles. While a long's session is not running, this pass places that long's NEXT picture
calls itself, exactly as the session would (the hub half: apps/api/src/hq_api/domain/pic_feeder.py, its rules and
gates), so the pictures are ready when its turn comes. The session still LOOKS at every picture and marks it done or
redo itself; this pass never does.

One pass:
  1. one read-only query: the owner's switch (`pic_feeder` in owner.settings.flows_off), the ChatGPT picture queue
     (fewer than LOW waiting or running) and the open longs whose session has no turn running; else it exits
     silently;
  2. for each such long, the nearer publish day first, in its OWN workshop folder (/home/studio/hq-workspace/<ref>,
     as the studio user, with the kit's live copy, exactly as the session runs it, in build/): its ledger must
     exist, be ChatGPT's and the session must have started its pictures itself (one shot call in it); then
     `pics.py next` (the long's caps: DAY_CAP, BATCH waiting, CHANNEL_CAP, the nearer days first) and, of the
     shots it names, only the ones never asked (`todo`) or refused by the hub's day cap (`skipped per_day`) —
     never a `redo` (its fix is the session's) — each through `pics.py prompt NNN`: a STOP (the sheet or the
     characters gate) or any warning = the shot is left to the session;
  3. ONE call into the api container (domain/pic_feeder.place): every gate again in one transaction, at most the
     room (the queue topped up to LOW, the seat's day kept RESERVE short of its cap), each call as the session's own
     substitute.call (its holder, its work, seat creative, kind image, placement banner, player gpt, THE prompt
     and file_ids);
  4. each placed call recorded in the long's ledger at once: `pics.py sent NNN CR-xxxx` (the session's next turn
     sees it waiting, its picture comes into the turn's in/ as its own do).

    pic_feeder.py              one pass (the timer)
    pic_feeder.py --dry-run    steps 1-2 only: print what would be asked; nothing placed, nothing written
    pic_feeder.py --only W-001603   limit the pass to one long
    pic_feeder.py --work W-001562   ⟨2026-12-05⟩ an owner's order for ONE long, whatever its work's status (its
                                    closed long's vertical cuts): its next shots (`pics.py next`, up to its BATCH)
                                    placed now through domain/pic_feeder.place_for, recorded in its ledger
Never prints a cookie, a token or a password.
"""
from __future__ import annotations

import argparse
import fcntl
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

API, PG = "coinepro-hq-api-1", "coinepro-hq-postgres-1"
HOME = Path("/home/Hub/sites")
LOCK = HOME / "makethecall-pic-feeder.lock"
WORKSPACE = Path("/home/studio/hq-workspace")
PICS = Path("/home/studio/kits/makethecall-long/tools/pics.py")  # the kit's live copy, the session's own
STUDIO = "studio"
OFF_KEY = "pic_feeder"
LONG_KEY = "makethecall_long"
LOW = 6  # (domain/flow_pull.LOW: the hub's own check decides; this only spares an idle pass the api call)
PER_LONG = LOW  # the shots prepared per long a pass (the hub places at most the room of all of them)
FILM = re.compile(r"^\d{3}$")  # a film shot
# ⟨2026-12-05⟩ and the vertical cuts' pictures (pics.py vplan): a portrait redraw vNNN, a cut's cover cover_<cut>
SHOT = re.compile(r"^(?:v?\d{3}|cover_(?:reel|promo[1-3]))$")
REF = re.compile(r"^W-\d{6,12}$")
CR = re.compile(r"^CR-\d{4,}$")

PRECHECK = f"""SELECT
  (SELECT coalesce('{OFF_KEY}' = ANY(flows_off), false) FROM owner.settings WHERE id = 1) AS off,
  (SELECT coalesce(web_error_until > now(), false) FROM substitutes.players WHERE player = 'gpt') AS held,
  (SELECT count(*) FROM substitutes.calls WHERE player = 'gpt' AND seat = 'creative'
     AND state IN ('queued', 'running')) AS waiting,
  (SELECT coalesce(json_agg(json_build_object('ref', ref, 'day', day) ORDER BY day, created_at), '[]'::json) FROM (
     SELECT w.ref, w.run_meta -> 'flow' ->> 'day' AS day, w.created_at FROM work.work w
      WHERE w.parent_id IS NULL AND w.run_meta -> 'flow' ->> 'key' = '{LONG_KEY}' AND w.status = 'in_progress'
        AND w.assignee_id IS NOT NULL
        AND NOT EXISTS (SELECT 1 FROM infra.server_jobs j
                         WHERE j.work_ref = w.ref AND j.kind = 'claude' AND j.state = 'running')) l) AS longs"""

PLACE = r"""
import asyncio, json, sys
asks = json.loads(sys.stdin.read())
async def main():
    try:
        from hq_api.domain import pic_feeder as PF
    except ImportError:
        print(json.dumps({"why": "hub_not_ready"})); return
    from hq_api.__main__ import build
    from hq_api.config import Settings
    hub, _ = await build(Settings())
    try:
        if asks and asks[0].get("order"):
            out = await PF.place_for(hub, asks[0]["ref"], asks[0]["shots"])
        else:
            out = await PF.place(hub, asks)
    finally:
        if hub.bus is not None:
            await hub.bus.close()
        await hub.db.close()
    print(json.dumps(out, ensure_ascii=False))
asyncio.run(main())
"""


def log(msg: str) -> None:
    print(f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ} {msg}", flush=True)


def run(cmd: list[str], stdin: str | None = None, timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, input=(stdin or "").encode(), capture_output=True, timeout=timeout)


def tail(b: bytes | None, n: int = 2) -> str:
    lines = [ln for ln in (b or b"").decode("utf-8", "replace").splitlines() if ln.strip()]
    return " / ".join(ln.strip()[:200] for ln in lines[-n:])


def precheck() -> dict:
    r = run(["docker", "exec", "-i", "-e", "PGOPTIONS=-c default_transaction_read_only=on", PG, "psql", "-U",
             "postgres", "-d", "hq", "-X", "-At", "-v", "ON_ERROR_STOP=1", "-c",
             f"SELECT row_to_json(t) FROM ({PRECHECK}) t"], timeout=60)
    if r.returncode:
        raise RuntimeError(f"db query failed: {tail(r.stderr)}")
    return json.loads(r.stdout.decode() or "{}")


def as_studio(cwd: Path, *args: str, timeout: int = 60) -> subprocess.CompletedProcess:
    """`python3 -I pics.py <args>` in the long's folder, as the studio user (the files stay its own)."""
    return run(["sudo", "-n", "-u", STUDIO, "sh", "-c", 'cd "$1" && shift && exec python3 -I "$@"', "sh",
                str(cwd), str(PICS), *args], timeout=timeout)


def folder(ref: str) -> Path | None:
    """Where the session runs pics.py: the folder with script.md and build/pics.json (build/, else the work's own)."""
    for cwd in (WORKSPACE / ref / "build", WORKSPACE / ref):
        r = run(["sudo", "-n", "-u", STUDIO, "test", "-f", str(cwd / "script.md"), "-a", "-f",
                 str(cwd / "build" / "pics.json")], timeout=30)
        if r.returncode == 0:
            return cwd
    return None


def ledger(cwd: Path) -> dict | None:
    r = run(["sudo", "-n", "-u", STUDIO, "cat", str(cwd / "build" / "pics.json")], timeout=30)
    if r.returncode:
        return None
    try:
        d = json.loads(r.stdout.decode() or "{}")
    except ValueError:
        return None
    return d if isinstance(d, dict) and isinstance(d.get("shots"), dict) else None


def started(d: dict) -> bool:
    """The session asked one of its shots itself: its cast, sheets and prompts are ready (a sheet call is not one)."""
    return any(FILM.match(str(c.get("shot") or "")) for c in d.get("calls") or [] if isinstance(c, dict))


def askable(d: dict, n: str) -> bool:
    """Never asked (`todo`), or refused by the hub's day cap before it reached ChatGPT; never a redo."""
    s = (d.get("shots") or {}).get(n) or {}
    return s.get("state") == "todo" or (s.get("state") == "skipped" and str(s.get("why") or "") == "per_day")


def next_shots(out: str) -> list[str]:
    """`pics.py next`: «ASK 004 005 …» or «NONE …»."""
    line = out.strip().splitlines()[-1] if out.strip() else ""
    if not line.startswith("ASK "):
        return []
    return [n for n in line[4:].split() if SHOT.match(n)]


def prompt_of(cwd: Path, n: str) -> tuple[dict | None, str]:
    """THE prompt + file_ids of shot n (`pics.py prompt`), or None and why the session keeps it."""
    r = as_studio(cwd, "prompt", n)
    if r.returncode:
        return None, "stop: " + tail(r.stderr or r.stdout, 1)[:120]
    try:
        p = json.loads(r.stdout.decode())
    except ValueError:
        return None, "unreadable"
    if p.get("warnings"):
        return None, f"{len(p['warnings'])} warnings"
    if p.get("shot") != n or not str(p.get("prompt") or "").strip():
        return None, "empty"
    return {"shot": n, "prompt": p["prompt"], "file_ids": [str(f) for f in p.get("file_ids") or []]}, ""


def prepare(ref: str, limit: int = PER_LONG) -> tuple[Path | None, list[dict], list[str]]:
    """(the long's folder, its shots ready to ask, the notes of what was left and why)."""
    notes: list[str] = []
    cwd = folder(ref)
    if cwd is None:
        return None, [], ["no ledger here"]
    d = ledger(cwd)
    if d is None:
        return cwd, [], ["unreadable ledger"]
    if d.get("player") != "gpt":
        return cwd, [], [f"player {d.get('player')}"]
    if not started(d):
        return cwd, [], ["the session has not started its pictures"]
    r = as_studio(cwd, "next")
    if r.returncode:
        return cwd, [], ["next: " + tail(r.stderr or r.stdout, 1)[:120]]
    shots: list[dict] = []
    for n in next_shots(r.stdout.decode()):
        if len(shots) >= limit:
            break
        if not askable(d, n):
            continue
        p, why = prompt_of(cwd, n)
        if p is None:
            notes.append(f"{n} {why}")
            continue
        shots.append(p)
    if not shots and not notes:
        notes.append("nothing to ask now (" + tail(r.stdout, 1)[:100] + ")")
    return cwd, shots, notes


def place(asks: list[dict]) -> dict:
    r = run(["docker", "exec", "-i", "-w", "/tmp", API, "python", "-c", PLACE], json.dumps(asks), timeout=300)
    if r.returncode:
        raise RuntimeError(f"place failed: {tail(r.stderr)}")
    out = r.stdout.decode().strip().splitlines()
    return json.loads(out[-1]) if out else {}


def record(cwd: Path, shot: str, cr: str) -> bool:
    r = as_studio(cwd, "sent", shot, cr)
    if r.returncode:
        log(f"LEDGER NOT WRITTEN: {cwd.parent.name if cwd.name == 'build' else cwd.name} shot {shot} {cr}: "
            f"{tail(r.stderr or r.stdout, 1)}")
        return False
    return True


def one_pass(dry: bool, only: str | None) -> int:
    pre = precheck()
    if pre.get("off") or (pre.get("held") and not dry):  # (ChatGPT's web hold: the hub says why at its end)
        return 0
    if int(pre.get("waiting") or 0) >= LOW and not dry:
        return 0
    longs = [lg for lg in pre.get("longs") or [] if REF.match(str(lg.get("ref") or ""))]
    if only:
        longs = [lg for lg in longs if lg["ref"] == only]
    if not longs:
        return 0
    asks, where = [], {}
    for lg in longs:
        cwd, shots, notes = prepare(lg["ref"])
        if notes and (dry or shots):
            log(f"{lg['ref']} (day {lg.get('day')}): " + "; ".join(notes[:8]))
        if cwd is not None and shots:
            asks.append({"ref": lg["ref"], "shots": shots})
            where[lg["ref"]] = cwd
    if dry:
        for a in asks:
            log(f"DRY {a['ref']}: would ask {' '.join(s['shot'] for s in a['shots'])} "
                f"(queue {pre.get('waiting')}, the hub places at most {LOW} waiting)")
        return 0
    if not asks:
        return 0
    out = place(asks)
    if out.get("why"):
        log(f"nothing placed: {out['why']}")
        return 0
    by: dict[str, list[str]] = {}
    for p in out.get("placed") or []:
        ref, shot, cr = str(p.get("ref")), str(p.get("shot")), str(p.get("creative"))
        if ref not in where or not SHOT.match(shot) or not CR.match(cr):
            log(f"LEDGER NOT WRITTEN: an unexpected answer {p}")
            continue
        if record(where[ref], shot, cr):
            by.setdefault(ref, []).append(f"{shot}={cr}")
    for ref, got in by.items():
        log(f"{ref}: placed {len(got)}: {' '.join(got)}")
    for s in out.get("skipped") or []:
        log(f"{s.get('ref')} shot {s.get('shot')}: left to the session ({s.get('why')})")
    return 0


def order_pass(ref: str, dry: bool) -> int:
    """The owner's order for ONE long (any status): its next shots placed now and recorded."""
    if not REF.match(ref):
        log(f"not a work ref: {ref}")
        return 1
    cwd, shots, notes = prepare(ref, limit=30)
    if notes:
        log(f"{ref}: " + "; ".join(notes[:8]))
    if cwd is None or not shots:
        return 0
    if dry:
        log(f"DRY {ref}: would ask {' '.join(s['shot'] for s in shots)}")
        return 0
    out = place([{"ref": ref, "shots": shots, "order": True}])
    if out.get("why"):
        log(f"{ref}: nothing placed: {out['why']}")
        return 1
    got = []
    for p in out.get("placed") or []:
        shot, cr = str(p.get("shot")), str(p.get("creative"))
        if p.get("ref") == ref and SHOT.match(shot) and CR.match(cr) and record(cwd, shot, cr):
            got.append(f"{shot}={cr}")
    log(f"{ref}: placed {len(got)} (the owner's order): {' '.join(got)}")
    for s in out.get("skipped") or []:
        log(f"{ref} shot {s.get('shot')}: not placed ({s.get('why')})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only")
    ap.add_argument("--work")
    a = ap.parse_args()
    HOME.mkdir(parents=True, exist_ok=True)
    with open(LOCK, "w") as fh:
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return 0  # (the last pass still runs)
        try:
            return order_pass(a.work, a.dry_run) if a.work else one_pass(a.dry_run, a.only)
        except Exception as exc:  # noqa: BLE001 - one line in the journal; the next pass tries again
            log(f"the pass failed: {type(exc).__name__}: {str(exc)[:300]}")
            return 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Make The Call long: the picture ledger of ONE long (stdlib only; run in your work folder).

The ChatGPT seat makes at most 200 pictures a Tehran day for ALL pages together, and a long needs 100-130 calls
(shots, cast sheets, redos). So a long spreads its calls over two Tehran days and never takes more than
DAY_CAP calls in one, and never has more than BATCH of its calls waiting at once (the other pages' pictures go
between). This ledger (build/pics.json) is the only count: record every call the moment you make it.

    pics.py plan                  build/pics.json from script.md (every shot NNN, its cast, its place)
    pics.py next                  the shots you may ask for NOW (today's room, the batch room, in shot order)
    pics.py sent NNN CR-xxxx      one call made for shot NNN (also: sheet:<NAME> for a cast sheet)
    pics.py done NNN              the picture is in pics/NNN.png and you looked at it: good
    pics.py redo NNN "why"        the picture is wrong (face, hands, text, crop...): ask again (at most 2 more)
    pics.py skipped NNN per_day   the hub's day cap refused it (wait for 00:00 Tehran = 20:30 UTC)
    pics.py skipped NNN limited   ChatGPT itself is limited (see KIT/README.md «The half rule»)
    pics.py player gemini         the WHOLE long moves to Gemini (only by the half rule): every shot again
    pics.py status                the day's count, waiting, done, missing, the half point
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

DAY_CAP = 80        # calls of this long in one Tehran day (the owner's ceiling is ~90)
BATCH = 20          # of this long's calls waiting at once (queued or running)
REDOS = 2           # more tries of one shot after the first
TEHRAN = timezone(timedelta(hours=3, minutes=30))  # (Iran keeps no summer time since 2022)
LEDGER = Path("build/pics.json")
SHOT = re.compile(r"^(\d{3})\s*\|\s*([A-Z]):\s*(.+?)\s*\|\s*(.+)$")


def day() -> str:
    return datetime.now(TEHRAN).date().isoformat()


def load() -> dict:
    if not LEDGER.exists():
        sys.exit("no build/pics.json: run `pics.py plan` first")
    return json.loads(LEDGER.read_text())


def save(d: dict) -> None:
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    tmp = LEDGER.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=1, ensure_ascii=False))
    tmp.replace(LEDGER)


def today_calls(d: dict) -> int:
    return sum(1 for c in d["calls"] if c["day"] == day())


def waiting(d: dict) -> list[str]:
    return [n for n, s in d["shots"].items() if s["state"] == "asked"]


def plan() -> None:
    if LEDGER.exists():
        sys.exit("build/pics.json exists (the ledger is never made twice)")
    shots = {}
    for ln in Path("script.md").read_text().splitlines():
        m = SHOT.match(ln.strip())
        if m:
            shots[m.group(1)] = {"state": "todo", "tries": 0, "why": ""}
    if not shots:
        sys.exit("script.md has no `NNN | X: line | PICTURE` shots")
    save({"player": "gpt", "shots": shots, "calls": [], "made": datetime.now(timezone.utc).isoformat()})
    print(f"planned {len(shots)} shots; player gpt; at most {DAY_CAP} calls a Tehran day, {BATCH} waiting at once")


def nxt() -> None:
    d = load()
    room = min(DAY_CAP - today_calls(d), BATCH - len(waiting(d)))
    want = [n for n, s in sorted(d["shots"].items()) if s["state"] in ("todo", "redo", "skipped")]
    if room <= 0:
        why = "today's calls are used up (next: 00:00 Tehran = 20:30 UTC)" if today_calls(d) >= DAY_CAP else \
            f"{len(waiting(d))} calls are still waiting: look at what came back first"
        print(f"NONE now: {why}")
        return
    print("ASK " + " ".join(want[:room]) if want else "NONE: every shot is asked or done")


def mark(n: str, state: str, extra: str = "") -> None:
    d = load()
    if n.startswith("sheet:"):
        d["calls"].append({"day": day(), "shot": n, "ref": extra, "at": datetime.now(timezone.utc).isoformat()})
        save(d)
        print(f"{n}: call {extra} ({today_calls(d)}/{DAY_CAP} today)")
        return
    if n not in d["shots"]:
        sys.exit(f"no shot {n}")
    s = d["shots"][n]
    if state == "asked":
        if today_calls(d) >= DAY_CAP:
            sys.exit(f"STOP: {today_calls(d)} calls today already (cap {DAY_CAP}); wait for 00:00 Tehran")
        if s["tries"] > REDOS:
            sys.exit(f"STOP: shot {n} was asked {s['tries']} times: rewrite its PICTURE line (simpler, clearer) first")
        s["tries"] += 1
        d["calls"].append({"day": day(), "shot": n, "ref": extra, "player": d["player"],
                           "at": datetime.now(timezone.utc).isoformat()})
    if state == "skipped":  # (a refused call never reached ChatGPT: it is not counted, nor tried)
        mine = [i for i, c in enumerate(d["calls"]) if c["shot"] == n]
        if mine:
            d["calls"].pop(mine[-1])
        s["tries"] = max(0, s["tries"] - 1)
    s["state"], s["why"] = state, (extra if state in ("redo", "skipped") else "")
    save(d)
    print(f"{n}: {state} ({today_calls(d)}/{DAY_CAP} calls today)")


def player(name: str) -> None:
    d = load()
    if name != "gemini" or d["player"] == "gemini":
        sys.exit("only gpt -> gemini, once (the half rule)")
    done = sum(1 for s in d["shots"].values() if s["state"] == "done")
    if done * 2 >= len(d["shots"]):
        sys.exit(f"NO: {done} of {len(d['shots'])} shots are done (half or more): wait for ChatGPT, never a mix")
    d["player"] = "gemini"
    for s in d["shots"].values():
        s.update(state="todo", tries=0, why="")
    save(d)
    print("the whole long moves to Gemini: every shot again (move pics/ to pics_gpt/ first; never mix)")


def status() -> None:
    d = load()
    by: dict[str, list[str]] = {}
    for n, s in sorted(d["shots"].items()):
        by.setdefault(s["state"], []).append(n)
    total, done = len(d["shots"]), len(by.get("done", []))
    days: dict[str, int] = {}
    for c in d["calls"]:
        days[c["day"]] = days.get(c["day"], 0) + 1
    print(f"player {d['player']} · shots {total} · done {done} · half {'PASSED' if done * 2 >= total else 'not yet'}")
    print(f"today ({day()}): {today_calls(d)}/{DAY_CAP} calls · waiting {len(waiting(d))}/{BATCH}")
    print("calls by Tehran day: " + ", ".join(f"{k} {v}" for k, v in sorted(days.items())))
    for st in ("asked", "redo", "skipped", "todo"):
        if by.get(st):
            print(f"{st}: {' '.join(by[st])}")
    if done == total:
        print("ALL DONE: every picture is in and looked at")


def main() -> None:
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    cmd = a[0]
    if cmd == "plan":
        plan()
    elif cmd == "next":
        nxt()
    elif cmd == "sent" and len(a) >= 3:
        mark(a[1], "asked", a[2])
    elif cmd == "done" and len(a) >= 2:
        mark(a[1], "done")
    elif cmd == "redo" and len(a) >= 3:
        mark(a[1], "redo", " ".join(a[2:]))
    elif cmd == "skipped" and len(a) >= 3:
        mark(a[1], "skipped", a[2])
    elif cmd == "player" and len(a) >= 2:
        player(a[1])
    elif cmd == "status":
        status()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

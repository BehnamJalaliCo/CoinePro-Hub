#!/usr/bin/python3 -I
"""Claude-mode relay (owner 2026-12-17, the engine switch): what reached the Codex thread while
Codex ran the hub reaches the Claude lead session instead, as it did before Codex.

On Codex, the host timer hq-codex-watch-review.timer hands these to the Hub Codex thread and
dontcallzero-codex-delivery.timer hands the evening reels to the owner's Codex conversation. On
Claude (`hub-engine to-claude`) both stop and this runs every 2 minutes (claude-relay.timer, user
Hub) and types each new item into tmux CoinePro-HQ, one line, then Enter:

- the watchman's reports      ~/.local/state/autowatch/report-*.txt   -> [AUTOWATCH …] (its own head)
- the growth scout's briefs    ~/growth-scout/brief-*.md                -> [SCOUT …] path + first lines
- DontCallZero's evening reels ~/dontcallzero/daily/handoff/*Reel*.json -> [DCZ REEL …] (send it)

Only files newer than the moment the relay was switched on (`--init` marks everything present as
seen). One item per pass (the lead reads them one by one); the rest wait for the next pass.
"""

import json
from pathlib import Path
import re
import subprocess
import sys
import time

HOME = Path("/home/Hub")
STATE = HOME / ".local/state/claude-relay/seen.json"
TMUX = "CoinePro-HQ"
SOURCES = (
    ("watch", HOME / ".local/state/autowatch", re.compile(r"report-\d{8}T\d{4}Z\.txt\Z")),
    ("scout", HOME / "growth-scout", re.compile(r"brief-\d{8}T\d{4}Z\.md\Z")),
    ("dcz", HOME / "dontcallzero/daily/handoff", re.compile(r"DontCallZero-\d{2}-Reel-90s\.json\Z")),
)


def present() -> list[tuple[str, Path]]:
    out = []
    for kind, folder, pattern in SOURCES:
        if folder.is_dir():
            out += [(kind, p) for p in folder.iterdir() if pattern.fullmatch(p.name)]
    return sorted(out, key=lambda kp: kp[1].stat().st_mtime)


def line_of(kind: str, path: Path) -> str:
    text = path.read_text(errors="replace")
    if kind == "watch":
        one = text if text.lstrip().startswith("[AUTOWATCH") else f"[AUTOWATCH {path.stem}] {text}"
    elif kind == "scout":
        one = f"[SCOUT {path.stem} — growth scout brief, not the owner; full brief: {path}] {text[:2500]}"
    else:
        one = f"[DCZ REEL {path.stem} — DontCallZero evening reel ready, send it to the owner; handoff: {path}] {text[:1500]}"
    return " ".join(one.split())[:3500]


def tell(one: str) -> bool:
    if subprocess.run(["tmux", "send-keys", "-t", TMUX, "-l", one], capture_output=True).returncode:
        return False
    time.sleep(1)
    return subprocess.run(["tmux", "send-keys", "-t", TMUX, "Enter"], capture_output=True).returncode == 0


def main() -> int:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    seen = set(json.loads(STATE.read_text())) if STATE.is_file() else set()
    items = present()
    if "--init" in sys.argv or not STATE.is_file():
        STATE.write_text(json.dumps(sorted(str(p) for _, p in items)))
        print(f"relay initialised: {len(items)} existing items marked seen")
        return 0
    for kind, path in items:
        if str(path) in seen:
            continue
        if "--dry" in sys.argv:
            print(line_of(kind, path)[:300])
            return 0
        if not tell(line_of(kind, path)):
            print("tmux session not reachable; will retry", file=sys.stderr)
            return 0
        seen.add(str(path))
        STATE.write_text(json.dumps(sorted(seen)))
        print(f"delivered {path}")
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

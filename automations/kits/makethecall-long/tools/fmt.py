#!/usr/bin/env python3
"""Make The Call long: every number of the daily long, derived from ONE parameter (KIT/format.json
`target_minutes`; owner 2026-12-04: ~8 minutes, each picture 4-6 s on screen, ~14 minutes once ChatGPT holds
400-500 pictures a day). Stdlib only; the kit's tools and the hub's uploader (automations/sites/makethecall/
youtube.py) import it, so a change of the length is ONE edit of format.json.

    python3 -I KIT/tools/fmt.py           the numbers for this kit's format.json
    python3 -I KIT/tools/fmt.py 14        the numbers a 14-minute long would have
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
HOLD_S = (4.0, 6.0)          # a picture on screen (owner 12-04: «۴ تا ۶ ثانیه»)
WPM = (150, 170)             # spoken words a minute (a thriller: tight gaps)
CARDS_S = 45.0               # title + chapter cards, case files, decisions, vote, the 10 s end screen
REDO_SHARE = 0.30            # redos and sheets on top of the shots (Long 01: 230 calls for 113 shots, 12-02)
LEGACY = {"minutes": (10.0, 13.0), "duration_s": (600.0, 800.0), "shots": (90, 115), "words": (1500, 1900),
          "per_long_day": 160, "batch": 20}


def load(path: Path | None = None) -> dict:
    try:
        return json.loads((path or KIT / "format.json").read_text("utf-8"))
    except (OSError, ValueError):
        return {"target_minutes": 8, "from_day": "2026-12-06", "chatgpt_seat_per_day": 400, "others_reserve": 100}


def numbers(minutes: float | None = None, cfg: dict | None = None) -> dict:
    cfg = cfg or load()
    m = float(minutes if minutes is not None else cfg.get("target_minutes") or 8)
    film = m * 60.0
    story = max(60.0, film - CARDS_S)  # the seconds that carry pictures and voices
    # every second of the film carries a picture (the cards sit over moving story pictures, STORY_BIBLE rule 2):
    # 4-6 s each, aimed at ~5 (owner 12-04: «~90-120 pictures» for 8 minutes)
    shots = (int(math.ceil(film / 5.25)), int(film // HOLD_S[0]))
    words = (int(round(story / 60 * WPM[0] * 0.92)), int(round(story / 60 * WPM[1] * 0.92)))
    calls = int(math.ceil(shots[1] * (1 + REDO_SHARE)))
    seat = int(cfg.get("chatgpt_seat_per_day") or 400)
    mtc_day = max(0, seat - int(cfg.get("others_reserve") or 100))
    return {
        "target_minutes": m,
        # the uploader's window: never under the target by more than a minute (8:00+ is YouTube's mid-roll line,
        # so an 8-minute target aims at 8:00-9:30), at most 2.5 minutes over
        "duration_s": (round(film - 60.0, 1), round(film + 150.0, 1)),
        "shots": shots,
        "hold_s": HOLD_S,
        "words": words,
        "chapters": (3, max(4, int(round(m / 2)))),
        "calls_per_long": calls,
        # one long may take all its calls in one Tehran day (the order comes ~47 h ahead: two Tehran days), never
        # more than this (the coordinator's 160 of 12-04 is the floor), and never more than BATCH waiting at once
        "per_long_day": max(160, calls),
        "batch": 20,
        # ALL of Make The Call's calls in one Tehran day (two longs overlap: one's day 2, the next one's day 1);
        # the rest of the shared seat is the other pages'
        "channel_day": mtc_day,
        "seat_per_day": seat,
        "from_day": str(cfg.get("from_day") or "2026-12-06"),
    }


def for_day(day: str | None, cfg: dict | None = None) -> dict:
    """The numbers of the long published on `day` (YYYY-MM-DD, Tehran): days before from_day are the old 10-13
    minute longs."""
    cfg = cfg or load()
    n = numbers(cfg=cfg)
    # ⟨2026-12-04⟩ a publish day keeps the length its long was planned with (minutes_by_day: the newest day <= it)
    by = {str(k): float(v) for k, v in (cfg.get("minutes_by_day") or {}).items()}
    past = sorted(k for k in by if day and k <= str(day))
    if past:
        n = numbers(by[past[-1]], cfg)
    if day and str(day) < n["from_day"]:
        return {**n, "target_minutes": 11.5, "duration_s": LEGACY["duration_s"], "shots": LEGACY["shots"],
                "words": LEGACY["words"], "per_long_day": LEGACY["per_long_day"], "legacy": True}
    return n


def main() -> int:
    a = sys.argv[1:]
    if a[:1] == ["--day"] and len(a) > 1:  # ⟨2026-12-04⟩ the numbers of the long published on that day
        n = for_day(a[1])
    else:
        n = numbers(float(a[0])) if a else numbers()
    lo, hi = n["duration_s"]
    print(f"target {n['target_minutes']:g} min · the film {int(lo // 60)}:{int(lo % 60):02d}–{int(hi // 60)}:{int(hi % 60):02d}"
          f" · shots {n['shots'][0]}–{n['shots'][1]} (each {n['hold_s'][0]:g}–{n['hold_s'][1]:g} s on screen)"
          f" · words {n['words'][0]}–{n['words'][1]} · chapters {n['chapters'][0]}–{n['chapters'][1]}")
    print(f"pictures: ~{n['calls_per_long']} calls a long (redos + sheets in) · at most {n['per_long_day']} of one long "
          f"in a Tehran day, {n['batch']} waiting · all Make The Call ≤ {n['channel_day']} a Tehran day "
          f"(the ChatGPT seat: {n['seat_per_day']} for every page)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

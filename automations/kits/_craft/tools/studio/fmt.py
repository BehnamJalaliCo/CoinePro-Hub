#!/usr/bin/env python3
"""A series' long: every number of the daily long, derived from ONE parameter (KIT/format.json
`target_minutes`; owner 2026-12-04: ~8 minutes, each picture 4-6 s on screen, ~14 minutes once ChatGPT holds
400-500 pictures a day). Stdlib only; the kit's tools (and an uploader's duration check) import it, so a change of the
length is ONE edit of format.json.

KIT = $CRAFT_KIT, else the folder above this file's folder (KIT/format.json; an example: format.example.json).

    python3 -I KIT/tools/fmt.py           the numbers for this kit's format.json
    python3 -I KIT/tools/fmt.py 14        the numbers a 14-minute long would have
    python3 -I KIT/tools/fmt.py --day D   the numbers of the long published on day D
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

KIT = Path(os.environ.get("CRAFT_KIT") or Path(__file__).resolve().parent.parent)
HOLD_S = (4.0, 6.0)          # a picture on screen (owner 12-04: «۴ تا ۶ ثانیه»)
# ⟨2026-12-04 22:30Z⟩ the owner: a picture every 4 SECONDS (27 minutes ≈ 405 pictures): from the day format.json
# `hold_by_day` names on (the days before keep 4-6 s); lines may hold a picture 3.5-4.5 s
HOLD_4 = (3.5, 4.5)
WPM = (150, 170)             # spoken words a minute (a thriller: tight gaps)
CARDS_S = 45.0               # title + chapter cards, case files, decisions, vote, the 10 s end screen
REDO_SHARE = 0.30            # redos and sheets on top of the shots (a first long: 230 calls for 113 shots)
CUT_NAMES = ("reel", "promo1", "promo2", "promo3")  # the long's four vertical cuts (engine/cuts.py)
CUTS_MAX_S = 90.0 + 3 * 50.0  # the reel's and the three promos' longest lengths (cuts.py LIMITS)
LEGACY = {"minutes": (10.0, 13.0), "duration_s": (600.0, 800.0), "shots": (90, 115), "words": (1500, 1900),
          "per_long_day": 160, "batch": 20}


def load(path: Path | None = None) -> dict:
    try:
        return json.loads((path or KIT / "format.json").read_text("utf-8"))
    except (OSError, ValueError):
        return {"target_minutes": 8, "from_day": "2026-12-06", "chatgpt_seat_per_day": 400, "others_reserve": 100}


def numbers(minutes: float | None = None, cfg: dict | None = None, every: float | None = None) -> dict:
    """`every`: one picture every this many seconds (the owner's 4 s from 12-08); None: 4-6 s, aimed at ~5."""
    cfg = cfg or load()
    m = float(minutes if minutes is not None else cfg.get("target_minutes") or 8)
    if every is None and minutes is None:  # (the newest day's beat for the newest length)
        every = _newest(cfg.get("hold_by_day"))
    film = m * 60.0
    story = max(60.0, film - CARDS_S)  # the seconds that carry pictures and voices
    # every second of the film carries a picture (the cards sit over moving story pictures, STORY_BIBLE rule 2):
    # 4-6 s each, aimed at ~5 (owner 12-04: «~90-120 pictures» for 8 minutes); from 12-08 one every 4 s
    if every:
        hold = HOLD_4 if float(every) == 4.0 else (float(every) - 0.5, float(every) + 0.5)
        shots = (int(math.ceil(film / (float(every) + 0.25))), int(film // float(every)))
    else:
        hold = HOLD_S
        shots = (int(math.ceil(film / 5.25)), int(film // HOLD_S[0]))
    words = (int(round(story / 60 * WPM[0] * 0.92)), int(round(story / 60 * WPM[1] * 0.92)))
    calls = int(math.ceil(shots[1] * (1 + REDO_SHARE)))
    beat = float(every) if every else sum(hold) / 2
    vshots = int(math.ceil(CUTS_MAX_S / beat))
    # ⟨2026-12-04⟩ the voice calls: every shot carries ONE voice line (the engine times each picture by its line:
    # build_episode.py), one speech.make call a line, ~10 % remade. The Gemini voice keys made ~130-220 lines a
    # Pacific day for ALL pages (12-03/04, then «quota»): a 27-minute long's ~450 calls take 2-3 days of them.
    lines = shots
    seat = int(cfg.get("chatgpt_seat_per_day") or 400)
    series_day = max(0, seat - int(cfg.get("others_reserve") or 100))
    return {
        "target_minutes": m,
        # the uploader's window: never under the target by more than a minute (8:00+ is YouTube's mid-roll line,
        # so an 8-minute target aims at 8:00-9:30), at most 2.5 minutes over
        "duration_s": (round(film - 60.0, 1), round(film + 150.0, 1)),
        "shots": shots,
        "hold_s": hold,
        "every_s": float(every) if every else None,
        "words": words,
        "voice_lines": lines,
        "voice_calls": int(math.ceil(lines[1] * 1.10)),
        # a long film (≥ 20 min, owner 12-04: 25-30): 6-9 chapters of ~3-4 minutes, each ending on a cliffhanger
        "chapters": (3, max(4, int(round(m / 2)))) if m < 20 else (6, 9),
        # «a decision every ~3 minutes» (8 min: 2); a long film: one every ~4-6 minutes (the story is not paused
        # every 3 minutes), plus the open loops / cliffhangers every 2-3 minutes (README «The spine»)
        "decisions": (2, 2) if m < 10 else ((2, 3) if m < 20 else (max(3, int(m // 6)), max(4, int(m // 4.5)))),
        "loops": (max(2, int(m // 3)), max(3, int(m // 2))),
        "case_files": (2, 4) if m < 20 else (4, 6),
        "calls_per_long": calls,
        # ⟨2026-12-05⟩ THE VERTICAL CUTS (owner: a cut is never the 16:9 film letterboxed on blur): every shot of the
        # reel (≤ 90 s) and of the three promos (≤ 50 s each) is redrawn as a 9:16 portrait (pics.py vplan: `vNNN`),
        # plus one vertical cover picture a cut (`cover_<name>`); their calls on top of the film's, redos in. They
        # are asked after the film's own shots (pics.py next), on the long's second picture day
        "vertical_shots": vshots,
        "vertical_calls": int(math.ceil((vshots + len(CUT_NAMES)) * (1 + REDO_SHARE))),
        # one long may take all its calls in one Tehran day (the order comes ~47 h ahead: two Tehran days), never
        # more than this (the coordinator's 160 of 12-04 is the floor), and never more than BATCH waiting at once
        "per_long_day": max(160, calls),
        "batch": 20,
        # ALL of the series' calls in one Tehran day (two longs overlap: one's day 2, the next one's day 1);
        # the rest of the shared seat is the other pages'; format.json `series_day_cap` sets it outright
        "channel_day": int(cfg["series_day_cap"]) if cfg.get("series_day_cap") is not None else series_day,
        "seat_per_day": seat,
        "from_day": str(cfg.get("from_day") or "2026-12-06"),
    }


def _newest(by_day: dict | None, day: str | None = None) -> float | None:
    """The value of the newest day <= `day` (None: the newest of all) in a {YYYY-MM-DD: number} map."""
    by = {str(k): float(v) for k, v in (by_day or {}).items()}
    past = sorted(k for k in by if day is None or k <= str(day))
    return by[past[-1]] if past else None


def for_day(day: str | None, cfg: dict | None = None) -> dict:
    """The numbers of the long published on `day` (YYYY-MM-DD, Tehran): days before from_day are the old 10-13
    minute longs."""
    cfg = cfg or load()
    n = numbers(cfg=cfg)
    # ⟨2026-12-04⟩ a publish day keeps the length (minutes_by_day) and the picture beat (hold_by_day: the owner's
    # «every 4 seconds» from 12-08) its long was planned with: the newest day <= it
    minutes = _newest(cfg.get("minutes_by_day"), day) if day else None
    if minutes is not None:
        n = numbers(minutes, cfg, every=_newest(cfg.get("hold_by_day"), day))
    if day and str(day) < n["from_day"]:
        n = numbers(11.5, cfg, every=0)  # (the old longs: 4-6 s pictures, their own story numbers)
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
          f" · shots {n['shots'][0]}–{n['shots'][1]} ("
          + (f"one every {n['every_s']:g} s, " if n.get("every_s") else "")
          + f"each {n['hold_s'][0]:g}–{n['hold_s'][1]:g} s on screen)"
          f" · words {n['words'][0]}–{n['words'][1]} · chapters {n['chapters'][0]}–{n['chapters'][1]}")
    print(f"story: decisions {n['decisions'][0]}–{n['decisions'][1]} · open loops / cliffhangers "
          f"{n['loops'][0]}–{n['loops'][1]} (one every 2-3 min) · case files {n['case_files'][0]}–{n['case_files'][1]}"
          f" · voice lines {n['voice_lines'][0]}–{n['voice_lines'][1]} (~{n['voice_calls']} speech.make calls)")
    print(f"pictures: ~{n['calls_per_long']} calls a long (redos + sheets in) · at most {n['per_long_day']} of one long "
          f"in a Tehran day, {n['batch']} waiting · the whole series ≤ {n['channel_day']} a Tehran day "
          f"(the ChatGPT seat: {n['seat_per_day']} for every page)")
    print(f"the vertical cuts: ~{n['vertical_shots']} portrait redraws (vNNN) + {len(CUT_NAMES)} cover pictures "
          f"(cover_<cut>) = ~{n['vertical_calls']} more calls (pics.py vplan; asked after the film's shots)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

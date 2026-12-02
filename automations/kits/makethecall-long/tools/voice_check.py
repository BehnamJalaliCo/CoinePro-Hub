#!/usr/bin/env python3
"""Make The Call long: every voice line heard as written (stdlib only; run in your work folder).

Reads voice/items.json (the exact words) and build/asr_raw.json (KIT/engine/tools/run_asr.py: faster-whisper,
English) and lists each line whose words the ASR did not hear as written: a missing, extra or changed word.
Numbers may be heard as digits («five hundred» = «500»): those match. Exit 0 = every line is clean.

    python3 -I KIT/tools/voice_check.py            the bad lines (name, ratio, what differs)
    python3 -I KIT/tools/voice_check.py --all      every line's ratio
"""
from __future__ import annotations

import json
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

NUM = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
       "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
       "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
       "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
SCALE = {"hundred": 100, "thousand": 1000, "million": 10 ** 6, "billion": 10 ** 9}
OK_RATIO = 0.92


ORD = {"first": "1st", "second": "2nd", "third": "3rd", "fourth": "4th", "fifth": "5th"}
DROP = {"and", "dollar", "dollars", "bucks"}


def words(text: str) -> list[str]:
    """Lower-case words, sentence ends kept as «.» (a number never runs across them), «$2,100,000» = «2100000»."""
    text = text.lower().replace("’", "'").replace("-", " ").replace("$", " ").replace(" ,", ",")
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text).replace(":", " ")
    out = []
    for w in re.findall(r"[a-z0-9']+|[.!?;]", text):
        if w in DROP:
            continue
        out.append("." if w in ".!?;" else ORD.get(w, w))
    return out


def spoken(ws: list[str]) -> list[str]:
    """Number words -> digits («two million one hundred forty thousand» = «2140000», «twenty four» = «24»); two
    numbers side by side stay two («eleven fifty eight» = «11 58»)."""
    out: list[str] = []
    cur, total, inside, last = 0, 0, False, ""

    def flush() -> None:
        nonlocal cur, total, inside, last
        if inside:
            out.append(str(total + cur))
        cur, total, inside, last = 0, 0, False, ""

    for w in ws + ["."]:
        val = NUM.get(w, int(w) if w.isdigit() else None)
        if val is not None:
            joins = inside and ((last == "tens" and val < 10) or last == "scale")
            if inside and not joins:
                flush()
            cur += val
            inside = True
            last = "tens" if (w in NUM and 20 <= val <= 90) else "unit"
        elif w in SCALE and inside:
            if SCALE[w] == 100:
                cur *= 100
            else:
                total += cur * SCALE[w]
                cur = 0
            last = "scale"
        else:
            flush()
            if w != ".":
                out.append(w)
    return out


def glue(ws: list[str]) -> list[str]:
    """Numbers side by side as one («four fifty» said as 4 50, heard as 450)."""
    out: list[str] = []
    for w in ws:
        if w.isdigit() and out and out[-1].isdigit():
            out[-1] += w
        else:
            out.append(w)
    return out


def main() -> int:
    items = json.loads(Path("voice/items.json").read_text())
    asr = {a["name"]: a for a in json.loads(Path("build/asr_raw.json").read_text())}
    bad = 0
    for it in items:
        a = asr.get(it["name"])
        want = spoken(words(it["text"]))
        got = spoken(words(" ".join(w["w"] for w in (a or {}).get("asr_words") or [])))
        r = max(SequenceMatcher(None, want, got, autojunk=False).ratio(),
                SequenceMatcher(None, glue(want), glue(got), autojunk=False).ratio()) if want else 0.0
        if a is None or r < OK_RATIO:
            bad += 1
            diff = [f"{t}: {' '.join(want[i1:i2])!r} -> {' '.join(got[j1:j2])!r}"
                    for t, i1, i2, j1, j2 in SequenceMatcher(None, want, got, autojunk=False).get_opcodes()
                    if t != "equal"]
            print(f"BAD {it['name']} {r:.2f} " + ("(no ASR)" if a is None else "; ".join(diff)[:300]))
        elif "--all" in sys.argv:
            print(f"ok  {it['name']} {r:.2f}")
    print(f"{len(items) - bad}/{len(items)} lines heard as written" + (": make the BAD lines again" if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

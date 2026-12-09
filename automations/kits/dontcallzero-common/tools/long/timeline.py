"""Long 1 — the frame-accurate edit decision list (Reel 1's rules, tools/reel/reel1_timeline.py, for 265 beats, 16:9).
- Every line at a natural CONTINUOUS pace: an answer 0.22 s after the last word, the same voice going on 0.30 s, inner
  voice after inner voice 0.32 s, a voice change between dialogue and V.O. 0.36 s, a scene change 0.50 s. Only the
  script's 5 marked pauses are longer: ⏸1 1.0 s before «دیدم» (102), ⏸2 the office's silence (106, a wordless beat
  of 2.2 s), ⏸3 0.8 s on Zero's knuckles (123, wordless), ⏸4 0.8 s before «…چی شده؟» (168), ⏸5 1.0 s inside 257.
- The picture of a beat is on screen exactly while its line is spoken: a cut sits 0.10 s before the next line's first
  syllable (1/30 s grid); a beat that opens on its marked pause cuts 0.10 s after the previous line; a wordless beat
  (exterior / insert with its sound / card) cuts in 0.30 s after the last word and holds its own time (HOLD).
- Subtitles: the script's English line, re-wrapped for 16:9 (<= 2 lines, <= 42 characters a line), on screen from the
  line's first syllable - 0.05 s to its last + 0.20 s (word-synced to the voice; held to the next one when the gap is
  < 0.5 s); V.O. in italics.
- Overlays: the fiction note (corner, cold open), the title + episode cards, the two CASE FILE cards, the episode-2
  card, the comment question, follow/subscribe, the end screen (IG + YT glyph handles + credit) and a small
  @dontcallzero watermark a few times (never in the first 60 s, never over a key reveal, clear of the subtitles).
- The DP move of every beat comes from the script's DP line (dp_of).
Writes <edit>/timeline.json. Pure stdlib. Usage: python3 timeline.py <edit dir>"""
import json
import math
import re
import sys
import wave
import array
from pathlib import Path

ED = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/Hub/dontcallzero/episodes/ep01-long/edit")
T = ED / "takes"
EP = ED.parent
FPS = 30
BEATS = json.loads((Path("/home/Hub/dontcallzero/episodes/ep01-long") / "beats.json").read_text())
BB = {b["g"]: b for b in BEATS["beats"]}
PIECES = {p["id"]: p for p in json.loads((T / "pieces.json").read_text())} if (T / "pieces.json").exists() else {}


def snap(t):
    return round(round(t * FPS) / FPS, 4)


def bounds(path, thr=-40.0, gap=0.2):
    w = wave.open(str(path)); sr, n = w.getframerate(), w.getnframes()
    a = array.array("h", w.readframes(n)); hop = sr // 100; on = []
    for i in range(0, len(a) - hop, hop):
        s = sum(v * v for v in a[i:i + hop]) / hop
        on.append(10 * math.log10(s / 32768.0 ** 2 + 1e-12) > thr)
    idx = [i for i, v in enumerate(on) if v]; isl, s0, last = [], None, None
    for i in idx:
        if s0 is None:
            s0 = i
        elif (i - last) * 0.01 > gap:
            isl.append([s0 * 0.01, (last + 1) * 0.01]); s0 = i
        last = i
    if s0 is not None:
        isl.append([s0 * 0.01, (last + 1) * 0.01])
    return n / sr, [[round(x, 2), round(y, 2)] for x, y in isl if y - x >= 0.06]


# wordless beats: how long the picture holds (s) = the approved script's own beat time (exteriors, inserts with their
# sound, cards long enough to read); except ⏸3 (123: the script's 0.8 s pause on Zero's knuckles -> 1.2 s picture)
# and ⏸2 (106: the office's silence, 3.0 s)
HOLD = {g: b["dur"] for g, b in BB.items()}
HOLD.update({123: 1.2, 106: 3.0})
PAUSE_BEFORE = {102: 1.00, 168: 0.80}          # ⏸1, ⏸4 (the beat opens on its pause)
INSIDE = {"L257b": 1.00}                       # ⏸5
END_BLACK = 1.5                                 # 257: the key click, then black
GAP_OVERRIDE = {}                               # beat -> gap before its first line (editor's notes)
SUBS_EN = {"L257a": "Three days to the mortgage.", "L257b": "Who do I call?"}


def is_vo(who):
    return who == "ZERO_VO"


def wrap(text, n=42):
    s = " ".join(x.strip() for x in text.split(" / "))
    if len(s) <= n:
        return s
    best = None
    for i, ch in enumerate(s):
        if ch == " ":
            a, b = s[:i], s[i + 1:]
            if len(a) <= n and len(b) <= n:
                sc = abs(len(a) - len(b)) - (6 if a.endswith((".", "?", "!", ",", "…", ":")) else 0)
                if best is None or sc < best[0]:
                    best = (sc, a + " / " + b)
    assert best, text
    return best[1]


DPN = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")


def dp_of(g):
    """the script's DP line -> a move: z (zoom start, end), c (anchor start, end), e (easing), snap/shake"""
    s = BB[g]["dp"].split("چرا")[0].translate(DPN)
    m = re.search(r"(\d+)\s*→\s*(\d+)", s)
    eyes = "چشم" in s or "عدسی" in s
    end_c = (0.5, 0.36) if eyes else (0.5, 0.45)
    if "اسنپ" in s:
        z1 = int(m.group(2)) / 100 if m else 1.08
        return {"z": [1.0, 1.0], "snap": {"dt": 0.15, "z": z1, "c": [0.5, 0.45], "frames": 5}, "e": "lin", "kind": "snap"}
    if "پول" in s and m:
        return {"z": [int(m.group(1)) / 100, int(m.group(2)) / 100], "c": [[0.5, 0.45], [0.5, 0.5]], "e": "lin", "kind": "pull"}
    if m:
        z0, z1 = int(m.group(1)) / 100, int(m.group(2)) / 100
        return {"z": [z0, z1], "c": [[0.5, 0.5], list(end_c)], "e": "in" if "نرم" in s else "lin", "kind": "push"}
    if "راک" in s:
        return {"z": [1.0, 1.05], "c": [[0.5, 0.5], [0.5, 0.42]], "e": "inout", "kind": "rack->push"}
    if "دریفت" in s or "پن" in s:
        return {"z": [1.06, 1.06], "c": [[0.45, 0.5], [0.55, 0.5]], "e": "inout", "kind": "drift"}
    if "تیلت" in s:
        up = "پایین" not in s.split("تیلت")[1][:20]
        return {"z": [1.06, 1.06], "c": [[0.5, 0.6], [0.5, 0.4]] if up else [[0.5, 0.4], [0.5, 0.6]], "e": "inout",
                "kind": "tilt"}
    if "کن" in s and "برنز" in s:
        return {"z": [1.0, 1.05], "c": [[0.47, 0.5], [0.53, 0.47]], "e": "lin", "kind": "kenburns"}
    out = {"z": [1.0, 1.0], "e": "lin", "kind": "static"}
    if "لرزش" in s:
        out["shake"] = 2
    return out


def main():
    beats, voices, vend, prev_vo, prev_scene, prev_spk = [], [], 0.0, None, None, None
    cursor = 0.0            # where the next beat may start (after a wordless hold)
    pending_wordless = False
    for g in range(1, 266):
        b = BB[g]
        pcs = sorted(p for p in PIECES if PIECES[p]["beat"] == g)
        if not pcs:          # wordless beat
            t0 = 0.0 if g == 1 else snap(max(cursor, vend + 0.30))
            beats.append({"beat": g, "scene": b["scene"], "t0": t0, "wordless": True, "hold": HOLD[g]})
            cursor = t0 + HOLD[g]
            pending_wordless = True
            prev_spk = None
            continue
        first = True
        for pid in pcs:
            p = PIECES[pid]
            L, isl = bounds(T / "chained" / f"{pid}.wav")
            s_in, s_out = isl[0][0], isl[-1][1]
            if first and pending_wordless:
                ss = cursor + 0.10
            elif not voices:
                ss = 0.40
            elif first and g in PAUSE_BEFORE:
                ss = vend + PAUSE_BEFORE[g]
            elif pid in INSIDE:
                ss = vend + INSIDE[pid]
            else:
                if g in GAP_OVERRIDE and first:
                    gap = GAP_OVERRIDE[g]
                elif b["scene"] != prev_scene:
                    gap = 0.50
                elif is_vo(p["who"]) and prev_vo:
                    gap = 0.32
                elif is_vo(p["who"]) != prev_vo:
                    gap = 0.36
                elif p.get("speaker") and p.get("speaker") == prev_spk:
                    gap = 0.30
                else:
                    gap = 0.22
                ss = vend + gap
            voices.append({"id": pid, "beat": g, "who": p["who"], "take": p["take"], "at": round(ss - s_in, 4),
                           "s0": round(ss, 4), "s1": round(ss - s_in + s_out, 4), "len": round(L, 3),
                           "islands": [[round(ss - s_in + x, 3), round(ss - s_in + y, 3)] for x, y in isl]})
            vend = ss - s_in + s_out
            prev_vo, prev_spk = is_vo(p["who"]), p.get("speaker") or p["who"]
            if first:
                if pending_wordless:
                    t0 = snap(cursor)
                elif g in PAUSE_BEFORE:
                    t0 = snap(voices[-2]["s1"] + 0.10)
                else:
                    t0 = snap(ss - 0.10)
                beats.append({"beat": g, "scene": b["scene"], "t0": t0, "wordless": False})
            first = False
        pending_wordless = False
        cursor = vend
        prev_scene = b["scene"]
        if g == 257:     # the key click 0.35 s after «به کی زنگ بزنم؟», then black; the next beat after the black
            cursor = vend + 0.35 + END_BLACK
            pending_wordless = True
        prev_scene = b["scene"]
    t_end = snap(beats[-1]["t0"] + beats[-1]["hold"])
    for i, bt in enumerate(beats):
        bt["t1"] = beats[i + 1]["t0"] if i + 1 < len(beats) else t_end
        bt["dur"] = round(bt["t1"] - bt["t0"], 4)
        pid = f"L{bt['beat']:03d}"
        bt["pic"] = pid
        bt["memory"] = bool(BB[bt["beat"]].get("again_of"))
        bt["dp"] = dp_of(bt["beat"])
        vs = [v for v in voices if v["beat"] == bt["beat"]]
        if vs:
            bt["line"] = [vs[0]["s0"], vs[-1]["s1"]]
            bt["overhang"] = round(max(0.0, bt["t0"] - vs[0]["s0"], vs[-1]["s1"] - bt["t1"]), 3)
    V = {v["id"]: v for v in voices}
    B = {b["beat"]: b for b in beats}
    B[257]["black_from"] = round(V["L257b"]["s1"] + 0.35, 3)
    # subtitles
    subs = []
    for v in voices:
        en = SUBS_EN.get(v["id"]) or BB[v["beat"]]["en"]
        if en.strip() in ("—", ""):
            continue
        subs.append({"id": v["id"], "beat": v["beat"], "text": wrap(en), "t0": round(v["s0"] - 0.05, 3),
                     "t1": round(v["s1"] + 0.20, 3), "vo": is_vo(v["who"])})
    for a, b2 in zip(subs, subs[1:]):
        if b2["t0"] - a["t1"] < 0.5:
            a["t1"] = round(b2["t0"] - 1 / FPS, 3)
        a["t1"] = min(a["t1"], B[a["beat"]]["t1"] + 0.4)
    # overlays (overlay ids = files of overlays.py)
    ov = [{"id": "fiction", "t0": 0.0, "t1": 2.6, "fin": 0.0, "fout": 0.3},
          {"id": "title", "t0": B[11]["t0"] + 0.25, "t1": B[11]["t1"], "fin": 0.35, "fout": 0.0},
          {"id": "episode", "t0": B[12]["t0"] + 0.15, "t1": B[12]["t1"] - 0.05, "fin": 0.3, "fout": 0.3},
          {"id": "case1", "t0": B[74]["t0"] + 0.25, "t1": B[74]["t1"], "fin": 0.3, "fout": 0.0},
          {"id": "case2", "t0": B[233]["t0"] + 0.25, "t1": B[233]["t1"], "fin": 0.3, "fout": 0.0},
          {"id": "ep2", "t0": B[261]["t0"] + 0.2, "t1": B[261]["t1"], "fin": 0.3, "fout": 0.0},
          {"id": "question", "t0": B[262]["t0"] + 0.2, "t1": B[262]["t1"], "fin": 0.3, "fout": 0.2},
          {"id": "follow", "t0": B[263]["t0"] + 0.2, "t1": B[263]["t1"], "fin": 0.3, "fout": 0.2},
          {"id": "endscreen", "t0": B[264]["t0"], "t1": t_end, "fin": 0.4, "fout": 0.0},
          {"id": "credit", "t0": B[265]["t0"] + 0.3, "t1": t_end, "fin": 0.6, "fout": 0.0}]
    # the watermark: ~every 4.5 min, never in the first 60 s, never over a key reveal / marked pause / card, 5 s
    avoid = set(range(1, 13)) | set(range(45, 53)) | set(range(95, 108)) | set(range(117, 126)) | \
        set(range(131, 138)) | set(range(159, 174)) | set(range(187, 197)) | set(range(232, 243)) | \
        set(range(244, 266)) | {74, 233}
    for target in (250.0, 490.0, 690.0):        # ~every 4 min
        for bt in beats:
            if bt["t0"] < target:
                continue
            span = [x for x in beats if x["t0"] < bt["t0"] + 5.6 and x["t1"] > bt["t0"]]
            if all(x["beat"] not in avoid for x in span):
                ov.append({"id": "watermark", "t0": round(bt["t0"] + 0.4, 3), "t1": round(bt["t0"] + 5.6, 3),
                           "fin": 0.6, "fout": 0.6, "alpha": 0.65})
                break
    chapters = []
    for s in BEATS["scenes"]:
        first = min((bt for bt in beats if bt["scene"] == s["n"]), key=lambda x: x["t0"])
        chapters.append({"scene": s["n"], "t0": first["t0"], "title_fa": s["title"]})
    json.dump({"t_end": t_end, "fps": FPS, "beats": beats, "voices": voices, "subs": subs, "overlays": ov,
               "chapters": chapters}, open(ED / "timeline.json", "w"), ensure_ascii=False, indent=1)
    gaps = [(voices[i + 1]["id"], round(voices[i + 1]["s0"] - voices[i]["s1"], 2)) for i in range(len(voices) - 1)]
    print("T_END", t_end, f"({int(t_end // 60)}:{t_end % 60:04.1f})", "voices", len(voices), "subs", len(subs))
    print("speech gaps > 0.6 s (wordless beats in between are not dialogue pauses):",
          [g for g in gaps if g[1] > 0.6])
    print("overhangs:", [(b["beat"], b["overhang"]) for b in beats if b.get("overhang", 0) > 0.05])
    print("watermarks:", [o["t0"] for o in ov if o["id"] == "watermark"])


if __name__ == "__main__":
    main()

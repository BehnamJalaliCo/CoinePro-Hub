"""EP01 reel 1 — the edit decision list. Places every voice piece at its natural pace (gaps 0.25-0.6 s, the boarded
beats longer), then cuts the pictures around the voices: dialogue shots hold 3.0-4.5 s (owner 12-08), V.O. may run
over a cut (J/L, named), shot 01 stays exactly 0.0-3.0. Writes timeline.json: shots, voices, subtitles, overlays and
every sound cue's second (the MUSIC / AMBIENCE / FOLEY fields of storyboards/ep01-reel01.md, moved with the edit).
Pure stdlib (wave + array). Usage: python3 build_timeline.py <takes dir> <out json> [--drop 07,...]"""
import array
import json
import math
import sys
import wave

TAKES, OUT = sys.argv[1], sys.argv[2]
DROP = set(sys.argv[sys.argv.index("--drop") + 1].split(",")) if "--drop" in sys.argv else set()


def speech_bounds(path, thr=-40.0):
    w = wave.open(path)
    sr, n = w.getframerate(), w.getnframes()
    a = array.array("h", w.readframes(n))
    hop = sr // 100
    on = []
    for i in range(0, len(a) - hop, hop):
        s = sum(v * v for v in a[i:i + hop]) / hop
        if 10 * math.log10(s / 32768.0 ** 2 + 1e-12) > thr:
            on.append(i)
    L = n / sr
    if not on:
        return L, 0.0, L
    return L, on[0] / sr, (on[-1] + hop) / sr


# shot -> (pieces [(id, gap after previous speech end, or "at": offset after the shot's cut)], hold rules)
# kind: D = dialogue (hold 3.0-4.5), V = V.O. (3.0, its line may run over the cut), F = fixed length
PLAN = [
    ("01", "F", [("E1x", {"at": 0.30}), ("E1", {"at": 1.20})], {"len": 3.0}),
    ("02", "D", [("E2", {"gap": 0.30})], {"lcut": 1.0}),           # L-cut: his line ends over Zero's silent face
    ("03", "D", [("Z3x", {"gap": 0.28}), ("Z3", {"gap": 0.05})], {"cut_on_end": True}),  # cut on «الیس»
    ("04", "D", [("Z4", {"gap": 0.75})], {"tail": 0.15}),          # >= 0.7 s room tone (buzz 5) before «بعضی»
    ("05", "D", [("E5", {"gap": 0.40})], {"tail": 0.55}),          # then the sub hit and room tone to the cut
    ("06", "V", [("V06a", {"at": 0.60}), ("V06b", {"gap": 0.25}), ("V06c", {"gap": 0.35})], {"len": 3.0}),
    ("07", "V", [("V07a", {"gap": 0.35}), ("V07b", {"gap": 0.30})], {"len": 3.0}),
    ("08", "V", [("V08a", {"gap": 0.30, "min_at": 0.15}), ("V08b", {"gap": 0.25})], {"tail": 0.35}),
    ("09", "D", [("B9", {"gap": 0.45, "min_at": -0.7})], {"max": 4.5}),
    ("10", "D", [("Z10", {"gap": -0.15, "min_at": -9})], {"max": 4.5}),           # chuckle under Zero's breath (0.3 s overlap max)
    ("11", "D", [("Z11", {"gap": 0.35})], {"tail": 0.20}),
    ("12", "V", [("V12", {"gap": 0.45})], {"tail": 1.65}),         # «گری.» + the GRAY sting, the room breathes
    ("13", "V", [("V13a", {"at": 0.45}), ("V13b", {"gap": 0.40})], {"tail": 0.30}),
    ("14", "D", [("B14", {"gap": 0.35})], {"tail": 0.20}),
    ("15", "D", [("B15", {"at": 0.90})], {"tail": 0.20}),          # the key click at +0.4, then «تو هیچی ندیدی»
    ("16", "D", [("Z16", {"at": 0.85, "gap": 0.80})], {"tail": 0.6}),  # BB-grade 0.8 s room tone before «دیدم»
    ("17", "D", [("B17", {"gap": 0.40})], {"tail": 0.30}),
    ("18", "D", [("Z18a", {"gap": 0.35, "min_at": -9}), ("Z18b", {"gap": 0.40}), ("Z18c", {"gap": 0.30})], {"max": 4.5}),
    ("19", "D", [("B19", {"gap": 0.30})], {"tail": 0.50}),
    ("20", "V", [("V20a", {"gap": 0.50, "min_at": -0.3}), ("V20b", {"gap": 0.40})], {"tail": 0.25}),
    ("21", "D", [("E21a", {"at": 0.30}), ("E21b", {"gap": 0.35})], {"tail": 0.15}),
    ("22", "D", [("Z22", {"gap": 0.55})], {"tail": 0.35}),          # the tiny pause before the lie
    ("23", "D", [("R23", {"gap": 0.35, "min_at": -9})], {"tail": 0.20}),
    ("24", "V", [("V24a", {"at": 0.35}), ("V24b", {"gap": 0.35})], {"tail": 0.25}),
    ("25", "V", [("V25a", {"gap": 0.35, "min_at": -0.4}), ("V25b", {"gap": 0.50})], {"tail": 0.35}),
    ("26", "D", [("M26", {"at": 0.70})], {"tail": 0.40}),
    ("27", "D", [("Z27a", {"gap": 0.65, "min_at": -0.5}), ("Z27b", {"gap": 0.35})], {"max": 4.5, "tail": 0.2}),
    ("28", "D", [("M28", {"gap": 0.30})], {"tail": 0.35}),
    ("29", "V", [("V29a", {"gap": 0.55, "min_at": -0.5}), ("V29b", {"gap": 0.30}), ("V29c", {"gap": 0.45})], {"tail": 0.20}),
    ("30", "E", [], {"endcard": 3.7}),
]
PLAN = [p for p in PLAN if p[0] not in DROP]

SUBS = {  # board subtitles (" / " = line break), the pieces they cover, V.O. = italics
    "E1": "Forty-seven million dollars / in dirty money.", "E2": "…and a phone nobody / has the number to.",
    "Z3": "Don't answer it, Ellis.", "Z4": "Some voices… / can't be unheard.", "E5": "Your wife's behind / that glass, Zero.",
    "V06a+V06b+V06c": "Agua Limpia. 'Clean water.' / In the middle of a desert.",
    "V07a+V07b": "For nineteen years, / I hunted dirty money.", "V08a+V08b": "And one morning… / I found it.",
    "B9": "Morning, Zero. Zero mistakes, / zero promotions.", "Z10": "Forty-seven deposits. / All just under ten grand.",
    "Z11": "Money is never / this polite.", "V12": "Gray.", "V13a+V13b": "Sunday Table Pies. / The most loved man in town.",
    "B14": "Gray is this bank's / biggest client.", "B15": "You saw nothing.", "Z16": "I saw it.",
    "B17": "Then don't come in tomorrow.", "Z18a+Z18b+Z18c": "Boris… nineteen years. / I have a family.",
    "B19": "Everybody does.", "V20a+V20b": "One box. / I didn't tell Eva.",
    "E21a+E21b": "Mortgage is due in three days. / Will we make it?", "Z22": "We'll make it.", "R23": "Dad… / you're my hero.",
    "V24a+V24b": "Boris deleted the file. / I kept a copy.", "V25a+V25b": "One account belonged / to a kid. Max.",
    "M26": "Who the hell are you?", "Z27a+Z27b": "You rented out your account? / You rented a cell too.",
    "M28": "They only paid me / three hundred bucks!", "V29a+V29b+V29c": "A cop… or a king. / Who do I call?",
}

who = {p["id"]: p["who"] for p in json.load(open(f"{TAKES}/pieces.json"))}
B = {pid: speech_bounds(f"{TAKES}/chained/{pid}.wav") for pid in who}
shots, voices = [], []
t, vend = 0.0, 0.0
for sid, kind, pieces, rule in PLAN:
    t0 = t
    for k, (pid, r) in enumerate(pieces):
        L, s0, s1 = B[pid]
        if k == 0 and "at" not in r and "min_at" not in r:
            r = {**r, "min_at": 0.15 if kind == "D" else 0.0}  # a shot's first line starts in its own picture
        if "at" in r and "gap" not in r:
            ss = t0 + r["at"]
        else:
            ss = vend + r.get("gap", 0.35)
            if "at" in r:
                ss = max(ss, t0 + r["at"])
            ss = max(ss, t0 + r.get("min_at", -9))
        voices.append({"id": pid, "shot": sid, "who": who[pid], "at": round(ss - s0, 3), "s0": round(ss, 3),
                       "s1": round(ss - s0 + s1, 3), "len": round(L, 3)})
        vend = ss - s0 + s1
    if kind == "F":
        t1 = t0 + rule["len"]
    elif kind == "E":   # the last shot: 3.0 s at least, and the end card's ~4 s after the last line
        t1 = max(t0 + 3.0, vend + 0.25 + rule["endcard"])
    elif kind == "V":
        last = voices[-1]["s1"] if pieces else t0
        t1 = t0 + max(rule.get("len", 3.0), min(rule.get("max", 4.5), last + rule.get("tail", -9) - t0))
    else:
        last = voices[-1]["s1"]
        if rule.get("cut_on_end"):
            t1 = max(t0 + 3.0, last)
        elif "lcut" in rule:
            t1 = t0 + max(3.0, min(4.5, last - rule["lcut"] - t0))
        else:
            t1 = t0 + max(3.0, min(rule.get("max", 4.5), last + rule.get("tail", 0.3) - t0))
    shots.append({"id": sid, "t0": round(t0, 3), "t1": round(t1, 3), "dur": round(t1 - t0, 3), "kind": kind})
    t = t1
T_END = t
S = {s["id"]: s for s in shots}
V = {v["id"]: v for v in voices}

subs = []
for k, text in SUBS.items():
    ids = [i for i in k.split("+") if i in V]
    if not ids:
        continue
    subs.append({"text": text, "t0": round(V[ids[0]]["s0"] - 0.08, 3), "t1": round(V[ids[-1]]["s1"] + 0.30, 3),
                 "vo": who[ids[0]] == "ZERO_VO", "pieces": ids})
subs.sort(key=lambda s: s["t0"])
for a, b in zip(subs, subs[1:]):
    a["t1"] = round(min(max(a["t1"], a["t0"] + 1.0), b["t0"] - 0.06), 3)
subs[-1]["t1"] = round(max(subs[-1]["t1"], subs[-1]["t0"] + 1.0), 3)

end_t0 = round(max(V["V29c"]["s1"] + 0.25, T_END - 4.2), 3)
subs[-1]["t1"] = min(subs[-1]["t1"], end_t0 - 0.05)
over = [
    {"id": "fiction", "t0": 0.0, "t1": 1.5, "fin": 0.0, "fout": 0.25},
    {"id": "hook", "t0": 0.0, "t1": S["06"]["t0"] - 0.1, "fin": 0.0, "fout": 0.25},
    {"id": "title", "t0": S["06"]["t0"] + 0.2, "t1": S["06"]["t0"] + 1.65, "fin": 0.12, "fout": 0.2},
    {"id": "days", "t0": S["06"]["t0"] + 1.70, "t1": S["06"]["t1"] - 0.05, "fin": 0.2, "fout": 0.2},
    {"id": "casefile", "t0": S["11"]["t0"] + 0.5, "t1": S["11"]["t0"] + 4.5, "fin": 0.25, "fout": 0.3},
    {"id": "endcard", "t0": end_t0, "t1": T_END, "fin": 0.35, "fout": 0.0},
]

# ---- sound cues (seconds on the edit), from the shot blocks' MUSIC / AMBIENCE / FOLEY fields
c = {}
c["buzz"] = [[0.0, 2, -12], [V["E2"]["s0"] + 0.9, 1, -25], [V["E2"]["s1"] + 0.05, 1, -20],
             [V["Z3"]["s1"] + 0.22, 1, -20]]
c["creak"] = S["02"]["t0"] + 1.4
c["cuff_tap"] = V["Z3x"]["s0"] - 0.12
c["sub_hit"] = V["E5"]["s1"] + 0.12
c["room_cut"] = c["sub_hit"]
c["title_hit"] = S["06"]["t0"] + 0.2
c["dawn"] = [S["06"]["t0"] - 0.35, S["08"]["t0"] if "07" in DROP else S["07"]["t0"]]
c["train"] = S["06"]["t0"] + 1.3
bank_first = S["07"]["t0"] if "07" in S else S["08"]["t0"]
c["bank610"] = [bank_first - 0.35, S["09"]["t0"]]
c["keys"] = [bank_first + x for x in (0.4, 0.62, 0.78, 1.3, 1.46, 2.1, 2.25)]
c["blips"] = [V["V08a"]["s1"] + 0.05 + 0.07 * i for i in range(4)]
c["m1"] = V["V08b"]["s0"] - 0.05
c["m1_kill"] = S["09"]["t0"] + 0.4
c["bank9"] = ([[S["09"]["t0"] - 0.3, S["13"]["t0"]], [S["14"]["t0"] - 0.3, S["20"]["t0"]]] if "13" in S
              else [[S["09"]["t0"] - 0.3, S["20"]["t0"]]])
c["far_ring"] = S["09"]["t0"] + 0.8
b9 = V["B9"]
c["knocks"] = [b9["at"] + 2.08 / 1.06 + d for d in (0.02, 0.16, 0.30)]
c["squeak"] = S["10"]["t0"] + 0.1
c["card"] = over[4]["t0"]
c["sting"] = V["V12"]["s1"] + 0.05
c["clock"] = [bank_first + 0.25, S["15"]["t0"] + 0.4]   # 1 Hz, stops on the key click
c["clock_up"] = [[S["12"]["t0"], 4], [S["14"]["t0"], 6]]
c["rustle"] = S["12"]["t0"] + 0.2
if "13" in S:
    c["cafe"] = [S["13"]["t0"] - 0.3, S["14"]["t0"]]
    c["door_bell"] = S["13"]["t0"] + 0.25
    c["box_slide"] = S["13"]["t0"] + 1.2
c["walla_dip"] = [S["14"]["t0"] + 0.2, S["15"]["t0"]]
c["thump"] = S["14"]["t0"] + 0.45
c["key_click"] = S["15"]["t0"] + 0.4
c["silence_after_key"] = [S["15"]["t0"] + 0.4, S["17"]["t0"]]
c["printer"] = S["16"]["t0"] + 0.4
c["silk"] = S["17"]["t0"] + 0.35
c["ring_stop"] = [S["17"]["t0"] - 0.2, S["17"]["t0"] + 0.9]
c["wheels"] = S["18"]["t0"] + 0.25
c["drone"] = [V["Z18c"]["s0"] + 0.35, S["21"]["t0"]]
c["steps"] = [S["19"]["t0"] + 0.1, S["20"]["t0"]]
c["snicker"] = V["B19"]["s1"] + 0.35
c["lot"] = [S["20"]["t0"] - 0.3, S["21"]["t0"]]
c["asphalt"] = [S["20"]["t0"] + 0.15, S["21"]["t0"] - 0.2]
c["box_creak"] = S["20"]["t0"] + 1.1
c["kitchen"] = [S["21"]["t0"] - 0.4, S["24"]["t0"]]
c["family"] = [S["21"]["t0"] + 0.3, V["Z22"]["s0"] - 0.4, V["Z22"]["s1"] + 0.15, V["R23"]["s1"] - 1.0, S["24"]["t0"]]
c["pen"] = V["E21a"]["s1"] + 0.12
c["hug"] = S["23"]["t0"] + 0.15
c["garage"] = [S["24"]["t0"] - 0.35, S["26"]["t0"]]
c["frame_click"] = S["24"]["t0"] + 0.2
c["tape"] = S["24"]["t0"] + 0.55
c["m3"] = V["V24b"]["s0"] - 0.05
c["m3_out"] = S["26"]["t0"] - 0.3
c["usb"] = S["25"]["t0"] + 0.25
c["ping"] = V["V25b"]["s0"] + 0.0
c["laund"] = [S["26"]["t0"] - 0.35, S["29"]["t0"]]
c["chime"] = S["26"]["t0"] + 0.15
c["cash"] = [S["26"]["t0"] + 0.55, S["28"]["t0"] + 0.5]
c["washer_end"] = V["Z27a"]["s0"] - 0.62
c["sneakers"] = S["28"]["t0"] + 0.12
c["pulse"] = [V["M28"]["s0"] + 0.1, T_END]
c["car"] = [S["29"]["t0"] - 0.35, T_END]
c["hinge"] = S["29"]["t0"] + 0.2
c["riser"] = [S["29"]["t0"], T_END]
c["theme"] = V["V29c"]["s0"] - 0.6
c["keypad"] = S["30"]["t0"] + 0.2
c["dial"] = [S["30"]["t0"] + 0.45, T_END - 1.55]
c["end_buzz"] = T_END - 1.4
c["end"] = T_END

json.dump({"t_end": round(T_END, 3), "drop": sorted(DROP), "shots": shots, "voices": voices, "subs": subs,
           "overlays": over, "cues": {k: (round(v, 3) if isinstance(v, float) else v) for k, v in c.items()}},
          open(OUT, "w"), ensure_ascii=False, indent=1)
print("T_END", round(T_END, 2), "drop", sorted(DROP))
for s in shots:
    vs = [v["id"] for v in voices if v["shot"] == s["id"]]
    print(s["id"], s["kind"], s["t0"], s["t1"], s["dur"], vs)

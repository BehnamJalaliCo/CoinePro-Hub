"""Reel 1 / Short 1 (approved script, 26 beats) — the frame-accurate edit decision list.
Every line is placed at a natural, CONTINUOUS pace: speech-to-speech gaps 0.16-0.30 s inside a scene, <= 0.55 s on a
scene change; only the 3 marked pauses are longer (⏸1 1.0 s before «دیدم», ⏸2 0.8 s before «…چی شده؟», ⏸3 1.0 s inside
beat 26). The picture of each beat is on screen exactly while its line is spoken: a cut sits 0.10 s before the next
line's first syllable (on the 1/30 s grid), except where the beat itself opens with its marked pause (10, 22): there
the cut lands 0.10 s after the previous line's last syllable, so the pause plays on the listener's face.
Writes timeline.json: beats (picture, t0, t1), voices (at / s0 / s1 / islands), subs, overlays and every sound cue.
Pure stdlib. Usage: python3 reel1_timeline.py <takes dir> <out json>"""
import array
import json
import math
import sys
import wave

TAKES, OUT = sys.argv[1], sys.argv[2]
FPS = 30
END_CARD = 4.0


def snap(t):
    return round(round(t * FPS) / FPS, 4)


def bounds(path, thr=-40.0, gap=0.2):
    w = wave.open(path)
    sr, n = w.getframerate(), w.getnframes()
    a = array.array("h", w.readframes(n))
    hop = sr // 100
    on = []
    for i in range(0, len(a) - hop, hop):
        s = sum(v * v for v in a[i:i + hop]) / hop
        on.append(10 * math.log10(s / 32768.0 ** 2 + 1e-12) > thr)
    idx = [i for i, v in enumerate(on) if v]
    isl, s0, last = [], None, None
    for i in idx:
        if s0 is None:
            s0 = i
        elif (i - last) * 0.01 > gap:
            isl.append([s0 * 0.01, (last + 1) * 0.01]); s0 = i
        last = i
    if s0 is not None:
        isl.append([s0 * 0.01, (last + 1) * 0.01])
    isl = [[round(x, 2), round(y, 2)] for x, y in isl if y - x >= 0.06]
    return n / sr, isl


# beat: picture, pieces with the gap BEFORE each (speech end of the previous line -> this speech start)
BEATS = [
    (1, "N1", [("V01", 0.40)]),          # first syllable at 0.40 s (after the first frame + the room)
    (2, "s07", [("V02", 0.28)]),
    (3, "s09", [("B03", 0.30)]),         # dawn -> 9 a.m.
    (4, "s10", [("Z04", 0.20)]),         # answers over the tail of Boris's laugh
    (5, "s08", [("Z05", 0.22)]),
    (6, "s12", [("Z06", 0.22)]),
    (7, "s13", [("B07", 0.24)]),
    (8, "s14", [("B08", 0.26)]),
    (9, "s15", [("B09", 0.22)]),
    (10, "s16", [("Z10", 1.00)]),        # ⏸1 (1 s) — then «دیدم»
    (11, "s17", [("B11", 0.18)]),
    (12, "s18", [("Z12", 0.22)]),
    (13, "s19", [("B13", 0.18)]),
    (14, "s20", [("V14", 0.45)]),        # bank -> parking lot
    (15, "N2", [("G15", 0.40)]),
    (16, "N3", [("Z16", 0.22)]),
    (17, "N4", [("G17", 0.26)]),
    (18, "N5", [("G18", 0.28)]),
    (19, "s21", [("E19", 0.50)]),        # parking lot -> kitchen
    (20, "s22", [("Z20", 0.16)]),        # the lie comes at once (the ease gives it away)
    (21, "N6", [("L21", 0.30)]),
    (22, "N7", [("Z22", 0.80)]),         # ⏸2 (0.8 s) — «…چی شده؟»
    (23, "N8", [("L23", 0.20)]),
    (24, "s24", [("V24", 0.50)]),        # kitchen -> garage
    (25, "s29", [("V25", 0.45)]),        # garage -> car
    (26, "s30", [("V26a", 0.30), ("V26b", 1.00)]),   # ⏸3 (1 s) inside the beat
]
PAUSE_BEATS = {10, 22}
SUBS = {  # the script's English subtitles (" / " = the 2-line break), per piece
    "V01": "This morning I found out / my bank launders dirty money.",
    "V02": "19 years catching dirty money, / still waiting on one promotion.",
    "B03": "Morning, Zero! Zero mistakes… / zero promotions!",
    "Z04": "Laugh, Boris. / But first, look at this.",
    "Z05": "47 deposits, all just under / ten grand… so nobody notices.",
    "Z06": "And it all goes to one man: / Gray.",
    "B07": "Gray? Sunday Table Pies? / The most loved man in town?",
    "B08": "And this bank's biggest client, / Zero.",
    "B09": "You saw nothing.",
    "Z10": "I saw it.",
    "B11": "Then don't come in tomorrow.",
    "Z12": "Boris… nineteen years. / I have a family.",
    "B13": "Everybody does.",
    "V14": "Nineteen years… / one cardboard box.",
    "G15": "Mr. Zero. I hear you saw / something today.",
    "Z16": "I didn't see anything.",
    "G17": "Good. If anything comes back / to you, let me know.",
    "G18": "I never hurry.",
    "E19": "Mortgage is due in three days. / Will we make it?",
    "Z20": "We'll make it.",
    "L21": "Hey, brother-in-law! Heard what / happened at your bank today?",
    "Z22": "…What happened?",
    "L23": "Tip came in: Cordero launders. / Saw anything? Call me first.",
    "V24": "I saw it. Boris deleted it… / but I kept a copy.",
    "V25": "Ellis… or Gray. / The law… or the money.",
    "V26a": "Three days to the mortgage.",
    "V26b": "Who do I call?",
}
for k, s in SUBS.items():
    ls = s.split(" / ")
    assert len(ls) <= 2 and all(len(x) <= 32 for x in ls), (k, s)

who = {p["id"]: p["who"] for p in json.load(open(f"{TAKES}/pieces.json"))}
voices, beats = [], []
vend = 0.0
for b, pic, pieces in BEATS:
    for pid, gap in pieces:
        L, isl = bounds(f"{TAKES}/chained/{pid}.wav")
        s_in, s_out = isl[0][0], isl[-1][1]
        ss = (gap if b == 1 else vend + gap)
        voices.append({"id": pid, "beat": b, "who": who[pid], "at": round(ss - s_in, 4), "s0": round(ss, 4),
                       "s1": round(ss - s_in + s_out, 4), "len": round(L, 3),
                       "islands": [[round(ss - s_in + x, 3), round(ss - s_in + y, 3)] for x, y in isl]})
        vend = ss - s_in + s_out
V = {v["id"]: v for v in voices}
first = {}
lastv = {}
for v in voices:
    first.setdefault(v["beat"], v)
    lastv[v["beat"]] = v
t_end = snap(V["V26b"]["s1"] + 0.45 + END_CARD)
for i, (b, pic, _) in enumerate(BEATS):
    if b == 1:
        t0 = 0.0
    elif b in PAUSE_BEATS:
        t0 = snap(lastv[b - 1]["s1"] + 0.10)
    else:
        t0 = snap(first[b]["s0"] - 0.10)
    beats.append({"beat": b, "pic": pic, "t0": t0})
for i, bt in enumerate(beats):
    bt["t1"] = beats[i + 1]["t0"] if i + 1 < len(beats) else t_end
    bt["dur"] = round(bt["t1"] - bt["t0"], 4)
    # the picture is on screen while its line is spoken (L/J overhang reported, must be <= 0.3 s)
    v0, v1 = first[bt["beat"]], lastv[bt["beat"]]
    bt["line"] = [v0["s0"], v1["s1"]]
    bt["overhang"] = round(max(0.0, bt["t0"] - v0["s0"], v1["s1"] - bt["t1"]), 3)
B = {bt["beat"]: bt for bt in beats}

# subtitles: from the line's first syllable - 0.05 to its last + 0.20, held to the next one when the gap is < 0.7 s
subs = []
for v in voices:
    subs.append({"id": v["id"], "text": SUBS[v["id"]], "t0": round(v["s0"] - 0.05, 3), "t1": round(v["s1"] + 0.20, 3),
                 "vo": v["who"] == "ZERO_VO"})
for a, b2 in zip(subs, subs[1:]):
    if b2["t0"] - a["t1"] < 0.5:
        a["t1"] = round(b2["t0"] - 1 / FPS, 3)
end_t0 = snap(t_end - END_CARD)
subs[-1]["t1"] = min(subs[-1]["t1"], end_t0)
over = [{"id": "fiction", "t0": 0.0, "t1": 2.0, "fin": 0.0, "fout": 0.25},
        {"id": "endcard", "t0": end_t0, "t1": t_end, "fin": 0.30, "fout": 0.0}]


def isl(pid, k):  # k-th speech island of a piece (negative = from the end)
    return V[pid]["islands"][k]


c = {"t_end": t_end}
# --- beds: one per location, changing exactly on the scene cut (20-30 ms crossfade)
c["beds"] = [["bank_dawn", 0.0, B[3]["t0"]], ["bank_9am", B[3]["t0"], B[14]["t0"]], ["lot", B[14]["t0"], B[19]["t0"]],
             ["kitchen", B[19]["t0"], B[24]["t0"]], ["garage", B[24]["t0"], B[25]["t0"]], ["car", B[25]["t0"], t_end]]
# --- foley on the action frames
c["fx"] = [
    ["blips", B[1]["t0"] + 0.10],                    # the red dots in his lenses
    ["keys", B[2]["t0"] + 0.15],                     # alone at the keyboard
    ["knock", B[3]["t0"] + 0.05],                    # Boris leans on the partition
    ["far_ring", B[3]["t0"] + 1.6],
    ["squeak", B[4]["t0"] + 0.03],                   # the monitor turns
    ["blips", B[5]["t0"] + 0.08],                    # 47 deposits light up
    ["rustle", B[6]["t0"] + 0.03],                   # the folder, the finger on the photo
    ["thump", B[8]["t0"] + 0.04],                    # Boris's palm flat on the desk
    ["key_click", B[9]["t0"] + 0.06],                # the delete key (+ the screen goes grey; the clock stops)
    ["silk", B[11]["t0"] + 0.08],                    # the tie knot
    ["wheels", B[12]["t0"] + 0.03],                  # half-rising from the chair
    ["steps", B[13]["t0"] + 0.05, B[14]["t0"]],      # Boris walks away (carpet)
    ["asphalt", B[14]["t0"] + 0.05, B[15]["t0"]],    # Zero walks with the box
    ["box_creak", B[14]["t0"] + 0.9],
    ["car_door", B[15]["t0"] + 0.04],                # Gray's sedan door shuts
    ["box_creak", B[16]["t0"] + 0.10],               # the box held tight
    ["card", B[17]["t0"] + 0.28],                    # the card lands on the frame
    ["pen", B[19]["t0"] + 0.06],
    ["door", B[21]["t0"] + 0.02],                    # the back door swings in
    ["bottles", B[21]["t0"] + 0.30],
    ["card_slide", B[23]["t0"] + 0.06],              # Ellis slides the card
    ["bottle_down", B[23]["t0"] + 0.9],
    ["frame_click", B[24]["t0"] + 0.06], ["tape", B[24]["t0"] + 0.45],
    ["phone_hinge", B[25]["t0"] + 0.06],            # the flip phone opens
    ["keypad", round(V["V26b"]["s1"] + 0.35, 3)],    # the button: the end sting lands here
]
c["clock_bank"] = [0.25, B[9]["t0"] + 0.06]          # 1 Hz from the first frame; STOPS on the delete key
c["clock_kitchen"] = [B[19]["t0"] + 0.2, B[24]["t0"]]
c["walla"] = [B[3]["t0"], B[14]["t0"]]
c["walla_dip"] = [B[8]["t0"], B[11]["t0"]]           # threat = quieter: the office dips
c["room_only"] = [B[9]["t0"] + 0.06, B[11]["t0"]]    # after the delete: room tone only, through ⏸1 and «دیدم»
# --- music (score): late in, early out
c["seed"] = [B[1]["t0"] + 0.9, B[3]["t0"]]           # the discovery: THE DIAL notes 1-2, low, pp; out at the bank cut
c["gray_sting"] = isl("Z06", -1)[0]                  # lands ON the name «گری»
c["drone"] = [isl("Z12", -1)[0], V["G15"]["s0"]]     # from «خانواده»; hard cut on Gray's first word
c["gray_fall"] = V["G18"]["s0"]                      # D -> C# under «من هیچ‌وقت عجله نمی‌کنم», no melody
c["family"] = [V["E19"]["s0"], V["Z20"]["s0"] - 0.25]  # the figure under Eva, out before the lie
c["copy"] = isl("V24", -1)[0]                        # THE DIAL notes 1-3 on «ولی من کپی‌شو دارم»
c["theme"] = V["V26b"]["s0"]                         # all four notes, for the first time, under «به کی زنگ بزنم؟»
c["pulse"] = [V["V26a"]["s0"], V["V26b"]["s1"] + 0.35]
c["riser"] = [V["V26b"]["s0"] - 1.2, V["V26b"]["s1"] + 0.35]
c["end_sting"] = round(V["V26b"]["s1"] + 0.35, 3)    # the key click; music hard-cut to silence right after
c["end_buzz"] = [end_t0 + 0.4, t_end - 0.45]          # the series' sound under the end card: the phone buzz only

json.dump({"t_end": t_end, "fps": FPS, "beats": beats, "voices": voices, "subs": subs, "overlays": over, "cues": c},
          open(OUT, "w"), ensure_ascii=False, indent=1)
print("T_END", t_end)
gaps = []
for a, b2 in zip(voices, voices[1:]):
    gaps.append(round(b2["s0"] - a["s1"], 2))
print("speech gaps > 0.6:", [(voices[i + 1]["id"], g) for i, g in enumerate(gaps) if g > 0.6])
for bt in beats:
    print(bt["beat"], bt["pic"], bt["t0"], bt["t1"], bt["dur"], "line", bt["line"], "overhang", bt["overhang"])

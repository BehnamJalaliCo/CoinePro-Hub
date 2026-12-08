"""Reel 1 / Short 1 — the full sound mix on the frame-accurate timeline (reel1_timeline.py). api image (numpy).
DX = the chained lines (level per TAKE, -20 dBFS speech; a whisper stays a whisper), placed to the sample.
AMB = one bed per location, switching EXACTLY on the scene cut (25 ms crossfade, no pre-lap), -6 dB under speech;
after the delete key the bank falls to room tone only (⏸1 + «دیدم»).
FX = foley on the action frames (timeline cues), the bank clock that STOPS on the delete key.
MX = our own synthesised score (sfx.py): SEED (the discovery, THE DIAL notes 1-2), the GRAY sting ON the name, the
DRONE from «خانواده» hard-cut on Gray's first word, Gray's minor-second fall under «من هیچ‌وقت عجله نمی‌کنم», FAMILY
under Eva (out before the lie), COPY (notes 1-3), THEME (all four notes, the first time) + PULSE + RISER under
«به کی زنگ بزنم؟», then the END STING on the key click and a hard cut to silence; under the end card only the phone buzz.
Music ducks -18 dB under speech (low drones -16); stings are not ducked. Writes <edit>/mix/premix.wav + 4 stems +
plan.out.json (dx events, hard-cut gate). Usage: python reel1_mix.py <edit dir>"""
import json
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/vc")
import voice_clean as VC  # noqa: E402
from sfx import (SR, R, band, bowed, bulb, car_hush, cicadas, click, clock_tick, creak, crickets, db, env,  # noqa: E402
                 fridge, heartbeat, heat_hiss, highway, hum, hvac, key_tap, knock, norm, note, phone_buzz,
                 phone_ring_far, pluck, pulse_synth, rc, reverb, riser, rustle, simmer, sodium, squeak, sub_hit, t_,
                 tape_peel, thump, vacuum, walla, wheels, whoosh, blip, ping)

E = sys.argv[1]
T = json.load(open(f"{E}/timeline.json"))
C = T["cues"]
B = {b["beat"]: b for b in T["beats"]}
V = {v["id"]: v for v in T["voices"]}
T_END = T["t_end"]
N = int(round(T_END * SR))
DX, MX, AMB, FX, STG = (np.zeros((N, 2)) for _ in range(5))
OUT = f"{E}/mix"
os.makedirs(OUT, exist_ok=True)
END_HIT = C["end_sting"]


def rd(p):
    with wave.open(p) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768.0


def place(bus, x, t, gain_db=0.0, pan=0.0, width=0.0):
    i = int(round(t * SR)); x = np.asarray(x, float) * db(gain_db)
    a = (pan + 1) * np.pi / 4; l, r = np.cos(a) * x, np.sin(a) * x
    if width > 0:
        d = int(width * 0.012 * SR)
        l = np.concatenate([l, np.zeros(d)]); r = np.concatenate([np.zeros(d), r])
    if i < 0:
        l, r = l[-i:], r[-i:]; i = 0
    if i >= N or len(l) == 0:
        return
    l, r = l[: N - i], r[: N - i]
    bus[i:i + len(l), 0] += l; bus[i:i + len(r), 1] += r


def bed(x_fn, t0, t1, gain, fi=0.025, fo=0.025, pan=0.0, width=1.0):
    """a bed only while its place is on screen; the switch sits ON the cut (25 ms crossfade centred on it)"""
    a, b = max(0.0, t0 - fi / 2), min(T_END, t1 + fo / 2)
    n = int((b - a) * SR)
    if n > 0:
        place(AMB, x_fn(n) * env(n, fi, fo), a, gain, pan=pan, width=width)


def add(buf, x, t):
    i = int(t * SR)
    if i < len(buf):
        buf[i:i + len(x)] += x[: len(buf) - i]


def cut_at(x, t_rel, rel=0.02):  # hard music cut (20 ms release) — never mid-waveform
    k = int(t_rel * SR)
    if 0 < k < len(x):
        r = int(rel * SR); x = x[: k + r].copy(); x[k:k + r] *= rc(r)[::-1][: len(x) - k]
    return x


# ------------------------------------------------------------------------------ DX: the lines
pieces = {p["id"]: p for p in json.load(open(f"{E}/takes/pieces.json"))}


def speech_frames(x):
    n = int(0.01 * SR); f = x[: len(x) // n * n].reshape(-1, n); e = (f ** 2).mean(1)
    return e[10 * np.log10(e + 1e-12) > -40]


take_db = {}
for tk in {p["take"] for p in pieces.values()}:
    fr = np.concatenate([speech_frames(rd(f"{E}/takes/chained/{i}.wav")) for i, p in pieces.items() if p["take"] == tk])
    take_db[tk] = 10 * np.log10(fr.mean() + 1e-12)
# V.O. takes are single lines: level them as ONE inner voice (the mean of all V.O. takes), so no line jumps
vo_takes = [tk for tk in take_db if tk.startswith("V")]
vo_db = float(np.mean([take_db[t] for t in vo_takes]))
OFFS = {"VO": -1.0, "BANK": 0.0, "LOT": -0.5, "KITA": -0.5, "KITB": 0.0}
PAN = {"B03": 0.12, "B07": 0.08, "B08": 0.08, "B09": 0.05, "B11": 0.08, "B13": -0.2, "G15": 0.1, "G17": 0.1,
       "G18": 0.08, "L21": 0.1, "L23": 0.05}
GAIN = {"B13": -2.0}   # «همه دارن» tossed over the shoulder, walking away
events, spans = [], []
for v in T["voices"]:
    x = rd(f"{E}/takes/chained/{v['id']}.wav")
    tk = pieces[v["id"]]["take"]
    base = vo_db if tk in vo_takes else take_db[tk]
    g = -20.0 + OFFS["VO" if tk in vo_takes else tk] - base + GAIN.get(v["id"], 0.0)
    place(DX, x, v["at"], g, pan=PAN.get(v["id"], 0.0))
    events.append({"id": v["id"], "beat": v["beat"], "speech_start": v["s0"], "speech_end": v["s1"], "gain_db": round(g, 2)})
    spans.append((v["s0"], v["s1"]))
vmask = np.zeros(N)
for a, b in spans:
    vmask[int(max(0, a - 0.08) * SR):int(min(T_END, b + 0.25) * SR)] = 1
k = int(0.12 * SR)
vmask = np.convolve(vmask, np.ones(k) / k, "same")

# ------------------------------------------------------------------------------ AMB: one bed per location
beds = {b[0]: (b[1], b[2]) for b in C["beds"]}
a, b = beds["bank_dawn"]
bed(lambda n: 0.5 * hum(n, 120, 0.6) + 0.5 * hvac(n), a, b, -33, fi=0.3)
bed(vacuum, a, b, -42, fi=0.3, pan=0.7, width=0)
a, b = beds["bank_9am"]
r0, r1 = C["room_only"]


def office(n, a=a):
    t = a + t_(n); g = np.where((t >= r0) & (t < r1), 0.0, 1.0)
    k = int(0.02 * SR); g = np.convolve(g, np.ones(k) / k, "same")
    return (0.5 * hum(n, 120, 0.3) + 0.4 * hvac(n)) * g + 0.4 * hvac(n) * db(-6) * (1 - g)


def murmur(n, a=a):
    t = a + t_(n); g = np.ones(n)
    w0, w1 = C["walla_dip"]; g[(t >= w0) & (t < w1)] = db(-6)      # threat = quieter: the office dips
    g[(t >= r0) & (t < r1)] = 0.0                                    # after the delete: nobody breathes
    k = int(0.15 * SR)
    return walla(n) * np.convolve(g, np.ones(k) / k, "same")


bed(office, a, b, -32)
bed(murmur, a, b, -38)
a, b = beds["lot"]
bed(cicadas, a, b, -37); bed(highway, a, b, -38); bed(heat_hiss, a, b, -49)
a, b = beds["kitchen"]
bed(fridge, a, b, -41); bed(simmer, a, b, -43, pan=-0.3, width=0); bed(lambda n: crickets(n, 3), a, b, -47)
a, b = beds["garage"]
bed(bulb, a, b, -40); bed(lambda n: crickets(n, 2), a, b, -44); bed(highway, a, b, -45)
a, b = beds["car"]
bed(car_hush, a, END_HIT, -40, fo=0.02); bed(sodium, a, END_HIT, -46, fo=0.02); bed(lambda n: crickets(n, 2), a, END_HIT, -47, fo=0.02)

# ------------------------------------------------------------------------------ FX: foley on the action frames


def glass_clink(d=0.5):
    n = int(d * SR); t = t_(n)
    x = sum(a_ * np.sin(2 * np.pi * f * t) * np.exp(-t / dd) for a_, f, dd in ((1, 2350, .12), (.6, 3900, .07), (.4, 5100, .05)))
    return norm(x) * env(n, 0.001, 0.05)


def door_swing():
    x = np.zeros(int(1.0 * SR)); x[:int(0.6 * SR)] += 0.5 * creak(0.6)
    th = thump(85, 0.25, 0.4); x[int(0.55 * SR):int(0.55 * SR) + len(th)] += th
    return x


def car_door():
    x = thump(62, 0.35, 0.35); y = np.zeros(int(0.45 * SR)); y[:len(x)] += x
    c_ = click(1800, 0.04, 300); y[int(0.03 * SR):int(0.03 * SR) + len(c_)] += 0.5 * c_
    return norm(reverb(y, rt=0.6, wet=0.25, hi=4000))[: len(y)]


FXMAP = {
    "blips": lambda t: [place(FX, blip(2100 + 120 * j), t + 0.07 * j, -34 + j, pan=-0.05) for j in range(4)],
    "keys": lambda t: [place(FX, key_tap(), t + d, -35, pan=0.1) for d in (0.0, 0.2, 0.34, 0.9, 1.06, 1.7, 1.85)],
    "knock": lambda t: [place(FX, knock(), t + d, -27, pan=-0.25) for d in (0.0, 0.14)],
    "far_ring": lambda t: place(FX, phone_ring_far(), t, -40, pan=0.6),
    "squeak": lambda t: place(FX, squeak(), t, -31, pan=-0.1),
    "rustle": lambda t: place(FX, rustle(0.6), t, -32),
    "thump": lambda t: place(FX, thump(70, 0.2, 0.25), t, -28, pan=0.1),
    "key_click": lambda t: (place(FX, click(2800, 0.05, 400), t, -14, pan=0.05),
                            place(FX, band(R.standard_normal(int(0.07 * SR)), 3000, 12000) * env(int(0.07 * SR), 0.001, 0.05), t, -30)),
    "silk": lambda t: place(FX, rustle(0.5), t, -35, pan=0.1),
    "wheels": lambda t: place(FX, wheels(), t, -31, pan=-0.1),
    "box_creak": lambda t: place(FX, creak(0.6), t, -34),
    "car_door": lambda t: place(FX, car_door(), t, -27, pan=-0.35),
    "card": lambda t: (place(FX, whoosh(0.35), t - 0.25, -36), place(FX, click(1400, 0.05, 260), t, -26)),
    "pen": lambda t: place(FX, click(1800, 0.05, 300), t, -33, pan=0.1),
    "door": lambda t: place(FX, door_swing(), t, -27, pan=0.35),
    "bottles": lambda t: [place(FX, glass_clink(), t + d, -32 - 2 * j, pan=0.25) for j, d in enumerate((0.0, 0.09, 0.21))],
    "card_slide": lambda t: (place(FX, band(R.standard_normal(int(0.45 * SR)), 1500, 6000) * env(int(0.45 * SR), 0.05, 0.12)
                                   * np.sin(np.pi * t_(int(0.45 * SR)) / 0.45), t, -33),
                             place(FX, click(1300, 0.05, 250), t + 0.45, -30)),
    "bottle_down": lambda t: (place(FX, thump(140, 0.12, 0.5), t, -31, pan=-0.2), place(FX, glass_clink(0.3), t + 0.01, -38, pan=-0.2)),
    "frame_click": lambda t: place(FX, click(2600, 0.05, 500), t, -31),
    "tape": lambda t: place(FX, tape_peel(), t, -33),
    "phone_hinge": lambda t: (place(FX, click(2200, 0.05, 420), t, -29), place(FX, click(3200, 0.03, 700), t + 0.09, -33)),
    "keypad": lambda t: place(FX, click(3000, 0.04, 700), t, -24),
}
for item in C["fx"]:
    name, t = item[0], item[1]
    if name == "steps":           # Boris walks away on carpet tiles, receding
        tt, j = t, 0
        while tt < item[2] - 0.15:
            place(FX, thump(110, 0.15, 0.15), tt, -31 - 1.5 * j, pan=-0.1 - 0.04 * j); tt += 0.5; j += 1
    elif name == "asphalt":       # Zero walks with the box
        tt = t
        while tt < item[2] - 0.15:
            place(FX, thump(95, 0.14, 0.5), tt, -34); tt += 0.56
    else:
        FXMAP[name](t)
# the bank clock: 1 Hz from the first frame, a little louder once Boris leans in; STOPS on the delete key
t, j = C["clock_bank"][0], 0
while t < C["clock_bank"][1] - 0.02:
    place(FX, clock_tick(j % 2 == 1), t, -31 + (3 if t >= B[8]["t0"] else 0), pan=0.45); t += 1.0; j += 1
# the kitchen clock, louder in the breath before the lie
t, j = C["clock_kitchen"][0], 0
while t < C["clock_kitchen"][1] - 0.05:
    place(FX, clock_tick(j % 2 == 1) * 0.8, t, -37 + (4 if V["E19"]["s1"] - 0.6 <= t <= V["Z20"]["s1"] else 0), pan=-0.4)
    t += 1.0; j += 1

# ------------------------------------------------------------------------------ MX: the score (own synthesis)
# SEED — the discovery: THE DIAL notes 1-2 (D2, F2), a low bowed swell + sub, pp; out before the bank's 9 a.m. cut
s0, s1 = C["seed"]
L = s1 - s0 - 0.05
x1 = note(bowed(73.42, L), 0.9, 1.2); y = note(bowed(87.31, max(0.5, L - 1.1)), 0.5, 1.0)
x2 = np.zeros_like(x1); x2[int(1.1 * SR):int(1.1 * SR) + len(y)] = y[: len(x2) - int(1.1 * SR)]
sub = np.sin(2 * np.pi * 36.71 * t_(len(x1))) * env(len(x1), 0.9, 1.2) * 0.5
seed = reverb(norm(x1 + 0.8 * x2 + sub), rt=2.0, wet=0.3, hi=2500)[: len(x1)] * env(len(x1), 0.01, 0.6)
place(MX, seed, s0, -22, width=1)
# GRAY sting — ON the name: a low minor-second fall (D2 -> C#2) + a sub thump; 2.6 s natural tail (not ducked)
a_ = note(bowed(73.42, 0.9, vib=0.002, bright=900), 0.01, 0.4); b_ = note(bowed(69.30, 2.0, vib=0.002, bright=800), 0.06, 1.3)
st = np.zeros(int(2.8 * SR)); st[:len(a_)] += a_; st[int(0.45 * SR):int(0.45 * SR) + len(b_)] += b_
st[:int(0.9 * SR)] += 0.9 * np.sin(2 * np.pi * 36.7 * t_(int(0.9 * SR))) * np.exp(-t_(int(0.9 * SR)) / 0.22)
st = reverb(norm(st), rt=1.8, wet=0.3, hi=2500)[: len(st)] * env(len(st), 0.004, 0.8)
place(STG, st, C["gray_sting"], -19, width=1)
# DRONE — one low bowed D from «خانواده», pp -> mp; HARD CUT on Gray's first word
d0, d1 = C["drone"]
dn = int((d1 - d0 + 0.2) * SR)
dr = norm(bowed(73.42, dn / SR, vib=0.003, bright=900)[:dn]) * (0.55 + 0.45 * np.clip(t_(dn) / 3.0, 0, 1)) * env(dn, 1.0, 0.0)
place(MX, cut_at(dr, d1 - d0), d0, -21, width=1)
# GRAY's fall under «من هیچ‌وقت عجله نمی‌کنم»: D3 -> C#3, slow, no melody; out before the kitchen
g0 = C["gray_fall"]; gl = min(4.0, B[19]["t0"] - g0 - 0.1)
a_ = note(bowed(146.83, 1.6, vib=0.002, bright=1000), 0.4, 0.6); b_ = note(bowed(138.59, max(0.8, gl - 1.2), vib=0.002, bright=900), 0.2, 0.9)
gf = np.zeros(int(gl * SR)); gf[:len(a_)] += a_[: len(gf)]; o = int(1.2 * SR); gf[o:o + len(b_)] += b_[: len(gf) - o]
place(MX, reverb(norm(gf), rt=1.6, wet=0.3, hi=2200)[: len(gf)] * env(len(gf), 0.05, 0.5), g0, -23, width=1)
# FAMILY — the warm two-note guitar (A3 -> F3) under Eva; drops out 0.25 s before the lie (release 0.15 s)
f0, f_out = C["family"]
fam = np.zeros(int((f_out - f0 + 2.5) * SR))
tt = 0.0
while f0 + tt < f_out - 0.5:
    add(fam, pluck(220.0, 2.0), tt); add(fam, pluck(174.61, 2.2), tt + 0.8); tt += 2.0
fam = reverb(norm(fam), rt=1.1, wet=0.25, hi=4000)[: len(fam)]
fam = cut_at(fam, f_out - f0, 0.15)
place(MX, fam * env(len(fam), 0.01, 0.02), f0, -23, width=1)
# COPY — THE DIAL notes 1-3 (D-F-E), a cold low pulse-synth, on «ولی من کپی‌شو دارم»; out before the car
c0 = C["copy"]; cl = B[25]["t0"] - c0 - 0.05
cp = np.zeros(int(max(cl, 0.5) * SR))
for j, f in enumerate((73.42, 87.31, 82.41)):
    add(cp, pulse_synth(f, 1.4), j * 0.6)
cp = cp * env(len(cp), 0.05, 0.35)
place(MX, norm(cp), c0, -22, width=1)
# THEME — all four notes (D-F-E-Bb), low strings, for the first time, under «به کی زنگ بزنم؟» + PULSE + RISER;
# everything hard-cut (20 ms) on the key click
th0 = C["theme"]; thl = END_HIT - th0
th = np.zeros(int((thl + 2) * SR))
for j, f in enumerate((73.42, 87.31, 82.41, 58.27)):
    add(th, note(bowed(f, 1.3 if j < 3 else 2.0, vib=0.003, bright=1000), 0.08, 0.4), j * 0.42)
th = reverb(norm(th), rt=1.6, wet=0.3, hi=2500)[: len(th)]
place(MX, cut_at(th, thl), th0, -20, width=1)
p0, p1 = C["pulse"]
hb = heartbeat(p1 - p0 + 0.3, 88, 104)
place(MX, cut_at(hb * env(len(hb), 0.4, 0.0), p1 - p0), p0, -23)
r0_, r1_ = C["riser"]
rz = riser(r1_ - r0_ + 0.3)
place(MX, cut_at(rz * env(len(rz), 0.4, 0.0), r1_ - r0_), r0_, -22, width=1)
# END STING on the key click: a sub drop + a glassy ping, then silence; the series' phone buzz under the end card
place(STG, sub_hit(1.8), END_HIT, -14)
place(STG, ping(1.8), END_HIT + 0.01, -26)
e0, e1 = C["end_buzz"]
tt = e0
while tt < e1 - 1.0:
    place(FX, phone_buzz(2), tt, -16, pan=-0.05); tt += 1.6

# ------------------------------------------------------------------------------ ducking + sum
MX *= (1 - (1 - db(-18)) * vmask)[:, None]
AMB *= (1 - (1 - db(-6)) * vmask)[:, None]
MX += STG
mix = DX + MX + AMB + FX
nf = int(0.02 * SR)
mix[-nf:] *= rc(nf)[::-1][:, None]


def wf(p, x):
    y = np.clip(np.round(x * 8388607.0), -8388608, 8388607).astype(np.int32)
    b3 = np.zeros((y.size, 3), np.uint8); v = y.reshape(-1).astype(np.int64) & 0xFFFFFF
    b3[:, 0] = v & 255; b3[:, 1] = (v >> 8) & 255; b3[:, 2] = (v >> 16) & 255
    with wave.open(p, "wb") as w:
        w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR); w.writeframes(b3.tobytes())


pk = np.abs(mix).max(); sc = min(1.0, 0.7 / pk)
for name, x in (("premix", mix), ("stem_dx", DX), ("stem_mx", MX), ("stem_amb", AMB), ("stem_fx", FX)):
    wf(f"{OUT}/{name}.wav", x * sc)
hc = {k_: VC.hard_cuts(x.mean(1) * sc, SR) for k_, x in (("mx", MX), ("fx", FX), ("amb", AMB))}
json.dump({"events": events, "scale": sc, "hard_cuts": {k_: v[:20] for k_, v in hc.items()},
           "hard_cut_counts": {k_: len(v) for k_, v in hc.items()}}, open(f"{OUT}/plan.out.json", "w"), indent=1)
print("scale", round(sc, 3), "hard cuts", {k_: (len(v), v[:6]) for k_, v in hc.items()})

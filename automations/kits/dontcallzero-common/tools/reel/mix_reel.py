"""Don't Call Zero — EP01 reel 1: the full sound mix on the edit (timeline.json from build_timeline.py).
DX = the chained voice pieces (level per TAKE, a whisper stays a whisper); AMB = one bed per location, only while that
place is on screen (J: 0.3-0.4 s early), -6 dB under speech; FX = every boarded foley event; MX = our own score cues,
-18 dB under speech, hard music cuts on scene changes (20 ms). Everything non-voice is synthesised (sfx.py).
Writes <out>/premix.wav + stems + plan.out.json (dx events, hard-cut gate). api image (numpy).
Usage: python mix_reel.py <edit dir>"""
import json
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/vc")
import voice_clean as VC  # noqa: E402
from sfx import (SR, R, band, bowed, buzzer, car_hush, chime, cicadas, click, clock_tick, creak,  # noqa: E402
                 crickets, db, dial_tone, env, fan, flicker_tubes, fridge, heartbeat, heat_hiss, highway, hum,
                 hvac, key_tap, knock, metal_tap, norm, note, phone_buzz, phone_ring_far, pink, ping, pluck,
                 printer, pulse_synth, rc, reverb, riser, rustle, simmer, snicker, sodium, squeak, sub_hit,
                 t_, tape_peel, thump, train_horn, vacuum, walla, washers, wheels, whoosh, wind, blip, bulb)

E = sys.argv[1]
T = json.load(open(f"{E}/timeline.json"))
C = T["cues"]
S = {s["id"]: s for s in T["shots"]}
T_END = T["t_end"]
N = int(round(T_END * SR))
DX, MX, AMB, FX = (np.zeros((N, 2)) for _ in range(4))
OUT = f"{E}/mix"
os.makedirs(OUT, exist_ok=True)


def rd(p):
    with wave.open(p) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768.0


def place(bus, x, t, gain_db=0.0, pan=0.0, width=0.0):
    i = int(round(t * SR)); x = np.asarray(x, float) * db(gain_db)
    a = (pan + 1) * np.pi / 4; l, r = np.cos(a) * x, np.sin(a) * x
    if width > 0:   # decorrelated stereo: the right side a few ms late (its tail kept, never cut off)
        d = int(width * 0.012 * SR)
        l = np.concatenate([l, np.zeros(d)]); r = np.concatenate([np.zeros(d), r])
    if i < 0:
        l, r = l[-i:], r[-i:]; i = 0
    if i >= N or len(l) == 0:
        return
    l, r = l[: N - i], r[: N - i]
    bus[i:i + len(l), 0] += l; bus[i:i + len(r), 1] += r


def lay_bed(x_fn, t0, t1, gain, fi=0.6, fo=0.6, pan=0.0, width=1.0):
    """a bed only while its place is on screen; 0.6 s fades (or 20 ms on a hit)"""
    t0 = max(0.0, t0); t1 = min(T_END, t1)
    n = int((t1 - t0) * SR)
    if n <= 0:
        return
    x = x_fn(n) * env(n, fi, fo)
    place(AMB, x, t0, gain, pan=pan, width=width)


# ------------------------------------------------------------------------------------------------ voices (DX)
pieces = {p["id"]: p for p in json.load(open(f"{E}/takes/pieces.json"))}
used = {v["id"] for v in T["voices"]}


def speech_frames(x):
    n = int(0.01 * SR); f = x[: len(x) // n * n].reshape(-1, n); e = (f ** 2).mean(1)
    return e[10 * np.log10(e + 1e-12) > -40]


take_db = {}
for tk in {p["take"] for p in pieces.values() if p["id"] in used}:
    fr = np.concatenate([speech_frames(rd(f"{E}/takes/chained/{i}.wav")) for i, p in pieces.items()
                         if p["take"] == tk and i in used])
    take_db[tk] = 10 * np.log10(fr.mean() + 1e-12)
DX_TARGET = -20.0
SCENE = {"A": -1.5}                     # the cold open sits a little closer / quieter (intimate)
PAN = {"B9": 0.15, "B14": 0.1, "B17": 0.1, "B19": -0.2}
GAIN = {"B19": -2.0}                    # «همه دارن» tossed off-axis, slightly off-mic
events = []
spans = []
for v in T["voices"]:
    x = rd(f"{E}/takes/chained/{v['id']}.wav")
    tk = pieces[v["id"]]["take"]
    g = DX_TARGET + SCENE.get(tk, 0.0) - take_db[tk] + GAIN.get(v["id"], 0.0)
    place(DX, x, v["at"], g, pan=PAN.get(v["id"], 0.0))
    events.append({"id": v["id"], "shot": v["shot"], "speech_start": v["s0"], "speech_end": v["s1"], "gain_db": round(g, 2)})
    if v["id"] not in ("E1x", "Z3x"):
        spans.append((v["s0"], v["s1"]))
vmask = np.zeros(N)
for a, b in spans:
    vmask[int(max(0, a - 0.08) * SR):int(min(T_END, b + 0.25) * SR)] = 1
k = int(0.12 * SR)
vmask = np.convolve(vmask, np.ones(k) / k, "same")

# ------------------------------------------------------------------------------------------------ COLD OPEN (no music)
cut = C["room_cut"]
lay_bed(lambda n: 0.55 * hum(n) + 0.8 * hvac(n), 0.0, cut + 0.02, -30, fi=0.02, fo=0.02)   # cuts with the hit
for t, pulses, g in C["buzz"]:
    place(FX, phone_buzz(pulses), t, g, pan=-0.05)
place(FX, creak(), C["creak"], -30, pan=0.30)
place(FX, metal_tap(), C["cuff_tap"], -29, pan=-0.1)
place(FX, sub_hit(), C["sub_hit"], -9)
lay_bed(lambda n: hvac(n), cut, S["06"]["t0"] + 0.4, -44, fi=0.02, fo=0.4)          # room tone only into the title

# ------------------------------------------------------------------------------------------------ TITLE + DAWN
place(FX, reverb(band(phone_buzz(1, 0.9, 0.05, 86.0), 40, 3000), rt=3.0, wet=0.6, hi=3000), C["title_hit"], -16)
d0, d1 = C["dawn"]
lay_bed(wind, d0, d1 + 0.3, -28, fi=1.0)
lay_bed(lambda n: band(pink(n), 20, 110), d0, d1 + 0.3, -33, fi=1.5)
place(FX, train_horn(), C["train"], -33, pan=0.55)

# ------------------------------------------------------------------------------------------------ BANK 6:10 a.m.
b0, b1 = C["bank610"]
lay_bed(lambda n: 0.5 * hum(n, 120, 0.6) + 0.5 * hvac(n), b0, b1 + 0.3, -33)
lay_bed(vacuum, b0, b1 + 0.3, -41, pan=0.7, width=0)
for t in C["keys"]:
    place(FX, key_tap(), t, -34, pan=0.1)
for i, t in enumerate(C["blips"]):
    place(FX, blip(2200 + 90 * i), t, -33 + i, pan=-0.05)
# M1 «SEED»: Zero's theme notes 1-2 (D2, F2), a low bowed swell on the snap at «پیداش»; Boris's entrance kills it
x1 = note(bowed(73.42, 2.8), 0.8, 1.3); y = note(bowed(87.31, 1.7), 0.6, 1.0)
x2 = np.zeros_like(x1); x2[int(1.0 * SR):int(1.0 * SR) + len(y)] = y[: len(x2) - int(1.0 * SR)]
sub = np.sin(2 * np.pi * 36.71 * t_(len(x1))) * env(len(x1), 0.8, 1.3) * 0.6
m1 = reverb(norm(x1 + 0.8 * x2 + sub), rt=2.2, wet=0.35, hi=3000)
kill = int((C["m1_kill"] - C["m1"]) * SR)
if 0 < kill < len(m1):
    fo = int(0.35 * SR); m1 = m1[: kill + fo].copy(); m1[kill:kill + fo] *= rc(fo)[::-1][: len(m1) - kill]
place(MX, m1, C["m1"], -20, width=1)

# ------------------------------------------------------------------------------------------------ BANK 9 a.m.
clock_db = -29.0
for a, b in C["bank9"]:
    def office(n, a=a):
        x = 0.5 * hum(n, 120, 0.3) + 0.4 * hvac(n)
        # after the key click (15) the bed falls to room tone only (-6 dB, hum off) until shot 17, then back at -3 dB
        t = a + t_(n); s0, s1 = C["silence_after_key"]
        g = np.where((t >= s0) & (t < s1), 0.0, 1.0)
        g = np.convolve(g, np.ones(int(0.02 * SR)) / int(0.02 * SR), "same")
        room = 0.4 * hvac(n) * db(-6)
        g17 = np.where(t >= s1, db(-3), 1.0)
        return x * g * g17 + room * (1 - g)
    lay_bed(office, a, b + 0.3, -32)

    def murmur(n, a=a):
        t = a + t_(n); g = np.ones(n)
        g[t >= S["12"]["t0"]] = db(-3)                                   # the room goes quiet around the name
        w0, w1 = C["walla_dip"]; g[(t >= w0) & (t < w1)] = db(-6)       # Boris leans in: the office dips
        s0, s1 = C["silence_after_key"]; g[(t >= s0) & (t < s1)] = 0.0
        k = int(0.15 * SR)
        return walla(n) * np.convolve(g, np.ones(k) / k, "same")
    lay_bed(murmur, a, b + 0.3, -38)
place(FX, phone_ring_far(), C["far_ring"], -37, pan=-0.6)
for t in C["knocks"]:
    place(FX, knock(), t, -24, pan=0.3)
place(FX, squeak(), C["squeak"], -31, pan=-0.15)
place(FX, whoosh(), C["card"], -30)
place(FX, rustle(), C["rustle"], -31)
# the clock: 1 Hz from the first bank frame, +4 dB from the photo (12), +6 from Boris's warning (14); STOPS on the key
t, i = C["clock"][0], 0
while t < C["clock"][1] - 0.02:
    up = max([u for s_, u in C["clock_up"] if t >= s_] or [0])
    place(FX, clock_tick(i % 2 == 1), t, clock_db + up, pan=0.45)
    t += 1.0; i += 1
# M2 «GRAY»: a low minor-second fall (D2 -> C#2) + sub thump, answering the name
a_ = note(bowed(73.42, 1.2, vib=0.002, bright=900), 0.04, 0.5); b_ = note(bowed(69.30, 2.0, vib=0.002, bright=800), 0.08, 1.4)
st = np.zeros(int(3.4 * SR)); st[:len(a_)] += a_; st[int(0.55 * SR):int(0.55 * SR) + len(b_)] += b_
st[:int(1.0 * SR)] += 0.8 * np.sin(2 * np.pi * 36.7 * t_(int(1.0 * SR))) * np.exp(-t_(int(1.0 * SR)) / 0.25)
place(MX, reverb(norm(st), rt=2.0, wet=0.3, hi=2500)[: int(3.4 * SR)] * env(int(3.4 * SR), 0.005, 0.8), C["sting"], -17, width=1)
place(FX, thump(70, 0.2, 0.2), C["thump"], -30, pan=0.1)                       # Boris's hand flat on the desk
place(FX, click(2800, 0.05, 400), C["key_click"], -14, pan=0.05)                # ONE loud key click
place(FX, band(R.standard_normal(int(0.07 * SR)), 3000, 12000) * env(int(0.07 * SR), 0.001, 0.05), C["key_click"], -30)
place(FX, printer(), C["printer"], -40, pan=-0.7)
place(FX, rustle(0.5), C["silk"], -36, pan=0.1)
r0, r1 = C["ring_stop"]
ring = phone_ring_far(r1 - r0 + 0.05)
place(FX, ring * env(len(ring), 0.01, 0.02), r0, -39, pan=0.6)                 # a phone on another desk stops
place(FX, wheels(), C["wheels"], -31, pan=-0.1)
# Boris walks away: footsteps on carpet tiles, receding
s0, s1 = C["steps"]
t, i = s0, 0
while t < s1 - 0.2:
    place(FX, thump(110, 0.15, 0.15), t, -31 - 1.2 * i, pan=-0.1 - 0.03 * i); t += 0.52; i += 1
place(FX, snicker(), C["snicker"], -38, pan=0.4)
# DRONE «CELLO»: one low sustained D from «خانواده», pp, swelling in the gaps of 20; hard cut on the scene change (21)
d0, d1 = C["drone"]
dn = int((d1 - d0) * SR)
dr = bowed(73.42, d1 - d0 + 0.1, vib=0.003, bright=900)[:dn]
sw = np.clip((t_(dn) + d0 - S["20"]["t0"]) / 2.0, 0, 1) * 0.5 + 0.5      # pp -> mp across shot 20
place(MX, norm(dr) * sw * env(dn, 1.2, 0.02), d0, -20, width=1)

# ------------------------------------------------------------------------------------------------ PARKING LOT, noon
a, b = C["lot"]
lay_bed(cicadas, a, b + 0.02, -36, fo=0.02)
lay_bed(highway, a, b + 0.02, -38, fo=0.02)
lay_bed(heat_hiss, a, b + 0.02, -48, fo=0.02)
s0, s1 = C["asphalt"]
t = s0
while t < s1:
    place(FX, thump(95, 0.14, 0.5), t, -33, pan=0.0); t += 0.55
place(FX, creak(0.6), C["box_creak"], -34)

# ------------------------------------------------------------------------------------------------ KITCHEN (21-23)
a, b = C["kitchen"]
lay_bed(fridge, a, b + 0.02, -40, fo=0.02)
lay_bed(simmer, a, b + 0.02, -42, fo=0.02, pan=-0.3, width=0)
lay_bed(lambda n: crickets(n, 3), a, b + 0.02, -46, fo=0.02)
t, i = a + 0.3, 0
while t < b - 0.1:     # the kitchen clock, louder in the gap before the lie
    lie0 = C["family"][1]
    place(FX, clock_tick(i % 2 == 1) * 0.8, t, -36 + (4 if lie0 - 0.1 <= t <= C["family"][2] else 0), pan=-0.4)
    t += 1.0; i += 1
place(FX, click(1800, 0.05, 300), C["pen"], -34, pan=0.1)
place(FX, rustle(0.8), C["hug"], -32)
# FAMILY figure: a warm two-note guitar (A3 -> F3), out 0.4 s before the lie, back after it, one note up on «قهرمان منی»
f0, f_out, f_back, f_rise, f_end = C["family"]
fam = np.zeros(int((f_end - f0) * SR) + SR)


def add(buf, x, t):
    i = int(t * SR); buf[i:i + len(x)] += x[: max(0, len(buf) - i)]


t = 0.0
while f0 + t < f_out - 0.6:
    add(fam, pluck(220.0, 2.0), t); add(fam, pluck(174.61, 2.2), t + 0.9); t += 2.4
t = f_back - f0
while f0 + t < f_rise - 0.3:
    add(fam, pluck(220.0, 2.0), t); add(fam, pluck(174.61, 2.2), t + 0.9); t += 2.4
r = f_rise - f0
add(fam, pluck(220.0, 2.0), r); add(fam, pluck(174.61, 2.0), r + 0.6); add(fam, pluck(261.63, 2.6), r + 1.2)
fam = fam[: int((f_end - f0) * SR)]
# the lie gap: silence between f_out and f_back (release 0.15 s so no note is cut mid-waveform)
gi, go = int((f_out - f0) * SR), int((f_back - f0) * SR)
if 0 < gi < go:
    rl = int(0.15 * SR); fam[gi:gi + rl] *= rc(rl)[::-1]; fam[gi + rl:go] = 0
fam *= env(len(fam), 0.01, 0.02)
place(MX, reverb(norm(fam), rt=1.1, wet=0.25, hi=4000)[: len(fam)] * env(len(fam), 0.01, 0.02), f0, -22, width=1)

# ------------------------------------------------------------------------------------------------ GARAGE (24-25)
a, b = C["garage"]
lay_bed(bulb, a, b + 0.02, -40, fo=0.02)
lay_bed(lambda n: crickets(n, 2), a, b + 0.02, -44, fo=0.02)
lay_bed(highway, a, b + 0.02, -44, fo=0.02)
lay_bed(fan, S["25"]["t0"], b + 0.02, -44, fi=0.3, fo=0.02)
place(FX, click(2600, 0.05, 500), C["frame_click"], -32)
place(FX, tape_peel(), C["tape"], -34)
place(FX, click(4200, 0.04, 900), C["usb"], -32)
# M3 «COPY»: Zero's theme notes 1-3 (D-F-E), a cold low pulse-synth, pp; out before the laundromat
m3 = np.zeros(int(4.0 * SR))
for j, f in enumerate((73.42, 87.31, 82.41)):
    add(m3, pulse_synth(f, 1.3), j * 1.0)
m3n = int(min(len(m3) / SR, C["m3_out"] - C["m3"]) * SR)
m3 = m3[:m3n] * env(m3n, 0.1, 0.4)
place(MX, norm(m3), C["m3"], -22, width=1)
place(MX, ping(), C["ping"], -20)

# ------------------------------------------------------------------------------------------------ LAUNDROMAT (26-28)
a, b = C["laund"]
wend = C["washer_end"]


def drums(n):
    t = a + t_(n); g = np.where(t < wend + 0.9, 1.0, db(-9))               # a washer ends its cycle: the drums fall
    k = int(0.4 * SR)
    return washers(n) * np.convolve(g, np.ones(k) / k, "same")


lay_bed(drums, a, b + 0.02, -34, fo=0.02)
lay_bed(flicker_tubes, a, b + 0.02, -38, fo=0.02)
lay_bed(sodium, a, b + 0.02, -44, fo=0.02)
lay_bed(highway, a, b + 0.02, -46, fo=0.02)
place(FX, chime(), C["chime"], -30, pan=-0.4)
for t in C["cash"]:
    place(FX, rustle(0.45), t, -33, pan=0.3)
place(FX, buzzer(), wend, -31, pan=0.35)
place(FX, thump(80, 0.16, 0.4), C["sneakers"], -28); place(FX, thump(85, 0.14, 0.4), C["sneakers"] + 0.09, -30)
# PULSE: a soft sub heartbeat ~100 bpm from Max's panic, accelerating into the car
p0, p1 = C["pulse"]
hb = heartbeat(p1 - p0, 100, 118)
cutn = int((C["end"] - 0.35 - p0) * SR)
hb = hb[:cutn] * env(cutn, 0.3, 0.02)
place(MX, hb, p0, -22)

# ------------------------------------------------------------------------------------------------ CAR (29-30)
a, b = C["car"]
lay_bed(car_hush, a, b - 0.33, -40, fo=0.02)
lay_bed(sodium, a, b - 0.33, -46, fo=0.02)
lay_bed(lambda n: crickets(n, 2), a, b - 0.33, -47, fo=0.02)
place(FX, click(2000, 0.06, 350), C["hinge"], -30)
place(FX, click(3000, 0.04, 700), C["keypad"], -28)
d0, d1 = C["dial"]
place(FX, dial_tone(d1 - d0), d0, -40)
place(FX, phone_buzz(2), C["end_buzz"], -10, pan=-0.05)                       # the brand sound closes the loop
# RISER (slow, filtered) from 29, THEME complete (D-F-E-Bb, low strings) under «به کی زنگ بزنم؟»; hard cut at the end
r0, r1 = C["riser"]
rn = int((C["end"] - 0.33 - r0) * SR)
place(MX, riser(rn / SR) * env(rn, 0.5, 0.02), r0, -21, width=1)
th = np.zeros(int(5.0 * SR))
for j, f in enumerate((73.42, 87.31, 82.41, 58.27)):
    add(th, note(bowed(f, 1.5 if j < 3 else 2.4, vib=0.003, bright=1000), 0.12, 0.5), j * 0.95)
thn = int(min(len(th) / SR, C["end"] - 0.33 - C["theme"]) * SR)
place(MX, reverb(norm(th[:thn]), rt=1.8, wet=0.3, hi=2500)[:thn] * env(thn, 0.05, 0.02), C["theme"], -19, width=1)

# ------------------------------------------------------------------------------------------------ ducking + sum
MX *= (1 - (1 - db(-18)) * vmask)[:, None]
AMB *= (1 - (1 - db(-6)) * vmask)[:, None]
mix = DX + MX + AMB + FX
# the end: the last ~0.3 s is the buzz alone, then a 20 ms release to true silence on the last frame
nf = int(0.02 * SR)
mix[-nf:] *= rc(nf)[::-1][:, None]


def wf(p, x):
    y = np.clip(np.round(x * 8388607.0), -8388608, 8388607).astype(np.int32)
    b = np.zeros((y.size, 3), np.uint8); v = y.reshape(-1).astype(np.int64) & 0xFFFFFF
    b[:, 0] = v & 255; b[:, 1] = (v >> 8) & 255; b[:, 2] = (v >> 16) & 255
    with wave.open(p, "wb") as w:
        w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR); w.writeframes(b.tobytes())


pk = np.abs(mix).max(); sc = min(1.0, 0.7 / pk)
for name, x in (("premix", mix), ("stem_dx", DX), ("stem_mx", MX), ("stem_amb", AMB), ("stem_fx", FX)):
    wf(f"{OUT}/{name}.wav", x * sc)
hc = {k: VC.hard_cuts(x.mean(1) * sc, SR) for k, x in (("mx", MX), ("fx", FX), ("amb", AMB))}
json.dump({"events": events, "scale": sc, "hard_cuts": {k: v[:20] for k, v in hc.items()},
           "hard_cut_counts": {k: len(v) for k, v in hc.items()}}, open(f"{OUT}/plan.out.json", "w"), indent=1)
print("scale", round(sc, 3), "hard cuts", {k: (len(v), v[:6]) for k, v in hc.items()})

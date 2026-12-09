"""Long 1 — the full sound mix on the frame-accurate timeline (timeline.py), Reel 1's standard (tools/reel/reel1_mix.py)
scene by scene from the script's «موسیقی و صدای محیط» notes. api image (numpy). All sound is our own synthesis
(tools/reel/sfx.py + the long's additions below; sound/ASSETS.md: nothing external).
DX  the chained lines, placed to the sample; level per TAKE (-20 dBFS speech; single-line takes pulled 60 % of the
    way to the target, so a whisper stays a whisper); phone / TV / far lines sit lower.
AMB one bed per location, switching EXACTLY on the scene's cut (25 ms crossfade), -6 dB under speech.
FX  foley on the action frames (the beat's picture), clocks that tick and stop.
MX  our score: late in, early out, silence where the drama is stronger, stingers on reveals (not ducked), Zero's theme
    «THE DIAL» growing (SEED 1-2 → guitar 1-2 → COPY 1-3 → THEME 1-4), music -18 dB under speech.
Writes <edit>/mix/premix.wav + stems (dx/mx/amb/fx) + plan.out.json (events, hard-cut gate).
Usage: python mix_long.py <edit dir>"""
import json
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "reel"))
sys.path.insert(0, "/vc")
import voice_clean as VC  # noqa: E402
from sfx import (SR, R, band, bowed, bulb, car_hush, chime, cicadas, click, clock_tick, creak, crickets, db, env,  # noqa: E402
                 fridge, heartbeat, heat_hiss, highway, hum, hvac, key_tap, knock, norm, note, phone_buzz, flicker_tubes,
                 phone_ring_far, pink, pluck, pulse_synth, rc, reverb, riser, rustle, simmer, sodium, squeak, sub_hit, t_,
                 tape_peel, thump, vacuum, walla, washers, wheels, whoosh, wind, blip, ping, buzzer, dial_tone, train_horn)

E = sys.argv[1]
T = json.load(open(f"{E}/timeline.json"))
BT = {b["beat"]: b for b in T["beats"]}
V = {v["id"]: v for v in T["voices"]}
T_END = T["t_end"]
N = int(round(T_END * SR))
DX, MX, AMB, FX, STG = (np.zeros((N, 2), np.float32) for _ in range(5))
OUT = f"{E}/mix"
os.makedirs(OUT, exist_ok=True)


def t0(g): return BT[g]["t0"]
def t1(g): return BT[g]["t1"]
def s0(pid): return V[pid]["s0"]
def s1(pid): return V[pid]["s1"]
def isl(pid, k): return V[pid]["islands"][k]


def rd(p):
    with wave.open(p) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768.0


def place(bus, x, t, gain_db=0.0, pan=0.0, width=0.0):
    i = int(round(t * SR)); x = np.asarray(x, np.float32) * np.float32(db(gain_db))
    a = (pan + 1) * np.pi / 4; l, r = np.cos(a) * x, np.sin(a) * x
    if width > 0:
        d = int(width * 0.012 * SR)
        l = np.concatenate([l, np.zeros(d, np.float32)]); r = np.concatenate([np.zeros(d, np.float32), r])
    if i < 0:
        l, r = l[-i:], r[-i:]; i = 0
    if i >= N or len(l) == 0:
        return
    l, r = l[: N - i], r[: N - i]
    bus[i:i + len(l), 0] += l; bus[i:i + len(r), 1] += r


def bed(x_fn, a, b, gain, fi=0.025, fo=0.025, pan=0.0, width=1.0):
    a, b = max(0.0, a - fi / 2), min(T_END, b + fo / 2)
    n = int((b - a) * SR)
    if n > 0:
        place(AMB, x_fn(n) * env(n, fi, fo), a, gain, pan=pan, width=width)


def cut_at(x, t_rel, rel=0.02):
    k = int(t_rel * SR)
    if 0 < k < len(x):
        r = int(rel * SR); x = x[: k + r].copy(); x[k:k + r] *= rc(r)[::-1][: len(x) - k]
    return x


def add(buf, x, t):
    i = int(t * SR)
    if i < len(buf):
        buf[i:i + len(x)] += x[: len(buf) - i]


# ------------------------------------------------------------------ the long's own sounds (synthesised)
def engine(n, rpm=900):
    t = t_(n); f = rpm / 60 * 2 * (1 + 0.02 * np.sin(2 * np.pi * 0.4 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = sum(np.sin(k * ph) / k for k in range(1, 9)) + 0.4 * band(R.standard_normal(n), 80, 900)
    return norm(band(x, 30, 1200))


def engine_start(d=2.4):
    n = int(d * SR); t = t_(n); x = np.zeros(n)
    k = int(0.7 * SR); x[:k] = band(R.standard_normal(k), 300, 2500) * (0.5 + 0.5 * np.sin(2 * np.pi * 9 * t[:k])) ** 2  # smooth crank (no gate steps)
    e = engine(n - k, 1100) * np.clip(t_(n - k) / 0.3, 0, 1); x[k:] += 1.2 * e
    return norm(x) * env(n, 0.01, 0.4)


def car_pass(d=4.0, rpm=1500):
    n = int(d * SR); t = t_(n); g = np.exp(-((t - d / 2) / (d / 5)) ** 2)
    return norm((engine(n, rpm) + 0.8 * band(pink(n), 200, 3000)) * g) * env(n, 0.05, 0.3)


def tires(n):
    t = t_(n); x = band(pink(n), 100, 1400) * 0.6
    for c in np.arange(0.4, n / SR, 0.9 + 0.3 * R.random()):
        i = int(c * SR); m = int(0.08 * SR)
        if i + m < n:
            x[i:i + m] += thump(55, 0.08, 0.2)[:m] * 0.8
    return norm(x)


def turn_signal(n):
    x = np.zeros(n); c = 0.0
    while c < n / SR - 0.05:
        k = click(2400, 0.03, 500); i = int(c * SR); x[i:i + len(k)] += k
        k2 = click(1900, 0.03, 420); i2 = int((c + 0.36) * SR)
        if i2 + len(k2) < n:
            x[i2:i2 + len(k2)] += 0.8 * k2
        c += 0.72
    return x


def espresso(n):
    x = 0.25 * band(R.standard_normal(n), 300, 2000)
    for _ in range(max(1, int(n / SR / 9))):
        i = int(R.uniform(0, max(1, n - 3 * SR))); m = int(R.uniform(1.4, 2.6) * SR)
        if i + m < n:
            x[i:i + m] += band(R.standard_normal(m), 2500, 9000) * np.sin(np.pi * t_(m) / (m / SR)) * 1.5
    return norm(x)


def crockery(n):
    x = np.zeros(n)
    for _ in range(int(n / SR * 0.8)):
        i = int(R.uniform(0, n - 0.4 * SR)); m = int(0.35 * SR); tt = t_(m); f = R.uniform(1800, 3200)
        x[i:i + m] += (np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.08) + 0.5 * np.sin(2 * np.pi * f * 1.6 * tt) * np.exp(-tt / 0.05)) * R.uniform(0.3, 1)
    return norm(x) if np.abs(x).max() > 0 else x


def diesel(n):
    return norm(band(engine(n, 650) + 0.5 * band(pink(n), 25, 200), 25, 700))


def applause(d=3.0):
    n = int(d * SR); x = np.zeros(n)
    for _ in range(int(d * 140)):
        i = int(R.uniform(0, n - 0.03 * SR)); m = int(0.012 * SR)
        x[i:i + m] += band(R.standard_normal(m), 800, 6000) * R.uniform(0.3, 1)
    return norm(reverb(x, rt=0.7, wet=0.3, hi=6000))[:n] * env(n, 0.15, 1.0)


def kids(n):
    w = walla(n, 9); return norm(band(w * (1 + 0.3 * np.sin(2 * np.pi * 0.3 * t_(n))), 400, 2500))


def flag(n):
    m = band(R.standard_normal(n), 3, 14); m = np.clip(m / (np.abs(m).max() + 1e-9), 0, 1)
    return norm(band(R.standard_normal(n), 300, 3000) * m)


def crow(d=1.6):
    n = int(d * SR); x = np.zeros(n)
    for c in (0.0, 0.55):
        m = int(0.32 * SR); tt = t_(m); f = 620 - 80 * tt / 0.32
        s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5 + band(R.standard_normal(m), 600, 3000)
        i = int(c * SR); x[i:i + m] += band(s, 400, 3500) * np.sin(np.pi * tt / 0.32)
    return norm(reverb(x, rt=1.4, wet=0.5, hi=4000))[:n] * env(n, 0.001, 0.3)


def pizz(f=392.0, d=0.5):
    return pluck(f, d, bright=0.7)


def mug_clink(d=0.5):
    n = int(d * SR); tt = t_(n)
    return norm(np.sin(2 * np.pi * 1650 * tt) * np.exp(-tt / 0.06) + 0.5 * band(R.standard_normal(n), 2000, 8000) * np.exp(-tt / 0.006)) * env(n, 0.001, 0.05)


def room(n):
    return norm(band(pink(n), 40, 500))


def phone_ring_dark(d=2.4):
    n = int(d * SR); t = t_(n); f = np.where(np.sin(2 * np.pi * 20 * t) > 0, 440, 480)
    g = ((t % 2.0) < 1.2).astype(float)
    return norm(reverb(band(np.sin(2 * np.pi * np.cumsum(f) / SR) * g, 300, 3000) * env(n, 0.01, 0.05), rt=1.0, wet=0.4, hi=4000))[:n] * env(n, 0.001, 0.4)


# ------------------------------------------------------------------ DX
pieces = {p["id"]: p for p in json.load(open(f"{E}/takes/pieces.json"))}


def speech_db(x):
    n = int(0.01 * SR); f = x[: len(x) // n * n].reshape(-1, n); e = (f.astype(np.float64) ** 2).mean(1)
    e = e[10 * np.log10(e + 1e-12) > -40]
    return 10 * np.log10(e.mean() + 1e-12) if len(e) else -40.0


take_db, cache = {}, {}
for v in T["voices"]:
    cache[v["id"]] = rd(f"{E}/takes/chained/{v['id']}.wav")
by_take = {}
for v in T["voices"]:     # level per TAKE; a phone / TV line (its own band chain) is levelled as its own group
    key = v["take"] + (":" + v["who"] if v["who"].endswith(("_PHONE", "_TV")) else "")
    v["lvl"] = key
    by_take.setdefault(key, []).append(v["id"])
for tk, ids in by_take.items():
    x = np.concatenate([cache[i] for i in ids]); take_db[tk] = speech_db(x)
single = [tk for tk, ids in by_take.items() if len(ids) == 1]
mean_single = float(np.mean([take_db[t] for t in single])) if single else -20.0
OFFS = {1: -1.5, 2: -1.0}                                  # the cold open: intimate
LINE = {"L022": -5.0, "L023": -5.0, "L176": -7.0,          # a small TV speaker in the room
        "L127": -2.0, "L130": -2.0, "L141": 0.0, "L143": 0.0,     # phone lines (the informant stays on top of TRAIL's room)
        "L134": -6.0,                                       # Ryan far across the street
        "L087": -1.5, "L088": -1.0, "L105": -2.0, "L226": -1.0, "L242": -2.0, "L107": 1.0}
PAN = {"L105": -0.2, "L134": 0.35, "L176": 0.3, "L022": 0.25, "L023": 0.25, "L006": -0.15, "L027": 0.15}
events, spans = [], []
for v in T["voices"]:
    x = cache[v["id"]]; tk = v["lvl"]
    vo = v["who"] == "ZERO_VO"
    base = take_db[tk]
    target = -20.0 + (-1.0 if vo else 0.0) + OFFS.get(BT[v["beat"]]["scene"], 0.0) + LINE.get(v["id"], 0.0)
    g = target - base
    if tk in single:                                        # a single line: 60 % of the way (a whisper stays a whisper)
        g = 0.6 * (target - base) + 0.4 * (target - mean_single)
    place(DX, x, v["at"], g, pan=PAN.get(v["id"], 0.0))
    events.append({"id": v["id"], "beat": v["beat"], "speech_start": v["s0"], "speech_end": v["s1"], "gain_db": round(float(g), 2)})
    spans.append((v["s0"], v["s1"]))
vmask = np.zeros(N, np.float32)
for a, b in spans:
    vmask[int(max(0, a - 0.08) * SR):int(min(T_END, b + 0.25) * SR)] = 1
k = int(0.12 * SR)
vmask = np.convolve(vmask, np.ones(k, np.float32) / k, "same").astype(np.float32)

# ------------------------------------------------------------------ AMB: one bed per location (scene cuts)
first = {}
for b in T["beats"]:
    first.setdefault(b["scene"], b["t0"])
S = lambda n: first[n]  # noqa: E731
SE = lambda n: first.get(n + 1, T_END)  # noqa: E731
CLICK = round(s1("L257b") + 0.35, 3)       # the keypad button at midnight: everything hard-cuts here

# 1 house, 5 a.m.
bed(lambda n: 0.6 * fridge(n) + 0.4 * room(n), S(1), S(2), -47, fi=0.3)
bed(lambda n: crickets(n, 2), S(1), S(2), -50, fi=0.3)
# 2 the town at dawn
bed(wind, S(2), S(3), -37); bed(lambda n: band(pink(n), 20, 110), S(2), S(3), -40)
place(AMB, train_horn(), t0(10) + 0.8, -38, width=1)
# 3 morning kitchen
bed(fridge, S(3), S(4), -42); bed(simmer, S(3), S(4), -46, pan=-0.3, width=0); bed(lambda n: crickets(n, 1), S(3), t0(26), -52)
# 4 road (39-41), bank back office at dawn (42-54)
bed(wind, S(4), t0(42), -40); bed(lambda n: engine(n, 800), t0(39) + 2.0, t0(41), -40)
bed(lambda n: 0.5 * hum(n, 120, 0.6) + 0.5 * hvac(n), t0(42), S(5), -33)
bed(vacuum, t0(42), S(5), -44, pan=0.7, width=0)
# 5 Sunday Table café
bed(lambda n: room(n), S(5), S(6), -40); bed(espresso, S(5), S(6), -44, pan=0.3, width=0); bed(crockery, S(5), S(6), -42)
bed(diesel, S(5), S(6), -42, pan=-0.4)
# 6 bank lobby 9 a.m.
bed(lambda n: 0.5 * hum(n, 120, 0.3) + 0.4 * hvac(n), S(6), S(7), -33); bed(walla, S(6), S(7), -37)
# 7 Boris's glass office: the bank muffled behind glass
bed(lambda n: band(walla(n), 200, 900), S(7), S(8), -44); bed(hvac, S(7), S(8), -38)
# 8 back office 10 a.m. + 9 Zero's desk (the reel's bank: dips under the threat, room tone only after the delete)
R0, R1 = t0(101) + 0.06, t0(104)


def office(n, a=S(8)):
    t = a + t_(n); g = np.where((t >= R0) & (t < R1), 0.0, 1.0)
    k = int(0.02 * SR); g = np.convolve(g, np.ones(k) / k, "same")
    return (0.5 * hum(n, 120, 0.3) + 0.4 * hvac(n)) * g + 0.4 * hvac(n) * db(-6) * (1 - g)


def murmur(n, a=S(8)):
    t = a + t_(n); g = np.ones(n)
    g[(t >= t0(100)) & (t < t0(103))] = db(-6)
    g[(t >= R0) & (t < R1)] = 0.0
    g[(t >= t0(106)) & (t < t0(107))] = 0.15            # ⏸ every head turned: the office holds its breath
    k = int(0.15 * SR)
    return walla(n) * np.convolve(g, np.ones(k) / k, "same")


bed(office, S(8), S(10), -32); bed(murmur, S(8), S(10), -38)
# 10 Boris's glass office (108-109) → Zero's desk, the corridor (110-113)
bed(lambda n: band(walla(n), 200, 900), S(10), t0(110), -44); bed(hvac, S(10), t0(110), -38)
bed(lambda n: 0.5 * hum(n, 120, 0.3) + 0.4 * hvac(n), t0(110), S(11), -33); bed(walla, t0(110), S(11), -40)
# 11 parking lot, noon
bed(cicadas, S(11), S(12), -37); bed(highway, S(11), S(12), -38); bed(heat_hiss, S(11), S(12), -49)
# 12 Gray's sedan
bed(lambda n: car_hush(n), S(12), S(13), -40); bed(turn_signal, S(12), S(13), -40, width=0)
# 13 outside the school, inside Zero's car
bed(car_hush, S(13), S(14), -41); bed(lambda n: engine(n, 750), S(13), t0(138), -46)
bed(lambda n: band(kids(n), 300, 1500), S(13), S(14), -44)
# 14 TRAIL: the outside (139), then the law sounds like a room
bed(wind, S(14), t0(140), -38); bed(flag, S(14), t0(140), -44, pan=0.3)
bed(lambda n: 0.5 * hum(n, 120, 0.5) + 0.5 * hvac(n), t0(140), S(15), -33)
# 15 under the water tower, dusk
bed(wind, S(15), S(16), -38); bed(lambda n: crickets(n, 2), S(15), S(16), -47)
# 16 evening kitchen (154 = the garage door)
bed(fridge, S(16), S(17), -42); bed(lambda n: crickets(n, 3), S(16), S(17), -48); bed(simmer, t0(155), S(17), -47, pan=-0.3, width=0)
# 17 garage (187-196) → the house at night (197-210) → the car starts (211)
RS0, RS1 = s0("L192") - 0.05, s1("L192") + 1.0


def garage(n, a=S(17)):
    t = a + t_(n); g = np.where((t >= RS0) & (t < RS1), db(-10), 1.0)
    k = int(0.02 * SR); g = np.convolve(g, np.ones(k) / k, "same")
    return (bulb(n) + 0.5 * crickets(n, 2)) * g


bed(garage, S(17), t0(197), -40); bed(highway, S(17), t0(197), -47)
bed(lambda n: 0.6 * fridge(n) + 0.4 * room(n), t0(197), t0(211), -47); bed(lambda n: crickets(n, 2), t0(197), S(18), -48)
# 18 Old Route 9
bed(lambda n: engine(n, 1400), S(18), S(19), -40); bed(tires, S(18), S(19), -41)
bed(lambda n: sodium(n) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.4 * t_(n)) ** 2), S(18), S(19), -44)
# 19 La Burbuja laundromat — a washer ends its cycle before «به من زنگ نزن…»
W_END = t0(239) - 0.9


def drums(n, a=S(19)):
    t = a + t_(n); g = np.where(t >= W_END + 0.5, db(-6), 1.0)
    k = int(0.3 * SR); g = np.convolve(g, np.ones(k) / k, "same")
    return washers(n) * g


bed(drums, S(19), S(20), -37); bed(flicker_tubes, S(19), S(20), -41); bed(sodium, S(19), S(20), -46); bed(highway, S(19), S(20), -46)
# 20 the car at midnight — everything hard-cuts on the key click
bed(car_hush, S(20), CLICK, -40, fo=0.02); bed(sodium, S(20), CLICK, -46, fo=0.02); bed(lambda n: crickets(n, 2), S(20), CLICK, -48, fo=0.02)
# 21 the tease (258 a dark room, 259 the garage, 260 Vincent's office, 261 the tower at night), the invitation (car), the end
bed(room, t0(258), t0(259), -44); bed(bulb, t0(259), t0(260), -44); bed(lambda n: 0.5 * hum(n, 120, 0.3) + 0.5 * room(n), t0(260), t0(261), -42)
bed(wind, t0(261), t0(262), -40); bed(car_hush, t0(262), t0(264), -41); bed(lambda n: crickets(n, 2), t0(262), t0(264), -49)
bed(wind, t0(264), t0(265), -44); bed(lambda n: crickets(n, 1), t0(264), t0(265), -50)

# ------------------------------------------------------------------ FX: foley on the action frames
def steps(a, b, f=110, every=0.5, gain=-33, pan=0.0, fade_db=0.0):
    tt, j = a, 0
    while tt < b - 0.15:
        place(FX, thump(f, 0.15, 0.3), tt, gain + fade_db * j, pan=pan); tt += every; j += 1


def clock(a, b, gain=-37, pan=0.4, stop=None):
    tt, j = a, 0
    while tt < b - 0.05 and (stop is None or tt < stop):
        place(FX, clock_tick(j % 2 == 1), tt, gain, pan=pan); tt += 1.0; j += 1


def door_swing():
    x = np.zeros(int(1.0 * SR)); x[:int(0.6 * SR)] += 0.5 * creak(0.6)
    th = thump(85, 0.25, 0.4); x[int(0.55 * SR):int(0.55 * SR) + len(th)] += th
    return x


def glass_clink(d=0.5):
    n = int(d * SR); t = t_(n)
    x = sum(a_ * np.sin(2 * np.pi * f * t) * np.exp(-t / dd) for a_, f, dd in ((1, 2350, .12), (.6, 3900, .07), (.4, 5100, .05)))
    return norm(x) * env(n, 0.001, 0.05)


def car_door():
    x = thump(62, 0.35, 0.35); y = np.zeros(int(0.45 * SR)); y[:len(x)] += x
    c_ = click(1800, 0.04, 300); y[int(0.03 * SR):int(0.03 * SR) + len(c_)] += 0.5 * c_
    return norm(reverb(y, rt=0.6, wet=0.25, hi=4000))[: len(y)]


# 1: the phone buzz on the bedside table — the series' first sound
place(FX, phone_buzz(2), 0.15, -16)
place(FX, click(2200, 0.05, 420), t0(2) + 0.2, -30)                 # he switches it off
place(FX, rustle(0.6), t0(6) + 0.2, -38)                             # buttoning the jacket
place(FX, click(2200, 0.05, 420), t0(8) + 0.15, -32); place(FX, rustle(0.5), t0(8) + 0.5, -38)   # the phone shut, in the pocket
# 2: the title — the buzz one octave down through a 3 s tail
tb = phone_buzz(2, f=86.0); tb = norm(reverb(np.concatenate([tb, np.zeros(int(3.0 * SR))]), rt=3.0, wet=0.5, hi=3000))
place(STG, tb, t0(11) + 0.15, -20, width=1)
# 3: kitchen
clock(t0(13) + 0.3, S(4), -39, -0.4)
place(FX, rustle(0.5), t0(17) + 0.1, -36)                            # the envelope opens
place(FX, click(1800, 0.05, 300), t0(21) + 0.1, -36)                # the pen
place(FX, click(2600, 0.04, 500), t0(24) + 0.1, -32)                # the TV clicks off
place(FX, mug_clink(), t0(25) + 0.15, -36)
steps(t0(26) + 0.05, t0(26) + 1.4, 120, 0.45, -38)
place(FX, rustle(0.5), t0(27) + 0.1, -37)                            # the pie box lid
place(FX, click(1500, 0.05, 280), t0(34) + 0.1, -34)                # the flip phone picked up
place(FX, door_swing(), t0(35) + 1.0, -36, pan=0.4)
place(FX, key_tap(), t0(38) + 0.2, -34); place(FX, key_tap(), t0(38) + 0.32, -36)   # keys
# 4: road and bank
place(FX, engine_start(), t0(39) + 0.15, -30, pan=-0.2)
place(FX, car_pass(3.6), t0(40) - 0.3, -32, width=1)
steps(t0(41) + 0.3, t0(42), 100, 0.55, -40)
clock(t0(42) + 0.25, S(5), -33, 0.45)
place(FX, mug_clink(), t0(43) + 0.15, -34); place(FX, click(1600, 0.05, 300), t0(43) + 1.3, -38)
[place(FX, key_tap(), t0(44) + d, -38, pan=0.1) for d in (0.0, 0.2, 0.34, 0.9, 1.06)]
place(FX, ping(1.8), t0(45) + 0.12, -30)                             # the glass ping: red dots
[place(FX, blip(2100 + 120 * j), t0(45) + 0.2 + 0.07 * j, -34 + j, pan=-0.05) for j in range(4)]
[place(FX, blip(2300 + 90 * j), t0(48) + 0.1 + 0.08 * j, -38) for j in range(3)]
place(FX, click(2000, 0.04, 400), t0(50) + 0.2, -36)                # the mouse
place(FX, click(3200, 0.05, 700), t0(53) + 0.4, -24)                # the USB click
place(FX, tape_peel(), t0(54) + 0.3, -30)
# 5: café
place(FX, chime(), t0(55) + 0.5, -34, pan=0.3)
place(FX, rustle(0.5), t0(57) + 0.2, -38)
place(FX, rustle(0.6), t0(60) + 0.15, -37)                           # the pie box handed over
place(FX, car_pass(4.0, 700), t0(63) + 0.1, -33, width=1)           # the diesel pulls away
# 6: the lobby
clock(S(6) + 0.3, S(7), -36, 0.45)
[place(AMB, phone_ring_far(), t, -44, pan=0.6) for t in (t0(65) + 1.0, t0(72) + 0.5)]
place(FX, rustle(0.6), t0(66) + 0.3, -37)                            # the brochure
place(FX, whoosh(0.45), t0(74) + 0.05, -36); place(FX, ping(1.6), t0(74) + 0.3, -32)   # the CASE FILE card
# 7: Boris's office
place(FX, creak(0.7), t0(83) + 0.4, -34)                             # chair spring
place(FX, thump(90, 0.12, 0.3), t0(83) + 0.2, -38)                   # the pat on the shoulder
# 8: the announcement
place(FX, applause(3.4), t0(89) + 0.05, -30, width=1)
clock(t0(90), t0(95), -35, 0.45)
# 9: Zero's desk (Reel 1's bank, frame for frame)
place(FX, knock(), t0(95) + 0.05, -27, pan=-0.25); place(FX, knock(), t0(95) + 0.19, -27, pan=-0.25)
place(AMB, phone_ring_far(), t0(95) + 1.6, -40, pan=0.6)
place(FX, squeak(), t0(96) + 0.03, -31, pan=-0.1)
[place(FX, blip(2100 + 120 * j), t0(97) + 0.08 + 0.07 * j, -34 + j) for j in range(4)]
place(FX, rustle(0.6), t0(98) + 0.03, -32)
place(FX, thump(70, 0.2, 0.25), t0(100) + 0.04, -28, pan=0.1)
place(FX, click(2800, 0.05, 400), t0(101) + 0.06, -14, pan=0.05)     # the delete key
place(FX, band(R.standard_normal(int(0.07 * SR)), 3000, 12000) * env(int(0.07 * SR), 0.001, 0.05), t0(101) + 0.06, -30)
place(FX, rustle(0.5), t0(103) + 0.08, -35, pan=0.1)                 # the tie
place(FX, wheels(), t0(104) + 0.03, -31, pan=-0.1)
steps(t0(105) + 0.05, t0(106), 110, 0.5, -31, -0.1, -1.5)            # Boris walks away
clock(t0(95) + 0.25, t0(110), -31, 0.45, stop=t0(101) + 0.06)        # the bank clock STOPS on the delete key
# 10
place(FX, mug_clink(), t0(110) + 0.25, -30)                          # the mug into the box
place(FX, creak(0.5), t0(110) + 0.8, -38)
steps(t0(113) + 0.1, t0(114), 105, 0.55, -34)
clock(t0(113) + 0.3, S(11), -35, 0.45)                               # the clock ticks again
# 11: the lot
steps(t0(114) + 0.05, t0(117), 95, 0.56, -36)
place(FX, creak(0.6), t0(114) + 0.9, -34)                            # the box
place(FX, car_door(), t0(117) + 0.04, -28, pan=-0.35)                 # Gray's car door
place(FX, whoosh(0.35), t0(119) - 0.05, -38); place(FX, click(1400, 0.05, 260), t0(119) + 0.25, -28)   # the card lands
place(FX, creak(0.5), t0(123) + 0.15, -33)                           # the knuckles on the box
place(FX, car_pass(4.2, 900), t0(124) - 0.2, -31, width=1)            # the sedan pulls away on hot asphalt
# 12/13
place(FX, rustle(0.4), t0(126) + 0.1, -40)
place(FX, engine_start(2.0), t0(138) + 0.1, -32); place(FX, car_pass(3.0, 1200), t0(138) + 1.2, -40)
# 14
place(FX, dial_tone(1.6), t0(145) + 0.1, -30, pan=0.1)
place(FX, click(1500, 0.05, 280), t0(144) + 0.1, -36)
clock(t0(140) + 0.2, S(15), -36, 0.45)
place(FX, rustle(0.5), t0(147) + 0.2, -38)
# 15
place(AMB, crow(), t0(148) + 1.2, -40, pan=0.5)
place(FX, rustle(0.5), t0(152) + 0.2, -36)                           # the wallet
# 16
place(FX, thump(60, 0.5, 0.4), t0(154) + 0.3, -32); place(FX, creak(0.9), t0(154) + 0.1, -36)   # the garage door
clock(t0(155) + 0.2, S(17), -38, -0.4)
for tt in np.arange(s1("L159") - 0.6, s1("L160") + 0.2, 1.0):    # the clock louder in the breath before the lie
    place(FX, clock_tick(), tt, -33, pan=-0.4)
steps(t0(161) + 0.05, t0(161) + 1.2, 120, 0.35, -36)
place(FX, rustle(0.6), t0(165) + 0.2, -36)                           # the hug
place(FX, door_swing(), t0(167) + 0.02, -27, pan=0.35)
[place(FX, glass_clink(), t0(167) + 0.3 + d, -32 - 2 * j, pan=0.25) for j, d in enumerate((0.0, 0.09, 0.21))]
place(FX, band(R.standard_normal(int(0.45 * SR)), 1500, 6000) * env(int(0.45 * SR), 0.05, 0.12), t0(169) + 0.06, -33)
place(FX, click(1300, 0.05, 250), t0(169) + 0.5, -30)
place(FX, thump(140, 0.12, 0.5), t0(173) + 0.3, -34)                 # the fridge door
place(FX, glass_clink(0.4), t0(174) + 0.3, -30); place(FX, glass_clink(0.4), t0(175) + 0.2, -33)   # cheers
place(FX, thump(85, 0.2, 0.3), t0(183) + 0.1, -40)
# 17
place(FX, click(2600, 0.05, 500), t0(187) + 0.06, -31); place(FX, tape_peel(), t0(187) + 0.45, -33)
place(FX, click(3200, 0.05, 700), t0(188) + 0.1, -32)                # the USB in the laptop
[place(FX, key_tap(), t0(189) + d, -38) for d in (0.0, 0.18, 0.5)]
place(FX, door_swing(), t0(205) - 0.2, -36, pan=-0.3)
place(FX, engine_start(), t0(211) + 0.2, -30)
# 19
place(FX, chime(), t0(215) + 0.3, -36, pan=-0.3)                     # the laundromat door
place(FX, rustle(0.5), t0(219) + 0.2, -38)
place(FX, rustle(0.6), t0(222) + 0.1, -36)                           # the 300 dollars
place(FX, whoosh(0.45), t0(233) + 0.05, -36); place(FX, ping(1.6), t0(233) + 0.3, -32)   # CASE FILE
place(FX, buzzer(), W_END, -32, pan=0.3)                             # a washer ends its cycle
place(FX, click(1500, 0.05, 280), t0(240) + 0.1, -34)
place(FX, car_pass(4.6, 700), t0(242) - 0.4, -30, width=1)            # the pickup crawls past
steps(t0(243) + 0.3, t0(244), 140, 0.55, -36)                        # steps on sand
# 20
place(FX, whoosh(0.3), t0(244) + 0.2, -40); place(FX, click(1400, 0.05, 260), t0(244) + 0.5, -32)   # the card on the dashboard
place(AMB, car_pass(5.0, 800), t0(247) + 0.5, -46, width=1)            # a truck far away
place(FX, click(2200, 0.05, 420), t0(254) + 0.06, -29); place(FX, click(3200, 0.03, 700), t0(254) + 0.15, -33)  # the phone opens
place(FX, click(3000, 0.04, 700), CLICK, -24)                         # the button — no answer
# 21
place(FX, phone_ring_dark(2.4), t0(258) + 0.1, -30, pan=-0.2)
place(FX, click(1600, 0.04, 300), t0(260) + 0.2, -36)
place(FX, phone_buzz(2), t0(265) + 0.4, -18, pan=-0.05)               # the signature, then silence

# ------------------------------------------------------------------ MX: the score (own synthesis)
D2, F2, E2, Bb1, Cs2 = 73.42, 87.31, 82.41, 58.27, 69.30
# 1: one low DRONE note under «و هنوز نمی‌دونم به کی», hard cut on the title card
d0, d1 = s0("L009") + 0.4, t0(11)
dn = int((d1 - d0 + 0.2) * SR)
dr = norm(bowed(D2, dn / SR, vib=0.003, bright=900)[:dn]) * env(dn, 1.2, 0.0)
place(MX, cut_at(dr, d1 - d0), d0, -24, width=1)
# 3: FAMILY figure with Ryan's entrance, out before «نمی‌ریم»; Vincent's walking pizzicato on the ring's glint
f0_, f_out = t0(26), s0("L037") - 0.25
fam = np.zeros(int((f_out - f0_ + 2.5) * SR)); tt = 0.0
while f0_ + tt < f_out - 0.5:
    add(fam, pluck(220.0, 2.0), tt); add(fam, pluck(174.61, 2.2), tt + 0.8); tt += 2.4
fam = cut_at(reverb(norm(fam), rt=1.1, wet=0.25, hi=4000)[: len(fam)], f_out - f0_, 0.15)
place(MX, fam * env(len(fam), 0.01, 0.02), f0_, -26, width=1)
for j, f in enumerate((392.0, 440.0, 493.88, 392.0)):
    place(MX, pizz(f, 0.4), t0(23) + 0.25 + 0.16 * j, -36, pan=0.25)
# 4: SEED (THE DIAL notes 1-2) as the red dots light up; out before «پول هیچ‌وقت انقدر مؤدب نیست»
s0_, s1_ = t0(45) + 0.3, t0(49)
L = s1_ - s0_ - 0.05
x1 = note(bowed(D2, L), 0.9, 1.2); y = note(bowed(F2, max(0.5, L - 1.4)), 0.5, 1.0)
x2 = np.zeros_like(x1); x2[int(1.4 * SR):int(1.4 * SR) + len(y)] = y[: len(x2) - int(1.4 * SR)]
sub = np.sin(2 * np.pi * 36.71 * t_(len(x1))) * env(len(x1), 0.9, 1.2) * 0.5
seed = reverb(norm(x1 + 0.8 * x2 + sub), rt=2.0, wet=0.3, hi=2500)[: len(x1)] * env(len(x1), 0.01, 0.6)
place(MX, seed, s0_, -22, width=1)


def gray_fall(at, gain=-23, length=4.0):
    """Gray's motif: a slow minor-second fall D3 -> C#3, bowed, no melody (he never hurries)"""
    a_ = note(bowed(146.83, 1.6, vib=0.002, bright=1000), 0.4, 0.6)
    b_ = note(bowed(138.59, max(0.8, length - 1.2), vib=0.002, bright=900), 0.2, 0.9)
    gf = np.zeros(int(length * SR)); gf[:len(a_)] += a_[: len(gf)]; o = int(1.2 * SR); gf[o:o + len(b_)] += b_[: len(gf) - o]
    place(MX, reverb(norm(gf), rt=1.6, wet=0.3, hi=2200)[: len(gf)] * env(len(gf), 0.05, 0.5), at, gain, width=1)


def gray_sting(at, gain=-19):
    a_ = note(bowed(D2, 0.9, vib=0.002, bright=900), 0.01, 0.4); b_ = note(bowed(Cs2, 2.0, vib=0.002, bright=800), 0.06, 1.3)
    st = np.zeros(int(2.8 * SR)); st[:len(a_)] += a_; st[int(0.45 * SR):int(0.45 * SR) + len(b_)] += b_
    st[:int(0.9 * SR)] += 0.9 * np.sin(2 * np.pi * 36.7 * t_(int(0.9 * SR))) * np.exp(-t_(int(0.9 * SR)) / 0.22)
    st = reverb(norm(st), rt=1.8, wet=0.3, hi=2500)[: len(st)] * env(len(st), 0.004, 0.8)
    place(STG, st, at, gain, width=1)


# 5: Gray's fall softly on the last (wordless) picture of the café
gray_fall(t0(63) + 0.3, -26, min(4.0, t1(63) - t0(63) - 0.2))
# 9: the GRAY sting ON the name «گری» (+0.05 s); DRONE from «خانواده» to Boris's phone (scene 10)
gray_sting(isl("L098", -1)[0] + 0.05)
d0, d1 = isl("L104", -1)[0], s0("L108")
dn = int((d1 - d0 + 0.2) * SR)
dr = norm(bowed(D2, dn / SR, vib=0.003, bright=900)[:dn]) * (0.55 + 0.45 * np.clip(t_(dn) / 3.0, 0, 1)) * env(dn, 1.0, 0.0)
place(MX, cut_at(dr, d1 - d0), d0, -21, width=1)
# 11: after «پسرِ خوبی است» and ⏸3, with the sedan leaving: Gray's fall, then a DRONE to the scene cut
gray_fall(t0(124) + 0.2, -23, 4.0)
d0, d1 = t0(124) + 2.5, S(12)
dn = int((d1 - d0 + 0.2) * SR)
place(MX, cut_at(norm(bowed(D2, dn / SR, vib=0.003, bright=900)[:dn]) * env(dn, 1.0, 0.0), d1 - d0), d0, -24, width=1)
# 13: on «و منو دید» only Gray's fall with a sub hit
gray_sting(s1("L137") + 0.05, -18)
# 15: THE DIAL notes 1-2 on a lone nylon guitar under the last line, cut on the cut home
g0 = s0("L153") + 0.2; gl = S(16) - g0
gt = np.zeros(int((gl + 0.1) * SR))
add(gt, pluck(146.83, 2.6, 0.45), 0.0); add(gt, pluck(174.61, 2.6, 0.45), 1.1)
gt = cut_at(reverb(norm(gt), rt=1.4, wet=0.3, hi=3500)[: len(gt)], gl - 0.02)
place(MX, gt, g0, -24, width=1)
# 16: FAMILY under Eva's question, out 0.25 s before the lie; back with C4 on Ryan's hug
f0_, f_out = s0("L159"), s0("L160") - 0.25
fam = np.zeros(int((f_out - f0_ + 2.5) * SR))
add(fam, pluck(220.0, 2.0), 0.0); add(fam, pluck(174.61, 2.2), 0.8)
fam = cut_at(reverb(norm(fam), rt=1.1, wet=0.25, hi=4000)[: len(fam)], f_out - f0_, 0.15)
place(MX, fam * env(len(fam), 0.01, 0.02), f0_, -24, width=1)
h0 = s0("L165"); hl = max(2.0, t0(166) - h0 - 0.1)
hug = np.zeros(int((hl + 0.1) * SR))
add(hug, pluck(220.0, 2.0), 0.0); add(hug, pluck(174.61, 2.0), 0.7); add(hug, pluck(261.63, 2.6), 1.4)
hug = cut_at(reverb(norm(hug), rt=1.2, wet=0.28, hi=4000)[: len(hug)], hl, 0.3)
place(MX, hug * env(len(hug), 0.01, 0.05), h0, -24, width=1)
# 17: COPY (THE DIAL notes 1-3, a cold pulse-synth) on «ولی من کپی‌شو دارم», HARD CUT to silence on «…اخراجم کرد که مقصر باشم»
c0 = isl("L187", -1)[0]; cl = s0("L192") - 0.05 - c0
cp = np.zeros(int((cl + 1.5) * SR))
for j, f in enumerate((D2, F2, E2)):
    add(cp, pulse_synth(f, 1.4), j * 0.6)
for tt in np.arange(2.0, cl, 1.8):                 # the low pulse holds on D under the evidence
    add(cp, 0.6 * pulse_synth(D2, 1.7), tt)
cp = cut_at(norm(cp) * env(len(cp), 0.05, 0.0), cl)
place(MX, cp, c0, -24, width=1)
# 19: Knox's two low dissonant notes as the pickup crawls past (no note on «به من زنگ نزن…»)
k0 = t0(242) + 0.3; kl = min(3.6, t1(242) + 1.0 - k0)
kx = np.zeros(int(kl * SR))
a_ = note(bowed(43.65, kl, vib=0.001, bright=500), 0.6, 1.0); b_ = note(bowed(46.25, kl - 0.5, vib=0.001, bright=500), 0.5, 1.0)
kx[:len(a_)] += a_[: len(kx)]; kx[int(0.5 * SR):int(0.5 * SR) + len(b_)] += b_[: len(kx) - int(0.5 * SR)]
place(MX, reverb(norm(kx), rt=1.6, wet=0.25, hi=1500)[: len(kx)] * env(len(kx), 0.3, 0.8), k0, -22, width=1)
# 20: PULSE from «صفر یعنی هیچی»; THEME (all four notes, for the first time) + RISER under «به کی زنگ بزنم؟»;
# the key click: END STING, hard cut to silence (the black)
p0 = isl("L254", -1)[0]
hb = heartbeat(CLICK - p0 + 0.3, 84, 104)
place(MX, cut_at(hb * env(len(hb), 0.6, 0.0), CLICK - p0), p0, -24)
th0 = s0("L257b"); thl = CLICK - th0
th = np.zeros(int((thl + 2) * SR))
for j, f in enumerate((D2, F2, E2, Bb1)):
    add(th, note(bowed(f, 1.3 if j < 3 else 2.0, vib=0.003, bright=1000), 0.08, 0.4), j * 0.42)
th = reverb(norm(th), rt=1.6, wet=0.3, hi=2500)[: len(th)]
place(MX, cut_at(th, thl), th0, -20, width=1)
r0_ = th0 - 1.2
rz = riser(CLICK - r0_ + 0.3)
place(MX, cut_at(rz * env(len(rz), 0.4, 0.0), CLICK - r0_), r0_, -22, width=1)
place(STG, sub_hit(1.8), CLICK, -14); place(STG, ping(1.8), CLICK + 0.01, -26)
# 21: the tease — a soft pulse + a short riser, cut on the «قسمت ۲» card; the invitation: no music; the end: the buzz
q0, q1 = t0(258) + 0.2, t0(261)
hb = heartbeat(q1 - q0 + 0.3, 80, 92)
place(MX, cut_at(hb * env(len(hb), 0.5, 0.0), q1 - q0), q0, -26)
rz = riser(3.2)
place(MX, cut_at(rz * env(len(rz), 0.3, 0.0), 3.2 - 0.02), q1 - 3.2, -24, width=1)
place(STG, sub_hit(1.4), q1, -20)

# ------------------------------------------------------------------ ducking + sum
MX *= (1 - (1 - db(-18)) * vmask)[:, None]
AMB *= (1 - (1 - db(-6)) * vmask)[:, None]
MX += STG
del STG
mix = DX + MX + AMB + FX
nf = int(0.02 * SR)
mix[-nf:] *= rc(nf)[::-1][:, None].astype(np.float32)


def wf(p, x):
    y = np.clip(np.round(x.astype(np.float64) * 8388607.0), -8388608, 8388607).astype(np.int32)
    b3 = np.zeros((y.size, 3), np.uint8); v = y.reshape(-1).astype(np.int64) & 0xFFFFFF
    b3[:, 0] = v & 255; b3[:, 1] = (v >> 8) & 255; b3[:, 2] = (v >> 16) & 255
    with wave.open(p, "wb") as w:
        w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR); w.writeframes(b3.tobytes())


pk = float(np.abs(mix).max()); sc = min(1.0, 0.7 / pk)
for name, x in (("premix", mix), ("stem_dx", DX), ("stem_mx", MX), ("stem_amb", AMB), ("stem_fx", FX)):
    wf(f"{OUT}/{name}.wav", x * sc)
hc = {k_: VC.hard_cuts(x.mean(1) * sc, SR) for k_, x in (("mx", MX), ("fx", FX), ("amb", AMB))}
json.dump({"events": events, "scale": sc, "click": CLICK, "hard_cuts": {k_: v[:30] for k_, v in hc.items()},
           "hard_cut_counts": {k_: len(v) for k_, v in hc.items()}}, open(f"{OUT}/plan.out.json", "w"), indent=1)
print("scale", round(sc, 3), "hard cuts", {k_: (len(v), v[:6]) for k_, v in hc.items()})

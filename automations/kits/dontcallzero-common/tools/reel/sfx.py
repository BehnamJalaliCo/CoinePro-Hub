"""Don't Call Zero — the series' synthesised sound library (own work, no sample, no licence: SOUND_BIBLE §9).
Every sound is built here from sines and seeded noise. Lines from the 12-08 demo (tools/sound-demo/mix.py) plus the
beds, foley and cues of the rest of reel 1. numpy only."""
import numpy as np

SR = 48000
R = np.random.default_rng(20261208)
db = lambda d: 10 ** (d / 20)  # noqa: E731
t_ = lambda n: np.arange(n) / SR  # noqa: E731
# ---------------------------------------------------------------- helpers
def rc(n):  # raised-cosine 0->1
    return 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, max(1, n)))
def env(n, a=0.01, r=0.02):  # attack/release envelope (every placed sound gets a release: no hard cut — craft)
    e = np.ones(n); na, nr = min(n, int(a * SR)), min(n, int(r * SR))
    e[:na] *= rc(na); e[n - nr:] *= rc(nr)[::-1]; return e
def band(x, lo, hi, soft=0.15):  # FFT band-pass with soft edges
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); m = np.ones_like(f)
    if lo > 0: m *= np.clip((f - lo * (1 - soft)) / (lo * soft * 2 + 1e-9), 0, 1)
    if hi < SR / 2: m *= np.clip((hi * (1 + soft) - f) / (hi * soft * 2 + 1e-9), 0, 1)
    return np.fft.irfft(X * m, len(x))
def pink(n):
    X = np.fft.rfft(R.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / SR); f[0] = f[1]
    y = np.fft.irfft(X / np.sqrt(f), n); return y / (np.abs(y).max() + 1e-9)
def norm(x, peak=1.0): return x * (peak / (np.abs(x).max() + 1e-12))
def rms_db(x): return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)
def reverb(x, rt=1.2, wet=0.35, pre=0.012, hi=6000):
    n = int(rt * SR); ir = R.standard_normal(n) * np.exp(-6.9 * t_(n) / rt); ir = band(ir, 120, hi)
    ir = np.concatenate([np.zeros(int(pre * SR)), ir / np.sqrt(np.sum(ir ** 2))])
    L = len(x) + len(ir); F = 1 << int(np.ceil(np.log2(L)))
    y = np.fft.irfft(np.fft.rfft(x, F) * np.fft.rfft(ir, F), F)[:L]
    out = np.zeros(L); out[:len(x)] = x * (1 - wet); out += wet * y * 0.5; return out
# ---------------------------------------------------------------- synth: foley / sfx
def phone_buzz(pulses=2, on=0.42, off=0.16, f=172.0):
    """vibrating flip phone in a plastic evidence bag on a steel table: motor tone + rattle + bag crinkle."""
    n = int(pulses * (on + off) * SR); t = t_(n); g = np.zeros(n)
    for k in range(pulses):
        a = int(k * (on + off) * SR); b = a + int(on * SR); g[a:b] = env(b - a, 0.015, 0.03)
    wob = f * (1 + 0.01 * np.sin(2 * np.pi * 7 * t))
    ph = 2 * np.pi * np.cumsum(wob) / SR
    motor = sum(np.sin(k * ph) / k for k in (1, 3, 5, 7))
    rattle = band(R.standard_normal(n), 900, 4200) * (0.5 + 0.5 * np.sign(np.sin(ph)))
    crinkle = band(R.standard_normal(n), 2500, 9000) * (R.random(n) < 0.004).astype(float)
    crinkle = np.convolve(crinkle, np.exp(-t_(int(0.004 * SR)) / 0.001), "same")
    return norm((0.55 * motor + 0.5 * rattle + 0.3 * crinkle) * g) * env(n, 0.005, 0.03)
def metal_tap(f0=1900.0):  # the cuff chain taps the steel once
    n = int(0.6 * SR); t = t_(n)
    x = sum(a * np.sin(2 * np.pi * f0 * m * t) * np.exp(-t / d) for a, m, d in ((1, 1, .12), (.6, 1.73, .08), (.4, 2.91, .05), (.3, 4.2, .03)))
    x += 0.4 * band(R.standard_normal(n), 3000, 12000) * np.exp(-t / 0.004)
    return norm(x) * env(n, 0.001, 0.05)
def creak(dur=0.7):  # chair creak: stick-slip friction pulses
    n = int(dur * SR); t = t_(n); rate = 38 + 25 * np.sin(np.pi * t / dur)
    ph = np.cumsum(rate) / SR; imp = (np.diff(np.floor(ph), prepend=0) > 0).astype(float)
    body = np.exp(-t_(int(0.03 * SR)) / 0.006) * np.sin(2 * np.pi * 420 * t_(int(0.03 * SR)))
    x = np.convolve(imp, body, "same") + 0.2 * band(R.standard_normal(n), 300, 1800) * np.sin(np.pi * t / dur)
    return norm(x) * env(n, 0.05, 0.1)
def sub_hit(dur=2.2):  # the cold open's last beat: a sub-bass drop
    n = int(dur * SR); t = t_(n); f = 30 + 22 * np.exp(-t / 0.18)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.75)
    x += 0.5 * band(R.standard_normal(n), 20, 160) * np.exp(-t / 0.08)
    return norm(x) * env(n, 0.004, 0.3)
def clock_tick(tock=False):  # a dry wall-clock escapement tick
    n = int(0.09 * SR); t = t_(n); f = 3100 if not tock else 2600
    x = band(R.standard_normal(n), 1800, 7000) * np.exp(-t / 0.0025) + 0.6 * np.sin(2 * np.pi * (f / 3.4) * t) * np.exp(-t / 0.012)
    x += 0.25 * np.sin(2 * np.pi * f * t) * np.exp(-t / 0.006)
    return norm(x) * env(n, 0.0005, 0.02)
def key_tap():
    n = int(0.05 * SR); t = t_(n)
    x = band(R.standard_normal(n), 1500, 8000) * np.exp(-t / 0.003) + 0.3 * np.sin(2 * np.pi * 180 * t) * np.exp(-t / 0.01)
    return norm(x) * env(n, 0.0005, 0.01)
def blip(f=2200.0, d=0.06):  # soft data tick for each red dot
    n = int(d * SR); t = t_(n); return np.sin(2 * np.pi * f * t) * np.exp(-t / 0.018) * env(n, 0.002, 0.02)
def knock():  # knuckle on a hollow cubicle partition
    n = int(0.25 * SR); t = t_(n)
    x = np.sin(2 * np.pi * 185 * t) * np.exp(-t / 0.035) + 0.5 * np.sin(2 * np.pi * 410 * t) * np.exp(-t / 0.02)
    x += 0.5 * band(R.standard_normal(n), 800, 5000) * np.exp(-t / 0.004)
    return norm(x) * env(n, 0.001, 0.05)
def squeak(d=0.45):  # monitor stand swivel
    n = int(d * SR); t = t_(n); f = 1150 + 500 * (t / d) + 40 * np.sin(2 * np.pi * 23 * t)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.6 + 0.4 * np.sin(2 * np.pi * 31 * t)) + 0.3 * band(R.standard_normal(n), 900, 3000)
    return norm(x) * env(n, 0.04, 0.12) * np.sin(np.pi * t / d)
def whoosh(d=0.6):  # soft paper-card swish (the CASE FILE card)
    n = int(d * SR); t = t_(n); x = R.standard_normal(n); out = np.zeros(n)
    for k, (lo, hi) in enumerate(((400, 1200), (900, 2600), (1800, 5000))):
        out += band(x, lo, hi) * np.exp(-((t / d - (0.35 + 0.15 * k)) / 0.18) ** 2)
    return norm(out) * env(n, 0.02, 0.1)
def rustle(d=0.7):
    n = int(d * SR); m = (R.random(n) < 0.02).astype(float)
    m = np.convolve(m, np.exp(-t_(int(0.01 * SR)) / 0.002), "same")
    return norm(band(R.standard_normal(n), 1500, 9000) * m + 0.05 * band(R.standard_normal(n), 500, 4000)) * env(n, 0.05, 0.15)
def train_horn(d=3.2):  # distant diesel horn chord, far away across the desert
    n = int(d * SR); t = t_(n); x = np.zeros(n)
    for f in (311.1, 370.0, 466.2):
        x += sum(np.sin(2 * np.pi * f * k * t) / k ** 1.3 for k in range(1, 8))
    x = band(x, 200, 1400) * env(n, 0.35, 1.0)
    return norm(reverb(x, rt=2.6, wet=0.7, hi=2500))
def phone_ring_far(d=1.9):  # an office desk phone, far down the floor
    n = int(d * SR); t = t_(n); f = np.where(np.sin(2 * np.pi * 16 * t) > 0, 1020, 1240)
    g = ((t % 0.95) < 0.8).astype(float); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * g
    return norm(reverb(band(x, 600, 2500) * env(n, 0.01, 0.05), rt=0.9, wet=0.6, hi=4000))
# ---------------------------------------------------------------- synth: ambience beds
def hum(n, f=120.0, buzz=0.35):  # fluorescent ballast: mains harmonics + 120 Hz-gated hiss
    t = t_(n); am = 1 + 0.03 * band(R.standard_normal(n), 0.1, 3)
    x = sum(np.sin(2 * np.pi * f * k * t + R.random() * 6) / k ** 1.1 for k in range(1, 9))
    hiss = band(R.standard_normal(n), 2500, 7000) * (0.5 + 0.5 * np.sin(2 * np.pi * f * t) ** 8)
    return norm(x * am) + buzz * norm(hiss)
def hvac(n): return norm(band(pink(n), 60, 900) * (1 + 0.1 * np.sin(2 * np.pi * 0.07 * t_(n))))
def wind(n):
    g = band(R.standard_normal(n), 0.05, 0.4); g = 0.55 + 0.45 * g / (np.abs(g).max() + 1e-9)
    return norm(band(pink(n), 120, 2600) * g)
def vacuum(n):
    t = t_(n); f = 410 * (1 + 0.02 * np.sin(2 * np.pi * 0.3 * t))
    x = 0.4 * np.sin(2 * np.pi * np.cumsum(f) / SR) + band(R.standard_normal(n), 500, 2200)
    return norm(band(x, 300, 1800) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.11 * t)))
def walla(n, voices=7):  # a distant office murmur: syllable-rate modulated formant noise, no words
    out = np.zeros(n)
    for _ in range(voices):
        lo = R.uniform(250, 500); m = band(R.standard_normal(n), 2, 6); m = np.clip(m / (np.abs(m).max() + 1e-9), 0, 1)
        out += band(R.standard_normal(n), lo, lo * 4) * m * (0.5 + 0.5 * np.sin(2 * np.pi * R.uniform(.05, .2) * t_(n) + R.random() * 6))
    return norm(band(out, 250, 3200))
# ---------------------------------------------------------------- synth: score (original)
def bowed(f, d, vib=0.004, bright=1100):  # a bowed low-string / synth-cello voice
    n = int(d * SR); t = t_(n); fv = f * (1 + vib * np.sin(2 * np.pi * 5.2 * t) * np.clip(t / 0.8, 0, 1))
    ph = 2 * np.pi * np.cumsum(fv) / SR
    x = sum(np.sin(k * ph + 0.3 * k) / k for k in range(1, 14)) + 0.6 * sum(np.sin(k * ph * 1.003) / k for k in range(1, 10))
    return band(x, f * 0.8, bright) + 0.08 * band(R.standard_normal(n), 200, 2000) * (0.5 + 0.5 * np.sin(ph))
def note(x, a, r):
    return x * env(len(x), a, r)


# ---------------------------------------------------------------- reel 1, shots 13-30 (added for the full reel)
def lowpass_noise(n, lo, hi):
    return band(R.standard_normal(n), lo, hi)


def cicadas(n):  # noon parking lot: pulsed high band noise, a slow swell
    t = t_(n)
    pulse = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 26 * t))
    x = band(R.standard_normal(n), 4200, 7500) * (0.6 + 0.4 * pulse)
    return norm(x * (0.65 + 0.35 * np.sin(2 * np.pi * 0.15 * t + 1.0)))


def highway(n):  # a distant highway: low band noise, cars passing as slow swells
    t = t_(n)
    sw = sum(np.exp(-((t - R.uniform(0, n / SR)) / R.uniform(1.0, 2.2)) ** 2) for _ in range(max(1, n // (SR * 3))))
    return norm(band(pink(n), 60, 600) * (0.55 + 0.45 * sw / (np.max(sw) + 1e-9)))


def heat_hiss(n):
    return norm(band(R.standard_normal(n), 6500, 11000))


def fridge(n):  # a fridge compressor hum (60 Hz mains world)
    t = t_(n)
    x = sum(np.sin(2 * np.pi * 60 * k * t + R.random() * 6) / k ** 1.4 for k in range(1, 7))
    return norm(x + 0.15 * band(R.standard_normal(n), 100, 600))


def simmer(n):  # a pot simmering: small bubble pops on a low boil hiss
    x = 0.25 * band(R.standard_normal(n), 300, 2500)
    for _ in range(int(n / SR * 7)):
        i = int(R.uniform(0, n - 0.05 * SR)); m = int(0.03 * SR); tt = t_(m); f = R.uniform(350, 900)
        x[i:i + m] += np.sin(2 * np.pi * f * tt * (1 + 3 * tt)) * np.exp(-tt / 0.008) * R.uniform(0.3, 1.0)
    return norm(x)


def crickets(n, k=3):  # faint crickets outside: tone-burst chirps, a few insects at different rates
    out = np.zeros(n)
    for j in range(k):
        f = R.uniform(4300, 4900); rate = R.uniform(1.6, 2.6); ph = R.uniform(0, 1)
        t = t_(n); x = np.sin(2 * np.pi * f * t)
        g = np.zeros(n)
        c = ph / rate
        while c < n / SR:
            for p in range(3):
                a = int((c + p * 0.022) * SR); b = a + int(0.014 * SR)
                if b < n:
                    g[a:b] = np.hanning(b - a)
            c += 1 / rate
        out += x * g * R.uniform(0.5, 1.0)
    return norm(out)


def bulb(n):  # the bare garage bulb's buzz
    t = t_(n)
    x = sum(np.sin(2 * np.pi * 120 * k * t) / k ** 0.9 for k in range(1, 12)) * (1 + 0.04 * np.sin(2 * np.pi * 0.3 * t))
    return norm(band(x, 100, 3000))


def fan(n):
    return norm(band(pink(n), 180, 2200) * (1 + 0.02 * np.sin(2 * np.pi * 37 * t_(n))))


def washers(n):  # laundromat drums rumbling + the tumble thumps of a dryer
    t = t_(n)
    rum = band(pink(n), 35, 260) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.9 * t))
    th = np.zeros(n)
    for c in np.arange(0.3, n / SR, 1.15):
        i = int(c * SR); m = int(0.12 * SR)
        if i + m < n:
            tt = t_(m); th[i:i + m] += np.sin(2 * np.pi * 70 * tt) * np.exp(-tt / 0.03)
    return norm(rum + 0.5 * th)


def flicker_tubes(n):  # buzzing tubes with an unsteady flicker
    h = hum(n, 120, 0.6)
    g = np.ones(n)
    for _ in range(int(n / SR * 1.5)):
        i = int(R.uniform(0, n - 0.2 * SR)); m = int(R.uniform(0.03, 0.15) * SR)
        g[i:i + m] *= R.uniform(0.2, 0.6)
    k = int(0.01 * SR)
    return norm(h * np.convolve(g, np.ones(k) / k, "same"))


def sodium(n):  # the sodium street lamp's narrow hum
    t = t_(n)
    return norm(sum(np.sin(2 * np.pi * 120 * k * t) / k ** 2 for k in (1, 2, 3)) + 0.05 * band(R.standard_normal(n), 200, 900))


def car_hush(n):
    return norm(band(pink(n), 35, 320))


def buzzer(d=0.9):  # a washer ends its cycle: two short square-ish beeps
    n = int(d * SR); t = t_(n); x = np.sign(np.sin(2 * np.pi * 1180 * t)) * 0.6 + np.sin(2 * np.pi * 2360 * t) * 0.2
    g = ((t < 0.32) | ((t > 0.45) & (t < 0.77))).astype(float)
    k = int(0.004 * SR)
    return norm(band(x * np.convolve(g, np.ones(k) / k, "same"), 300, 6000)) * env(n, 0.002, 0.03)


def chime(d=1.6):  # the laundromat door chime: two bell partial sets
    n = int(d * SR); t = t_(n); x = np.zeros(n)
    for f0, dt in ((1318.5, 0.0), (1046.5, 0.22)):
        i = int(dt * SR); tt = t[: n - i]
        x[i:] += sum(a * np.sin(2 * np.pi * f0 * m * tt) * np.exp(-tt / dd) for a, m, dd in ((1, 1, .7), (.4, 2.76, .25), (.25, 5.4, .1)))
    return norm(x) * env(n, 0.001, 0.2)


def thump(f=90.0, d=0.18, grit=0.3):  # a soft body/foot thump
    n = int(d * SR); t = t_(n)
    x = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.035) + grit * band(R.standard_normal(n), 300, 3000) * np.exp(-t / 0.01)
    return norm(x) * env(n, 0.001, 0.04)


def click(f=3500.0, d=0.04, body=600.0):  # a small plastic/mechanical click
    n = int(d * SR); t = t_(n)
    x = band(R.standard_normal(n), 1500, 9000) * np.exp(-t / 0.0015) + 0.5 * np.sin(2 * np.pi * body * t) * np.exp(-t / 0.006)
    return norm(x) * env(n, 0.0003, 0.008)


def tape_peel(d=0.55):
    n = int(d * SR); t = t_(n)
    am = np.clip(np.sin(np.pi * t / d), 0, 1) * (0.5 + 0.5 * (R.random(n) < 0.08))
    return norm(band(R.standard_normal(n), 900, 7000) * am) * env(n, 0.02, 0.05)


def dial_tone(d=1.0):  # a phone-line dial tone (350 + 440 Hz), through the phone band
    n = int(d * SR); t = t_(n)
    return norm(band(np.sin(2 * np.pi * 350 * t) + np.sin(2 * np.pi * 440 * t), 300, 3400)) * env(n, 0.01, 0.03)


def snicker(d=0.7):  # a suppressed snicker: three breathy puffs, no words
    n = int(d * SR); t = t_(n); x = np.zeros(n)
    for c in (0.05, 0.22, 0.38):
        i = int(c * SR); m = int(0.12 * SR)
        x[i:i + m] += band(R.standard_normal(m), 900, 4500) * np.hanning(m)
    return norm(x) * env(n, 0.01, 0.05)


def wheels(d=0.7):  # office chair wheels rolling back on carpet tiles
    n = int(d * SR); t = t_(n)
    return norm(band(R.standard_normal(n), 120, 1400) * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * t)) * np.sin(np.pi * t / d)) * env(n, 0.02, 0.05)


def printer(d=1.8):  # a distant office printer pass
    n = int(d * SR); t = t_(n)
    x = band(R.standard_normal(n), 400, 2500) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 9 * t))) + 0.3 * np.sin(2 * np.pi * 180 * t)
    return norm(reverb(x * env(n, 0.1, 0.2), rt=0.8, wet=0.5, hi=3000))


def ping(d=2.6):  # the small glassy reveal ping + a sub
    n = int(d * SR); t = t_(n)
    x = np.sin(2 * np.pi * 2637 * t) * np.exp(-t / 0.6) + 0.35 * np.sin(2 * np.pi * 5274 * t) * np.exp(-t / 0.25)
    x += 0.8 * np.sin(2 * np.pi * 41.2 * t) * np.exp(-t / 0.35)
    return norm(reverb(x * env(n, 0.002, 0.3), rt=1.6, wet=0.35, hi=7000))[:n]


def pluck(f, d=2.2, bright=0.5):  # a warm nylon/baritone guitar note (additive, high partials die first)
    n = int(d * SR); t = t_(n)
    x = sum((bright ** (k - 1)) / k * np.sin(2 * np.pi * f * k * t * (1 + 0.0004 * k)) * np.exp(-t * (1.6 + 0.9 * k))
            for k in range(1, 12))
    x += 0.15 * band(R.standard_normal(n), 800, 4000) * np.exp(-t / 0.004)
    return norm(band(x, 70, 3500)) * env(n, 0.002, 0.3)


def pulse_synth(f, d, rate=4.0):  # a cold low pulse-synth note (filtered saw, pulsing)
    n = int(d * SR); t = t_(n)
    saw = sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 16))
    am = 0.55 + 0.45 * (0.5 + 0.5 * np.cos(2 * np.pi * rate * t))
    return norm(band(saw * am, f * 0.8, 900)) * env(n, 0.08, 0.3)


def heartbeat(d, bpm0=100.0, bpm1=100.0):  # the PULSE: a soft sub heartbeat, may accelerate
    n = int(d * SR); x = np.zeros(n); c = 0.0
    while c < d:
        bpm = bpm0 + (bpm1 - bpm0) * c / max(d, 1e-9)
        for off, a in ((0.0, 1.0), (0.17, 0.6)):
            i = int((c + off) * SR); m = int(0.22 * SR)
            if i + m < n:
                tt = t_(m); x[i:i + m] += a * np.sin(2 * np.pi * 48 * tt) * np.exp(-tt / 0.06)
        c += 60.0 / bpm
    return norm(x)


def riser(d):  # filtered noise opening upward + a low bowed string, rising into the end (no clicks: band mix)
    n = int(d * SR); t = t_(n); p = t / d
    w = R.standard_normal(n)
    edges = [150, 400, 900, 1800, 3200, 5500]
    x = np.zeros(n)
    for i in range(len(edges) - 1):
        gain = np.clip((p - i / (len(edges) - 1)) * (len(edges) - 1), 0, 1) ** 1.5
        x += band(w, edges[i], edges[i + 1]) * gain
    s = bowed(73.42, d, vib=0.003, bright=1400)
    return norm((0.6 * norm(x) + 0.5 * norm(s)) * p ** 1.6)

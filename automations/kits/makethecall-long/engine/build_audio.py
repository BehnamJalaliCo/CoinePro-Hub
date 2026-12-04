#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Data-driven sound design for MAKE THE CALL long videos (episode_long.json + its `audio` block from direction.json):
- Narrator upfront; character voices slightly panned; phone calls telephone-EQ'd
- Chapter-changing dark modern suspense score (-18 dB ducked under voice)
- DIRECTED ambience: rain ONLY on rain/window shots with smooth fades (never constant noise)
- Rich procedural SFX on every story event + risers into decisions + brand red-phone RING
- -14 LUFS (+/-0.5) & <= -1 dBTP via 4x oversampled limiter
"""
import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))  # (-I leaves the script's folder out)
import voice_clean as VC  # noqa: E402

ROOT = Path(__file__).resolve().parent
SR = 48000

# the narrator centred; each character slightly to one side (direction.json audio.speaker_pan overrides)
SPEAKER_PAN = {"N": 0.0}
# ⟨2026-12-04⟩ the long's whole-film buffers are worked in steps of this many samples (~87 s): a 27-minute long
# (owner 2026-12-04) held ~6 GB in one go (every temporary a whole-film float64 copy) and the workshop's runner caps
# at 4 GiB; stepped, the same numbers come out (the rain's level now summed in float64, see add_directed_rain).
CHUNK = 1 << 22


def load_voice_processed(ogg_path: Path, is_phone: bool, trim: list | None = None) -> np.ndarray:
    """Load voice line, apply speaker EQ, trim to voice_trim (build_episode: speech only, never the TTS tail noise),
    DC out, 10 ms / 50 ms raised-cosine fades."""
    if is_phone:
        af = "highpass=f=310,lowpass=f=3400,acompressor=threshold=-16dB:ratio=3:attack=5:release=60,aecho=0.85:0.85:22|44:0.14|0.07"
    else:
        af = "highpass=f=70,equalizer=f=3100:t=q:w=1.4:g=2.0,acompressor=threshold=-15dB:ratio=2.8:attack=6:release=80"

    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(ogg_path), "-af", af, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
        capture_output=True,
        check=True,
    ).stdout
    sig = np.frombuffer(raw, dtype=np.float32).copy()

    if trim and len(trim) == 2:
        i0 = max(0, int(round(trim[0] * SR)))
        i1 = min(len(sig), int(round(trim[1] * SR)))
        if i1 > i0 + 100:
            sig = sig[i0:i1].copy()

    # DC out + raised-cosine fades (10 ms in, 50 ms out): an edge never steps (voice_clean, owner 2026-12-03)
    sig -= float(sig.mean())
    fi, fo = min(int(VC.FADE_IN * SR), len(sig) // 4), min(int(VC.FADE_OUT * SR), len(sig) // 3)
    if fi > 1:
        sig[:fi] *= (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, fi))).astype(np.float32)
    if fo > 1:
        sig[-fo:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fo))).astype(np.float32)

    if is_phone:
        rng = np.random.default_rng(abs(hash(ogg_path.name)) % (2**31))
        sig = np.tanh(sig * 2.0) / np.tanh(2.0)
        hiss = np.diff(rng.standard_normal(len(sig)).astype(np.float32), prepend=0.0)
        t = np.arange(len(sig), dtype=np.float32) / SR
        hum = np.sin(2 * np.pi * 60.0 * t) * 0.002 + np.sin(2 * np.pi * 180.0 * t) * 0.001
        fade = np.minimum(1.0, np.minimum(np.arange(len(sig)), np.arange(len(sig))[::-1]) / (0.04 * SR))
        sig = sig * 0.92 + (hiss * 0.005 + hum) * fade
    return sig.astype(np.float32)


def add_mono(buf: np.ndarray, t: float, sig: np.ndarray, gain: float = 1.0, pan: float = 0.0):
    n = buf.shape[0]
    i0 = int(round(t * SR))
    if i0 >= n or i0 + len(sig) <= 0:
        return
    s0 = max(0, -i0)
    d0 = max(0, i0)
    ln = min(len(sig) - s0, n - d0)
    if ln <= 0:
        return
    ang = (np.clip(pan, -1.0, 1.0) + 1.0) * 0.25 * np.pi
    seg = sig[s0:s0 + ln]
    # ⟨2026-12-03⟩ never a sound cut off mid-waveform: a note/noise still sounding at its last sample (a 0.25 s bass
    # note ends at ~18 % of its level) gets a 20 ms raised-cosine release. Without it Long 01's bed had a «tick» at
    # every eighth note: heard at line ends and as a crackle over the whole end screen (voice_clean.hard_cuts).
    tail = seg[-min(len(seg), int(0.001 * SR)):]
    if len(seg) > 8 and float(np.abs(tail).max()) > 1e-4:
        fo = min(int(0.020 * SR), len(seg) // 3)
        seg = seg.copy()
        seg[-fo:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fo))).astype(seg.dtype)
    buf[d0:d0 + ln, 0] += seg * (np.cos(ang) * gain)
    buf[d0:d0 + ln, 1] += seg * (np.sin(ang) * gain)


# ---------- Procedural SFX Synthesizers ----------

def synth_rotary_ring(dur: float = 0.85, short: bool = False) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    clapper = 0.5 + 0.5 * np.maximum(0.0, np.sin(2 * np.pi * 24.0 * t)) ** 2.2
    gong1 = (
        0.50 * np.sin(2 * np.pi * 1940.0 * t)
        + 0.35 * np.sin(2 * np.pi * 2830.0 * t)
        + 0.25 * np.sin(2 * np.pi * 4120.0 * t)
        + 0.15 * np.sin(2 * np.pi * 5610.0 * t)
    )
    gong2 = 0.45 * np.sin(2 * np.pi * 2110.0 * t) + 0.30 * np.sin(2 * np.pi * 3190.0 * t)
    stop_t = dur * (0.62 if short else 0.78)
    drive = np.where(t < stop_t, clapper, 0.0)
    decay = np.where(t < stop_t, 1.0, np.exp(-(t - stop_t) * 14.0))
    atk = 1.0 - np.exp(-t * 300.0)
    body = (gong1 * (0.35 + 0.65 * drive) + gong2 * 0.4 * drive) * decay * atk
    clack = np.sin(2 * np.pi * 680.0 * t) * np.exp(-t * 120.0) * 0.25
    return ((body * 0.48) + clack).astype(np.float32)


def synth_rollup_door(dur: float = 1.1) -> np.ndarray:
    """Metallic corrugated roll-up storage door rattle + clank."""
    rng = np.random.default_rng(606)
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    slats = np.maximum(0.0, np.sin(2 * np.pi * 14.5 * t)) ** 4
    metal = (
        0.4 * np.sin(2 * np.pi * 185.0 * t)
        + 0.3 * np.sin(2 * np.pi * 390.0 * t)
        + 0.2 * np.sin(2 * np.pi * 740.0 * t)
    )
    noise = np.diff(rng.standard_normal(n).astype(np.float32), prepend=0.0)
    rumble = np.convolve(rng.standard_normal(n).astype(np.float32), np.ones(48, dtype=np.float32) / 48.0, mode="same")
    env = np.sin(np.pi * t / dur) ** 0.6
    clank = np.sin(2 * np.pi * 310.0 * np.maximum(0.0, t - dur * 0.85)) * np.exp(-np.maximum(0.0, t - dur * 0.85) * 32.0) * (t >= dur * 0.85)
    return ((metal * slats * 0.55 + noise * slats * 0.14 + rumble * 0.45) * env + clank * 0.65).astype(np.float32)


def synth_bolt_clack() -> np.ndarray:
    """Heavy metallic bolt cutters snapping through a brass padlock."""
    dur = 0.42
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(21)
    snap = np.diff(rng.standard_normal(n).astype(np.float32), prepend=0.0) * np.exp(-t * 85.0) * 0.85
    ring = (
        0.55 * np.sin(2 * np.pi * 1620.0 * t)
        + 0.40 * np.sin(2 * np.pi * 2740.0 * t)
        + 0.25 * np.sin(2 * np.pi * 4350.0 * t)
    ) * np.exp(-t * 22.0) * (1.0 - np.exp(-t * 1500.0))
    thump = np.sin(2 * np.pi * 115.0 * t) * np.exp(-t * 36.0) * 0.60
    return (snap + ring * 0.55 + thump).astype(np.float32)


def synth_heavy_door_creak(dur: float = 0.75) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    rate = 34.0 - 15.0 * (t / dur)
    imp = (np.sin(2 * np.pi * np.cumsum(rate / SR)) > 0.91).astype(np.float32)
    res = np.sin(2 * np.pi * 195.0 * t) * 0.6 + np.sin(2 * np.pi * 340.0 * t) * 0.4
    k = np.exp(-np.arange(110, dtype=np.float32) / 22.0)
    wood = np.convolve(imp, k / k.sum(), mode="same")
    seal = np.sin(2 * np.pi * 72.0 * t) * np.exp(-t * 12.0) * 0.45
    return (wood * res * np.sin(np.pi * t / dur) * 1.4 + seal).astype(np.float32)


def synth_gavel_slam() -> np.ndarray:
    dur = 0.35
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    thump = np.sin(2 * np.pi * (80.0 + 140.0 * np.exp(-t * 60.0)) * t) * np.exp(-t * 20.0)
    rng = np.random.default_rng(18)
    crack = np.diff(rng.standard_normal(n).astype(np.float32), prepend=0.0) * np.exp(-t * 90.0) * 0.35
    return (thump * 0.85 + crack).astype(np.float32)


def synth_paper(dur: float = 0.36, snap: bool = False) -> np.ndarray:
    rng = np.random.default_rng(404 if snap else 202)
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    hp = np.diff(rng.standard_normal(n).astype(np.float32), prepend=0.0)
    sm = np.convolve(hp, np.ones(6, dtype=np.float32) / 6.0, mode="same")
    if snap:
        env = np.exp(-t * 16.0) * (1.0 - np.exp(-t * 500.0))
        thump = np.sin(2 * np.pi * 135.0 * t) * np.exp(-t * 42.0) * 0.45
        return (sm * env * 0.65 + thump).astype(np.float32)
    env = (np.sin(np.pi * t / dur) ** 0.9) * (0.65 + 0.35 * np.sin(2 * np.pi * 14.0 * t))
    return (sm * env * 0.48).astype(np.float32)


def synth_kaching() -> np.ndarray:
    dur = 0.72
    n = int(SR * dur)
    out = np.zeros(n, dtype=np.float32)
    rng = np.random.default_rng(777)
    noise = rng.standard_normal(int(SR * 0.12)).astype(np.float32)
    clack = np.diff(noise, prepend=0.0) * np.exp(-np.arange(len(noise)) / (SR * 0.02)) * 0.55
    out[:len(clack)] += clack
    for off_s, f_base, amp in [(0.02, 2349.32, 0.30), (0.095, 3135.96, 0.42), (0.095, 4698.64, 0.22)]:
        i0 = int(off_s * SR)
        tt = np.arange(n - i0, dtype=np.float32) / SR
        env = np.exp(-tt * 6.5) * (1.0 - np.exp(-tt * 1400.0))
        out[i0:] += amp * np.sin(2 * np.pi * f_base * tt) * env
    return out


def synth_heavy_knock() -> np.ndarray:
    dur = 0.34
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    freq = 68.0 + 135.0 * np.exp(-t * 55.0)
    thump = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 17.0) * (1.0 - np.exp(-t * 1400.0))
    wood = np.sin(2 * np.pi * 245.0 * t) * np.exp(-t * 48.0) * 0.50
    rng = np.random.default_rng(71)
    tap = np.diff(rng.standard_normal(n).astype(np.float32), prepend=0.0) * np.exp(-t * 95.0) * 0.22
    dry = (thump * 0.85 + wood + tap).astype(np.float32)
    wet = dry.copy()
    for d_s, g in [(0.042, 0.20), (0.088, 0.09)]:
        d = int(d_s * SR)
        wet[d:] += dry[:n - d] * g
    return wet


def synth_phone_buzz() -> np.ndarray:
    dur = 0.68
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    g1 = ((t >= 0.0) & (t < 0.22)).astype(np.float32)
    g2 = ((t >= 0.30) & (t < 0.58)).astype(np.float32)
    env = np.convolve(g1 + g2, np.ones(int(SR * 0.015), dtype=np.float32) / (SR * 0.015), mode="same")
    vib = 0.55 * np.sin(2 * np.pi * 168.0 * t) + 0.35 * np.sin(2 * np.pi * 336.0 * t)
    return (vib * env * 0.55).astype(np.float32)


def synth_pickup_click() -> np.ndarray:
    dur = 0.22
    t = np.arange(int(SR * dur), dtype=np.float32) / SR
    c1 = np.sin(2 * np.pi * 920.0 * t) * np.exp(-t * 95.0) * 0.55
    t2 = np.maximum(0.0, t - 0.055)
    c2 = (t >= 0.055) * (np.sin(2 * np.pi * 1420.0 * t2) * np.exp(-t2 * 110.0) * 0.45)
    return (c1 + c2).astype(np.float32)


def synth_footstep(wet: bool = False, seed: int = 1) -> np.ndarray:
    dur = 0.16
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(seed)
    thump = np.sin(2 * np.pi * 88.0 * t) * np.exp(-t * 36.0) * 0.65
    grit = np.diff(rng.standard_normal(n).astype(np.float32), prepend=0.0) * np.exp(-t * (28.0 if wet else 55.0)) * (0.28 if wet else 0.14)
    return (thump + grit).astype(np.float32)


def synth_car_pass(dur: float = 1.8) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    p = t / dur
    freq = 56.0 + 28.0 * np.sin(np.pi * p)
    eng = (np.sin(2 * np.pi * np.cumsum(freq) / SR) + 0.4 * np.sin(2 * np.pi * 2 * np.cumsum(freq) / SR))
    env = np.sin(np.pi * p) ** 1.3
    return (eng * env * 0.35).astype(np.float32)


def synth_whoosh(dur: float = 0.28, pitch_dir: str = "up", seed: int = 7) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    lp = np.convolve(rng.standard_normal(n).astype(np.float32), np.ones(24, dtype=np.float32) / 24.0, mode="same")
    p = t / dur
    f0, f1 = (110.0, 420.0) if pitch_dir == "up" else (380.0, 95.0)
    sub = np.sin(2 * np.pi * np.cumsum(f0 + (f1 - f0) * p) / SR) * 0.25
    env = np.sin(np.pi * p) ** 1.5
    return ((lp * 0.45 + sub) * env).astype(np.float32)


def synth_riser(dur: float = 1.6) -> np.ndarray:
    rng = np.random.default_rng(911)
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    p = t / dur
    freq = 88.0 * (4.5 ** p)
    tone = (
        0.5 * np.sin(2 * np.pi * np.cumsum(freq) / SR)
        + 0.3 * np.sin(2 * np.pi * np.cumsum(freq * 1.012) / SR)
        + 0.2 * np.sin(2 * np.pi * np.cumsum(freq * 1.498) / SR)
    )
    noise = np.diff(rng.standard_normal(n).astype(np.float32), prepend=0.0)
    env = (p ** 2.2) * (1.0 - np.exp(-(dur - t) * 90.0))
    return ((tone * 0.45 + noise * 0.12) * env).astype(np.float32)


def synth_tick(tock: bool = False) -> np.ndarray:
    dur = 0.05
    t = np.arange(int(SR * dur), dtype=np.float32) / SR
    f = 1380.0 if not tock else 1040.0
    env = np.exp(-t * 95.0) * (1.0 - np.exp(-t * 2000.0))
    return (np.sin(2 * np.pi * f * t) * env * 0.35).astype(np.float32)


def synth_sting(dur: float = 1.4) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    f_sub = 42.0 + 68.0 * np.exp(-t * 5.0)
    sub = np.sin(2 * np.pi * np.cumsum(f_sub) / SR) * np.exp(-t * 2.1) * (1.0 - np.exp(-t * 180.0)) * 0.60
    shimmer = (
        0.22 * np.sin(2 * np.pi * 369.99 * t)
        + 0.22 * np.sin(2 * np.pi * 392.00 * t)
        + 0.16 * np.sin(2 * np.pi * 523.25 * t)
    ) * np.exp(-t * 2.5) * (1.0 - np.exp(-t * 220.0))
    return (sub + shimmer).astype(np.float32)


def _normal_f32(rng: np.random.Generator, n: int) -> np.ndarray:
    """rng.standard_normal(n).astype(np.float32): the same numbers, without a whole-film float64 copy."""
    out = np.empty(n, dtype=np.float32)
    for a in range(0, n, CHUNK):
        out[a:a + CHUNK] = rng.standard_normal(min(CHUNK, n - a))
    return out


def add_directed_rain(buf: np.ndarray, rain_windows: list) -> None:
    """Directed rain bed, added into `buf` (stereo): ONLY active during rain/window shots, with 0.55 s fades; zero
    noise elsewhere. ⟨2026-12-04⟩ in CHUNK steps (the same noise and filters as over the whole film: a 64-sample
    margin covers the 36- and 10-tap boxes); the fade envelope's running sum is float64 — a float32 one stopped adding
    the rain's level once ~2 min of rain had passed (spacing 0.5 at 2^22) and lost the rain after ~8 min."""
    n = buf.shape[0]
    if not rain_windows:
        return
    rng = np.random.default_rng(555)
    w1 = _normal_f32(rng, n)
    w2 = _normal_f32(rng, n)
    k1 = 36
    box36 = np.ones(k1, dtype=np.float32) / k1
    box10 = np.ones(10, dtype=np.float32) / 10.0

    env = np.zeros(n, dtype=np.float32)
    for s_t, e_t, g in rain_windows:
        i0 = max(0, int(s_t * SR))
        i1 = min(n, int(e_t * SR))
        if i1 > i0:
            env[i0:i1] = np.maximum(env[i0:i1], float(g))
    fade_n = max(1, int(SR * 0.60))
    pad = fade_n // 2
    margin = 64
    for a in range(0, n, CHUNK):
        b = min(n, a + CHUNK)
        # the fade: a fade_n box over the edge-padded envelope (np.pad mode="edge")
        idx = np.clip(np.arange(a - pad, b + fade_n - 1 - pad), 0, n - 1)
        cs = np.concatenate(([0.0], np.cumsum(env[idx], dtype=np.float64)))
        e = ((cs[fade_n:] - cs[:-fade_n]) / fade_n).astype(np.float32)
        if not e.any():
            continue
        lo, hi = max(0, a - margin), min(n, b + margin)
        rain_l = np.convolve(w1[lo:hi], box36, mode="same")[a - lo:b - lo]
        rain_r = np.convolve(w2[lo:hi], box36, mode="same")[a - lo:b - lo]
        d = np.diff(w1[lo:hi], prepend=0.0) if lo == 0 else np.diff(w1[lo - 1:hi].astype(np.float64))
        patter = np.convolve(d, box10, mode="same")[a - lo:b - lo]
        buf[a:b, 0] += ((rain_l * 0.15 + patter * 0.014) * e).astype(np.float32)
        buf[a:b, 1] += ((rain_r * 0.15 - patter * 0.014) * e).astype(np.float32)


def synth_directed_rain(dur: float, rain_windows: list) -> np.ndarray:
    """The rain bed alone (stereo, `dur` s): add_directed_rain over silence."""
    out = np.zeros((int(round(SR * dur)), 2), dtype=np.float32)
    add_directed_rain(out, rain_windows)
    return out


# ---------- Chapter-Changing Suspense Score ----------

def build_music_bed(ep: dict, total_dur: float) -> np.ndarray:
    """Distinct dark modern suspense arrangement for each chapter (0=ColdOpen, 1..5=Chapters)."""
    n = int(round(SR * total_dur))
    bed = np.zeros((n, 2), dtype=np.float32)
    shots = ep["shots"]

    def m2f(m):
        return 440.0 * (2.0 ** ((m - 69) / 12.0))

    # Chapter time spans: 0 = the cold open, then each chapter card's start
    starts = sorted(c["start"] for c in ep.get("chapters", []))
    t_end_sc = ep["end_screen"]["start"]

    def chapter_at(t: float) -> int:
        return sum(1 for s0 in starts if t >= s0)

    # Musical profiles by style: (bpm, chords[(bass, arp)], style). direction.json audio.music names one per
    # chapter (index 0 = the cold open): the score CHANGES with the story, never one loop for the whole video.
    styles = {
        "sparse_pulse": (104.0, [(38, [50, 57, 62]), (37, [49, 57, 61])], "sparse_pulse"),
        "groove": (100.0, [(40, [52, 55, 59, 64]), (36, [48, 55, 60, 64]), (38, [50, 57, 62, 66]), (35, [47, 54, 59, 62])], "groove"),
        "stealth": (108.0, [(36, [48, 51, 55, 60]), (39, [51, 55, 58, 63]), (32, [44, 51, 56, 60]), (31, [43, 50, 55, 59])], "stealth"),
        "ominous": (86.0,  [(35, [47, 54, 59, 63]), (36, [48, 55, 60, 64]), (31, [43, 50, 55, 59]), (33, [45, 52, 57, 61])], "ominous"),
        "noir": (92.0,  [(33, [45, 52, 57, 60]), (29, [41, 48, 53, 57]), (31, [43, 50, 55, 59]), (28, [40, 47, 52, 56])], "noir"),
        "climax": (112.0, [(38, [50, 53, 57, 62]), (34, [46, 53, 58, 62]), (31, [43, 50, 55, 58]), (33, [45, 52, 57, 61])], "climax"),
    }
    plan = list((ep.get("audio") or {}).get("music") or ["sparse_pulse", "groove", "stealth", "ominous", "noir", "climax"])
    while len(plan) < len(starts) + 1:
        plan.insert(-1, ["stealth", "ominous", "noir", "groove"][len(plan) % 4])  # (the last stays the climax)
    profiles = {i: styles[name] for i, name in enumerate(plan)}

    t = 0.05
    step = 0
    end_music = total_dur - 1.10
    while t < end_music:
        ch = chapter_at(t)
        bpm, chords, style = profiles[ch]
        eighth = 30.0 / bpm
        bar_idx = (step // 8) % len(chords)
        pos = step % 8
        bass_m, arp = chords[bar_idx]

        # End screen (last 20s): softer sustained atmospheric pulse
        es_scale = 0.65 if t >= t_end_sc else 1.0

        # Bass synth voice varies per chapter style
        dur_b = 0.34 if style in ("ominous", "noir") else 0.25
        tt = np.arange(int(SR * dur_b), dtype=np.float32) / SR
        f_b = m2f(bass_m)
        if style == "ominous":
            env_b = np.exp(-tt * 4.2) * (1.0 - np.exp(-tt * 140.0))
            wave_b = np.sin(2 * np.pi * f_b * tt) + 0.22 * np.sin(2 * np.pi * 1.5 * f_b * tt)
            play_bass = pos in (0, 4)
            gain_b = 0.56 if pos == 0 else 0.42
        elif style == "stealth":
            env_b = np.exp(-tt * 9.0) * (1.0 - np.exp(-tt * 320.0))
            wave_b = np.sin(2 * np.pi * f_b * tt) + 0.35 * np.sin(2 * np.pi * 2 * f_b * tt) * np.exp(-tt * 14.0)
            play_bass = pos in (0, 2, 3, 5, 6)
            gain_b = 0.52 if pos == 0 else 0.32
        elif style == "noir":
            env_b = np.exp(-tt * 5.0) * (1.0 - np.exp(-tt * 180.0))
            wave_b = np.sin(2 * np.pi * f_b * tt) + 0.28 * np.sin(2 * np.pi * 2 * f_b * tt) * np.exp(-tt * 9.0)
            play_bass = pos in (0, 3, 6)
            gain_b = 0.52 if pos == 0 else 0.34
        elif style == "climax":
            env_b = np.exp(-tt * 6.0) * (1.0 - np.exp(-tt * 260.0))
            wave_b = np.sin(2 * np.pi * f_b * tt) + 0.42 * np.sin(2 * np.pi * 2 * f_b * tt) * np.exp(-tt * 10.0) + 0.18 * np.sin(2 * np.pi * 3 * f_b * tt)
            play_bass = True
            gain_b = (0.58 if pos % 2 == 0 else 0.34) * es_scale
        else:
            env_b = np.exp(-tt * 6.8) * (1.0 - np.exp(-tt * 220.0))
            wave_b = np.sin(2 * np.pi * f_b * tt) + 0.32 * np.sin(2 * np.pi * 2 * f_b * tt) * np.exp(-tt * 12.0)
            play_bass = (style == "groove") or (pos in (0, 4))
            gain_b = 0.50 if pos % 2 == 0 else 0.28

        if play_bass:
            add_mono(bed, t, (wave_b * env_b * 0.42).astype(np.float32), gain=gain_b, pan=0.0)

        # Melodic / harmonic motif per chapter
        if style == "groove" and pos in (0, 2, 5):
            note = arp[(pos + bar_idx) % len(arp)]
            tp = np.arange(int(SR * 0.36), dtype=np.float32) / SR
            fp = m2f(note + 12)
            plk = (np.sin(2 * np.pi * fp * tp) + 0.25 * np.sin(2 * np.pi * 2 * fp * tp)) * np.exp(-tp * 9.5) * (1.0 - np.exp(-tp * 400.0))
            add_mono(bed, t, (plk * 0.22).astype(np.float32), gain=0.45, pan=-0.24 if pos == 2 else 0.24)
        elif style in ("ominous", "noir") and pos in (0, 4):
            # Moody minor chord shimmer
            tp = np.arange(int(SR * 0.90), dtype=np.float32) / SR
            pad = sum(np.sin(2 * np.pi * m2f(m + 12) * tp) for m in arp[:3]) * 0.12
            pad *= np.exp(-tp * 2.4) * (1.0 - np.exp(-tp * 45.0))
            add_mono(bed, t, pad.astype(np.float32), gain=0.42, pan=0.22 if pos == 0 else -0.22)
        elif style == "stealth" and pos in (1, 4, 7):
            add_mono(bed, t, synth_tick(tock=(pos % 2 == 1)), gain=0.22, pan=0.20 if pos == 1 else -0.20)
        elif style == "climax" and t < t_end_sc and pos in (0, 3, 6):
            note = arp[(pos + bar_idx) % len(arp)]
            tp = np.arange(int(SR * 0.32), dtype=np.float32) / SR
            fp = m2f(note + 12)
            plk = (np.sin(2 * np.pi * fp * tp) + 0.30 * np.sin(2 * np.pi * 2 * fp * tp)) * np.exp(-tp * 8.5) * (1.0 - np.exp(-tp * 400.0))
            add_mono(bed, t, (plk * 0.24).astype(np.float32), gain=0.52, pan=-0.26 if pos == 3 else 0.26)

        step += 1
        t += eighth

    # Tension risers into Title Card & Decisions 1, 2, 3
    if ep.get("title_card"):
        add_mono(bed, ep["title_card"]["start"] - 1.5, synth_riser(1.5), gain=0.50)
    for dec in ep.get("decisions", []):
        add_mono(bed, dec["start"] - 1.6, synth_riser(1.6), gain=0.55)
    add_mono(bed, ep["vote_card"]["start"] - 1.6, synth_riser(1.6), gain=0.58)

    # Subtle clock ticks over the shot ranges direction.json audio.ticks names ([[from, to], ...])
    sh_map = {s["id"]: s for s in shots}
    for a, b in (ep.get("audio") or {}).get("ticks") or []:
        if a not in sh_map or b not in sh_map:
            continue
        t_tk = sh_map[a]["start"] + 0.5
        t_end_tk = sh_map[b]["end"]
        idx_tk = 0
        while t_tk < t_end_tk - 0.1 and t_tk < total_dur:
            add_mono(bed, t_tk, synth_tick(tock=(idx_tk % 2 == 1)), gain=0.24, pan=-0.18 if idx_tk % 2 == 0 else 0.18)
            idx_tk += 1
            t_tk += 0.5

    return bed


def build_sfx(ep: dict, total_dur: float) -> np.ndarray:
    n = int(round(SR * total_dur))
    sfx = np.zeros((n, 2), dtype=np.float32)
    shots = {s["id"]: s for s in ep["shots"]}

    # Directed rain ONLY on shots where picture shows rain / rainy window (0.6 s fades)
    rain_windows = []
    for s in ep["shots"]:
        fx = s.get("fx", {})
        if fx.get("rain") and fx.get("rain_gain", 0) > 0 and s["start"] < total_dur:
            rain_windows.append((s["start"], min(s["end"], total_dur), fx["rain_gain"]))
    add_directed_rain(sfx, rain_windows)

    audio = ep.get("audio") or {}
    # Footsteps under a walking shot (direction.json audio.footsteps: {"shot", "n", "wet"})
    for fs in audio.get("footsteps") or []:
        sid = int(fs["shot"])
        if sid in shots:
            for k in range(int(fs.get("n", 4))):
                add_mono(sfx, shots[sid]["start"] + 0.15 + k * 0.42, synth_footstep(wet=bool(fs.get("wet")), seed=k + 1),
                         gain=0.45, pan=-0.1 + k * 0.04)

    # Title card brand ring
    tc = ep.get("title_card")
    if tc and tc["start"] < total_dur:
        add_mono(sfx, tc["ring_at"], synth_rotary_ring(0.88), gain=0.88, pan=0.0)

    # Chapter cards whoosh + paper
    for ch in ep.get("chapters", []):
        if ch["start"] < total_dur:
            add_mono(sfx, ch["start"], synth_paper(0.32, snap=True), gain=0.72, pan=0.0)
            add_mono(sfx, ch["end"] - 0.14, synth_whoosh(0.24, "up", seed=ch["num"]), gain=0.42, pan=0.0)

    # Case files paper slap + whoosh
    for cf in ep.get("case_files", []):
        if cf["start"] < total_dur:
            add_mono(sfx, cf["start"], synth_paper(0.34, snap=True), gain=0.80, pan=0.0)
            add_mono(sfx, cf["end"] - 0.14, synth_whoosh(0.22, "up", seed=cf["after_shot"]), gain=0.40, pan=0.0)

    # Story event SFX mapped by shot id
    def at_shot(sid, fn, offset=0.1, gain=0.7, pan=0.0):
        if sid in shots and shots[sid]["start"] + offset < total_dur:
            add_mono(sfx, shots[sid]["start"] + offset, fn, gain=gain, pan=pan)

    # Story events (direction.json audio.sfx: {"shot", "fx", "args", "at", "gain", "pan"}): an SFX on every event the
    # picture shows. A sound this file has no synth for = add a synth_<name> function here (in build/, never the kit).
    for cue in audio.get("sfx") or []:
        fn = globals().get("synth_" + str(cue["fx"]))
        if fn is None:
            raise SystemExit(f"no synth_{cue['fx']} in build_audio.py (shot {cue['shot']})")
        at_shot(int(cue["shot"]), fn(*cue.get("args", [])), offset=float(cue.get("at", 0.1)),
                gain=float(cue.get("gain", 0.7)), pan=float(cue.get("pan", 0.0)))

    # Decisions 1 & 2 red phone ring
    for dec in ep.get("decisions", []):
        if dec["ring_at"] < total_dur:
            add_mono(sfx, dec["ring_at"], synth_rotary_ring(0.86), gain=0.86, pan=0.0)

    # End brand rotary ring (full render only)
    if total_dur >= ep["duration_s"] - 1.0:
        add_mono(sfx, total_dur - 1.15, synth_rotary_ring(0.78, short=True), gain=0.80, pan=0.0)

    return sfx


def measure_ffmpeg(wav_path: Path) -> dict:
    p = subprocess.run(
        ["ffmpeg", "-nostats", "-i", str(wav_path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    txt = p.stderr
    lufs = float([l for l in txt.splitlines() if "I:" in l and "LUFS" in l][-1].split("I:")[1].split("LUFS")[0].strip())
    tp = float([l for l in txt.splitlines() if "Peak:" in l and "dBFS" in l][-1].split("Peak:")[1].split("dBFS")[0].strip())
    return {"lufs_i": lufs, "true_peak_dbtp": tp}


def write_wav(path: Path, arr: np.ndarray, gain: float | None = None):
    """16-bit stereo WAV of `arr` (times `gain`), written in CHUNK steps (no whole-film copies)."""
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        for a in range(0, len(arr), CHUNK):
            x = arr[a:a + CHUNK]
            if gain is not None:
                x = x * gain
            wf.writeframes((np.clip(x, -1.0, 1.0) * 32767.0).astype(np.int16).tobytes())


def main():
    ep = json.load(open(ROOT / "episode_long.json", encoding="utf-8"))
    max_shot = None
    for arg in sys.argv[1:]:
        if arg.startswith("--max-shot="):
            max_shot = int(arg.split("=", 1)[1])

    shots_to_mix = [s for s in ep["shots"] if max_shot is None or s["id"] <= max_shot]
    total_dur = float(shots_to_mix[-1]["end"]) if max_shot is not None else float(ep["duration_s"])
    n = int(round(SR * total_dur))

    v_track = np.zeros((n, 2), dtype=np.float32)
    clicks: list[dict] = []
    for sh in shots_to_mix:
        ogg = ROOT / sh["voice_file"]
        sig = load_voice_processed(ogg, bool(sh.get("is_phone", False)), sh.get("voice_trim"))
        pan = {**SPEAKER_PAN, **((ep.get("audio") or {}).get("speaker_pan") or {})}.get(sh["speaker"], 0.0)
        add_mono(v_track, float(sh["voice_start"]), sig, gain=1.0, pan=pan)
        left = VC.scan(sig)
        if left or VC.edge_jump(sig) > 0.01:
            clicks.append({"shot": sh["id"], "voice": sh["voice_file"], "bursts_s": left,
                           "edge": round(VC.edge_jump(sig), 4)})

    # QC GATE (owner 2026-12-03, «a crackle like lightning at the end of words»): no noise burst and no edge step in
    # any line as mixed. A burst inside or glued to the words cannot be cut: make that line again, then rebuild.
    (ROOT / "qc").mkdir(exist_ok=True)
    json.dump({"lines_with_clicks": clicks}, open(ROOT / "qc" / "voice_clicks.json", "w"), indent=1)
    if clicks:
        for c in clicks:
            print(f"CLICK {c['voice']} (shot {c['shot']}): noise burst at {c['bursts_s']} s, edge {c['edge']}")
        sys.exit("voice QC failed: make the lines above again (speech.make), run the ASR + build_episode, then this")

    # Voice activity envelope for -18 dB music ducking (compute release at 1 kHz for 48x speedup)
    # (⟨2026-12-04⟩ in CHUNK steps and in place: the same numbers, a 27-minute long's mix under ~2.5 GB)
    v_mono = np.empty(n, dtype=np.float32)
    for a in range(0, n, CHUNK):
        v = v_track[a:a + CHUNK]
        v_mono[a:a + CHUNK] = np.sqrt(0.5 * (v[:, 0] ** 2 + v[:, 1] ** 2))
    win = int(SR * 0.04)
    v_env = np.convolve(v_mono, np.ones(win, dtype=np.float32) / win, mode="same")
    del v_mono
    ds = 48  # 1000 Hz control rate
    v_ds = v_env[::ds].copy()
    del v_env
    rel = float(np.exp(-ds / (SR * 0.22)))
    for i in range(1, len(v_ds)):
        if v_ds[i] < v_ds[i - 1]:
            v_ds[i] = v_ds[i - 1] * rel + v_ds[i] * (1.0 - rel)
    xs, xp = np.arange(n, dtype=np.float32), np.arange(len(v_ds), dtype=np.float32) * ds
    duck_gain = np.empty(n, dtype=np.float32)
    for a in range(0, n, CHUNK):
        duck_gain[a:a + CHUNK] = np.interp(xs[a:a + CHUNK], xp, v_ds)
    del xs
    np.divide(duck_gain, 0.012, out=duck_gain)
    np.clip(duck_gain, 0.0, 1.0, out=duck_gain)  # (the voice's activity 0..1)
    np.multiply(duck_gain, 1.0 - 0.126, out=duck_gain)
    np.subtract(1.0, duck_gain, out=duck_gain)  # -18 dB under voice

    bed = build_music_bed(ep, total_dur)
    bed *= duck_gain[:, None]
    del duck_gain
    # QC GATE: no hard cut to digital silence in the score or the SFX (the owner's «crackle», 2026-12-03)
    cuts = {"music": VC.hard_cuts(bed)}
    # the mix, in place: v_track * 1.18 + bed * 0.34 + sfx * 0.46 (the same sums in the same order)
    v_track *= 1.18
    bed *= 0.34
    v_track += bed
    del bed
    sfx = build_sfx(ep, total_dur)
    cuts["sfx"] = VC.hard_cuts(sfx)
    if cuts["music"] or cuts["sfx"]:
        (ROOT / "qc").mkdir(exist_ok=True)
        json.dump(cuts, open(ROOT / "qc" / "hard_cuts.json", "w"))
        sys.exit(f"audio QC failed: sounds cut off mid-waveform (music {cuts['music'][:8]}, sfx {cuts['sfx'][:8]} s): "
                 "every placed sound must end faded (add_mono does it; a new synth must not bypass add_mono)")

    sfx *= 0.46
    v_track += sfx
    del sfx
    mix = v_track

    out_dir = ROOT / "build"
    out_dir.mkdir(exist_ok=True)
    tag = f"_test_{max_shot:03d}" if max_shot is not None else ""
    tmp_wav = out_dir / f"mix{tag}_raw.wav"
    scaled_wav = out_dir / f"mix{tag}_scaled.wav"
    final_wav = out_dir / f"mix{tag}.wav"

    write_wav(tmp_wav, mix)
    m0 = measure_ffmpeg(tmp_wav)
    gain_db = -13.9 - m0["lufs_i"]
    write_wav(scaled_wav, mix, gain=10.0 ** (gain_db / 20.0))
    del mix, v_track
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-i", str(scaled_wav),
            "-af", "aresample=192000,alimiter=limit=0.76:attack=1.5:release=50:level=false,aresample=48000",
            "-c:a", "pcm_s16le", str(final_wav),
        ],
        check=True,
    )
    m1 = measure_ffmpeg(final_wav)
    if abs(m1["lufs_i"] - (-14.0)) > 0.35:
        corr_db = -14.0 - m1["lufs_i"]
        corr_lin = 10.0 ** (corr_db / 20.0)
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y", "-i", str(final_wav),
                "-af", f"volume={corr_lin:.6f},aresample=192000,alimiter=limit=0.76:attack=1.5:release=50:level=false,aresample=48000",
                "-c:a", "pcm_s16le", str(tmp_wav),
            ],
            check=True,
        )
        tmp_wav.replace(final_wav)
        m1 = measure_ffmpeg(final_wav)

    for p in (tmp_wav, scaled_wav):
        if p.exists():
            p.unlink()

    # FINAL MIX click gate: no noise burst at any line end of the mix as it will be heard
    mix_hits = VC.scan_mix(final_wav, shots_to_mix)
    json.dump({"lines_with_clicks": clicks, "mix_line_end_bursts": mix_hits}, open(ROOT / "qc" / "voice_clicks.json", "w"),
              indent=1)
    if mix_hits:
        for h in mix_hits:
            print(f"CLICK in the mix: shot {h['shot']} line end {h['voice_end']} s, burst at {h['burst_at']} s")
        sys.exit("mix QC failed: a noise burst at a line end (voice_clean.scan_mix): find its source and fix it")

    qc_json = out_dir / f"audio_qc{tag}.json"
    json.dump({"lufs_i": m1["lufs_i"], "true_peak_dbtp": m1["true_peak_dbtp"]}, open(qc_json, "w"), indent=2)
    print(f"Audio QC ({final_wav.name}): LUFS={m1['lufs_i']:.2f}, TruePeak={m1['true_peak_dbtp']:.2f} dBTP")


if __name__ == "__main__":
    main()

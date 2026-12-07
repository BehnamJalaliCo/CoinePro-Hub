#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Data-driven sound design for a vertical episode:
- Clean narrator chain vs authentic telephone-EQ caller chain
- Dark modern suspense music bed (pulsing bass, ticking clock, tension risers, silence drops)
- Layered procedural foley & brand rotary-phone bell SFX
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


def load_voice_processed(ogg_path: Path, speaker: str, asr_words: list | None = None) -> np.ndarray:
    """Load a voice line with its speaker EQ. The HEAD stays untouched (captions keep their ASR times); the TAIL ends
    where the speech ends + 60 ms (voice_clean.speech_end), BEFORE Gemini TTS's white-noise bursts (owner
    2026-12-03: «a crackle like lightning at the end of words»); DC out; 10 ms / 50 ms raised-cosine fades."""
    if speaker == "C":
        # Telephone EQ: 300-3400 Hz bandpass + tiny room echo
        af = "highpass=f=310,lowpass=f=3400,acompressor=threshold=-16dB:ratio=3:attack=5:release=60,aecho=0.85:0.85:24|48:0.16|0.08"
    else:
        # Clean upfront narrator: remove sub-rumble, gentle warmth + presence + smooth compression
        af = "highpass=f=70,equalizer=f=3100:t=q:w=1.4:g=2.0,acompressor=threshold=-15dB:ratio=2.8:attack=6:release=80"

    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(ogg_path), "-af", af, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
        capture_output=True,
        check=True,
    ).stdout
    sig = np.frombuffer(raw, dtype=np.float32).copy()

    s_end, limit, _junk = VC.speech_end(VC.load_pcm(ogg_path, SR), asr_words or [], SR)
    t1 = min(s_end + VC.PAD, max(s_end, limit - 0.005))
    sig = sig[: max(1, min(len(sig), int(round(t1 * SR))))].copy()
    sig -= float(sig.mean())
    fi, fo = min(int(VC.FADE_IN * SR), len(sig) // 4), min(int(VC.FADE_OUT * SR), len(sig) // 3)
    if fi > 1:
        sig[:fi] *= (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, fi))).astype(np.float32)
    if fo > 1:
        sig[-fo:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fo))).astype(np.float32)

    if speaker == "C":
        # Light analog saturation + faint telephone line hiss during caller audio
        rng = np.random.default_rng(abs(hash(ogg_path.name)) % (2**31))
        sig = np.tanh(sig * 2.1) / np.tanh(2.1)
        # Gate hiss gently so it only sits during the caller's line
        hiss = rng.standard_normal(len(sig)).astype(np.float32)
        hiss_bp = np.diff(hiss, prepend=0.0)
        t = np.arange(len(sig), dtype=np.float32) / SR
        hum = np.sin(2 * np.pi * 60.0 * t) * 0.002 + np.sin(2 * np.pi * 180.0 * t) * 0.001
        fade = np.minimum(1.0, np.minimum(np.arange(len(sig)), np.arange(len(sig))[::-1]) / (0.04 * SR))
        sig = sig * 0.92 + (hiss_bp * 0.0055 + hum) * fade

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


def add_stereo(buf: np.ndarray, t: float, sig: np.ndarray, gain: float = 1.0):
    n = buf.shape[0]
    i0 = int(round(t * SR))
    if i0 >= n or i0 + sig.shape[0] <= 0:
        return
    s0 = max(0, -i0)
    d0 = max(0, i0)
    ln = min(sig.shape[0] - s0, n - d0)
    if ln <= 0:
        return
    buf[d0:d0 + ln] += sig[s0:s0 + ln] * gain


# ---------- Procedural SFX Synthesizers ----------

def synth_rotary_ring(dur: float = 0.85, short: bool = False) -> np.ndarray:
    """Iconic vintage rotary-phone double-gong mechanical bell ring."""
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    # Clapper strikes at ~25 Hz in bursts
    clapper = 0.5 + 0.5 * np.maximum(0.0, np.sin(2 * np.pi * 24.0 * t)) ** 2.2
    # Double-bell inharmonic metallic partials
    gong1 = (
        0.50 * np.sin(2 * np.pi * 1940.0 * t)
        + 0.35 * np.sin(2 * np.pi * 2830.0 * t)
        + 0.25 * np.sin(2 * np.pi * 4120.0 * t)
        + 0.15 * np.sin(2 * np.pi * 5610.0 * t)
    )
    gong2 = (
        0.45 * np.sin(2 * np.pi * 2110.0 * t)
        + 0.30 * np.sin(2 * np.pi * 3190.0 * t)
    )
    # Envelope: crisp attack, sustain while clapper strikes, natural metallic decay
    stop_t = dur * (0.62 if short else 0.78)
    drive = np.where(t < stop_t, clapper, 0.0)
    decay = np.where(t < stop_t, 1.0, np.exp(-(t - stop_t) * 14.0))
    atk = 1.0 - np.exp(-t * 300.0)
    body = (gong1 * (0.35 + 0.65 * drive) + gong2 * 0.4 * drive) * decay * atk
    # Mechanical clack transient at start
    clack = np.sin(2 * np.pi * 680.0 * t) * np.exp(-t * 120.0) * 0.25
    return ((body * 0.48) + clack).astype(np.float32)


def synth_pickup_click() -> np.ndarray:
    """Bakelite handset pickup + switch-hook mechanical clack."""
    dur = 0.22
    t = np.arange(int(SR * dur), dtype=np.float32) / SR
    c1 = np.sin(2 * np.pi * 920.0 * t) * np.exp(-t * 95.0) * 0.55
    t2 = np.maximum(0.0, t - 0.055)
    c2 = (t >= 0.055) * (np.sin(2 * np.pi * 1420.0 * t2) * np.exp(-t2 * 110.0) * 0.45 + np.sin(2 * np.pi * 165.0 * t2) * np.exp(-t2 * 45.0) * 0.40)
    return (c1 + c2).astype(np.float32)


def synth_creak(dur: float = 0.55) -> np.ndarray:
    """Wooden floorboard stick-slip creak."""
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    # Modulated impulse train passing through woody bandpass resonance
    rate = 38.0 - 16.0 * (t / dur)
    phase = np.cumsum(rate / SR)
    imp = (np.sin(2 * np.pi * phase) > 0.92).astype(np.float32)
    res = np.sin(2 * np.pi * 245.0 * t) * 0.6 + np.sin(2 * np.pi * 415.0 * t) * 0.4
    env = np.sin(np.pi * t / dur) ** 0.7
    # Smear impulses slightly
    k = np.exp(-np.arange(90, dtype=np.float32) / 18.0)
    wood = np.convolve(imp, k / k.sum(), mode="same")
    return (wood * res * env * 1.4).astype(np.float32)


def synth_paper(dur: float = 0.38, snap: bool = False) -> np.ndarray:
    """Crisp paper / envelope rustle or card slap."""
    rng = np.random.default_rng(404 if snap else 202)
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    noise = rng.standard_normal(n).astype(np.float32)
    # Bandpass-ish via diff then short smooth
    hp = np.diff(noise, prepend=0.0)
    sm = np.convolve(hp, np.ones(6, dtype=np.float32) / 6.0, mode="same")
    if snap:
        env = np.exp(-t * 16.0) * (1.0 - np.exp(-t * 500.0))
        thump = np.sin(2 * np.pi * 135.0 * t) * np.exp(-t * 42.0) * 0.45
        return (sm * env * 0.65 + thump).astype(np.float32)
    env = (np.sin(np.pi * t / dur) ** 0.9) * (0.65 + 0.35 * np.sin(2 * np.pi * 14.0 * t))
    return (sm * env * 0.45).astype(np.float32)


def synth_kaching() -> np.ndarray:
    """Crisp mechanical cash drawer + bright cash-register bell chime."""
    dur = 0.75
    n = int(SR * dur)
    out = np.zeros(n, dtype=np.float32)
    t = np.arange(n, dtype=np.float32) / SR
    # Drawer clack
    rng = np.random.default_rng(777)
    noise = rng.standard_normal(int(SR * 0.12)).astype(np.float32)
    clack = np.diff(noise, prepend=0.0) * np.exp(-np.arange(len(noise)) / (SR * 0.02)) * 0.55
    out[:len(clack)] += clack
    # Twin bell ring ("ka-CHING!")
    for off_s, f_base, amp in [(0.02, 2349.32, 0.32), (0.095, 3135.96, 0.45), (0.095, 4698.64, 0.25)]:
        i0 = int(off_s * SR)
        tt = np.arange(n - i0, dtype=np.float32) / SR
        env = np.exp(-tt * 6.5) * (1.0 - np.exp(-tt * 1400.0))
        out[i0:] += amp * np.sin(2 * np.pi * f_base * tt) * env
    return out


def synth_heavy_knock() -> np.ndarray:
    """Heavy hollow wooden apartment door knock with hallway slapback."""
    dur = 0.34
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    # Deep door panel thump + woody knock transient
    freq = 68.0 + 135.0 * np.exp(-t * 55.0)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    thump = np.sin(phase) * np.exp(-t * 17.0) * (1.0 - np.exp(-t * 1400.0))
    wood = np.sin(2 * np.pi * 245.0 * t) * np.exp(-t * 48.0) * 0.50
    rng = np.random.default_rng(13)
    tap = np.diff(rng.standard_normal(n).astype(np.float32), prepend=0.0) * np.exp(-t * 95.0) * 0.22
    dry = (thump * 0.85 + wood + tap).astype(np.float32)
    # Short hallway slapback echo at 42 ms & 88 ms
    wet = dry.copy()
    for d_s, g in [(0.042, 0.22), (0.088, 0.10)]:
        d = int(d_s * SR)
        wet[d:] += dry[:n - d] * g
    return wet


def synth_phone_buzz() -> np.ndarray:
    """Smartphone double-pulse vibration buzz on wooden table."""
    dur = 0.72
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    # Two buzz bursts: 0.00..0.24 and 0.32..0.62
    g1 = ((t >= 0.0) & (t < 0.24)).astype(np.float32)
    g2 = ((t >= 0.32) & (t < 0.62)).astype(np.float32)
    env = np.convolve(g1 + g2, np.ones(int(SR * 0.015), dtype=np.float32) / (SR * 0.015), mode="same")
    # 168 Hz motor + harmonics
    vib = (
        0.55 * np.sin(2 * np.pi * 168.0 * t)
        + 0.35 * np.sin(2 * np.pi * 336.0 * t)
        + 0.18 * np.sin(2 * np.pi * 504.0 * t)
    )
    return (vib * env * 0.55).astype(np.float32)


def synth_whoosh(dur: float = 0.28, pitch_dir: str = "up", seed: int = 7) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    noise = rng.standard_normal(n).astype(np.float32)
    k = 24
    lp = np.convolve(noise, np.ones(k, dtype=np.float32) / k, mode="same")
    p = t / dur
    f0, f1 = (110.0, 420.0) if pitch_dir == "up" else (380.0, 95.0)
    freq = f0 + (f1 - f0) * p
    sub = np.sin(2 * np.pi * np.cumsum(freq) / SR) * 0.25
    env = np.sin(np.pi * p) ** 1.5
    return ((lp * 0.45 + sub) * env).astype(np.float32)


def synth_heartbeat_pulse() -> np.ndarray:
    """Single lub-dub deep chest heartbeat."""
    dur = 0.48
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    lub = np.sin(2 * np.pi * 54.0 * t) * np.exp(-t * 22.0) * (1.0 - np.exp(-t * 240.0))
    t2 = np.maximum(0.0, t - 0.17)
    dub = (t >= 0.17) * np.sin(2 * np.pi * 46.0 * t2) * np.exp(-t2 * 25.0) * (1.0 - np.exp(-t2 * 240.0)) * 0.78
    return ((lub + dub) * 0.85).astype(np.float32)


def synth_sting_hale() -> np.ndarray:
    """Eerie thriller metallic + sub-drop sting for 'Hale?'."""
    dur = 1.45
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    # Sub drop 110 -> 42 Hz
    f_sub = 42.0 + 68.0 * np.exp(-t * 5.0)
    sub = np.sin(2 * np.pi * np.cumsum(f_sub) / SR) * np.exp(-t * 2.2) * (1.0 - np.exp(-t * 180.0)) * 0.65
    # Dissonant glassy chord (minor second + tritone: F#4 + G4 + C5)
    shimmer = (
        0.22 * np.sin(2 * np.pi * 369.99 * t)
        + 0.22 * np.sin(2 * np.pi * 392.00 * t)
        + 0.18 * np.sin(2 * np.pi * 523.25 * t)
        + 0.14 * np.sin(2 * np.pi * 1108.73 * t)
    ) * np.exp(-t * 2.6) * (1.0 - np.exp(-t * 220.0))
    return (sub + shimmer).astype(np.float32)


def synth_tick(tock: bool = False) -> np.ndarray:
    dur = 0.055
    t = np.arange(int(SR * dur), dtype=np.float32) / SR
    f = 1350.0 if not tock else 1020.0
    env = np.exp(-t * 95.0) * (1.0 - np.exp(-t * 2000.0))
    return (np.sin(2 * np.pi * f * t) * env * 0.38).astype(np.float32)


def synth_riser(dur: float = 1.8) -> np.ndarray:
    rng = np.random.default_rng(911)
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    p = t / dur
    freq = 90.0 * (4.5 ** p)
    tone = (
        0.5 * np.sin(2 * np.pi * np.cumsum(freq) / SR)
        + 0.3 * np.sin(2 * np.pi * np.cumsum(freq * 1.012) / SR)
        + 0.2 * np.sin(2 * np.pi * np.cumsum(freq * 1.498) / SR)
    )
    noise = np.diff(rng.standard_normal(n).astype(np.float32), prepend=0.0)
    env = (p ** 2.2) * (1.0 - np.exp(-(dur - t) * 90.0))
    return ((tone * 0.45 + noise * 0.12) * env).astype(np.float32)


def synth_rain_bed(dur: float, window_windows: list) -> np.ndarray:
    """Rain only where the picture shows it (director's cut, owner 12-02: no rain bed under the whole episode).
    window_windows: (start, end, gain); silence elsewhere, 0.6 s fades."""
    rng = np.random.default_rng(555)
    n = int(SR * dur)
    # Pink-ish / brown-ish muffled rain through window glass
    white = rng.standard_normal(n).astype(np.float32)
    # Two-stage lowpass for warm muffled outdoor rain
    k1 = 36
    rain_muffled = np.convolve(white, np.ones(k1, dtype=np.float32) / k1, mode="same")
    # Crisp window glass patter (mid-band)
    patter = np.convolve(np.diff(white, prepend=0.0), np.ones(10, dtype=np.float32) / 10.0, mode="same")

    # Stereo decorrelation
    w2 = rng.standard_normal(n).astype(np.float32)
    rain_r = np.convolve(w2, np.ones(k1, dtype=np.float32) / k1, mode="same")

    # Envelope boost during window shots (01, 02, 10, 21)
    win_gain = np.zeros(n, dtype=np.float32)
    for s_t, e_t, g in window_windows:
        i0 = max(0, int(s_t * SR))
        i1 = min(n, int(e_t * SR))
        win_gain[i0:i1] = g
    # Smooth gain transitions (0.6 s fades)
    win_gain = np.convolve(win_gain, np.ones(int(SR * 0.6), dtype=np.float32) / (SR * 0.6), mode="same")

    L = (rain_muffled * 0.16 + patter * 0.015) * win_gain
    R = (rain_r * 0.16 - patter * 0.015) * win_gain
    return np.stack([L, R], axis=1).astype(np.float32)


def build_music_bed(ep: dict, total_dur: float) -> np.ndarray:
    """Dark modern suspense bed: pulsing low synth, ticking clock 10->13, risers, silence drops."""
    n = int(SR * total_dur)
    bed = np.zeros((n, 2), dtype=np.float32)
    shots = {s["id"]: s for s in ep["shots"]}

    def m2f(m):
        return 440.0 * (2.0 ** ((m - 69) / 12.0))

    # D minor dark progression: Dm -> Bb -> Gm -> A7sus
    chords = [
        (38, [50, 53, 57, 62]),  # Dm
        (34, [50, 53, 58, 62]),  # Bb
        (31, [50, 55, 58, 62]),  # Gm
        (33, [52, 57, 61, 64]),  # A
    ]

    # Pulsing 8th-note low synth starting after cold-open ring (t=0.95)
    bpm = 96.0
    eighth = 30.0 / bpm  # 0.3125 s
    t = 0.95
    step = 0
    end_music = total_dur - 0.95  # Leave space for final brand ring sting
    while t < end_music:
        bar_idx = (step // 8) % len(chords)
        pos = step % 8
        bass_m, arp = chords[bar_idx]

        # Low pulsing analog sub/synth bass
        dur_b = 0.28
        tt = np.arange(int(SR * dur_b), dtype=np.float32) / SR
        f_b = m2f(bass_m)
        env_b = np.exp(-tt * 6.5) * (1.0 - np.exp(-tt * 220.0))
        saw_ish = np.sin(2 * np.pi * f_b * tt) + 0.38 * np.sin(2 * np.pi * 2 * f_b * tt) * np.exp(-tt * 10.0) + 0.16 * np.sin(2 * np.pi * 3 * f_b * tt) * np.exp(-tt * 16.0)
        pulse_gain = 0.55 if pos % 2 == 0 else 0.32
        add_mono(bed, t, (saw_ish * env_b * 0.42).astype(np.float32), gain=pulse_gain, pan=0.0)

        # Sparse eerie glassy pluck on selected 8ths (stronger after shot 05)
        if t >= shots[5]["start"] and pos in (0, 3, 6):
            note = arp[(pos + bar_idx) % len(arp)]
            tp = np.arange(int(SR * 0.42), dtype=np.float32) / SR
            fp = m2f(note + 12)
            ep_w = (np.sin(2 * np.pi * fp * tp) + 0.3 * np.sin(2 * np.pi * 2 * fp * tp)) * np.exp(-tp * 8.5) * (1.0 - np.exp(-tp * 400.0))
            add_mono(bed, t, (ep_w * 0.24).astype(np.float32), gain=0.55, pan=-0.28 if pos == 3 else 0.28)

        step += 1
        t += eighth

    # Ticking clock from shot 10 start to shot 13 knock!
    t_tick_start = shots[10]["start"]
    t_tick_end = shots[13]["start"]
    t_tk = t_tick_start
    tk_idx = 0
    while t_tk < t_tick_end - 0.05:
        add_mono(bed, t_tk, synth_tick(tock=(tk_idx % 2 == 1)), gain=0.48, pan=-0.22 if tk_idx % 2 == 0 else 0.22)
        tk_idx += 1
        t_tk += 0.50  # 120 BPM crisp seconds-tick

    # Tension riser into shot 13 knock
    riser_dur = 1.60
    add_mono(bed, shots[13]["start"] - riser_dur, synth_riser(riser_dur), gain=0.55, pan=0.0)

    # Tension riser into shot 19 vote split
    riser2_dur = 1.50
    add_mono(bed, shots[19]["start"] - riser2_dur, synth_riser(riser2_dur), gain=0.52, pan=0.0)

    # Drop music to near-silence on the KNOCK (shot 13 start .. +1.25s) and on "Don't open the door" (shot 17)
    silence_windows = [
        (shots[13]["start"] - 0.03, shots[13]["voice_start"] + 0.05),
    ]
    # Find "Don't open the door" timestamp in shot 17 caption_words
    sh17 = shots[17]
    dont_s = None
    door_e = None
    for w in sh17.get("words", []):
        wl = w["w"].lower().strip(".,!?")
        if wl == "don't" and dont_s is None:
            dont_s = w["s"]
        if wl == "door" and dont_s is not None:
            door_e = w["e"]
    if dont_s is not None and door_e is not None:
        silence_windows.append((dont_s - 0.12, door_e + 0.18))

    gate = np.ones(n, dtype=np.float32)
    for ws, we in silence_windows:
        i0 = max(0, int(ws * SR))
        i1 = min(n, int(we * SR))
        gate[i0:i1] = 0.04
    gate = np.convolve(gate, np.ones(int(SR * 0.06), dtype=np.float32) / (SR * 0.06), mode="same")
    bed *= gate[:, None]

    return bed


def build_sfx(ep: dict, total_dur: float) -> np.ndarray:
    n = int(SR * total_dur)
    sfx = np.zeros((n, 2), dtype=np.float32)
    shots = {s["id"]: s for s in ep["shots"]}

    # Rain: only on shots 01, 02 and 14 (owner 12-02)
    # Rain = scene sound only: the cold open (window, 01-02) and the soaking-wet man at the door (14), quietly.
    win_ranges = [(shots[i]["start"], shots[i]["end"], g) for i, g in ((1, 0.8), (2, 0.6), (14, 0.45)) if i in shots]
    rain = synth_rain_bed(total_dur, win_ranges)
    sfx += rain

    # Shot 01 cold open rotary-phone RING (0.06 - 0.92s)
    add_mono(sfx, 0.06, synth_rotary_ring(0.84, short=False), gain=0.82, pan=0.12)

    # Shot 02 RRRING!
    add_mono(sfx, shots[2]["start"] + 0.04, synth_rotary_ring(0.75, short=False), gain=0.78, pan=0.0)

    # Shot 03 flashback flash whoosh
    add_mono(sfx, shots[3]["start"], synth_whoosh(0.28, "up", seed=3), gain=0.45, pan=0.0)

    # Shot 05 handset pickup click ("You pick up.")
    add_mono(sfx, shots[5]["voice_start"] + 0.12, synth_pickup_click(), gain=0.85, pan=0.0)

    # Shot 06 whoosh into caller's first words
    add_mono(sfx, shots[6]["start"] - 0.10, synth_whoosh(0.24, "down", seed=6), gain=0.42, pan=0.0)

    # Shot 07 / 08 floorboard creak + paper/envelope rustle
    add_mono(sfx, shots[7]["start"] + 0.15, synth_creak(0.55), gain=0.55, pan=-0.2)
    add_mono(sfx, shots[8]["start"] + 0.25, synth_paper(0.42, snap=False), gain=0.65, pan=0.15)

    # Shot 09 KA-CHING! (sync to 'ten' / cash roll)
    ka_t = shots[9]["voice_start"] + 0.15
    for w in shots[9].get("words", []):
        if w["w"].lower().startswith("ten"):
            ka_t = w["s"]
            break
    add_mono(sfx, ka_t, synth_kaching(), gain=0.88, pan=0.1)

    # Case File card after line 11: paper slap + whoosh
    cf = ep.get("case_file")
    if cf:
        add_mono(sfx, cf["start"], synth_paper(0.32, snap=True), gain=0.82, pan=0.0)
        add_mono(sfx, cf["end"] - 0.12, synth_whoosh(0.22, "up", seed=12), gain=0.40, pan=0.0)

    # Shot 13 KNOCK KNOCK (two heavy wooden door knocks in the 1.2s gap before line 13)
    k1 = shots[13]["start"] + 0.08
    k2 = shots[13]["start"] + 0.44
    add_mono(sfx, k1, synth_heavy_knock(), gain=1.05, pan=-0.12)
    add_mono(sfx, k2, synth_heavy_knock(), gain=1.05, pan=-0.12)

    # Shot 14-15 Heartbeat under 14-15
    t_hb = shots[14]["start"] + 0.10
    while t_hb < shots[15]["end"] - 0.35:
        add_mono(sfx, t_hb, synth_heartbeat_pulse(), gain=0.62, pan=0.0)
        t_hb += 0.78

    # Shot 16 smartphone BZZT + cut whoosh
    add_mono(sfx, shots[16]["start"], synth_whoosh(0.20, "up", seed=16), gain=0.36, pan=0.0)
    bz_t = shots[16]["voice_start"] + 0.45
    for w in shots[16].get("words", []):
        if "buzz" in w["w"].lower():
            bz_t = w["s"]
            break
    add_mono(sfx, bz_t, synth_phone_buzz(), gain=0.92, pan=0.18)

    # Shot 17 sting on "Don't open the door" + shot 18 sting on "Hale?"
    hale_t = shots[18]["voice_start"] + 1.1
    for w in shots[18].get("words", []):
        if "hale" in w["w"].lower():
            hale_t = w["s"]
            break
    add_mono(sfx, hale_t, synth_sting_hale(), gain=0.82, pan=0.0)

    # Shot 19 & 20 vote split whoosh/thud
    add_mono(sfx, shots[19]["start"], synth_whoosh(0.26, "down", seed=19), gain=0.52, pan=0.0)
    add_mono(sfx, shots[20]["start"], synth_whoosh(0.22, "up", seed=20), gain=0.45, pan=0.0)

    # Very end short rotary-phone brand RING
    add_mono(sfx, total_dur - 0.85, synth_rotary_ring(0.68, short=True), gain=0.76, pan=0.0)

    return sfx


def oversampled_limiter(stereo: np.ndarray, ceiling_db: float = -1.4) -> np.ndarray:
    """4x oversampled limiter guaranteeing true peak <= -1 dBTP."""
    ceil = 10.0 ** (ceiling_db / 20.0)
    n = stereo.shape[0]
    idx = np.arange(n, dtype=np.float64)
    idx_up = np.arange(n * 4, dtype=np.float64) / 4.0
    peak_up = np.zeros(n * 4, dtype=np.float32)
    for c in range(2):
        up = np.interp(idx_up, idx, stereo[:, c])
        peak_up = np.maximum(peak_up, np.abs(up).astype(np.float32))
    gain_env = np.minimum(1.0, ceil / np.maximum(peak_up.reshape(n, 4).max(axis=1), 1e-9)).astype(np.float32)
    out_g = gain_env.copy()
    rel = float(np.exp(-1.0 / (SR * 0.045)))
    for i in range(1, n):
        if out_g[i] > out_g[i - 1]:
            out_g[i] = out_g[i - 1] * rel + out_g[i] * (1.0 - rel)
    return (stereo * out_g[:, None]).astype(np.float32)


def measure_ffmpeg(wav_path: Path) -> dict:
    p = subprocess.run(
        ["ffmpeg", "-nostats", "-i", str(wav_path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    txt = p.stderr
    lufs = float([l for l in txt.splitlines() if "I:" in l and "LUFS" in l][-1].split("I:")[1].split("LUFS")[0].strip())
    tp = float([l for l in txt.splitlines() if "Peak:" in l and "dBFS" in l][-1].split("Peak:")[1].split("dBFS")[0].strip())
    return {"lufs_i": lufs, "true_peak_dbtp": tp}


def write_wav(path: Path, arr: np.ndarray):
    pcm = (np.clip(arr, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def main():
    ep = json.load(open(ROOT / "episode.json", encoding="utf-8"))
    total_dur = float(ep["duration_s"])
    n = int(SR * total_dur)

    v_track = np.zeros((n, 2), dtype=np.float32)
    asr_path = ROOT / "build" / "asr_raw.json"
    asr = {a["name"]: a for a in json.load(open(asr_path))} if asr_path.exists() else {}
    clicks: list[dict] = []
    for sh in ep["shots"]:
        ogg = ROOT / sh["voice_file"]
        sig = load_voice_processed(ogg, sh["speaker"], (asr.get(Path(sh["voice_file"]).stem) or {}).get("asr_words"))
        add_mono(v_track, float(sh["voice_start"]), sig, gain=1.0, pan=0.0)
        left = VC.scan(sig)
        if left or VC.edge_jump(sig) > 0.01:
            clicks.append({"shot": sh.get("id"), "voice": sh["voice_file"], "bursts_s": left,
                           "edge": round(VC.edge_jump(sig), 4)})
    # QC GATE (owner 2026-12-03): no noise burst, no edge step in any line as mixed; else remake that line
    (ROOT / "qc").mkdir(exist_ok=True)
    json.dump({"lines_with_clicks": clicks}, open(ROOT / "qc" / "voice_clicks.json", "w"), indent=1)
    if clicks:
        for c in clicks:
            print(f"CLICK {c['voice']} (shot {c['shot']}): noise burst at {c['bursts_s']} s, edge {c['edge']}")
        sys.exit("voice QC failed: make the lines above again (speech.make), run the ASR, then rebuild")

    # Voice activity envelope for -18 dB music ducking
    v_mono = np.abs(v_track[:, 0])
    win = int(SR * 0.04)
    v_env = np.convolve(v_mono, np.ones(win, dtype=np.float32) / win, mode="same")
    rel = float(np.exp(-1.0 / (SR * 0.20)))
    duck_sig = v_env.copy()
    for i in range(1, n):
        if duck_sig[i] < duck_sig[i - 1]:
            duck_sig[i] = duck_sig[i - 1] * rel + duck_sig[i] * (1.0 - rel)
    active = np.clip(duck_sig / 0.014, 0.0, 1.0)
    duck_gain = 1.0 - active * (1.0 - 0.126)  # -18 dB under voice

    bed = build_music_bed(ep, total_dur) * duck_gain[:, None]
    sfx = build_sfx(ep, total_dur)
    # QC GATE: no hard cut to digital silence in the score or the SFX (the owner's «crackle», 2026-12-03)
    cuts = {"music": VC.hard_cuts(bed), "sfx": VC.hard_cuts(sfx)}
    if cuts["music"] or cuts["sfx"]:
        (ROOT / "qc").mkdir(exist_ok=True)
        json.dump(cuts, open(ROOT / "qc" / "hard_cuts.json", "w"))
        sys.exit(f"audio QC failed: sounds cut off mid-waveform (music {cuts['music'][:8]}, sfx {cuts['sfx'][:8]} s): "
                 "every placed sound must end faded (add_mono does it; a new synth must not bypass add_mono)")

    mix = v_track * 1.18 + bed * 0.36 + sfx * 0.48

    out_dir = ROOT / "build"
    out_dir.mkdir(exist_ok=True)
    tmp_wav = out_dir / "mix_raw.wav"
    final_wav = out_dir / "mix.wav"

    write_wav(tmp_wav, mix)
    m0 = measure_ffmpeg(tmp_wav)
    # Normalize gain toward -13.9 LUFS, then run 4x-oversampled ffmpeg alimiter at -2.4 dB (limit=0.76)
    # so post-AAC encode true peak stays strictly <= -1.0 dBTP.
    gain_db = -13.9 - m0["lufs_i"]
    scaled_wav = out_dir / "mix_scaled.wav"
    write_wav(scaled_wav, mix * (10.0 ** (gain_db / 20.0)))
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

    # FINAL MIX click gate: no noise burst at any line end of the mix as it will be heard
    mix_hits = VC.scan_mix(final_wav, ep["shots"])
    json.dump({"lines_with_clicks": clicks, "mix_line_end_bursts": mix_hits}, open(ROOT / "qc" / "voice_clicks.json", "w"),
              indent=1)
    if mix_hits:
        for h in mix_hits:
            print(f"CLICK in the mix: shot {h['shot']} line end {h['voice_end']} s, burst at {h['burst_at']} s")
        sys.exit("mix QC failed: a noise burst at a line end (voice_clean.scan_mix): find its source and fix it")

    # Read final wav back for min-1s-RMS verification
    with wave.open(str(final_wav), "rb") as wf:
        pcm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    mix_norm = pcm.reshape(-1, 2)
    n_final = mix_norm.shape[0]

    # Verify never silent: sliding 1-s RMS every 0.25 s
    rms_list = []
    step = int(SR * 0.25)
    for idx in range(0, n_final - SR + 1, step):
        seg = mix_norm[idx:idx + SR]
        rms = float(np.sqrt(np.mean(seg ** 2) + 1e-12))
        rms_list.append(20.0 * np.log10(rms))
    min_rms = min(rms_list) if rms_list else -99.0

    print(f"Audio QC: LUFS={m1['lufs_i']:.2f}, TruePeak={m1['true_peak_dbtp']:.2f} dBTP, Min1sRMS={min_rms:.2f} dBFS")
    json.dump(
        {
            "lufs_i": m1["lufs_i"],
            "true_peak_dbtp": m1["true_peak_dbtp"],
            "min_rms_dbfs_any_1s_window": round(min_rms, 2),
        },
        open(out_dir / "audio_qc.json", "w"),
        indent=2,
    )


if __name__ == "__main__":
    main()

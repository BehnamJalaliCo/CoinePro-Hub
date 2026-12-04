#!/usr/bin/env python3
"""Make The Call — clean voice-line edges (owner 2026-12-03: «a crackle like lightning at the end of words»).

FOUND (Long 01, 12-03): Gemini TTS often appends, AFTER the last word and a 0.1-0.6 s silence, one or two loud
bursts of white noise (40-80 ms each, peak 0.8-0.99 = near full scale, flat 0-12 kHz). 12 of Long 01's 114 lines
had them (s040 s059 s064 s066 s078 s082 s100 s107 s111 s112 …). The old trim kept them: it ended the line at the
last frame above -44 dB (= the burst itself) + 60 ms. The Short engine did not trim at all.

THE RULE (both engines): a line ends where its SPEECH ends, never at the last loud sample:
  1. from the ASR last word, walk forward through the sound that follows (the word's own release, a breath);
     the first NOISE BURST (loud, flat 0-12 kHz white noise, >= 20 ms) and everything after it are cut away;
  2. +60 ms tail (never into the next island), DC removed, 10 ms raised-cosine fade-in, 50 ms fade-out;
  3. QC: the cleaned line must hold no noise burst after its last word (`scan`), else the build stops and the line
     is made again (a burst glued to the word cannot be cut without cutting the word).

    python3 voice_clean.py voice/ build/asr_raw.json     report every line (exit 1 if a line needs a remake)
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np

SR = 48000
FR = 0.010            # analysis frame (s)
SIL_DB = -50.0        # below = silence
JOIN_GAP = 0.060      # a pause shorter than this is inside the word
PAD = 0.060           # tail kept after the speech
FADE_IN, FADE_OUT = 0.010, 0.050
# ⟨2026-12-04⟩ a whole long (27 minutes, owner 2026-12-04) is read in steps: frames per step, samples per step
STEP_FRAMES, STEP_SAMPLES = 8192, 1 << 22


def load_pcm(path: Path | str, sr: int = SR) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def frames(pcm: np.ndarray, sr: int = SR) -> dict:
    """Per 10 ms frame: level (dB), band shares 0-1 kHz / 8-12 kHz (dB of the frame's energy), peak."""
    n = int(FR * sr)
    nf = max(0, len(pcm) // n)
    if nf > STEP_FRAMES:  # (a whole film: STEP_FRAMES frames at a time, each frame's numbers as alone)
        parts = [frames(pcm[a * n:min(nf, a + STEP_FRAMES) * n], sr) for a in range(0, nf, STEP_FRAMES)]
        return {"n": n, **{k: np.concatenate([q[k] for q in parts]) for k in ("rms", "lo", "mid", "hi", "peak")}}
    x = pcm[: nf * n].reshape(nf, n) if nf else np.zeros((0, n), np.float32)
    rms = 20 * np.log10(np.sqrt((x ** 2).mean(1)) + 1e-9) if nf else np.zeros(0)
    spec = np.abs(np.fft.rfft(x * np.hanning(n), axis=1)) ** 2 if nf else np.zeros((0, n // 2 + 1))
    fq = np.fft.rfftfreq(n, 1 / sr)
    tot = spec.sum(1) + 1e-12
    lo = 10 * np.log10(spec[:, fq < 1000].sum(1) / tot + 1e-12)
    mid = 10 * np.log10(spec[:, (fq >= 1000) & (fq < 4000)].sum(1) / tot + 1e-12)
    hi = 10 * np.log10(spec[:, (fq >= 8000) & (fq < 12000)].sum(1) / tot + 1e-12)
    peak = np.abs(x).max(1) if nf else np.zeros(0)
    return {"n": n, "rms": rms, "lo": lo, "mid": mid, "hi": hi, "peak": peak}


def burst_mask(f: dict) -> np.ndarray:
    """NOISE BURST frames: loud AND flat from the lows to the highs (white noise), at least 20 ms in a row. Speech
    never is: a voiced frame has almost nothing at 8-12 kHz, a sibilant («s», «sh», «t») almost nothing under 1 kHz,
    a voiced fricative («z», «th» of «is there») almost nothing at 1-4 kHz (-22..-34 dB).
    Measured on Long 01: the bursts are -9..-14 dB, shares 0-1 / 1-4 / 8-12 kHz all -3..-9 dB, peak 0.6-0.99."""
    m = (f["rms"] > -18.0) & (f["lo"] > -9.0) & (f["mid"] > -14.0) & (f["hi"] > -9.0) & (f["peak"] > 0.4)
    prev, nxt = np.r_[False, m[:-1]], np.r_[m[1:], False]
    return m & (prev | nxt)


def speech_end(pcm: np.ndarray, asr_words: list[dict], sr: int = SR) -> tuple[float, float, bool]:
    """(end of speech s, the cut limit s = start of the first junk island or the file end, junk_found)."""
    f = frames(pcm, sr)
    nf = len(f["rms"])
    if nf == 0:
        return 0.0, 0.0, False
    sil = f["rms"] < SIL_DB
    burst = burst_mask(f)
    loud = ~sil
    if asr_words:
        k = min(nf - 1, max(0, int((float(asr_words[-1]["e"]) - 0.03) / FR)))
    else:
        nz = np.where(loud & ~burst)[0]
        k = int(nz[-1]) if len(nz) else nf - 1
    # walk back if the ASR end sits in a burst
    while k > 0 and burst[k]:
        k -= 1
    end = k
    i = k + 1
    gap_n = int(round(JOIN_GAP / FR))
    junk = False
    limit = nf
    while i < nf:
        if burst[i]:
            junk, limit = True, i
            break
        if loud[i]:
            end = i
            i += 1
            continue
        j = i                                   # a silent run: how long, and what comes after it
        while j < nf and sil[j]:
            j += 1
        if j >= nf:
            break
        if j - i < gap_n:                       # a short pause inside the word
            i = j
            continue
        # an island after a real pause: a noise burst = junk (cut it and all after); else the word's own end
        # (a «t» release, the «s» of «calls», a breath) is kept — ASR word ends are often early
        m = j
        while m < nf and not sil[m]:
            m += 1
        if burst[j:m].any():
            junk, limit = True, j
            break
        end = m - 1
        i = m
    return (end + 1) * FR, limit * FR, junk


def clean_line(pcm: np.ndarray, asr_words: list[dict], sr: int = SR, head: float | None = None) -> tuple[np.ndarray, dict]:
    """The line cut to its speech (+60 ms, never into junk), DC removed, faded. `head` = keep from (s), default 0."""
    s_end, limit, junk = speech_end(pcm, asr_words, sr)
    t1 = min(s_end + PAD, max(s_end, limit - 0.005), len(pcm) / sr)
    t0 = max(0.0, head or 0.0)
    seg = pcm[int(round(t0 * sr)): int(round(t1 * sr))].astype(np.float32).copy()
    if len(seg) > 0:
        seg -= float(seg.mean())
        fi, fo = min(int(FADE_IN * sr), len(seg) // 4), min(int(FADE_OUT * sr), len(seg) // 3)
        if fi > 1:
            seg[:fi] *= (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, fi))).astype(np.float32)
        if fo > 1:
            seg[-fo:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fo))).astype(np.float32)
    return seg, {"t0": round(t0, 3), "t1": round(t1, 3), "speech_end": round(s_end, 3), "junk_cut": junk,
                 "cut_s": round(len(pcm) / sr - t1, 3)}


def scan(seg: np.ndarray, sr: int = SR) -> list[float]:
    """Noise-burst frames (s) left anywhere in an already cleaned line: must be [] (else: make the line again —
    a burst inside or glued to the words cannot be cut without cutting a word)."""
    return [float(round(i * FR, 3)) for i in np.where(burst_mask(frames(seg, sr)))[0]]


def edge_jump(seg: np.ndarray) -> float:
    """The largest step at the line's two edges (a cut not at a zero crossing): must be ~0 after the fades."""
    if len(seg) < 4:
        return 0.0
    return float(max(abs(seg[0]), abs(seg[-1])))


def scan_mix(wav: Path | str, shots: list[dict], before: float = 0.80, after: float = 0.60) -> list[dict]:
    """The FINAL MIX gate: a noise burst within -0.8..+0.6 s of any line's end (shots[i]["voice_end"]) = a click the
    viewer hears. Long 01 as published: 7 such line ends (3:36, 6:03, 7:50, 9:35, 10:10, 10:30, 10:38), S1E1 one (0:46); their
    rebuilds with this cleaner: 0."""
    pcm = load_pcm(wav)
    b = burst_mask(frames(pcm))
    hits = []
    for sh in shots:
        if sh.get("voice_end") is None:
            continue
        a, z = max(0, int((float(sh["voice_end"]) - before) / FR)), int((float(sh["voice_end"]) + after) / FR)
        idx = np.where(b[a:z])[0]
        if len(idx):
            hits.append({"shot": sh.get("id"), "voice_end": round(float(sh["voice_end"]), 2),
                         "burst_at": float(round((a + int(idx[0])) * FR, 2))})
    return hits


def hard_cuts(track: np.ndarray, sr: int = SR, floor: float = 0.003, hold_s: float = 0.001) -> list[float]:
    """Times (s) where a track (the music bed, the SFX) drops from audible straight to digital silence — a note or
    noise cut off mid-waveform with no release: the «tick» at every line end and the crackle over Long 01's end
    screen (182 such cuts in its bed, one every eighth note: a 0.25 s bass note at ~18 % of its level, then nothing).
    Must be [] (build_audio fades every placed sound out: add_mono)."""
    hold = max(1, int(hold_s * sr))
    out, last = [], -10.0
    # (⟨2026-12-04⟩ STEP_SAMPLES at a time: step a holds the cuts at a+1 .. a+STEP_SAMPLES, its `hold` zeros after it)
    for a in range(0, len(track), STEP_SAMPLES):
        seg = track[a:a + STEP_SAMPLES + hold]
        if len(seg) <= hold:
            break
        x = np.abs(seg if seg.ndim == 1 else seg.max(axis=1))
        zero = x < 1e-6
        # a run of `hold` zeros starting right after a sample above `floor`
        z = np.convolve(zero.astype(np.int32), np.ones(hold, np.int32), "valid") >= hold
        idx = np.where(z[1:] & (x[: len(z) - 1] > floor))[0] + 1 + a
        for i in idx:
            t = i / sr
            if t - last > 0.02:
                out.append(round(float(t), 3))
                last = t
    return out


def main() -> int:
    vdir, asr_path = Path(sys.argv[1]), Path(sys.argv[2])
    asr = {a["name"]: a for a in json.loads(asr_path.read_text())}
    bad = cut = 0
    for p in sorted(vdir.glob("*.ogg")):
        a = asr.get(p.stem) or {}
        words = a.get("asr_words") or []
        pcm = load_pcm(p)
        seg, info = clean_line(pcm, words)
        left = scan(seg)
        cut += info["junk_cut"]
        if left or edge_jump(seg) > 0.01:
            bad += 1
            print(f"REMAKE {p.stem}: noise burst left at {left} (glued to the speech) edge {edge_jump(seg):.3f}")
        elif info["junk_cut"] or "--all" in sys.argv:
            print(f"{'CUT   ' if info['junk_cut'] else 'ok    '}{p.stem}: speech ends {info['speech_end']} s, "
                  f"line kept to {info['t1']} s, {info['cut_s']} s of tail dropped")
    print(f"{cut} lines had a TTS noise burst after the speech (cut away); {bad} need a remake")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

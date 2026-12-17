#!/usr/bin/env python3
"""Compare narration in a finished reel to its unshifted voice master.

Use the kit's ASR Python with NumPy. A positive offset means the voice in the
render is late relative to the first video frame. This tests the soundtrack,
not whether a graphic illustrates the word being spoken.
"""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

RATE = 8000
HOP = RATE // 25
LIMIT_S = 900
SEARCH = RATE
MAX_OFFSET_MS = 70
MAX_DRIFT_MS = 40
MIN_SCORE = 0.38
MIN_MARGIN = 0.08


def command(*args):
    result = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True,
                            timeout=120, check=False)
    if result.returncode:
        raise ValueError(f"{args[0]} could not read media")
    return result.stdout


def probe(path):
    data = command("ffprobe", "-v", "error", "-show_entries",
                   "stream=codec_type,start_time,duration:stream_disposition=attached_pic",
                   "-of", "json", str(path.resolve()))
    streams = json.loads(data)["streams"]
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    video = next((s for s in streams if s["codec_type"] == "video"
                  and not s.get("disposition", {}).get("attached_pic")), None)
    if not audio or not video:
        raise ValueError("the reel needs video and narration streams")
    duration, a, v = map(float, (video["duration"], audio["start_time"], video["start_time"]))
    if not all(map(math.isfinite, (duration, a, v))) or not 0 < duration <= LIMIT_S:
        raise ValueError("invalid or unsupported stream timing")
    return duration, a - v


def decode(path):
    # Apply the same speech-band filter to the reference and the mixed output.
    raw = command("ffmpeg", "-v", "error", "-xerror", "-threads", "1",
                  "-filter_threads", "1", "-i", str(path.resolve()), "-map", "0:a:0",
                  "-t", str(LIMIT_S + 1), "-ac", "1", "-af",
                  f"aresample={RATE}:async=1:min_hard_comp=0.01,highpass=f=180,lowpass=f=3400",
                  "-f", "f32le", "pipe:1")
    x = np.frombuffer(raw, dtype="<f4").astype(float)
    if not HOP <= x.size <= LIMIT_S * RATE or not np.isfinite(x).all():
        raise ValueError("empty, invalid or excessively long audio")
    return x


def locate(x, y, start, stop, delta):
    """Normalized cross-correlation over +/-1 s of the expected sample.

    Normalization penalizes music and effects without depending on gain.
    The second distinct peak rejects ambiguous matches such as a steady tone.
    """
    u = x[start:stop]
    u = u - u.mean()
    n = len(u)
    at = start - round(delta * RATE) - SEARCH
    z = np.zeros(n + 2 * SEARCH)
    lo, hi = max(0, at), min(len(y), at + len(z))
    if hi > lo:
        z[lo-at:hi-at] = y[lo:hi]
    # Only valid lags are used, so an FFT as long as z suffices.
    size = 1 << (len(z) - 1).bit_length()
    f = np.fft.rfft(z, size) * np.fft.rfft(u, size).conj()
    dot = np.fft.irfft(f, size)[:len(z) - n + 1]
    energy = np.concatenate(([0.], np.cumsum(z * z)))
    power = energy[n:] - energy[:-n]
    denom = np.sqrt(np.maximum(power * np.sum(u * u), 0.))
    # Never normalize near-silence. Cancellation in the cumulative energy
    # difference can otherwise turn tiny FFT errors into a false high peak.
    score = np.divide(np.abs(dot), denom, out=np.zeros_like(dot),
                      where=(power > n * 1e-9) & (denom > 1e-12))
    k = int(score.argmax())
    best = float(score[k])
    score[max(k - RATE // 80, 0):k + RATE // 80 + 1] = 0
    margin = best - float(score.max())
    good = best >= MIN_SCORE and margin >= MIN_MARGIN
    return {"start_s": round(start / RATE, 3), "end_s": round(stop / RATE, 3),
            "offset_ms": round(((at + k - start) / RATE + delta) * 1000, 3) if good else None,
            "score": round(best, 3), "margin": round(margin, 3), "matched": good}


def analyze(master, render, report):
    duration, delta = probe(render)
    x, y = decode(master), decode(render)
    report.update(video_s=round(duration, 3), audio_s=round(len(y) / RATE, 3),
                  master_s=round(len(x) / RATE, 3), stream_offset_ms=round(delta * 1000, 3))
    # Voice master has no music. Locate speech by energy in 40 ms blocks.
    frames = np.pad(x, (0, -len(x) % HOP)).reshape(-1, HOP)
    rms = np.sqrt(np.mean(frames**2, axis=1))
    threshold = max(0.0015, float(np.percentile(rms, 95)) * 0.035)
    active = np.flatnonzero(rms >= threshold)
    if len(active) < 24 or active[-1] - active[0] < 30:
        raise ValueError("insufficient active narration for three independent checks")
    first = int(active[0]) * HOP
    last = min(len(x), int(active[-1] + 1) * HOP)
    report.update(speech_start_s=round(first / RATE, 3), speech_end_s=round(last / RATE, 3))
    errors = report["errors"]
    if last / RATE > min(duration, len(y) / RATE + delta) + 0.04:
        errors.append("render_ends_before_master_speech")

    # Two short edge probes catch a clipped ending or missing first syllable.
    # Sample the rest by active speech, so a long pause cannot hide a gap.
    span = 6 * HOP
    ranges = [(first, first + 3 * HOP)]
    for idx in np.array_split(active[3:-3], math.ceil((len(active) - 6) / 12)):
        center = int(idx[len(idx) // 2]) * HOP + HOP // 2
        ranges.append((max(first, center - span), min(last, center + span)))
    ranges.append((last - 3 * HOP, last))
    windows = [locate(x, y, a, b, delta) for a, b in ranges]
    # A short effect can mask part of the opening or closing syllable.
    # Recheck just the outer 80 ms, never a later/earlier piece of speech.
    if not windows[0]["matched"]:
        windows[0] = locate(x, y, first, first + 2 * HOP, delta)
    if not windows[-1]["matched"]:
        windows[-1] = locate(x, y, last - 2 * HOP, last, delta)
    report["windows"] = windows
    matches = [w for w in windows if w["matched"]]
    report["matched"] = len(matches)
    for name, window in (("start", windows[0]), ("end", windows[-1])):
        if not window["matched"]:
            errors.append(f"missing_or_uncertain_voice_{name}")
    if len(matches) < max(3, math.ceil(len(windows) * 0.85)):
        errors.append("insufficient_verified_windows")
    if any(not a["matched"] and not b["matched"] for a, b in zip(windows, windows[1:])):
        errors.append("consecutive_unverified_windows")
    if len(matches) >= 3:
        offsets = [w["offset_ms"] for w in matches]
        report.update(offset_ms=round(float(np.median(offsets)), 3),
                      drift_ms=round(offsets[-1] - offsets[0], 3),
                      spread_ms=round(max(offsets) - min(offsets), 3))
        if max(map(abs, offsets)) > MAX_OFFSET_MS:
            errors.append("voice_offset")
        if report["spread_ms"] > MAX_DRIFT_MS:
            errors.append("voice_drift_or_jump")
    if not errors:
        report.update(ok=True, status="pass")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("master", "render", "report"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.report.resolve() in (args.master.resolve(), args.render.resolve()):
        parser.error("report must be a separate file")
    report = {"ok": False, "status": "fail", "errors": [], "offset_ms": None,
              "drift_ms": None, "windows": [], "positive_offset": "rendered_voice_late",
              "limits": {"offset_ms": MAX_OFFSET_MS, "spread_ms": MAX_DRIFT_MS,
                         "min_score": MIN_SCORE, "min_margin": MIN_MARGIN}}
    try:
        global np
        import numpy as np
        analyze(args.master, args.render, report)
    except (OSError, ImportError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as err:
        report["errors"].append(f"{type(err).__name__}: {err}")
        report["status"] = "error"
    args.report.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=args.report.parent, delete=False) as tmp:
        json.dump(report, tmp, indent=2, allow_nan=False)
        tmp.write("\n")
    os.replace(tmp.name, args.report)
    print(json.dumps({k: v for k, v in report.items() if k != "windows"}))
    return {"pass": 0, "fail": 1, "error": 2}[report["status"]]


if __name__ == "__main__":
    sys.exit(main())

"""Reel 1 — cut every beat's line out of its take (stt image: numpy + voice_clean). For each piece of pieces.json
{id, take, a, b, gap}: the window [a, b] always sits in the silence between turns; the line = first 10 ms frame above
-50 dBFS - 60 ms .. last + 80 ms (the craft's speech end + 60 ms, never into a tail burst). Then the BREATH RULE of the
approved script: every silence INSIDE the line (frames under -42 dBFS, >= 0.25 s) longer than `gap` (default 0.32 s:
«…» = a breath <= 0.3 s, no pause) loses its middle, joined by a 15 ms equal-power crossfade inside the silence - never
a word touched. DC removed, 10/50 ms raised-cosine fades; gates: burst scan = [] and edge step ~0.
-> pieces/<id>.wav (48 kHz) + p16/<id>.wav (16 kHz + 0.3 s pad, for the per-line ASR) + pieces.qc.json.
Usage (in takes/): python cut_pieces.py pieces.json"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, "/vc")
import voice_clean as VC  # noqa: E402

SR = 48000


def rd(p):
    import wave
    with wave.open(p) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768.0


def wr(p, x, sr=SR):
    import wave
    with wave.open(p, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(np.clip(np.round(x * 32767), -32768, 32767).astype(np.int16).tobytes())


def frames_db(x, n=SR // 100):
    f = x[: len(x) // n * n].reshape(-1, n)
    return 20 * np.log10(np.sqrt((f ** 2).mean(1)) + 1e-12)


def squeeze(x, limit, thr=-42.0, min_gap=0.25):
    n = SR // 100
    on = np.where(frames_db(x, n) > thr)[0]
    cuts = []
    for a, b in zip(on, on[1:]):
        g = (b - a - 1) * 0.01
        if g >= min_gap and g > limit:
            s0, s1 = (a + 1) * n, b * n
            drop = int((g - limit) * SR); mid = (s0 + s1) // 2
            cuts.append((mid - drop // 2, mid - drop // 2 + drop, round(g, 2)))
    y = x
    xf = int(0.015 * SR)
    fo, fi = np.cos(np.linspace(0, np.pi / 2, xf)), np.sin(np.linspace(0, np.pi / 2, xf))
    for c0, c1, _ in reversed(cuts):
        y = np.concatenate([y[:c0 - xf], y[c0 - xf:c0] * fo + y[c1:c1 + xf] * fi, y[c1 + xf:]])
    return y, [g for _, _, g in cuts]


def fade(x, a=0.01, b=0.05):
    x = x.copy(); na, nb = int(a * SR), int(b * SR)
    x[:na] *= 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, na)); x[-nb:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, nb))
    return x


def main():
    P = json.load(open(sys.argv[1]))
    os.makedirs("pieces", exist_ok=True); os.makedirs("p16", exist_ok=True)
    qc = {}
    for p in P:
        x = rd(f"w48/{p['take']}.wav")
        A, B = int(p["a"] * SR), int(min(p["b"], len(x) / SR) * SR)
        w = x[A:B]
        db = frames_db(w)
        on = np.where(db > -50)[0]
        n = SR // 100
        s = max(0, on[0] * n - int(0.06 * SR)); e = min(len(w), (on[-1] + 1) * n + int(0.08 * SR))
        seg = w[s:e] - w[s:e].mean()
        seg, squeezed = squeeze(seg, p.get("gap", 0.32))
        seg = fade(seg)
        wr(f"pieces/{p['id']}.wav", seg)
        y16 = np.interp(np.arange(0, len(seg), 3), np.arange(len(seg)), seg)
        wr(f"p16/{p['id']}.wav", np.concatenate([np.zeros(4800), y16, np.zeros(4800)]), 16000)
        qc[p["id"]] = {"from": round(p["a"] + s / SR, 3), "to": round(p["a"] + e / SR, 3), "len": round(len(seg) / SR, 3),
                       "squeezed_gaps": squeezed, "bursts": VC.scan(seg.astype(np.float32), SR),
                       "edge": round(VC.edge_jump(seg.astype(np.float32)), 4), "peak": round(float(np.abs(seg).max()), 3)}
        print(p["id"], json.dumps(qc[p["id"]]), flush=True)
    json.dump(qc, open(sys.argv[1].replace(".json", ".qc.json"), "w"), indent=1)


if __name__ == "__main__":
    main()

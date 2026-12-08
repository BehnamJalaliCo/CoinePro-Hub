"""Shorten over-long silent pauses INSIDE a chained voice piece (the editor's breath control on a take: never a word
touched). Every internal silence (10 ms frames under -42 dBFS, >= 0.45 s) longer than the piece's limit loses its
middle, joined with a 15 ms equal-power crossfade inside the silence. Runs in the api image (numpy).
Usage: python trim_pauses.py <takes dir> '{"Z4": 0.70, ...}'   (in place on chained/<id>.wav, report -> trims.json)"""
import json
import sys
import wave

import numpy as np

D, LIM = sys.argv[1], json.loads(sys.argv[2])
SR = 48000
rep = {}
for pid, limit in LIM.items():
    p = f"{D}/chained/{pid}.wav"
    with wave.open(p) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768.0
    n = SR // 100
    f = x[: len(x) // n * n].reshape(-1, n)
    on = 20 * np.log10(np.sqrt((f ** 2).mean(1)) + 1e-12) > -42
    idx = np.where(on)[0]
    cuts = []
    for a, b in zip(idx, idx[1:]):
        g = (b - a - 1) * 0.01
        if g >= 0.45 and g > limit:
            s0, s1 = (a + 1) * n, b * n            # the silence [s0, s1)
            drop = int((g - limit) * SR)
            mid = (s0 + s1) // 2
            cuts.append((mid - drop // 2, mid - drop // 2 + drop))
    y = x
    for c0, c1 in reversed(cuts):
        xf = int(0.015 * SR)
        fo = np.cos(np.linspace(0, np.pi / 2, xf))
        fi = np.sin(np.linspace(0, np.pi / 2, xf))
        joined = y[c0 - xf:c0] * fo + y[c1:c1 + xf] * fi
        y = np.concatenate([y[:c0 - xf], joined, y[c1 + xf:]])
    with wave.open(p, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(np.clip(np.round(y * 32767), -32768, 32767).astype(np.int16).tobytes())
    rep[pid] = {"limit": limit, "removed_s": round((len(x) - len(y)) / SR, 3), "cuts": len(cuts)}
    print(pid, rep[pid])
json.dump(rep, open(f"{D}/trims.json", "w"), indent=1)

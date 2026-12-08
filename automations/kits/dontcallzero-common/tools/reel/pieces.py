"""Runs in the stt image. Cuts every piece of pieces.json out of its take (w48/<take>.wav) inside its window: from
the first 10 ms frame above -50 dBFS - 60 ms to the last one + 80 ms (the craft's speech end + 60 ms, never past the
window, which always sits in silence between words/turns), DC removed, 10 ms / 50 ms raised-cosine fades; then the
craft gates: noise-burst scan = [] and edge step ~0 -> pieces/<id>.wav + pieces.qc.json."""
import json, os, sys
import numpy as np
sys.path.insert(0, "/vc"); import voice_clean as VC
sys.path.insert(0, "/w"); from asr_lib import rd, wr
SR = 48000; os.makedirs("pieces", exist_ok=True); qc = {}
def fade(x, a=0.01, b=0.05):
    x = x.copy(); na, nb = int(a * SR), int(b * SR)
    x[:na] *= 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, na)); x[-nb:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, nb))
    return x
for p in json.load(open(sys.argv[1] if len(sys.argv) > 1 else "pieces.json")):
    x, _ = rd(f"w48/{p['take']}.wav"); A, B = int(p["a"] * SR), int(min(p["b"], len(x) / SR) * SR); w = x[A:B]
    n = int(0.01 * SR); f = w[: len(w) // n * n].reshape(-1, n); db = 20 * np.log10(np.sqrt((f ** 2).mean(1)) + 1e-9)
    on = np.where(db > -50)[0]
    s = max(0, on[0] * n - int(0.06 * SR)); e = min(len(w), (on[-1] + 1) * n + int(0.08 * SR))
    seg = w[s:e] - w[s:e].mean(); seg = fade(seg)
    wr(f"pieces/{p['id']}.wav", seg)
    qc[p["id"]] = {"from": round(p["a"] + s / SR, 3), "to": round(p["a"] + e / SR, 3), "len": round(len(seg) / SR, 3),
                   "bursts": VC.scan(seg, SR), "edge": round(VC.edge_jump(seg), 4), "peak": round(float(np.abs(seg).max()), 3)}
    print(p["id"], json.dumps(qc[p["id"]]))
json.dump(qc, open((sys.argv[1] if len(sys.argv) > 1 else "pieces.json").replace(".json", ".qc.json"), "w"), indent=1)

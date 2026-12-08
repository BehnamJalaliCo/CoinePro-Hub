"""Final-mix gates (stt image: numpy + faster-whisper small): (1) the whole mix transcribed (fa) against the script in
order, plus a per-line window check (each line's span ASR'd alone out of the FINAL mix); (2) no noise burst within
-0.8..+0.6 s of any line end (voice_clean burst mask); (3) dialogue on top: speech-time RMS of the DX stem vs the rest;
(4) the hard-cut gate result from mix_reel.py. Usage: python qc_mix_reel.py <edit dir> <mix 16k mono wav> <out json>"""
import difflib
import json
import re
import sys
import wave

import numpy as np

sys.path.insert(0, "/vc")
import voice_clean as VC  # noqa: E402
from faster_whisper import WhisperModel  # noqa: E402

E, W16, OUTP = sys.argv[1], sys.argv[2], sys.argv[3]
T = json.load(open(f"{E}/timeline.json"))
P = {p["id"]: p for p in json.load(open(f"{E}/takes/pieces.json"))}
plan = json.load(open(f"{E}/mix/plan.out.json"))


def norm(s):
    return re.sub(r"[^\w]", "", s.replace("‌", "").replace("ي", "ی").replace("ك", "ک").replace("ِ", "").replace("ُ", ""))


def rd16(p):
    with wave.open(p) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768.0


def rd24(p):
    with wave.open(p) as w:
        b = np.frombuffer(w.readframes(w.getnframes()), np.uint8).reshape(-1, 3).astype(np.int32)
    v = (b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)); v = np.where(v >= 1 << 23, v - (1 << 24), v)
    return v.reshape(-1, 2).mean(1) / 8388608.0


m = WhisperModel("/models/small", device="cpu", compute_type="int8", cpu_threads=4)
x16 = rd16(W16)
voices = [v for v in T["voices"] if P[v["id"]].get("text")]
want = " ".join(P[v["id"]]["text"] for v in voices)
segs, _ = m.transcribe(x16, language="fa", beam_size=5, vad_filter=True)
segs = list(segs)
heard = " ".join(s.text.strip() for s in segs)
sim = difflib.SequenceMatcher(None, norm(heard), norm(want), autojunk=False).ratio()
lines = []
for v in voices:
    a, b = int(max(0, v["s0"] - 0.1) * 16000), int((v["s1"] + 0.15) * 16000)
    s2, _ = m.transcribe(x16[a:b], language="fa", beam_size=5, vad_filter=False)
    h = "".join(s.text for s in s2).strip()
    r = difflib.SequenceMatcher(None, norm(h), norm(P[v["id"]]["text"])).ratio()
    lines.append({"id": v["id"], "t": round(v["s0"], 2), "want": P[v["id"]]["text"], "heard": h, "sim": round(r, 3)})
    print(v["id"], round(r, 3), h, "|", P[v["id"]]["text"], flush=True)
mix = rd24(f"{E}/mix/master.wav")
bm = VC.burst_mask(VC.frames(mix.astype(np.float32)))
FR = 0.01
bad = []
for v in T["voices"]:
    a, z = max(0, int((v["s1"] - 0.8) / FR)), int((v["s1"] + 0.6) / FR)
    idx = np.where(bm[a:z])[0]
    if len(idx):
        bad.append({"id": v["id"], "voice_end": v["s1"], "burst_at": round((a + int(idx[0])) * FR, 2)})
dx = rd24(f"{E}/mix/stem_dx.wav")
rest = rd24(f"{E}/mix/stem_mx.wav") + rd24(f"{E}/mix/stem_amb.wav") + rd24(f"{E}/mix/stem_fx.wav")
SR = 48000
margins = []
for v in T["voices"]:
    if v["id"] in ("E1x", "Z3x"):
        continue
    a, b = int(v["s0"] * SR), int(v["s1"] * SR)
    r_ = lambda y: 20 * np.log10(np.sqrt(np.mean(y[a:b] ** 2)) + 1e-12)  # noqa: E731
    margins.append({"id": v["id"], "dx_db": round(r_(dx), 1), "rest_db": round(r_(rest), 1), "margin": round(r_(dx) - r_(rest), 1)})
res = {"asr_similarity_whole": round(sim, 3), "asr_heard_whole": heard, "lines": lines,
       "lines_below_0.6": [l_ for l_ in lines if l_["sim"] < 0.6], "line_end_bursts": bad,
       "bursts_anywhere": [round(i * FR, 2) for i in np.where(bm)[0]][:20], "dialogue_margins": margins,
       "min_margin": min(mm["margin"] for mm in margins), "hard_cut_counts": plan["hard_cut_counts"]}
json.dump(res, open(OUTP, "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: res[k] for k in ("asr_similarity_whole", "line_end_bursts", "bursts_anywhere", "min_margin",
                                      "hard_cut_counts")}, ensure_ascii=False))
print("below 0.6:", [(l_["id"], l_["sim"]) for l_ in res["lines_below_0.6"]])
print("margins<15:", [(mm["id"], mm["margin"]) for mm in margins if mm["margin"] < 15])

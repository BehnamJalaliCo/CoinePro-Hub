"""Long 1 — the final mix heard back (stt image: faster-whisper small + voice_clean): the MP4's own audio is
transcribed whole (fa, word timestamps) and compared with the script, in order (similarity of all words), and line
by line (the words heard inside each line's window vs that line: every line below 0.5 is listed for the editor's
ear); the noise-burst gate at every line end (voice_clean.scan_mix, -0.8..+0.6 s) must be empty.
Usage: python qc_asr_long.py <edit dir> <audio16.wav> <audio48.wav> <out json>   (the MP4's audio, mono, made by
make_long.sh with the host ffmpeg: the stt image has none)"""
import difflib
import json
import re
import wave
import sys

import numpy as np

sys.path.insert(0, "/vc")
import voice_clean as VC  # noqa: E402
from faster_whisper import WhisperModel  # noqa: E402

E, A16, A48, OUTP = sys.argv[1:5]
T = json.load(open(f"{E}/timeline.json"))
P = {p["id"]: p for p in json.load(open(f"{E}/takes/pieces.json"))}


def norm(s):
    s = s.replace("‌", "").replace("ي", "ی").replace("ك", "ک")
    s = re.sub(r"[ً-ْ]", "", s)
    return re.sub(r"[^\w]", "", s)


def rd(p):
    with wave.open(p) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768.0


x = rd(A16)
m = WhisperModel("/models/small", device="cpu", compute_type="int8", cpu_threads=4)
segs, _ = m.transcribe(x, language="fa", beam_size=5, vad_filter=False, word_timestamps=True)
words = [{"w": w.word, "s": float(w.start), "e": float(w.end)} for s in segs for w in (s.words or [])]
heard_all = "".join(w["w"] for w in words).strip()
want_all = " ".join(P[v["id"]]["text"] for v in T["voices"])
sim_all = difflib.SequenceMatcher(None, norm(heard_all), norm(want_all), autojunk=False).ratio()
lines = []
for v in T["voices"]:
    ws = [w["w"] for w in words if v["s0"] - 0.15 <= (w["s"] + w["e"]) / 2 <= v["s1"] + 0.15]
    h = "".join(ws).strip(); want = P[v["id"]]["text"]
    lines.append({"id": v["id"], "beat": v["beat"], "t": round(v["s0"], 2), "want": want, "heard": h,
                  "sim": round(difflib.SequenceMatcher(None, norm(h), norm(want)).ratio(), 3)})
b = VC.burst_mask(VC.frames(rd(A48)))          # voice_clean.scan_mix on the MP4's own audio
bursts = []
for v in T["voices"]:
    a, z = max(0, int((v["s1"] - 0.8) / VC.FR)), int((v["s1"] + 0.6) / VC.FR)
    idx = np.where(b[a:z])[0]
    if len(idx):
        bursts.append({"id": v["id"], "voice_end": round(v["s1"], 2), "burst_at": round((a + int(idx[0])) * VC.FR, 2)})
low = [l for l in lines if l["sim"] < 0.5]
json.dump({"sim_all": round(sim_all, 3), "heard_all": heard_all, "lines": lines, "low": low, "bursts_at_line_ends": bursts,
           "words": len(words)}, open(OUTP, "w"), ensure_ascii=False, indent=1)
print("whole transcript similarity", round(sim_all, 3), "| lines < 0.5:", [(l["id"], l["sim"]) for l in low],
      "| bursts at line ends:", bursts)

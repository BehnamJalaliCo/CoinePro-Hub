"""Per-line voice QC (stt image: faster-whisper small, fa): every cut piece p16/<id>.wav transcribed alone and
compared with its expected words (pieces.json `text`) -> piece_asr.json. The small model is weak at Persian:
similarity is a screen, the transcript is read by the editor (an ad-lib, a repeat or a read note is still obvious)."""
import difflib
import json
import re
import wave

import numpy as np
from faster_whisper import WhisperModel


def norm(s):
    s = s.replace("‌", "").replace("ي", "ی").replace("ك", "ک").replace("ِ", "").replace("ُ", "")
    return re.sub(r"[^\w]", "", s)


m = WhisperModel("/models/small", device="cpu", compute_type="int8", cpu_threads=4)
out = {}
for p in json.load(open("pieces.json")):
    if not p.get("text"):
        continue
    w = wave.open(f"p16/{p['id']}.wav")
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    segs, _ = m.transcribe(x, language="fa", beam_size=5, vad_filter=False)
    heard = "".join(s.text for s in segs).strip()
    sim = difflib.SequenceMatcher(None, norm(heard), norm(p["text"])).ratio()
    out[p["id"]] = {"want": p["text"], "heard": heard, "sim": round(sim, 3), "len": round(len(x) / 16000 - 0.3, 2)}
    print(p["id"], out[p["id"]]["sim"], "|", heard, "|", p["text"], flush=True)
json.dump(out, open("piece_asr.json", "w"), ensure_ascii=False, indent=1)

"""Runs in the stt image (faster-whisper small + numpy): ASR (fa, word timestamps) of every w16/<name>.wav, the
speech islands (10 ms frames > -40 dBFS, gaps >= 0.25 s), noise-burst scan of the raw take, and a similarity of the
ASR with the expected bare words -> asr.json. Usage: python asr3.py [names...]"""
import json, sys, os, re, difflib, wave
import numpy as np
sys.path.insert(0, "/vc"); import voice_clean as VC
from faster_whisper import WhisperModel
def rd(p):
    with wave.open(p) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0, w.getframerate()
def norm(s):
    s = s.replace("\u200c", "").replace("ي", "ی").replace("ك", "ک").replace("ِ", "")
    return re.sub(r"[^\w]", "", s)
def islands(x, sr, thr=-40.0, gap=0.25):
    n = int(0.01 * sr); f = x[: len(x) // n * n].reshape(-1, n)
    db = 20 * np.log10(np.sqrt((f ** 2).mean(1)) + 1e-9); on = db > thr; out = []; s = None; last = None
    for i, v in enumerate(on):
        if v:
            if s is None: s = i
            elif last is not None and (i - last) * 0.01 >= gap: out.append([s * 0.01, (last + 1) * 0.01]); s = i
            last = i
    if s is not None: out.append([s * 0.01, (last + 1) * 0.01])
    return [[round(a, 2), round(b, 2)] for a, b in out if b - a >= 0.08]
model = WhisperModel("/models/small", device="cpu", compute_type="int8", cpu_threads=4)
items = {it["name"]: it for it in json.load(open(os.environ.get("ITEMS_JSON", "items.json")))}
names = sys.argv[1:] or sorted(n[:-4] for n in os.listdir("w16"))
res = json.load(open("asr.json")) if os.path.exists("asr.json") else {}
for name in names:
    segs, _ = model.transcribe(f"w16/{name}.wav", language="fa", word_timestamps=True, beam_size=5, vad_filter=False)
    words, text = [], []
    for s in segs:
        text.append(s.text)
        words += [{"w": w.word, "s": round(float(w.start), 2), "e": round(float(w.end), 2)} for w in s.words or []]
    x, sr = rd(f"w48/{name}.wav")
    it = items.get(name, {}); want = it.get("line") or " ".join(it.get("lines", []))
    asr = "".join(text).strip()
    res[name] = {"asr": asr, "sim": round(difflib.SequenceMatcher(None, norm(asr), norm(want)).ratio(), 3),
                 "len": round(len(x) / sr, 2), "islands": islands(x, sr), "raw_bursts": VC.scan(x, sr), "words": words}
    print(name, res[name]["len"], res[name]["sim"], asr, flush=True)
json.dump(res, open("asr.json", "w"), ensure_ascii=False, indent=1)

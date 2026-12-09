"""Long 1 — from takes to clean pieces, one piece per BEAT (stt image: faster-whisper small + numpy + voice_clean).
For every take of items.json (w48/<name>.wav = raw/<name>.wav decoded with the WAV-header-double fix, resampled
to 48 kHz by ffmpeg):
 1. ASR of the whole take (fa, word timestamps) -> asr.json (+ the take's similarity with its expected words);
 2. SPLIT (a take with several lines: a multi-speaker scene or one speaker's lines): the expected text and the ASR are
    aligned character by character (difflib on normalised letters); each turn boundary maps to an ASR time, which is
    snapped to the nearest real silence of the take (10 ms frames < -40 dBFS, >= 0.10 s; the quietest frame in it).
    A single line = the whole take;
 3. CUT each piece in its window exactly as Reel 1 (tools/reel/cut_pieces.py): speech = first frame > -50 dBFS - 60 ms
    .. last + 80 ms, DC removed; the BREATH RULE (any silence inside a line longer than 0.32 s loses its middle,
    15 ms equal-power crossfade, never a word touched); 10/50 ms raised-cosine fades; gates: burst scan = [] and edge
    step ~0 -> pieces/L<beat>.wav (48 kHz) + p16/L<beat>.wav;
 4. per-piece ASR (the piece alone) vs its line -> piece_asr.json; median f0 per piece (speaker check: a piece whose
    f0 sits nearer the OTHER speaker of its take than its own is flagged = a split error).
Reused Reel 1 pieces (items.json `reuse`) are copied from the reel's takes/pieces and ASR-checked the same way.
Usage (docker, see run_voices.sh): python split_cut.py [take names...]   (default: every take not yet in asr.json)"""
import difflib
import json
import os
import re
import shutil
import sys
import wave

import numpy as np

sys.path.insert(0, "/vc")
import voice_clean as VC  # noqa: E402
from faster_whisper import WhisperModel  # noqa: E402

SR = 48000
REEL = "/reel"            # the reel's takes dir (ro)
D = json.load(open("items.json"))
ITEMS = {it["name"]: it for it in D["items"]}
GAP = {}                  # per-piece breath limit override (s)
# the editor's turn boundaries where the ASR missed a turn and the aligner could not place it (checked against the
# take's silences + the per-piece ASR): LB1 — the whole-take ASR skipped Max's first line «تو دیگه کی هستی؟»
CUTS = {"LB1": [1.0, 3.2, 4.7, 8.47, 13.58, 17.33, 19.35]}


def rd(p):
    with wave.open(p) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768.0
        return x, w.getframerate()


def wr(p, x, sr=SR):
    with wave.open(p, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(np.clip(np.round(x * 32767), -32768, 32767).astype(np.int16).tobytes())


def to48(x, sr):
    if sr == SR:
        return x
    n = int(round(len(x) * SR / sr))
    return np.interp(np.arange(n) * sr / SR, np.arange(len(x)), x)


def to16(x):
    return np.interp(np.arange(0, len(x), 3), np.arange(len(x)), x)


def norm(s):
    s = s.replace("‌", "").replace("ي", "ی").replace("ك", "ک")
    s = re.sub(r"[ً-ْ]", "", s)
    return re.sub(r"[^\w]", "", s)


def frames_db(x, n=SR // 100):
    f = x[: len(x) // n * n].reshape(-1, n)
    return 20 * np.log10(np.sqrt((f ** 2).mean(1)) + 1e-12)


def silences(x, thr=-40.0, min_len=0.10):
    db = frames_db(x); on = db > thr; out = []; s = None
    for i, v in enumerate(on):
        if not v and s is None:
            s = i
        elif v and s is not None:
            if (i - s) * 0.01 >= min_len:
                k = s + int(np.argmin(db[s:i]))
                out.append((s * 0.01, i * 0.01, k * 0.01 + 0.005))
            s = None
    return out


def align_bounds(lines, words, x):
    exp = [norm(l) for l in lines]
    E = "".join(exp)
    A, owner = "", []
    for wi, w in enumerate(words):
        t = norm(w["w"]); A += t; owner += [wi] * len(t)
    sm = difflib.SequenceMatcher(None, E, A, autojunk=False)
    blocks = [b for b in sm.get_matching_blocks() if b.size]
    xs = [0] + [p for b in blocks for p in (b.a, b.a + b.size)] + [len(E)]
    ys = [0] + [p for b in blocks for p in (b.b, b.b + b.size)] + [len(A)]
    sil = [s for s in silences(x) if s[0] > 0.05 and s[1] < len(x) / SR - 0.05]
    cuts, used = [], set()
    k = 0
    for i in range(len(lines) - 1):
        k += len(exp[i])
        j = int(round(np.interp(k, xs, ys)))
        if 0 < j < len(A):
            wa, wb = owner[j - 1], owner[j]
            tb = (words[wa]["e"] + words[wb]["s"]) / 2 if wa != wb else words[wb]["s"]
        else:
            tb = (i + 1) / len(lines) * len(x) / SR
        cand = [(abs(c - tb), n, c) for n, (a, b, c) in enumerate(sil) if n not in used and abs(c - tb) < 1.2
                and (not cuts or c > cuts[-1] + 0.2)]
        if cand:
            _, n, c = min(cand); used.add(n); cuts.append(c)
        else:
            cuts.append(tb)
    return cuts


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
    y = x; xf = int(0.015 * SR)
    fo, fi = np.cos(np.linspace(0, np.pi / 2, xf)), np.sin(np.linspace(0, np.pi / 2, xf))
    for c0, c1, _ in reversed(cuts):
        y = np.concatenate([y[:c0 - xf], y[c0 - xf:c0] * fo + y[c1:c1 + xf] * fi, y[c1 + xf:]])
    return y, [g for _, _, g in cuts]


def fade(x, a=0.01, b=0.05):
    x = x.copy(); na, nb = int(a * SR), int(b * SR)
    x[:na] *= 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, na)); x[-nb:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, nb))
    return x


def cut(w, limit):
    db = frames_db(w); on = np.where(db > -50)[0]; n = SR // 100
    if not len(on):
        return None, {}
    s = max(0, on[0] * n - int(0.06 * SR)); e = min(len(w), (on[-1] + 1) * n + int(0.08 * SR))
    seg = w[s:e] - w[s:e].mean()
    seg, sq = squeeze(seg, limit)
    return fade(seg), {"s": s / SR, "e": e / SR, "squeezed_gaps": sq}


def f0_med(x):
    x16 = x[::3]; sr = SR // 3; n = int(0.04 * sr); hop = int(0.01 * sr); out = []
    lo, hi = int(sr / 320), int(sr / 60)
    for a in range(0, len(x16) - n, hop):
        f = x16[a:a + n] - x16[a:a + n].mean(); e = float((f * f).sum())
        if 20 * np.log10(np.sqrt(e / n) + 1e-9) < -35:
            continue
        ac = np.correlate(f, f, "full")[n - 1:]; ac /= ac[0] + 1e-9
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > 0.5:
            out.append(sr / k)
    return round(float(np.median(out)), 1) if out else None


def transcribe(m, x16, words=False):
    segs, _ = m.transcribe(x16.astype(np.float32), language="fa", beam_size=5, vad_filter=False, word_timestamps=words)
    segs = list(segs)
    text = "".join(s.text for s in segs).strip()
    ws = [{"w": w.word, "s": round(float(w.start), 2), "e": round(float(w.end), 2)} for s in segs for w in (s.words or [])] if words else []
    return text, ws


def main():
    for d in ("pieces", "p16"):
        os.makedirs(d, exist_ok=True)
    asr = json.load(open("asr.json")) if os.path.exists("asr.json") else {}
    P = {p["id"]: p for p in json.load(open("pieces.json"))} if os.path.exists("pieces.json") else {}
    QC = json.load(open("pieces.qc.json")) if os.path.exists("pieces.qc.json") else {}
    PA = json.load(open("piece_asr.json")) if os.path.exists("piece_asr.json") else {}
    m = WhisperModel("/models/small", device="cpu", compute_type="int8", cpu_threads=int(os.environ.get("THREADS", "4")))
    names = sys.argv[1:] or [n for n in ITEMS if n not in asr and os.path.exists(f"w48/{n}.wav")]
    todo = []
    for name in names:
        it = ITEMS[name]
        x, sr = rd(f"w48/{name}.wav"); x = to48(x, sr)
        text, words = transcribe(m, to16(x), True)
        want = " ".join(it["lines"])
        asr[name] = {"asr": text, "sim": round(difflib.SequenceMatcher(None, norm(text), norm(want)).ratio(), 3),
                     "len": round(len(x) / SR, 2), "raw_bursts": VC.scan(x.astype(np.float32), SR), "words": words}
        n = len(it["beats"])
        cuts = CUTS.get(name) or (align_bounds(it["lines"], words, x) if n > 1 else [])
        edges = [0.0] + cuts + [len(x) / SR]
        print("TAKE", name, asr[name]["len"], asr[name]["sim"], "cuts", [round(c, 2) for c in cuts], flush=True)
        for i, g in enumerate(it["beats"]):
            pid = f"L{g:03d}"
            a, b = edges[i], edges[i + 1]
            seg, info = cut(x[int(a * SR):int(b * SR)], GAP.get(pid, 0.32))
            if seg is None:
                print("EMPTY", pid, flush=True); continue
            wr(f"pieces/{pid}.wav", seg)
            wr(f"p16/{pid}.wav", np.concatenate([np.zeros(4800), to16(seg), np.zeros(4800)]), 16000)
            P[pid] = {"id": pid, "take": name, "beat": g, "who": it["who"][i] if isinstance(it["who"], list) else it["who"],
                      "speaker": it["turns"][i][0] if "turns" in it else None, "a": round(a, 3), "b": round(b, 3),
                      "text": it["lines"][i]}
            QC[pid] = {"from": round(a + info["s"], 3), "to": round(a + info["e"], 3), "len": round(len(seg) / SR, 3),
                       "squeezed_gaps": info["squeezed_gaps"], "bursts": VC.scan(seg.astype(np.float32), SR),
                       "edge": round(VC.edge_jump(seg.astype(np.float32)), 4), "peak": round(float(np.abs(seg).max()), 3),
                       "f0": f0_med(seg)}
            todo.append(pid)
    # reused Reel 1 pieces (already cut + squeezed by the reel's cut_pieces.py)
    for g, rid in D.get("reuse", {}).items():
        rids = rid if isinstance(rid, list) else [rid]
        for j, r in enumerate(rids):
            pid = f"L{int(g):03d}" + ("" if len(rids) == 1 else "ab"[j])
            if pid in P and os.path.exists(f"pieces/{pid}.wav"):
                continue
            shutil.copy(f"{REEL}/pieces/{r}.wav", f"pieces/{pid}.wav")
            y, _ = rd(f"pieces/{pid}.wav")
            wr(f"p16/{pid}.wav", np.concatenate([np.zeros(4800), to16(y), np.zeros(4800)]), 16000)
            rp = {p["id"]: p for p in json.load(open(f"{REEL}/pieces.json"))}[r]
            P[pid] = {"id": pid, "take": "REEL:" + rp["take"], "beat": int(g), "who": rp["who"], "speaker": None,
                      "text": rp["text"], "reel_piece": r}
            QC[pid] = {"len": round(len(y) / SR, 3), "bursts": VC.scan(y.astype(np.float32), SR),
                       "edge": round(VC.edge_jump(y.astype(np.float32)), 4), "peak": round(float(np.abs(y).max()), 3),
                       "f0": f0_med(y), "reel": True}
            todo.append(pid)
    for g, src in D.get("reuse_piece", {}).items():      # the same TV ad heard again (beat 176 = beat 22's piece)
        pid = f"L{int(g):03d}"; sp = "L" + src.split("-")[1].zfill(3)
        if os.path.exists(f"pieces/{sp}.wav") and (pid not in P or P[pid].get("src") != sp or sp in todo):
            shutil.copy(f"pieces/{sp}.wav", f"pieces/{pid}.wav"); shutil.copy(f"p16/{sp}.wav", f"p16/{pid}.wav")
            P[pid] = dict(P[sp], id=pid, beat=int(g), src=sp); QC[pid] = dict(QC[sp]); todo.append(pid)
    # speaker check inside each multi take: a piece's f0 must sit nearer its own speaker's median than the other's
    for name in {P[p]["take"] for p in todo if not P[p]["take"].startswith("REEL")}:
        ps = [p for p in P.values() if p["take"] == name and p.get("speaker")]
        spk = {p["speaker"] for p in ps}
        if len(spk) == 2:
            med = {s: np.median([QC[p["id"]]["f0"] for p in ps if p["speaker"] == s and QC[p["id"]]["f0"]] or [0]) for s in spk}
            for p in ps:
                f = QC[p["id"]]["f0"]; o = [s for s in spk if s != p["speaker"]][0]
                QC[p["id"]]["speaker_ok"] = bool(f is None or abs(f - med[p["speaker"]]) <= abs(f - med[o]))
    for pid in sorted(set(todo)):
        y, _ = rd(f"p16/{pid}.wav")
        heard, _ = transcribe(m, y)
        want = P[pid]["text"]
        PA[pid] = {"want": want, "heard": heard, "sim": round(difflib.SequenceMatcher(None, norm(heard), norm(want)).ratio(), 3),
                   "len": QC[pid]["len"]}
        print("PIECE", pid, PA[pid]["sim"], QC[pid].get("f0"), QC[pid].get("speaker_ok"), QC[pid]["bursts"], "|", heard,
              "|", want, flush=True)
    json.dump(asr, open("asr.json", "w"), ensure_ascii=False, indent=1)
    json.dump(sorted(P.values(), key=lambda p: p["id"]), open("pieces.json", "w"), ensure_ascii=False, indent=1)
    json.dump(QC, open("pieces.qc.json", "w"), indent=1)
    json.dump(PA, open("piece_asr.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()

"""Long 1 — QC of a rendered file (api image: numpy + Pillow + ffmpeg). Reel 1's QC (tools/reel/reel1_qc.py) for 16:9:
1. a frame every 2 s (t = 1, 3, 5 …) is pulled from the MP4 and matched against every beat picture (grey 96x54 of the
   centre 80 %, best normalised correlation): the picture on screen must be the timeline's picture of that instant,
   and the line heard at that second must belong to that beat (or ⏸ / a wordless beat / between lines). A beat whose
   picture does not exist yet must show the PLACEHOLDER.
2. pauses: speech islands of the DX stem (10 ms frames > the stem's speech median - 24 dB); every silent gap > 0.6 s
   between the first and the last word is listed and classed: a MARKED pause (⏸ 102, 168, 257), a WORDLESS beat in
   between (exterior / insert / card: not a dialogue pause), or UNMARKED (must be none);
3. loudness of the MP4's own audio (ebur128, true peak) and the stream facts (codec, profile, size, fps, colour tags).
Usage: python qc_long.py <edit dir> <pics dir> <file.mp4> <out json>"""
import json
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image

E, PICS, MP4, OUTP = sys.argv[1:5]
T = json.load(open(f"{E}/timeline.json"))
BEATS, VOICES = T["beats"], T["voices"]
BB = {b["beat"]: b for b in BEATS}
gw, gh = 96, 54
MARKED = {102: "⏸1 «دیدم»", 168: "⏸4 «…چی شده؟»", 257: "⏸5 «به کی زنگ بزنم؟»"}
MARKED_WORDLESS = {106: "⏸2 the office's silence", 123: "⏸3 Zero's knuckles"}


def small(img):
    w, h = img.size
    a = np.asarray(img.convert("L").resize((gw, gh), Image.BILINEAR, box=(w * 0.1, h * 0.1, w * 0.9, h * 0.9))).astype(np.float64)
    a -= a.mean(); return a / (np.linalg.norm(a) + 1e-9)


def beat_at(t):
    for b in BEATS:
        if b["t0"] <= t < b["t1"]:
            return b
    return BEATS[-1]


def main():
    refs = {}
    for b in BEATS:
        p = f"{PICS}/{b['pic']}.png"
        if os.path.exists(p):
            refs[b["pic"]] = small(Image.open(p))
    # frames every 2 s
    ts = list(np.arange(1.0, T["t_end"] - 0.2, 2.0))
    # exactly the frames at t = 1, 3, 5 … s (frame numbers 30, 90, 150 …; the fps filter would take the frame 1 s early)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", MP4, "-vf", "select='not(mod(n-30\\,60))',scale=480:270",
                          "-vsync", "vfr", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 270, 480, 3)
    rows, bad = [], []
    for k, t in enumerate(ts[: len(fr)]):
        tt = 1.0 + 2.0 * k
        b = beat_at(tt)
        im = Image.fromarray(fr[k])
        heard = "[between lines]"
        for v in VOICES:
            if v["s0"] - 0.05 <= tt <= v["s1"] + 0.05:
                heard = v["id"]; break
        if b.get("wordless"):
            heard = "[wordless beat]" if heard == "[between lines]" else heard
        if b.get("black_from") is not None and tt >= b["black_from"]:
            rows.append({"t": tt, "beat": b["beat"], "pic": b["pic"], "match": "BLACK", "score": None, "heard": "[black]", "ok": True})
            continue
        if b["pic"] not in refs:
            a = np.asarray(im).astype(int)
            yel = ((a[..., 0] > 190) & (a[..., 1] > 140) & (a[..., 2] < 110)).sum()    # «PICTURE PENDING» in yellow
            ok = yel > 40 and a.mean() < 90
            rows.append({"t": tt, "beat": b["beat"], "pic": b["pic"], "match": "PLACEHOLDER", "score": None,
                         "heard": heard, "ok": bool(ok)})
            if not ok:
                bad.append(rows[-1])
            continue
        s = small(im)
        sc = {p: float((s * r).sum()) for p, r in refs.items()}
        best = max(sc, key=sc.get)
        ok = best == b["pic"] or sc[b["pic"]] >= sc[best] - 0.03
        lb = heard if heard.startswith("[") else str(next(v["beat"] for v in VOICES if v["id"] == heard))
        line_ok = heard.startswith("[") or int(lb) == b["beat"]
        rows.append({"t": tt, "beat": b["beat"], "pic": b["pic"], "match": best, "score": round(sc[b["pic"]], 2),
                     "best_score": round(sc[best], 2), "heard": heard, "ok": bool(ok and line_ok)})
        if not (ok and line_ok):
            bad.append(rows[-1])
    # pauses on the DX stem
    def stem(name):
        with wave.open(f"{E}/mix/{name}.wav") as w:
            n = w.getnframes(); sr = w.getframerate(); b3 = np.frombuffer(w.readframes(n), np.uint8).reshape(-1, 2, 3)
        y = (b3[..., 0].astype(np.int32) | (b3[..., 1].astype(np.int32) << 8) | (b3[..., 2].astype(np.int32) << 16))
        return (np.where(y >= 1 << 23, y - (1 << 24), y).mean(1) / 8388608.0).astype(np.float32), sr
    x, sr = stem("stem_dx")
    rest = sum(stem(k)[0] for k in ("stem_mx", "stem_amb", "stem_fx"))
    margins = []
    for v in VOICES:      # dialogue on top: speech RMS over everything else during the line
        a_, c_ = int(v["s0"] * sr), int(v["s1"] * sr)
        d1 = 10 * np.log10(np.mean(x[a_:c_].astype(np.float64) ** 2) + 1e-12); d2 = 10 * np.log10(np.mean(rest[a_:c_].astype(np.float64) ** 2) + 1e-12)
        margins.append((round(float(d1 - d2), 1), v["id"]))
    margins.sort()
    del rest
    h = sr // 100; f = x[: len(x) // h * h].reshape(-1, h); dbs = 20 * np.log10(np.sqrt((f ** 2).mean(1)) + 1e-12)
    thr = float(np.median(dbs[dbs > -60])) - 24
    on = np.where(dbs > thr)[0]
    gaps = []
    for a, c in zip(on, on[1:]):
        g = (c - a - 1) * 0.01
        if g > 0.6:
            g0, g1 = (a + 1) * 0.01, c * 0.01
            inside = [bt for bt in BEATS if bt["t0"] < g1 - 0.05 and bt["t1"] > g0 + 0.05]
            wl = [bt["beat"] for bt in inside if bt.get("wordless")]
            nxt = beat_at(g1 + 0.02)["beat"]
            blk = BB[257].get("black_from")
            if blk is not None and g0 < BB[257]["t1"] and g1 > blk:
                cls, why = "black", "the script's cut to black after the key click (257)"
                gaps.append({"from": round(g0, 2), "to": round(g1, 2), "len": round(g, 2), "class": cls, "why": why})
                continue
            if wl:
                cls = "marked-wordless" if set(wl) & set(MARKED_WORDLESS) else "wordless"
                why = ", ".join(MARKED_WORDLESS.get(w_, f"beat {w_}") for w_ in wl)
            elif nxt in MARKED:
                cls, why = "marked", MARKED[nxt]
            else:
                cls, why = "UNMARKED", f"before beat {nxt}"
            gaps.append({"from": round(g0, 2), "to": round(g1, 2), "len": round(g, 2), "class": cls, "why": why})
    # loudness + stream
    m = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", MP4, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    summ = m[m.rfind("Summary"):]
    pick = lambda key: float(summ.split(key)[1].split()[0])  # noqa: E731
    loud = {"I": pick("I:"), "LRA": pick("LRA:"), "TP": pick("Peak:")}
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", MP4],
                                   capture_output=True, text=True).stdout)
    vs = [s for s in pr["streams"] if s["codec_type"] == "video"][0]; au = [s for s in pr["streams"] if s["codec_type"] == "audio"][0]
    stream = {"duration": float(pr["format"]["duration"]), "size_mb": round(int(pr["format"]["size"]) / 1e6, 1),
              "v": f"{vs['codec_name']} {vs.get('profile')} {vs['width']}x{vs['height']} {vs['r_frame_rate']} {vs.get('pix_fmt')}",
              "colour": f"{vs.get('color_primaries')}/{vs.get('color_transfer')}/{vs.get('color_space')} {vs.get('color_range')}",
              "a": f"{au['codec_name']} {au['sample_rate']} Hz {au.get('channels')} ch {int(au.get('bit_rate', 0)) // 1000}k",
              "v_kbps": int(vs.get("bit_rate", 0)) // 1000}
    out = {"frames": rows, "frames_bad": bad, "pauses": gaps,
           "pause_counts": {c: sum(1 for g in gaps if g["class"] == c) for c in ("marked", "marked-wordless", "wordless", "black", "UNMARKED")},
           "loudness": loud, "stream": stream,
           "dialogue_margin_db": {"min": margins[0], "lowest5": margins[:5], "median": margins[len(margins) // 2][0]}}
    json.dump(out, open(OUTP, "w"), ensure_ascii=False, indent=1)
    print("frames", len(rows), "bad", len(bad), "| pauses", out["pause_counts"], "| loud", loud, "| margin", out["dialogue_margin_db"], "|", stream)


if __name__ == "__main__":
    main()

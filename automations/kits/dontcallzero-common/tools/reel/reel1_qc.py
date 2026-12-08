"""Reel 1 — QC of the FINAL file (api image: numpy + Pillow + ffmpeg).
1. One frame every second (t = k + 0.5) is pulled from the MP4 and matched against all 26 beat pictures (grey 54x96,
   the DP box of that instant removed by matching on the centre 80 %; best normalised correlation) -> the picture on
   screen must be the timeline's picture of the beat whose line is spoken at that second. Table rows: time, beat,
   expected picture, matched picture (+ score), the line being spoken (or ⏸ / end card).
2. Pauses: speech islands of the DX stem (10 ms frames > the stem's speech median - 24 dB); every silent gap > 0.6 s
   between the first and the last word is listed; only the 3 marked ones may exist.
3. Loudness of the MP4's own audio (ebur128, true peak); stream facts (codec, profile, size, fps, colour tags).
Usage: python reel1_qc.py <edit dir> <pics dir> <final.mp4> <out json>"""
import json
import subprocess
import sys
import wave

import numpy as np
from PIL import Image

E, PICS, MP4, OUTP = sys.argv[1:5]
T = json.load(open(f"{E}/timeline.json"))
BEATS = T["beats"]
VOICES = T["voices"]
SUB = {s["id"]: s["text"].replace(" / ", " ") for s in T["subs"]}
END0 = [o for o in T["overlays"] if o["id"] == "endcard"][0]["t0"]
gw, gh = 54, 96


def gray_small(img):
    w, h = img.size
    box = (w * 0.1, h * 0.1, w * 0.9, h * 0.9)
    a = np.asarray(img.convert("L").resize((gw, gh), Image.BILINEAR, box=box)).astype(np.float64)
    a -= a.mean()
    return a / (np.linalg.norm(a) + 1e-9)


refs = {}
for b in BEATS:
    im = Image.open(f"{PICS}/{b['pic']}.png")
    w, h = im.size
    ch = min(h, w * 1920 / 1080); cw = ch * 1080 / 1920
    refs[b["pic"]] = gray_small(im.crop(((w - cw) / 2, (h - ch) / 2, (w + cw) / 2, (h + ch) / 2)))


def frame_at(t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", MP4, "-frames:v", "1", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-s", "1080x1920", "-"], capture_output=True).stdout
    return Image.frombytes("RGB", (1080, 1920), raw)


rows = []
n = int(T["t_end"])
for k in range(n + 1):
    t = k + 0.5
    if t >= T["t_end"]:
        break
    beat = [b for b in BEATS if b["t0"] <= t < b["t1"]][0]
    f = gray_small(frame_at(t))
    scores = {p: float((f * r).sum()) for p, r in refs.items()}
    best = max(scores, key=scores.get)
    spk = [v for v in VOICES if v["s0"] <= t <= v["s1"]]
    if spk:
        v = spk[0]
        line = SUB[v["id"]]
        lbeat = v["beat"]
    else:
        nxt = [v for v in VOICES if v["s0"] > t]
        prv = [v for v in VOICES if v["s1"] < t]
        gap = (nxt[0]["s0"] - prv[-1]["s1"]) if nxt and prv else None
        line = ("[end card]" if t >= END0 else "[⏸ marked pause]" if gap and gap > 0.6 else "[between lines]")
        lbeat = beat["beat"] if t >= END0 or not nxt else nxt[0]["beat"] if gap and gap > 0.6 else beat["beat"]
    ok = best == beat["pic"] and lbeat == beat["beat"]
    rows.append({"t": t, "beat": beat["beat"], "pic": beat["pic"], "matched": best, "score": round(scores[best], 3),
                 "line_beat": lbeat, "line": line, "ok": ok})


def rd24(p):
    with wave.open(p) as w:
        b = np.frombuffer(w.readframes(w.getnframes()), np.uint8).reshape(-1, 3).astype(np.int32)
    v = (b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)); v = np.where(v >= 1 << 23, v - (1 << 24), v)
    return v.reshape(-1, 2).mean(1) / 8388608.0


dx = rd24(f"{E}/mix/stem_dx.wav")
fr = dx[: len(dx) // 480 * 480].reshape(-1, 480)
dbv = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-12)
thr = float(np.median(dbv[dbv > -60])) - 24
on = np.where(dbv > thr)[0]
gaps = []
for a, b in zip(on, on[1:]):
    g = (b - a - 1) * 0.01
    if g > 0.6:
        gaps.append({"from": round((a + 1) * 0.01, 2), "to": round(b * 0.01, 2), "gap_s": round(g, 2)})
lo = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", MP4, "-map", "0:a", "-af", "ebur128=peak=true", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
summ = lo[lo.rfind("Summary:"):]


def grab(key):
    import re
    m = re.search(key + r":\s+(-?[\d.]+)", summ)
    return float(m.group(1)) if m else None


probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", MP4],
                                  capture_output=True, text=True).stdout)
vs = [s for s in probe["streams"] if s["codec_type"] == "video"][0]
as_ = [s for s in probe["streams"] if s["codec_type"] == "audio"][0]
res = {"frames_checked": len(rows), "frames_ok": sum(r["ok"] for r in rows),
       "mismatches": [r for r in rows if not r["ok"]], "rows": rows,
       "speech_threshold_db": round(thr, 1), "silent_gaps_over_0.6s": gaps, "pause_count": len(gaps),
       "loudness": {"I_LUFS": grab("I"), "LRA_LU": grab("LRA"), "true_peak_dBTP": grab("Peak")},
       "video": {k: vs.get(k) for k in ("codec_name", "profile", "width", "height", "r_frame_rate", "pix_fmt", "color_space",
                                         "color_primaries", "color_transfer", "color_range", "bit_rate")},
       "audio": {k: as_.get(k) for k in ("codec_name", "sample_rate", "channels", "bit_rate")},
       "duration_s": float(probe["format"]["duration"]), "size_bytes": int(probe["format"]["size"])}
json.dump(res, open(OUTP, "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in res.items() if k not in ("rows",)}, ensure_ascii=False, indent=1))

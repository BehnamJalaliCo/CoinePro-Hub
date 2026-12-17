"""Long 1 — the picture render, 16:9 1920x1080 (api image: numpy + Pillow + ffmpeg), on the frame-accurate timeline.
Reel 1's render (tools/reel/reel1_render.py) for the wide episode: every frame = ONE Lanczos resample of the beat's
NATIVE picture (pics/L<beat>.png, 1672x941) through a moving 16:9 box = the beat's DP move (timeline `dp`: push /
pull / drift / tilt / snap / static, easing, anchor; micro-shake 2 px on the phone buzz), colour exactly as drawn
(owner: no grade) — only the script's memory beats are a little darker (x0.82) —, light film grain, then the editor
layers (subtitles, cards, glyph handles, watermark) with their fades. Hard cuts only, on the 1/30 s grid; beat 257
ends in black after the key click. A beat whose picture does not exist yet gets a clearly marked PLACEHOLDER
(«PICTURE PENDING · L142 …») so a draft renders now and the final later with the same command.
Encode: RGB frames piped to x264, converted explicitly to BT.709 limited range, H.264 High, CRF 16 (VBV cap),
AAC 320k 48 kHz, faststart.
Usage: python render_long.py <edit dir> <pics dir> <out.mp4> <audio.wav> [--only t1,t2,... (PNG stills)] [--preset P]"""
import json
import math
import os
import subprocess
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFont

E, PICS, OUTF, AUD = sys.argv[1:5]
ONLY = [float(x) for x in sys.argv[sys.argv.index("--only") + 1].split(",")] if "--only" in sys.argv else None
PRESET = sys.argv[sys.argv.index("--preset") + 1] if "--preset" in sys.argv else "slow"
FPS, W, H = 30, 1920, 1080
T = json.load(open(f"{E}/timeline.json"))
BEATS = T["beats"]
EASE = {"lin": lambda p: p, "in": lambda p: 1 - math.cos(p * math.pi / 2), "out": lambda p: math.sin(p * math.pi / 2),
        "inout": lambda p: 0.5 - 0.5 * math.cos(p * math.pi)}
IDX = json.load(open(f"{E}/overlays/index.json"))
OVS = list(T["overlays"]) + [{"id": "sub_" + s["id"], "t0": s["t0"], "t1": s["t1"], "fin": 0.05, "fout": 0.06}
                             for s in T["subs"]]
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fonts", "Inter[opsz,wght].ttf")
_cache = {}          # a small LRU per worker (a 14-min episode would otherwise keep every picture + overlay)
CACHE_MAX = 40


def _put(k, v):
    if len(_cache) >= CACHE_MAX:
        _cache.pop(next(iter(_cache)))
    _cache[k] = v
    return v


def placeholder(b):
    im = Image.new("RGB", (1672, 941), (28, 28, 30)); d = ImageDraw.Draw(im)
    for x in range(-941, 1672, 60):
        d.line((x, 941, x + 941, 0), fill=(44, 40, 24), width=18)
    f1 = ImageFont.truetype(FONT, 86); f2 = ImageFont.truetype(FONT, 44)
    f1.set_variation_by_axes([32, 900]); f2.set_variation_by_axes([22, 600])
    d.rectangle((120, 300, 1552, 640), fill=(10, 10, 10))
    d.text((836, 400), "PICTURE PENDING", font=f1, fill=(242, 194, 48), anchor="mm")
    d.text((836, 520), f"{b['pic']} · beat {b['beat']} · scene {b['scene']}", font=f2, fill=(235, 235, 235), anchor="mm")
    return im


def pic(b):
    k = b["pic"]
    if k not in _cache:
        p = f"{PICS}/{k}.png"
        if os.path.exists(p):
            im = Image.open(p).convert("RGB")
            if b.get("memory"):
                im = Image.fromarray(np.clip(np.asarray(im).astype(np.float32) * 0.82, 0, 255).astype(np.uint8))
        else:
            im = placeholder(b)
        _put(k, im)
    return _cache[k]


def ov(oid):
    k = "ov:" + oid
    if k not in _cache:
        im = np.asarray(Image.open(f"{E}/overlays/{oid}.png").convert("RGBA")).astype(np.float32)
        _put(k, (im[..., :3], im[..., 3:] / 255.0))
    return _cache[k]


GRAIN = []


def grain(i):
    if not GRAIN:
        rng = np.random.default_rng(7)
        GRAIN.extend(rng.normal(0, 1.2, (H // 2, W // 2)).astype(np.float32) for _ in range(12))
    g = GRAIN[(i * 7) % 12]
    return np.repeat(np.repeat(g, 2, 0), 2, 1)[..., None]


def beat_at(t):
    lo, hi = 0, len(BEATS) - 1
    while lo < hi:
        m = (lo + hi + 1) // 2
        if BEATS[m]["t0"] <= t:
            lo = m
        else:
            hi = m - 1
    return BEATS[lo]


def frame(i):
    t = i / FPS
    b = beat_at(t + 1e-6)
    if b.get("black_from") is not None and t >= b["black_from"]:
        return bytes(W * H * 3)
    d = b["dp"]
    end = b["t1"] if b.get("black_from") is None else b["black_from"]
    p = min(1.0, max(0.0, (t - b["t0"]) / max(1e-6, end - b["t0"])))
    e = EASE[d.get("e", "lin")](p)
    z0, z1 = d["z"]; z = z0 + (z1 - z0) * e
    c0, c1 = d.get("c", ((0.5, 0.5), (0.5, 0.5)))
    cx, cy = c0[0] + (c1[0] - c0[0]) * e, c0[1] + (c1[1] - c0[1]) * e
    if "snap" in d:
        sn = d["snap"]; q = math.sin(min(1.0, max(0.0, (t - b["t0"] - sn["dt"]) * FPS / sn["frames"])) * math.pi / 2)
        z = z + (sn["z"] - z) * q; cx, cy = cx + (sn["c"][0] - cx) * q, cy + (sn["c"][1] - cy) * q
    img = pic(b); iw, ih = img.size
    bh = min(ih, iw * H / W) / z; bw = bh * W / H
    x0 = min(max(cx * iw - bw / 2, 0), iw - bw); y0 = min(max(cy * ih - bh / 2, 0), ih - bh)
    if d.get("shake"):     # the phone buzz: 2 px micro-shake while it vibrates (2 pulses of 0.42 s)
        tt = t - b["t0"]
        if (tt % 0.58) < 0.42 and tt < 2 * 0.58 + 0.6:
            x0 = min(max(x0 + 0.9 * math.sin(i * 2.7), 0), iw - bw); y0 = min(max(y0 + 0.9 * math.cos(i * 3.1), 0), ih - bh)
    fr = np.asarray(img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + bw, y0 + bh))).astype(np.float32)
    fr += grain(i)
    if T.get("story_end") is not None and t >= T["story_end"]:
        fr.fill(0)  # The audience vote has its own screen after the reveal.
    for o in OVS:
        if o["t0"] <= t < o["t1"]:
            a = o.get("alpha", 1.0)
            if o["fin"] > 0:
                a = min(a, o.get("alpha", 1.0) * (t - o["t0"]) / o["fin"])
            if o["fout"] > 0:
                a = min(a, o.get("alpha", 1.0) * (o["t1"] - t) / o["fout"])
            a = max(0.0, min(1.0, a))
            rgb, al = ov(o["id"])
            x, y = IDX[o["id"]]["x"], IDX[o["id"]]["y"]
            hh, ww = rgb.shape[:2]
            reg = fr[y:y + hh, x:x + ww]
            al2 = al[: reg.shape[0], : reg.shape[1]] * a
            fr[y:y + hh, x:x + ww] = reg * (1 - al2) + rgb[: reg.shape[0], : reg.shape[1]] * al2
    return np.clip(fr + 0.5, 0, 255).astype(np.uint8).tobytes()


def main():
    miss = [b["pic"] for b in BEATS if not os.path.exists(f"{PICS}/{b['pic']}.png")]
    print("pictures:", len(BEATS) - len(miss), "of", len(BEATS), "| placeholders:", len(miss), flush=True)
    if ONLY:
        os.makedirs(OUTF, exist_ok=True)
        for t in ONLY:
            Image.frombytes("RGB", (W, H), frame(int(round(t * FPS)))).save(f"{OUTF}/f{t:07.2f}.png")
        return
    n = int(round(T["t_end"] * FPS))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", AUD, "-map", "0:v", "-map", "1:a",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p,"
           "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv",
           "-c:v", "libx264", "-profile:v", "high", "-preset", PRESET, "-crf", "16", "-aq-mode", "3",
           "-maxrate", "16000k", "-bufsize", "32000k", "-g", "60", "-threads", os.environ.get("X264_THREADS", "4"),
           "-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
           "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-t", f"{T['t_end']:.3f}", "-movflags", "+faststart", OUTF]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    # frames in bounded batches: imap would let the workers run ahead of x264 and pile 6 MB frames up in memory
    # (double-buffered: the next batch renders while x264 takes the current one)
    B = 90
    with Pool(int(os.environ.get("WORKERS", "3"))) as pool:
        nxt = pool.map_async(frame, range(0, min(n, B)), chunksize=10)
        for a in range(0, n, B):
            cur = nxt.get()
            if a + B < n:
                nxt = pool.map_async(frame, range(a + B, min(n, a + 2 * B)), chunksize=10)
            for fb in cur:
                enc.stdin.write(fb)
            del cur
            if a % 1800 == 0:
                print("frame", a, "/", n, flush=True)
    enc.stdin.close()
    sys.exit(enc.wait())


if __name__ == "__main__":
    main()

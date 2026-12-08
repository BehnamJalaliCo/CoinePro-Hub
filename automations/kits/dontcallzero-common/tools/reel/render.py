"""Don't Call Zero — the reel's picture render (api image: numpy + Pillow + ffmpeg).
Every frame = a box out of the shot's graded master (stills/sNN.png, 1242x2208 = x1.32 native) resized straight to
1080x1920 with Lanczos: the DP move of storyboards/ep01-reel01.md (push / pull / drift / tilt / snap / static, with its
easing and anchor), shakes on the boarded beats, light film grain, then the editor layers (overlays/*.png) with their
fades. Hard cuts only. Frames are piped as RGB to x264, converted explicitly to BT.709 limited range (the craft's
colour fix), H.264 High, CRF 16 under a VBV cap, AAC 320k 48 kHz, faststart.
Usage: python render.py <edit dir> <out.mp4> <audio.wav> [--only t1,t2,...  (QC stills as PNG instead of a film)]"""
import json
import math
import os
import subprocess
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image

E, OUTF, AUD = sys.argv[1], sys.argv[2], sys.argv[3]
ONLY = [float(x) for x in sys.argv[sys.argv.index("--only") + 1].split(",")] if "--only" in sys.argv else None
FPS = 30
W, H = 1080, 1920
T = json.load(open(f"{E}/timeline.json"))
C = T["cues"]
V = {v["id"]: v for v in T["voices"]}

# DP per shot: z0 -> z1 (1.0 = the still fills the 9:16 frame), anchor c0 -> c1 (0..1 of the still), easing
# (lin / in / out / inout), snap {at, z, c, frames}, hold_end (s), shake {px, hz} or buzz shakes, fx (flicker, haze)
DP = {
    "01": {"z": (1.0, 1.0), "shake_at": [b[0] for b in C["buzz"][:1]] + [C["buzz"][0][0] + 0.58]},
    "02": {"z": (1.0, 1.08), "c": ((0.50, 0.28), (0.50, 0.20)), "e": "in"},
    "03": {"z": (1.0, 1.0)},
    "04": {"z": (1.0, 1.06), "c": ((0.62, 0.50), (0.62, 0.52)), "e": "inout"},      # [rack fallback: push on the phone]
    "05": {"z": (1.12, 1.0), "c": ((0.56, 0.30), (0.5, 0.5)), "e": "out"},
    "06": {"z": (1.0, 1.04), "c": ((0.35, 0.56), (0.62, 0.52)), "e": "lin"},
    "08": {"z": (1.0, 1.0), "snap": {"at": V["V08b"]["s0"], "z": 1.15, "c": (0.50, 0.37), "frames": 6}},
    "09": {"z": (1.0, 1.04), "c": ((0.40, 0.25), (0.60, 0.48)), "e": "in"},
    "10": {"z": (1.0, 1.05), "c": ((0.48, 0.20), (0.48, 0.18)), "e": "inout"},
    "11": {"z": (1.0, 1.0)},
    "12": {"z": (1.0, 1.10), "c": ((0.50, 0.45), (0.62, 0.24)), "e": "in"},
    "14": {"z": (1.0, 1.06), "c": ((0.55, 0.20), (0.55, 0.14)), "e": "in"},
    "15": {"z": (1.0, 1.0), "snap": {"at": C["key_click"], "z": 1.12, "c": (0.70, 0.62), "frames": 6}, "flash": C["key_click"]},
    "16": {"z": (1.0, 1.0)},
    "17": {"z": (1.06, 1.0), "c": ((0.45, 0.14), (0.5, 0.5)), "e": "out"},
    "18": {"z": (1.0, 1.07), "c": ((0.52, 0.22), (0.52, 0.16)), "e": "in"},
    "19": {"z": (1.0, 1.04), "c": ((0.56, 0.46), (0.44, 0.40)), "e": "lin"},
    "20": {"z": (1.06, 1.0), "c": ((0.50, 0.30), (0.5, 0.5)), "e": "lin", "fx": "haze"},
    "21": {"z": (1.0, 1.04), "c": ((0.40, 0.18), (0.40, 0.17)), "e": "inout"},
    "22": {"z": (1.0, 1.0)},
    "23": {"z": (1.0, 1.08), "c": ((0.58, 0.20), (0.60, 0.17)), "e": "in"},          # [rack fallback: push to his eyes]
    "24": {"z": (1.0, 1.12), "c": ((0.45, 0.50), (0.46, 0.52)), "e": "in"},
    "25": {"z": (1.0, 1.0), "snap": {"at": V["V25b"]["s0"], "z": 1.15, "c": (0.50, 0.30), "frames": 6}},
    "26": {"z": (1.0, 1.04), "c": ((0.66, 0.32), (0.68, 0.30)), "e": "lin", "fx": "flicker"},
    "27": {"z": (1.0, 1.04), "c": ((0.50, 0.14), (0.50, 0.12)), "e": "lin"},
    "28": {"z": (1.0, 1.0), "snap": {"at": V["M28"]["s0"] + 0.36, "z": 1.06, "c": (0.50, 0.22), "frames": 6},
           "shake": 3.0, "fx": "flicker"},
    "29": {"z": (1.0, 1.08), "c": ((0.55, 0.14), (0.56, 0.10)), "e": "inout"},        # [rack fallback: push on the mirror]
    "30": {"z": (1.0, 1.08), "c": ((0.50, 0.32), (0.50, 0.30)), "e": "in", "hold_end": 0.3},
}
EASE = {"lin": lambda p: p, "in": lambda p: 1 - math.cos(p * math.pi / 2), "out": lambda p: math.sin(p * math.pi / 2),
        "inout": lambda p: 0.5 - 0.5 * math.cos(p * math.pi)}
SHOTS = T["shots"]
IDX = json.load(open(f"{E}/overlays/index.json"))
OVS = [o for o in T["overlays"]] + [{"id": f"sub{i:02d}", "t0": s["t0"], "t1": s["t1"], "fin": 0.06, "fout": 0.08}
                                   for i, s in enumerate(T["subs"])]
_cache = {}


def still(sid):
    if sid not in _cache:
        _cache[sid] = Image.open(f"{E}/stills/s{sid}.png").convert("RGB")
    return _cache[sid]


def ov(oid):
    k = "ov:" + oid
    if k not in _cache:
        im = np.asarray(Image.open(f"{E}/overlays/{oid}.png").convert("RGBA")).astype(np.float32)
        _cache[k] = (im[..., :3], im[..., 3:] / 255.0)
    return _cache[k]


GRAIN = None


def grain(i):
    global GRAIN
    if GRAIN is None:
        rng = np.random.default_rng(7)
        GRAIN = [rng.normal(0, 1.4, (H // 2, W // 2)).astype(np.float32) for _ in range(12)]
    g = GRAIN[(i * 7) % 12]
    return np.repeat(np.repeat(g, 2, 0), 2, 1)[..., None]


def shot_at(t):
    for s in SHOTS:
        if s["t0"] <= t < s["t1"]:
            return s
    return SHOTS[-1]


def frame(i):
    t = (i + 0.5) / FPS
    s = shot_at(t)
    d = DP[s["id"]]
    p = (t - s["t0"]) / max(1e-6, s["dur"] - d.get("hold_end", 0.0))
    p = min(1.0, max(0.0, p))
    e = EASE[d.get("e", "lin")](p)
    z0, z1 = d["z"]
    z = z0 + (z1 - z0) * e
    c0, c1 = d.get("c", ((0.5, 0.5), (0.5, 0.5)))
    cx, cy = c0[0] + (c1[0] - c0[0]) * e, c0[1] + (c1[1] - c0[1]) * e
    if "snap" in d:
        sn = d["snap"]
        q = (t - sn["at"]) * FPS / sn["frames"]
        q = min(1.0, max(0.0, q))
        q = math.sin(q * math.pi / 2)
        z = z + (sn["z"] - z) * q
        cx, cy = cx + (sn["c"][0] - cx) * q, cy + (sn["c"][1] - cy) * q
    img = still(s["id"])
    iw, ih = img.size
    # the crop that fills 9:16 at zoom z (100 % = the whole still's 9:16 window)
    bh = min(ih, iw * H / W) / z
    bw = bh * W / H
    x0 = min(max(cx * iw - bw / 2, 0), iw - bw)
    y0 = min(max(cy * ih - bh / 2, 0), ih - bh)
    # shakes: the 2 px buzz judder (01), the handheld micro-shake (28), converted to still pixels
    sx = sy = 0.0
    k = bw / W
    for st in d.get("shake_at", []):
        if 0 <= t - st < 0.42:
            sx += 2.0 * math.sin(2 * math.pi * 31 * (t - st)); sy += 1.0 * math.cos(2 * math.pi * 23 * (t - st))
    if d.get("shake"):
        a = d["shake"]
        sx += a * (0.6 * math.sin(2 * math.pi * 1.7 * t) + 0.4 * math.sin(2 * math.pi * 4.3 * t + 1.1))
        sy += a * (0.6 * math.sin(2 * math.pi * 1.3 * t + 0.5) + 0.4 * math.sin(2 * math.pi * 3.7 * t))
    if sx or sy:
        mx_, my_ = min(x0, iw - bw - x0), min(y0, ih - bh - y0)
        if mx_ < 4 * k or my_ < 4 * k:                 # no room at 100 %: take it from a 1 % lift
            bh2 = bh / 1.012; bw2 = bh2 * W / H
            x0 += (bw - bw2) / 2; y0 += (bh - bh2) / 2; bw, bh = bw2, bh2
        x0 += sx * k; y0 += sy * k
    fr = np.asarray(img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + bw, y0 + bh))).astype(np.float32)
    fx = d.get("fx")
    if fx == "flicker":
        r = np.random.default_rng(i // 2)
        fr *= 1.0 - (0.05 if r.random() < 0.12 else 0.012 * r.random())
    if fx == "haze":   # heat haze over the asphalt (lower quarter): a soft horizontal shimmer
        y = np.arange(H)
        m = np.clip((y - 0.72 * H) / (0.10 * H), 0, 1)
        sh = 1.6 * m * np.sin(2 * np.pi * (y / 38.0 + t * 1.3))
        xs = np.arange(W)[None, :] + sh[:, None]
        x0i = np.clip(np.floor(xs).astype(int), 0, W - 1); x1i = np.clip(x0i + 1, 0, W - 1); f = (xs - np.floor(xs))[..., None]
        yy = np.repeat(y[:, None], W, 1)
        fr = fr[yy, x0i] * (1 - f) + fr[yy, x1i] * f
    if "flash" in d:
        q = (t - d["flash"]) * FPS
        if 0 <= q < 2:
            a = 0.85 if q < 1 else 0.4
            fr = fr * (1 - a) + 255 * a
    fr += grain(i)
    for o in OVS:
        if o["t0"] <= t < o["t1"]:
            a = 1.0
            if o["fin"] > 0:
                a = min(a, (t - o["t0"]) / o["fin"])
            if o["fout"] > 0:
                a = min(a, (o["t1"] - t) / o["fout"])
            a = max(0.0, min(1.0, a))
            rgb, al = ov(o["id"])
            x, y = IDX[o["id"]]["x"], IDX[o["id"]]["y"]
            hh, ww = rgb.shape[:2]
            reg = fr[y:y + hh, x:x + ww]
            al2 = al[: reg.shape[0], : reg.shape[1]] * a
            fr[y:y + hh, x:x + ww] = reg * (1 - al2) + rgb[: reg.shape[0], : reg.shape[1]] * al2
    return np.clip(fr + 0.5, 0, 255).astype(np.uint8).tobytes()


def main():
    if ONLY:
        os.makedirs(OUTF, exist_ok=True)
        for t in ONLY:
            i = int(t * FPS)
            Image.frombytes("RGB", (W, H), frame(i)).save(f"{OUTF}/f{t:06.2f}.png")
        return
    n = int(round(T["t_end"] * FPS))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", AUD, "-map", "0:v", "-map", "1:a",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p,"
           "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv",
           "-c:v", "libx264", "-profile:v", "high", "-preset", "slow", "-crf", "16", "-aq-mode", "3",
           "-maxrate", "7600k", "-bufsize", "15200k", "-g", "60", "-threads", "3",
           "-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
           "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-shortest", "-movflags", "+faststart", OUTF]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(int(os.environ.get("WORKERS", "5"))) as pool:
        for k, b in enumerate(pool.imap(frame, range(n), chunksize=6)):
            enc.stdin.write(b)
            if k % 300 == 0:
                print("frame", k, "/", n, flush=True)
    enc.stdin.close()
    sys.exit(enc.wait())


if __name__ == "__main__":
    main()

"""Reel 1 / Short 1 — the picture render (api image: numpy + Pillow + ffmpeg), on the frame-accurate timeline of
reel1_timeline.py. Every frame = ONE Lanczos resample of the beat's NATIVE picture (pics/<id>.png, 941x1672, no
intermediate master, NO grade: the colour stays exactly as the pictures are — owner 12-08) through a moving 9:16 box
= the DP move of the approved script (push / pull / drift / tilt / snap / static, easing, anchor), light film grain,
then the editor layers (subtitles, fiction note, end card) with their fades. Hard cuts only, on the 1/30 s grid.
Frames piped as RGB to x264, converted explicitly to BT.709 limited range (craft colour fix), H.264 High, CRF 16 under
a VBV cap, AAC 320k 48 kHz, faststart.
Usage: python reel1_render.py <edit dir> <pics dir> <out.mp4> <audio.wav> [--only t1,t2,... (PNG stills instead)]"""
import json
import math
import os
import subprocess
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image

E, PICS, OUTF, AUD = sys.argv[1:5]
ONLY = [float(x) for x in sys.argv[sys.argv.index("--only") + 1].split(",")] if "--only" in sys.argv else None
FPS, W, H = 30, 1080, 1920
T = json.load(open(f"{E}/timeline.json"))
V = {v["id"]: v for v in T["voices"]}
BEATS = T["beats"]
B = {b["beat"]: b for b in BEATS}
END_DUR = T["t_end"] - [o for o in T["overlays"] if o["id"] == "endcard"][0]["t0"]

# DP per beat (script «حرکت دوربین»): z = zoom start->end (1.0 = the whole picture fills 9:16), c = anchor start->end
# (0..1 of the picture), e = easing, snap = {at, z, c, frames}, creep = {at, z} (a move that starts on a word)
DP = {
    1: {"z": (1.0, 1.08), "c": ((0.50, 0.40), (0.50, 0.24)), "e": "in"},            # push to the red in his lenses
    2: {"z": (1.06, 1.0), "c": ((0.55, 0.36), (0.50, 0.50)), "e": "lin"},           # pull-out: a small man, 19 years
    3: {"z": (1.0, 1.05), "c": ((0.45, 0.35), (0.32, 0.18)), "e": "lin"},           # push to Boris's grin
    4: {"z": (1.05, 1.05), "c": ((0.62, 0.45), (0.40, 0.45)), "e": "inout"},        # drift: Zero's hand -> the screen light
    5: {"z": (1.0, 1.12), "c": ((0.50, 0.45), (0.48, 0.37)), "e": "lin"},           # push to the central node
    6: {"z": (1.0, 1.10), "c": ((0.50, 0.45), (0.60, 0.26)), "e": "out"},           # push to Gray's face under the finger
    7: {"z": (1.05, 1.05), "c": ((0.22, 0.22), (0.65, 0.26)), "e": "inout"},        # drift: the window emblem -> Gray
    8: {"z": (1.0, 1.0)},                                                            # static: quieter = scarier
    9: {"z": (1.0, 1.0), "snap": {"at": B[9]["t0"] + 0.06, "z": 1.10, "c": (0.50, 0.60), "frames": 5}},  # the delete key
    10: {"z": (1.0, 1.0), "creep": {"at": V["Z10"]["s0"] - 0.05, "z": 1.03, "c": (0.42, 0.22)}},     # still in ⏸1, creep on «دیدم»
    11: {"z": (1.0, 1.04), "c": ((0.50, 0.55), (0.50, 0.30)), "e": "inout"},        # tilt up to the chin
    12: {"z": (1.0, 1.10), "c": ((0.50, 0.35), (0.50, 0.17)), "e": "in"},           # push to the eyes
    13: {"z": (1.05, 1.0), "c": ((0.50, 0.40), (0.50, 0.50)), "e": "lin"},          # pull-out as he walks away
    14: {"z": (1.08, 1.0), "c": ((0.50, 0.25), (0.50, 0.50)), "e": "lin"},          # 19 years in one box
    15: {"z": (1.0, 1.06), "c": ((0.55, 0.35), (0.62, 0.16)), "e": "in"},           # the king arrives: slow push to his face
    16: {"z": (1.0, 1.0)},                                                           # static OTS: the lie
    17: {"z": (1.0, 1.10), "c": ((0.50, 0.50), (0.50, 0.42)), "e": "out"},          # push on the card landing
    18: {"z": (1.0, 1.0)},                                                           # static: patience as a threat
    19: {"z": (1.0, 1.05), "c": ((0.45, 0.35), (0.42, 0.20)), "e": "lin"},          # push to Eva
    20: {"z": (1.0, 1.0)},                                                           # static: the easy lie
    21: {"z": (1.0, 1.04), "c": ((0.50, 0.45), (0.48, 0.24)), "e": "out"},          # quick push: the loud cop
    22: {"z": (1.0, 1.08), "c": ((0.50, 0.30), (0.50, 0.15)), "e": "lin"},          # push to his eyes
    23: {"z": (1.0, 1.08), "c": ((0.50, 0.75), (0.40, 0.17)), "e": "in"},           # card -> narrowed eyes
    24: {"z": (1.0, 1.10), "c": ((0.55, 0.45), (0.62, 0.46)), "e": "in"},           # push on the USB stick
    25: {"z": (1.0, 1.06), "c": ((0.50, 0.50), (0.55, 0.10)), "e": "inout"},        # cards -> the eyes in the mirror
    26: {"z": (1.0, 1.12), "c": ((0.50, 0.35), (0.50, 0.24)), "e": "in", "hold_end": END_DUR},  # to the lenses, held under the card
}
EASE = {"lin": lambda p: p, "in": lambda p: 1 - math.cos(p * math.pi / 2), "out": lambda p: math.sin(p * math.pi / 2),
        "inout": lambda p: 0.5 - 0.5 * math.cos(p * math.pi)}
IDX = json.load(open(f"{E}/overlays/index.json"))
OVS = list(T["overlays"]) + [{"id": f"sub{i:02d}", "t0": s["t0"], "t1": s["t1"], "fin": 0.05, "fout": 0.06}
                             for i, s in enumerate(T["subs"])]
_cache = {}


def pic(pid):
    if pid not in _cache:
        _cache[pid] = Image.open(f"{PICS}/{pid}.png").convert("RGB")
    return _cache[pid]


def ov(oid):
    k = "ov:" + oid
    if k not in _cache:
        im = np.asarray(Image.open(f"{E}/overlays/{oid}.png").convert("RGBA")).astype(np.float32)
        _cache[k] = (im[..., :3], im[..., 3:] / 255.0)
    return _cache[k]


GRAIN = []


def grain(i):
    if not GRAIN:
        rng = np.random.default_rng(7)
        GRAIN.extend(rng.normal(0, 1.2, (H // 2, W // 2)).astype(np.float32) for _ in range(12))
    g = GRAIN[(i * 7) % 12]
    return np.repeat(np.repeat(g, 2, 0), 2, 1)[..., None]


def beat_at(t):
    for b in BEATS:
        if b["t0"] <= t < b["t1"]:
            return b
    return BEATS[-1]


def frame(i):
    t = i / FPS  # a frame shows the instant it starts at: the cut frame is the first frame of the new beat
    b = beat_at(t + 1e-6)
    d = DP[b["beat"]]
    p = min(1.0, max(0.0, (t - b["t0"]) / max(1e-6, b["dur"] - d.get("hold_end", 0.0))))
    e = EASE[d.get("e", "lin")](p)
    z0, z1 = d["z"]
    z = z0 + (z1 - z0) * e
    c0, c1 = d.get("c", ((0.5, 0.5), (0.5, 0.5)))
    cx, cy = c0[0] + (c1[0] - c0[0]) * e, c0[1] + (c1[1] - c0[1]) * e
    for key in ("snap", "creep"):
        if key in d:
            sn = d[key]
            if key == "snap":
                q = math.sin(min(1.0, max(0.0, (t - sn["at"]) * FPS / sn["frames"])) * math.pi / 2)
            else:
                q = EASE["inout"](min(1.0, max(0.0, (t - sn["at"]) / max(0.2, b["t1"] - sn["at"]))))
            z = z + (sn["z"] - z) * q
            cx, cy = cx + (sn["c"][0] - cx) * q, cy + (sn["c"][1] - cy) * q
    img = pic(b["pic"])
    iw, ih = img.size
    bh = min(ih, iw * H / W) / z
    bw = bh * W / H
    x0 = min(max(cx * iw - bw / 2, 0), iw - bw)
    y0 = min(max(cy * ih - bh / 2, 0), ih - bh)
    fr = np.asarray(img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + bw, y0 + bh))).astype(np.float32)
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
            Image.frombytes("RGB", (W, H), frame(int(round(t * FPS)))).save(f"{OUTF}/f{t:06.2f}.png")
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
           "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-t", f"{T['t_end']:.3f}", "-movflags", "+faststart", OUTF]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(int(os.environ.get("WORKERS", "4"))) as pool:
        for k, fb in enumerate(pool.imap(frame, range(n), chunksize=6)):
            enc.stdin.write(fb)
            if k % 450 == 0:
                print("frame", k, "/", n, flush=True)
    enc.stdin.close()
    sys.exit(enc.wait())


if __name__ == "__main__":
    main()

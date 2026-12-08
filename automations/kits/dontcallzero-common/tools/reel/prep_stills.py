"""Stills for the reel render: native 941x1672 -> 1242x2208 master (x1.32, Lanczos, light unsharp), then the light
grade of STYLE_BIBLE (deep blacks, warm amber, a soft S-curve, a gentle vignette) + per-shot fixes from PICS_LOG.
The renderer then takes a box out of the master per frame and resizes it to 1080x1920 (Lanczos): at 100 % that is a
x1.15 downscale of the master, at the 115 % moves a 1:1 read, so no frame is ever upscaled twice beyond x1.32 native.
Runs in the api image (numpy + Pillow). Usage: python prep_stills.py <pics dir> <out dir>"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

MW, MH = 1242, 2208
# per-shot grade fixes (PICS_LOG.md notes): temp = R/B balance (-1 cool .. +1 warm), sat, gain on a region
FIX = {
    "16": {"temp": -0.85, "sat": 0.80, "note": "PICS_LOG: key light warmer than the 'dead grey' screen light -> cool grade"},
    "05": {"region_gain": [0.56, 0.08, 1.0, 0.62, 0.80],
           "note": "PICS_LOG: Eva clearer than 'faint' -> the observation glass darkened (soft region, -20 %)"},
}


def curve(x, k=0.10):
    # soft S around 0.5 (keeps 0 and 1 fixed), deep blacks kept
    return np.clip(x + k * (x - 0.5) * (1 - np.abs(2 * x - 1)), 0, 1)


def grade(img, sid):
    a = np.asarray(img).astype(np.float32) / 255.0
    f = FIX.get(sid, {})
    a = curve(a, 0.12)
    lum = (0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2])[..., None]
    sat = f.get("sat", 1.04)
    a = lum + (a - lum) * sat
    t = f.get("temp", 0.0)
    if t:
        a[..., 0] *= 1 + 0.10 * t
        a[..., 2] *= 1 - 0.10 * t
        a[..., 1] *= 1 + 0.02 * t
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    if "region_gain" in f:
        x0, y0, x1, y1, g = f["region_gain"]
        cx, cy = (x0 + x1) / 2 * w, (y0 + y1) / 2 * h
        rx, ry = (x1 - x0) / 2 * w, (y1 - y0) / 2 * h
        d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
        m = np.clip(1.25 - d, 0, 1) ** 1.5
        a *= (1 - (1 - g) * m)[..., None]
    # gentle vignette (-10 % at the corners)
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / np.sqrt(2)
    a *= (1 - 0.10 * np.clip(d, 0, 1) ** 2.2)[..., None]
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    rep = {}
    for p in sorted(src.glob("s[0-9][0-9].png")):
        sid = p.stem[1:]
        im = Image.open(p).convert("RGB")
        up = im.resize((MW, MH), Image.LANCZOS)
        up = up.filter(ImageFilter.UnsharpMask(radius=1.4, percent=45, threshold=2))
        g = grade(up, sid)
        g.save(out / f"s{sid}.png", compress_level=1)
        rep[sid] = {"native": im.size, "master": g.size, "scale": round(MW / im.size[0], 4),
                    "fix": FIX.get(sid, {}).get("note", "")}
        print(sid, rep[sid], flush=True)
    json.dump(rep, open(out / "prep.json", "w"), indent=1)


if __name__ == "__main__":
    main()

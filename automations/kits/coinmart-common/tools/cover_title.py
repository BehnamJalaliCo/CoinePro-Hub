# -*- coding: utf-8 -*-
"""COINMART — sets the cover's ARABIC words on Gemini's picture (cover/COVER_SYSTEM.md step 3). Gemini draws
the ground, the giant Latin word and the owner, and leaves the lower third flat and EMPTY; this sets, in our
Arabic type (Cairo Black, real shaping), the title (1–3 lines; the key word in [brackets] goes into a rounded
TEAL chip with GOLD letters) and the pill «علّق بكلمة "WORD"» with a down arrow. It refuses Persian letters.
  PY -I COMMON/tools/cover_title.py build/cover.json
build/cover.json = {"background": "build/cover_gemini.jpg", "title": ["أكبر خطأ", "في [الرافعة]"],
                    "word": "RISK", "top": 1300, "out": "out/cover.jpg"}   # top = the first line's top (px)
The background is scaled to 1080 wide (Lanczos) and centre-cropped to 1920."""
import json
import re
import sys

from PIL import Image, ImageDraw, ImageFont

FONTS = "/home/studio/kits/fonts-ar"
GOLD, TEAL, IVORY, INK = (201, 162, 39), (14, 59, 67), (246, 241, 231), (7, 27, 31)
BAD = re.compile(r"[پچژگکیۀ۰-۹٠-٩]")


def font(px: int, weight: bytes = b"Black") -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(f"{FONTS}/Cairo[slnt,wght].ttf", px, layout_engine=ImageFont.Layout.RAQM)
    f.set_variation_by_name(weight)
    return f


def box(d: ImageDraw.ImageDraw, text: str, f: ImageFont.FreeTypeFont) -> tuple[int, int, int, int]:
    return d.textbbox((0, 0), text, font=f, direction="rtl", language="ar")


def width(d: ImageDraw.ImageDraw, s: str, px: int) -> int:
    f, pad, gap = font(px), int(px * 0.28), int(px * 0.22)
    parts = [p for p in re.split(r"(\[[^\]]+\])", s) if p.strip()]
    ws = []
    for p in parts:
        l, t, r, b = box(d, p.strip("[]").strip(), f)
        ws.append(r - l + (2 * pad if p.startswith("[") else 0))
    return sum(ws) + gap * (len(parts) - 1)


def line(d: ImageDraw.ImageDraw, s: str, top: int, px: int) -> int:
    """One RTL line centred; [..] in the teal chip. Returns the line's height."""
    parts = [p for p in re.split(r"(\[[^\]]+\])", s) if p.strip()]
    f = font(px)
    pad = int(px * 0.28)
    widths = []
    for p in parts:
        l, t, r, b = box(d, p.strip("[]").strip(), f)
        widths.append(r - l + (2 * pad if p.startswith("[") else 0))
    gap = int(px * 0.22)
    total = sum(widths) + gap * (len(parts) - 1)
    x = 540 + total / 2  # right edge: Arabic runs right to left
    asc = box(d, "أكبر", f)
    h = asc[3] - asc[1]
    for p, w in zip(parts, widths):
        word = p.strip("[]").strip()
        l, t, r, b = box(d, word, f)
        if p.startswith("["):
            d.rounded_rectangle([x - w, top - int(px * 0.12), x, top + h + int(px * 0.22)], radius=int(px * 0.24), fill=TEAL)
            d.text((x - w + pad - l, top - asc[1]), word, font=f, fill=GOLD, direction="rtl", language="ar")
        else:
            d.text((x - w - l, top - asc[1]), word, font=f, fill=INK, direction="rtl", language="ar")
        x -= w + gap
    return h + int(px * 0.42)


def main() -> None:
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    said = " ".join(spec["title"]) + " " + spec.get("word", "")
    if BAD.search(said):
        sys.exit(f"cover_title: Persian letter or digit in «{said}»: Arabic only, digits 0-9")
    im = Image.open(spec["background"]).convert("RGB")
    im = im.resize((1080, round(im.height * 1080 / im.width)), Image.LANCZOS)
    if im.height >= 1920:
        y0 = (im.height - 1920) // 2
        im = im.crop((0, y0, 1080, y0 + 1920))
    else:  # extend only the flat ground
        bg = Image.new("RGB", (1080, 1920), im.getpixel((5, im.height - 5)))
        bg.paste(im, (0, 0))
        im = bg
    d = ImageDraw.Draw(im)
    n = len(spec["title"])
    px = int(spec.get("px") or (118 if n <= 2 else 96))
    while px > 56 and max(width(d, s_, px) for s_ in spec["title"]) > 960:  # every line inside x 60-1020
        px -= 2
    h1 = box(d, "أكبر", font(px))
    block = n * ((h1[3] - h1[1]) + int(px * 0.42)) + (18 + 96 + 112 + 100 if spec.get("word") else 0)
    y = min(int(spec.get("top", 1300)), 1860 - block)  # the whole block on the cover, the arrow included
    for s in spec["title"]:
        y += line(d, s, y, px)
    if spec.get("word"):
        f, fw = font(50, b"Bold"), font(54, b"Black")
        lead = "علّق بكلمة"
        w1 = box(d, lead, f)
        w2 = d.textbbox((0, 0), f"“{spec['word']}”", font=fw)
        tw = (w1[2] - w1[0]) + 22 + (w2[2] - w2[0])
        top = y + 18
        d.rounded_rectangle([540 - tw / 2 - 44, top, 540 + tw / 2 + 44, top + 96], radius=48, fill=INK)
        xr = 540 + tw / 2
        d.text((xr - (w1[2] - w1[0]) - w1[0], top + 48 - (w1[1] + w1[3]) / 2), lead, font=f, fill=IVORY, direction="rtl", language="ar")
        d.text((540 - tw / 2 - w2[0], top + 48 - (w2[1] + w2[3]) / 2), f"“{spec['word']}”", font=fw, fill=GOLD)
        ay = top + 112  # a hand-drawn-feel arrow pointing down
        d.line([(540, ay), (548, ay + 46), (540, ay + 86)], fill=INK, width=9, joint="curve")
        d.polygon([(518, ay + 62), (562, ay + 62), (540, ay + 98)], fill=INK)
    im.save(spec.get("out", "out/cover.jpg"), quality=92, subsampling=0)
    print("wrote", spec.get("out", "out/cover.jpg"))


if __name__ == "__main__":
    main()

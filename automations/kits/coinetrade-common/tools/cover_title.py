# -*- coding: utf-8 -*-
"""COINETRADE — sets the cover's PERSIAN words on ChatGPT's picture (cover/COVER_SYSTEM.md, How 3; 12-08: pictures ONLY
by ChatGPT, never Gemini). ChatGPT draws the magenta ground, the giant Latin word and Paniz, and leaves the lower third flat and EMPTY; this
sets, in IRANYekanX Pro FaNum ExtraBlack (real shaping), the title (1–3 lines, ivory; the key word in
[brackets] goes into a rounded BLACK chip with GOLD letters) and the black pill «کامنت کن «WORD»» with a
down arrow. It refuses Arabic ي/ك and Arabic-Indic digits.
  PY -I COMMON/tools/cover_title.py build/cover.json
build/cover.json = {"background": "build/cover_art.jpg", "title": ["بزرگ‌ترین اشتباه", "با [اهرم]"],
                    "word": "ریسک", "top": 1300, "look": "magenta", "out": "out/cover.jpg"}
top = the first line's top (px); look = magenta | black | ivory (the picture's ground, COVER_SYSTEM «Six looks»).
The background is scaled to 1080 wide (Lanczos) and centre-cropped to 1920."""
import json
import re
import sys

from PIL import Image, ImageDraw, ImageFont

FONTS = "/home/studio/kits/fonts-pro"
GOLD, BLACK, IVORY, MAGENTA = (232, 195, 106), (11, 11, 15), (247, 242, 238), (216, 27, 96)
# ⟨2026-11-29⟩ the six looks (COVER_SYSTEM «Six looks»): spec "look" sets the type colours on its ground
LOOKS = {  # title, chip ground, chip letters, pill ground, pill letters, pill word, arrow
    "magenta": (IVORY, BLACK, GOLD, BLACK, IVORY, GOLD, BLACK),
    "black": (IVORY, MAGENTA, IVORY, MAGENTA, IVORY, BLACK, MAGENTA),
    "ivory": (BLACK, MAGENTA, IVORY, BLACK, IVORY, GOLD, BLACK),
}
C = dict(zip(("title", "chip", "chip_ink", "pill", "pill_ink", "pill_word", "arrow"), LOOKS["magenta"]))
BAD = re.compile(r"[يك٠-٩ة]")


GROUND = {"magenta": MAGENTA, "black": BLACK, "ivory": IVORY}


def ground_of(im: Image.Image, nominal: tuple[int, int, int]) -> tuple[int, int, int]:
    """The picture's own shade of the look's ground (the median of the pixels near the nominal colour); the model
    sometimes fills the lower third with something else, so never sample one corner."""
    small = im.resize((108, 192)).tobytes()
    px3 = [tuple(small[i:i + 3]) for i in range(0, len(small), 3)]
    near = [p for p in px3 if sum((a - b) ** 2 for a, b in zip(p, nominal)) < 70 ** 2]
    if len(near) < 200:
        return nominal
    return tuple(sorted(c[i] for c in near)[len(near) // 2] for i in range(3))  # type: ignore[return-value]


def font(px: int, weight: str = "ExtraBlack") -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(f"{FONTS}/IRANYekanXFaNum-{weight}.ttf", px, layout_engine=ImageFont.Layout.RAQM)


def box(d: ImageDraw.ImageDraw, text: str, f: ImageFont.FreeTypeFont) -> tuple[int, int, int, int]:
    return d.textbbox((0, 0), text, font=f, direction="rtl", language="fa")


def parts_of(s: str) -> list[str]:
    return [p for p in re.split(r"(\[[^\]]+\])", s) if p.strip()]


def width(d: ImageDraw.ImageDraw, s: str, px: int) -> int:
    f, pad, gap = font(px), int(px * 0.28), int(px * 0.22)
    ws = []
    for p in parts_of(s):
        l, t, r, b = box(d, p.strip("[]").strip(), f)
        ws.append(r - l + (2 * pad if p.startswith("[") else 0))
    return sum(ws) + gap * (len(ws) - 1)


def line(d: ImageDraw.ImageDraw, s: str, top: int, px: int) -> int:
    """One RTL line centred; [..] in the black chip. Returns the line's height."""
    parts = parts_of(s)
    f = font(px)
    pad, gap = int(px * 0.28), int(px * 0.22)
    widths = []
    for p in parts:
        l, t, r, b = box(d, p.strip("[]").strip(), f)
        widths.append(r - l + (2 * pad if p.startswith("[") else 0))
    total = sum(widths) + gap * (len(parts) - 1)
    x = 540 + total / 2  # right edge: Persian runs right to left
    asc = box(d, "بزرگ", f)
    h = asc[3] - asc[1]
    for p, w in zip(parts, widths):
        word = p.strip("[]").strip()
        l, t, r, b = box(d, word, f)
        if p.startswith("["):
            d.rounded_rectangle([x - w, top - int(px * 0.12), x, top + h + int(px * 0.26)], radius=int(px * 0.24), fill=C["chip"])
            d.text((x - w + pad - l, top - asc[1]), word, font=f, fill=C["chip_ink"], direction="rtl", language="fa")
        else:
            d.text((x - w - l, top - asc[1]), word, font=f, fill=C["title"], direction="rtl", language="fa")
        x -= w + gap
    return h + int(px * 0.46)


def main() -> None:
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    C.update(zip(C, LOOKS[spec.get("look", "magenta")]))
    said = " ".join(spec["title"]) + " " + spec.get("word", "")
    if BAD.search(said):
        sys.exit(f"cover_title: Arabic letter or digit in «{said}»: Persian ی/ک and digits only")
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
    h1 = box(d, "بزرگ", font(px))
    block = n * ((h1[3] - h1[1]) + int(px * 0.46)) + (18 + 96 + 112 + 100 if spec.get("word") else 0)
    y = min(int(spec.get("top", 1300)), 1860 - block)  # the whole block on the cover, the arrow included
    # ⟨2026-11-29⟩ the image model may let her body run lower than asked: under the title the picture melts into
    # the flat ground (a 220 px fade, then solid), so the ivory title never sits on her clothes
    ground = ground_of(im, GROUND[spec.get("look", "magenta")])
    fade = 220
    top0 = max(0, y - int(px * 0.3) - fade)
    over = Image.new("RGB", (1080, 1920 - top0), ground)
    mask = Image.new("L", (1080, 1920 - top0), 255)
    md = ImageDraw.Draw(mask)
    for i in range(fade):
        md.line([(0, i), (1080, i)], fill=int(255 * (i / fade) ** 1.6))
    im.paste(over, (0, top0), mask)
    d = ImageDraw.Draw(im)
    for s in spec["title"]:
        y += line(d, s, y, px)
    if spec.get("word"):
        f, fw = font(50, "Bold"), font(54, "Black")
        lead, word = "کامنت کن", f"«{spec['word']}»"
        w1, w2 = box(d, lead, f), box(d, word, fw)
        tw = (w1[2] - w1[0]) + 22 + (w2[2] - w2[0])
        top = y + 18
        d.rounded_rectangle([540 - tw / 2 - 44, top, 540 + tw / 2 + 44, top + 96], radius=48, fill=C["pill"])
        xr = 540 + tw / 2
        d.text((xr - (w1[2] - w1[0]) - w1[0], top + 48 - (w1[1] + w1[3]) / 2), lead, font=f, fill=C["pill_ink"], direction="rtl", language="fa")
        d.text((540 - tw / 2 - w2[0], top + 48 - (w2[1] + w2[3]) / 2), word, font=fw, fill=C["pill_word"], direction="rtl", language="fa")
        ay = top + 112  # a hand-drawn-feel arrow pointing down
        d.line([(540, ay), (548, ay + 46), (540, ay + 86)], fill=C["arrow"], width=9, joint="curve")
        d.polygon([(518, ay + 62), (562, ay + 62), (540, ay + 98)], fill=C["arrow"])
    im.save(spec.get("out", "out/cover.jpg"), quality=92, subsampling=0)
    print("wrote", spec.get("out", "out/cover.jpg"))


if __name__ == "__main__":
    main()

"""Editor layers of a dontcallzero reel, drawn as RGBA PNGs (api image: Pillow with raqm = real Persian shaping).
Never mixes scripts in one draw call (each Persian or English run is drawn on its own: no bidi scramble).
Usage: python overlays.py <spec.json> <out dir>  -> <out>/<id>.png + <out>/index.json {id: {x, y, w, h}}
spec = [{"id", "kind": sub|hook|fiction|title|days|casefile|endcard, ...}]"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

KIT = Path(__file__).resolve().parents[2]
INTER = str(KIT / "fonts" / "Inter[opsz,wght].ttf")
INTER_I = str(KIT / "fonts" / "Inter-Italic[opsz,wght].ttf")
FA_DIR = Path("/hub/design/fonts/pro/fanum")
YELLOW = (242, 194, 48, 255)   # Zero's accent #F2C230
RED = (196, 38, 38, 255)
W, H = 1080, 1920


def inter(size, weight=700, italic=False):
    f = ImageFont.truetype(INTER_I if italic else INTER, size, layout_engine=ImageFont.Layout.RAQM)
    f.set_variation_by_axes([min(32, max(14, size / 2)), weight])
    return f


def fa(size, weight="Black"):
    return ImageFont.truetype(str(FA_DIR / f"IRANYekanXFaNum-{weight}.ttf"), size, layout_engine=ImageFont.Layout.RAQM)


def tsize(font, text, rtl=False, stroke=0):
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    b = d.textbbox((0, 0), text, font=font, stroke_width=stroke, direction="rtl" if rtl else None,
                   language="fa" if rtl else None)
    return b


def draw_text(img, xy, text, font, fill, rtl=False, stroke=0, stroke_fill=(0, 0, 0, 255), anchor="la"):
    d = ImageDraw.Draw(img)
    d.text(xy, text, font=font, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill, anchor=anchor,
           direction="rtl" if rtl else None, language="fa" if rtl else None)


def shadow(img, radius=10, alpha=0.75, offset=(0, 4)):
    a = img.getchannel("A").filter(ImageFilter.GaussianBlur(radius)).point(lambda v: int(v * alpha))
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sh.putalpha(a)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.alpha_composite(sh, offset)
    out.alpha_composite(img)
    return out


def fit(fontf, text, maxw, size, stroke_ratio=0.0, **kw):
    while size > 20:
        f = fontf(size, **kw)
        b = tsize(f, text, stroke=int(size * stroke_ratio))
        if b[2] - b[0] <= maxw:
            return f, size
        size -= 2
    return fontf(size, **kw), size


def sub(item):
    """English subtitle: <= 2 lines, bold sans, black outline + soft shadow; V.O. in italics. Bottom of the block sits
    on y_bottom (the safe lower band, above IG's caption/UI)."""
    lines = [s.strip() for s in item["text"].split(" / ")]
    assert len(lines) <= 2 and all(len(s) <= 32 for s in lines), item
    italic = item.get("vo", False)
    size = 999
    for s in lines:
        size = min(size, fit(lambda z, **k: inter(z, 760, italic), s, 900, 58, 0.1)[1])
    f = inter(size, 760, italic)
    st = max(4, int(size * 0.11))
    lh = int(size * 1.22)
    pad = 24
    img = Image.new("RGBA", (W, lh * len(lines) + 2 * pad), (0, 0, 0, 0))
    for i, s in enumerate(lines):
        draw_text(img, (W // 2, pad + i * lh + lh // 2), s, f, (255, 255, 255, 255), stroke=st, anchor="mm")
    img = shadow(img, 8, 0.6, (0, 3))
    yb = item.get("y_bottom", 1450)
    return img, 0, yb - img.height + pad


def hook(item):
    """The hook on top (y 150-330): Persian line (yellow) over the English line (white caps), soft dark band."""
    img = Image.new("RGBA", (W, 240), (0, 0, 0, 0))
    ffa, _ = fit(lambda z, **k: fa(z, "Black"), item["fa"], 900, 70)
    fen, _ = fit(lambda z, **k: inter(z, 900), item["en"], 900, 56)
    draw_text(img, (W // 2, 72), item["fa"], ffa, YELLOW, rtl=True, stroke=5, anchor="mm")
    draw_text(img, (W // 2, 172), item["en"], fen, (255, 255, 255, 255), stroke=5, anchor="mm")
    img = shadow(img, 12, 0.7, (0, 4))
    return img, 0, 140


def fiction(item):
    """Small corner tag on shot 1: «داستانی است · A work of fiction» (fa read first, from the right)."""
    ffa, fen = fa(33, "Bold"), inter(30, 600)
    bf, be = tsize(ffa, item["fa"], rtl=True), tsize(fen, item["en"])
    dot = "·"
    bd = tsize(fen, dot)
    wfa, wen, wd = bf[2] - bf[0], be[2] - be[0], bd[2] - bd[0]
    pw, ph = 22 + wen + 14 + wd + 14 + wfa + 22, 58
    img = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle((0, 0, pw - 1, ph - 1), 29, fill=(0, 0, 0, 150))
    x = 22
    draw_text(img, (x, ph // 2), item["en"], fen, (235, 235, 235, 255), anchor="lm")
    x += wen + 14
    draw_text(img, (x, ph // 2), dot, fen, YELLOW, anchor="lm")
    x += wd + 14
    draw_text(img, (x + wfa, ph // 2 + 2), item["fa"], ffa, (235, 235, 235, 255), rtl=True, anchor="rm")
    return img, 60, 84


def title(item):
    """«DON'T CALL ZERO» over the dawn sky: white DON'T CALL + signal-yellow ZERO, big tracking-tight caps."""
    a, b = "DON'T CALL ", "ZERO"
    size = 118
    while True:   # inside the IG safe width (x 60-1020, with margin)
        f = inter(size, 900)
        wa, wb = tsize(f, a)[2], tsize(f, b)[2]
        if wa + wb <= 880 or size < 60:
            break
        size -= 2
    tw = wa + wb
    img = Image.new("RGBA", (W, 260), (0, 0, 0, 0))
    x0 = (W - tw) // 2
    draw_text(img, (x0, 130), a, f, (255, 255, 255, 255), stroke=4, anchor="lm")
    draw_text(img, (x0 + wa, 130), b, f, YELLOW, stroke=4, anchor="lm")
    d = ImageDraw.Draw(img)
    d.rectangle((x0, 212, x0 + tw, 218), fill=YELLOW)
    img = shadow(img, 14, 0.8, (0, 5))
    return img, 0, item.get("y", 420)


def days(item):
    """The time card: «۱۹ روز قبل» over «19 DAYS EARLIER» (two separate runs, never one mixed line)."""
    img = Image.new("RGBA", (W, 240), (0, 0, 0, 0))
    draw_text(img, (W // 2, 70), item["fa"], fa(76, "Black"), YELLOW, rtl=True, stroke=4, anchor="mm")
    f = inter(58, 800)
    draw_text(img, (W // 2, 170), item["en"], f, (255, 255, 255, 255), stroke=4, anchor="mm")
    img = shadow(img, 12, 0.8, (0, 5))
    return img, 0, item.get("y", 430)


def wrap(font, text, maxw, rtl=False):
    import re
    text = re.sub(r"«[^»]*»|'[^']*'", lambda m: m.group(0).replace(" ", "\u00a0"), text)  # a quoted term never breaks
    words, lines, cur = text.split(" "), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        b = tsize(font, t, rtl=rtl)
        if b[2] - b[0] <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def casefile(item):
    """The RED FLAG card in the top band (y 240-640): dark panel, red flag label, fa paragraph then en paragraph."""
    pw = 960
    ffa, fen, flab = fa(38, "Bold"), inter(33, 600), inter(30, 900)
    la = wrap(ffa, item["fa"], pw - 80, rtl=True)
    le = wrap(fen, item["en"], pw - 80)
    lhf, lhe = 60, 44
    ph = 30 + 46 + 18 + len(la) * lhf + 16 + len(le) * lhe + 28
    img = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, pw - 1, ph - 1), 22, fill=(12, 12, 12, 222), outline=(196, 38, 38, 255), width=3)
    d.rectangle((0, 22, 10, ph - 22), fill=RED)
    # label row: a small flag glyph drawn (no emoji font), then RED FLAG / زنگ خطر
    d.polygon([(40, 34), (40, 72), (44, 72), (44, 54), (70, 54), (64, 44), (70, 34)], fill=RED)
    draw_text(img, (84, 53), item["label_en"], flab, (255, 255, 255, 255), anchor="lm")
    draw_text(img, (pw - 40, 55), item["label_fa"], fa(34, "Black"), (235, 80, 80, 255), rtl=True, anchor="rm")
    y = 30 + 46 + 18
    for s in la:
        draw_text(img, (pw - 40, y + lhf // 2), s, ffa, (255, 255, 255, 255), rtl=True, anchor="rm")
        y += lhf
    y += 16
    for s in le:
        draw_text(img, (40, y + lhe // 2), s, fen, (225, 225, 225, 255), anchor="lm")
        y += lhe
    img = shadow(img, 16, 0.6, (0, 6))
    assert ph <= 440, ph
    return img, (W - pw) // 2, item.get("y", 240)


def endcard(item):
    """End card (last ~4 s) inside x 70-930, y 1100-1700: the round logo, «قسمت کامل رو تو یوتیوب ببین»,
    "Watch the full episode on YouTube", «@dontcallzero». No link, no URL. A dark gradient under it."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # gradient from y 950 (0) to y 1500 (0.78) and on to the bottom
    g = Image.new("L", (1, H), 0)
    for y in range(H):
        v = 0 if y < 950 else min(0.82, (y - 950) / 550 * 0.82)
        g.putpixel((0, y), int(v * 255))
    img.putalpha(g.resize((W, H)))
    img = Image.composite(Image.new("RGBA", (W, H), (0, 0, 0, 255)), Image.new("RGBA", (W, H), (0, 0, 0, 0)), img.getchannel("A"))
    logo = Image.open(item["logo"]).convert("RGBA")
    L = 300
    logo = logo.resize((L, L), Image.LANCZOS)
    m = Image.new("L", (L * 4, L * 4), 0)
    ImageDraw.Draw(m).ellipse((0, 0, L * 4 - 1, L * 4 - 1), fill=255)
    logo.putalpha(Image.composite(logo.getchannel("A"), Image.new("L", (L, L), 0), m.resize((L, L), Image.LANCZOS)))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.alpha_composite(logo, ((W - L) // 2, 1110))
    d = ImageDraw.Draw(lay)
    ffa, _ = fit(lambda z, **k: fa(z, "Black"), item["fa"], 840, 60)
    draw_text(lay, (W // 2, 1480), item["fa"], ffa, (255, 255, 255, 255), rtl=True, stroke=3, anchor="mm")
    fen, _ = fit(lambda z, **k: inter(z, 700), item["en"], 840, 44)
    draw_text(lay, (W // 2, 1565), item["en"], fen, (235, 235, 235, 255), stroke=3, anchor="mm")
    draw_text(lay, (W // 2, 1645), item["handle"], inter(52, 900), YELLOW, stroke=3, anchor="mm")
    lay = shadow(lay, 10, 0.7, (0, 4))
    img.alpha_composite(lay)
    return img, 0, 0


KIND = {"sub": sub, "hook": hook, "fiction": fiction, "title": title, "days": days, "casefile": casefile,
        "endcard": endcard}


def main():
    spec = json.load(open(sys.argv[1]))
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    idx = {}
    for it in spec:
        img, x, y = KIND[it["kind"]](it)
        img.save(out / f"{it['id']}.png")
        idx[it["id"]] = {"x": x, "y": y, "w": img.width, "h": img.height}
    json.dump(idx, open(out / "index.json", "w"), indent=1)
    print(len(idx), "overlays")


if __name__ == "__main__":
    main()

"""Long 1 — the editor's layers for the 16:9 episode (1920x1080), drawn as RGBA PNGs (api image: Pillow + raqm).
Same house style as Reel 1 (tools/reel/overlays.py: Inter + IRANYekanX, Zero's signal yellow #F2C230, black outline +
soft shadow); every Persian and every Latin run is drawn on its own (no bidi scramble). Kinds:
 sub        English subtitle, <= 2 lines x 42 chars, bottom band (y_bottom 1028), V.O. italic
 fiction    corner note «داستانی است · A work of fiction» (cold open)
 title      DON'T CALL ZERO + «قسمت ۱ · EPISODE 1» (beat 11, on the open sky at the right)
 episode    «تلفنی که هیچ‌کس شماره‌اش را ندارد» / "The Number Nobody Has" (beat 12, left)
 casefile   the CASE FILE / «پرونده» red-flag card (beats 74, 233)
 card       a centred two-line card (episode-2 tease, the comment question, follow & subscribe)
 endscreen  bottom row: IG glyph + @dontcallzero, YT glyph + @dontcallzero (our own monochrome glyphs, only pointing
            to our own accounts); the top/centre stays free for YouTube's end-screen elements
 credit     "Created by behnamjalali" — small, light, bottom-right corner, at the very end
 watermark  small IG + YT glyphs + @dontcallzero, top-right; its opacity is set by the timeline (~65 %)
Usage: python overlays_long.py <edit dir>   (reads timeline.json, writes overlays/<id>.png + overlays/index.json)"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

KIT = Path(__file__).resolve().parents[2]
INTER = str(KIT / "fonts" / "Inter[opsz,wght].ttf")
INTER_I = str(KIT / "fonts" / "Inter-Italic[opsz,wght].ttf")
FA_DIR = Path("/hub/design/fonts/pro/fanum")
YELLOW = (242, 194, 48, 255)
RED = (196, 38, 38, 255)
WHITE = (255, 255, 255, 255)
W, H = 1920, 1080


def inter(size, weight=700, italic=False):
    f = ImageFont.truetype(INTER_I if italic else INTER, size, layout_engine=ImageFont.Layout.RAQM)
    f.set_variation_by_axes([min(32, max(14, size / 2)), weight])
    return f


def fa(size, weight="Black"):
    return ImageFont.truetype(str(FA_DIR / f"IRANYekanXFaNum-{weight}.ttf"), size, layout_engine=ImageFont.Layout.RAQM)


def tw(font, text, rtl=False, stroke=0):
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    b = d.textbbox((0, 0), text, font=font, stroke_width=stroke, direction="rtl" if rtl else None,
                   language="fa" if rtl else None)
    return b[2] - b[0]


def text(img, xy, s, font, fill, rtl=False, stroke=0, anchor="la", sfill=(0, 0, 0, 255)):
    ImageDraw.Draw(img).text(xy, s, font=font, fill=fill, stroke_width=stroke, stroke_fill=sfill, anchor=anchor,
                             direction="rtl" if rtl else None, language="fa" if rtl else None)


def shadow(img, radius=10, alpha=0.75, offset=(0, 4)):
    a = img.getchannel("A").filter(ImageFilter.GaussianBlur(radius)).point(lambda v: int(v * alpha))
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); sh.putalpha(a)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0)); out.alpha_composite(sh, offset); out.alpha_composite(img)
    return out


def fitf(mk, s, maxw, size, rtl=False):
    while size > 18 and tw(mk(size), s, rtl) > maxw:
        size -= 2
    return mk(size)


# ------------------------------------------------------------------ glyphs (our own drawing, monochrome)
def glyph_ig(sz, col):
    S = sz * 4; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); lw = max(4, S // 11)
    d.rounded_rectangle((lw // 2, lw // 2, S - lw // 2 - 1, S - lw // 2 - 1), radius=S // 4, outline=col, width=lw)
    r = S * 0.22; c = S / 2
    d.ellipse((c - r, c - r, c + r, c + r), outline=col, width=lw)
    rd = S * 0.06; cx, cy = S * 0.75, S * 0.25
    d.ellipse((cx - rd, cy - rd, cx + rd, cy + rd), fill=col)
    return im.resize((sz, sz), Image.LANCZOS)


def glyph_yt(sz, col):
    S = sz * 4; w, h = int(S * 1.42), S; im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, int(h * 0.08), w - 1, int(h * 0.92)), radius=int(h * 0.26), fill=col)
    cx, cy, a = w * 0.52, h / 2, h * 0.2
    d.polygon([(cx - a * 0.8, cy - a), (cx - a * 0.8, cy + a), (cx + a, cy)], fill=(0, 0, 0, 0))
    m = im.getchannel("A")
    tri = Image.new("L", (w, h), 0); ImageDraw.Draw(tri).polygon([(cx - a * 0.8, cy - a), (cx - a * 0.8, cy + a), (cx + a, cy)], fill=255)
    m = Image.composite(Image.new("L", (w, h), 0), m, tri); im.putalpha(m)
    return im.resize((int(sz * 1.42), sz), Image.LANCZOS)


def handle_row(size, col_glyph, col_text, gap=56):
    f = inter(int(size * 0.92), 650)
    h = "@dontcallzero"; wt = tw(f, h)
    ig, yt = glyph_ig(size, col_glyph), glyph_yt(size, col_glyph)
    width = ig.width + 14 + wt + gap + yt.width + 14 + wt
    im = Image.new("RGBA", (width + 20, size + 24), (0, 0, 0, 0))
    y = 12; x = 10
    im.alpha_composite(ig, (x, y)); x += ig.width + 14
    text(im, (x, y + size // 2), h, f, col_text, anchor="lm"); x += wt + gap
    im.alpha_composite(yt, (x, y)); x += yt.width + 14
    text(im, (x, y + size // 2), h, f, col_text, anchor="lm")
    return im


# ------------------------------------------------------------------ kinds
def sub(it):
    lines = it["text"].split(" / ")
    assert len(lines) <= 2 and all(len(s) <= 42 for s in lines), it
    f = inter(46, 760, it.get("vo", False)); st = 5; lh = 58; pad = 20
    img = Image.new("RGBA", (W, lh * len(lines) + 2 * pad), (0, 0, 0, 0))
    for i, s in enumerate(lines):
        text(img, (W // 2, pad + i * lh + lh // 2), s, f, WHITE, stroke=st, anchor="mm")
    img = shadow(img, 8, 0.6, (0, 3))
    return img, 0, it.get("y_bottom", 1028) - img.height + pad


def fiction(it):
    ffa, fen = fa(30, "Bold"), inter(27, 600)
    wfa, wen, wd = tw(ffa, it["fa"], True), tw(fen, it["en"]), tw(fen, "·")
    pw, ph = 22 + wen + 12 + wd + 12 + wfa + 22, 52
    img = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle((0, 0, pw - 1, ph - 1), 26, fill=(0, 0, 0, 150))
    x = 22; text(img, (x, ph // 2), it["en"], fen, (235, 235, 235, 255), anchor="lm"); x += wen + 12
    text(img, (x, ph // 2), "·", fen, YELLOW, anchor="lm"); x += wd + 12
    text(img, (x + wfa, ph // 2 + 2), it["fa"], ffa, (235, 235, 235, 255), rtl=True, anchor="rm")
    return img, 56, 48


def title(it):
    a, b = "DON'T CALL ", "ZERO"; size = 120
    while True:
        f = inter(size, 900); wa, wb = tw(f, a), tw(f, b)
        if wa + wb <= 860 or size < 60:
            break
        size -= 2
    tot = wa + wb; img = Image.new("RGBA", (tot + 80, 330), (0, 0, 0, 0)); x0 = 40
    text(img, (x0, 110), a, f, WHITE, stroke=4, anchor="lm"); text(img, (x0 + wa, 110), b, f, YELLOW, stroke=4, anchor="lm")
    ImageDraw.Draw(img).rectangle((x0, 190, x0 + tot, 197), fill=YELLOW)
    fen = inter(40, 800); ffa = fa(46, "Black")
    en, fat = "EPISODE 1", "قسمت ۱"
    wen, wfa, wd = tw(fen, en), tw(ffa, fat, True), tw(fen, "·")
    x = x0 + (tot - (wfa + 18 + wd + 18 + wen)) // 2
    text(img, (x + wfa, 262), fat, ffa, WHITE, rtl=True, stroke=3, anchor="rm"); x += wfa + 18
    text(img, (x, 258), "·", fen, YELLOW, stroke=3, anchor="lm"); x += wd + 18
    text(img, (x, 258), en, fen, WHITE, stroke=3, anchor="lm")
    img = shadow(img, 14, 0.8, (0, 5))
    return img, it.get("x", 1000), it.get("y", 300)


def episode(it):
    ffa = fitf(lambda z: fa(z, "Black"), it["fa"], 760, 56, True); fen = fitf(lambda z: inter(z, 800), it["en"], 760, 46)
    img = Image.new("RGBA", (820, 230), (0, 0, 0, 0))
    fs = fa(34, "Bold"); text(img, (790, 40), it["kicker_fa"], fs, YELLOW, rtl=True, stroke=3, anchor="rm")
    text(img, (790, 112), it["fa"], ffa, WHITE, rtl=True, stroke=4, anchor="rm")
    text(img, (30, 186), it["en"], fen, WHITE, stroke=4, anchor="lm")
    img = shadow(img, 12, 0.8, (0, 5))
    return img, it.get("x", 90), it.get("y", 340)


def wrapw(font, s, maxw, rtl=False):
    words, lines, cur = s.split(" "), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if tw(font, t, rtl) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def casefile(it):
    pw = 1180; ffa, fen, flab = fa(38, "Bold"), inter(34, 600), inter(30, 900)
    la, le = wrapw(ffa, it["fa"], pw - 90, True), wrapw(fen, it["en"], pw - 90)
    lhf, lhe = 58, 46
    ph = 30 + 46 + 18 + len(la) * lhf + 14 + len(le) * lhe + 28
    img = Image.new("RGBA", (pw, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, pw - 1, ph - 1), 22, fill=(12, 12, 12, 222), outline=RED, width=3)
    d.rectangle((0, 22, 10, ph - 22), fill=RED)
    d.polygon([(40, 34), (40, 72), (44, 72), (44, 54), (70, 54), (64, 44), (70, 34)], fill=RED)
    text(img, (84, 53), "CASE FILE", flab, WHITE, anchor="lm")
    text(img, (pw - 40, 55), "پرونده", fa(34, "Black"), (235, 80, 80, 255), rtl=True, anchor="rm")
    y = 30 + 46 + 18
    for s in la:
        text(img, (pw - 40, y + lhf // 2), s, ffa, WHITE, rtl=True, anchor="rm"); y += lhf
    y += 14
    for s in le:
        text(img, (40, y + lhe // 2), s, fen, (225, 225, 225, 255), anchor="lm"); y += lhe
    img = shadow(img, 16, 0.6, (0, 6))
    return img, (W - pw) // 2, it.get("y", 70)


def card(it):
    """centred: Persian line (yellow, or white) over the English line (white); a soft dark band behind"""
    ffa = fitf(lambda z: fa(z, "Black"), it["fa"], 1500, it.get("fa_size", 60), True)
    fen = fitf(lambda z: inter(z, 800), it["en"], 1500, it.get("en_size", 46))
    hh = 210 + (90 if it.get("handles") else 0)
    img = Image.new("RGBA", (W, hh), (0, 0, 0, 0))
    band = Image.new("RGBA", (W, hh), (0, 0, 0, 0)); bd = ImageDraw.Draw(band)
    for y in range(hh):
        a = int(150 * (1 - abs(y - hh / 2) / (hh / 2)) ** 0.6)
        bd.line((0, y, W, y), fill=(0, 0, 0, a))
    img.alpha_composite(band)
    text(img, (W // 2, 66), it["fa"], ffa, YELLOW if it.get("fa_yellow", True) else WHITE, rtl=True, stroke=4, anchor="mm")
    text(img, (W // 2, 150), it["en"], fen, WHITE, stroke=4, anchor="mm")
    if it.get("handles"):
        row = handle_row(40, YELLOW, WHITE)
        img.alpha_composite(row, ((W - row.width) // 2, 200))
    img = shadow(img, 10, 0.6, (0, 4))
    return img, 0, it.get("y", 110)


def endscreen(it):
    """bottom row only (y ~ 930-1010): the glyph handles; the rest of the frame stays free for YouTube's elements"""
    img = Image.new("RGBA", (W, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    for y in range(200):
        d.line((0, y, W, y), fill=(0, 0, 0, int(170 * (y / 200) ** 1.3)))
    row = handle_row(50, YELLOW, WHITE, gap=90)
    img.alpha_composite(row, ((W - row.width) // 2, 92))
    return shadow(img, 6, 0.5, (0, 3)), 0, H - 200


def credit(it):
    f = inter(24, 300); s = "Created by behnamjalali"
    img = Image.new("RGBA", (tw(f, s) + 20, 40), (0, 0, 0, 0))
    text(img, (10, 20), s, f, (236, 236, 236, 235), anchor="lm")
    img = shadow(img, 4, 0.6, (0, 2))
    return img, W - img.width - 40, H - img.height - 26


def watermark(it):
    f = inter(24, 600); s = "@dontcallzero"; g = 26
    ig, yt = glyph_ig(g, WHITE), glyph_yt(g, WHITE)
    wt = tw(f, s); img = Image.new("RGBA", (ig.width + 10 + yt.width + 12 + wt + 24, g + 16), (0, 0, 0, 0))
    x = 8; img.alpha_composite(ig, (x, 8)); x += ig.width + 10; img.alpha_composite(yt, (x, 8)); x += yt.width + 12
    text(img, (x, 8 + g // 2), s, f, WHITE, anchor="lm")
    img = shadow(img, 4, 0.7, (0, 2))
    return img, W - img.width - 44, 40


KIND = {"sub": sub, "fiction": fiction, "title": title, "episode": episode, "casefile": casefile, "card": card,
        "endscreen": endscreen, "credit": credit, "watermark": watermark}


def spec_of(E):
    T = json.load(open(E / "timeline.json"))
    sp = [{"id": "fiction", "kind": "fiction", "fa": "داستانی است", "en": "A work of fiction"},
          {"id": "title", "kind": "title"},
          {"id": "episode", "kind": "episode", "kicker_fa": "قسمت ۱", "fa": "تلفنی که هیچ‌کس شماره‌اش را ندارد",
           "en": "Episode 1 · The Number Nobody Has"},
          {"id": "case1", "kind": "casefile", "fa": "سودِ تضمینیِ بالا + عجله + «به کسی نگو» = کلاهبرداری",
           "en": "Guaranteed returns + rush + secrecy = fraud"},
          {"id": "case2", "kind": "casefile",
           "fa": "اگه کسی پول بده که حسابت رو «قرض» بگیره، تو حاملِ پولِ کثیفی — و زندان مالِ توئه.",
           "en": "Paid to “lend” your account? You’re the mule. Prison’s yours."},
          {"id": "ep2", "kind": "card", "fa": "قسمت ۲ · اولین دروغ", "en": "Episode 2 · The First Lie", "y": 120},
          {"id": "question", "kind": "card", "fa": "تو بودی به کی زنگ می‌زدی؟ الیس یا گری؟",
           "en": "Who would you call? Ellis or Gray? Tell us in the comments.", "y": 90},
          {"id": "follow", "kind": "card", "fa": "دنبال کن و سابسکرایب کن", "en": "Follow & Subscribe",
           "handles": True, "y": 90},
          {"id": "endscreen", "kind": "endscreen"}, {"id": "credit", "kind": "credit"},
          {"id": "watermark", "kind": "watermark"}]
    for s in T["subs"]:
        sp.append({"id": "sub_" + s["id"], "kind": "sub", "text": s["text"], "vo": s["vo"]})
    return sp


def main():
    E = Path(sys.argv[1]); out = E / "overlays"; out.mkdir(parents=True, exist_ok=True)
    idx = {}
    for it in spec_of(E):
        img, x, y = KIND[it["kind"]](it)
        img.save(out / f"{it['id']}.png")
        idx[it["id"]] = {"x": int(x), "y": int(y), "w": img.width, "h": img.height}
    json.dump(idx, open(out / "index.json", "w"), indent=1)
    print(len(idx), "overlays")


if __name__ == "__main__":
    main()

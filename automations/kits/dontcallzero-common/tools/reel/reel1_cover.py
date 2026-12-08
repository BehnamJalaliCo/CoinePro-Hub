"""Reel 1 cover (1080x1920 JPG): Zero's strongest frame = N1 (the morning he finds it: red dots in his lenses), the
picture's own colour untouched; a dark lower gradient for the words; every word and the face inside the IG profile
grid's centre 3:4 (y 240-1680), readable at 160 px. Series title «DON'T CALL ZERO» (white + signal-yellow ZERO), the
stake in a red bar, fa + en. Our own type (Inter + IRANYekanX); no banned title/cover word (STYLE_BIBLE).
api image. Usage: python reel1_cover.py <pics dir> <out.jpg>"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from overlays import RED, YELLOW, draw_text, fa, inter, shadow, tsize  # noqa: E402

W, H = 1080, 1920
src = Image.open(f"{sys.argv[1]}/N1.png").convert("RGB")
iw, ih = src.size
z = 1.06
bh = ih / z; bw = bh * W / H
x0 = (iw - bw) / 2; y0 = 0.02 * ih
img = src.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + bw, y0 + bh)).convert("RGBA")
g = np.clip((np.arange(H) - 980) / 560, 0, 1) * 0.88
a = Image.fromarray((np.repeat(g[:, None], W, 1) * 255).astype(np.uint8))
img = Image.composite(Image.new("RGBA", (W, H), (0, 0, 0, 255)), img, a)
lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
A, B = "DON'T CALL ", "ZERO"
size = 128
while True:
    f = inter(size, 900); wa, wb = tsize(f, A)[2], tsize(f, B)[2]
    if wa + wb <= 900:
        break
    size -= 2
x = (W - wa - wb) // 2
draw_text(lay, (x, 1215), A, f, (255, 255, 255, 255), stroke=4, anchor="lm")
draw_text(lay, (x + wa, 1215), B, f, YELLOW, stroke=4, anchor="lm")
ImageDraw.Draw(lay).rectangle((x, 1300, x + wa + wb, 1306), fill=YELLOW)
hook = "HIS BANK. DIRTY MONEY. WHO DOES HE CALL?"
fh = inter(40, 900)
hw = tsize(fh, hook)[2]
ImageDraw.Draw(lay).rectangle(((W - hw) // 2 - 26, 1352, (W + hw) // 2 + 26, 1422), fill=RED)
draw_text(lay, (W // 2, 1388), hook, fh, (255, 255, 255, 255), anchor="mm")
draw_text(lay, (W // 2, 1490), "بانکِ خودش. پولِ کثیف. به کی زنگ بزنه؟", fa(50, "Black"), YELLOW, rtl=True, stroke=3, anchor="mm")
draw_text(lay, (W // 2, 1575), "EPISODE 1", inter(34, 700), (230, 230, 230, 255), anchor="mm")
draw_text(lay, (W // 2, 1628), "قسمت اول", fa(36, "Bold"), (230, 230, 230, 255), rtl=True, anchor="mm")
lay = shadow(lay, 10, 0.7, (0, 4))
img.alpha_composite(lay)
img.convert("RGB").save(sys.argv[2], quality=92, subsampling=0)
print("cover", sys.argv[2])

"""The reel cover (1080x1920 JPG): Zero's face in the interview room (shot 03, board sign-off: «cover = Zero's face in
the interview room, no cuffs close-up»), lifted so the cuffs leave the frame; every word inside the IG profile grid's
centre 3:4 (y 240-1680), readable at 160 px. Our own type (Inter + IRANYekanX), no Breaking Bad look (no element
blocks, no green smoke, no periodic-table font). api image. Usage: python cover.py <stills dir> <out.jpg>"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from overlays import RED, YELLOW, draw_text, fa, inter, shadow, tsize  # noqa: E402

W, H = 1080, 1920
src = Image.open(f"{sys.argv[1]}/s03.png").convert("RGB")
iw, ih = src.size
z = 1.22
bh = ih / z; bw = bh * W / H
x0 = (iw - bw) / 2; y0 = 0.0
img = src.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + bw, y0 + bh)).convert("RGBA")
# a dark lower gradient for the words (from y 1000)
g = np.maximum(np.clip((np.arange(H) - 1000) / 520, 0, 1) * 0.86, np.clip((np.arange(H) - 1440) / 220, 0, 1) * 0.97)  # the cuffs fall into black
a = Image.fromarray((np.repeat(g[:, None], W, 1) * 255).astype(np.uint8))
img = Image.composite(Image.new("RGBA", (W, H), (0, 0, 0, 255)), img, a)
lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
draw_text(lay, (W // 2, 1150), "اون تلفن رو جواب نده", fa(70, "Black"), YELLOW, rtl=True, stroke=4, anchor="mm")
A, B = "DON'T CALL ", "ZERO"
size = 124
while True:
    f = inter(size, 900); wa, wb = tsize(f, A)[2], tsize(f, B)[2]
    if wa + wb <= 900:
        break
    size -= 2
x = (W - wa - wb) // 2
draw_text(lay, (x, 1290), A, f, (255, 255, 255, 255), stroke=4, anchor="lm")
draw_text(lay, (x + wa, 1290), B, f, YELLOW, stroke=4, anchor="lm")
hook = "DON'T ANSWER THAT PHONE."
fh = inter(46, 900)
hw = tsize(fh, hook)[2]
d = ImageDraw.Draw(lay)
d.rectangle(((W - hw) // 2 - 28, 1392, (W + hw) // 2 + 28, 1466), fill=RED)
draw_text(lay, (W // 2, 1430), hook, fh, (255, 255, 255, 255), anchor="mm")
draw_text(lay, (W // 2, 1530), "EPISODE 1", inter(36, 700), (230, 230, 230, 255), anchor="mm")
draw_text(lay, (W // 2, 1590), "قسمت اول", fa(38, "Bold"), (230, 230, 230, 255), rtl=True, anchor="mm")
lay = shadow(lay, 10, 0.7, (0, 4))
img.alpha_composite(lay)
img.convert("RGB").save(sys.argv[2], quality=92, subsampling=0)
print("cover", sys.argv[2])

"""An episode's REEL / SHORT cover (1080x1920 JPG) in the Episode 1 reel cover's design (owner 2026-12-18: «با کاور
مخصوصش که عین کاور ریلز قسمت یک باشه»): reel1_cover.py's layout, type, colours and sizes, only the picture, the
hook and the episode number change.

- the picture: one approved still of the episode (pics/<shot>.png, 16:9 or 9:16), cut to 9:16 around --x
  (the face's centre, a fraction of the width), its own colour untouched; the dark lower gradient for the words;
- «DON'T CALL ZERO» (white + signal-yellow ZERO) over a yellow rule, the English hook in the red bar, the Persian
  hook in yellow, then «EPISODE n» and «قسمت …»; every word and the face inside the IG grid's centre 3:4.
api image (Pillow with raqm), with the hub's fonts at /hub/design/fonts:

    python episode_cover.py PIC OUT.jpg --x 0.33 --en "…" --fa "…" --episode 2 --episode-fa "قسمت دوم"
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from overlays import RED, YELLOW, draw_text, fa, inter, shadow, tsize  # noqa: E402

W, H = 1080, 1920


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("pic")
    ap.add_argument("out")
    ap.add_argument("--x", type=float, default=0.5)
    ap.add_argument("--top", type=float, default=0.0)
    ap.add_argument("--zoom", type=float, default=1.0)
    ap.add_argument("--en", required=True)
    ap.add_argument("--fa", required=True)
    ap.add_argument("--episode", required=True)
    ap.add_argument("--episode-fa", required=True)
    a = ap.parse_args()

    src = Image.open(a.pic).convert("RGB")
    iw, ih = src.size
    bh = ih / a.zoom
    bw = bh * W / H
    if bw > iw:
        bw = iw
        bh = bw * H / W
    x0 = min(max(a.x * iw - bw / 2, 0), iw - bw)
    y0 = min(max(a.top * ih, 0), ih - bh)
    img = src.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + bw, y0 + bh)).convert("RGBA")
    # from here on reel1_cover.py, word for word: the gradient, the title, the rule, the bar, the hooks, the number
    g = np.clip((np.arange(H) - 980) / 560, 0, 1) * 0.88
    alpha = Image.fromarray((np.repeat(g[:, None], W, 1) * 255).astype(np.uint8))
    img = Image.composite(Image.new("RGBA", (W, H), (0, 0, 0, 255)), img, alpha)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    A, B = "DON'T CALL ", "ZERO"
    size = 128
    while True:
        f = inter(size, 900)
        wa, wb = tsize(f, A)[2], tsize(f, B)[2]
        if wa + wb <= 900:
            break
        size -= 2
    x = (W - wa - wb) // 2
    draw_text(lay, (x, 1215), A, f, (255, 255, 255, 255), stroke=4, anchor="lm")
    draw_text(lay, (x + wa, 1215), B, f, YELLOW, stroke=4, anchor="lm")
    ImageDraw.Draw(lay).rectangle((x, 1300, x + wa + wb, 1306), fill=YELLOW)
    hs = 40
    while True:  # a longer hook steps down a little to stay inside the grid's 3:4
        fh = inter(hs, 900)
        hw = tsize(fh, a.en)[2]
        if hw <= 960 or hs <= 30:
            break
        hs -= 1
    ImageDraw.Draw(lay).rectangle(((W - hw) // 2 - 26, 1352, (W + hw) // 2 + 26, 1422), fill=RED)
    draw_text(lay, (W // 2, 1388), a.en, fh, (255, 255, 255, 255), anchor="mm")
    fs = 50
    while tsize(fa(fs, "Black"), a.fa, rtl=True, stroke=3)[2] > 960 and fs > 38:
        fs -= 1
    draw_text(lay, (W // 2, 1490), a.fa, fa(fs, "Black"), YELLOW, rtl=True, stroke=3, anchor="mm")
    draw_text(lay, (W // 2, 1575), f"EPISODE {a.episode}", inter(34, 700), (230, 230, 230, 255), anchor="mm")
    draw_text(lay, (W // 2, 1628), a.episode_fa, fa(36, "Bold"), (230, 230, 230, 255), rtl=True, anchor="mm")
    lay = shadow(lay, 10, 0.7, (0, 4))
    img.alpha_composite(lay)
    img.convert("RGB").save(a.out, quality=92, subsampling=0)
    print("cover", a.out)


if __name__ == "__main__":
    main()

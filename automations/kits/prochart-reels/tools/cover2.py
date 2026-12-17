# -*- coding: utf-8 -*-
"""Set the ProChart template and type around the original ChatGPT Chat centre artwork.
usage: cover2.py <out_png> <layout A|B> <series> <title1> <title2> <subtitle> --element in/CR-...png
"""
import base64
import html
from io import BytesIO
import os
import re
import sys
from pathlib import Path
from PIL import Image, ImageOps
from playwright.sync_api import sync_playwright

KIT = "/home/studio/kits/prochart-reels"
CHROME = KIT + "/ms-playwright/chromium-1243/chrome-linux64/chrome"
K, M = "#000000", "#D4A64A"


def day_element(path, w, h):
    """Fit the supplied image to the page's palette. Never synthesize a replacement."""
    source = Path(path)
    if (source.is_symlink() or source.resolve().parent != Path("in").resolve()
            or not re.fullmatch(r"CR-\d+(?:[-_].+)?\.(?:png|jpe?g|webp)", source.name, re.I)
            or not source.is_file()):
        sys.exit("WAIT: use the original ChatGPT Chat result from this work's in/ folder.")
    with Image.open(source) as image:
        if image.format not in {"JPEG", "PNG", "WEBP"} or image.width < w or image.height < h:
            sys.exit("WAIT: require full-resolution ChatGPT Chat artwork.")
        # Preserve details as mustard coverage against black, including transparent edges.
        rgba = ImageOps.exif_transpose(image).convert("RGBA")
        gray = Image.new("L", rgba.size)
        gray.paste(rgba.convert("L"), mask=rgba.getchannel("A"))
        if gray.getextrema()[1] - gray.getextrema()[0] < 16:
            sys.exit("WAIT: artwork has no usable contrast. Check the original call.")
        gray.thumbnail((w, h), Image.Resampling.LANCZOS)
        ink = ImageOps.colorize(ImageOps.autocontrast(gray, cutoff=0.25), black=K, white=M)
    data = BytesIO()
    ink.save(data, format="PNG")
    encoded = base64.b64encode(data.getvalue()).decode("ascii")
    return f'<img width="{w}" height="{h}" style="object-fit:contain" src="data:image/png;base64,{encoded}">'


args = sys.argv[1:]
if len(args) != 8 or args[6] != "--element":
    sys.exit(__doc__)
out_png, layout, series, t1, t2, sub, _, element = args
out_png = os.path.abspath(out_png)
e = html.escape

def local_asset(name, media):
    return "data:" + media + ";base64," + base64.b64encode((Path(KIT) / name).read_bytes()).decode("ascii")


fb = local_asset("fontpack_raw/IRANYekanXFaNum-Bold.ttf", "font/ttf")
fr = local_asset("fontpack_raw/IRANYekanXFaNum-Regular.ttf", "font/ttf")
mark_m = local_asset("coverkit/logo/prochart-mark-gold.png", "image/png")
base = f"""@font-face {{ font-family:YX; src:url('{fb}'); font-weight:700; }}
@font-face {{ font-family:YX; src:url('{fr}'); font-weight:400; }}
html,body {{ margin:0; width:1080px; height:1920px; overflow:hidden; background:{K}; font-family:YX; }}
.a {{ position:absolute; }} .c {{ left:0; width:100%; text-align:center; }}
.brand {{ position:absolute; left:50%; transform:translateX(-50%); display:flex; align-items:center; gap:18px;
  font-size:46px; font-weight:700; color:{M}; white-space:nowrap; }} .brand img {{ height:70px; }}"""
if layout == "A":   # mustard header block with black type, mustard chart on black
    css = base + f"""
.block {{ position:absolute; top:300px; left:70px; width:940px; height:520px; background:{M};
  clip-path:polygon(0 0,100% 0,100% 86%,0 100%); }}
.ser {{ position:absolute; top:340px; right:110px; font-size:38px; font-weight:700; color:{K}; border:4px solid {K}; border-radius:999px; padding:2px 26px 8px; }}
.t1 {{ top:415px; font-size:190px; font-weight:700; color:{K}; line-height:1.1; }}
.t2 {{ top:630px; font-size:96px; font-weight:700; color:{K}; }}
.chart {{ top:900px; left:90px; }}
.sub {{ top:1430px; font-size:52px; font-weight:400; color:{M}; }}"""
    body = f"""<div class="block"></div><div class="ser">{e(series)}</div>
<div class="a c t1">{e(t1)}</div><div class="a c t2">{e(t2)}</div>
<div class="a chart">{day_element(element, 900, 480)}</div>
<div class="a c sub">{e(sub)}</div><div class="brand" style="top:1530px"><img src="{mark_m}"><span>پرو چارت</span></div>"""
else:               # B: black canvas, mustard frame, huge outlined + solid type, chart inside the frame
    css = base + f"""
.frame {{ position:absolute; top:300px; left:70px; width:940px; height:1320px; border:6px solid {M}; border-radius:36px; }}
.ser {{ position:absolute; top:268px; left:50%; transform:translateX(-50%); background:{K}; color:{M}; font-size:40px; font-weight:700; padding:0 30px; }}
.t1 {{ top:360px; font-size:200px; font-weight:700; color:{K}; -webkit-text-stroke:5px {M}; line-height:1.1; }}
.t2 {{ top:590px; font-size:100px; font-weight:700; color:{M}; }}
.chart {{ top:800px; left:110px; }}
.bar {{ position:absolute; top:1330px; left:70px; width:940px; height:150px; background:{M}; }}
.sub {{ top:1352px; font-size:52px; font-weight:700; color:{K}; }}"""
    body = f"""<div class="frame"></div><div class="ser">{e(series)}</div>
<div class="a c t1">{e(t1)}</div><div class="a c t2">{e(t2)}</div>
<div class="a chart">{day_element(element, 860, 480)}</div>
<div class="bar"></div><div class="a c sub">{e(sub)}</div>
<div class="brand" style="top:1515px"><img src="{mark_m}"><span>پرو چارت</span></div>"""
doc = f'<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8"><style>{css}</style></head><body>{body}</body></html>'

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--allow-file-access-from-files"])
    pg = b.new_page(viewport={"width": 1080, "height": 1920})
    pg.set_content(doc)
    pg.evaluate("async () => {await document.fonts.ready; await Promise.all([...document.images].map(im => im.decode()))}")
    pg.screenshot(path=out_png)
    b.close()
print("cover", out_png)

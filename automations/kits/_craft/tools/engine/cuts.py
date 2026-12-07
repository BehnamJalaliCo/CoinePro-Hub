#!/usr/bin/env python3
"""A long episode -> its 9:16 CUTS (owner 2026-12-04): ONE reel/Short (the owner posts it as the Instagram reel; the
hub puts the same file on YouTube Shorts) + THREE promo Shorts that send viewers to the episode. Run in build/ after
the full render (tools/build.py step `cuts`), with the render venv:  $PY -I cuts.py [--only reel] [--covers]

⟨2026-12-05⟩ TRUE VERTICAL (the owner: an early long's reel, promos and covers were the 16:9 film letterboxed on a blurred
copy of itself, 60 % of the phone screen blur, the picture small, the cards unreadable, the hook meaningless; «not fit
for Instagram or Shorts»). A cut is NEVER a letterboxed 16:9 frame, never blur bars:
  - every shot of a cut is its own 9:16 PORTRAIT redraw, pics/vNNN.png (pics.py vplan + `pics.py prompt vNNN`: the
    same moment and sheets, recomposed for a phone), full-bleed 1080x1920 with a slow push-in; only where a redraw is
    impossible, and only after you LOOKED that the subject fills a 9:16 window of the 16:9 picture and stays sharp,
    the cut may name that shot in `crop` ({"NNN": x-centre 0..1}): a tight 9:16 crop of the still with a slow pan;
  - captions: the film's own word timing (caption_chunks), big (Estedad Black 74 px, the spoken word yellow), centred
    in the phone's safe area (x 70-930, clear of the right-side buttons; their box 1230-1450, clear of the bottom
    20 % where the app's title and buttons sit);
  - the top: the small series label (direction.json `brand.label`) + `hook` (a line that means something on its own, ≤ 6 words), or none
    (`hook` "-");
  - a decision (and the vote) inside a cut: a 9:16 card, full width, the two choices stacked, large;
  - the end card (last 1.8 s): full screen, «FULL STORY» / «ON YOUTUBE · <brand.handle>», huge
    (`brand.end_line` / `brand.handle`; no handle: no red bar);
  - each cut's cover: its own vertical picture pics/cover_<name>.png (`cover_picture`), full-bleed, the small label,
    `cover_title` (2-4 words that mean something alone) and the red bar `cover_hook` (one line from the caption's
    hook), every word and the face inside the Instagram grid's centre 3:4 (y 240-1680).
direction.json `cuts` (the EDITOR + GROWTH/PACKAGING write it; ENGINE_README «Cuts»):
  [{"name": "reel", "from": 1, "to": 16, "hook": "YOUR BOSS IS A FRAUD", "title": "…", "caption": "…",
    "cover_picture": "TOWER OFFICE: close-up of YOU, shocked, …", "cover_title": "THE 4% LIE",
    "cover_hook": "Your mom just put her house in.", "crop": {}}, … promo1, promo2, promo3]
  reel 55-90 s (a story arc that stands alone and ends on the episode's open question); each promo 20-50 s (one
  scene that ends on a cliffhanger: the answer is in the episode). `title` ≤ 90 characters (YouTube; « #Shorts» is
  added), `caption` = the Short's description / the reel's caption.

What it makes in ../cuts/ (the work folder's cuts/, never out/: out/ is the long's package):
  <name>.mp4  1080x1920 H.264 High CRF 17 30 fps BT.709, AAC 192k 48 kHz.
  <name>_cover.jpg  1080x1920 JPEG ≤ 2 MB (every Short's custom thumbnail; the reel's is the Instagram cover).
  cuts.json   every cut: file, cover, title, hook, caption, range, duration, LUFS, true peak, the gates' results.
  ../build/qc/cuts_sheet.jpg  8 frames of every cut; ../build/qc/cuts_covers.jpg every cover whole, its 3:4 grid crop
  and at 160 px: THE VERTICAL LOOK (ENGINE_README «Cuts», SIGN-OFF VERTICAL) before the cuts are delivered.
THE GATES (a failed gate = no cut file; fix and run again): every shot has its portrait (or a named crop); the cover
has its vertical picture, a 2-4 word title and a one-line hook that fit the 3:4 zone; the audio is the FINAL mix's
(it passed build_audio's crackle gates) cut at a line edge with raised-cosine fades, then: no noise burst at any line
end (voice_clean.scan_mix), no hard cut (voice_clean.hard_cuts), no silence over 0.6 s, -14 ±0.5 LUFS, true peak
≤ -1 dBTP; the video 1080x1920 h264 at the audio's length; the range inside the film; a cover ≤ 2 MB.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
# the on-screen brand: direction.json `brand` {"label", "handle", "end_line"} (main() fills it; neutral defaults)
BRAND = {"label": "", "handle": "", "end_line": "ON YOUTUBE"}
import build_audio as BA  # noqa: E402
import engine as EN  # noqa: E402
import voice_clean as VC  # noqa: E402

W, H, FPS, SR = 1080, 1920, 30, 48000
OUT = ROOT.parent / "cuts"
PICS = ROOT / "pics"
FONTS = os.environ.get("CRAFT_FONTS", "/home/studio/kits")  # (shared font kits: fonts-pro, fonts-bj, fonts-en)
ANTON = f"{FONTS}/fonts-pro/Anton-Regular.ttf"
BEBAS = f"{FONTS}/fonts-pro/BebasNeue-Regular.ttf"
CAPTION = f"{FONTS}/fonts-bj/Estedad-Black.ttf"
INTER = f"{FONTS}/fonts-en/Inter.ttf"
YELLOW, RED, INK, WHITE = (255, 196, 0), (224, 38, 43), (10, 12, 16), (255, 255, 255)
END_S = 1.8
LIMITS = {"reel": (55.0, 90.0), "promo": (20.0, 50.0)}
# the phone's safe area (YouTube Shorts / Instagram Reels): the right-side buttons, the bottom 20 % (title, caption,
# music), the top bar; and the Instagram profile grid's centre 3:4 crop of a reel cover
SAFE_X = (70, 930)
CAP_BOX = (1230, 1450)
UI_BOTTOM = int(H * 0.80)
GRID = (240, 1680)
PUSH = 0.06  # a shot's slow push-in (its picture grows by this much over its time on screen)
MIN_TALL = 1.6  # a portrait's height / width at least (9:16 = 1.78; ChatGPT's portrait 941x1672 = 1.78)
TP_MAX, LUFS_T, LUFS_TOL, SILENCE_MAX = -1.0, -14.0, 0.5, 0.6


def kind_of(name: str) -> str:
    return "reel" if name == "reel" else "promo"




def cut_audio(a: float, b: float, kind: str, dest: Path) -> dict:
    """The final mix a..b (+ the end card's ring), faded, at -14 LUFS / TP ≤ -1; the gates' numbers."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i",
                          str(ROOT / "build" / "mix.wav"), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()
    dur = len(x) / SR
    fi, fo = int(0.03 * SR), int(0.5 * SR)
    x[:fi] *= (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, fi)))[:, None].astype(np.float32)
    x[-fo:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fo)))[:, None].astype(np.float32)
    BA.add_mono(x, max(0.0, dur - END_S + 0.1), BA.synth_rotary_ring(short=True), gain=0.35, pan=0.0)
    tmp = dest.with_suffix(".raw.wav")
    BA.write_wav(tmp, x)
    m0 = BA.measure_ffmpeg(tmp)
    gain = 10 ** ((LUFS_T + 0.1 - m0["lufs_i"]) / 20)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-af",
                    f"volume={gain:.6f},aresample=192000,alimiter=limit=0.76:attack=1.5:release=50:level=false,"
                    "aresample=48000", "-c:a", "pcm_s16le", str(dest)], check=True)
    tmp.unlink()
    m1 = BA.measure_ffmpeg(dest)
    return {"duration": round(dur, 3), "lufs": round(m1["lufs_i"], 2), "tp": round(m1["true_peak_dbtp"], 2)}


def silences(wav: Path, upto: float) -> list[float]:
    pcm = VC.load_pcm(wav)
    f = VC.frames(pcm)
    quiet = f["rms"] < VC.SIL_DB
    runs, start = [], None
    for i, q in enumerate(quiet):
        t = i * VC.FR
        if q and start is None:
            start = t
        if (not q or t >= upto) and start is not None:
            if t - start > SILENCE_MAX:
                runs.append(round(start, 2))
            start = None
        if t >= upto:
            break
    return runs


def gates(wav: Path, shots: list[dict], audio: dict, kind: str) -> list[str]:
    bad = []
    lo, hi = LIMITS[kind]
    if not lo <= audio["duration"] <= hi:
        bad.append(f"{audio['duration']:.1f} s, not {lo:g}-{hi:g} s")
    hits = VC.scan_mix(wav, [s for s in shots if s["voice_end"] < audio["duration"] - 0.05])
    if hits:
        bad.append(f"noise burst at line ends {hits[:4]} (CRACKLE gate)")
    pcm = VC.load_pcm(wav)
    cuts = [t for t in VC.hard_cuts(pcm) if t < audio["duration"] - 0.6]
    if cuts:
        bad.append(f"hard cuts at {cuts[:6]} s")
    sil = silences(wav, audio["duration"] - 0.6)
    if sil:
        bad.append(f"silence over {SILENCE_MAX} s at {sil[:4]} s")
    if abs(audio["lufs"] - LUFS_T) > LUFS_TOL or audio["tp"] > TP_MAX:
        bad.append(f"{audio['lufs']} LUFS / TP {audio['tp']} dBTP (want -14 ±0.5, ≤ -1)")
    return bad


def probe(path: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,codec_name,width,"
                        "height", "-of", "json", str(path)], capture_output=True, text=True)
    return json.loads(r.stdout or "{}")


@lru_cache(maxsize=64)
def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(path, size)
    if path == INTER:  # (the variable font: its ExtraBold instance)
        try:
            f.set_variation_by_name("ExtraBold")
        except (OSError, ValueError):
            pass
    return f


def wrap(draw: ImageDraw.ImageDraw, text: str, f: ImageFont.FreeTypeFont, width: int) -> list[str]:
    lines, cur = [], ""
    for w in text.split():
        t = f"{cur} {w}".strip()
        if draw.textlength(t, font=f) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    return lines + ([cur] if cur else [])


def fit(draw, text: str, path: str, size: int, width: int, max_lines: int) -> tuple[ImageFont.FreeTypeFont, list[str]]:
    while size > 30:
        f = font(path, size)
        lines = wrap(draw, text, f, width)
        if len(lines) <= max_lines and all(draw.textlength(ln, font=f) <= width for ln in lines):
            return f, lines
        size -= 4
    f = font(path, size)
    return f, wrap(draw, text, f, width)[:max_lines]


def centred(d: ImageDraw.ImageDraw, y: float, text: str, f, fill, stroke: int = 0) -> float:
    w = d.textlength(text, font=f)
    d.text(((W - w) / 2, y), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=INK)
    return w


def spaced(d: ImageDraw.ImageDraw, y: float, text: str, f, fill, gap: int) -> None:
    """A letter-spaced label, centred."""
    ws = [d.textlength(c, font=f) for c in text]
    x = (W - (sum(ws) + gap * (len(text) - 1))) / 2
    for c, w in zip(text, ws):
        d.text((x + 2, y + 3), c, font=f, fill=(0, 0, 0, 170))
        d.text((x, y), c, font=f, fill=fill)
        x += w + gap


def shade(im: Image.Image, y0: int, y1: int, a0: float, a1: float) -> None:
    """A vertical dark gradient y0..y1 from alpha a0 to a1 (0..1), onto an RGBA image."""
    h = max(1, y1 - y0)
    col = np.linspace(a0, a1, h, dtype=np.float32)[:, None] * 255
    mask = Image.fromarray(np.repeat(col, W, axis=1).astype(np.uint8), "L")
    layer = Image.new("RGBA", (W, h), (5, 7, 11, 255))
    layer.putalpha(mask)
    im.alpha_composite(layer, (0, y0))


def top_band(hook: str) -> Image.Image:
    """The top of every frame (transparent RGBA 1080x1920): the small label + the hook (or the label alone)."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shade(im, 0, 470, 0.62, 0.0)
    d = ImageDraw.Draw(im)
    if BRAND["label"]:
        spaced(d, 150, BRAND["label"], font(BEBAS, 46), WHITE, 7)
    hook = (hook or "").strip()
    if hook and hook != "-":
        f, lines = fit(d, hook.upper(), ANTON, 96, SAFE_X[1] - SAFE_X[0], 2)
        y = 214
        for ln in lines:
            centred(d, y, ln, f, YELLOW, stroke=8)
            y += int(f.size * 1.06)
    return im


def end_card(kind: str) -> Image.Image:
    """The last END_S: full screen, huge (a phone reads it at a glance)."""
    im = Image.new("RGBA", (W, H), (5, 7, 11, 214))
    d = ImageDraw.Draw(im)
    if BRAND["label"]:
        spaced(d, 520, BRAND["label"], font(BEBAS, 60), WHITE, 9)
    top = ["FULL", "STORY"] if kind == "promo" else ["THE FULL", "STORY"]
    y = 640
    for ln in top:
        f, _ = fit(d, ln, ANTON, 220, 900, 1)
        centred(d, y, ln, f, YELLOW, stroke=10)
        y += int(f.size * 1.02)
    f2 = font(ANTON, 104)
    if BRAND["end_line"]:
        centred(d, y + 40, BRAND["end_line"], f2, WHITE, stroke=8)
    if BRAND["handle"]:
        f3 = font(BEBAS, 92)
        w = d.textlength(BRAND["handle"], font=f3)
        yb = y + 40 + int(f2.size * 1.25)
        d.rounded_rectangle([(W - w) / 2 - 34, yb - 8, (W + w) / 2 + 34, yb + 100], radius=18, fill=RED)
        d.text(((W - w) / 2, yb), BRAND["handle"], font=f3, fill=WHITE)
    return im


def choice_card(d: ImageDraw.ImageDraw, y: int, title: str, sub: str, col: tuple) -> int:
    """One choice of a decision, full width, stacked: returns its bottom."""
    ft, lines = fit(d, title.upper(), ANTON, 108, 820, 2)
    fs, subs = fit(d, sub, INTER, 44, 820, 2)
    hgt = 48 + len(lines) * int(ft.size * 1.04) + 14 + len(subs) * int(fs.size * 1.25) + 40
    d.rounded_rectangle([90, y, W - 90, y + hgt], radius=26, fill=(10, 13, 20, 236), outline=col, width=8)
    yy = y + 40
    for ln in lines:
        centred(d, yy, ln, ft, col, stroke=0)
        yy += int(ft.size * 1.04)
    yy += 14
    for ln in subs:
        centred(d, yy, ln, fs, WHITE)
        yy += int(fs.size * 1.25)
    return y + hgt


def decision_card(dec: dict) -> Image.Image:
    """A decision in 9:16: the label, PAUSE. PICK ONE., the two choices stacked, large."""
    im = Image.new("RGBA", (W, H), (5, 7, 11, 150))
    d = ImageDraw.Draw(im)
    lab = font(BEBAS, 58)
    label = str(dec.get("label") or "DECISION").upper()
    lw = d.textlength(label, font=lab)
    d.rounded_rectangle([(W - lw) / 2 - 30, 330, (W + lw) / 2 + 30, 404], radius=12, fill=RED)
    d.text(((W - lw) / 2, 336), label, font=lab, fill=WHITE)
    centred(d, 430, "PAUSE. PICK ONE.", font(ANTON, 118), YELLOW, stroke=9)
    y = choice_card(d, 640, str(dec.get("left_title") or ""), str(dec.get("left_sub") or ""), YELLOW)
    centred(d, y + 18, "OR", font(ANTON, 84), WHITE, stroke=7)
    choice_card(d, y + 130, str(dec.get("right_title") or ""), str(dec.get("right_sub") or ""), RED)
    return im


def vote_card(vc: dict) -> Image.Image:
    return decision_card({"label": vc.get("headline") or "YOUR VOTE", "left_title": vc.get("left_label"),
                          "left_sub": vc.get("left_sub"), "right_title": vc.get("right_label"),
                          "right_sub": vc.get("right_sub")})


def caption_img(words: list[dict], active: int) -> Image.Image:
    """One caption chunk, the spoken word yellow: an RGBA strip for the caption box."""
    f = font(CAPTION, 74)
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    space = probe.textlength(" ", font=f)
    rows: list[list[tuple[int, str, float]]] = [[]]
    width = SAFE_X[1] - SAFE_X[0]
    for i, w in enumerate(words):
        ww = probe.textlength(w["w"], font=f)
        cur = sum(x[2] for x in rows[-1]) + space * len(rows[-1])
        if rows[-1] and cur + space + ww > width:
            rows.append([])
        rows[-1].append((i, w["w"], ww))
    line_h = int(f.size * 1.2)
    im = Image.new("RGBA", (width + 40, line_h * len(rows) + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    y = 10
    for row in rows:
        tw = sum(x[2] for x in row) + space * (len(row) - 1)
        x = (im.width - tw) / 2
        for i, word, ww in row:
            d.text((x + 4, y + 6), word, font=f, fill=(0, 0, 0, 160), stroke_width=10, stroke_fill=(0, 0, 0, 160))
            d.text((x, y), word, font=f, fill=YELLOW if i == active else WHITE, stroke_width=10, stroke_fill=INK)
            x += ww + space
        y += line_h
    return im


def tall(img: Image.Image) -> bool:
    return img.height / max(1, img.width) >= MIN_TALL


def fill_frame(img: Image.Image, x_centre: float = 0.5, y_anchor: float = 0.5) -> Image.Image:
    """The picture scaled to cover 1080x1920 (never letterboxed), cropped around x_centre / y_anchor."""
    img = img.convert("RGB")
    s = max(W / img.width, H / img.height)
    nw, nh = int(round(img.width * s)), int(round(img.height * s))
    img = img.resize((nw, nh), Image.LANCZOS)
    x = int(min(max(0, nw * x_centre - W / 2), nw - W))
    y = int(min(max(0, nh * y_anchor - H / 2), nh - H))
    return img.crop((x, y, x + W, y + H))


def shot_source(sid: int, cut: dict, by: dict) -> tuple[Image.Image, str]:
    """The shot's picture for a 9:16 frame: its portrait redraw, or the named crop of its 16:9 still; else ValueError."""
    v = PICS / f"v{sid:03d}.png"
    if v.exists():
        im = Image.open(v)
        if not tall(im):
            raise ValueError(f"pics/{v.name} is {im.width}x{im.height}: not a 9:16 portrait (ask it again, instagram_story)")
        return fill_frame(im), "portrait"
    crop = (cut.get("crop") or {}).get(f"{sid:03d}")
    if crop is not None:
        sh = by[sid]
        still = ROOT / "assets" / "stills" / f"{Path(sh['pic']).stem}.jpg"
        im = Image.open(still if still.exists() else ROOT / sh["pic"])
        return fill_frame(im, float(crop)), "crop"
    raise ValueError(f"shot {sid:03d} has no portrait pics/v{sid:03d}.png (pics.py vplan) and no `crop`: never a "
                     "letterboxed frame")


def plan(ep: dict, cut: dict) -> tuple[float, float, list[dict], list[dict]]:
    """The cut's range a..b in the film (whole shots, voice edges) and its shots, each with its time on screen."""
    by = {int(s["id"]): s for s in ep["shots"]}
    a_id, z_id = int(cut["from"]), int(cut["to"])
    if a_id not in by or z_id not in by or z_id < a_id:
        raise ValueError(f"{cut['name']}: shots {a_id}-{z_id} are not in the film")
    first, last = by[a_id], by[z_id]
    a = max(float(first["start"]), float(first["voice_start"]) - 0.12)
    nxt = by.get(z_id + 1)
    b = float(last["voice_end"]) + 0.7
    if nxt:
        b = min(b, float(nxt["voice_start"]) - 0.05)
    b = min(b, float(ep["duration_s"]))
    segs = []
    for sid in range(a_id, z_id + 1):
        s0 = max(a, float(by[sid]["start"]))
        s1 = min(b, float(by[sid + 1]["start"]) if sid < z_id else b)
        if s1 - s0 >= 1 / FPS:
            segs.append({"id": sid, "t0": s0, "t1": s1})
    shots = [{"id": sid, "voice_end": float(by[sid]["voice_end"]) - a} for sid in range(a_id, z_id + 1)]
    return a, b, segs, shots


def frame_at(base: Image.Image, p: float, k: int) -> Image.Image:
    """The shot's frame at progress p (0..1): a slow push-in, drifting a little (alternate shots the other way)."""
    z = 1.0 + PUSH * p
    cw, ch = W / z, H / z
    dx = (W - cw) * (0.5 + (0.18 if k % 2 else -0.18) * p)
    dy = (H - ch) * (0.42 + 0.1 * p)
    return base.transform((W, H), Image.AFFINE, (cw / W, 0, dx, 0, ch / H, dy), resample=Image.BICUBIC)


def render(ep: dict, cut: dict, a: float, b: float, segs: list[dict], wav: Path, dest: Path, kind: str) -> list[str]:
    """Every frame drawn here (PIL) and piped to ffmpeg with the cut's audio: no browser, no letterbox."""
    by = {int(s["id"]): s for s in ep["shots"]}
    dur = b - a
    n = int(round(dur * FPS))
    band = top_band(str(cut.get("hook") or ""))
    band_top = band.crop((0, 0, W, 470))
    end = end_card(kind)
    t_end = dur - END_S
    decs = [(float(x["start"]), float(x["end"]), decision_card(x)) for x in ep.get("decisions") or []
            if float(x["start"]) < b and float(x["end"]) > a]
    vc = ep.get("vote_card")
    if vc and float(vc["start"]) < b and float(vc["end"]) > a:
        decs.append((float(vc["start"]), float(vc["end"]), vote_card(vc)))
    chunks = [c for c in ep.get("caption_chunks") or [] if float(c["end"]) > a and float(c["start"]) < b]
    sources: dict[int, Image.Image] = {}
    kinds: dict[int, str] = {}
    for sg in segs:
        sources[sg["id"]], kinds[sg["id"]] = shot_source(sg["id"], cut, by)
    caps: dict[tuple[int, int], Image.Image] = {}
    ff = subprocess.Popen(
        ["nice", "-n", "10", "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-framerate", str(FPS), "-i", "-", "-i", str(wav), "-vf", EN.VF709, "-map", "0:v", "-map", "1:a",
         "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-profile:v", "high",
         "-threads", "2", "-r", str(FPS), "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
         "-color_range", "tv", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-t", f"{dur:.3f}",
         "-movflags", "+faststart", str(dest)], stdin=subprocess.PIPE)
    try:
        for i in range(n):
            tl = i / FPS
            t = a + tl
            k, sg = next(((k, s) for k, s in enumerate(segs) if s["t0"] <= t < s["t1"]), (len(segs) - 1, segs[-1]))
            p = min(1.0, max(0.0, (t - sg["t0"]) / max(1e-3, sg["t1"] - sg["t0"])))
            fr = frame_at(sources[sg["id"]], p, k).convert("RGBA")
            card = next(((c0, c1, im) for c0, c1, im in decs if c0 <= t < c1), None)
            if tl >= t_end:
                al = min(1.0, (tl - t_end) / 0.25)
                fr.alpha_composite(end if al >= 1 else Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 0)), end, al))
            elif card is not None:
                al = min(1.0, (t - card[0]) / 0.3)
                fr.alpha_composite(card[2] if al >= 1 else Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 0)),
                                                                       card[2], al))
            else:
                fr.alpha_composite(band_top, (0, 0))
                ci = next((j for j, c in enumerate(chunks) if float(c["start"]) <= t <= float(c["end"])), None)
                if ci is not None:
                    words = chunks[ci]["words"]
                    act = next((j for j, w in enumerate(words) if float(w["s"]) <= t <= float(w["e"])), -1)
                    key = (ci, act)
                    if key not in caps:
                        caps.clear() if len(caps) > 40 else None
                        caps[key] = caption_img(words, act)
                    cim = caps[key]
                    cy = (CAP_BOX[0] + CAP_BOX[1]) // 2 - cim.height // 2
                    fr.alpha_composite(cim, ((W - cim.width) // 2, cy))
            ff.stdin.write(fr.convert("RGB").tobytes())
    finally:
        ff.stdin.close()
        ff.wait()
    if ff.returncode or not dest.exists():
        raise SystemExit(f"ffmpeg failed on {dest.name}")
    return [f"{sid:03d}" for sid, kd in kinds.items() if kd == "crop"]


def make_cover(cut: dict, dest: Path) -> None:
    """The cut's cover: its own vertical picture, full-bleed; the label, the title and the hook bar inside the
    Instagram grid's centre 3:4 (y 240-1680); ValueError when anything of it is missing or does not fit."""
    src = PICS / f"cover_{cut['name']}.png"
    if not src.exists():
        raise ValueError(f"no cover picture pics/{src.name} (pics.py vplan: cover_{cut['name']}, cover_picture)")
    pic = Image.open(src)
    if not tall(pic):
        raise ValueError(f"pics/{src.name} is {pic.width}x{pic.height}: not a 9:16 portrait")
    title, hook = " ".join(str(cut.get("cover_title") or "").split()), " ".join(str(cut.get("cover_hook") or "").split())
    if not 2 <= len(title.split()) <= 4:
        raise ValueError(f"cover_title «{title}»: 2-4 words that mean something on their own")
    if not hook or len(hook) > 48:
        raise ValueError(f"cover_hook «{hook}»: one line of at most 48 characters")
    im = fill_frame(pic, 0.5, 0.45).convert("RGBA")
    shade(im, 0, 520, 0.55, 0.0)
    shade(im, 860, H, 0.0, 0.93)
    d = ImageDraw.Draw(im)
    if BRAND["label"]:
        spaced(d, 286, BRAND["label"], font(BEBAS, 50), WHITE, 9)
    # the hook bar: its bottom at 1640 (inside the grid's 3:4)
    fh, hl = fit(d, hook, INTER, 46, 880, 1)
    hw = d.textlength(hl[0], font=fh)
    bar_bot = GRID[1] - 40
    bar_top = bar_bot - int(fh.size * 1.0) - 44
    d.rounded_rectangle([(W - hw) / 2 - 34, bar_top, (W + hw) / 2 + 34, bar_bot], radius=14, fill=RED,
                        outline=INK, width=3)
    d.text(((W - hw) / 2, bar_top + 18), hl[0], font=fh, fill=WHITE)
    # the title above it: 1-2 lines, as big as fits 900 px
    ft, tl = fit(d, title.upper(), ANTON, 168, 900, 2)
    lh = int(ft.size * 1.0)
    y = bar_top - 34 - lh * len(tl)
    if y < GRID[0] + 360:
        raise ValueError(f"cover_title «{title}» is too long for the grid-safe zone: fewer words")
    for ln in tl:
        centred(d, y, ln, ft, WHITE, stroke=11)
        y += lh
    rgb = im.convert("RGB")
    for q in (93, 88, 82, 75):
        rgb.save(dest, "JPEG", quality=q, optimize=True, subsampling=0)
        if dest.stat().st_size <= 2 * 1024 * 1024:
            return
    raise SystemExit(f"{dest.name} over 2 MB")


def one(ep: dict, cut: dict, work: Path) -> dict:
    name, kind = cut["name"], kind_of(cut["name"])
    for k in ("title", "caption"):
        if not str(cut.get(k) or "").strip():
            raise ValueError(f"{name}: `{k}` is empty")
    if len(cut["title"]) > 90:
        raise ValueError(f"{name}: the title is {len(cut['title'])} characters (≤ 90)")
    hook = str(cut.get("hook") or "").strip()
    if hook != "-" and not 2 <= len(hook.split()) <= 6:
        raise ValueError(f"{name}: `hook` «{hook}» is 2-6 words that mean something on their own (or \"-\": none)")
    a, b, segs, shots = plan(ep, cut)
    by = {int(s["id"]): s for s in ep["shots"]}
    for sg in segs:  # (every picture first: a missing portrait never costs an audio pass)
        shot_source(sg["id"], cut, by)
    cover = OUT / f"{name}_cover.jpg"
    make_cover(cut, cover)
    wav = work / f"{name}.wav"
    audio = cut_audio(a, b, kind, wav)
    bad = gates(wav, shots, audio, kind)
    if bad:
        cover.unlink(missing_ok=True)
        return {"name": name, "ok": False, "problems": bad, "start": round(a, 2), "end": round(b, 2), **audio}
    dest = OUT / f"{name}.mp4"
    print(f"{name}: rendering {len(segs)} shots, {audio['duration']:.1f} s", flush=True)
    crops = render(ep, cut, a, b, segs, wav, dest, kind)
    info = probe(dest)
    v = next((s for s in info.get("streams") or [] if s.get("codec_type") == "video"), {})
    vd = float((info.get("format") or {}).get("duration") or 0)
    if (v.get("codec_name"), v.get("width"), v.get("height")) != ("h264", W, H) or abs(vd - audio["duration"]) > 0.2:
        return {"name": name, "ok": False, "problems": [f"the file is {v} {vd:.2f} s"], **audio}
    return {"name": name, "kind": kind, "ok": True, "vertical": True, "file": dest.name, "cover": cover.name,
            "title": cut["title"].strip(), "hook": hook, "cover_title": str(cut.get("cover_title")).strip(),
            "cover_hook": str(cut.get("cover_hook")).strip(), "caption": cut["caption"].strip(),
            "from": int(cut["from"]), "to": int(cut["to"]), "start": round(a, 2), "end": round(b, 2),
            "crops": crops, **audio}


def sheet(results: list[dict]) -> None:
    """THE VERTICAL LOOK: 8 frames of every cut (qc/cuts_sheet.jpg) and every cover whole, its 3:4 grid crop and at
    160 px (qc/cuts_covers.jpg)."""
    tiles = []
    for r in results:
        if not r.get("ok"):
            continue
        for k in range(8):
            frac = 0.03 + k * (0.97 - 0.03) / 7
            fp = Path(tempfile.mkstemp(suffix=".jpg")[1])
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{r['duration'] * frac:.2f}", "-i", str(OUT / r["file"]),
                            "-frames:v", "1", "-q:v", "3", str(fp)], check=True)
            tiles.append(Image.open(fp).convert("RGB").resize((270, 480)))
            fp.unlink()
    (ROOT / "qc").mkdir(exist_ok=True)
    if tiles:
        cols = 8
        im = Image.new("RGB", (cols * 270, ((len(tiles) + cols - 1) // cols) * 480), (0, 0, 0))
        for i, t in enumerate(tiles):
            im.paste(t, ((i % cols) * 270, (i // cols) * 480))
        im.save(ROOT / "qc" / "cuts_sheet.jpg", quality=88)
    covers_sheet([OUT / r["cover"] for r in results if r.get("cover") and (OUT / r["cover"]).exists()])


def covers_sheet(paths: list[Path]) -> None:
    if not paths:
        return
    row_w = 360 + 20 + 360 + 20 + 160
    im = Image.new("RGB", (row_w + 40, len(paths) * 660 + 20), (40, 40, 40))
    for i, p in enumerate(paths):
        c = Image.open(p).convert("RGB")
        y = 20 + i * 660
        im.paste(c.resize((360, 640)), (20, y))
        im.paste(c.crop((0, GRID[0], W, GRID[1])).resize((360, 480)), (400, y))  # (the profile grid's 3:4)
        im.paste(c.resize((160, 284)), (780, y))  # (a thumbnail in a feed)
    im.save(ROOT / "qc" / "cuts_covers.jpg", quality=90)


def main() -> int:
    d = json.loads((ROOT / "direction.json").read_text("utf-8"))
    BRAND.update({k: str(v) for k, v in (d.get("brand") or {}).items() if k in BRAND and v is not None})
    cuts = d.get("cuts") or []
    names = [c.get("name") for c in cuts]
    if sorted(names) != ["promo1", "promo2", "promo3", "reel"]:
        sys.exit(f"direction.json `cuts` must hold reel, promo1, promo2, promo3 (has {names})")
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    covers_only = "--covers" in sys.argv
    ep = EN.load_ep()
    OUT.mkdir(exist_ok=True)
    prev = {}
    if (OUT / "cuts.json").exists():
        prev = {r["name"]: r for r in json.loads((OUT / "cuts.json").read_text()).get("cuts") or []}
    if covers_only:  # (the covers alone, the videos kept: after a cover picture or its words changed)
        made = []
        for c in cuts:
            if only and c["name"] != only:
                continue
            try:
                make_cover(c, OUT / f"{c['name']}_cover.jpg")
                made.append(OUT / f"{c['name']}_cover.jpg")
                if c["name"] in prev:
                    prev[c["name"]].update(cover=f"{c['name']}_cover.jpg", cover_title=c.get("cover_title"),
                                           cover_hook=c.get("cover_hook"))
                print(f"{c['name']}: cover OK")
            except ValueError as e:
                print(f"{c['name']}: cover FAILED {e}")
                return 1
        if prev:
            data = json.loads((OUT / "cuts.json").read_text())
            data["cuts"] = [prev.get(r["name"], r) for r in data.get("cuts") or []]
            (OUT / "cuts.json").write_text(json.dumps(data, indent=1, ensure_ascii=False))
        (ROOT / "qc").mkdir(exist_ok=True)
        covers_sheet(made)
        print("COVERS DONE · LOOK at qc/cuts_covers.jpg (whole, the 3:4 grid crop, 160 px)")
        return 0
    work = Path(tempfile.mkdtemp(prefix="cuts-", dir=str(ROOT / "build")))
    results = []
    try:
        for c in cuts:
            if only and c["name"] != only:
                results.append(prev.get(c["name"]) or {"name": c["name"], "ok": False, "problems": ["not made yet"]})
                continue
            for stale in (OUT / f"{c['name']}.mp4", OUT / f"{c['name']}_cover.jpg"):
                stale.unlink(missing_ok=True)
            try:
                r = one(ep, c, work)
            except (ValueError, KeyError, StopIteration, OSError) as e:
                r = {"name": c["name"], "ok": False, "problems": [str(e)[:300]]}
            print(f"{c['name']}: {'OK ' + str(r.get('duration')) + ' s ' + str(r.get('lufs')) + ' LUFS' if r['ok'] else 'FAILED ' + '; '.join(r['problems'])}",
                  flush=True)
            results.append(r)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    title = ""
    t = ROOT.parent / "out" / "title.txt"
    if t.exists():
        title = " ".join(t.read_text("utf-8").split())
    (OUT / "cuts.json").write_text(json.dumps({"long_title": title, "made": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                               "cuts": results}, indent=1, ensure_ascii=False))
    sheet(results)
    bad = [r["name"] for r in results if not r.get("ok")]
    if bad:
        print(f"CUTS FAILED: {', '.join(bad)} (cuts.json says why): fix and run --only <name>")
        return 1
    print(f"CUTS DONE: {len(results)} in {OUT} · THE VERTICAL LOOK: qc/cuts_sheet.jpg, qc/cuts_covers.jpg and watch "
          "each one whole on a phone-sized window, then SIGN-OFF VERTICAL")
    return 0


if __name__ == "__main__":
    sys.exit(main())

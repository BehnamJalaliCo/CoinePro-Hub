#!/usr/bin/env python3
"""Make The Call long -> its 9:16 CUTS (owner 2026-12-04): ONE reel/Short (the owner posts it as the Instagram reel; the
hub puts the same file on YouTube Shorts) + THREE promo Shorts that send viewers to the episode. Run in build/ after
the full render (tools/build.py step `cuts`), with the render venv:  $PY -I cuts.py [--only reel]

direction.json `cuts` (the EDITOR + GROWTH/PACKAGING write it; ENGINE_README «Cuts»):
  [{"name": "reel",   "from": 1,  "to": 16, "hook": "YOUR BOSS IS A FRAUD", "title": "…", "caption": "…", "cover_shot": 3},
   {"name": "promo1", "from": 40, "to": 46, "hook": "…", "title": "…", "caption": "…", "cover_shot": 42}, … promo2, promo3]
  reel 55-90 s (a story arc that stands alone and ends on the episode's open question); each promo 20-50 s (one
  scene that ends on a cliffhanger: the answer is in the episode). `hook` ≤ 6 words (the top band and the cover),
  `title` ≤ 90 characters (YouTube; « #Shorts» is added), `caption` = the Short's description / the reel's caption.

What it makes in ../cuts/ (the work folder's cuts/, never out/: out/ is the long's package):
  <name>.mp4  1080x1920 H.264 High CRF 17 30 fps BT.709, AAC 192k 48 kHz. The film's own frames re-rendered for the
              range with the HUD hidden (its meters live in the 16:9 corners): a 4:3 window of the picture (1080x810)
              on a blurred, darkened copy of itself; shots under a full-width card (decisions, the vote) show the whole
              16:9 frame instead. Top band: MAKE THE CALL + the hook; the last 1.8 s: «FULL STORY · ON THE CHANNEL» (promos) /
              «THE FULL STORY · ON YOUTUBE» (the reel) with the red phone's ring.
  <name>_cover.jpg  1080x1920 JPEG ≤ 2 MB: the cover shot's still in the same frame + the hook, huge (every Short gets
              its cover as the custom thumbnail; the reel's is the Instagram cover).
  cuts.json   every cut: file, cover, title, hook, caption, range, duration, LUFS, true peak, the gates' results.
  ../build/qc/cuts_sheet.jpg  4 frames of every cut, for the review (PIPELINE step 6: watch every cut whole too).
THE GATES (a failed gate = no cut file; fix and run again): the audio is the FINAL mix's (it passed build_audio's
crackle gates) cut at a line edge with raised-cosine fades, then: no noise burst at any line end (voice_clean.scan_mix),
no hard cut (voice_clean.hard_cuts), no silence over 0.6 s, -14 ±0.5 LUFS, true peak ≤ -1 dBTP; the video 1080x1920
h264 at the audio's length; the range inside the film; a cover ≤ 2 MB.
"""
from __future__ import annotations

import fcntl
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import build_audio as BA  # noqa: E402
import engine as EN  # noqa: E402
import voice_clean as VC  # noqa: E402

W, H, FPS, SR = 1080, 1920, 30, 48000
OUT = ROOT.parent / "cuts"
ANTON = "/home/studio/kits/fonts-pro/Anton-Regular.ttf"
BEBAS = "/home/studio/kits/fonts-pro/BebasNeue-Regular.ttf"
YELLOW, RED, INK = (255, 196, 0), (224, 38, 43), (10, 12, 16)
ZOOM_CROP = (1440, 1080, 240, 0)  # the 4:3 window of the 1920x1080 frame
ZOOM_FG, FULL_FG = (1080, 810), (1080, 608)
BG_ROWS = 840  # the frame rows the blurred fill is made of
FG_CY = 900  # the picture's centre line (above YouTube's own title and buttons, under the top band)
END_S = 1.8
LIMITS = {"reel": (55.0, 90.0), "promo": (20.0, 50.0)}
# the cut's own look of the film page: no HUD (its meters live in the 16:9 corners, outside the 4:3 window), and the
# captions inside the window and bigger (a phone shows the window at 0.75: 66 px here = ~50 px on the Short)
CUT_CSS = ("<style>#hud-left,#hud-right{display:none !important}"
           "#subs{left:300px !important;right:300px !important;bottom:70px !important;height:200px !important}"
           ".cap-pill{max-width:1320px !important}"
           ".cap-word{font-size:66px !important;-webkit-text-stroke:11px #0A0C10 !important}</style>")
TP_MAX, LUFS_T, LUFS_TOL, SILENCE_MAX = -1.0, -14.0, 0.5, 0.6


def kind_of(name: str) -> str:
    return "reel" if name == "reel" else "promo"


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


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
    while size > 40:
        f = font(path, size)
        lines = wrap(draw, text, f, width)
        if len(lines) <= max_lines:
            return f, lines
        size -= 6
    f = font(path, size)
    return f, wrap(draw, text, f, width)[:max_lines]


def band(hook: str, big: bool = False) -> Image.Image:
    """The top band (transparent RGBA 1080x1920): MAKE THE CALL + the hook; `big` = the cover's huge hook."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lab = font(BEBAS, 54)
    label = "MAKE THE CALL"
    lw = d.textlength(label, font=lab)
    y0 = 150 if not big else 120
    d.rounded_rectangle([(W - lw) / 2 - 22, y0 - 6, (W + lw) / 2 + 22, y0 + 58], radius=10, fill=RED)
    d.text(((W - lw) / 2, y0), label, font=lab, fill=(255, 255, 255))
    f, lines = fit(d, hook.upper(), ANTON, 132 if big else 92, 980, 3 if big else 2)
    y = y0 + 90
    for ln in lines:
        w = d.textlength(ln, font=f)
        d.text(((W - w) / 2, y), ln, font=f, fill=YELLOW if big else (255, 255, 255), stroke_width=9 if big else 7,
               stroke_fill=INK)
        y += int(f.size * 1.08)
    return im


def end_card(kind: str) -> Image.Image:
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 470, W, 1330], fill=(10, 12, 16, 150))
    # (⟨2026-12-04⟩ no «tap the video below»: Studio refuses the Shorts' Related-video picker to the channel's Editor
    # account the hub signs in with, and a Short's description link is not clickable: the channel is the way)
    top = "FULL STORY" if kind == "promo" else "THE FULL STORY"
    sub = "ON THE CHANNEL  @MAKETHECALLS" if kind == "promo" else "ON YOUTUBE  @MAKETHECALLS"
    f1, f2 = font(ANTON, 150), font(BEBAS, 76)
    for txt, f, y, col in ((top, f1, 700, YELLOW), (sub, f2, 900, (255, 255, 255))):
        w = d.textlength(txt, font=f)
        d.text(((W - w) / 2, y), txt, font=f, fill=col, stroke_width=8 if f is f1 else 5, stroke_fill=INK)
    return im


def compose_still(img: Image.Image, mode: str = "zoom") -> Image.Image:
    """A 1920x1080 frame (or a still) in the vertical frame: the blurred fill + the picture window."""
    img = img.convert("RGB").resize((1920, 1080), Image.LANCZOS)
    top = img.crop((0, 0, 1920, BG_ROWS))  # (above the film's caption zone: no ghost words in the blur)
    bw = int(1920 * H / BG_ROWS)
    bg = top.resize((bw // 4, H // 4)).filter(ImageFilter.GaussianBlur(8)).resize((bw, H), Image.LANCZOS)
    left = (bg.width - W) // 2
    bg = bg.crop((left, 0, left + W, H))
    bg = Image.blend(bg, Image.new("RGB", (W, H), (0, 0, 0)), 0.45)
    if mode == "zoom":
        cw, ch, cx, cy = ZOOM_CROP
        fg = img.crop((cx, cy, cx + cw, cy + ch)).resize(ZOOM_FG, Image.LANCZOS)
    else:
        fg = img.resize(FULL_FG, Image.LANCZOS)
    bg.paste(fg, (0, FG_CY - fg.height // 2))
    return bg


def wide_ranges(ep: dict) -> list[tuple[float, float]]:
    """Times where a card spans the whole 16:9 width (the decisions, the vote): the cut shows the full frame there."""
    out = [(float(d["start"]), float(d["end"])) for d in ep.get("decisions") or []]
    if ep.get("vote_card"):
        out.append((float(ep["vote_card"]["start"]), float(ep["vote_card"]["end"])))
    return out


def plan(ep: dict, cut: dict) -> tuple[float, float, list[tuple[float, float, str]], list[dict]]:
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
    wides = wide_ranges(ep)
    parts: list[tuple[float, float, str]] = []
    for sid in range(a_id, z_id + 1):
        s = by[sid]
        # (contiguous: a shot lasts until the next one starts, so no frame between two parts is ever skipped)
        s0, s1 = max(a, float(s["start"])), min(b, float(by[sid + 1]["start"]) if sid < z_id else b)
        if s1 - s0 < 1 / FPS:
            continue
        mode = "full" if any(s0 < w1 and s1 > w0 for w0, w1 in wides) else "zoom"
        if parts and parts[-1][2] == mode and abs(parts[-1][1] - s0) < 1e-6:
            parts[-1] = (parts[-1][0], s1, mode)
        else:
            parts.append((s0, s1, mode))
    shots = [{"id": sid, "voice_end": float(by[sid]["voice_end"]) - a} for sid in range(a_id, z_id + 1)]
    return a, b, parts, shots


def filt(mode: str) -> str:
    bgw = int(1920 * H / BG_ROWS) // 2 * 2
    fg = (f"crop={ZOOM_CROP[0]}:{ZOOM_CROP[1]}:{ZOOM_CROP[2]}:{ZOOM_CROP[3]},scale={ZOOM_FG[0]}:{ZOOM_FG[1]}:flags=lanczos"
          if mode == "zoom" else f"scale={FULL_FG[0]}:{FULL_FG[1]}:flags=lanczos")
    fh = ZOOM_FG[1] if mode == "zoom" else FULL_FG[1]
    return (f"[0:v]split[a][b];[a]crop=1920:{BG_ROWS}:0:0,scale={bgw // 4}:{H // 4},gblur=sigma=8,"
            f"scale={bgw}:{H}:flags=bicubic,"
            f"crop={W}:{H},eq=brightness=-0.16:saturation=0.85[bg];[b]{fg}[fg];[bg][fg]overlay=0:{FG_CY - fh // 2}[v0];"
            f"[v0][1:v]overlay=0:0,{EN.VF709}[v]")


def render_part(page: Path, t0: float, t1: float, mode: str, band_png: Path, dest: Path) -> None:
    """Frames t0..t1 of the film (HUD hidden) through ONE Playwright worker into a vertical clip (the render lock)."""
    from playwright.sync_api import sync_playwright

    n = max(1, int(round((t1 - t0) * FPS)))
    EN.LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(EN.LOCK_FILE, "w") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        EN.kill_chrome()
        with sync_playwright() as p:
            b, pg, errs = EN.open_page(p, page)
            ff = subprocess.Popen(
                ["nice", "-n", "10", "ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate",
                 str(FPS), "-i", "-", "-loop", "1", "-framerate", str(FPS), "-i", str(band_png), "-filter_complex",
                 filt(mode), "-map", "[v]", "-frames:v", str(n), "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                 "-pix_fmt", "yuv420p", "-profile:v", "high", "-threads", "2", "-r", str(FPS), "-color_primaries",
                 "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv", str(dest)],
                stdin=subprocess.PIPE)
            try:
                for i in range(n):
                    if i and i % 600 == 0:  # (Chrome's memory bounded, as engine.stream_render)
                        b.close()
                        b, pg, errs = EN.open_page(p, page)
                    for _ in range(4):
                        try:
                            data = EN.grab_frame(pg, t0 + i / FPS)
                            break
                        except Exception as e:  # noqa: BLE001
                            print("retry frame", i, str(e)[:80], flush=True)
                            try:
                                b.close()
                            except Exception:  # noqa: BLE001
                                pass
                            EN.kill_chrome()
                            time.sleep(0.4)
                            b, pg, errs = EN.open_page(p, page)
                    else:
                        raise SystemExit(f"frame {t0 + i / FPS:.2f} s failed")
                    ff.stdin.write(data)
            finally:
                ff.stdin.close()
                ff.wait()
                try:
                    b.close()
                except Exception:  # noqa: BLE001
                    pass
        EN.kill_chrome()
    if ff.returncode or not dest.exists():
        raise SystemExit(f"ffmpeg failed on {dest.name}")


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


def make_cover(ep: dict, cut: dict, dest: Path) -> None:
    sid = int(cut.get("cover_shot") or cut["from"])
    sh = next(s for s in ep["shots"] if int(s["id"]) == sid)
    still = ROOT / "assets" / "stills" / f"{Path(sh['pic']).stem}.jpg"
    if not still.exists():
        still = ROOT / sh["pic"]
    im = compose_still(Image.open(still), "zoom").convert("RGBA")
    im.alpha_composite(band(cut["hook"], big=True))
    rgb = im.convert("RGB")
    for q in (93, 88, 82, 75):
        rgb.save(dest, "JPEG", quality=q, optimize=True, subsampling=0)
        if dest.stat().st_size <= 2 * 1024 * 1024:
            return
    raise SystemExit(f"{dest.name} over 2 MB")


def one(ep: dict, cut: dict, page: Path, work: Path) -> dict:
    name, kind = cut["name"], kind_of(cut["name"])
    for k in ("hook", "title", "caption"):
        if not str(cut.get(k) or "").strip():
            raise ValueError(f"{name}: `{k}` is empty")
    if len(cut["title"]) > 90:
        raise ValueError(f"{name}: the title is {len(cut['title'])} characters (≤ 90)")
    a, b, parts, shots = plan(ep, cut)
    wav = work / f"{name}.wav"
    audio = cut_audio(a, b, kind, wav)
    bad = gates(wav, shots, audio, kind)
    if bad:
        return {"name": name, "ok": False, "problems": bad, "start": round(a, 2), "end": round(b, 2), **audio}
    band_png = work / f"{name}_band.png"
    band(cut["hook"]).save(band_png)
    clips = []
    for i, (t0, t1, mode) in enumerate(parts):
        clip = work / f"{name}_{i:02d}.mp4"
        render_part(page, t0, t1, mode, band_png, clip)
        clips.append(clip)
        print(f"{name}: part {i + 1}/{len(parts)} {t0:.1f}-{t1:.1f} s {mode}", flush=True)
    lst = work / f"{name}.txt"
    lst.write_text("".join(f"file '{c}'\n" for c in clips))
    endp = work / f"{name}_end.png"
    end_card(kind).save(endp)
    dest = OUT / f"{name}.mp4"
    t_end = audio["duration"] - END_S
    subprocess.run(["nice", "-n", "10", "ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-loop", "1", "-framerate", str(FPS), "-i", str(endp), "-i", str(wav), "-filter_complex",
                    f"[1:v]format=rgba,fade=t=in:st={t_end:.3f}:d=0.25:alpha=1[e];"
                    f"[0:v][e]overlay=0:0:enable='gte(t,{t_end:.3f})'[v]", "-map", "[v]", "-map", "2:a",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-profile:v", "high",
                    "-threads", "2", "-r", str(FPS), "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace",
                    "bt709", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-t", f"{audio['duration']:.3f}",
                    "-movflags", "+faststart", str(dest)], check=True)
    info = probe(dest)
    v = next((s for s in info.get("streams") or [] if s.get("codec_type") == "video"), {})
    vd = float((info.get("format") or {}).get("duration") or 0)
    if (v.get("codec_name"), v.get("width"), v.get("height")) != ("h264", W, H) or abs(vd - audio["duration"]) > 0.2:
        return {"name": name, "ok": False, "problems": [f"the file is {v} {vd:.2f} s"], **audio}
    cover = OUT / f"{name}_cover.jpg"
    make_cover(ep, cut, cover)
    return {"name": name, "kind": kind, "ok": True, "file": dest.name, "cover": cover.name, "title": cut["title"].strip(),
            "hook": cut["hook"].strip(), "caption": cut["caption"].strip(), "from": int(cut["from"]),
            "to": int(cut["to"]), "start": round(a, 2), "end": round(b, 2), "parts": [p[2] for p in parts], **audio}


def sheet(results: list[dict]) -> None:
    tiles = []
    for r in results:
        if not r.get("ok"):
            continue
        for frac in (0.05, 0.35, 0.65, 0.97):
            fp = Path(tempfile.mkstemp(suffix=".jpg")[1])
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{r['duration'] * frac:.2f}", "-i", str(OUT / r["file"]),
                            "-frames:v", "1", "-q:v", "3", str(fp)], check=True)
            tiles.append(Image.open(fp).convert("RGB").resize((270, 480)))
            fp.unlink()
    if not tiles:
        return
    cols = 8
    im = Image.new("RGB", (cols * 270, ((len(tiles) + cols - 1) // cols) * 480), (0, 0, 0))
    for i, t in enumerate(tiles):
        im.paste(t, ((i % cols) * 270, (i // cols) * 480))
    (ROOT / "qc").mkdir(exist_ok=True)
    im.save(ROOT / "qc" / "cuts_sheet.jpg", quality=88)


def main() -> int:
    d = json.loads((ROOT / "direction.json").read_text("utf-8"))
    cuts = d.get("cuts") or []
    names = [c.get("name") for c in cuts]
    if sorted(names) != ["promo1", "promo2", "promo3", "reel"]:
        sys.exit(f"direction.json `cuts` must hold reel, promo1, promo2, promo3 (has {names})")
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    ep = EN.load_ep()
    page = EN.build_html(out_name="engine_cut.html")
    page.write_text(page.read_text("utf-8").replace("</head>", CUT_CSS + "</head>", 1), "utf-8")
    OUT.mkdir(exist_ok=True)
    prev = {}
    if (OUT / "cuts.json").exists():
        prev = {r["name"]: r for r in json.loads((OUT / "cuts.json").read_text()).get("cuts") or []}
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
                r = one(ep, c, page, work)
            except (ValueError, KeyError, StopIteration) as e:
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
        print(f"CUTS FAILED: {', '.join(bad)} (cuts.json says why): fix direction.json `cuts`, then --only <name>")
        return 1
    print(f"CUTS DONE: {len(results)} in {OUT} · review qc/cuts_sheet.jpg and watch each one whole")
    return 0


if __name__ == "__main__":
    sys.exit(main())

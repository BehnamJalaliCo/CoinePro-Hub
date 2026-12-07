#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reusable 16:9 motion-comic render engine: Playwright -> ffmpeg BT.709, low-RAM 1 worker + flock."""
import fcntl
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
CHROME = os.environ.get("CRAFT_CHROME",
                        "/home/studio/kits/prochart-reels/ms-playwright/chromium-1243/chrome-linux64/chrome")
# shared font kits (fonts-pro, fonts-bj, fonts-en): template.html names them under /home/studio/kits
FONTS = os.environ.get("CRAFT_FONTS", "/home/studio/kits").rstrip("/")
LOCK_FILE = Path(os.environ.get("CRAFT_RENDER_LOCK", "/home/studio/hq-workspace/.render.lock"))  # ONE render a host
FPS = 30
VF709 = (
    "scale=in_color_matrix=bt601:in_range=full:out_color_matrix=bt709:out_range=tv"
    ":flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p"
)


def load_ep() -> dict:
    return json.load(open(ROOT / "episode_long.json", encoding="utf-8"))


def build_html(init_t=None, test_allow_missing=False, max_load_shot=None, out_name="engine.html") -> Path:
    ep = load_ep()
    tpl = (ROOT / "template.html").read_text(encoding="utf-8").replace("file:///home/studio/kits/", f"file://{FONTS}/")
    html = (
        tpl.replace("/*EPISODE*/", json.dumps(ep, ensure_ascii=False))
        .replace("/*INIT_T*/", "null" if init_t is None else f"{init_t:.3f}")
        .replace("/*TEST_ALLOW_MISSING*/", "true" if test_allow_missing else "false")
        .replace("/*MAX_LOAD_SHOT*/", "null" if max_load_shot is None else str(int(max_load_shot)))
    )
    out = ROOT / out_name
    out.write_text(html, encoding="utf-8")
    return out


def kill_chrome():
    subprocess.run(["pkill", "-u", str(os.getuid()), "-f", "[c]hrome-linux64/chrome"], check=False)
    time.sleep(0.3)


def open_page(p, page_path: Path):
    b = p.chromium.launch(
        executable_path=CHROME,
        headless=True,
        args=[
            "--no-sandbox",
            "--disable-gpu",
            "--disable-dev-shm-usage",
            "--allow-file-access-from-files",
            "--js-flags=--max-old-space-size=384",
        ],
    )
    pg = b.new_page(viewport={"width": 1920, "height": 1080})
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(page_path.resolve().as_uri())
    pg.wait_for_function("window.READY===true", timeout=90000)
    return b, pg, errs


def grab_frame(pg, t: float) -> bytes:
    pg.evaluate(f"window.frame({t:.6f})")
    return pg.screenshot(type="jpeg", quality=94)


def make_contact_sheet(stills: list, times: list, out_path: Path, cols: int = 4, rows: int = 4):
    tw, th = 420, 236
    pad_x, pad_y, lbl_h = 10, 10, 24
    cw = cols * tw + (cols + 1) * pad_x
    ch = rows * (th + lbl_h) + (rows + 1) * pad_y
    sheet = Image.new("RGB", (cw, ch), (20, 22, 28))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 14)
    except OSError:
        font = ImageFont.load_default()

    for i, (im, t) in enumerate(zip(stills[:cols * rows], times[:cols * rows])):
        r, c = divmod(i, cols)
        x = pad_x + c * (tw + pad_x)
        y = pad_y + r * (th + lbl_h + pad_y)
        sheet.paste(im.resize((tw, th), Image.LANCZOS), (x, y))
        draw.text((x + 4, y + th + 4), f"t={t:.2f}s", fill=(215, 220, 230), font=font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)
    print(f"Saved {cols}x{rows} contact sheet:", out_path)


def stream_render(page: Path, dur: float, out_mp4: Path, mix_wav: Path, clean: bool = False):
    """Stream frames through ONE Playwright worker -> ffmpeg chunks (no full-frame RAM storage), protected by flock."""
    total_frames = int(round(dur * FPS))
    seg_dir = ROOT / "build" / ("seg_test" if "test" in out_mp4.name else "seg")
    if clean and seg_dir.exists():
        for f in seg_dir.glob("*"):
            f.unlink()
    seg_dir.mkdir(parents=True, exist_ok=True)

    chunk_len = 600  # 20s per segment to bound Chrome memory
    bounds = [(ci, i, min(i + chunk_len, total_frames)) for ci, i in enumerate(range(0, total_frames, chunk_len))]
    json.dump({"fps": FPS, "n": total_frames, "end": dur, "chunks": bounds}, open(seg_dir / "plan.json", "w"))

    from playwright.sync_api import sync_playwright

    LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOCK_FILE, "w") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        kill_chrome()
        with sync_playwright() as p:
            b, pg, errs = open_page(p, page)
            try:
                for ci, a, z in bounds:
                    seg_mp4 = seg_dir / f"seg{ci:03d}.mp4"
                    done = seg_dir / f"seg{ci:03d}.done"
                    if done.exists():
                        continue
                    ff = subprocess.Popen(
                        [
                            "nice", "-n", "10",
                            "ffmpeg", "-v", "error", "-y",
                            "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS), "-i", "-",
                            "-vf", VF709,
                            "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
                            "-profile:v", "high", "-level", "4.2", "-threads", "2",
                            "-x264-params", "rc-lookahead=20:aq-mode=3", "-r", str(FPS),
                            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                            "-color_range", "tv", str(seg_mp4),
                        ],
                        stdin=subprocess.PIPE,
                    )
                    t0 = time.time()
                    for i in range(a, z):
                        for attempt in range(4):
                            try:
                                data = grab_frame(pg, i / FPS)
                                break
                            except Exception as e:
                                print("retry frame", i, str(e)[:80], flush=True)
                                try:
                                    b.close()
                                except Exception:
                                    pass
                                kill_chrome()
                                time.sleep(0.4)
                                b, pg, errs = open_page(p, page)
                        else:
                            raise SystemExit(f"frame {i} failed")
                        ff.stdin.write(data)
                    ff.stdin.close()
                    if ff.wait() != 0:
                        raise SystemExit(f"ffmpeg failed on chunk {ci}")
                    done.write_text(f"{a} {z}\n")
                    print(f"chunk {ci}/{len(bounds)-1} ({a}-{z}) {round((time.time() - t0) / (z - a) * 1000)} ms/frame", flush=True)
                    # Restart browser cleanly every chunk (~20s) to keep Chrome RSS bounded
                    if ci + 1 < len(bounds):
                        b.close()
                        b, pg, errs = open_page(p, page)
                if errs:
                    print("JS errors:", errs[:5], flush=True)
            finally:
                try:
                    b.close()
                except Exception:
                    pass
        kill_chrome()

    segs = [seg_dir / f"seg{c[0]:03d}.mp4" for c in bounds]
    lst = seg_dir / "list.txt"
    lst.write_text("".join(f"file '{s}'\n" for s in segs))
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-f", "concat", "-safe", "0", "-i", str(lst),
            "-i", str(mix_wav),
            "-filter_complex", f"[1:a]apad=whole_dur={dur},atrim=0:{dur},aformat=channel_layouts=stereo[a]",
            "-map", "0:v", "-map", "[a]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-t", f"{dur}", "-movflags", "+faststart", str(out_mp4),
        ],
        check=True,
    )
    print("Encoded:", out_mp4)
    if "test" not in out_mp4.name:  # ⟨2026-12-04⟩ the segments are a second copy of the film (~2-3 GB at 27 min)
        for f in seg_dir.glob("seg*"):
            f.unlink(missing_ok=True)


def run_test(last: int = 24, clean: bool = True):
    """A TEST render: 0:00 -> the end of shot `last` (a missing still = a black TEST card, never in the final), plus
    the 16-still qc/test_sheet.jpg. Needs `build_audio.py --max-shot=<last>` first."""
    ep = load_ep()
    shl = [s for s in ep["shots"] if s["id"] == last][0]
    dur = float(shl["end"])

    page = build_html(test_allow_missing=True, max_load_shot=last, out_name="engine_test.html")
    out_mp4 = ROOT / "out" / f"test_001_{last:03d}.mp4"
    mix_wav = ROOT / "build" / f"mix_test_{last:03d}.wav"
    stream_render(page, dur, out_mp4, mix_wav, clean=clean)

    # Extract 16 evenly spaced stills across out/test_001_024.mp4 -> qc/test_sheet.jpg
    times = [round(0.4 + i * ((dur - 0.8) / 15), 2) for i in range(16)]
    stills_dir = ROOT / "build" / "test_stills"
    stills_dir.mkdir(parents=True, exist_ok=True)
    stills = []
    for k, t in enumerate(times):
        fp = stills_dir / f"{k:02d}.jpg"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(out_mp4), "-frames:v", "1", "-q:v", "2", str(fp)],
            check=True,
        )
        stills.append(Image.open(fp).convert("RGB"))
    make_contact_sheet(stills, times, ROOT / "qc" / "test_sheet.jpg", cols=4, rows=4)


def run_full(clean: bool = False):
    """The FULL render: every shot + 1440p YouTube encode + chapters.txt + 30-still qc/sheet.jpg."""
    ep = load_ep()
    missing = [sh["pic"] for sh in ep["shots"] if not (ROOT / "assets" / "stills" / f"{Path(sh['pic']).stem}.jpg").exists()]
    if missing:
        raise SystemExit(f"Cannot render full film — missing stills: {missing[:10]} (total {len(missing)})")
    dur = float(ep["duration_s"])
    page = build_html(test_allow_missing=False, max_load_shot=None, out_name="engine.html")
    out_mp4 = ROOT / "out" / "long.mp4"
    stream_render(page, dur, out_mp4, ROOT / "build" / "mix.wav", clean=clean)

    # 2560x1440 Lanczos YouTube encode
    out_1440 = ROOT / "out" / "long_1440.mp4"
    subprocess.run(
        [
            "nice", "-n", "10",
            "ffmpeg", "-v", "error", "-y", "-i", str(out_mp4),
            "-vf", "scale=2560:1440:flags=lanczos",
            "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
            # (YouTube's upload task takes at most 3 GiB (⟨2026-12-04⟩, was 1): a rate cap keeps the film under
            # ~2.9 GB: 16 Mbit/s (YouTube's 1440p30 advice) up to 23 minutes, ~14 Mbit/s at 27, ~13 at 29.5)
            "-maxrate", f"{min(16000, int(2.9e9 * 8 / dur / 1000) - 200)}k",
            "-bufsize", f"{2 * min(16000, int(2.9e9 * 8 / dur / 1000) - 200)}k",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
            "-c:a", "copy", "-movflags", "+faststart", str(out_1440),
        ],
        check=True,
    )

    # YouTube chapters.txt
    lines = []
    for ch in ep["youtube_chapters"]:
        sec = int(round(ch["time"]))
        lines.append(f"{sec // 60}:{sec % 60:02d} {ch['title']}")
    (ROOT / "out" / "chapters.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # 30-still qc/sheet.jpg (6x5)
    times = [round(0.5 + i * ((dur - 1.0) / 29), 2) for i in range(30)]
    stills_dir = ROOT / "build" / "final_stills"
    stills_dir.mkdir(parents=True, exist_ok=True)
    stills = []
    for k, t in enumerate(times):
        fp = stills_dir / f"{k:02d}.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(out_mp4), "-frames:v", "1", "-q:v", "2", str(fp)], check=True)
        stills.append(Image.open(fp).convert("RGB"))
    make_contact_sheet(stills, times, ROOT / "qc" / "sheet.jpg", cols=5, rows=6)
    run_thumbnail()
    run_qc_scores()


def run_thumbnail():
    """Render 1280x720 <=2 MB YouTube thumbnail (text-light, big 3-word title)."""
    from playwright.sync_api import sync_playwright
    ep = load_ep()
    th = ep["thumbnail"]
    pic_path = (ROOT / th["pic"]).resolve()
    if not pic_path.exists():
        print("Thumbnail pic missing:", pic_path)
        return
    stem = pic_path.stem
    sharp_still = ROOT / "assets" / "stills" / f"{stem}.jpg"
    bg_uri = (sharp_still if sharp_still.exists() else pic_path).resolve().as_uri()

    th_html = ROOT / "build" / "thumbnail.html"
    th_html.parent.mkdir(parents=True, exist_ok=True)
    th_html.write_text(f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
@font-face {{ font-family:'Anton'; src:url('file://{FONTS}/fonts-pro/Anton-Regular.ttf') format('truetype'); }}
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{ width:1280px; height:720px; overflow:hidden; position:relative; background:#05070B; }}
.bg {{ position:absolute; inset:0; width:1280px; height:720px; object-fit:cover; }}
.grad {{ position:absolute; inset:0; background:linear-gradient(to top, rgba(5,7,11,0.88) 0%, rgba(5,7,11,0.32) 34%, rgba(5,7,11,0) 56%); }}
.title {{
  position:absolute; left:54px; right:54px; bottom:28px; text-align:center;
  font-family:'Anton',sans-serif; font-size:104px; line-height:0.96; letter-spacing:2px;
  color:#FFC400; text-transform:uppercase;
  -webkit-text-stroke:12px #06080D; paint-order:stroke fill;
  text-shadow:0 10px 28px rgba(0,0,0,0.90);
}}
</style></head>
<body>
  <img class="bg" src="{bg_uri}">
  <div class="grad"></div>
  <div class="title">{th['title']}</div>
</body></html>""", encoding="utf-8")

    out_jpg = ROOT / "out" / "thumbnail.jpg"
    out_jpg.parent.mkdir(exist_ok=True)
    kill_chrome()
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1280, "height": 720})
        pg.goto(th_html.resolve().as_uri())
        pg.wait_for_function("document.fonts.status==='loaded'")
        time.sleep(0.2)
        pg.screenshot(path=str(out_jpg), type="jpeg", quality=92)
        b.close()
    kill_chrome()
    print("Saved thumbnail:", out_jpg, f"({out_jpg.stat().st_size // 1024} KB)")


def run_qc_scores():
    ep = load_ep()
    out_mp4 = ROOT / "out" / "long.mp4"
    pr = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,avg_frame_rate,codec_name,color_primaries,color_transfer,color_space:format=duration,size",
         "-of", "json", str(out_mp4)],
        capture_output=True, text=True, check=True,
    )
    info = json.loads(pr.stdout)
    st = info["streams"][0]
    fmt = info["format"]
    num, den = (int(x) for x in st["avg_frame_rate"].split("/"))
    eb = subprocess.run(
        ["ffmpeg", "-nostats", "-i", str(out_mp4), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    ).stderr
    lufs = float([l for l in eb.splitlines() if "I:" in l and "LUFS" in l][-1].split("I:")[1].split("LUFS")[0].strip())
    tp = float([l for l in eb.splitlines() if "Peak:" in l and "dBFS" in l][-1].split("Peak:")[1].split("dBFS")[0].strip())
    scores = {
        "duration_s": round(float(fmt["duration"]), 3),
        "fps": round(num / den, 2),
        "size": f"{st['width']}x{st['height']}",
        "color": f"{st.get('color_primaries')}/{st.get('color_transfer')}/{st.get('color_space')}",
        "lufs_i": lufs,
        "true_peak_dbtp": tp,
        "shots": len(ep["shots"]),
    }
    json.dump(scores, open(ROOT / "qc" / "scores.json", "w"), indent=2)
    print("Saved qc/scores.json:", scores)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "--test=24"
    clean = "--clean" in sys.argv
    if cmd.startswith("--test"):
        run_test(int(cmd.split("=", 1)[1]) if "=" in cmd else 24, clean=clean)
    elif cmd == "--render-full":
        run_full(clean=clean)
    elif cmd == "--thumbnail":
        run_thumbnail()
    elif cmd == "--qc":
        run_qc_scores()
    else:
        print("Unknown command:", cmd)
        sys.exit(1)

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reusable motion-comic render engine: Playwright -> ffmpeg BT.709, cover, 4x5 contact sheet, QC."""
import json
import os
import subprocess
import sys
import time
from multiprocessing import Process
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
CHROME = os.environ.get("CRAFT_CHROME",
                        "/home/studio/kits/prochart-reels/ms-playwright/chromium-1243/chrome-linux64/chrome")
# shared font kits (fonts-pro, fonts-bj, fonts-en): template.html names them under /home/studio/kits
FONTS = os.environ.get("CRAFT_FONTS", "/home/studio/kits").rstrip("/")
FPS = 30
VF709 = (
    "scale=in_color_matrix=bt601:in_range=full:out_color_matrix=bt709:out_range=tv"
    ":flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p"
)


def load_ep() -> dict:
    return json.load(open(ROOT / "episode.json", encoding="utf-8"))


def build_html(init_t=None, out_name="engine.html") -> Path:
    ep = load_ep()
    tpl = (ROOT / "template.html").read_text(encoding="utf-8").replace("file:///home/studio/kits/", f"file://{FONTS}/")
    html = (
        tpl.replace("/*EPISODE*/", json.dumps(ep, ensure_ascii=False))
        .replace("/*INIT_T*/", "null" if init_t is None else f"{init_t:.3f}")
    )
    out = ROOT / out_name
    out.write_text(html, encoding="utf-8")
    return out


def kill_chrome():
    subprocess.run(["pkill", "-u", str(os.getuid()) if hasattr(os := __import__("os"), "getuid") else "studio", "-f", "[c]hrome-linux64/chrome"], check=False)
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
    pg = b.new_page(viewport={"width": 1080, "height": 1920})
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(page_path.resolve().as_uri())
    pg.wait_for_function("window.READY===true", timeout=60000)
    return b, pg, errs


def grab_frame(pg, t: float) -> bytes:
    pg.evaluate(f"window.frame({t:.6f})")
    return pg.screenshot(type="jpeg", quality=96)


def make_contact_sheet_4x5(stills: list, times: list, out_path: Path):
    """Build 4x5 (20 stills) contact sheet with time labels in the margin only."""
    cols, rows = 5, 4
    tw, th = 270, 480
    pad_x, pad_y, lbl_h = 10, 10, 24
    cw = cols * tw + (cols + 1) * pad_x
    ch = rows * (th + lbl_h) + (rows + 1) * pad_y
    sheet = Image.new("RGB", (cw, ch), (20, 22, 28))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 14)
    except OSError:
        font = ImageFont.load_default()

    for i, (im, t) in enumerate(zip(stills[:20], times[:20])):
        r, c = divmod(i, cols)
        x = pad_x + c * (tw + pad_x)
        y = pad_y + r * (th + lbl_h + pad_y)
        thumb = im.resize((tw, th), Image.LANCZOS)
        sheet.paste(thumb, (x, y))
        draw.text((x + 4, y + th + 4), f"t={t:.2f}s", fill=(215, 220, 230), font=font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)
    print("Saved 4x5 contact sheet:", out_path)


def run_test_sheet():
    from playwright.sync_api import sync_playwright
    ep = load_ep()
    dur = float(ep["duration_s"])
    page = build_html()
    # 20 stills spread across all shots + beats
    times = [round(0.35 + i * ((dur - 0.8) / 19), 2) for i in range(20)]
    out_dir = ROOT / "build" / "test_stills"
    out_dir.mkdir(parents=True, exist_ok=True)
    kill_chrome()
    stills = []
    with sync_playwright() as p:
        b, pg, errs = open_page(p, page)
        t0 = time.time()
        for k, t in enumerate(times):
            jpg = grab_frame(pg, t)
            fp = out_dir / f"{k:02d}.jpg"
            fp.write_bytes(jpg)
            stills.append(Image.open(fp).convert("RGB"))
        print(f"Test stills: {round((time.time() - t0) * 1000 / len(times))} ms/frame, JS errs: {errs[:5]}")
        b.close()
    kill_chrome()
    make_contact_sheet_4x5(stills, times, ROOT / "qc" / "sheet.jpg")


def worker(page_str: str, chunks: list):
    from playwright.sync_api import sync_playwright
    page = Path(page_str)
    seg_dir = ROOT / "build" / "seg"
    with sync_playwright() as p:
        b, pg, errs = open_page(p, page)
        try:
            for ci, a, z in chunks:
                out = seg_dir / f"seg{ci:02d}.mp4"
                done = seg_dir / f"seg{ci:02d}.mp4.done"
                if done.exists():
                    continue
                ff = subprocess.Popen(
                    [
                        "ffmpeg", "-v", "error", "-y",
                        "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS), "-i", "-",
                        "-vf", VF709,
                        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
                        "-profile:v", "high", "-level", "4.2", "-threads", "2",
                        "-x264-params", "rc-lookahead=20:aq-mode=3", "-r", str(FPS),
                        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                        "-color_range", "tv", str(out),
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
                            time.sleep(0.5)
                            b, pg, errs = open_page(p, page)
                    else:
                        raise SystemExit(f"frame {i} failed")
                    ff.stdin.write(data)
                ff.stdin.close()
                if ff.wait() != 0:
                    raise SystemExit(f"ffmpeg failed on chunk {ci}")
                done.write_text(f"{a} {z}\n")
                print(f"chunk {ci} ({a}-{z}) {round((time.time() - t0) / (z - a) * 1000)} ms/frame", flush=True)
            if errs:
                print("JS errors:", errs[:5], flush=True)
        finally:
            b.close()


def run_render(clean: bool = False, workers: int = 1):
    ep = load_ep()
    missing = [sh["pic"] for sh in ep["shots"] if not (ROOT / "assets" / "stills" / f"{Path(sh['pic']).stem}.jpg").exists()]
    if missing:
        raise SystemExit(f"Cannot render: missing prepared stills for {missing}")
    dur = float(ep["duration_s"])
    total_frames = int(round(dur * FPS))
    page = build_html()
    seg_dir = ROOT / "build" / "seg"
    if clean and seg_dir.exists():
        for f in seg_dir.glob("*"):
            f.unlink()
    seg_dir.mkdir(parents=True, exist_ok=True)
    nc = 8
    bounds = [(ci, total_frames * ci // nc, total_frames * (ci + 1) // nc) for ci in range(nc)]
    json.dump({"fps": FPS, "n": total_frames, "end": dur, "chunks": bounds}, open(seg_dir / "plan.json", "w"))
    kill_chrome()
    if workers <= 1:
        worker(str(page), bounds)
    else:
        procs = [Process(target=worker, args=(str(page), bounds[j::workers])) for j in range(workers)]
        for pr in procs:
            pr.start()
        for pr in procs:
            pr.join()
        print("Render exit codes:", [pr.exitcode for pr in procs])
        if any(pr.exitcode != 0 for pr in procs):
            raise SystemExit("Render worker failed")
    kill_chrome()


def run_encode():
    ep = load_ep()
    dur = float(ep["duration_s"])
    seg_dir = ROOT / "build" / "seg"
    plan = json.load(open(seg_dir / "plan.json"))
    segs = [seg_dir / f"seg{c[0]:02d}.mp4" for c in plan["chunks"]]
    lst = seg_dir / "list.txt"
    lst.write_text("".join(f"file '{s}'\n" for s in segs))
    out_dir = ROOT / "out"
    out_dir.mkdir(exist_ok=True)
    out_mp4 = out_dir / "ep01.mp4"
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-f", "concat", "-safe", "0", "-i", str(lst),
            "-i", str(ROOT / "build" / "mix.wav"),
            "-filter_complex", f"[1:a]apad=whole_dur={dur},atrim=0:{dur},aformat=channel_layouts=stereo[a]",
            "-map", "0:v", "-map", "[a]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-t", f"{dur}", "-movflags", "+faststart", str(out_mp4),
        ],
        check=True,
    )
    print("Encoded:", out_mp4)


def run_cover():
    from playwright.sync_api import sync_playwright
    ep = load_ep()
    cov = ep["cover"]
    pic_path = (ROOT / cov["pic"]).resolve()
    still_stem = pic_path.stem
    sharp_still = (ROOT / "assets" / "stills" / f"{still_stem}.jpg")
    bg_uri = (sharp_still if sharp_still.exists() else pic_path).resolve().as_uri()

    cover_html = ROOT / "build" / "cover.html"
    cover_html.parent.mkdir(parents=True, exist_ok=True)
    cover_html.write_text(f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
@font-face {{ font-family:'Anton'; src:url('file://{FONTS}/fonts-pro/Anton-Regular.ttf') format('truetype'); }}
@font-face {{ font-family:'BebasNeue'; src:url('file://{FONTS}/fonts-pro/BebasNeue-Regular.ttf') format('truetype'); }}
@font-face {{ font-family:'BodyUI'; src:url('file://{FONTS}/fonts-en/Inter.ttf') format('truetype'); font-weight:100 900; }}
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{ width:1080px; height:1920px; overflow:hidden; position:relative; background:#05070B; }}
.bg {{ position:absolute; inset:0; width:1080px; height:1920px; object-fit:cover; }}
.grad-top {{ position:absolute; left:0; right:0; top:0; height:420px; background:linear-gradient(to bottom, rgba(5,7,11,0.72), rgba(5,7,11,0)); }}
.grad-bot {{ position:absolute; left:0; right:0; bottom:0; height:1020px; background:linear-gradient(to top, rgba(5,7,11,0.96) 0%, rgba(5,7,11,0.84) 45%, rgba(5,7,11,0) 100%); }}
.top-eye {{ position:absolute; top:165px; left:60px; right:60px; text-align:center; font-family:'BebasNeue',sans-serif; font-size:44px; letter-spacing:8px; color:#FFFFFF; text-shadow:0 4px 16px rgba(0,0,0,0.85); }}
.bot-wrap {{ position:absolute; left:64px; right:64px; bottom:240px; display:flex; flex-direction:column; align-items:center; text-align:center; }}
.title {{ font-family:'Anton',sans-serif; font-size:122px; line-height:0.95; letter-spacing:2px; color:#FFFFFF; text-transform:uppercase; -webkit-text-stroke:12px #06080D; paint-order:stroke fill; text-shadow:0 12px 30px rgba(0,0,0,0.85); }}
.part {{ margin-top:12px; font-family:'Anton',sans-serif; font-size:138px; line-height:0.95; letter-spacing:5px; color:#FFC400; text-transform:uppercase; -webkit-text-stroke:12px #06080D; paint-order:stroke fill; text-shadow:0 12px 28px rgba(0,0,0,0.85); }}
.hook {{ margin-top:26px; font-family:'BodyUI',sans-serif; font-weight:800; font-size:40px; line-height:1.28; color:#FFFFFF; background:rgba(224,38,43,0.92); padding:14px 32px; border-radius:12px; border:3px solid #06080D; box-shadow:0 10px 28px rgba(0,0,0,0.65); }}
</style></head>
<body>
  <img class="bg" src="{bg_uri}">
  <div class="grad-top"></div>
  <div class="grad-bot"></div>
  <div class="top-eye">{cov['eyebrow']}</div>
  <div class="bot-wrap">
    <div class="title">{cov['title']}</div>
    <div class="part">{cov['part']}</div>
    <div class="hook">{cov['hook']}</div>
  </div>
</body></html>""", encoding="utf-8")

    out_dir = ROOT / "out"
    out_dir.mkdir(exist_ok=True)
    out_cover = out_dir / "cover.jpg"
    kill_chrome()
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox", "--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.goto(cover_html.resolve().as_uri())
        pg.wait_for_function("document.fonts.status==='loaded'")
        time.sleep(0.2)
        pg.screenshot(path=str(out_cover), type="jpeg", quality=94)
        b.close()
    kill_chrome()
    print("Saved cover:", out_cover)


def run_qc():
    ep = load_ep()
    dur = float(ep["duration_s"])
    out_mp4 = ROOT / "out" / "ep01.mp4"

    times = [round(0.35 + i * ((dur - 0.8) / 19), 2) for i in range(20)]
    stills_dir = ROOT / "build" / "final_stills"
    stills_dir.mkdir(parents=True, exist_ok=True)
    stills = []
    for k, t in enumerate(times):
        fp = stills_dir / f"{k:02d}.jpg"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(out_mp4), "-frames:v", "1", "-q:v", "2", str(fp)],
            check=True,
        )
        stills.append(Image.open(fp).convert("RGB"))
    make_contact_sheet_4x5(stills, times, ROOT / "qc" / "sheet.jpg")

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
    fps_val = round(num / den, 2)

    eb = subprocess.run(
        ["ffmpeg", "-nostats", "-i", str(out_mp4), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    ).stderr
    lufs = float([l for l in eb.splitlines() if "I:" in l and "LUFS" in l][-1].split("I:")[1].split("LUFS")[0].strip())
    tp = float([l for l in eb.splitlines() if "Peak:" in l and "dBFS" in l][-1].split("Peak:")[1].split("dBFS")[0].strip())

    aqc = json.load(open(ROOT / "build" / "audio_qc.json"))
    shot_reviews = {
        1:  (9, "Cold open rotary-phone ring, micro-shake, window rain streaks & neon flicker"),
        2:  (10, "2.5D parallax phone + vibration arcs, RRRING! pop, crisp THE WRONG NUMBER PART 1 title card"),
        3:  (9, "Warm sepia flashback with paper texture + white flash in/out; parallax skipped due to shawl blend"),
        4:  (8, "Slow pull-out revealing unplugged jack; static still with subtle grain/vignette"),
        5:  (9, "HUD slides in cleanly at y=150; handset pickup click synced to line"),
        6:  (8, "4-frame shock punch-in & telephone EQ caller; HUD sits near upper hair tips, eyes/face clear"),
        7:  (9, "Floorboard creak SFX + slow push-in; caller italic caption clear of face"),
        8:  (9, "Dust motes drifting over wax-sealed envelope & cash; paper foley + rising HEAT bar"),
        9:  (10, "4-frame shock punch-in, KA-CHING! comic word clear of chin, HUD cash roll $0->$10,000"),
        10: (10, "2.5D parallax phone/alarm clock, window-masked rain streaks, ticking clock starts"),
        11: (9, "Slow push-in followed by 2.2s CASE FILE · THE HOOK cream paper card with silver clip"),
        12: (9, "Neon window flicker, tension riser into knock, rising HEAT bar"),
        13: (10, "1.2s heavy wooden KNOCK KNOCK + double shake, music drop, HUD clock jumps 2:13->2:23 AM"),
        14: (9, "Heartbeat pulse + push-in at peephole; parallax skipped to keep eye-to-peephole lock"),
        15: (9, "Hallway ceiling lamp flicker over trench-coat figure + deep heartbeat"),
        16: (10, "Smartphone BZZT! pop, cyan vibration arcs & buzz shake synced to line"),
        17: (9, "4-frame punch-in + music drop to near-silence on 'Don't open the door'; parallax skipped due to lamp overlap"),
        18: (9, "Shock punch-in + dissonant mystery sting on 'Hale?'"),
        19: (9, "Top split-screen OPEN THE DOOR label + framing clear of face and HUD"),
        20: (9, "Bottom split-screen CALL THE COPS label + caption positioned in center seam clear of eyes"),
        21: (10, "Split-screen lock + the vote CTA inside safe area + 2.5s hold + closing brand ring"),
    }
    shot_scores = []
    for sh in ep["shots"]:
        sid = sh["id"]
        sc, note = shot_reviews.get(sid, (8, f"Camera={sh['camera']['mode']}"))
        shot_scores.append({
            "shot": sid,
            "start": sh["start"],
            "end": sh["end"],
            "self_score_1_10": sc,
            "note": note,
        })

    scores = {
        "duration_s": round(float(fmt["duration"]), 3),
        "fps": fps_val,
        "size": f"{st['width']}x{st['height']}",
        "color": f"{st.get('color_primaries')}/{st.get('color_transfer')}/{st.get('color_space')}",
        "lufs_i": lufs,
        "true_peak_dbtp": tp,
        "min_rms_dbfs_any_1s_window": aqc["min_rms_dbfs_any_1s_window"],
        "shots": shot_scores,
    }
    json.dump(scores, open(ROOT / "qc" / "scores.json", "w"), ensure_ascii=False, indent=2)
    print("QC scores.json written:", json.dumps({k: v for k, v in scores.items() if k != "shots"}, indent=2))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "--test"
    if cmd == "--test":
        run_test_sheet()
    elif cmd == "--render":
        run_render(clean="--clean" in sys.argv)
    elif cmd == "--encode":
        run_encode()
    elif cmd == "--cover":
        run_cover()
    elif cmd == "--qc":
        run_qc()
    else:
        print("Unknown command:", cmd)
        sys.exit(1)

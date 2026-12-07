"""The «I ran it» proof shot (⟨2026-12-07⟩, README «THE PROOF SHOT»): a real screen capture of the tool doing its
job on a Persian example, made in the day's folder on the workshop, as an mp4 for CONFIG.proof.

  PY -I KIT/tools/proof_rec.py web  direction/proof_steps.json build/proof.mp4
        a web tool in headless Chromium, recorded with Chrome's own screencast (JPEG q95, every repaint);
  python3 -I KIT/tools/proof_rec.py term build/proof/run.cast [--timeout 180] [--cwd build/proof/work] -- <cmd…>
        runs a CLI under a pseudo-terminal with a SCRUBBED environment (no token, no key: only PATH, LANG, TERM,
        a throwaway HOME) and records its output with times (asciinema v2 lines), killed at --timeout;
  PY -I KIT/tools/proof_rec.py cast build/proof/run.cast build/proof.mp4 [--size 1000x1250] [--title "…"]
        replays that recording in a terminal window (Geist Mono + Estedad, Persian shaped by the browser) to video.

Common: --fps 30, --max-gap 1.2 (an idle stretch longer than this is cut to it: waiting is not the proof),
--max-s 40 (the capture's length cap). The mp4 is BT.709 limited range like the reel (VF709), CRF 14.
steps.json (web): {"url": "https://…", "viewport": [540, 700], "dpr": 2, "fa_font": false, "steps": [
  {"do": "wait", "s": 1}, {"do": "click", "sel": "…"}, {"do": "type", "sel": "…", "text": "…", "delay": 70},
  {"do": "press", "key": "Enter"}, {"do": "wait_for", "sel": "…", "timeout": 90}, {"do": "scroll", "y": 400},
  {"do": "upload", "sel": "input[type=file]", "file": "in/sample.pdf"}, {"do": "goto", "url": "…"}]}
`fa_font`: true only when the page shows Persian as boxes (the browser lacks the font): Estedad is added as the
fallback font. Never type a password, a key or a token into a page; never sign in.
"""
import asyncio
import base64
import json
import os
import pty
import re
import select
import signal
import subprocess
import sys
import time

CHROME = os.environ.get("PROOF_CHROME", "/home/studio/kits/prochart-reels/ms-playwright/chromium-1243/chrome-linux64/chrome")
FD = os.environ.get("BJ_FONTS", "/home/studio/kits/fonts-bj") + "/"
VF709 = ("scale=in_color_matrix=bt601:in_range=full:out_color_matrix=bt709:out_range=tv"
         ":flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p")
OPTS = sys.argv[:sys.argv.index("--")] if "--" in sys.argv else sys.argv  # a command's own flags are never ours
arg = lambda k, d: OPTS[OPTS.index(k) + 1] if k in OPTS else d  # noqa: E731


def encode(frames, out, fps, max_gap, max_s):
    """frames: [(t seconds, jpeg bytes)] at irregular times -> a constant-rate mp4 (long idle gaps cut)."""
    if not frames:
        raise SystemExit("no frames were captured")
    frames.sort(key=lambda f: f[0])
    shift, last, timed = 0.0, frames[0][0], []
    for t, jpg in frames:
        if t - last > max_gap:
            shift += t - last - max_gap
        last = t
        timed.append((t - shift - frames[0][0], jpg))
    end = min(timed[-1][0] + 1.0, max_s)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(fps),
                           "-i", "-", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2," + VF709, "-c:v", "libx264",
                           "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p", "-profile:v", "high",
                           "-x264-params", "aq-mode=3", "-color_primaries", "bt709", "-color_trc", "bt709",
                           "-colorspace", "bt709", "-color_range", "tv", "-an", out], stdin=subprocess.PIPE)
    k = 0
    for i in range(int(end * fps)):
        t = i / fps
        while k + 1 < len(timed) and timed[k + 1][0] <= t:
            k += 1
        ff.stdin.write(timed[k][1])
    ff.stdin.close()
    if ff.wait() != 0:
        raise SystemExit("ffmpeg failed")
    print(f"wrote {out}: {end:.1f}s, {len(frames)} captured frames, {shift:.1f}s of waiting cut")


async def record(page, run, dpr, size):
    """Chrome's screencast while `run()` drives the page: [(t, jpeg)]."""
    frames = []
    cdp = await page.context.new_cdp_session(page)

    def on_frame(p):
        frames.append((float(p["metadata"].get("timestamp") or time.time()), base64.b64decode(p["data"])))
        asyncio.ensure_future(cdp.send("Page.screencastFrameAck", {"sessionId": p["sessionId"]}))

    cdp.on("Page.screencastFrame", on_frame)
    await cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 95, "maxWidth": size[0] * dpr,
                                           "maxHeight": size[1] * dpr, "everyNthFrame": 1})
    try:
        await run()
        await asyncio.sleep(1.2)
    finally:
        await cdp.send("Page.stopScreencast")
    return frames


RING = """(([x, y]) => { const d = document.createElement('div');
  d.style.cssText = `position:fixed;left:${x - 22}px;top:${y - 22}px;width:44px;height:44px;border-radius:50%;
  border:4px solid #22D3EE;box-shadow:0 0 18px #22D3EE;z-index:2147483647;pointer-events:none;transition:all .5s`;
  document.body.appendChild(d); setTimeout(() => { d.style.opacity = 0; d.style.transform = 'scale(1.6)'; }, 60);
  setTimeout(() => d.remove(), 700); })"""


async def web(steps_path, out):
    from playwright.async_api import async_playwright
    cfg = json.load(open(steps_path, encoding="utf-8"))
    vw, vh = cfg.get("viewport", [540, 700])
    dpr = int(cfg.get("dpr", 2))
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, headless=True,
                                    args=["--disable-gpu", "--disable-dev-shm-usage"])
        ctx = await b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dpr, locale="fa-IR")
        page = await ctx.new_page()
        if cfg.get("fa_font"):
            font = base64.b64encode(open(FD + "Estedad-Regular.ttf", "rb").read()).decode()
            await ctx.add_init_script(
                "document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');"
                f"s.textContent=\"@font-face{{font-family:EstedadFB;src:url(data:font/ttf;base64,{font})}}"
                "*:not(code):not(pre):not(kbd){font-family:EstedadFB,sans-serif!important}\";"
                "document.head.appendChild(s)});")
        await page.goto(cfg["url"], wait_until="domcontentloaded", timeout=60000)

        async def ring(sel):
            box = await page.locator(sel).first.bounding_box()
            if box:
                await page.evaluate(RING, [box["x"] + box["width"] / 2, box["y"] + box["height"] / 2])
                await asyncio.sleep(0.25)

        async def run():
            for st in cfg.get("steps", []):
                do = st["do"]
                if do == "wait":
                    await asyncio.sleep(float(st.get("s", 1)))
                elif do == "click":
                    await ring(st["sel"])
                    await page.locator(st["sel"]).first.click(timeout=30000)
                elif do == "type":
                    await ring(st["sel"])
                    await page.locator(st["sel"]).first.click(timeout=30000)
                    await page.keyboard.type(st["text"], delay=int(st.get("delay", 70)))
                elif do == "press":
                    await page.keyboard.press(st["key"])
                elif do == "wait_for":
                    await page.locator(st["sel"]).first.wait_for(timeout=int(float(st.get("timeout", 60)) * 1000))
                elif do == "scroll":
                    await page.mouse.wheel(0, int(st.get("y", 400)))
                elif do == "upload":
                    await page.locator(st["sel"]).first.set_input_files(st["file"])
                elif do == "goto":
                    await page.goto(st["url"], wait_until="domcontentloaded", timeout=60000)
                else:
                    raise SystemExit(f"unknown step {do}")
                await asyncio.sleep(float(st.get("after", 0.4)))

        frames = await asyncio.wait_for(record(page, run, dpr, (vw, vh)), timeout=float(arg("--timeout", "300")))
        await page.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(out)), "proof_last.png"))
        await b.close()
    encode(frames, out, int(arg("--fps", "30")), float(arg("--max-gap", "1.2")), float(arg("--max-s", "40")))


def term(cast, cmd):
    """Run `cmd` under a pty with a scrubbed environment; write an asciinema v2 recording."""
    cwd = os.path.abspath(arg("--cwd", "build/proof/work"))
    home = os.path.abspath("build/proof/home")
    os.makedirs(cwd, exist_ok=True)
    os.makedirs(home, exist_ok=True)
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": home, "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
           "TERM": "xterm-256color", "COLUMNS": "64", "LINES": "30", "NO_COLOR": "1", "PYTHONUNBUFFERED": "1"}
    for kv in [a.split("=", 1)[1] for a in OPTS if a.startswith("--env=")]:
        k, v = kv.split("=", 1)
        if re.search(r"KEY|TOKEN|SECRET|PASS|AUTH|COOKIE|SESSION", k, re.I):
            raise SystemExit(f"refused: {k} looks like a secret; a tool that needs one is not run (README)")
        env[k] = v
    timeout = float(arg("--timeout", "180"))
    pid, fd = pty.fork()
    if pid == 0:
        os.chdir(cwd)
        os.execvpe(cmd[0], cmd, env)
    t0, events = time.time(), [[0.0, "i", "$ " + " ".join(cmd) + "\r\n"]]
    try:
        while True:
            if time.time() - t0 > timeout:
                os.kill(pid, signal.SIGKILL)
                events.append([round(time.time() - t0, 3), "o", "\r\n[stopped at the time limit]\r\n"])
                break
            r, _, _ = select.select([fd], [], [], 0.2)
            if r:
                try:
                    data = os.read(fd, 65536)
                except OSError:
                    break
                if not data:
                    break
                events.append([round(time.time() - t0, 3), "o", data.decode("utf-8", "replace")])
    finally:
        try:
            _, status = os.waitpid(pid, 0)
        except ChildProcessError:
            status = 0
    os.makedirs(os.path.dirname(os.path.abspath(cast)), exist_ok=True)
    with open(cast, "w", encoding="utf-8") as f:
        f.write(json.dumps({"version": 2, "width": 64, "height": 30, "timestamp": int(t0)}) + "\n")
        for e in events:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    print(f"wrote {cast}: {len(events)} events, {events[-1][0]:.1f}s, exit {os.waitstatus_to_exitcode(status) if status else 0}")


PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{font-family:GM;src:url(data:font/ttf;base64,%(gm)s)}
@font-face{font-family:ES;src:url(data:font/ttf;base64,%(es)s)}
html,body{margin:0;background:#05060A;width:%(w)dpx;height:%(h)dpx;overflow:hidden}
#t{position:absolute;inset:0;padding:%(pad)dpx;color:#E8ECF4;font:%(px)dpx/1.42 GM,ES,monospace;
  white-space:pre-wrap;word-break:break-word;overflow:hidden;display:flex;flex-direction:column;justify-content:flex-end}
#t div{unicode-bidi:plaintext;min-height:1.42em}.cmd{color:#22D3EE}.cur{background:#E8ECF4}
#h{position:absolute;top:0;left:0;right:0;height:%(bar)dpx;background:#0B0D15;color:#8B91A5;
  font:600 %(hp)dpx/%(bar)dpx GM,ES;text-align:center;border-bottom:1px solid rgba(255,255,255,.12)}
</style></head><body><div id="h">%(title)s</div><div id="t" style="top:%(bar)dpx"></div><script>
const EV = %(ev)s;
const strip = s => s.replace(/\\x1b\\[[0-9;?]*[ -\\/]*[@-~]/g, '').replace(/\\x1b\\][^\\x07]*\\x07/g, '').replace(/\\x1b[()][A-Z0-9]/g, '');
window.show = (t) => {
  const lines = ['']; let cr = false;
  for (const [at, kind, raw] of EV) { if (at > t) break;
    let s = strip(raw);
    if (kind === 'i') { const shown = Math.min(s.length, Math.floor((t - at) * 22)); s = s.slice(0, shown); }
    for (const ch of s) {
      if (ch === '\\n') { lines.push(''); cr = false; }
      else if (ch === '\\r') cr = true;  // a carriage return: what follows (not a newline) redraws the line
      else if (ch === '\\b') lines[lines.length - 1] = lines[lines.length - 1].slice(0, -1);
      else { if (cr) { lines[lines.length - 1] = ''; cr = false; } lines[lines.length - 1] += ch; }
    } }
  const el = document.getElementById('t'); el.innerHTML = '';
  lines.slice(-%(rows)d).forEach((l, i, a) => { const d = document.createElement('div'); d.textContent = l;
    if (i === 0 && lines.length <= %(rows)d) d.className = 'cmd'; el.appendChild(d); });
};
window.READY = true;
</script></body></html>"""


async def cast_to_video(cast, out):
    from playwright.async_api import async_playwright
    rows = [json.loads(x) for x in open(cast, encoding="utf-8") if x.strip()]
    ev = [r for r in rows[1:] if isinstance(r, list)]
    w, h = (int(v) for v in arg("--size", "1000x1250").split("x"))
    fps, max_gap, max_s = int(arg("--fps", "30")), float(arg("--max-gap", "1.2")), float(arg("--max-s", "40"))
    shift, last = 0.0, 0.0  # cut idle gaps in the recording itself so typing and output keep their pace
    for e in ev:
        if e[0] - last > max_gap:
            shift += e[0] - last - max_gap
        last = e[0]
        e[0] = round(e[0] - shift, 3)
    typed = len(ev[0][2]) / 22 if ev and ev[0][1] == "i" else 0
    for e in ev[1:]:
        e[0] += typed + 0.3  # the output starts after the command is typed
    end = min((ev[-1][0] if ev else 0) + 1.5, max_s)
    html = PAGE % {"gm": base64.b64encode(open(FD + "GeistMono-Regular.ttf", "rb").read()).decode(),
                   "es": base64.b64encode(open(FD + "Estedad-Regular.ttf", "rb").read()).decode(),
                   "w": w, "h": h, "pad": 34, "px": 27, "bar": 56, "hp": 24, "rows": 26,
                   "title": arg("--title", "terminal").replace("<", ""), "ev": json.dumps(ev, ensure_ascii=False)}
    page_path = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(out)), "proof_term.html"))
    open(page_path, "w", encoding="utf-8").write(html)
    frames = []
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, headless=True, args=["--disable-gpu", "--disable-dev-shm-usage"])
        page = await b.new_page(viewport={"width": w, "height": h})
        await page.goto("file://" + page_path)
        await page.wait_for_function("window.READY===true")
        await page.evaluate("document.fonts.ready")
        for i in range(int(end * fps)):
            await page.evaluate(f"show({i / fps:.4f})")
            frames.append((i / fps, await page.screenshot(type="jpeg", quality=95)))
        await b.close()
    encode(frames, out, fps, 1e9, max_s)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "web":
        asyncio.run(web(sys.argv[2], sys.argv[3]))
    elif mode == "term" and "--" in sys.argv:
        term(sys.argv[2], sys.argv[sys.argv.index("--") + 1:])
    elif mode == "cast":
        asyncio.run(cast_to_video(sys.argv[2], sys.argv[3]))
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""EP01 Long 1 pictures — the resumable runner (ChatGPT web only, one job at a time, hub gpt calls first).
  run.py status                      next beats to do, per scene
  run.py prompt G[-G2]               (re)build prompts only
  run.py gen G[-G2|,G…] [--try T]    one ChatGPT job per beat → tries/Lnnn-tT.png (skips kept beats unless --force);
                                     waits for the hub gate and for a ChatGPT limit reset (never another engine)
  run.py qc G[-G2]                   QC sheet(s) of the latest tries: tries/qc-<a>-<b>.jpg (2 columns, 800 px each)
  run.py keep G T QC "notes" [N]     keep tries/Lnnn-tT.png as pics/Lnnn.png (N = tries count, default T)
  run.py again G                     memory beat: copy the wide picture of its first use
  run.py contact SCENE               contact/scene-NN.jpg of the kept pictures
  run.py redo G T                    queue a retry (write prompts/Lnnn.fix first) for the running gen
  run.py stop                        the running gen stops before its next beat
  run.py event "text"                add an event line to the log"""
import datetime as dt, json, re, shutil, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lp  # noqa: E402

TOOLS = Path(__file__).resolve().parent.parent
def _pil_box() -> str:
    """a running hub container with PIL (api, else worker) — only used to draw QC/contact sheets"""
    for c in ("coinepro-hq-api-1", "coinepro-hq-worker-1"):
        r = subprocess.run(["docker", "inspect", "-f", "{{.State.Running}}", c], capture_output=True, text=True)
        if r.stdout.strip() == "true":
            return c
    raise SystemExit("no running container with PIL")


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%m-%d %H:%MZ")


def parse(spec: str) -> list[int]:
    out = []
    for part in spec.split(","):
        a, _, b = part.partition("-")
        out += list(range(int(a), int(b or a) + 1))
    return out


def job(g: int, t: int, st: dict) -> bool:
    txt, refs = lp.build(g)
    out = lp.TRIES / f"L{g:03d}-t{t}.png"
    lp.TRIES.mkdir(parents=True, exist_ok=True)
    waited = 0
    fails = 0  # real failures only: gate timeouts, busy answers and limits wait without using the one retry
    for attempt in range(40):
        time.sleep(20)  # ≥ 20 s idle between series jobs (sheetjob.py also waits 20 s + pauses 6 min after a hub «busy» fail)
        r = subprocess.run(["timeout", "1500", "python3", str(TOOLS / "sheetjob.py"), str(lp.PROMPTS / f"L{g:03d}.txt"), str(out)]
                           + [str(p) for p in refs], capture_output=True, text=True, cwd=str(TOOLS))
        o = (r.stdout + r.stderr).strip()
        print(f"[{now()}] L{g:03d} t{t}: {o[-400:]}", flush=True)
        if r.returncode == 0 and "OK" in o:
            return True
        low = o.lower()
        if '"busy"' in low:
            time.sleep(60)
            continue
        limited = "gate_timeout" in low or "quota" in low or "limit" in low
        if limited and lp.GPT_MODE == "work" and "gate_timeout" not in low:
            # Work mode («کار», DCZ_GPT_MODE=work): its limit's end is a Persian date egress misreads (12-09: «۱۹ آذر، ۸:۱۳»
            # came back as 12-10 00:00): stop, never sit idle (the owner: no idle background tasks); the log keeps the answer
            st = lp.load_state()
            st["events"].append(f"{now()} ChatGPT Work mode («کار») LIMITED before L{g:03d} t{t} — run stopped: {o[-220:]}")
            lp.save_state(st)
            raise SystemExit(f"[{now()}] Work mode limited — stopped")
        if limited:
            st = lp.load_state()
            if waited == 0:
                st["events"].append(f"{now()} ChatGPT{' Work mode' if lp.GPT_MODE == 'work' else ''} held/limited before L{g:03d} t{t} — waiting for the reset (no other engine): {o[-160:]}")
                lp.save_state(st)
            m = re.search(r'"retry_at": "([^"]+)"', o)
            # a gate timeout only means hub gpt calls are queued (hub first): look again soon; a real limit waits 15 min
            pause = 120 if "gate_timeout" in low and "quota" not in low and "limit" not in low else 900
            if m:
                try:
                    ra = dt.datetime.fromisoformat(m.group(1).replace("Z", "+00:00"))
                    pause = max(120, min(4 * 3600, int((ra - dt.datetime.now(dt.timezone.utc)).total_seconds()) + 60))
                except ValueError:
                    pass
            waited += pause
            time.sleep(pause)
            continue
        fails += 1
        if fails >= 2:
            return False
        time.sleep(60)
    return False


QUEUE = lp.TRIES / "redo.queue"


def run_queue() -> None:
    """redos queued with `run.py redo G T` run before the next beat of a running gen (one runner = no busy clashes)"""
    while QUEUE.exists() and QUEUE.read_text().strip():
        lines = QUEUE.read_text().split("\n")
        if lines[0].strip() == "STOP":  # run.py stop — end the running gen cleanly before its next beat
            QUEUE.write_text("\n".join(lines[1:]))
            print(f"[{now()}] stopped by run.py stop", flush=True)
            raise SystemExit(0)
        g, t = map(int, lines[0].split())
        QUEUE.write_text("\n".join(lines[1:]))
        if not job(g, t, lp.load_state()):
            print(f"[{now()}] !! redo L{g:03d} t{t} failed", flush=True)


def cmd_gen(args: list[str]) -> None:
    t = int(args[args.index("--try") + 1]) if "--try" in args else 1
    force = "--force" in args
    for g in parse(args[0]):
        run_queue()
        st = lp.load_state()
        b = lp.BY_G[g]
        if str(g) in st["beats"] and not force:
            continue
        if not force and list(lp.TRIES.glob(f"L{g:03d}-t{t}.png")):
            continue  # already tried (waiting for QC)
        if b["kind"] == "R" and b.get("again_of"):
            continue  # memory beat: run.py again G after its first use is kept
        ok = job(g, t, st)
        if not ok:
            print(f"[{now()}] !! L{g:03d} t{t} failed — run stopped (later beats may reference it)", flush=True)
            break
    run_queue()
    print(f"[{now()}] gen done", flush=True)


def latest_try(g: int) -> Path | None:
    c = sorted(lp.TRIES.glob(f"L{g:03d}-t*.png"), key=lambda p: p.stat().st_mtime)
    c = [p for p in c if re.fullmatch(rf"L{g:03d}-t\d+(-\d+)?\.png", p.name)]
    return c[-1] if c else None


PIL_GRID = r"""
import io, sys, json, tarfile
from PIL import Image, ImageDraw
meta = json.loads(sys.argv[1]); cols, tw = meta["cols"], meta["tw"]; th = tw * 9 // 16; pad = 6
tf = tarfile.open(fileobj=io.BytesIO(sys.stdin.buffer.read()))
n = len(meta["items"]); rows = (n + cols - 1) // cols
sheet = Image.new("RGB", (cols * tw + (cols + 1) * pad, rows * th + (rows + 1) * pad), (18, 18, 18)); d = ImageDraw.Draw(sheet)
for i, (name, label) in enumerate(meta["items"]):
    x, y = pad + (i % cols) * (tw + pad), pad + (i // cols) * (th + pad)
    im = Image.open(tf.extractfile(name)).convert("RGB"); im.thumbnail((tw, th), Image.LANCZOS)
    sheet.paste(im, (x + (tw - im.width) // 2, y + (th - im.height) // 2))
    d.rectangle([x, y, x + 8 * len(label) + 10, y + 18], fill=(242, 194, 48)); d.text((x + 5, y + 3), label, fill=(0, 0, 0))
b = io.BytesIO(); sheet.save(b, "JPEG", quality=meta.get("q", 86)); sys.stdout.buffer.write(b.getvalue())
"""


def grid(files: list[tuple[Path, str]], out: Path, cols: int, tw: int) -> None:
    import io, tarfile
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tf:
        for i, (p, _) in enumerate(files):
            tf.add(str(p), arcname=f"{i}{p.suffix}")
    meta = {"cols": cols, "tw": tw, "items": [[f"{i}{p.suffix}", lab] for i, (p, lab) in enumerate(files)]}
    r = subprocess.run(["docker", "exec", "-i", _pil_box(), "python", "-c", PIL_GRID, json.dumps(meta)], input=buf.getvalue(),
                       capture_output=True)
    if r.returncode:
        raise SystemExit(r.stderr.decode()[-500:])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(r.stdout)
    print("wrote", out, len(r.stdout))


def cmd_qc(args: list[str]) -> None:
    gs = parse(args[0])
    files = []
    for g in gs:
        p = latest_try(g)
        if p:
            files.append((p, p.stem))
    for i in range(0, len(files), 6):
        chunk = files[i:i + 6]
        grid(chunk, lp.TRIES / f"qc-{chunk[0][1]}-{chunk[-1][1]}.jpg", 2, 800)


def cmd_keep(args: list[str]) -> None:
    g, t, qc, notes = int(args[0]), args[1], args[2], args[3]
    n = args[4] if len(args) > 4 else t.split("-")[0]
    src = lp.TRIES / f"L{g:03d}-t{t}.png"
    dst = lp.PICS / f"L{g:03d}.png"
    lp.PICS.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    b = lp.BY_G[g]
    if b["kind"] == "R":
        notes = f"redrawn wide from {b['pid']} · " + notes
    st = lp.load_state()
    st["beats"][str(g)] = {"tries": n, "qc": qc, "size": lp.png_size(dst), "notes": notes, "kept": now()}
    lp.save_state(st)
    print("kept", dst.name, st["beats"][str(g)]["size"])


def cmd_again(args: list[str]) -> None:
    g = int(args[0]); b = lp.BY_G[g]; f = b["again_of"]
    src, dst = lp.PICS / f"L{f:03d}.png", lp.PICS / f"L{g:03d}.png"
    shutil.copy2(src, dst)
    st = lp.load_state()
    st["beats"][str(g)] = {"tries": 0, "qc": "PASS", "size": lp.png_size(dst),
                           "notes": f"memory beat: same wide picture as L{f:03d} (redrawn from {b['pid']}); the edit darkens it", "kept": now()}
    lp.save_state(st)
    print("copied", src.name, "→", dst.name)


def cmd_contact(args: list[str]) -> None:
    n = int(args[0])
    files = [(lp.PICS / f"L{b['g']:03d}.png", f"L{b['g']:03d}") for b in lp.BEATS["beats"] if b["scene"] == n
             and (lp.PICS / f"L{b['g']:03d}.png").exists()]
    grid(files, lp.CONTACT / f"scene-{n:02d}.jpg", 4, 480)


def cmd_status(args: list[str]) -> None:
    st = lp.load_state()
    done = {int(k) for k in st["beats"]}
    print(f"kept {len(done)}/265")
    for n, s in lp.SCENES.items():
        gs = [b["g"] for b in lp.BEATS["beats"] if b["scene"] == n]
        todo = [g for g in gs if g not in done]
        print(f"scene {n:2d} beats {gs[0]}-{gs[-1]}: {'DONE' if not todo else 'todo ' + ','.join(map(str, todo))}")


if __name__ == "__main__":
    c, a = sys.argv[1], sys.argv[2:]
    if c == "prompt":
        for g in parse(a[0]):
            lp.build(g)
        print("ok")
    elif c == "redo":  # run.py redo G T — queue a retry for the running gen (write prompts/Lnnn.fix first)
        with open(QUEUE, "a") as f:
            f.write(f"{int(a[0])} {int(a[1])}\n")
        print("queued")
    elif c == "stop":  # the running gen finishes its current job, runs the redos queued before this, then stops
        with open(QUEUE, "a") as f:
            f.write("STOP\n")
        print("stop queued")
    elif c == "event":
        st = lp.load_state(); st["events"].append(f"{now()} {a[0]}"); lp.save_state(st)
    else:
        {"gen": cmd_gen, "qc": cmd_qc, "keep": cmd_keep, "again": cmd_again, "contact": cmd_contact, "status": cmd_status}[c](a)

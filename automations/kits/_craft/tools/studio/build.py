#!/usr/bin/env python3
"""A series' long: the ONE-COMMAND BUILD run by the session itself, detached (the engine is data-driven
(direction.json), so the kit's scripts make the film with no model in the loop). Stdlib only. Run in the work folder
(the one holding build/, which holds a copy of the engine: engine/* + engine/tools/*).
The venvs and the ASR model: $CRAFT_PY (render venv), $CRAFT_ASR_PY (faster-whisper venv), $CRAFT_ASR_MODEL (model
snapshot dir); the defaults are the host's shared ones below. The QC gate runs pics.py beside this file.

    python3 -I KIT/tools/build.py --detach            start the whole chain in the background, return at once
    python3 -I KIT/tools/build.py --detach --from audio   start again from a step (asr prep episode audio mixcheck
                                                      render cuts); the steps before it are kept as they are
    python3 -I KIT/tools/build.py --detach --only cuts    one step alone (e.g. the cuts again after a direction fix)
    python3 -I KIT/tools/build.py --wait [--max 3000] follow it (prints the new log lines; exit 0 done, 1 failed,
                                                      3 still running: end the turn and wait again next turn)
    python3 -I KIT/tools/build.py --status            one line: the step, running/done/failed, the last log line
    python3 -I KIT/tools/build.py --stop              stop it

The chain (in build/, every step nice'd; the render holds the workspace's render lock, ONE render at a time):
  asr       tools/run_asr.py            build/asr_raw.json (word times of every voice line)
  prep      prep_assets.py --check-cutouts   assets/stills, qc/cut_check
  episode   build_episode.py            episode_long.json (timeline, captions, cards, HUD, FX)
  audio     build_audio.py              build/mix.wav (-14 LUFS) + the CRACKLE gates (voice bursts, hard cuts, mix)
  mixcheck  tools/check_mix_asr.py      every line heard in the final mix, in order
  render    engine.py --render-full --clean   out/long.mp4, out/long_1440.mp4, chapters, thumbnail, qc/sheet.jpg
  cuts      cuts.py                     ../cuts/: the reel + 3 promo Shorts (9:16) with covers + their gates
A failed step stops the chain; its log says why (a gate's own words). Fix, then `--detach --from <step>`.
⟨2026-12-06⟩ THE PICTURE QC GATE (owner: hands in odd places reached a published long): `--detach` first runs
`pics.py qc --gate film` (prep/episode/render) or `--gate all` (the cuts too) and refuses to start while a picture the
build needs failed the hub's QC or was not looked at yet. Redo the failed ones; never build around them.
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

PY = os.environ.get("CRAFT_PY", "/home/studio/kits/prochart-reels/venv-render/bin/python")
ASR = os.environ.get("CRAFT_ASR_PY", "/home/studio/kits/prochart-reels/asr/venv/bin/python")
MODEL = os.environ.get("CRAFT_ASR_MODEL") or (
    "/home/studio/kits/prochart-reels/asr/models/models--Systran--faster-whisper-large-v3/snapshots/"
    "edaa852ec7e145841d8ffdb056a99866b5f0a478")
STEPS = [
    ("asr", [ASR, "-I", "tools/run_asr.py", MODEL]),
    ("prep", [PY, "-I", "prep_assets.py", "--check-cutouts"]),
    ("episode", [PY, "-I", "build_episode.py"]),
    ("audio", [PY, "-I", "build_audio.py"]),
    ("mixcheck", [ASR, "-I", "tools/check_mix_asr.py", MODEL]),
    ("render", [PY, "-I", "engine.py", "--render-full", "--clean"]),
    ("cuts", [PY, "-I", "cuts.py"]),
]
NAMES = [s[0] for s in STEPS]
BUILD = Path("build")
STATE_DIR = BUILD / ".build"
STATE, LOG = STATE_DIR / "state.json", STATE_DIR / "log.txt"


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def read_state() -> dict:
    try:
        return json.loads(STATE.read_text())
    except (OSError, ValueError):
        return {}


def write_state(**kw) -> None:
    st = {**read_state(), **kw}
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, indent=1))
    tmp.replace(STATE)


def alive(pid) -> bool:
    try:
        os.kill(int(pid), 0)
        return True
    except (OSError, TypeError, ValueError):
        return False


def say(line: str) -> None:
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{now()} {line}\n")


def chain(steps: list[str]) -> int:
    """Run the steps in build/ (the detached child)."""
    os.chdir(BUILD)
    global STATE_DIR, STATE, LOG
    STATE_DIR, STATE, LOG = Path(".build"), Path(".build/state.json"), Path(".build/log.txt")
    for name in steps:
        cmd = dict(STEPS)[name]
        write_state(step=name, status="running", step_started=now())
        say(f"=== {name}: {' '.join(cmd[2:3])}")
        t0 = time.time()
        with open(LOG, "a", encoding="utf-8") as out:
            rc = subprocess.call(["nice", "-n", "10", *cmd], stdout=out, stderr=subprocess.STDOUT,
                                 stdin=subprocess.DEVNULL)
        say(f"=== {name}: exit {rc} after {int(time.time() - t0)} s")
        if rc:
            write_state(status="failed", failed_step=name, rc=rc, ended=now())
            say(f"BUILD FAILED at {name}: read the lines above (a gate names what to fix), then --detach --from {name}")
            return rc
    write_state(status="done", step=steps[-1], ended=now())
    say("BUILD DONE: " + " ".join(steps))
    return 0


def detach(steps: list[str]) -> int:
    if not (BUILD / "direction.json").exists() or not (BUILD / "engine.py").exists():
        print("build.py: run in the work folder; build/ must hold KIT/engine/* and direction.json", file=sys.stderr)
        return 2
    st = read_state()
    if st.get("status") == "running" and alive(st.get("pid")):
        print(f"build.py: a build is already running (pid {st['pid']}, step {st.get('step')})", file=sys.stderr)
        return 4
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    say(f"start: {' '.join(steps)}")
    proc = subprocess.Popen([sys.executable, "-I", os.path.abspath(__file__), "--chain", ",".join(steps)],
                            stdin=subprocess.DEVNULL, stdout=open(LOG, "a"), stderr=subprocess.STDOUT,  # noqa: SIM115
                            start_new_session=True, cwd=os.getcwd())
    write_state(pid=proc.pid, status="running", steps=steps, started=now(), ended=None, failed_step=None, rc=None,
                offset=LOG.stat().st_size)
    print(f"build.py: started (pid {proc.pid}): {' '.join(steps)}. Follow: build.py --wait")
    return 0


def wait(max_s: int) -> int:
    end = time.time() + max_s
    while True:
        st = read_state()
        off = int(st.get("offset") or 0)
        try:
            with open(LOG, "rb") as f:
                f.seek(off)
                chunk = f.read()
        except OSError:
            chunk = b""
        cut = chunk.rfind(b"\n") + 1
        if cut:
            sys.stdout.write(chunk[:cut].decode("utf-8", "replace")[-6000:])
            sys.stdout.flush()
            write_state(offset=off + cut)
        st = read_state()
        if st.get("status") == "running" and not alive(st.get("pid")):
            write_state(status="failed", failed_step=st.get("step"), ended=now(), rc="died")
            st = read_state()
        if st.get("status") != "running":
            print(f"BUILD_STATUS={st.get('status')} step={st.get('failed_step') or st.get('step')}")
            return 0 if st.get("status") == "done" else 1
        if time.time() >= end:
            print(f"BUILD_STATUS=running step={st.get('step')} (exit 3: end the turn, --wait again next turn)")
            return 3
        time.sleep(20)


def main() -> int:
    a = sys.argv[1:]
    if "--chain" in a:
        return chain(a[a.index("--chain") + 1].split(","))
    if "--status" in a:
        st = read_state()
        try:
            last = LOG.read_text("utf-8").strip().splitlines()[-1]
        except (OSError, IndexError):
            last = ""
        print(f"{st.get('status', 'never started')} step={st.get('failed_step') or st.get('step')} | {last[:200]}")
        return 0
    if "--stop" in a:
        st = read_state()
        if alive(st.get("pid")):
            os.killpg(int(st["pid"]), signal.SIGTERM)
        write_state(status="stopped", ended=now())
        print("stopped")
        return 0
    if "--wait" in a:
        mx = int(a[a.index("--max") + 1]) if "--max" in a else 3000
        return wait(mx)
    if "--detach" in a:
        steps = NAMES
        if "--from" in a:
            steps = NAMES[NAMES.index(a[a.index("--from") + 1]):]
        if "--only" in a:
            steps = [a[a.index("--only") + 1]]
        if any(s not in NAMES for s in steps):
            print(f"steps: {' '.join(NAMES)}", file=sys.stderr)
            return 2
        film = any(s in ("asr", "prep", "episode", "audio", "mixcheck", "render") for s in steps)
        scope = "all" if "cuts" in steps else ("film" if film else "")
        if scope:
            g = subprocess.run([sys.executable, "-I", str(Path(__file__).resolve().parent / "pics.py"), "qc",
                                "--gate", scope], capture_output=True, text=True)
            print((g.stdout or "").strip()[-1500:])
            if g.returncode:
                print("NOT STARTED: the picture QC gate is closed (above).", file=sys.stderr)
                return 2
        return detach(steps)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())

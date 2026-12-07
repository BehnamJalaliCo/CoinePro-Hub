#!/usr/bin/env python3
"""THE PICTURE QC of a series' longs (stdlib only; run on a timer, every 3 minutes, as the hub user).

⟨2026-12-06⟩ The owner: in a published long, hands sat in odd, unnatural places; a bad picture found after the render
costs the whole build. So every picture is looked at by a second pair of eyes THE MOMENT IT LANDS, before anyone
builds on it: this pass shows each new picture of an open long (its folder's pics/NNN.png, vNNN.png, cover_*.png) to
Claude (Opus 5.5, Read only) with a defects checklist (hands, limbs, bodies, faces, text, a prop the shot does not
name, glitches) and writes the verdict, bound to the file's sha256, into the long's build/pics_qc.json:
    {"001": {"sha": "…", "ok": false, "problems": ["…"], "at": "…", "model": "…"}}
A picture that fails is marked `redo` in the long's ledger at once (`pics.py redo NNN "QC: …"`), so the session asks
it again with the fix; a redrawn picture has a new sha and is looked at again. The session's own look stays (README:
LOOK at it); `pics.py done` refuses a picture this QC failed, `pics.py status` lists the failures, and
`build.py --detach` refuses to start while any picture it needs is unchecked or failed (`pics.py qc --gate`).

    pic_qc.py                    one pass (the timer)
    pic_qc.py --dry-run          list what would be looked at; nothing called, nothing written
    pic_qc.py --only <work>      limit the pass to one long (its work folder's name)
    pic_qc.py --max 8            at most this many pictures this pass (default BUDGET)
Off: `$PICQC_OFF_KEY` (default pic_qc) in owner.settings.flows_off. Never prints a cookie, a token or a password.

Configuration (environment; the defaults are the hub's shared infrastructure):
    CRAFT_WORKSPACE      the workspace holding the work folders (default /home/studio/hq-workspace)
    CRAFT_WORK_GLOB      the work folders' glob in it (default W-*); CRAFT_WORK_RE their name (default W-\\d{6,12})
    CRAFT_PICS           the pics.py the studio user runs (default: studio/pics.py beside this file)
    CRAFT_STUDIO_USER    the user owning the work folders (default studio; reached with sudo -n -u)
    PICQC_HOME           the folder of the lock file pic-qc.lock (default /home/Hub/sites)
    PICQC_OFF_KEY        the flows_off key that turns the pass off (default pic_qc)
    PICQC_PG             the Postgres container read for the off switch (default coinepro-hq-postgres-1)
    PICQC_STYLE_FILE     a text file whose words replace the checklist's style description (the series' look)
    CLAUDE_BIN           the Claude Code binary (default /home/Hub/.local/bin/claude)
    OPENBAO_ADDR         the OpenBao address (default http://127.0.0.1:8200)
    OPENBAO_TOKEN_FILE   the host's OpenBao token file (default /home/Hub/.secrets/openbao-admin.token)
The model is claude-opus-5-5 (never a Fable model).
"""
from __future__ import annotations

import argparse
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

PG = os.environ.get("PICQC_PG", "coinepro-hq-postgres-1")
HOME = Path(os.environ.get("PICQC_HOME", "/home/Hub/sites"))
LOCK = HOME / "pic-qc.lock"
WORKSPACE = Path(os.environ.get("CRAFT_WORKSPACE", "/home/studio/hq-workspace"))
# the kit's live copy, the session's own (readable by the studio user)
PICS = Path(os.environ.get("CRAFT_PICS") or Path(__file__).resolve().parent / "studio" / "pics.py")
STUDIO = os.environ.get("CRAFT_STUDIO_USER", "studio")
WORK_GLOB = os.environ.get("CRAFT_WORK_GLOB", "W-*")
OFF_KEY = os.environ.get("PICQC_OFF_KEY", "pic_qc")
MODEL = "claude-opus-5-5"  # (owner: never a Fable model)
CLAUDE = os.environ.get("CLAUDE_BIN", "/home/Hub/.local/bin/claude")
BUDGET = 16  # pictures a pass (4 calls of 4; a pass fits in the 3-minute beat)
PER_CALL = 4
MAX_AGE_H = 96  # a ledger untouched this long is a closed long: not looked at
NAME = re.compile(r"^(?:v?\d{3}|cover_(?:reel|promo[1-3]))$")
REF = re.compile("^(?:" + os.environ.get("CRAFT_WORK_RE", r"W-\d{6,12}") + ")$")
OFF_KEY_OK = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")  # (the key goes into SQL text: a plain name only)

# the series' look, as the checklist describes it (PICQC_STYLE_FILE replaces it)
STYLE = ("a premium 2D cartoon: white smooth round\ncartoon heads with no nose, big round eyes, plain white cartoon hands "
         "(simplified cartoon hands are FINE)")

CHECKLIST = """You are the PICTURE QC of an animated story channel. The style is {style}. Read each
image file listed below with the Read tool and look at it closely, at full attention, one by one. Flag ONLY clear
defects a viewer would notice:
- HANDS: a hand bent or twisted unnaturally; a hand in an odd or impossible place (growing out of a body or a face,
  through an object or another person, detached or floating, on the wrong side of the body, a hand where the arm
  cannot reach); two hands on one arm or three hands on one person; fingers fused, doubled or melted so it reads wrong;
- ARMS, LEGS, BODIES: an extra or missing limb, an impossible joint, a body merged into another body or into
  furniture, a person broken or cut in a way that makes no sense;
- FACES: distorted, doubled, melted, eyes or mouth misplaced;
- ANY text, letters, numbers, logo or watermark anywhere;
- an object in someone's hand that the shot line does not name (only when a shot line is given);
- obvious rendering glitches: smears, a duplicated object or person that makes no sense, a broken perspective that
  jumps out.
Do NOT flag the cartoon style itself, taste, composition, colour, or anything you are not sure about.
Images:
{items}
Answer with ONLY a JSON array (no prose, no code fence), one object per image, in the same order:
[{{"id": "<the id>", "ok": true or false, "problems": ["<short English: what is wrong and where in the picture>"]}}]"""


# The workshop's Claude accounts (the same tokens the hub hands a workshop's Claude Code job: kv/claude-runtime/
# oauth-2 = the second subscription, oauth = the main one), read from the hub's OpenBao with the host's admin token
# like the other host scripts (hz.sh); kept in this process only, never printed nor written.
BAO = os.environ.get("OPENBAO_ADDR", "http://127.0.0.1:8200").rstrip("/") + "/v1/kv/data/claude-runtime/"
BAO_TOKEN = Path(os.environ.get("OPENBAO_TOKEN_FILE", "/home/Hub/.secrets/openbao-admin.token"))
ACCOUNTS = ("oauth-2", "oauth")
_tokens: list[str] = []


def tokens() -> list[str]:
    if not _tokens:
        import urllib.request
        for name in ACCOUNTS:
            try:
                req = urllib.request.Request(BAO + name, headers={"X-Vault-Token": BAO_TOKEN.read_text().strip()})
                with urllib.request.urlopen(req, timeout=20) as r:
                    tok = str(((json.loads(r.read()).get("data") or {}).get("data") or {}).get("token") or "")
            except (OSError, ValueError):
                tok = ""
            if tok:
                _tokens.append(tok)
    return _tokens


def style() -> str:
    """The checklist's description of the series' look: PICQC_STYLE_FILE's words, else STYLE."""
    f = os.environ.get("PICQC_STYLE_FILE")
    try:
        got = " ".join(Path(f).read_text("utf-8").split()) if f else ""
    except OSError:
        got = ""
    return got or STYLE


def log(msg: str) -> None:
    print(f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ} {msg}", flush=True)


def run(cmd: list[str], stdin: bytes | None = None, timeout: int = 120, cwd: str | None = None,
        env: dict | None = None):
    return subprocess.run(cmd, input=stdin, capture_output=True, timeout=timeout, cwd=cwd, env=env)


def tail(b: bytes | None, n: int = 2) -> str:
    lines = [ln for ln in (b or b"").decode("utf-8", "replace").splitlines() if ln.strip()]
    return " / ".join(ln.strip()[:200] for ln in lines[-n:])


def off() -> bool:
    if not OFF_KEY_OK.match(OFF_KEY):
        return True  # (a key that is not a plain name: stay off rather than build SQL from it)
    r = run(["docker", "exec", PG, "psql", "-U", "postgres", "-d", "hq", "-X", "-At", "-c",
             f"SELECT coalesce('{OFF_KEY}' = ANY(flows_off), false) FROM owner.settings WHERE id = 1"], timeout=60)
    return r.returncode == 0 and r.stdout.decode().strip() == "t"


def studio(*args: str, stdin: bytes | None = None, timeout: int = 60):
    return run(["sudo", "-n", "-u", STUDIO, *args], stdin=stdin, timeout=timeout)


def as_pics(cwd: Path, *args: str, timeout: int = 60):
    """`python3 -I pics.py <args>` in the long's folder, as the studio user (the files stay its own)."""
    return studio("sh", "-c", 'cd "$1" && shift && exec python3 -I "$@"', "sh", str(cwd), str(PICS), *args,
                  timeout=timeout)


def read_json(p: Path) -> dict:
    r = studio("cat", str(p), timeout=30)
    if r.returncode:
        return {}
    try:
        return json.loads(r.stdout.decode("utf-8") or "{}")
    except ValueError:
        return {}


def write_json(p: Path, d: dict) -> None:
    data = json.dumps(d, indent=1, ensure_ascii=False).encode()
    r = studio("sh", "-c", 'cat > "$1.tmp" && mv "$1.tmp" "$1"', "sh", str(p), stdin=data, timeout=30)
    if r.returncode:
        raise RuntimeError(f"cannot write {p}: {tail(r.stderr)}")


def longs(only: str | None) -> list[Path]:
    """The open longs' folders (the one with script.md and build/pics.json), the newest ledger first."""
    r = studio("sh", "-c", 'for f in "$1"/$2/build/build/pics.json "$1"/$2/build/pics.json; do '
               '[ -f "$f" ] && echo "$(stat -c %Y "$f") $f"; done', "sh", str(WORKSPACE), WORK_GLOB, timeout=30)
    out = []
    now = time.time()
    for ln in sorted(r.stdout.decode().splitlines(), reverse=True):
        ts, f = ln.split(" ", 1)
        cwd = Path(f).parent.parent
        ref = next((p for p in Path(f).parts if REF.match(p)), "")
        if (only and ref != only) or now - int(ts) > MAX_AGE_H * 3600:
            continue
        out.append(cwd)
    return out


def shot_line(cwd: Path, n: str) -> str:
    r = as_pics(cwd, "prompt", n, timeout=60)
    if r.returncode:
        return ""
    try:
        p = json.loads(r.stdout.decode("utf-8")).get("prompt") or ""
    except ValueError:
        return ""
    m = re.search(r"SHOT:\s*(.+)", p, re.S)
    return re.sub(r"\s+", " ", m.group(1)).strip()[:600] if m else ""


def todo(cwd: Path) -> list[tuple[str, str]]:
    """(id, sha) of every picture in pics/ not yet looked at in its current form."""
    r = studio("sh", "-c", 'cd "$1/pics" 2>/dev/null && sha256sum -- *.png 2>/dev/null', "sh", str(cwd), timeout=120)
    qc = read_json(cwd / "build" / "pics_qc.json")
    out = []
    for ln in r.stdout.decode().splitlines():
        sha, _, name = ln.partition("  ")
        n = name.strip().removesuffix(".png")
        if NAME.match(n) and (qc.get(n) or {}).get("sha") != sha:
            out.append((n, sha))
    return sorted(out)


def look(batch: list[dict]) -> list[dict] | None:
    """One Claude call over up to PER_CALL pictures (copied into a private temp folder it may read)."""
    tmp = Path(tempfile.mkdtemp(prefix="picqc-"))
    try:
        items = []
        for i, b in enumerate(batch, 1):
            dst = tmp / f"{b['ref']}_{b['id']}.png"
            r = studio("cat", str(b["path"]), timeout=60)
            if r.returncode:
                return None
            dst.write_bytes(r.stdout)
            items.append(f"{i}. id {b['id']}: {dst}" + (f" — shot line: {b['line']}" if b.get("line") else ""))
        prompt = CHECKLIST.format(items="\n".join(items), style=style())
        if not tokens():
            log("no Claude account token readable: the pictures wait for the next pass")
            return None
        for tok in tokens():  # the second subscription first, the main one when it is refused
            r = run([CLAUDE, "-p", prompt, "--model", MODEL, "--allowedTools", "Read", "--add-dir", str(tmp),
                     "--max-turns", "12", "--output-format", "text"], stdin=b"", timeout=600, cwd=str(tmp),
                    env=dict(os.environ, CLAUDE_CODE_OAUTH_TOKEN=tok))
            text = r.stdout.decode("utf-8", "replace")
            m = re.search(r"\[.*\]", text, re.S)
            if r.returncode == 0 and m:
                break
            log(f"QC call failed (rc {r.returncode}): {tail(r.stdout + r.stderr)}")
        else:
            return None
        got = json.loads(m.group(0))
        by = {str(x.get("id")): x for x in got if isinstance(x, dict)}
        if any(b["id"] not in by for b in batch):
            log("QC answer is missing a picture; asked again next pass")
            return None
        return [by[b["id"]] for b in batch]
    except (ValueError, subprocess.TimeoutExpired) as e:
        log(f"QC call failed: {type(e).__name__}")
        return None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def one_pass(only: str | None, mx: int, dry: bool) -> int:
    queue = []
    # the nearer publish day first (its build comes first)
    for cwd in sorted(longs(only), key=lambda c: str(read_json(c / "build" / "pics.json").get("day") or "9999")):
        ref = next((p for p in cwd.parts if REF.match(p)), "?")
        for n, sha in todo(cwd):
            queue.append({"ref": ref, "cwd": cwd, "id": n, "sha": sha, "path": cwd / "pics" / f"{n}.png"})
    if not queue:
        return 0
    log(f"{len(queue)} picture(s) not looked at yet; this pass {min(mx, len(queue))}")
    queue = queue[:mx]
    if dry:
        for q in queue:
            print(f"  {q['ref']} {q['id']}")
        return 0
    for q in queue:
        q["line"] = shot_line(q["cwd"], q["id"])
    failed = looked = 0
    for i in range(0, len(queue), PER_CALL):
        batch = queue[i:i + PER_CALL]
        verdicts = look(batch)
        if verdicts is None:
            continue
        looked += len(batch)
        for b, v in zip(batch, verdicts):
            qc_path = b["cwd"] / "build" / "pics_qc.json"
            qc = read_json(qc_path)
            ok = bool(v.get("ok"))
            probs = [str(p)[:240] for p in (v.get("problems") or [])][:6]
            if not ok and not probs:
                probs = ["a defect (no detail given)"]
            qc[b["id"]] = {"sha": b["sha"], "ok": ok, "problems": [] if ok else probs,
                           "at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "model": MODEL}
            write_json(qc_path, qc)
            if ok:
                continue
            failed += 1
            why = "QC: " + "; ".join(probs)
            r = as_pics(b["cwd"], "redo", b["id"], why[:500])
            log(f"{b['ref']} {b['id']}: FAILED → redo ({tail(r.stdout + r.stderr, 1)}): {why[:300]}")
    log(f"looked at {looked} of {len(queue)}: {looked - failed} ok, {failed} failed")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only")
    ap.add_argument("--max", type=int, default=BUDGET)
    a = ap.parse_args()
    HOME.mkdir(parents=True, exist_ok=True)
    with open(LOCK, "w") as lk:
        try:
            fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return 0  # the last pass still runs
        if not a.dry_run and off():
            return 0
        return one_pass(a.only, max(1, a.max), a.dry_run)


if __name__ == "__main__":
    sys.exit(main())

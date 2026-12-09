#!/usr/bin/env python3
"""One character-sheet job through the hub's egress (ChatGPT web, task `slides`, limit 1).
usage: sheetjob.py PROMPT_FILE OUT_PNG REF1 [REF2 ...]
Waits (max 20 min) until no hub gpt call is queued/running and the player is not held.
DCZ_GPT_MODE=work (2026-12-09): the picture is drawn in ChatGPT's «کار» (Work) mode, which has its own usage limit: the
job carries style «کار» (chatgpt-web recipe 2026-12-09.1 switches to it; the default stays «چت»), and the gate then
ignores a QUOTA hold on gpt (that is the chat image limit) and hub calls parked behind it; hub calls due now still go first.
Prints only a short status line; never prints cookies/secrets or the image."""
import base64, json, os, subprocess, sys, time
from pathlib import Path

WORKER, PG = "coinepro-hq-worker-1", "coinepro-hq-postgres-1"
MODE = os.environ.get("DCZ_GPT_MODE", "chat").strip().lower() or "chat"
assert MODE in ("chat", "work"), "DCZ_GPT_MODE is chat or work"
CLIENT = r"""
import json, os, sys, httpx
job = json.loads(sys.stdin.readline())
url = os.environ.get("SUPPORT_EGRESS_URL", "http://egress:8090").rstrip("/") + "/v1/substitutes/web"
try:
    r = httpx.post(url, json=job, timeout=job["timeout_s"] + 60)
    if r.status_code >= 400:
        sys.stdout.write(json.dumps({"ok": False, "error": "http_%d" % r.status_code, "detail": r.text[:600]}))
    else:
        sys.stdout.write(r.text)
except httpx.HTTPError as e:
    sys.stdout.write(json.dumps({"ok": False, "error": "off", "detail": type(e).__name__}))
"""
GATE_SQL = """SELECT json_build_object(
 'lock', (SELECT control.lock_state(c.id) FROM core.companies c WHERE c.kind='holding' ORDER BY c.created_at LIMIT 1),
 'active', (SELECT count(*) FROM substitutes.calls WHERE player='gpt' AND state IN ('queued','running','claimed')),
 'held', (SELECT coalesce(web_error_until > now(), false) OR coalesce(limited_until > now(), false) OR status <> 'ready'
          FROM substitutes.players WHERE player='gpt'),
 'due', (SELECT count(*) FROM substitutes.calls WHERE player='gpt' AND (state IN ('running','claimed')
          OR (state = 'queued' AND coalesce(queued_at, now()) <= now()))),
 'held_not_quota', (SELECT coalesce(web_error_until > now() AND coalesce(web_last_failure, '') <> 'limited', false)
          OR status NOT IN ('ready', 'limited') FROM substitutes.players WHERE player='gpt'))"""


def gate() -> dict:
    r = subprocess.run(["docker", "exec", "-i", "-e", "PGOPTIONS=-c default_transaction_read_only=on", PG, "psql",
                        "-U", "postgres", "-d", "hq", "-X", "-At", "-c", GATE_SQL], capture_output=True, timeout=60)
    return json.loads(r.stdout.decode().strip())


def main() -> None:
    prompt, out = Path(sys.argv[1]).read_text("utf-8").strip(), Path(sys.argv[2])
    refs = [Path(p) for p in sys.argv[3:]]
    assert all("04-real-photo" not in str(p) for p in refs), "forbidden reference"
    end = time.time() + 1200
    while True:
        g = gate()
        if MODE == "work":
            if g["lock"] is None and not g["due"] and not g["held_not_quota"]:
                break
        elif g["lock"] is None and not g["active"] and not g["held"]:
            break
        if time.time() > end:
            print("GATE_TIMEOUT", json.dumps(g)); sys.exit(2)
        time.sleep(30)
    job = {"account": "chatgpt-web", "task": "slides", "prompt": prompt, "limit": 1, "timeout_s": 900,
           "files": [{"name": p.name, "b64": base64.b64encode(p.read_bytes()).decode()} for p in refs]}
    if MODE == "work":
        job["style"] = "کار"  # the recipe's opt-in Work step (chatgpt-web 2026-12-09.1)
    t0 = time.time()
    r = subprocess.run(["docker", "exec", "-i", WORKER, "python", "-c", CLIENT],
                       input=(json.dumps(job) + "\n").encode(), capture_output=True, timeout=1200)
    try:
        ans = json.loads(r.stdout.decode() or "{}")
    except ValueError:
        print("BAD_ANSWER", r.stdout[:200], r.stderr[-300:]); sys.exit(3)
    dt = int(time.time() - t0)
    if not ans.get("ok"):
        shot = ans.pop("screenshot", None)
        if isinstance(shot, dict) and shot.get("b64"):
            sp = out.with_suffix(".fail.jpg"); sp.write_bytes(base64.b64decode(shot["b64"]))
            ans["screenshot_file"] = str(sp)
        print("FAILED", dt, "s", json.dumps({k: ans.get(k) for k in ("error", "detail", "step", "retry_at", "screenshot_file")}))
        sys.exit(1)
    files = ans.get("files") or ([ans["file"]] if ans.get("file") else [])
    out.parent.mkdir(parents=True, exist_ok=True)
    for i, f in enumerate(files):
        ext = "png" if f["mime"] == "image/png" else "jpg" if f["mime"] == "image/jpeg" else "webp"
        p = out if i == 0 else out.with_name(f"{out.stem}-{i + 1}.{ext}")
        if i == 0 and ext != out.suffix.lstrip("."):
            p = out.with_suffix("." + ext)
        p.write_bytes(base64.b64decode(f["b64"]))
        print("SAVED", p, f["mime"], len(f["b64"]) * 3 // 4)
    print("OK", dt, "s", (ans.get("text_md") or "")[:200].replace("\n", " "))


if __name__ == "__main__":
    main()

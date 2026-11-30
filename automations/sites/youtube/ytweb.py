"""Shared helpers of the YouTube growth scripts (owner 2026-11-30): the hub DB (read only), the
profile browser's jobs through egress (the hub's own path, as the uploaders), its spool, YouTube's public
feed, the night rule. Stdlib only; never prints a cookie, a token or a password."""
from __future__ import annotations

import base64
import hashlib
import json
import re
import subprocess
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

HOME = Path("/home/Hub/sites")
TEHRAN = ZoneInfo("Asia/Tehran")
PG, WORKER, BROWSER = "coinepro-hq-postgres-1", "coinepro-hq-worker-1", "coinepro-hq-browser-web-1"
SHOTS = HOME / "youtube-growth-shots"
VIDEO_URL = re.compile(r"https://(?:www\.)?(?:youtu\.be/|youtube\.com/(?:watch\?v=|shorts/|video/))([A-Za-z0-9_-]{11})")
YT_ID = re.compile(r"[A-Za-z0-9_-]{11}")
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"}

# the egress client (in the worker): one JSON job on stdin -> egress's /v1/substitutes/web answer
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
PUT = r"""
import hashlib, os, sys
d, name, size = sys.argv[1], sys.argv[2], int(sys.argv[3])
os.umask(0o077)
os.makedirs(d, mode=0o700, exist_ok=True)
part = os.path.join(d, "." + name + ".part")
h, n = hashlib.sha256(), 0
with open(part, "wb") as f:
    while True:
        b = sys.stdin.buffer.read(1 << 20)
        if not b:
            break
        n += len(b)
        h.update(b)
        f.write(b)
if n != size:
    os.unlink(part)
    sys.exit("size %d, not %d" % (n, size))
os.replace(part, os.path.join(d, name))
print(h.hexdigest())
"""
DROP = r"""
import os, sys
d = sys.argv[1]
for name in sys.argv[2:]:
    for p in (os.path.join(d, name), os.path.join(d, "." + name + ".part")):
        try:
            os.unlink(p)
        except FileNotFoundError:
            pass
"""


def log(msg: str) -> None:
    print(f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ} {msg}", flush=True)


def now() -> datetime:
    return datetime.now(timezone.utc)


def iso(t: datetime | None = None) -> str:
    return (t or now()).astimezone(timezone.utc).isoformat(timespec="seconds")


def parse(s: object) -> datetime | None:
    try:
        t = datetime.fromisoformat(str(s))
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def quiet_now(t: datetime | None = None) -> bool:
    """⟨2026-11-26⟩ The owner: nothing goes out 00:00-08:00 Tehran on any channel; the morning opens at
    08:10 (the hub's quiet_hours)."""
    return (t or now()).astimezone(TEHRAN).time() < time(8, 10)


def run(cmd: list[str], *, timeout: int = 120, stdin=None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, stdin=stdin, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)


def tail(b: bytes | None, n: int = 2) -> str:
    lines = [ln for ln in (b or b"").decode("utf-8", "replace").splitlines() if ln.strip()]
    return " / ".join(ln.strip()[:160] for ln in lines[-n:])


def sql(query: str) -> list[dict]:
    q = f"SELECT coalesce(json_agg(t), '[]'::json) FROM ({query}) t"
    r = run(["docker", "exec", "-i", "-e", "PGOPTIONS=-c default_transaction_read_only=on", PG,
             "psql", "-U", "postgres", "-d", "hq", "-X", "-At", "-v", "ON_ERROR_STOP=1", "-c", q], timeout=60)
    if r.returncode:
        raise RuntimeError(f"db query failed: {tail(r.stderr)}")
    return json.loads(r.stdout.decode() or "[]")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def call(job: dict) -> dict:
    """One job of a profile through egress (from inside the hub's network, as the uploaders)."""
    with tempfile.TemporaryFile() as stdin:
        stdin.write(json.dumps(job, ensure_ascii=False).encode() + b"\n")
        stdin.seek(0)
        try:
            r = run(["docker", "exec", "-i", WORKER, "python", "-c", CLIENT], stdin=stdin,
                    timeout=int(job["timeout_s"]) + 120)
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": "off", "detail": "no answer from egress in time"}
    raw = r.stdout.decode("utf-8", "replace")
    if not raw.strip():
        return {"ok": False, "error": "off", "detail": f"no answer from egress ({tail(r.stderr, 1)})"}
    try:
        out = json.loads(raw)
    except ValueError:
        out = None
    if not isinstance(out, dict) or "ok" not in out:
        return {"ok": False, "error": "refused", "detail": f"egress answered: {raw.strip()[:500]}"}
    shot = out.pop("screenshot", None)
    if isinstance(shot, dict) and shot.get("b64"):  # for the SRE who fixes the recipe; never printed
        SHOTS.mkdir(parents=True, exist_ok=True)
        path = SHOTS / f"{now():%Y%m%dT%H%M%SZ}-{job['account']}-{job['task']}.jpg"
        path.write_bytes(base64.b64decode(shot["b64"]))
        out["screenshot_file"] = str(path)
    return out


def why(ans: dict) -> str:
    extra = f" (screenshot {ans['screenshot_file']})" if ans.get("screenshot_file") else ""
    return f"{ans.get('error')}: {str(ans.get('detail') or '')[:160]} at step {ans.get('step')}{extra}"


def spool_put(account: str, src: Path, name: str) -> None:
    d = "/profiles/.spool/" + account
    with open(src, "rb") as f:
        r = run(["docker", "exec", "-i", BROWSER, "python3", "-c", PUT, d, name, str(src.stat().st_size)], stdin=f,
                timeout=900)
    if r.returncode or r.stdout.decode().strip() != sha256(src):
        raise RuntimeError(f"spool copy of {name} failed: {tail(r.stderr, 1) or 'sha256 differs'}")


def spool_drop(account: str, names: list[str]) -> None:
    if names:
        run(["docker", "exec", BROWSER, "python3", "-c", DROP, "/profiles/.spool/" + account, *names], timeout=60)


def public_feed(channel_id: str) -> list[dict] | None:
    """The channel's newest PUBLIC videos and Shorts (YouTube's own feed: nothing private, unlisted or
    scheduled), with their titles, times and view counts; None: not read."""
    req = urllib.request.Request(f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}", headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            xml = r.read().decode("utf-8", "replace")
    except (urllib.error.URLError, OSError, ValueError):
        return None
    out = []
    for e in re.findall(r"<entry>(.*?)</entry>", xml, re.S):
        vid = re.search(r"<yt:videoId>([A-Za-z0-9_-]{11})</yt:videoId>", e)
        if not vid:
            continue
        title = re.search(r"<title>(.*?)</title>", e, re.S)
        pub = re.search(r"<published>(.*?)</published>", e)
        views = re.search(r'<media:statistics views="(\d+)"', e)
        link = re.search(r'<link rel="alternate" href="([^"]+)"', e)
        out.append({"id": vid.group(1), "title": unescape(title.group(1)) if title else "",
                    "published": pub.group(1) if pub else "", "views": int(views.group(1)) if views else None,
                    "short": bool(link and "/shorts/" in link.group(1))})
    return out


def unescape(s: str) -> str:
    import html
    return html.unescape(s)


def public_thumb(video_id: str) -> bool | None:
    """A Short's custom thumbnail is served publicly as sardefault.jpg (seen 2026-11-18/19)."""
    req = urllib.request.Request(f"https://i.ytimg.com/vi/{video_id}/sardefault.jpg", method="HEAD", headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status == 200
    except urllib.error.HTTPError as e:
        return False if e.code == 404 else None
    except (urllib.error.URLError, OSError):
        return None


def load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def save_json(path: Path, data: dict) -> None:
    data["last_change"] = iso()
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True), "utf-8")
    tmp.chmod(0o600)
    tmp.replace(path)


def tehran_at(day: datetime, hhmm: str) -> datetime:
    h, m = (int(x) for x in hhmm.split(":"))
    local = day.astimezone(TEHRAN).replace(hour=h, minute=m, second=0, microsecond=0)
    return local.astimezone(timezone.utc)


def days_from(t: datetime, n: int) -> list[datetime]:
    base = t.astimezone(TEHRAN)
    return [base + timedelta(days=k) for k in range(n)]

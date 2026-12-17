#!/usr/bin/env python3
"""3-4 Shorts cut from each day's long video, on both channels (owner 2026-11-30: «همه رو بساز»; follower
growth through Shorts is «خیلی خیلی مهم»).

One pass (yt-long-shorts.timer, every 10 minutes, user Hub; from the hub's live checkout):
  1. CUT, once per long video, as soon as the flow delivered it (`youtube: queued`) and long before its
     hour: the kit yt-shorts/cut.py runs as the studio user on the workshop's out/video.mp4 (the moments
     the long video's own session wrote in out/shorts.json, else chosen from its timed subtitles), and
     the made Shorts and covers are copied to /home/Hub/sites/long-shorts/<channel>/<ref>/. disk_guard
     keeps the workshop folder until this state says the cut is over.
  2. PLAN: once the long video is PUBLIC (its id in the channel's public feed), each Short gets one of
     the channel's fixed daily slots (Tehran; never 00:00-08:10, the owner's rule for every channel),
     from 60 minutes after the long video on, one Short per slot.
  3. UPLOAD, at most ONE Short a pass, never two jobs on the youtube-web profile at once (browser-web
     answers «busy»; the channel's own uploaders' lock is held): the profile's `upload` task (Public),
     title «<the moment's title> #shorts», description: one line + the full video's link + hashtags;
     then its cover as the custom thumbnail (`thumbnail`), checked on YouTube's public side later.
Never a duplicate: one moment -> one upload (state key <channel>|<ref>|<n>, the file's sha256, its title
in the channel's public feed). A failure before the file is attached is tried again (3 times); any later
failure is `check` (a person looks in Studio), never retried by itself.
State: /home/Hub/sites/long-shorts.json (600).

    long_shorts.py                 one pass (the timer)
    long_shorts.py --status        the state, readable
    long_shorts.py --cut-only REF  cut one long video now (no upload)
    long_shorts.py --dry-run       plan and print; no cut, no upload
"""
from __future__ import annotations

import argparse
import fcntl
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ytweb as Y  # noqa: E402

STATE = Y.HOME / "long-shorts.json"
LOCK = Y.HOME / "long-shorts.lock"
FILES = Y.HOME / "long-shorts"
STUDIO_OUT = Path("/home/studio/long-shorts")
WORKSPACE = Path("/home/studio/hq-workspace")
RENDER_PY = "/home/studio/kits/prochart-reels/venv-render/bin/python"
CUT = "/home/studio/kits/yt-shorts/cut.py"
BROWSERS = "/home/studio/kits/prochart-reels/ms-playwright"
REF_RE = re.compile(r"W-\d{3,9}")
TRIES, THUMB_TRIES, CUT_TRIES = 3, 3, 2
AFTER_LONG = timedelta(minutes=60)
VERIFY_AFTER, VERIFY_GIVE_UP = timedelta(minutes=10), timedelta(minutes=40)
# Cuts are serialized and niced. Load includes unrelated containers and I/O wait.
MIN_FREE_BYTES = 2 * 1024**3


def cut_capacity() -> str:
    if shutil.disk_usage(STUDIO_OUT.parent).free < MIN_FREE_BYTES:
        return "less than 2 GiB of staging space"
    root = Path("/sys/fs/cgroup")
    try:
        cap = (root / "memory.max").read_text().strip()
        current = int((root / "memory.current").read_text())
        stats = dict(line.split() for line in (root / "memory.stat").read_text().splitlines())
        reclaimable = int(stats.get("inactive_file", 0))
        if cap != "max" and int(cap) - current + reclaimable < MIN_FREE_BYTES:
            return "less than 2 GiB available to the hub"
        pressure = (root / "memory.pressure").read_text()
        match = re.search(r"full avg10=([0-9.]+)", pressure)
        if match and float(match[1]) >= 10:
            return "sustained memory pressure on the hub"
    except (OSError, ValueError):
        if os.getloadavg()[0] > len(os.sched_getaffinity(0)):
            return "busy and no local memory metrics"
    return ""

CHANNELS = {
    "bjtech": {
        "flow": "bjtech_long", "account": "youtube-bj", "channel_id": "UCM6vlhPvok-WkZnTMmqQbRg",
        "lock": Y.HOME / "bjtech-youtube.lock", "long_state": Y.HOME / "bjtech-youtube.json",
        # Tehran; the page's reels go out 13:30 and 22:00, its long video 20:00
        "slots": ["09:20", "11:40", "16:10", "18:20"],
        "tags": ["#هوش_مصنوعی", "#تکنولوژی"],
        "recipe": Path("/home/Hub/CoinePro-Hub/infra/egress/recipes/youtube-bj.yaml"),
        # ⟨2026-11-30⟩ Studio refuses the Related-video picker to the Editor (dotcoin.me) on this channel
        # («You're all set … try refreshing the page», with and without a reload): thumbnail only
        "related": False,
    },
    "dotcoin": {
        "flow": "dotcoin_long", "account": "youtube-web", "channel_id": "UCOGlmvdGd3Yc2uOSyeX_Z0g",
        "lock": Y.HOME / "dotcoin-youtube.lock", "long_state": Y.HOME / "dotcoin-youtube.json",
        # Tehran; the page's reels go out 13:00 and 20:30, its long video 18:30
        "slots": ["09:50", "12:10", "16:40", "22:30"],
        "tags": ["#ارز_دیجیتال", "#کریپتو"],
        "recipe": Path("/home/Hub/CoinePro-Hub/infra/egress/recipes/youtube-web.yaml"),
        "related": True,
    },
}
DUE_SQL = """
    SELECT w.ref, w.run_meta -> 'flow' ->> 'key' AS flow, w.run_meta -> 'flow' ->> 'day' AS day,
           w.run_meta -> 'flow' ->> 'publish_at' AS publish_at
      FROM work.work w
     WHERE w.run_meta -> 'flow' ->> 'key' IN ('bjtech_long', 'dotcoin_long')
       AND w.run_meta -> 'flow' ->> 'youtube' = 'queued'
       AND w.created_at > now() - interval '7 days'
     ORDER BY w.created_at"""
HASHTAG_OK = re.compile(r"^#[^\s#]{2,40}$")


def sudo(cmd: list[str], timeout: int = 600) -> subprocess.CompletedProcess:
    return Y.run(["sudo", "-n", *cmd], timeout=timeout)


# ------------------------------------------------------------------ state
def load() -> dict:
    s = Y.load_json(STATE)
    s.setdefault("videos", {})
    return s


def save(s: dict) -> None:
    Y.save_json(STATE, s)


def channel_of(flow: str) -> str:
    return next(k for k, c in CHANNELS.items() if c["flow"] == flow)


# ------------------------------------------------------------------ 1. cut
def cut(state: dict, row: dict, dry: bool) -> bool:
    ch, ref = channel_of(row["flow"]), row["ref"]
    key = f"{ch}|{ref}"
    v = state["videos"].setdefault(key, {"channel": ch, "ref": ref, "day": row.get("day"), "status": "new"})
    if v.get("status") in ("cut", "failed"):
        return False
    out = WORKSPACE / ref / "out"
    if sudo(["test", "-f", str(out / "video.mp4")]).returncode or sudo(["test", "-f", str(out / "subtitles.fa.srt")]).returncode:
        if long_video(ch, ref) and sudo(["test", "-d", str(WORKSPACE / ref)]).returncode:
            v.update(status="failed", why="the long video was uploaded and its workshop folder is gone: nothing to cut")
        elif v.get("status") != "waiting":
            v.update(status="waiting", why="out/ has no video.mp4 or subtitles yet")
        return False
    reason = cut_capacity()
    if reason:
        v.update(status="waiting", why=reason)
        Y.log(f"{key}: {reason}: cut next pass")
        return False
    if dry:
        Y.log(f"{key}: would cut now")
        return False
    try:  # the long video's own keywords (its Persian tags): the Shorts' hashtags
        meta = json.loads(sudo(["cat", str(out / "meta.json")]).stdout.decode() or "{}")
        v["meta_tags"] = [t for t in meta.get("tags") or [] if re.search(r"[آ-ی]", str(t))][:3]
        v["long_title"] = str(meta.get("title") or "")[:200]
    except ValueError:
        pass
    try:  # ⟨2026-11-30⟩ the session's poll and pinned question for this video (yt_growth.py posts them)
        extra = json.loads(sudo(["cat", str(out / "shorts.json")]).stdout.decode() or "{}")
        if isinstance(extra, dict):
            if isinstance(extra.get("poll"), dict):
                v["poll"] = extra["poll"]
            if str(extra.get("pin") or "").strip():
                v["pin"] = str(extra["pin"]).strip()[:500]
    except ValueError:
        pass
    v["cut_tries"] = v.get("cut_tries", 0) + 1
    v.update(status="cutting", at=Y.iso())
    save(state)
    dest = STUDIO_OUT / ref
    spec = {"channel": ch, "video": str(out / "video.mp4"), "srt": str(out / "subtitles.fa.srt"),
            "meta": str(out / "meta.json"), "shorts": str(out / "shorts.json"), "out": str(dest)}
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(spec, f, ensure_ascii=False)
        tmp_spec = f.name
    spec_path = STUDIO_OUT / f"{ref}.spec.json"
    try:
        sudo(["-u", "studio", "mkdir", "-p", str(STUDIO_OUT)])
        sudo(["-u", "studio", "rm", "-rf", str(dest)])
        if sudo(["install", "-o", "studio", "-g", "studio", "-m", "644", tmp_spec, str(spec_path)]).returncode:
            raise RuntimeError("could not hand the spec to the studio user")
        Y.log(f"{key}: cutting its Shorts")
        r = sudo(["-u", "studio", "env", f"PLAYWRIGHT_BROWSERS_PATH={BROWSERS}", "nice", "-n", "12", RENDER_PY, "-I", CUT,
                  str(spec_path)], timeout=5400)
        for ln in (r.stdout or b"").decode("utf-8", "replace").splitlines()[-8:]:
            Y.log(f"{key}: cut: {ln[:300]}")
        got = sudo(["cat", str(dest / "result.json")]).stdout
        result = json.loads(got.decode() or "{}") if got else {}
    except (RuntimeError, ValueError, subprocess.TimeoutExpired) as e:
        result = {}
        Y.log(f"{key}: cut failed: {str(e)[:200]}")
    finally:
        os.unlink(tmp_spec)
        sudo(["rm", "-f", str(spec_path)])
    keep = FILES / ch / ref
    keep.mkdir(parents=True, exist_ok=True)
    shorts = []
    for sh in result.get("shorts") or []:
        if not sh.get("ok"):
            Y.log(f"{key}: Short {sh.get('n')} not made: {sh.get('problems')}")
            continue
        n = int(sh["n"])
        mp4, jpg = keep / f"short-{n}.mp4", keep / f"cover-{n}.jpg"
        for src, dst in ((sh["file"], mp4), (sh["cover"], jpg)):
            with open(dst, "wb") as fh:
                rr = subprocess.run(["sudo", "-n", "cat", src], stdout=fh, stderr=subprocess.PIPE, timeout=300)
            if rr.returncode:
                raise RuntimeError(f"copy of {src} failed")
        shorts.append({"n": n, "file": str(mp4), "cover": str(jpg), "sha": Y.sha256(mp4), "hook": sh.get("hook"),
                       "title": sh.get("title"), "start": sh.get("start"), "end": sh.get("end"),
                       "duration": sh.get("duration"), "lufs": sh.get("lufs"), "source": sh.get("source"),
                       "status": "ready"})
    sudo(["-u", "studio", "rm", "-rf", str(dest)])
    if shorts:
        v.update(status="cut", shorts=shorts, cut_at=Y.iso(), why="")
        Y.log(f"{key}: {len(shorts)} Shorts cut ({', '.join(s['hook'] or '' for s in shorts)[:200]})")
    elif v["cut_tries"] >= CUT_TRIES:
        v.update(status="failed", why="no Short passed its checks")
        Y.log(f"{key}: no Short made after {CUT_TRIES} tries: given up (see the log above)")
    else:
        v.update(status="new", why="no Short passed its checks: tried again")
    save(state)
    return True


# ------------------------------------------------------------------ 2. the long video, public
def long_video(ch: str, ref: str) -> dict | None:
    """The long video of `ref` once uploaded: {id, url, title, at}."""
    st = Y.load_json(CHANNELS[ch]["long_state"])
    if ch == "bjtech":
        if (st.get("runs") or {}).get(ref, {}).get("status") != "done":
            return None
        up = next((u for u in (st.get("uploads") or {}).values() if u.get("run") == ref and u.get("status") == "done"), None)
    else:
        run_ = (st.get("long_runs") or {}).get(ref) or {}
        if run_.get("status") != "done":
            return None
        up = next((u for u in (st.get("uploads") or {}).values() if u.get("run") == ref and u.get("kind") == "long"
                   and u.get("status") in ("done", "unlisted")), None) or {"url": run_.get("url")}
    m = Y.VIDEO_URL.search(str((up or {}).get("url") or ""))
    if not m:
        return None
    return {"id": m.group(1), "url": f"https://youtu.be/{m.group(1)}", "title": (up or {}).get("title") or "",
            "at": (up or {}).get("at")}


def plan(state: dict, ch: str, v: dict, public_at: datetime) -> None:
    """Each Short of this video into the next free daily slots of its channel, from AFTER_LONG on."""
    taken = {s.get("slot") for x in state["videos"].values() if x.get("channel") == ch for s in x.get("shorts") or []}
    start = max(Y.now(), public_at + AFTER_LONG)
    rnd = random.Random(f"{ch}|{v['ref']}")
    free = []
    for day in Y.days_from(start, 6):
        for hhmm in CHANNELS[ch]["slots"]:
            t = Y.tehran_at(day, hhmm)
            if t >= start and not Y.quiet_now(t) and Y.iso(t) not in taken:
                free.append(t)
    for sh in v.get("shorts") or []:
        if sh.get("status") == "ready" and not sh.get("slot") and free:
            t = free.pop(0)
            sh["slot"] = Y.iso(t)
            sh["at_jitter"] = Y.iso(t + timedelta(minutes=rnd.randint(0, 9), seconds=rnd.randint(0, 59)))
    v["planned_at"] = Y.iso()


# ------------------------------------------------------------------ 3. upload
def attach_step(recipe: Path) -> int:
    try:
        body = recipe.read_text("utf-8").split("\n  upload:", 1)[-1]
    except OSError:
        return 0
    steps = [ln for ln in body.splitlines() if ln.strip().startswith("- {do:")]
    return next((i for i, ln in enumerate(steps) if "do: attach" in ln), 0)


def may_retry(ans: dict, first_attach: int) -> bool:
    err = str(ans.get("error") or "")
    if ans.get("ok"):
        return False
    if err in ("busy", "expired", "refused") or err.startswith("http_"):
        return True
    if err == "off":
        return "in time" not in str(ans.get("detail") or "")
    head = str(ans.get("step") or "").split(":", 1)[0]
    return head.isdigit() and int(head) < first_attach


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"#\S+", "", s)).strip()


def title_of(sh: dict) -> str:
    base = " ".join(str(sh.get("title") or sh.get("hook") or "").split()).replace("<", "").replace(">", "")
    if len(base) > 88:
        base = base[:87].rsplit(" ", 1)[0].rstrip(" ،؛:") + "…"
    return f"{base} #shorts"


def description_of(ch: str, sh: dict, long_: dict, meta_tags: list[str]) -> str:
    line = " ".join(str(sh.get("hook") or "").split())
    tags = []
    for t in CHANNELS[ch]["tags"] + meta_tags:
        t = "#" + re.sub(r"[\s‌]+", "_", t.lstrip("#")).strip("_")
        if HASHTAG_OK.match(t) and t not in tags:
            tags.append(t)
    text = (f"{line}\n\nویدیوی کامل: {long_['url']}\n" + (f"«{long_['title']}»\n" if long_.get("title") else "")
            + "\n" + " ".join(tags[:4] + ["#shorts"]))
    return text.replace("<", "").replace(">", "")[:4900]


def upload_one(state: dict, ch: str, v: dict, sh: dict, long_: dict, feed: list[dict]) -> None:
    c = CHANNELS[ch]
    title = title_of(sh)
    sh["title_sent"] = title
    if any(norm(f["title"]) == norm(title) for f in feed):
        sh.update(status="exists", why="the channel has a public video of this title", at=Y.iso())
        Y.log(f"{ch}|{v['ref']}|{sh['n']}: the channel already has \"{title}\": not uploaded")
        return
    path = Path(sh["file"])
    if not path.is_file() or Y.sha256(path) != sh.get("sha"):
        sh.update(status="failed", why="its file is gone or changed", at=Y.iso())
        return
    desc = description_of(ch, sh, long_, v.get("meta_tags") or [])
    name = f"ls-{sh['sha'][:16]}.mp4"
    sh["tries"] = sh.get("tries", 0) + 1
    sh["tried_at"] = Y.iso()
    save(state)
    Y.log(f"{ch}|{v['ref']}|{sh['n']}: uploading \"{title}\" ({path.stat().st_size / 1e6:.1f} MB)")
    try:
        Y.spool_put(c["account"], path, name)
        ans = Y.call({"account": c["account"], "task": "upload", "prompt": title, "description": desc,
                      "visibility": "public", "spooled": [name], "timeout_s": 600})
    finally:
        Y.spool_drop(c["account"], [name])
    m = Y.VIDEO_URL.search(str(ans.get("text_md") or "") + " " + str(ans.get("partial") or ""))
    if ans.get("ok") and m:
        sh.update(status="done", video_id=m.group(1), url=f"https://youtube.com/shorts/{m.group(1)}", at=Y.iso(),
                  long_id=long_["id"])
        sh.pop("why", None)
        Y.log(f"{ch}|{v['ref']}|{sh['n']}: uploaded Public {sh['url']}")
        return
    if ans.get("error") == "expired":
        state["signed_out_at"] = Y.iso()
    if not may_retry(ans, attach_step(c["recipe"])):
        sh.update(status="check", why=f"may be on YouTube as a draft or a Short: {Y.why(ans)}", at=Y.iso())
        Y.log(f"{ch}|{v['ref']}|{sh['n']}: CHECK Studio by hand ({sh['why']})")
    elif sh["tries"] >= TRIES:
        sh.update(status="failed", why=Y.why(ans), at=Y.iso())
        Y.log(f"{ch}|{v['ref']}|{sh['n']}: upload failed {TRIES} times before its file went in ({Y.why(ans)})")
    else:
        sh["why"] = Y.why(ans)
        Y.log(f"{ch}|{v['ref']}|{sh['n']}: upload failed before its file went in, next pass ({Y.why(ans)})")


def set_thumb(state: dict, ch: str, sh: dict) -> None:
    c = CHANNELS[ch]
    sh["thumb_tries"] = sh.get("thumb_tries", 0) + 1
    save(state)
    name = f"ls-{sh['video_id']}-cover.jpg"
    try:
        Y.spool_put(c["account"], Path(sh["cover"]), name)
        ans = Y.call({"account": c["account"], "task": "thumbnail", "prompt": "thumbnail", "video_id": sh["video_id"],
                      "spooled": [name], "timeout_s": 180})
    finally:
        Y.spool_drop(c["account"], [name])
    if ans.get("error") in ("busy", "expired", "refused") or str(ans.get("error") or "").startswith("http_"):
        sh["thumb_tries"] -= 1
        return
    seen = f"{ans.get('text_md') or ''} {(ans.get('notes') or {}).get('thumbnail') or ''}"
    ok = bool(ans.get("ok")) and not re.search(r"verify|verification|not eligible|تأیید|تایید", seen, re.I)
    sh.update(thumb_set="yes" if ok else "no", thumb_at=Y.iso())
    Y.log(f"{ch}|{sh.get('video_id')}: thumbnail {'set' if ok else 'NOT set: ' + Y.why(ans)}")


def set_related(state: dict, ch: str, sh: dict, long_: dict, with_thumb: bool = False) -> None:
    """The Short's «Related video» = its long video (recipe task `related`: Studio's picker, the card of
    that video's id, Save); `with_thumb`: its cover as the custom thumbnail in the same Save (one job on
    the shared profile instead of two)."""
    c = CHANNELS[ch]
    sh["related_tries"] = sh.get("related_tries", 0) + 1
    if with_thumb:
        sh["thumb_tries"] = sh.get("thumb_tries", 0) + 1
    save(state)
    name = f"ls-{sh['video_id']}-cover.jpg"
    job = {"account": c["account"], "task": "related", "prompt": "related", "video_id": sh["video_id"],
           "style": long_["id"], "timeout_s": 180}
    try:
        if with_thumb:
            Y.spool_put(c["account"], Path(sh["cover"]), name)
            job["spooled"] = [name]
        ans = Y.call(job)
    finally:
        if with_thumb:
            Y.spool_drop(c["account"], [name])
    if ans.get("error") in ("busy", "expired", "refused") or str(ans.get("error") or "").startswith("http_"):
        sh["related_tries"] -= 1
        if with_thumb:
            sh["thumb_tries"] -= 1
        return
    seen = " ".join(str(ans.get("text_md") or "").split())
    want = " ".join(str(long_.get("title") or "").split())[:25]
    ok = bool(ans.get("ok")) and (not want or want in seen)
    sh.update(related="yes" if ok else "no", related_at=Y.iso(), related_to=long_["id"])
    if with_thumb:
        area = str((ans.get("notes") or {}).get("thumbnail") or "")
        tok = bool(ans.get("ok")) and not re.search(r"verify|verification|not eligible|تأیید|تایید", area, re.I)
        sh.update(thumb_set="yes" if tok else "no", thumb_at=Y.iso())
    Y.log(f"{ch}|{sh.get('video_id')}: related video {'set to ' + long_['id'] if ok else 'NOT set: ' + Y.why(ans) + ' ' + seen[:80]}"
          + (f"; thumbnail {sh.get('thumb_set')}" if with_thumb else ""))


def verify_thumb(sh: dict) -> None:
    if sh.get("thumb_set") != "yes" or sh.get("thumb_verified") == "yes" or not sh.get("thumb_at"):
        return
    age = Y.now() - Y.parse(sh["thumb_at"])
    if age < VERIFY_AFTER:
        return
    got = Y.public_thumb(sh["video_id"])
    if got:
        sh.update(thumb_verified="yes")
    elif got is False and age >= VERIFY_GIVE_UP:
        sh.update(thumb_set="no", thumb_why="no public sardefault.jpg 40 min after Studio said saved: set again")


def guard_bj() -> str:
    """bjtech's Studio is reached as an Editor inside youtube-web: upload only when its channel answers."""
    ans = Y.call({"account": "youtube-bj", "task": "channel", "prompt": "read", "timeout_s": 110})
    text = " ".join(str(ans.get("text_md") or "").split())
    if ans.get("error") == "expired":
        return "expired"
    return "" if ans.get("ok") and "Behnam Jalali" in text else f"the active channel is not bjtech's: {text[:80]!r} ({ans.get('error') or 'ok'})"


def upload_pass(state: dict, dry: bool) -> None:
    signed_out = Y.parse(state.get("signed_out_at"))
    if signed_out and Y.now() - signed_out < timedelta(hours=2):
        return
    state.pop("signed_out_at", None)
    feeds: dict[str, list[dict] | None] = {}
    due: list[tuple[datetime, str, dict, dict, dict]] = []
    for v in state["videos"].values():
        ch = v.get("channel")
        if v.get("status") != "cut" or ch not in CHANNELS:
            continue
        shorts = v.get("shorts") or []
        if not any(s.get("status") == "ready" for s in shorts) and not any(
                s.get("status") == "done" and (s.get("thumb_set") != "yes" or s.get("thumb_verified") != "yes"
                                               or (CHANNELS[ch]["related"] and s.get("related") != "yes")) for s in shorts):
            continue
        long_ = long_video(ch, v["ref"])
        if not long_:
            continue
        v["long"] = long_
        if ch not in feeds:
            feeds[ch] = Y.public_feed(CHANNELS[ch]["channel_id"])
        feed = feeds[ch]
        if feed is None:
            continue
        if not v.get("public_at"):
            entry = next((f for f in feed if f["id"] == long_["id"]), None)
            if entry is None:
                continue
            v["public_at"] = Y.iso(Y.parse(entry.get("published")) or Y.now())
        if any(s.get("status") == "ready" and not s.get("slot") for s in shorts):
            plan(state, ch, v, Y.parse(v["public_at"]))
            Y.log(f"{ch}|{v['ref']}: planned " + ", ".join(
                f"#{s['n']} {Y.parse(s['slot']).astimezone(Y.TEHRAN):%m-%d %H:%M}" for s in shorts if s.get("slot")) + " Tehran")
        for s in shorts:
            if not dry:
                verify_thumb(s)
            at = Y.parse(s.get("at_jitter") or s.get("slot"))
            if s.get("status") == "ready" and at and at <= Y.now():
                due.append((at, ch, v, s, long_))
    save(state) if not dry else None
    if dry:
        for at, ch, v, s, long_ in sorted(due, key=lambda x: x[0]):
            Y.log(f"due {ch}|{v['ref']}|{s['n']} {title_of(s)}\n{description_of(ch, s, long_, v.get('meta_tags') or [])}")
        return
    if Y.quiet_now():
        return
    # thumbnails of uploaded Shorts first (short jobs), then at most one upload
    for v in state["videos"].values():
        ch = v.get("channel")
        for s in v.get("shorts") or []:
            if s.get("status") != "done" or not Y.YT_ID.fullmatch(str(s.get("video_id") or "")):
                continue
            if s.get("thumb_set") not in ("yes",) and s.get("thumb_tries", 0) < THUMB_TRIES:
                with channel_lock(ch) as ok:
                    if ok:
                        try:
                            set_thumb(state, ch, s)
                        except (RuntimeError, OSError, subprocess.TimeoutExpired) as e:
                            Y.log(f"{ch}|{s.get('video_id')}: thumbnail: {str(e)[:200]}")
                        save(state)
            if (CHANNELS[ch]["related"] and s.get("related") != "yes" and s.get("related_tries", 0) < THUMB_TRIES
                    and v.get("long")):
                with channel_lock(ch) as ok:
                    if ok:
                        try:
                            set_related(state, ch, s, v["long"])
                        except (RuntimeError, OSError, subprocess.TimeoutExpired) as e:
                            Y.log(f"{ch}|{s.get('video_id')}: related video: {str(e)[:200]}")
                        save(state)
    if not due:
        return
    at, ch, v, s, long_ = sorted(due, key=lambda x: x[0])[0]
    with channel_lock(ch) as ok:
        if not ok:
            Y.log(f"{ch}: the channel's uploader holds the profile: next pass")
            return
        if ch == "bjtech":
            g = guard_bj()
            if g:
                if g == "expired":
                    state["signed_out_at"] = Y.iso()
                Y.log(f"bjtech: not uploaded: {g}")
                save(state)
                return
        try:
            upload_one(state, ch, v, s, long_, feeds.get(ch) or [])
        except (RuntimeError, OSError, subprocess.TimeoutExpired) as e:
            Y.log(f"{ch}|{v['ref']}|{s['n']}: {str(e)[:200]} (next pass)")
        save(state)
        if s.get("status") == "done":  # its related video and its cover, one Studio job
            try:
                if CHANNELS[ch]["related"]:
                    set_related(state, ch, s, long_, with_thumb=True)
                else:
                    set_thumb(state, ch, s)
            except (RuntimeError, OSError, subprocess.TimeoutExpired) as e:
                Y.log(f"{ch}|{s.get('video_id')}: related video / thumbnail: {str(e)[:200]}")
            save(state)


class channel_lock:
    """BOTH channels' uploader locks (non-blocking; `ch` names the job's channel only for the log): the
    two channels share one browser profile, so a growth job never runs while either channel's uploader is
    in its pass, and an uploader that starts meanwhile waits for its next pass instead of meeting «busy»
    (a long video's upload that met «busy» is set aside for a person)."""

    def __init__(self, ch: str):
        self.paths = sorted({c["lock"] for c in CHANNELS.values()} | {Y.HOME / "dotcoin-longform.lock"})
        self.fhs: list = []

    def __enter__(self) -> bool:
        for path in self.paths:
            fh = open(path, "a")
            self.fhs.append(fh)
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return False
        return True

    def __exit__(self, *exc) -> None:
        for fh in self.fhs:
            fh.close()
        self.fhs = []


# ------------------------------------------------------------------ housekeeping
def prune(state: dict) -> None:
    """A Short's local copy goes once it is up with its thumbnail checked (or 7 days after its upload)."""
    for v in state["videos"].values():
        for s in v.get("shorts") or []:
            done = s.get("status") in ("done", "exists") and (s.get("thumb_verified") == "yes" or (
                Y.parse(s.get("at")) and Y.now() - Y.parse(s.get("at")) > timedelta(days=7)))
            if done and s.get("file") and Path(s["file"]).exists():
                Path(s["file"]).unlink()
                s["file_removed"] = Y.iso()


def status() -> int:
    s = load()
    for key, v in sorted(s["videos"].items()):
        print(f"{key}: {v.get('status')} {v.get('why') or ''} long={((v.get('long') or {}).get('url'))} public_at={v.get('public_at')}")
        for sh in v.get("shorts") or []:
            slot = Y.parse(sh.get("at_jitter") or sh.get("slot"))
            print(f"   #{sh['n']} {sh.get('status'):7} {slot.astimezone(Y.TEHRAN):%m-%d %H:%M} Tehran " if slot else
                  f"   #{sh['n']} {sh.get('status'):7} (no slot yet) ", end="")
            print(f"{sh.get('url') or ''} thumb={sh.get('thumb_set')}/{sh.get('thumb_verified')} related={sh.get('related')} «{sh.get('title')}» {sh.get('why') or ''}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--cut-only")
    a = ap.parse_args()
    if a.status:
        return status()
    FILES.mkdir(parents=True, exist_ok=True)
    with open(LOCK, "w") as lk:
        try:
            fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 0
        state = load()
        try:
            rows = [r for r in Y.sql(DUE_SQL) if REF_RE.fullmatch(str(r.get("ref") or ""))]
            if a.cut_only:
                rows = [r for r in rows if r["ref"] == a.cut_only]
            for row in rows:  # at most one cut a pass (CPU)
                if cut(state, row, a.dry_run):
                    break
            if a.cut_only:
                return 0
            upload_pass(state, a.dry_run)
            if not a.dry_run:
                prune(state)
                save(state)
        except (RuntimeError, subprocess.TimeoutExpired) as e:
            Y.log(f"error: {str(e)[:300]}")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

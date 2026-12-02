#!/usr/bin/env python3
"""Make The Call: the daily episode (flows makethecall_*) -> ONE public Short on @MakeTheCalls (stdlib + ffprobe/ffmpeg).

The upload runs in the hub's signed-in browser profile `youtube-mtc` (the channel's own Google account
makethecall.tv; recipe infra/egress/recipes/youtube-mtc.yaml), never through the YouTube Data API. A sibling of
automations/sites/bjtech/youtube_long.py's `--due` path (the queued works of its flow, the session's out/ in the
workshop, the checks, the state, the lock) and bjtech/youtube.py (the Short's upload and its thumbnail).

One pass (makethecall-youtube.timer, every 10 minutes, user Hub), for each work of the flow whose package is
queued (`youtube: queued`, the hub's flows._queue_video) and whose `publish_at` has come (the Tehran night rule
does not apply: makethecalls is in quiet_hours.NIGHT_FREE, an audience abroad):
  1. copies its out/ from the workshop (sudo: the studio user's /home/studio/hq-workspace/<ref>/out) and checks
     it: video.mp4 (H.264 1080x1920, 60-90 s), cover.jpg (a JPEG, at most 2 MB), title.txt (at most 100
     characters, ends « #Shorts»), caption.txt (the description), vote.txt (`A: WORD` / `B: WORD`), topic.txt
     (line 1 «<STORY> · Part n — <logline>»);
  2. THE CHANNEL GUARD: the profile's `channel` task must show "Make The Call" (the recipe pins every Studio
     route to UCx5pvetBrJ9lrs0Z_7_F-kg) and, when it reads the public page, @MakeTheCalls: never a wrong channel;
  3. never a duplicate: the work's key and the video's sha256 in the state, the title among the channel's Shorts
     (task `titles`);
  4. the original goes up as it is when YouTube takes it whole (H.264 yuv420p 9:16, at most 90 MB), else an
     upload copy; ONE `upload` (Public), the file spooled into the profile browser. YouTube keeps a draft from the
     attach step on: only a failure before it is tried again (at most 3 times); any later failure is state
     `check` (a person looks in Studio), never retried by itself;
  5. the Short's thumbnail = cover.jpg (task `thumbnail`, at most 3 tries; checked later on YouTube's public side);
  6. the hub is told: the work's run_meta.flow gets youtube=published, youtube_video_id, youtube_url (one
     UPDATE of that row; nothing else is written in the hub);
  7. the package for the owner's Instagram reel: video.mp4, cover.jpg, caption.txt copied to
     /home/Hub/makethecall/publish/<work ref>/.
Each upload's record in the state keeps video_id, url, the work ref, topic line 1, the story key and the vote
words (votes.py counts the comments from it). State: /home/Hub/sites/makethecall-youtube.json (600). An idle pass
reads one query and exits silently. Never prints a cookie, a token or a password.

    youtube.py                    one pass (the timer)
    youtube.py --dry-run          find, fetch and check (also works not due yet), print what would go up; no
                                  profile job, nothing written
    youtube.py --only W-001500    limit the pass to one work
    youtube.py --channel          read only: the profile's active channel and the guard's verdict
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
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "youtube"))
import ytweb as Y

HOME = Y.HOME  # /home/Hub/sites
STATE, LOCK = HOME / "makethecall-youtube.json", HOME / "youtube-mtc.lock"
TMP = HOME / "makethecall-tmp"
PUBLISH = Path(os.environ.get("MTC_PUBLISH", "/home/Hub/makethecall/publish"))
REPO = Path(__file__).resolve().parents[3]
RECIPE = REPO / "infra" / "egress" / "recipes" / "youtube-mtc.yaml"
WORKSPACE = Path("/home/studio/hq-workspace")
PROFILE = "youtube-mtc"
CHANNEL_ID, CHANNEL_NAME, HANDLE = "UCx5pvetBrJ9lrs0Z_7_F-kg", "Make The Call", "@MakeTheCalls"
OUT_FILES = ("video.mp4", "cover.jpg", "title.txt", "caption.txt", "vote.txt", "topic.txt")
PACKAGE = ("video.mp4", "cover.jpg", "caption.txt")
DURATION_S = (59.5, 90.5)
MAX_SOURCE = 400 * 1024 * 1024  # a video above this is not a 60-90 s Short
UPLOAD_CAP = 90 * 1024 * 1024  # under egress's upload cap (recipes.TASK_FILE_BYTES["upload"], 96 MB)
MAX_THUMB = 2 * 1024 * 1024  # YouTube's own cap for a custom thumbnail
TRIES, THUMB_TRIES = 3, 3
VERIFY_AFTER, VERIFY_GIVE_UP = timedelta(minutes=10), timedelta(minutes=40)
SIGNED_OUT_WAIT = timedelta(minutes=30)
TERMINAL = ("done", "exists", "check", "failed")
REF_RE = re.compile(r"W-\d{3,9}")
VOTE_RE = re.compile(r"^\s*([AB])\s*[:=\-–—]\s*([A-Za-z][A-Za-z'’-]{0,23})\s*$")
DUE_SQL = r"""
    SELECT w.ref, w.run_meta -> 'flow' ->> 'key' AS key, w.run_meta -> 'flow' ->> 'day' AS day,
           w.run_meta -> 'flow' ->> 'publish_at' AS publish_at,
           ((w.run_meta -> 'flow' ->> 'publish_at')::timestamptz <= now()) AS due
      FROM work.work w
     WHERE w.run_meta -> 'flow' ->> 'key' LIKE 'makethecall\_%'
       AND w.run_meta -> 'flow' ->> 'account' = 'makethecalls'
       AND w.run_meta -> 'flow' ->> 'youtube' = 'queued'
       AND w.created_at > now() - interval '7 days'
     ORDER BY w.run_meta -> 'flow' ->> 'publish_at', w.created_at"""
MARK_SQL = """UPDATE work.work SET run_meta = jsonb_set(run_meta, '{flow}', (run_meta -> 'flow') || jsonb_build_object(
    'youtube', 'published', 'youtube_video_id', :'vid'::text, 'youtube_url', :'url'::text, 'youtube_at', now()))
 WHERE ref = :'ref' AND run_meta -> 'flow' ->> 'key' LIKE 'makethecall\\_%' AND run_meta -> 'flow' ->> 'youtube' = 'queued'"""


def log(msg: str) -> None:
    Y.log(msg)


def now() -> str:
    return Y.iso()


# ------------------------------------------------------------------ state
def load_state() -> dict:
    s = Y.load_json(STATE)
    s.setdefault("uploads", {})
    s.setdefault("runs", {})
    return s


def save_state(s: dict) -> None:
    Y.save_json(STATE, s)


def key_of(ref: str) -> str:
    return f"youtube:{HANDLE}|work:{ref}"


# ------------------------------------------------------------------ the package
def sudo(cmd: list[str], timeout: int = 300) -> subprocess.CompletedProcess:
    return Y.run(["sudo", "-n", *cmd], timeout=timeout)


def fetch_out(ref: str, dest: Path) -> list[str]:
    """The work's out/ (the studio user's) into `dest`; the names that are missing."""
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True, exist_ok=True)
    missing = []
    for name in OUT_FILES:
        src = WORKSPACE / ref / "out" / name
        if sudo(["test", "-f", str(src)]).returncode or sudo(["cp", str(src), str(dest / name)]).returncode:
            missing.append(name)
            continue
        sudo(["chown", f"{os.getuid()}:{os.getgid()}", str(dest / name)])
    return missing


def probe(path: Path) -> dict:
    r = Y.run(["ffprobe", "-v", "error", "-show_entries",
               "format=duration:stream=codec_type,codec_name,pix_fmt,width,height,r_frame_rate", "-of", "json",
               str(path)], timeout=60)
    try:
        return json.loads(r.stdout.decode() or "{}")
    except ValueError:
        return {}


def vstream(info: dict) -> dict:
    return next((s for s in info.get("streams") or [] if s.get("codec_type") == "video"), {})


def duration(info: dict) -> float:
    try:
        return float((info.get("format") or {}).get("duration") or 0)
    except (TypeError, ValueError):
        return 0.0


def clean_text(s: str) -> str:
    return s.replace("<", "").replace(">", "").replace("\r", "")  # YouTube refuses angle brackets


def make_title(raw: str) -> str:
    t = " ".join(clean_text(raw).split())
    if not t.endswith("#Shorts"):
        t = f"{t} #Shorts"
    return t


def parse_vote(text: str) -> dict | None:
    got = {}
    for ln in text.splitlines():
        m = VOTE_RE.match(ln)
        if m:
            got[m.group(1)] = m.group(2).upper()
    if set(got) != {"A", "B"} or got["A"] == got["B"]:
        return None
    return got


def story_of(topic_line: str) -> str:
    """«The Wrong Number · Part 2 — the caller knows your name» -> «The Wrong Number · Part 2»."""
    line = " ".join(topic_line.split())
    for sep in (" — ", " – ", " - "):
        if sep in line:
            return line.split(sep, 1)[0].strip()
    return line


def check_package(work: Path) -> tuple[str, dict]:
    """'' and the package's facts when everything is as the kit says, else why not."""
    info = probe(work / "video.mp4")
    v, dur = vstream(info), duration(info)
    if v.get("codec_name") != "h264" or (v.get("width"), v.get("height")) != (1080, 1920):
        return f"the video is {v.get('codec_name')} {v.get('width')}x{v.get('height')}, not h264 1080x1920", {}
    if not DURATION_S[0] <= dur <= DURATION_S[1]:
        return f"the video is {dur:.1f} s, not 60-90 s", {}
    if (work / "video.mp4").stat().st_size > MAX_SOURCE:
        return "the video is over its size", {}
    cover = work / "cover.jpg"
    if cover.read_bytes()[:3] != b"\xff\xd8\xff":
        return "cover.jpg is not a JPEG", {}
    if cover.stat().st_size > MAX_THUMB:
        return f"cover.jpg is {cover.stat().st_size / 1e6:.2f} MB, over YouTube's 2 MB", {}
    raw_title = (work / "title.txt").read_text("utf-8").strip()
    title = make_title(raw_title)
    if not raw_title or len(title) > 100:
        return f"title.txt is empty or over 100 characters ({len(title)})", {}
    caption = clean_text((work / "caption.txt").read_text("utf-8")).strip()
    if not caption:
        return "caption.txt is empty", {}
    vote = parse_vote((work / "vote.txt").read_text("utf-8"))
    if vote is None:
        return "vote.txt is not two lines `A: WORD` / `B: WORD`", {}
    topic = next((ln.strip() for ln in (work / "topic.txt").read_text("utf-8").splitlines() if ln.strip()), "")
    if not topic:
        return "topic.txt has no line 1", {}
    return "", {"title": title, "description": caption[:4900], "vote": vote, "topic": " ".join(topic.split())[:300],
                "story": story_of(topic), "duration": round(dur, 1), "info": info}


# ------------------------------------------------------------------ the video
def whole_short(info: dict, size: int) -> bool:
    v, dur = vstream(info), duration(info)
    w, h = int(v.get("width") or 0), int(v.get("height") or 0)
    return (v.get("codec_name") == "h264" and v.get("pix_fmt") == "yuv420p" and w > 0 and w * 16 == h * 9
            and 1 <= dur <= 180 and 0 < size <= UPLOAD_CAP)


def make_upload_copy(src: Path, dest: Path, info: dict) -> None:
    """Only when the original is over 90 MB (or not a Short as it is): 1080x1920 H.264 High CRF 16, BT.709, a VBV
    cap that keeps it under UPLOAD_CAP, AAC 192k 48 kHz stereo, faststart (bjtech/youtube.py's copy)."""
    dur = duration(info)
    if not 1 <= dur <= 180:
        raise ValueError(f"a Short is 1-180 s, this is {dur:.0f} s")
    audio = any(s.get("codec_type") == "audio" for s in info.get("streams") or [])
    kbps = max(2000, min(16000, int(UPLOAD_CAP * 8 * 0.92 / dur / 1000) - 192))
    vf = ("scale=1080:1920:force_original_aspect_ratio=decrease:flags=lanczos+accurate_rnd+full_chroma_int,"
          "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black,format=yuv420p,setsar=1")
    sound = ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"] if audio else ["-an"]
    r = Y.run(["nice", "-n", "10", "ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", str(src), "-map", "0:v:0",
               "-map", "0:a:0?", "-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-profile:v", "high",
               "-threads", "4", "-maxrate", f"{kbps}k", "-bufsize", f"{kbps}k", "-color_primaries", "bt709",
               "-color_trc", "bt709", "-colorspace", "bt709", *sound, "-movflags", "+faststart", str(dest)],
              timeout=1500)
    if r.returncode or not dest.is_file():
        raise RuntimeError(f"ffmpeg: {Y.tail(r.stderr)}")
    if dest.stat().st_size > UPLOAD_CAP:
        raise ValueError("the upload copy is over its cap")


def upload_file(work: Path, info: dict) -> Path:
    src = work / "video.mp4"
    if whole_short(info, src.stat().st_size):
        return src
    make_upload_copy(src, work / "upload.mp4", info)
    return work / "upload.mp4"


# ------------------------------------------------------------------ retry rule (bjtech/youtube.py's)
def attach_step() -> int:
    """The index of the `upload` task's first attach step: from it on, YouTube keeps a draft."""
    try:
        text = RECIPE.read_text("utf-8")
    except OSError:
        return 0
    body = text.split("\n  upload:", 1)[-1]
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


def norm_title(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("#Shorts", "")).strip().lower()


# ------------------------------------------------------------------ the profile's jobs
def guard() -> str:
    """'' when the profile acts as Make The Call, else why not ('expired' when signed out)."""
    ans = Y.call({"account": PROFILE, "task": "channel", "prompt": "read", "timeout_s": 110})
    if ans.get("error") == "expired":
        return "expired"
    active = " ".join(str(ans.get("text_md") or ans.get("text") or "").split())[:200]
    page = str((ans.get("notes") or {}).get("channels") or "")
    if not ans.get("ok") or CHANNEL_NAME.lower() not in active.lower():
        return f"the active channel is not {CHANNEL_NAME!r}: {active[:80]!r} ({ans.get('error') or 'ok'})"
    if page and HANDLE.lower() not in page.lower():
        return f"the pinned channel's public page is not {HANDLE}: {page[:80]!r}"
    return ""


def tell_hub(ref: str, vid: str, url: str) -> str:
    """The work's run_meta.flow: youtube=published and the video (psql variables, quoted by psql itself; they
    work only on stdin, not with -c)."""
    with tempfile.TemporaryFile() as f:
        f.write(MARK_SQL.encode() + b";\n")
        f.seek(0)
        r = Y.run(["docker", "exec", "-i", Y.PG, "psql", "-U", "postgres", "-d", "hq", "-X", "-At", "-v",
                   "ON_ERROR_STOP=1", "-v", f"ref={ref}", "-v", f"vid={vid}", "-v", f"url={url}"], stdin=f, timeout=60)
    out = r.stdout.decode().strip()
    return "" if not r.returncode and out.endswith("UPDATE 1") else f"the hub was not told ({out or Y.tail(r.stderr, 1)})"


def keep_package(ref: str, work: Path) -> str:
    """video.mp4, cover.jpg and caption.txt for the owner's Instagram reel: /home/Hub/makethecall/publish/<ref>/."""
    dest = PUBLISH / ref
    try:
        dest.mkdir(parents=True, exist_ok=True)
        for name in PACKAGE:
            shutil.copyfile(work / name, dest / name)
    except OSError as e:
        return f"the reel package was not copied ({e.__class__.__name__}: {str(e)[:120]})"
    return str(dest)


def upload_one(state: dict, row: dict, work: Path, pkg: dict, sha: str, first_attach: int) -> None:
    ref = row["ref"]
    up = state["uploads"].setdefault(key_of(ref), {"work": ref})
    up.update(sha=sha, title=pkg["title"], topic=pkg["topic"], story=pkg["story"], vote=pkg["vote"],
              publish_at=row.get("publish_at"), flow=row.get("key"), day=row.get("day"))
    name = f"mtc-{sha[:16]}.mp4"
    video = upload_file(work, pkg["info"])
    log(f"{ref}: uploading \"{pkg['title']}\" ({video.stat().st_size / 1e6:.1f} MB, "
        f"{'original' if video.name == 'video.mp4' else 'copy'})")
    up["tries"] = up.get("tries", 0) + 1
    up["tried_at"] = now()
    save_state(state)  # a crash from here on still counts the try
    try:
        Y.spool_put(PROFILE, video, name)
        ans = Y.call({"account": PROFILE, "task": "upload", "prompt": pkg["title"], "description": pkg["description"],
                      "visibility": "public", "spooled": [name], "timeout_s": 600})
    finally:
        Y.spool_drop(PROFILE, [name])
    m = Y.VIDEO_URL.search(str(ans.get("text_md") or "") + " " + str(ans.get("partial") or ""))
    if ans.get("ok") and m:
        vid = m.group(1)
        up.update(status="done", video_id=vid, url=f"https://youtube.com/shorts/{vid}", at=now())
        up.pop("why", None)
        log(f"{ref}: uploaded Public {up['url']}")
        up["hub"] = tell_hub(ref, vid, up["url"]) or "told"
        up["package"] = keep_package(ref, work)
        for note in (up["hub"], up["package"]):
            if note.startswith("the "):
                log(f"{ref}: {note}")
        return
    if ans.get("error") == "expired":
        state["signed_out_at"] = now()
    if not may_retry(ans, first_attach):
        up.update(status="check", why=f"may be on YouTube as a draft or a Short: {Y.why(ans)}", at=now())
        log(f"{ref}: CHECK Studio by hand, the upload got past its file ({up['why']})")
    elif up["tries"] >= TRIES:
        up.update(status="failed", why=Y.why(ans), at=now())
        log(f"{ref}: upload failed {TRIES} times before its file went in, given up ({Y.why(ans)})")
    else:
        up["why"] = Y.why(ans)
        log(f"{ref}: upload failed before its file went in, tried again next run ({Y.why(ans)})")


def thumb_due(up: dict) -> bool:
    return (up.get("status") == "done" and bool(Y.YT_ID.fullmatch(str(up.get("video_id") or "")))
            and up.get("thumb_set") != "yes" and up.get("thumb_tries", 0) < THUMB_TRIES)


def set_thumbnail(state: dict, up: dict) -> None:
    cover = PUBLISH / str(up.get("work")) / "cover.jpg"
    if not cover.is_file() or cover.stat().st_size > MAX_THUMB:
        up.update(thumb_tries=THUMB_TRIES, thumb_set="no", thumb_why=f"no cover.jpg of at most 2 MB at {cover}")
        log(f"{up.get('work')}: {up['thumb_why']}")
        return
    up["thumb_tries"] = up.get("thumb_tries", 0) + 1
    save_state(state)
    name = f"mtc-{up['video_id']}-cover.jpg"
    try:
        Y.spool_put(PROFILE, cover, name)
        ans = Y.call({"account": PROFILE, "task": "thumbnail", "prompt": "thumbnail", "video_id": up["video_id"],
                      "spooled": [name], "timeout_s": 180})
    finally:
        Y.spool_drop(PROFILE, [name])
    if ans.get("error") in ("busy", "expired", "refused") or str(ans.get("error") or "").startswith("http_"):
        up["thumb_tries"] -= 1  # not the page's answer: tried again next run, no try counted
        if ans.get("error") == "expired":
            state["signed_out_at"] = now()
        log(f"{up.get('work')}: thumbnail not set yet, tried again next run ({Y.why(ans)})")
        return
    up.update(thumb_set="yes" if ans.get("ok") else "no", thumb_at=now())
    if ans.get("ok"):
        up.pop("thumb_why", None)
        log(f"{up.get('work')}: thumbnail set (cover.jpg) on {up.get('url')}")
    else:
        up["thumb_why"] = Y.why(ans)
        log(f"{up.get('work')}: thumbnail not set ({up['thumb_why']}; try {up['thumb_tries']} of {THUMB_TRIES})")


def verify_thumbnail(up: dict) -> None:
    """A thumbnail Studio said it saved, checked on YouTube's public side; still missing 40 minutes after its
    Save, it is set again (within THUMB_TRIES)."""
    if (up.get("status") != "done" or up.get("thumb_set") != "yes" or up.get("thumb_verified") == "yes"
            or not up.get("thumb_at")):
        return
    age = Y.now() - (Y.parse(up["thumb_at"]) or Y.now())
    if age < VERIFY_AFTER:
        return
    got = Y.public_thumb(str(up["video_id"]))
    if got:
        up.update(thumb_verified="yes", thumb_verified_at=now())
    elif got is False and age >= VERIFY_GIVE_UP:
        up.update(thumb_set="no", thumb_why="YouTube shows no custom thumbnail after Studio said saved: set again")
        log(f"{up.get('work')}: {up['thumb_why']}")


# ------------------------------------------------------------------ one pass
def one_pass(args) -> int:
    state = load_state()
    before = json.dumps(state, sort_keys=True)
    out = state.get("signed_out_at")
    if out and not args.dry_run and Y.now() - (Y.parse(out) or Y.now()) < SIGNED_OUT_WAIT:
        return 0
    state.pop("signed_out_at", None)
    rows = [r for r in Y.sql(DUE_SQL) if REF_RE.fullmatch(str(r.get("ref") or ""))
            and (not args.only or r["ref"] == args.only)]
    todo = []  # (row, work dir, package, sha)
    for row in rows:
        ref = row["ref"]
        if (state["uploads"].get(key_of(ref)) or {}).get("status") in TERMINAL:
            continue
        if not row.get("due") and not args.dry_run:
            continue
        work = TMP / ref
        missing = fetch_out(ref, work)
        why_not, pkg = (f"out/ lacks {', '.join(missing)}", {}) if missing else check_package(work)
        if why_not:
            if not args.dry_run:
                state["runs"][ref] = {"status": "waiting" if missing else "blocked", "why": why_not[:300], "at": now()}
            log(f"{ref}: not uploaded: {why_not[:200]}")
            continue
        sha = Y.sha256(work / "video.mp4")
        other = next((k for k, u in state["uploads"].items() if k != key_of(ref) and u.get("sha") == sha), None)
        if other:
            if not args.dry_run:
                state["uploads"].setdefault(key_of(ref), {"work": ref}).update(
                    status="exists", sha=sha, why=f"the same video as {other}", at=now())
            log(f"{ref}: skipped, the same video as {other}")
            continue
        if args.dry_run:
            v = vstream(pkg["info"])
            size = (work / "video.mp4").stat().st_size
            log(f"--- {key_of(ref)} ({'due' if row.get('due') else 'not due until ' + str(row.get('publish_at'))})\n"
                f"video: {v.get('codec_name')} {v.get('width')}x{v.get('height')} {pkg['duration']} s "
                f"{size / 1e6:.1f} MB -> {'original' if whole_short(pkg['info'], size) else 'upload copy'}; "
                f"cover {(work / 'cover.jpg').stat().st_size / 1e6:.2f} MB\n"
                f"title: {pkg['title']}\nstory: {pkg['story']} | vote A={pkg['vote']['A']} B={pkg['vote']['B']}\n"
                f"topic: {pkg['topic']}\n\n{pkg['description']}\n")
            continue
        todo.append((row, work, pkg, sha))
    if args.dry_run:
        done = [u for u in state["uploads"].values() if u.get("status") == "done"]
        log(f"dry run: {len(rows)} queued work(s) of the flow; {len(done)} upload(s) in the state; nothing written")
        return 0
    for up in state["uploads"].values():
        verify_thumbnail(up)
    thumbs = [u for u in state["uploads"].values() if thumb_due(u)]
    if todo or thumbs:
        why_not = guard()
        if why_not:
            if why_not == "expired":
                state["signed_out_at"] = now()
                log("youtube-mtc is signed out: nothing uploaded (/home/Hub/bin/youtube_mtc_login.sh --force)")
            else:
                log(f"waiting: {why_not}")
            todo, thumbs = [], []
    titles = ""
    if todo:
        listed = Y.call({"account": PROFILE, "task": "titles", "prompt": "the channel's Shorts", "timeout_s": 90})
        if not listed.get("ok"):
            if listed.get("error") == "expired":
                state["signed_out_at"] = now()
            log(f"the channel's Shorts could not be read, tried again next run ({Y.why(listed)})")
            todo = []
        titles = norm_title(str(listed.get("text_md") or ""))
    first_attach = attach_step()
    for row, work, pkg, sha in todo:
        ref = row["ref"]
        if norm_title(pkg["title"]) and norm_title(pkg["title"]) in titles:
            state["uploads"].setdefault(key_of(ref), {"work": ref}).update(
                status="exists", sha=sha, title=pkg["title"], why="the channel has a Short of this title", at=now())
            log(f"{ref}: the channel already has \"{pkg['title']}\": not uploaded")
            continue
        try:
            upload_one(state, row, work, pkg, sha, first_attach)
        except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as e:
            log(f"{ref}: {str(e)[:200]} (tried again next run)")
        state["runs"].pop(ref, None)
        save_state(state)
        if state.get("signed_out_at"):
            break
        up = state["uploads"].get(key_of(ref)) or {}
        if thumb_due(up) and up not in thumbs:
            thumbs.append(up)
    for up in thumbs:
        if not thumb_due(up) or state.get("signed_out_at"):
            continue
        try:
            set_thumbnail(state, up)
        except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as e:
            log(f"{up.get('work')}: thumbnail: {str(e)[:200]} (tried again next run)")
        save_state(state)
    if json.dumps(state, sort_keys=True) != before:
        save_state(state)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only")
    ap.add_argument("--channel", action="store_true")
    args = ap.parse_args()
    if args.only and not REF_RE.fullmatch(args.only):
        ap.error("--only takes a work ref, e.g. W-001500")
    HOME.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    with open(LOCK, "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 0  # another pass has the profile
        if args.channel:
            why_not = guard()
            print(json.dumps({"profile": PROFILE, "expected": [CHANNEL_NAME, HANDLE, CHANNEL_ID],
                              "match": not why_not, "why": why_not}, ensure_ascii=False, indent=1))
            return 0
        try:
            return one_pass(args)
        except (RuntimeError, subprocess.TimeoutExpired) as e:
            log(f"error: {str(e)[:200]}")
            return 1


if __name__ == "__main__":
    sys.exit(main())

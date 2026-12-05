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
  5. the Short's thumbnail = cover.jpg (task `thumbnail`), checked on YouTube's public side (sardefault.jpg)
     10-40 minutes after Studio's Save and set again until it is there: 3 tries 40 minutes apart, then one every
     THUMB_SLOW up to THUMB_MAX, then a CHECK line (a person looks in Studio); the hand-made S1E1 Short too;
  6. the hub is told: the work's run_meta.flow gets youtube=published, youtube_video_id, youtube_url (one
     UPDATE of that row; nothing else is written in the hub);
  7. the package kept: video.mp4, cover.jpg, caption.txt copied to /home/Hub/makethecall/publish/<work ref>/;
  8. ⟨2026-12-05⟩ THE INSTAGRAM RULE (owner): Instagram gets exactly what goes to Shorts on @MakeTheCalls and nothing
     else (he posts it himself): after every Short that went up (an episode part, a long's cut), its IG package in
     /home/Hub/makethecall/reels/<Tehran day>/<short name>/: reel.mp4 (the same file; over 29 MB re-encoded 2-pass),
     cover.jpg (the Short's own cover), caption.txt (line 1 «<STORY> · PART n», the Short's description, no #Shorts).
⟨2026-12-02⟩ THE LONG STORIES (flow makethecall_long, 4 a week, 21:00 New York; kit makethecall-long): the same pass
takes them too: out/ = video.mp4 (H.264 16:9, at least 1920 wide, 10-13 minutes, -14 +-1 LUFS), thumbnail.jpg
(JPEG 1280x720, at most 2 MB), title.txt (at most 100 characters, no #Shorts), caption.txt (the description; the
chapters of chapters.txt are put in when missing), chapters.txt (0:00 first, each at least 10 s), tags.txt, vote.txt,
pin.txt, topic.txt. The channel guard, the dedupe (sha256, the work, the title in Studio's list: task `videos`), ONE
`upload_long` (Public, the thumbnail and tags in the same dialog; an upload copy only above LONG_CAP), then the
thumbnail again by `thumbnail` (at most 3 tries), the hub told (youtube=published, the url). A package that comes more
than LATE_GRACE after its hour is held to the next 21:00 New York (the same Tehran hour a day later): never a long at
New York's small hours. Nothing of the video is kept in the publish folder (thumbnail and texts only).

⟨2026-12-04⟩ THE DAILY LONG (owner: one long every day, ~8 min, its length ONE parameter: the long kit's format.json,
read through its tools/fmt.py: the duration window of a day from FORMAT's from_day on; earlier days keep 10-13 min)
and its CUTS: the long's session leaves cuts/ in its work folder (kit engine/cuts.py: reel + promo1-3, 9:16, each
with its cover, each past its gates; ⟨2026-12-05⟩ only a TRUE vertical cut: cuts.json `vertical`, never the 16:9 film
letterboxed on blur). As soon as the work is queued, this pass copies them to CUTS/<ref>/ (no separate Instagram reel
of the long any more: each cut reaches the owner's REELS/ folder as the Short it became, step 8). Once the long is up (Public), each cut gets a slot on the next New York day (CUT_SLOTS) and goes up
as a Public Short (at most one a pass): its title + « #Shorts», its caption + the episode's link, then its cover as
the custom thumbnail (checked on YouTube's public side, as every Short's); its «related video» = ITS episode
(growth `related`) only when RELATED is on (it is off: Studio refuses the picker to the Editor account). Never a duplicate (sha256, the work and cut name, the title among the channel's Shorts).

⟨2026-12-02⟩ GROWTH (watch time and subscribers), at most GROWTH_JOBS Studio jobs a pass after the uploads, every
upload once: the vote question pinned as the channel's comment (`comment_pin`: a long's pin.txt, a Short's vote
words); each upload into its series playlist (`playlist_new` once, `playlist_add`: the long stories into
LONG_PLAYLIST, each Short story's parts into «<story> — every part»); each new Short's «related video» = the newest
long story (`related`), so the Shorts send their viewers to the long. Each job at most 3 tries, then `check`.

Each upload's record in the state keeps video_id, url, the work ref, topic line 1, the story key and the vote
words (votes.py counts the comments from it; a long's into the long kit's series/votes.json). State: /home/Hub/sites/makethecall-youtube.json (600). An idle pass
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
import hashlib
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "youtube"))
sys.path.insert(1, str(Path(__file__).resolve().parents[2] / "kits" / "makethecall-long" / "tools"))
from zoneinfo import ZoneInfo  # noqa: E402

import fmt as FMT  # noqa: E402  (the long's ONE length parameter: format.json)
import ytweb as Y  # noqa: E402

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
LONG_KEY = "makethecall_long"
LONG_FILES = ("video.mp4", "thumbnail.jpg", "title.txt", "caption.txt", "chapters.txt", "tags.txt", "vote.txt",
              "pin.txt", "topic.txt")
LONG_KEEP = ("thumbnail.jpg", "title.txt", "caption.txt", "chapters.txt", "tags.txt", "vote.txt", "pin.txt", "topic.txt")
LONG_DURATION_S = (600.0, 800.0)  # 10-13 minutes and the end screen (the days before FORMAT's from_day)
FORMAT = REPO / "automations" / "kits" / "makethecall-long" / "format.json"
# ⟨2026-12-04⟩ the long's cuts (kit engine/cuts.py): copied here once queued; ⟨12-05⟩ IG packages: REELS/<day>/<short>/
CUTS = HOME / "makethecall-cuts"
REELS = Path(os.environ.get("MTC_REELS", "/home/Hub/makethecall/reels"))
CUT_NAMES = ("reel", "promo1", "promo2", "promo3")
NY = ZoneInfo("America/New_York")
CUT_SLOTS = {"promo1": "08:30", "reel": "12:30", "promo2": "16:30", "promo3": "19:30"}  # New York, the day after
CUT_GAP = timedelta(minutes=50)  # a late long: its cuts still at least this far apart
CUT_DURATION = (15.0, 90.5)
REELS_KEEP = timedelta(days=14)
# under egress's upload_long cap (recipes.TASK_FILE_BYTES, ⟨2026-12-04⟩ 3 GiB: a 27-30 minute long at 1440p)
LONG_CAP = 3000 * 1024 * 1024
LUFS, LUFS_TOL = -14.0, 1.0
LATE_GRACE = timedelta(minutes=90)
LONG_PLAYLIST = "Make The Call — Long Stories"
LONG_PLAYLIST_DESC = ("Every long Make The Call story: you are in it, you make the call, the comments decide what "
                      "happens next. New stories Sunday, Tuesday, Thursday and Saturday at 9 PM ET.")
SERIES_DESC = "Every part of «{story}», in order. You make the call; the comments decide the next part."
GROWTH_JOBS, GROWTH_TRIES = 2, 3
# ⟨2026-12-04⟩ the Shorts' «Related video»: OFF. youtube-mtc runs as dotcoin.me, the channel's EDITOR, in youtube-web,
# and Studio answers the Related-video picker with «You're all set — You already have access to this feature. Try
# refreshing the page» and no list (tested 12-04 14:31Z on C2yyGPdOXTU -> Long 01; the same as bjtech's Editor on
# 11-30). Only the channel's own account (makethecall.tv, its sign-in behind a captcha + SMS) could set it. On again =
# True here once that account signs in to youtube-mtc.
RELATED = False
PROCESS_WAIT = timedelta(minutes=5)  # (a just-uploaded video's page needs a moment before comments and playlists)
PACKAGE = ("video.mp4", "cover.jpg", "caption.txt")
DURATION_S = (59.5, 90.5)
MAX_SOURCE = 400 * 1024 * 1024  # a video above this is not a 60-90 s Short
UPLOAD_CAP = 90 * 1024 * 1024  # under egress's upload cap (recipes.TASK_FILE_BYTES["upload"], 96 MB)
MAX_THUMB = 2 * 1024 * 1024  # YouTube's own cap for a custom thumbnail
TRIES, THUMB_TRIES = 3, 3
VERIFY_AFTER, VERIFY_GIVE_UP = timedelta(minutes=10), timedelta(minutes=40)
# ⟨2026-12-03⟩ a Short's cover still not its public thumbnail after THUMB_TRIES: one more try every THUMB_SLOW, up
# to THUMB_MAX tries in all (~1.5 days), then a CHECK line; Studio's own «verify» words count as not set
THUMB_SLOW, THUMB_MAX = timedelta(hours=6), 8
THUMB_REFUSED = re.compile(r"verify|verification|not eligible|phone number", re.I)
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
    s.setdefault("holds", {})
    s.setdefault("playlists", {})
    s.setdefault("cuts", {})
    return s


def save_state(s: dict) -> None:
    Y.save_json(STATE, s)


def key_of(ref: str) -> str:
    return f"youtube:{HANDLE}|work:{ref}"


# ------------------------------------------------------------------ the package
def sudo(cmd: list[str], timeout: int = 300) -> subprocess.CompletedProcess:
    return Y.run(["sudo", "-n", *cmd], timeout=timeout)


def fetch_out(ref: str, dest: Path, names: tuple[str, ...] = OUT_FILES) -> list[str]:
    """The work's out/ (the studio user's) into `dest`; the names that are missing."""
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True, exist_ok=True)
    missing = []
    for name in names:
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


# ------------------------------------------------------------------ the long story's package
CHAPTER_RE = re.compile(r"^\s*((?:\d{1,2}:)?\d{1,2}:\d{2})\s+(\S.*)$")


def secs(stamp: str) -> int:
    out = 0
    for part in stamp.split(":"):
        out = out * 60 + int(part)
    return out


def parse_chapters(text: str) -> list[tuple[int, str]]:
    """YouTube's own chapter rule: the first at 0:00, at least three, each at least 10 s; [] when not so."""
    got = []
    for ln in text.splitlines():
        m = CHAPTER_RE.match(ln)
        if m:
            got.append((secs(m.group(1)), m.group(2).strip()))
    if len(got) < 3 or got[0][0] != 0 or any(b[0] - a[0] < 10 for a, b in itertools.pairwise(got)):
        return []
    return got


def loudness(path: Path) -> float | None:
    r = Y.run(["nice", "-n", "10", "ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af", "ebur128",
               "-f", "null", "-"], timeout=900)
    got = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr.decode("utf-8", "replace"))
    return float(got[-1]) if got else None


def long_description(caption: str, chapters: list[tuple[int, str]], chapters_text: str) -> str:
    """The session's description; its chapters put in after the first paragraph when it has none (YouTube makes
    chapters only from a 0:00 line in the description)."""
    if parse_chapters(caption):
        return caption
    lines = "\n".join(ln.strip() for ln in chapters_text.splitlines() if CHAPTER_RE.match(ln))
    head, sep, rest = caption.partition("\n\n")
    return f"{head}\n\n{lines}\n\n{rest}".strip() if sep else f"{caption}\n\n{lines}"


def clean_tags(raw: str) -> str:
    tags, size = [], 0
    for t in re.split(r"[,\n]", clean_text(raw)):
        t = " ".join(t.replace("#", "").split())
        if not t or t.lower() in (x.lower() for x in tags) or len(t) > 100:
            continue
        if size + len(t) + 1 > 480:  # (YouTube: 500 characters with its own separators)
            break
        tags.append(t)
        size += len(t) + 1
    return ",".join(tags)


def long_window(day: str | None) -> tuple[float, float]:
    """⟨2026-12-04⟩ the duration window of the long published on `day` (Tehran): the kit's format.json (one
    parameter) from its from_day on, 10-13 minutes before."""
    lo, hi = FMT.for_day(day, FMT.load(FORMAT))["duration_s"]
    return float(lo), float(hi)


def check_long_package(work: Path, day: str | None = None) -> tuple[str, dict]:
    """'' and the long's facts when everything is as the long kit says, else why not."""
    info = probe(work / "video.mp4")
    v, dur = vstream(info), duration(info)
    w, h = int(v.get("width") or 0), int(v.get("height") or 0)
    if v.get("codec_name") != "h264" or w < 1920 or not h or abs(w / h - 16 / 9) > 0.01:
        return f"the video is {v.get('codec_name')} {w}x{h}, not h264 16:9 at least 1920 wide", {}
    lo, hi = long_window(day) if day is not None else LONG_DURATION_S
    if not lo <= dur <= hi:
        return f"the video is {dur:.0f} s, not {lo / 60:g}-{hi / 60:g} minutes", {}
    if not any(s.get("codec_type") == "audio" for s in info.get("streams") or []):
        return "the video has no sound", {}
    thumb = work / "thumbnail.jpg"
    tv = vstream(probe(thumb))
    if thumb.read_bytes()[:3] != b"\xff\xd8\xff" or thumb.stat().st_size > MAX_THUMB:
        return "thumbnail.jpg is not a JPEG of at most 2 MB", {}
    if (tv.get("width"), tv.get("height")) != (1280, 720):
        return f"thumbnail.jpg is {tv.get('width')}x{tv.get('height')}, not 1280x720", {}
    title = " ".join(clean_text((work / "title.txt").read_text("utf-8")).split())
    if not title or len(title) > 100 or "#shorts" in title.lower():
        return f"title.txt is empty, over 100 characters or a Short's ({len(title)})", {}
    chapters_text = (work / "chapters.txt").read_text("utf-8")
    chapters = parse_chapters(chapters_text)
    if not chapters or chapters[-1][0] >= dur:
        return "chapters.txt is not YouTube chapters (0:00 first, at least 3, each at least 10 s, inside the video)", {}
    caption = clean_text((work / "caption.txt").read_text("utf-8")).strip()
    if not caption:
        return "caption.txt is empty", {}
    desc = long_description(caption, chapters, chapters_text)
    if len(desc) > 4900:
        return f"the description is {len(desc)} characters, over YouTube's 5000", {}
    vote = parse_vote((work / "vote.txt").read_text("utf-8"))
    if vote is None:
        return "vote.txt is not two lines `A: WORD` / `B: WORD`", {}
    pin = " ".join(clean_text((work / "pin.txt").read_text("utf-8")).split())
    if not pin or len(pin) > 500:
        return "pin.txt is empty or over 500 characters", {}
    topic = next((ln.strip() for ln in (work / "topic.txt").read_text("utf-8").splitlines() if ln.strip()), "")
    if not topic:
        return "topic.txt has no line 1", {}
    lufs = loudness(work / "video.mp4")
    if lufs is None or abs(lufs - LUFS) > LUFS_TOL:
        return f"the sound is {lufs} LUFS, not {LUFS:g} +-{LUFS_TOL:g}", {}
    return "", {"title": title, "description": desc, "tags": clean_tags((work / "tags.txt").read_text("utf-8")),
                "vote": vote, "pin": pin[:500], "topic": " ".join(topic.split())[:300], "story": story_of(topic),
                "duration": round(dur, 1), "lufs": lufs, "chapters": len(chapters), "info": info}


def long_upload_file(work: Path, info: dict) -> Path:
    """The original when YouTube's upload task takes it (H.264 yuv420p, at most LONG_CAP), else a copy at its own
    size, CRF 16 with a rate cap that keeps it under LONG_CAP (BT.709, AAC 192k, faststart)."""
    src = work / "video.mp4"
    v = vstream(info)
    if v.get("pix_fmt") == "yuv420p" and src.stat().st_size <= LONG_CAP:
        return src
    dur = duration(info)
    kbps = max(4000, min(40000, int(LONG_CAP * 8 * 0.93 / max(dur, 1) / 1000) - 192))
    dest = work / "upload.mp4"
    r = Y.run(["nice", "-n", "10", "ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", str(src), "-map", "0:v:0",
               "-map", "0:a:0", "-vf", "format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
               "-profile:v", "high", "-threads", "3", "-maxrate", f"{kbps}k", "-bufsize", f"{2 * kbps}k",
               "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a",
               "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", str(dest)], timeout=7200)
    if r.returncode or not dest.is_file():
        raise RuntimeError(f"ffmpeg: {Y.tail(r.stderr)}")
    if dest.stat().st_size > LONG_CAP:
        raise ValueError("the long's upload copy is over its cap")
    return dest


# ⟨2026-12-05⟩ owner: «هر لحظه ای که آماده بود و تمام فیلتر هارو رد کرده بود منتشر بشه» — a late long goes out the
# moment its package passes every gate (check_long_package + the session's review), no hold to the next 21:00 NY.
# (makethecalls is night-free.) On-time longs still wait for their publish_at. False = the old hold.
LATE_GOES_NOW = True


def hold_until(publish_at: datetime, now_: datetime) -> datetime:
    """A long whose package came more than LATE_GRACE after its hour: the same hour on the next day still ahead
    (21:00 New York again), never at New York's small hours."""
    t = publish_at
    while t + LATE_GRACE < now_:
        t += timedelta(days=1)
    return t


def out_stamp(ref: str, names: tuple[str, ...]) -> str:
    """The sizes and times of the work's out/ files (one sudo stat): unchanged = the same package."""
    paths = [str(WORKSPACE / ref / "out" / n) for n in names]
    r = sudo(["stat", "-c", "%n %s %Y", *paths])
    return hashlib.sha256(r.stdout + str(r.returncode).encode()).hexdigest()[:16]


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
def attach_step(task: str = "upload") -> int:
    """The index of the task's (`upload`, `upload_long`) first attach step: from it on, YouTube keeps a draft."""
    try:
        text = RECIPE.read_text("utf-8")
    except OSError:
        return 0
    body = text.split(f"\n  {task}:", 1)[-1]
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


# ⟨2026-12-05⟩ THE INSTAGRAM RULE (owner): Instagram gets exactly what goes to YouTube Shorts on @MakeTheCalls and
# nothing else (he posts it himself). After every Short that went up (a daily episode part, a long's cut): its IG
# package in REELS/<Tehran day>/<short name>/: reel.mp4 (the same video; over IG_MAX re-encoded, 2-pass), cover.jpg (the
# Short's own vertical cover) and caption.txt (line 1 «<STORY> · PART n», then the Short's description, no #Shorts).
IG_MAX = 29 * 1024 * 1024
SHORTS_TAG = re.compile(r"\s*#shorts\b", re.I)


def ig_text(first: str, description: str) -> str:
    body = "\n".join(SHORTS_TAG.sub("", ln).rstrip() for ln in clean_text(description).splitlines())
    return (" ".join(first.split()) + "\n\n" + body.strip()).strip() + "\n"


def part_line(story: str) -> str:
    """«The Wrong Number · Part 2» -> «The Wrong Number · PART 2» (a story with no part: · PART 1)."""
    m = re.search(r"\s*·\s*part\s*(\d+)\s*$", story, re.I)
    base = story[: m.start()].strip() if m else story.strip()
    return f"{base} · PART {m.group(1) if m else 1}"


def ig_video(src: Path, dest: Path) -> str:
    """The Short's file for IG: as it is when ≤ IG_MAX, else 2-pass libx264 slow to fit (1080x1920, BT.709, AAC
    192k, +faststart)."""
    if src.stat().st_size <= IG_MAX:
        shutil.copyfile(src, dest)
        return ""
    dur = duration(probe(src))
    if dur <= 0:
        return "its length is unknown"
    kbps = int(IG_MAX * 8 * 0.95 / dur / 1000) - 192
    with tempfile.TemporaryDirectory(dir=str(dest.parent)) as td:
        log_base = str(Path(td) / "pass")
        common = ["-c:v", "libx264", "-preset", "slow", "-b:v", f"{kbps}k", "-maxrate", f"{int(kbps * 1.5)}k",
                  "-bufsize", f"{kbps * 2}k", "-pix_fmt", "yuv420p", "-profile:v", "high", "-vf",
                  "scale=1080:1920:flags=lanczos", "-color_primaries", "bt709", "-color_trc", "bt709",
                  "-colorspace", "bt709", "-color_range", "tv", "-passlogfile", log_base]
        r1 = subprocess.run(["nice", "-n", "10", "ffmpeg", "-v", "error", "-y", "-i", str(src), *common, "-pass", "1",
                             "-an", "-f", "mp4", os.devnull], capture_output=True, timeout=3600)
        r2 = subprocess.run(["nice", "-n", "10", "ffmpeg", "-v", "error", "-y", "-i", str(src), *common, "-pass", "2",
                             "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(dest)],
                            capture_output=True, timeout=3600)
    if r1.returncode or r2.returncode or not dest.exists():
        return "the re-encode failed: " + Y.tail(r2.stderr or r1.stderr, 1)
    if dest.stat().st_size > IG_MAX:
        return f"the re-encode is {dest.stat().st_size / 1e6:.1f} MB, over 29 MB"
    return ""


def ig_package(name: str, video: Path, cover: Path, first: str, description: str) -> str:
    """The IG package of ONE Short that went up; its folder, or why not (the Short stays up either way)."""
    dest = REELS / datetime.now(Y.TEHRAN).date().isoformat() / name
    try:
        dest.mkdir(parents=True, exist_ok=True)
        why = ig_video(video, dest / "reel.mp4")
        if why:
            (dest / "reel.mp4").unlink(missing_ok=True)
            return f"the IG package of {name} was not made: {why}"
        shutil.copyfile(cover, dest / "cover.jpg")
        (dest / "caption.txt").write_text(ig_text(first, description), "utf-8")
    except (OSError, subprocess.SubprocessError) as e:
        return f"the IG package of {name} was not made ({e.__class__.__name__}: {str(e)[:120]})"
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
        up["ig"] = ig_package(ref, video if video.exists() else work / "video.mp4", work / "cover.jpg",
                              part_line(pkg["story"] or pkg["title"]), pkg["description"])
        for note in (up["hub"], up["package"], up["ig"]):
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


def keep_long(ref: str, work: Path) -> str:
    """The long's texts and thumbnail (never its video) in /home/Hub/makethecall/publish/<ref>/."""
    dest = PUBLISH / ref
    try:
        dest.mkdir(parents=True, exist_ok=True)
        for name in LONG_KEEP:
            shutil.copyfile(work / name, dest / name)
    except OSError as e:
        return f"the long's package was not copied ({e.__class__.__name__}: {str(e)[:120]})"
    return str(dest)


def upload_long_one(state: dict, row: dict, work: Path, pkg: dict, sha: str, first_attach: int) -> None:
    """ONE `upload_long` (Public; the thumbnail and the tags in the same dialog), as upload_one's rules."""
    ref = row["ref"]
    up = state["uploads"].setdefault(key_of(ref), {"work": ref})
    up.update(kind="long", sha=sha, title=pkg["title"], topic=pkg["topic"], story=pkg["story"], vote=pkg["vote"],
              pin=pkg["pin"], publish_at=row.get("publish_at"), flow=row.get("key"), day=row.get("day"))
    video = long_upload_file(work, pkg["info"])
    v_name, t_name = f"mtc-long-{sha[:16]}.mp4", f"mtc-long-{sha[:16]}.jpg"
    log(f"{ref}: uploading the long \"{pkg['title']}\" ({video.stat().st_size / 1e6:.0f} MB, "
        f"{pkg['duration'] / 60:.1f} min, {pkg['lufs']} LUFS, {'original' if video.name == 'video.mp4' else 'copy'})")
    up["tries"] = up.get("tries", 0) + 1
    up["tried_at"] = now()
    save_state(state)
    try:
        Y.spool_put(PROFILE, video, v_name)
        Y.spool_put(PROFILE, work / "thumbnail.jpg", t_name)
        ans = Y.call({"account": PROFILE, "task": "upload_long", "prompt": pkg["title"],
                      "description": pkg["description"], "tags": pkg["tags"], "visibility": "public",
                      "spooled": [v_name, t_name], "timeout_s": 1500})
    finally:
        Y.spool_drop(PROFILE, [v_name, t_name])
    m = Y.VIDEO_URL.search(json.dumps(ans, ensure_ascii=False))
    if ans.get("ok") and m:
        vid = m.group(1)
        up.update(status="done", video_id=vid, url=f"https://youtu.be/{vid}", at=now())
        up.pop("why", None)
        log(f"{ref}: the long is up, Public {up['url']}")
        up["hub"] = tell_hub(ref, vid, up["url"]) or "told"
        up["package"] = keep_long(ref, work)
        for note in (up["hub"], up["package"]):
            if note.startswith("the "):
                log(f"{ref}: {note}")
        return
    if ans.get("error") == "expired":
        state["signed_out_at"] = now()
    if not may_retry(ans, first_attach):
        up.update(status="check", why=f"may be on YouTube as a draft or public: {Y.why(ans)}", at=now())
        log(f"{ref}: CHECK Studio by hand, the long's upload got past its file ({up['why']})")
    elif up["tries"] >= TRIES:
        up.update(status="failed", why=Y.why(ans), at=now())
        log(f"{ref}: the long's upload failed {TRIES} times before its file went in, given up ({Y.why(ans)})")
    else:
        up["why"] = Y.why(ans)
        log(f"{ref}: the long's upload failed before its file went in, tried again next run ({Y.why(ans)})")


def thumb_due(up: dict) -> bool:
    if not (up.get("status") == "done" and bool(Y.YT_ID.fullmatch(str(up.get("video_id") or "")))
            and up.get("thumb_set") != "yes"):
        return False
    tries = up.get("thumb_tries", 0)
    if tries < THUMB_TRIES:
        return True
    last = Y.parse(up.get("thumb_tried_at") or up.get("thumb_at"))
    return tries < THUMB_MAX and (last is None or Y.now() - last >= THUMB_SLOW)


def thumb_check_line(up: dict) -> None:
    """The last try is spent: one CHECK line (a person looks in Studio), never again for this Short."""
    if up.get("thumb_tries", 0) >= THUMB_MAX and up.get("thumb_set") != "yes" and not up.get("thumb_alerted"):
        up["thumb_alerted"] = now()
        log(f"{up.get('work')}: CHECK Studio by hand, the cover is NOT the thumbnail of {up.get('url')} after "
            f"{up.get('thumb_tries')} tries ({up.get('thumb_why') or 'no reason'})")


def set_thumbnail(state: dict, up: dict) -> None:
    cover = Path(up["cover"]) if up.get("cover") else (
        PUBLISH / str(up.get("work")) / ("thumbnail.jpg" if up.get("kind") == "long" else "cover.jpg"))
    if not cover.is_file() or cover.stat().st_size > MAX_THUMB:
        up.update(thumb_tries=THUMB_MAX, thumb_set="no", thumb_why=f"no cover.jpg of at most 2 MB at {cover}")
        log(f"{up.get('work')}: {up['thumb_why']}")
        thumb_check_line(up)
        return
    up["thumb_tries"] = up.get("thumb_tries", 0) + 1
    up["thumb_tried_at"] = now()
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
    seen = " ".join(f"{ans.get('text_md') or ''} {(ans.get('notes') or {}).get('thumbnail') or ''}".split())
    ok = bool(ans.get("ok")) and not THUMB_REFUSED.search(seen)
    up.update(thumb_set="yes" if ok else "no", thumb_at=now(), thumb_seen=seen[:300])
    if ok:  # (Studio's Save only: thumb_verified once YouTube's public side shows it, verify_thumbnail)
        up.pop("thumb_why", None)
        log(f"{up.get('work')}: thumbnail saved in Studio (cover.jpg) on {up.get('url')}, try {up['thumb_tries']}; "
            "public check in 10-40 min")
    else:
        up["thumb_why"] = Y.why(ans) if not ans.get("ok") else f"Studio refused it: {seen[:200]}"
        log(f"{up.get('work')}: thumbnail not set ({up['thumb_why']}; try {up['thumb_tries']} of {THUMB_MAX})")
        thumb_check_line(up)


def verify_thumbnail(up: dict) -> None:
    """A thumbnail Studio said it saved, checked on YouTube's public side; still missing 40 minutes after its
    Save, it is set again (within THUMB_TRIES)."""
    if (up.get("status") != "done" or up.get("thumb_set") != "yes" or up.get("thumb_verified") == "yes"
            or not up.get("thumb_at") or up.get("kind") == "long"):  # (sardefault.jpg is a Short's)
        return
    age = Y.now() - (Y.parse(up["thumb_at"]) or Y.now())
    if age < VERIFY_AFTER:
        return
    got = Y.public_thumb(str(up["video_id"]))
    if got:
        up.update(thumb_verified="yes", thumb_verified_at=now())
        log(f"{up.get('work')}: the cover is the Short's public thumbnail, verified ({up.get('url')})")
    elif got is False and age >= VERIFY_GIVE_UP:
        up.update(thumb_set="no", thumb_why=f"YouTube shows no custom thumbnail {int(age.total_seconds() // 60)} min "
                                            "after Studio said saved (sardefault.jpg 404)")
        log(f"{up.get('work')}: {up['thumb_why']}: set again (try {up.get('thumb_tries', 0)} of {THUMB_MAX} done)")
        thumb_check_line(up)



# ------------------------------------------------------------------ ⟨2026-12-04⟩ the long's cuts (reel + 3 promos)
def cut_key(ref: str, name: str) -> str:
    return f"youtube:{HANDLE}|cut:{ref}:{name}"


def cut_ok(path: Path) -> str:
    """'' when a cut is a Short YouTube takes as it is (H.264 1080x1920, CUT_DURATION, with sound), else why not."""
    info = probe(path)
    v, dur = vstream(info), duration(info)
    if v.get("codec_name") != "h264" or (v.get("width"), v.get("height")) != (1080, 1920):
        return f"{path.name} is {v.get('codec_name')} {v.get('width')}x{v.get('height')}, not h264 1080x1920"
    if not CUT_DURATION[0] <= dur <= CUT_DURATION[1]:
        return f"{path.name} is {dur:.1f} s"
    if not any(st.get("codec_type") == "audio" for st in info.get("streams") or []):
        return f"{path.name} has no sound"
    return ""


def copy_cuts(state: dict, row: dict) -> None:
    """A queued long's cuts/ (its session's, engine/cuts.py) into CUTS/<ref>/, once; the reel to the owner's folder.
    A long with no cuts/ (the days before the daily format, or a session that made none) is recorded as such once
    its own upload is over, never waited for forever."""
    ref = row["ref"]
    rec = state.setdefault("cuts", {}).get(ref) or {}
    if rec.get("status") in ("copied", "none", "failed"):
        return
    src = WORKSPACE / ref / "cuts"
    got = sudo(["cat", str(src / "cuts.json")])
    if got.returncode or not got.stdout:
        long_up = state["uploads"].get(key_of(ref)) or {}
        if long_up.get("status") in TERMINAL:
            state["cuts"][ref] = {"status": "none", "why": "the long went out with no cuts/", "at": now()}
            log(f"{ref}: the long has no cuts (no cuts/cuts.json in its work folder)")
        elif rec.get("status") != "waiting":
            state["cuts"][ref] = {"status": "waiting", "why": "no cuts/cuts.json yet", "at": now()}
        return
    try:
        meta = json.loads(got.stdout.decode())
    except ValueError:
        state["cuts"][ref] = {"status": "waiting", "why": "cuts.json is not JSON (being written?)", "at": now()}
        return
    dest = CUTS / ref
    dest.mkdir(parents=True, exist_ok=True)
    long_title = " ".join(clean_text(str(meta.get("long_title") or "")).split())[:200]
    shorts, problems = [], []
    for c in meta.get("cuts") or []:
        name = str(c.get("name") or "")
        if name not in CUT_NAMES:
            continue
        if not c.get("ok"):
            problems.append(f"{name}: {'; '.join(c.get('problems') or ['not ok'])[:160]}")
            continue
        if not c.get("vertical"):  # ⟨2026-12-05⟩ the owner: a cut is never the 16:9 film letterboxed on blur
            problems.append(f"{name}: not a true vertical cut (cuts.json `vertical`: the kit's cuts.py of 12-05)")
            continue
        mp4, jpg = dest / f"{name}.mp4", dest / f"{name}_cover.jpg"
        bad = ""
        for f_src, f_dst in ((src / str(c.get("file") or f"{name}.mp4"), mp4),
                             (src / str(c.get("cover") or f"{name}_cover.jpg"), jpg)):
            with open(f_dst, "wb") as fh:
                rr = subprocess.run(["sudo", "-n", "cat", str(f_src)], stdout=fh, stderr=subprocess.PIPE, timeout=300)
            if rr.returncode or not f_dst.stat().st_size:
                bad = f"{f_src.name} could not be copied"
        bad = bad or cut_ok(mp4)
        if not bad and (jpg.read_bytes()[:3] != b"\xff\xd8\xff" or jpg.stat().st_size > MAX_THUMB):
            bad = f"{jpg.name} is not a JPEG of at most 2 MB (a Short never goes up without its cover)"
        title = make_title(str(c.get("title") or ""))
        if not bad and (not str(c.get("title") or "").strip() or len(title) > 100):
            bad = f"{name}: the title is empty or over 100 characters"
        if bad:
            problems.append(bad)
            mp4.unlink(missing_ok=True)
            jpg.unlink(missing_ok=True)
            continue
        shorts.append({"name": name, "kind": "reel" if name == "reel" else "promo", "file": str(mp4), "cover": str(jpg),
                       "sha": Y.sha256(mp4), "title": title, "caption": clean_text(str(c.get("caption") or "")).strip(),
                       "hook": str(c.get("hook") or "")[:80], "duration": c.get("duration"), "lufs": c.get("lufs"),
                       "status": "ready"})
    rec = {"status": "copied" if shorts else "failed", "day": row.get("day"), "long_title": long_title,
           "shorts": shorts, "problems": problems, "at": now(), "made": str(meta.get("made") or "")}
    # ⟨2026-12-05⟩ no separate Instagram reel of the long any more (the owner: IG gets exactly the Shorts): each cut
    # reaches REELS/ only once it is up as a Short (upload_cut -> ig_package)
    state["cuts"][ref] = rec
    log(f"{ref}: {len(shorts)} cut(s) copied ({', '.join(x['name'] for x in shorts)})"
        + (f"; NOT taken: {' | '.join(problems)}" if problems else ""))


RECOPY_DAYS = 3


def recopy_cuts(state: dict) -> None:
    """⟨2026-12-05⟩ A long's cuts made again after it went out (the owner held Long 02's letterboxed cuts: «fix, then
    build»), or made only after its upload: once its work folder's cuts.json is NEWER than the copy and all four cuts
    are ok and true vertical, they are copied again (held shorts replaced) and planned like new ones. A long whose
    cuts already went up (one done, check or exists) is never touched."""
    for ref, rec in list((state.get("cuts") or {}).items()):
        shorts = rec.get("shorts") or []
        held = any(x.get("status") == "held" for x in shorts)
        late = rec.get("status") in ("none", "waiting") and Y.parse(rec.get("at")) and Y.now() - Y.parse(rec["at"]) < timedelta(
            days=RECOPY_DAYS)
        if not (held or late) or any(x.get("status") in ("done", "check", "exists") for x in shorts):
            continue
        got = sudo(["cat", str(WORKSPACE / ref / "cuts" / "cuts.json")])
        if got.returncode or not got.stdout:
            continue
        try:
            meta = json.loads(got.stdout.decode())
        except ValueError:
            continue
        cuts = [c for c in meta.get("cuts") or [] if c.get("name") in CUT_NAMES]
        if str(meta.get("made") or "") <= str(rec.get("made") or rec.get("at") or "") or len(cuts) != len(CUT_NAMES) \
                or not all(c.get("ok") and c.get("vertical") for c in cuts):
            continue
        old = state["cuts"].pop(ref)
        try:
            copy_cuts(state, {"ref": ref, "day": old.get("day")})
        finally:
            if ref not in state["cuts"]:
                state["cuts"][ref] = old
        log(f"{ref}: its cuts were made again ({meta.get('made')}): copied again, planned like new ones")


def plan_cuts(rec: dict, long_up: dict) -> None:
    """Each cut's slot: CUT_SLOTS on the New York day after the long's (21:00 NY) publication; a slot already gone
    moves to now + CUT_GAP steps (never two Shorts closer than CUT_GAP)."""
    at = Y.parse(long_up.get("at")) or Y.now()
    ny_day = (at.astimezone(NY) - timedelta(hours=6)).date() + timedelta(days=1)  # (a long a little after midnight NY)
    floor = Y.now()
    for name in sorted(CUT_NAMES, key=CUT_SLOTS.__getitem__):  # (in the day's order)
        sh = next((x for x in rec.get("shorts") or [] if x["name"] == name and x.get("status") == "ready"), None)
        if sh is None or sh.get("slot"):
            continue
        hh, mm = (int(x) for x in CUT_SLOTS[name].split(":"))
        t = datetime(ny_day.year, ny_day.month, ny_day.day, hh, mm, tzinfo=NY).astimezone(timezone.utc)
        t = max(t, floor)
        sh["slot"] = Y.iso(t)
        floor = t + CUT_GAP
    rec["planned_at"] = now()


def cut_description(sh: dict, long_up: dict) -> str:
    vid = str(long_up.get("video_id") or "")
    title = str(long_up.get("title") or "")
    text = (f"{sh.get('caption') or ''}\n\n▶ The full story: https://youtu.be/{vid}\n"
            + (f"«{title}»\n" if title else "") + "\n#makethecall #whatwouldyoudo #shorts")
    return clean_text(text).strip()[:4900]


def upload_cut(state: dict, ref: str, sh: dict, long_up: dict, titles: str, first_attach: int) -> None:
    """ONE cut as a Public Short (upload_one's retry rules); then its cover as the thumbnail. Its record joins the
    uploads (key cut_key) so the thumbnail check and the related-video job treat it as every Short."""
    key = cut_key(ref, sh["name"])
    if norm_title(sh["title"]) in titles:
        sh.update(status="exists", why="the channel has a Short of this title", at=now())
        log(f"{ref}/{sh['name']}: the channel already has \"{sh['title']}\": not uploaded")
        return
    path = Path(sh["file"])
    if not path.is_file() or Y.sha256(path) != sh.get("sha"):
        sh.update(status="failed", why="its file is gone or changed", at=now())
        return
    other = next((k for k, u in state["uploads"].items() if k != key and u.get("sha") == sh["sha"]), None)
    if other:
        sh.update(status="exists", why=f"the same video as {other}", at=now())
        return
    info = probe(path)
    video = path if whole_short(info, path.stat().st_size) else None
    if video is None:
        make_upload_copy(path, path.with_name(f"{sh['name']}.upload.mp4"), info)
        video = path.with_name(f"{sh['name']}.upload.mp4")
    name = f"mtc-cut-{sh['sha'][:16]}.mp4"
    sh["tries"] = sh.get("tries", 0) + 1
    sh["tried_at"] = now()
    save_state(state)
    log(f"{ref}/{sh['name']}: uploading \"{sh['title']}\" ({video.stat().st_size / 1e6:.1f} MB)")
    try:
        Y.spool_put(PROFILE, video, name)
        ans = Y.call({"account": PROFILE, "task": "upload", "prompt": sh["title"],
                      "description": cut_description(sh, long_up), "visibility": "public", "spooled": [name],
                      "timeout_s": 600})
    finally:
        Y.spool_drop(PROFILE, [name])
        if video != path:
            video.unlink(missing_ok=True)
    m = Y.VIDEO_URL.search(str(ans.get("text_md") or "") + " " + str(ans.get("partial") or ""))
    if ans.get("ok") and m:
        vid = m.group(1)
        sh.update(status="done", video_id=vid, url=f"https://youtube.com/shorts/{vid}", at=now())
        sh.pop("why", None)
        state["uploads"][key] = {
            "work": f"{ref}/{sh['name']}", "status": "done", "video_id": vid, "url": sh["url"], "at": now(),
            "kind": "short", "cut": sh["name"], "sha": sh["sha"], "title": sh["title"], "story": "", "vote": {},
            "cover": sh["cover"], "long_id": long_up.get("video_id"), "long_title": long_up.get("title") or ""}
        log(f"{ref}/{sh['name']}: uploaded Public {sh['url']} (the episode: {long_up.get('url')})")
        # ⟨2026-12-05⟩ the owner's Instagram gets exactly this Short (the long's story is its PART 1)
        sh["ig"] = ig_package(f"{ref}-{sh['name']}", path, Path(sh["cover"]),
                              part_line(str(long_up.get("title") or ref)), cut_description(sh, long_up))
        if sh["ig"].startswith("the "):
            log(f"{ref}/{sh['name']}: {sh['ig']}")
        return
    if ans.get("error") == "expired":
        state["signed_out_at"] = now()
    if not may_retry(ans, first_attach):
        sh.update(status="check", why=f"may be on YouTube as a draft or a Short: {Y.why(ans)}", at=now())
        log(f"{ref}/{sh['name']}: CHECK Studio by hand, the upload got past its file ({sh['why']})")
    elif sh["tries"] >= TRIES:
        sh.update(status="failed", why=Y.why(ans), at=now())
        log(f"{ref}/{sh['name']}: upload failed {TRIES} times before its file went in, given up ({Y.why(ans)})")
    else:
        sh["why"] = Y.why(ans)
        log(f"{ref}/{sh['name']}: upload failed before its file went in, tried again next run ({Y.why(ans)})")


def due_cut(state: dict) -> tuple[str, dict, dict] | None:
    """The cut whose slot came first (its long uploaded), planning the slots of every long newly up; None if none."""
    out = []
    for ref, rec in (state.get("cuts") or {}).items():
        if rec.get("status") != "copied":
            continue
        long_up = state["uploads"].get(key_of(ref)) or {}
        if long_up.get("status") != "done" or not Y.YT_ID.fullmatch(str(long_up.get("video_id") or "")):
            continue
        if any(x.get("status") == "ready" and not x.get("slot") for x in rec.get("shorts") or []):
            plan_cuts(rec, long_up)
            log(f"{ref}: cuts planned " + ", ".join(
                f"{x['name']} {Y.parse(x['slot']).astimezone(NY):%m-%d %H:%M} NY" for x in rec["shorts"] if x.get("slot")))
        for x in rec.get("shorts") or []:
            at = Y.parse(x.get("slot"))
            if x.get("status") == "ready" and at and at <= Y.now():
                out.append((at, ref, x, long_up))
    if not out:
        return None
    _, ref, x, long_up = sorted(out, key=lambda r: r[0])[0]
    return ref, x, long_up


def prune_cuts(state: dict) -> None:
    """A cut's local copy goes once it is up with its thumbnail verified (or 7 days after its upload); the owner's
    reel folders after REELS_KEEP."""
    for ref, rec in (state.get("cuts") or {}).items():
        for x in rec.get("shorts") or []:
            up = state["uploads"].get(cut_key(ref, x["name"])) or {}
            gone = x.get("status") in ("done", "exists", "failed") and (
                up.get("thumb_verified") == "yes" or (Y.parse(x.get("at")) and Y.now() - Y.parse(x.get("at")) > timedelta(days=7)))
            if gone:
                for f in (x.get("file"), x.get("cover") if up.get("thumb_verified") == "yes" or x.get("status") != "done" else None):
                    if f and Path(f).exists():
                        Path(f).unlink()
                        x["file_removed"] = now()
    if REELS.is_dir():
        for d in REELS.iterdir():
            if d.is_dir() and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d.name):
                try:
                    old = Y.now() - datetime.fromisoformat(d.name).replace(tzinfo=timezone.utc) > REELS_KEEP
                except ValueError:
                    continue
                if old:
                    shutil.rmtree(d, ignore_errors=True)


# ------------------------------------------------------------------ growth (watch time and subscribers)
EP01_STATE = PUBLISH / "ep01_state.json"  # the hand-made S1E1 Short (2026-12-03)
LONG01_STATE = PUBLISH / "long01" / "state.json"  # the hand-made Long 01 (2026-12-03)
HAND_MADE = (
    (EP01_STATE, {"kind": "short", "story": "The Wrong Number · Part 1", "vote": {"A": "OPEN", "B": "COPS"},
                  "title": "The Wrong Number · Part 1"}),
    (LONG01_STATE, {"kind": "long", "story": "Long 01", "vote": {"A": "DEAL", "B": "WIRE"},
                    "title": "You Bought a $500 Storage Unit. There Was $2 Million Inside.",
                    "pin": "DEAL or WIRE? Reply with one word. Part 2 follows the winning vote."}),
)
RECENT = timedelta(days=14)
# ⟨2026-12-02⟩ the hand-made Long 01 and S1E1 go up by their own one-off units (mtc-long01-up from 01:35Z, waiting
# for the render until 04:00Z; mtc-short-ep01 at 01:57Z) on the same profile, and a second job on it answers
# «busy» at once: this pass leaves the profile alone in that window
HANDS_OFF = (datetime(2026, 12, 3, 1, 25, tzinfo=timezone.utc), datetime(2026, 12, 3, 4, 15, tzinfo=timezone.utc))


def adopt_hand_made_shorts(state: dict) -> None:
    """⟨2026-12-03⟩ the hand-made S1E1 Short into the uploads (key hand:ep01), so its cover is set and checked like
    the flow's Shorts (its thumbnail was set by hand 2026-12-03 ~20:35Z; the public side never showed it)."""
    for path, meta in HAND_MADE:
        st = Y.load_json(path)
        vid = str(st.get("video_id") or "")
        if meta["kind"] != "short" or not Y.YT_ID.fullmatch(vid) \
                or any(u.get("video_id") == vid for u in state["uploads"].values()):
            continue
        name = path.name.split("_")[0]
        state["uploads"][f"hand:{name}"] = {
            "work": name, "status": "done", "video_id": vid, "url": f"https://youtube.com/shorts/{vid}",
            "at": st.get("at") or now(), "kind": "short", "story": meta["story"], "vote": meta["vote"],
            "title": meta["title"], "cover": str(path.with_name(f"{name}_cover.jpg")),
            "thumb_set": "yes", "thumb_tries": 1, "thumb_at": "2026-12-03T20:35:49+00:00"}
        log(f"{name}: the hand-made Short {vid} taken in: its thumbnail checked and set like the flow's")


def uploads(state: dict) -> list[dict]:
    """Every upload of the channel the growth steps work on (newest last): this uploader's (done) and the two
    hand-made ones of 2026-12-03, each `{video_id, kind, story, vote, pin, title, at}`."""
    out, seen = [], set()
    for up in state["uploads"].values():
        vid = str(up.get("video_id") or "")
        if up.get("status") == "done" and Y.YT_ID.fullmatch(vid):
            out.append({"video_id": vid, "kind": up.get("kind") or "short", "story": up.get("story") or "",
                        "vote": up.get("vote") or {}, "pin": up.get("pin") or "", "title": up.get("title") or "",
                        "at": up.get("at") or "", "long_id": up.get("long_id") or "",
                        "long_title": up.get("long_title") or ""})
            seen.add(vid)
    for path, meta in HAND_MADE:
        st = Y.load_json(path)
        vid = str(st.get("video_id") or "")
        if Y.YT_ID.fullmatch(vid) and vid not in seen:
            out.append({**meta, "pin": meta.get("pin", ""), "video_id": vid, "at": st.get("at") or ""})
    return sorted(out, key=lambda u: str(u["at"]))


def pin_text(u: dict) -> str:
    if u.get("pin"):
        return str(u["pin"])[:500]
    a, b = (u.get("vote") or {}).get("A"), (u.get("vote") or {}).get("B")
    return f"You make the call: {a} or {b}? Comment one word 👇" if a and b else ""


def series_name(u: dict) -> str:
    if u["kind"] == "long":
        return LONG_PLAYLIST
    story = re.split(r"\s+·\s+Part\b", str(u.get("story") or ""), maxsplit=1)[0]
    story = " ".join(re.sub(r"[\"'’«»<>]", "", story).split())  # (the playlist dialog's selector quotes it)
    return f"{story} — every part" if story else ""


def growth_jobs(state: dict) -> list[tuple[str, dict]]:
    """What the growth steps still owe, in order: the pinned vote question (newest first), the Shorts' related
    long video, the playlists. Each upload once; at most GROWTH_TRIES tries a job."""
    g = state.setdefault("growth", {})
    ups = [u for u in uploads(state) if Y.now() - (Y.parse(u["at"]) or Y.now()) >= PROCESS_WAIT
           and Y.now() - (Y.parse(u["at"]) or Y.now()) <= RECENT]
    longs = [u for u in uploads(state) if u["kind"] == "long"]
    jobs: list[tuple[str, dict]] = []
    for u in reversed(ups):
        rec = g.get(u["video_id"]) or {}
        # ⟨2026-12-03⟩ OFF: since youtube-mtc runs as dotcoin.me (Editor) in youtube-web, the comment is written as
        # @DotCoin-me, and the 12-03 20:53Z try wrote it under a STRANGER's video (the Short's watch page played on).
        # Never again until the recipe is pinned to the video id AND the channel identity is checked.
        if False and pin_text(u) and rec.get("pin") not in ("done", "check") and rec.get("pin_tries", 0) < GROWTH_TRIES:
            jobs.append(("pin", u))
    for u in reversed(ups):
        rec = g.get(u["video_id"]) or {}
        newest = next((x for x in reversed(longs) if str(x["at"]) <= str(u["at"])), None)
        if u.get("long_id"):  # ⟨2026-12-04⟩ a cut of a long: ITS episode, always
            newest = {"video_id": u["long_id"], "title": u.get("long_title") or ""}
        if (RELATED and u["kind"] == "short" and newest and rec.get("related") not in ("done", "check")
                and rec.get("related_tries", 0) < GROWTH_TRIES):
            jobs.append(("related", {**u, "long": newest}))
    for u in ups:
        rec = g.get(u["video_id"]) or {}
        if series_name(u) and rec.get("playlist") not in ("done", "check") and rec.get("playlist_tries", 0) < GROWTH_TRIES:
            jobs.append(("playlist", u))
    return jobs


def transient(ans: dict) -> bool:
    err = str(ans.get("error") or "")
    return err in ("busy", "expired", "refused") or err.startswith("http_")


def growth(state: dict, jobs: list[tuple[str, dict]]) -> None:
    """Run the given growth jobs (the caller holds the profile's lock and passed the channel guard)."""
    g = state.setdefault("growth", {})
    for what, u in jobs:
        if state.get("signed_out_at"):
            return
        vid = u["video_id"]
        rec = g.setdefault(vid, {"kind": u["kind"], "title": str(u.get("title") or "")[:100]})
        rec[f"{what}_tries"] = rec.get(f"{what}_tries", 0) + 1
        save_state(state)
        try:
            ok, note, ans = run_growth(state, what, u)
        except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as e:
            ok, note, ans = False, f"{e.__class__.__name__}: {str(e)[:160]}", {}
        if ans and transient(ans):
            rec[f"{what}_tries"] -= 1  # (not the page's answer: tried again, no try counted)
            if ans.get("error") == "expired":
                state["signed_out_at"] = now()
            log(f"{vid}: {what} not done yet ({Y.why(ans)})")
            save_state(state)
            continue
        if ok:
            rec[what] = "done"
        elif rec[f"{what}_tries"] >= GROWTH_TRIES:
            rec[what] = "check"
        rec[f"{what}_at"] = now()
        if note:
            rec[f"{what}_note"] = note[:200]
        log(f"{vid}: {what} {'done' if ok else 'NOT done'}{': ' + note if note else ''}")
        save_state(state)


def run_growth(state: dict, what: str, u: dict) -> tuple[bool, str, dict]:
    vid = u["video_id"]
    if what == "pin":
        text = pin_text(u)
        head = " ".join(re.sub(r"[^A-Za-z0-9 ]", " ", text).split()[:5])  # (the thread's first words, quote-free)
        ans = Y.call({"account": PROFILE, "task": "comment_pin", "prompt": text, "video_id": vid, "style": head,
                      "timeout_s": 180})
        seen = " ".join(str(ans.get("text_md") or "").split())
        ok = bool(ans.get("ok")) and head[:20] in re.sub(r"[^A-Za-z0-9 ]", " ", seen) and "Pinned" in seen
        return ok, "" if ok else (Y.why(ans) + " " + seen[:80]), ans
    if what == "related":
        long_ = u["long"]
        ans = Y.call({"account": PROFILE, "task": "related", "prompt": "related", "video_id": vid,
                      "style": long_["video_id"], "timeout_s": 180})
        seen = " ".join(str(ans.get("text_md") or "").split())
        want = " ".join(str(long_.get("title") or "").split())[:25]
        ok = bool(ans.get("ok")) and (not want or want in seen)
        return ok, f"-> {long_['video_id']}" if ok else (Y.why(ans) + " " + seen[:80]), ans
    if what == "playlist":
        name = series_name(u)
        pl = state["playlists"].get(name) or {}
        if pl and not pl.get("made"):  # (a create that was not confirmed is never sent twice: no twin playlists)
            return False, f"playlist «{name}» was not confirmed on {pl.get('at')}: look in Studio", {}
        if not pl.get("made"):
            desc = LONG_PLAYLIST_DESC if name == LONG_PLAYLIST else SERIES_DESC.format(story=name.split(" — ")[0])
            ans = Y.call({"account": PROFILE, "task": "playlist_new", "prompt": name, "description": desc,
                          "timeout_s": 150})
            made = bool(ans.get("ok")) and name in str(ans.get("text_md") or "")
            if transient(ans):
                return False, "", ans
            state["playlists"][name] = {"made": made, "at": now(), "why": "" if made else Y.why(ans)}
            if not made:
                return False, f"playlist «{name}» not created: {Y.why(ans)}", ans
        ans = Y.call({"account": PROFILE, "task": "playlist_add", "prompt": "playlist", "video_id": vid, "style": name,
                      "timeout_s": 180})
        ok = bool(ans.get("ok")) and name in str(ans.get("text_md") or "")
        return ok, f"into «{name}»" if ok else Y.why(ans), ans
    raise ValueError(f"no growth job {what}")


# ------------------------------------------------------------------ one pass
def one_pass(args) -> int:
    state = load_state()
    before = json.dumps(state, sort_keys=True)
    out = state.get("signed_out_at")
    if out and not args.dry_run and Y.now() - (Y.parse(out) or Y.now()) < SIGNED_OUT_WAIT:
        return 0
    state.pop("signed_out_at", None)
    if HANDS_OFF[0] <= Y.now() < HANDS_OFF[1] and not args.dry_run:
        return 0
    rows = [r for r in Y.sql(DUE_SQL) if REF_RE.fullmatch(str(r.get("ref") or ""))
            and (not args.only or r["ref"] == args.only)]
    rows.sort(key=lambda r: r.get("key") == LONG_KEY)  # (the quick Short first; the long's 1 GB after it)
    todo = []  # (row, work dir, package, sha)
    for row in rows:  # ⟨2026-12-04⟩ a queued long's cuts, as soon as its session left them (due or not)
        if row.get("key") == LONG_KEY and not args.dry_run:
            try:
                copy_cuts(state, row)
            except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as e:
                log(f"{row['ref']}: its cuts not copied yet: {str(e)[:160]}")
    if not args.dry_run:
        try:
            recopy_cuts(state)
        except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as e:
            log(f"the cuts made again were not copied yet: {str(e)[:160]}")
    for row in rows:
        ref = row["ref"]
        is_long = row.get("key") == LONG_KEY
        if (state["uploads"].get(key_of(ref)) or {}).get("status") in TERMINAL:
            continue
        if not row.get("due") and not args.dry_run:
            continue
        hold = Y.parse(state["holds"].get(ref))
        if hold and Y.now() < hold and not args.dry_run and not LATE_GOES_NOW:
            continue  # (a late long, held to the next 21:00 New York)
        names = LONG_FILES if is_long else OUT_FILES
        stamp = out_stamp(ref, names) if is_long else ""
        last = state["runs"].get(ref) or {}
        if is_long and stamp and last.get("stamp") == stamp and last.get("status") in ("waiting", "blocked") \
                and not args.dry_run:
            continue  # (the same files as the last pass: never a 1 GB copy every ten minutes for nothing)
        work = TMP / ref
        missing = fetch_out(ref, work, names)
        why_not, pkg = (f"out/ lacks {', '.join(missing)}", {}) if missing else (
            check_long_package(work, row.get("day")) if is_long else check_package(work))
        if why_not:
            if not args.dry_run:
                state["runs"][ref] = {"status": "waiting" if missing else "blocked", "why": why_not[:300], "at": now(),
                                      "stamp": stamp}
            log(f"{ref}: not uploaded: {why_not[:200]}")
            if is_long and not missing:
                shutil.rmtree(work, ignore_errors=True)
            continue
        if is_long and not args.dry_run and not LATE_GOES_NOW:
            at = Y.parse(row.get("publish_at"))
            if at and Y.now() > at + LATE_GRACE and not hold:
                hold = hold_until(at, Y.now())
                state["holds"][ref] = Y.iso(hold)
                log(f"{ref}: the long came {(Y.now() - at).total_seconds() / 3600:.1f} h after its hour: held to "
                    f"{Y.iso(hold)} (21:00 New York)")
                shutil.rmtree(work, ignore_errors=True)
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
            head = f"--- {key_of(ref)} ({'due' if row.get('due') else 'not due until ' + str(row.get('publish_at'))})\n"
            if is_long:
                log(head + f"LONG video: {v.get('codec_name')} {v.get('width')}x{v.get('height')} {pkg['duration']} s "
                    f"{size / 1e6:.0f} MB {pkg['lufs']} LUFS, {pkg['chapters']} chapters -> "
                    f"{'original' if size <= LONG_CAP and v.get('pix_fmt') == 'yuv420p' else 'upload copy'}\n"
                    f"title: {pkg['title']}\ntags: {pkg['tags']}\nvote A={pkg['vote']['A']} B={pkg['vote']['B']} | "
                    f"pin: {pkg['pin']}\ntopic: {pkg['topic']}\n\n{pkg['description']}\n")
            else:
                log(head + f"video: {v.get('codec_name')} {v.get('width')}x{v.get('height')} {pkg['duration']} s "
                    f"{size / 1e6:.1f} MB -> {'original' if whole_short(pkg['info'], size) else 'upload copy'}; "
                    f"cover {(work / 'cover.jpg').stat().st_size / 1e6:.2f} MB\n"
                    f"title: {pkg['title']}\nstory: {pkg['story']} | vote A={pkg['vote']['A']} B={pkg['vote']['B']}\n"
                    f"topic: {pkg['topic']}\n\n{pkg['description']}\n")
            continue
        todo.append((row, work, pkg, sha))
    if args.dry_run:
        done = [u for u in state["uploads"].values() if u.get("status") == "done"]
        for ref, rec in (state.get("cuts") or {}).items():
            log(f"cuts {ref}: {rec.get('status')} " + ", ".join(
                f"{x['name']}={x.get('status')}@{x.get('slot') or '-'}" for x in rec.get("shorts") or []))
        log(f"dry run: {len(rows)} queued work(s) of the flows; {len(done)} upload(s) in the state; "
            f"growth would do: {[(j[0], j[1]['video_id']) for j in growth_jobs(state)][:6]}; nothing written")
        return 0
    adopt_hand_made_shorts(state)
    for up in state["uploads"].values():
        verify_thumbnail(up)
    thumbs = [u for u in state["uploads"].values() if thumb_due(u)]
    jobs = growth_jobs(state)
    cut = due_cut(state)
    checked = False
    if todo or thumbs or jobs or cut:
        why_not = guard()
        checked = True
        if why_not:
            if why_not == "expired":
                state["signed_out_at"] = now()
                log("youtube-mtc is signed out: nothing uploaded (/home/Hub/bin/youtube_mtc_login.sh --force)")
            else:
                log(f"waiting: {why_not}")
            todo, thumbs, jobs, cut = [], [], [], None
    titles = {"short": None, "long": None}
    for row, work, pkg, sha in todo:
        ref = row["ref"]
        is_long = row.get("key") == LONG_KEY
        kind = "long" if is_long else "short"
        if titles[kind] is None:  # the channel's own list, once a pass: never a second upload of a title
            listed = Y.call({"account": PROFILE, "task": "videos" if is_long else "titles",
                             "prompt": "the channel's videos", "timeout_s": 120 if is_long else 90})
            if not listed.get("ok"):
                if listed.get("error") == "expired":
                    state["signed_out_at"] = now()
                    break
                log(f"the channel's {kind} list could not be read, tried again next run ({Y.why(listed)})")
                titles[kind] = False
            else:
                titles[kind] = norm_title(str(listed.get("text_md") or ""))
        if titles[kind] is False:
            continue
        if norm_title(pkg["title"]) and norm_title(pkg["title"]) in titles[kind]:
            state["uploads"].setdefault(key_of(ref), {"work": ref}).update(
                status="exists", sha=sha, title=pkg["title"], why=f"the channel has a {kind} of this title", at=now())
            log(f"{ref}: the channel already has \"{pkg['title']}\": not uploaded")
            continue
        try:
            if is_long:
                upload_long_one(state, row, work, pkg, sha, attach_step("upload_long"))
            else:
                upload_one(state, row, work, pkg, sha, attach_step())
        except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as e:
            log(f"{ref}: {str(e)[:200]} (tried again next run)")
        state["runs"].pop(ref, None)
        state["holds"].pop(ref, None)
        save_state(state)
        if is_long:
            shutil.rmtree(work, ignore_errors=True)  # (1 GB: the hub's disk)
        if state.get("signed_out_at"):
            break
        up = state["uploads"].get(key_of(ref)) or {}
        if thumb_due(up) and up not in thumbs:
            thumbs.append(up)
    if cut and not state.get("signed_out_at"):  # ⟨2026-12-04⟩ at most one cut a pass, after any long
        ref, sh, long_up = cut
        listed = Y.call({"account": PROFILE, "task": "titles", "prompt": "the channel's videos", "timeout_s": 90})
        if listed.get("ok"):
            try:
                upload_cut(state, ref, sh, long_up, norm_title(str(listed.get("text_md") or "")), attach_step())
            except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as e:
                log(f"{ref}/{sh['name']}: {str(e)[:200]} (tried again next run)")
            save_state(state)
            up = state["uploads"].get(cut_key(ref, sh["name"])) or {}
            if thumb_due(up) and up not in thumbs:
                thumbs.append(up)
        elif listed.get("error") == "expired":
            state["signed_out_at"] = now()
        else:
            log(f"the channel's Shorts list could not be read, the cut waits ({Y.why(listed)})")
    for up in thumbs:
        if not thumb_due(up) or state.get("signed_out_at"):
            continue
        try:
            set_thumbnail(state, up)
        except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as e:
            log(f"{up.get('work')}: thumbnail: {str(e)[:200]} (tried again next run)")
        save_state(state)
    if checked and jobs and not state.get("signed_out_at"):
        growth(state, growth_jobs(state)[:GROWTH_JOBS])
    prune_cuts(state)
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

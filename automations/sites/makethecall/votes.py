#!/usr/bin/env python3
"""Make The Call: the viewers' votes under each episode's Short -> the kit's series/votes.json (stdlib only).

Every episode ends on a vote (vote.txt: `A: OPEN` / `B: COPS`; the caption says «Comment A or B»), and the next
part may show the result ONLY with real counts (the kit's rule). One pass (makethecall-votes.timer, every 30
minutes, user Hub):
  1. the episodes: every Short youtube.py put up (/home/Hub/sites/makethecall-youtube.json, status done: its
     video_id, story key and vote words), and the hand-made Short of Part 1
     (/home/Hub/makethecall/publish/ep01_state.json, once it holds a video_id; A=OPEN, B=COPS);
  2. READS each one's public comments the way automations/sites/youtube/yt_comments.py reads them (YouTube's own
     web API, public, no sign-in; every page, at most MAX_PAGES), for an episode at most MAX_AGE_DAYS old;
  3. counts ONE vote per author (their channel id, else their name; the channel's own comments never count): the
     comment's first word, case-insensitive, punctuation and emoji ignored, is the A word or the B word; a bare
     «A» / «B» counts too when it is the whole comment or is followed by punctuation («A!», «B: cops»), never
     the article «A» opening a sentence; an author who voted both ways counts for the first vote read;
  4. writes /home/studio/kits/makethecall-episodes/series/votes.json as the studio user (`sudo -n -u studio`,
     a temporary file then a rename: atomic), keyed by the story key (topic.txt line 1 up to « — »):
       {"<story> · Part n": {"A": "OPEN", "B": "COPS", "a": 12, "b": 7, "video_id": "...", "read_at": "..."}}
     An episode whose comments could not be read keeps its last entry; other keys in the file are kept.
  ⟨2026-12-02⟩ the LONG stories (youtube.py's uploads of kind `long`, and the hand-made Long 01 of
     /home/Hub/makethecall/publish/long01/state.json: DEAL / WIRE) are counted the same way into the long kit's
     /home/studio/kits/makethecall-long/series/votes.json (its Part 2 follows the winning vote).

  ⟨2026-12-04⟩ also copies the long kit's characters folder back to the hub (the owner's master copy):
     /home/studio/kits/makethecall-long/series/characters/<NAME>/{sheet.png, card.md} + README.md ->
     /home/Hub/makethecall/characters/ — only files that are new or changed, read as the studio user, never a link.

    votes.py             one pass (the timer)
    votes.py --dry-run   read and count, print the file it would write; nothing written
"""
from __future__ import annotations

import argparse
import fcntl
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

HOME = Path("/home/Hub/sites")
STATE = HOME / "makethecall-youtube.json"
LOCK = HOME / "makethecall-votes.lock"
EP01 = Path("/home/Hub/makethecall/publish/ep01_state.json")
EP01_STORY, EP01_VOTE = "The Wrong Number · Part 1", {"A": "OPEN", "B": "COPS"}
VOTES = Path("/home/studio/kits/makethecall-episodes/series/votes.json")
LONG_VOTES = Path("/home/studio/kits/makethecall-long/series/votes.json")
LONG01 = Path("/home/Hub/makethecall/publish/long01/state.json")
LONG01_STORY = "LONG 01 «You Bought a $500 Storage Unit. There Was $2 Million Inside.»"
LONG01_VOTE = {"A": "DEAL", "B": "WIRE"}
OWN_CHANNEL = "UCx5pvetBrJ9lrs0Z_7_F-kg"
MAX_PAGES, MAX_AGE_DAYS = 60, 14
YT_ID = re.compile(r"[A-Za-z0-9_-]{11}")
INNERTUBE = "https://www.youtube.com/youtubei/v1/next?prettyPrint=false"
CTX = {"client": {"clientName": "WEB", "clientVersion": "2.20251120.01.00", "hl": "en", "gl": "US"}}
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)", "Content-Type": "application/json"}
WORD = re.compile(r"[A-Za-z][A-Za-z'’-]*")
CHARS_SRC = Path("/home/studio/kits/makethecall-long/series/characters")
CHARS_DST = Path(os.environ.get("MTC_CHARACTERS", "/home/Hub/makethecall/characters"))
CHAR_FILE = re.compile(r"README\.md|[A-Z0-9][A-Z0-9_]{0,40}/(?:sheet\.png|card\.md)")
CHAR_MAX = 20 * 1024 * 1024


def log(msg: str) -> None:
    print(f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ} {msg}", flush=True)


def iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> dict:
    try:
        d = json.loads(path.read_text("utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


# ------------------------------------------------------------------ the episodes
def episodes() -> list[dict]:
    out, seen = [], set()
    for up in (load_json(STATE).get("uploads") or {}).values():
        vid, vote = str(up.get("video_id") or ""), up.get("vote") or {}
        if (up.get("status") != "done" or not YT_ID.fullmatch(vid) or vid in seen or not up.get("story")
                or not vote.get("A") or not vote.get("B")):
            continue
        seen.add(vid)
        out.append({"story": str(up["story"]), "A": str(vote["A"]).upper(), "B": str(vote["B"]).upper(),
                    "video_id": vid, "at": up.get("at"), "file": LONG_VOTES if up.get("kind") == "long" else VOTES})
    ep1 = load_json(EP01)
    vid = str(ep1.get("video_id") or "")
    if YT_ID.fullmatch(vid) and vid not in seen:
        out.append({"story": EP01_STORY, **EP01_VOTE, "video_id": vid, "at": ep1.get("at"), "file": VOTES})
        seen.add(vid)
    l1 = load_json(LONG01)
    vid = str(l1.get("video_id") or "")
    if YT_ID.fullmatch(vid) and vid not in seen:
        out.append({"story": LONG01_STORY, **LONG01_VOTE, "video_id": vid, "at": l1.get("at"), "file": LONG_VOTES})
    return out


def too_old(at: object) -> bool:
    try:
        t = datetime.fromisoformat(str(at))
    except ValueError:
        return False
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) - t > timedelta(days=MAX_AGE_DAYS)


# ------------------------------------------------------------------ reading (yt_comments.py's way)
def post_json(body: dict) -> dict:
    req = urllib.request.Request(INNERTUBE, data=json.dumps(body).encode(), headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8", "replace") or "{}")


def find(o, key: str, out: list) -> list:
    if isinstance(o, dict):
        for k, v in o.items():
            if k == key:
                out.append(v)
            find(v, key, out)
    elif isinstance(o, list):
        for v in o:
            find(v, key, out)
    return out


def next_page(c: dict) -> str | None:
    """The next page of top-level comments: the last item of the response's own continuation list (a thread's
    replies have their own continuations, nested deeper: never followed)."""
    for key in ("appendContinuationItemsAction", "reloadContinuationItemsCommand"):
        for act in find(c.get("onResponseReceivedEndpoints") or [], key, []):
            items = act.get("continuationItems") or []
            if items and "continuationItemRenderer" in items[-1]:
                toks = find(items[-1], "token", [])
                if toks:
                    return str(toks[0])
    return None


def read_comments(video_id: str) -> list[dict]:
    """Every top-level comment of a video (YouTube's own order), its author's channel and name."""
    d = post_json({"context": CTX, "videoId": video_id})
    tok = None
    for it in find(d, "itemSectionRenderer", []):
        if it.get("sectionIdentifier") == "comment-item-section":
            toks = find(it, "token", [])
            tok = toks[-1] if toks else None
    out, seen = [], set()
    for _ in range(MAX_PAGES):
        if not tok:
            break
        c = post_json({"context": CTX, "continuation": tok})
        for e in find(c, "commentEntityPayload", []):
            p, a = e.get("properties") or {}, e.get("author") or {}
            cid = str(p.get("commentId") or "")
            if not cid or "." in cid or cid in seen:  # (a reply's id has a dot: only top-level comments vote)
                continue
            seen.add(cid)
            out.append({"id": cid, "text": str((p.get("content") or {}).get("content") or ""),
                        "author": str(a.get("displayName") or ""), "author_channel": str(a.get("channelId") or "")})
        tok = next_page(c)
    return out


# ------------------------------------------------------------------ counting
def vote_of(text: str, a: str, b: str) -> str | None:
    """'a', 'b' or None: the comment's first word against the vote words (see the module's rule 3)."""
    m = WORD.search(text)
    if not m or re.search(r"[A-Za-z0-9]", text[: m.start()]):
        return None  # (a digit or another script before the first word: not a vote)
    w = m.group(0).strip("'’-").upper()
    if w == a:
        return "a"
    if w == b:
        return "b"
    if w in ("A", "B"):
        rest = text[m.end():]
        if not WORD.search(rest) or re.match(r"\s*[:!.,)\-–—=]", rest):
            return w.lower()
    return None


def count(comments: list[dict], a: str, b: str) -> dict:
    voted: dict[str, str] = {}
    for c in comments:
        if c.get("author_channel") == OWN_CHANNEL:
            continue
        who = c.get("author_channel") or ("name:" + c.get("author", ""))
        if who in voted:
            continue
        v = vote_of(c.get("text") or "", a, b)
        if v:
            voted[who] = v
    vals = list(voted.values())
    return {"a": vals.count("a"), "b": vals.count("b")}


# ------------------------------------------------------------------ the kit's file
def read_votes(path: Path = VOTES) -> dict:
    r = subprocess.run(["sudo", "-n", "cat", str(path)], capture_output=True, timeout=30, check=False)
    try:
        d = json.loads(r.stdout.decode("utf-8") or "{}") if not r.returncode else {}
    except ValueError:
        d = {}
    return d if isinstance(d, dict) else {}


def write_votes(data: dict, path: Path = VOTES) -> None:
    """As the studio user: a temporary file beside it, then a rename (a reader never sees half a file)."""
    tmp = path.with_name(".votes.json.tmp")
    body = (json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode()
    r = subprocess.run(["sudo", "-n", "-u", "studio", "tee", str(tmp)], input=body, stdout=subprocess.DEVNULL,
                       stderr=subprocess.PIPE, timeout=30, check=False)
    if r.returncode:
        raise RuntimeError(f"tee: {r.stderr.decode()[:200]}")
    r = subprocess.run(["sudo", "-n", "-u", "studio", "mv", "-f", str(tmp), str(path)], capture_output=True,
                       timeout=30, check=False)
    if r.returncode:
        raise RuntimeError(f"mv: {r.stderr.decode()[:200]}")


def characters_back(dry: bool = False) -> list[str]:
    """⟨2026-12-04⟩ The workshop's characters folder -> the hub's master copy: the files that are new or changed
    (size, or newer there), each read as the studio user (a link there is never followed: `find -type f`, and the
    names are only README.md and <NAME>/sheet.png|card.md). Returns the copied paths."""
    r = subprocess.run(["sudo", "-n", "-u", "studio", "find", str(CHARS_SRC), "-type", "f", "-printf", "%P\t%s\t%T@\n"],
                       capture_output=True, timeout=60, check=False)
    if r.returncode:
        return []
    want: list[tuple[str, float]] = []
    for ln in r.stdout.decode("utf-8", "replace").splitlines():
        parts = ln.split("\t")
        if len(parts) != 3 or not CHAR_FILE.fullmatch(parts[0]) or not parts[1].isdigit():
            continue
        rel, size, mtime = parts[0], int(parts[1]), float(parts[2])
        if not 0 < size <= CHAR_MAX:
            continue
        try:
            st = (CHARS_DST / rel).stat()
            if st.st_size == size and st.st_mtime >= mtime - 1:
                continue
        except OSError:
            pass
        want.append((rel, mtime))
    if dry:
        for rel, _ in want:
            log(f"characters: would copy {rel}")
        return [rel for rel, _ in want]
    done = []
    for rel, mtime in want:
        g = subprocess.run(["sudo", "-n", "-u", "studio", "cat", "--", str(CHARS_SRC / rel)], capture_output=True,
                           timeout=60, check=False)
        if g.returncode or not g.stdout or len(g.stdout) > CHAR_MAX:
            continue
        dest = CHARS_DST / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name("." + dest.name + ".part")
        tmp.write_bytes(g.stdout)
        os.utime(tmp, (mtime, mtime))
        tmp.replace(dest)
        done.append(rel)
    if done:
        log(f"characters: copied back {', '.join(done)}")
    return done


def one_pass(dry: bool) -> int:
    characters_back(dry)
    eps = episodes()
    if not eps:
        if dry:
            log("no episode with a video id yet: nothing to count")
        return 0
    for path in (VOTES, LONG_VOTES):
        mine = [ep for ep in eps if ep["file"] == path]
        if mine:
            count_into(path, mine, dry)
    return 0


def count_into(path: Path, eps: list[dict], dry: bool) -> None:
    data = read_votes(path)
    before = json.dumps(data, sort_keys=True)
    for ep in eps:
        if too_old(ep.get("at")) and ep["story"] in data:
            continue
        try:
            comments = read_comments(ep["video_id"])
        except (urllib.error.URLError, OSError, ValueError) as e:
            log(f"{ep['story']} ({ep['video_id']}): comments not read ({type(e).__name__}); its last count stays")
            continue
        n = count(comments, ep["A"], ep["B"])
        old = data.get(ep["story"]) or {}
        data[ep["story"]] = {"A": ep["A"], "B": ep["B"], **n, "video_id": ep["video_id"], "read_at": iso()}
        if (old.get("a"), old.get("b")) != (n["a"], n["b"]) or dry:
            log(f"{ep['story']} ({ep['video_id']}): {len(comments)} comments, "
                f"{ep['A']} {n['a']} / {ep['B']} {n['b']}")
    if dry:
        print(path)
        print(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True))
        return
    if json.dumps(data, sort_keys=True) != before:  # (read_at moves on every read: the file says how fresh it is)
        write_votes(data, path)


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    HOME.mkdir(parents=True, exist_ok=True)
    with open(LOCK, "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 0
        try:
            return one_pass(a.dry_run)
        except (RuntimeError, subprocess.TimeoutExpired) as e:
            log(f"error: {str(e)[:200]}")
            return 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Answers to YouTube comments on both channels (owner 2026-11-30: «همه رو بساز»; nobody answered them).

Most comments under the Shorts are the reel's call-to-action keyword («بیت کوین», «Open», «جمنای»…): people
wait for what Instagram would DM them. One pass (yt-comments.timer, every 20 minutes, user Hub):
  1. READ (public, no sign-in): the comments of the channels' videos and Shorts of the last 60 days
     (YouTube's own web API, the first page of each video, newest first); our own channels' comments and
     replies are never answered.
  2. PLAN, once per comment:
       * keyword — the comment is the reel's call-to-action word (the hub's rule of that reel:
         media.publications.comment keywords): the answer is that rule's own reply, written for
         YouTube (its links as plain lines: a Short's comments do not make them clickable);
       * question — a real question: a short helpful Persian answer, written by the hub's LLM router
         (Claude) when it answers; until then it waits (`needs_answer`), never a canned guess;
       * anything else: no answer.
  3. SEND, through the YouTube Data API as the channel (comments.insert with parentId: a public reply),
     only with the channel's own OAuth token (/home/Hub/.secrets/youtube/<channel>.json, 600; made once
     with --auth-link / --auth-code, the owner's link+code), at most ONE reply a pass, 4-14 minutes
     apart (a person's pace), at most 25 a day per channel, never 00:00-08:10 Tehran, never twice
     (the state, and the comment's own replies read again right before sending).
State: /home/Hub/sites/yt-comments.json (600). Never prints a token, a code or a client secret.

    yt_comments.py                    one pass (the timer)
    yt_comments.py --status           counts, and what waits
    yt_comments.py --auth-link CH     the consent link for channel CH (bjtech | dotcoin)
    yt_comments.py --auth-code CH URL the code from the page Google sent the owner to (a URL or the code)
"""
from __future__ import annotations

import argparse
import fcntl
import json
import random
import re
import secrets
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ytweb as Y  # noqa: E402

STATE, LOCK = Y.HOME / "yt-comments.json", Y.HOME / "yt-comments.lock"
SECRETS = Path("/home/Hub/.secrets/youtube")
CLIENT = SECRETS / "oauth-client.json"  # the owner's Google Cloud OAuth client (Desktop, In production)
SCOPE = "https://www.googleapis.com/auth/youtube.force-ssl"
REDIRECT = "http://localhost"
MAX_AGE_DAYS, PER_DAY = 60, 25
GAP_MIN = (4, 14)
CHANNELS = {
    "bjtech": {"id": "UCM6vlhPvok-WkZnTMmqQbRg", "accounts": ("behnamjalali.tech",), "hint": "behnamjalali88@gmail.com",
               "telegram": "https://t.me/behnamjalali_tech",
               "states": (("bjtech-shorts.json", "short"), ("bjtech-youtube.json", "long"))},
    "dotcoin": {"id": "UCOGlmvdGd3Yc2uOSyeX_Z0g", "accounts": ("dotcoin.me", "dotcoinme", "dot.coin.me"),
                "hint": "dotcoin.me@gmail.com", "telegram": "",
                "states": (("dotcoin-youtube.json", "mixed"),)},
}
OWN = {c["id"] for c in CHANNELS.values()}
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)", "Content-Type": "application/json"}
INNERTUBE = "https://www.youtube.com/youtubei/v1/next?prettyPrint=false"
CTX = {"client": {"clientName": "WEB", "clientVersion": "2.20251120.01.00", "hl": "fa", "gl": "IR"}}
QUESTION = re.compile(r"[؟?]|^(چطور|چطوری|چرا|چی|چیه|کجا|کی |کدوم|آیا|میشه|می‌شه|چند|چگونه)")
FOLD = str.maketrans({"ي": "ی", "ك": "ک", "‌": "", "أ": "ا", "إ": "ا", "ۀ": "ه", "ة": "ه"})


# ------------------------------------------------------------------ helpers
def norm(s: str) -> str:
    s = re.sub(r"[ً-ٰٟ]", "", str(s)).translate(FOLD).lower()
    return " ".join(re.sub(r"[^\w\s]", " ", s).split())


def load() -> dict:
    s = Y.load_json(STATE)
    s.setdefault("comments", {})
    s.setdefault("sent", {})
    return s


def post_json(url: str, body: dict, headers: dict | None = None, timeout: int = 30) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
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


# ------------------------------------------------------------------ 1. read
def our_videos() -> list[dict]:
    """Every video and Short the channels' uploaders put up (their state files), newest first."""
    out, seen = [], set()
    for ch, c in CHANNELS.items():
        for name, kind in c["states"]:
            st = Y.load_json(Y.HOME / name)
            for u in (st.get("uploads") or {}).values():
                vid = str(u.get("video_id") or "")
                if not Y.YT_ID.fullmatch(vid) or vid in seen or u.get("status") not in ("done", "unlisted"):
                    continue
                k = "long" if (kind == "long" or u.get("kind") == "long") else "short"
                seen.add(vid)
                out.append({"id": vid, "channel": ch, "kind": k, "w": u.get("w") or u.get("run"), "at": u.get("at"),
                            "title": u.get("title")})
    for v in (Y.load_json(Y.HOME / "long-shorts.json").get("videos") or {}).values():
        for s in v.get("shorts") or []:
            vid = str(s.get("video_id") or "")
            if s.get("status") == "done" and Y.YT_ID.fullmatch(vid) and vid not in seen:
                seen.add(vid)
                out.append({"id": vid, "channel": v["channel"], "kind": "cut", "w": v.get("ref"), "at": s.get("at"),
                            "title": s.get("title_sent"), "long": (v.get("long") or {}).get("id")})
    cutoff = Y.now() - timedelta(days=MAX_AGE_DAYS)
    out = [v for v in out if (Y.parse(v.get("at")) or Y.now()) >= cutoff]
    return sorted(out, key=lambda v: str(v.get("at") or ""), reverse=True)


def read_comments(video_id: str) -> list[dict]:
    """The first page of a video's comments (newest-first order is not asked: YouTube's own top order)."""
    d = post_json(INNERTUBE, {"context": CTX, "videoId": video_id})
    tok = None
    for it in find(d, "itemSectionRenderer", []):
        if it.get("sectionIdentifier") == "comment-item-section":
            toks = find(it, "token", [])
            tok = toks[-1] if toks else None
    if not tok:
        return []
    c = post_json(INNERTUBE, {"context": CTX, "continuation": tok})
    out = []
    for e in find(c, "commentEntityPayload", []):
        p, a, t = e.get("properties") or {}, e.get("author") or {}, e.get("toolbar") or {}
        cid = str(p.get("commentId") or "")
        if not cid or "." in cid:  # (a reply's id has a dot: only top-level comments are answered)
            continue
        out.append({"id": cid, "text": str((p.get("content") or {}).get("content") or ""),
                    "author": str(a.get("displayName") or ""), "author_channel": str(a.get("channelId") or ""),
                    "published": str(p.get("publishedTime") or ""), "replies": str(t.get("replyCount") or "0")})
    return out


# ------------------------------------------------------------------ 2. plan
def rules_of(works: list[str]) -> dict[str, dict]:
    """The hub's comment rule of each reel (work ref -> {keywords, reply, buttons})."""
    refs = sorted({w for w in works if re.fullmatch(r"W-\d{3,9}", str(w or ""))})
    if not refs:
        return {}
    rows = Y.sql(f"""
        SELECT p.source ->> 'work' AS w, p.comment
          FROM media.publications p
         WHERE p.kind = 'reel' AND p.comment IS NOT NULL AND p.source ->> 'work' IN ({",".join("'" + r + "'" for r in refs)})""")
    out = {}
    for r in rows:
        c = r.get("comment") if isinstance(r.get("comment"), dict) else {}
        if c.get("keywords") and c.get("reply"):
            out[r["w"]] = c
    return out


# the same word typed in English (the reel asked for the Persian one)
ALIAS = {"blockchain": "بلاکچین", "bitcoin": "بیتکوین", "model": "مدل", "models": "مدل", "repo": "ریپو",
         "wallet": "کیفپول", "quantum": "کوانتوم", "token": "توکن", "stablecoin": "استیبل", "gemini": "جمنای"}


def near(a: str, b: str) -> bool:
    """One letter apart (a typo: «کوانتم» for «کوانتوم»), for words of 4 letters or more."""
    if a == b:
        return True
    if min(len(a), len(b)) < 4 or abs(len(a) - len(b)) > 1:
        return False
    if len(a) > len(b):
        a, b = b, a
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    return a[i:] == b[i + 1:] or (len(a) == len(b) and a[i + 1:] == b[i + 1:])


def keyword_hit(text: str, rule: dict) -> bool:
    t = norm(text)
    if not t or len(t.split()) > 5:
        return False
    kws = [norm(k).replace(" ", "") for k in rule.get("keywords") or [] if norm(k)]
    words = t.split()
    cands = {t.replace(" ", "")} | {w for w in words} | {a + b for a, b in zip(words, words[1:])}
    cands |= {ALIAS[w] for w in words if w in ALIAS}
    return any(near(c, k) for c in cands for k in kws)


def keyword_reply(rule: dict, ch: str) -> str:
    """The reel's own DM, for YouTube: no «buttons below», its links as plain lines."""
    lines = []
    for ln in str(rule.get("reply") or "").splitlines():
        s = ln.strip()
        if not s or re.search(r"دکمه|دایرکت|👇|فالو|اینستاگرام|@", s):
            continue
        lines.append(s)
    links = [f"🔗 {b.get('title')}: {b.get('url')}" for b in rule.get("buttons") or []
             if str(b.get("url") or "").startswith("https://") and "t.me/" not in str(b.get("url"))]
    tg = CHANNELS[ch]["telegram"]
    out = "\n".join(lines + ([""] + links if links else []) + ([f"📌 کانال تلگرام: {tg}"] if tg else []))
    return out.replace("<", "").replace(">", "")[:3000]


def plan(state: dict) -> None:
    pending = [c for c in state["comments"].values() if c.get("status") == "new"]
    if not pending:
        return
    rules = rules_of([c.get("w") for c in pending])
    for c in pending:
        rule = rules.get(str(c.get("w") or ""))
        if rule and keyword_hit(c["text"], rule):
            c.update(status="ready", kind="keyword", reply=keyword_reply(rule, c["channel"]))
        elif QUESTION.search(c["text"].strip()) and len(c["text"].strip()) >= 6:
            c.update(status="needs_answer", kind="question")
        else:
            c.update(status="skip", kind="other")


# ------------------------------------------------------------------ 2b. a real question: Claude, through the hub's LLM router
ROUTER = "coinepro-hq-llm-router-1"
ROUTER_TOKEN = Path("/home/Hub/.secrets/llm-router-caller-hq-ops.token")
ROUTER_CLIENT = r"""
import json, sys, httpx
from llm_router.config import Settings
tok = sys.stdin.readline().strip(); req = json.loads(sys.stdin.read())
s = Settings()
try:
    r = httpx.post(f"http://127.0.0.1:{s.listen_port}/v1/run", json=req, headers={"Authorization": "Bearer " + tok},
                   timeout=req["timeout_s"] + 30)
    print(json.dumps({"http": r.status_code, **r.json()}, ensure_ascii=False))
except Exception as e:
    print(json.dumps({"http": 0, "error": type(e).__name__}))
"""
ANSWER_RULES = {
    "dotcoin": "کانال آموزشی ارز دیجیتال «دات کوین». هیچ‌وقت توصیه‌ی خرید و فروش، پیش‌بینی قیمت یا وعده‌ی سود نده.",
    "bjtech": "کانال هوش مصنوعی و تکنولوژیِ «بهنام جلالی».",
}


def answer(c: dict, title: str) -> str | None:
    """A short, helpful Persian answer to a viewer's real question (the hub's router, Claude); None when
    the router does not answer now (the question waits; never a canned reply)."""
    try:
        tok = ROUTER_TOKEN.read_text().strip()
    except OSError:
        return None
    prompt = (f"تو به‌جای {ANSWER_RULES[c['channel']]} به کامنت یک بیننده زیر ویدیوی «{title}» جواب می‌دهی.\n"
              f"کامنت: «{c['text'][:600]}»\n\n"
              "یک جواب فارسیِ محاوره‌ای، گرم و دقیق بنویس؛ حداکثر ۳ جمله و ۳۰۰ نویسه؛ بدون لینک، بدون هشتگ، بدون "
              "ایموجیِ زیاد (حداکثر یکی)؛ اگر جواب دقیق را نمی‌دانی یا به اطلاعات شخصی/حساب او نیاز است، صادقانه بگو و "
              "راه درست را نشان بده. فقط متن جواب را بنویس.")
    req = {"company_code": "HQ", "actor_ref": "yt-comments", "work_ref": f"yt-comment:{c['id']}"[:128],
           "task_class": "general", "priority": 2, "model": "claude-opus-5-5", "effort": "high",
           "prompt": prompt, "timeout_s": 120, "max_output_tokens": 600}
    try:
        r = subprocess.run(["docker", "exec", "-i", ROUTER, "python", "-c", ROUTER_CLIENT],
                           input=(tok + "\n" + json.dumps(req)).encode(), capture_output=True, timeout=200)
        got = json.loads((r.stdout or b"{}").decode("utf-8", "replace").strip().splitlines()[-1])
    except (ValueError, IndexError, OSError, subprocess.TimeoutExpired):
        return None
    text = " ".join(str(got.get("text") or "").split())
    if got.get("http") != 200 or not text or len(text) > 600:
        c["router_why"] = str(got.get("error") or got.get("message") or got.get("status") or got.get("http"))[:120]
        return None
    return text


def answer_questions(state: dict, limit: int = 2) -> None:
    titles = {v["id"]: v.get("title") or "" for v in our_videos()}
    for c in [c for c in state["comments"].values() if c.get("status") == "needs_answer"][:limit]:
        if (Y.parse(c.get("asked_at")) or Y.now() - timedelta(hours=7)) > Y.now() - timedelta(hours=6):
            continue  # (the router is asked again at most every 6 hours)
        c["asked_at"] = Y.iso()
        text = answer(c, re.sub(r"#\S+", "", titles.get(c["video"], "")).strip())
        if text:
            c.update(status="ready", reply=text.replace("<", "").replace(">", ""))
            Y.log(f"{c['channel']}: answer written for «{c['text'][:40]}»")


# ------------------------------------------------------------------ 3. send (the Data API, the channel's token)
def client() -> dict | None:
    try:
        d = json.loads(CLIENT.read_text("utf-8"))
    except (OSError, ValueError):
        return None
    return d.get("installed") or d.get("web") or None


def token_file(ch: str) -> Path:
    return SECRETS / f"{ch}.json"


def access_token(ch: str) -> str | None:
    c, tf = client(), token_file(ch)
    try:
        tok = json.loads(tf.read_text("utf-8"))
    except (OSError, ValueError):
        return None
    if not c or not tok.get("refresh_token"):
        return None
    body = urllib.parse.urlencode({"client_id": c["client_id"], "client_secret": c["client_secret"],
                                   "refresh_token": tok["refresh_token"], "grant_type": "refresh_token"}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token", data=body), timeout=30) as r:
            return json.loads(r.read().decode()).get("access_token")
    except (urllib.error.URLError, OSError, ValueError) as e:
        Y.log(f"{ch}: the token could not be refreshed ({type(e).__name__}): the owner's consent may be gone")
        return None


def api(method: str, path: str, at: str, body: dict | None = None, **q) -> dict:
    url = "https://youtube.googleapis.com/youtube/v3/" + path + ("?" + urllib.parse.urlencode(q) if q else "")
    req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Bearer " + at, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8", "replace") or "{}")


def already_answered(at: str, ch: str, cid: str) -> bool:
    got = api("GET", "comments", at, part="snippet", parentId=cid, maxResults=50)
    return any(((i.get("snippet") or {}).get("authorChannelId") or {}).get("value") == CHANNELS[ch]["id"]
               for i in got.get("items") or [])


def send_one(state: dict) -> None:
    if Y.quiet_now():
        return
    nxt = Y.parse(state.get("next_send_at"))
    if nxt and Y.now() < nxt:
        return
    today = Y.now().astimezone(Y.TEHRAN).date().isoformat()
    ready = sorted((c for c in state["comments"].values() if c.get("status") == "ready"),
                   key=lambda c: c.get("seen_at") or "")
    for c in ready:
        ch = c["channel"]
        if state["sent"].get(f"{ch}|{today}", 0) >= PER_DAY:
            continue
        at = access_token(ch)
        if not at:
            continue  # (no token yet: the owner's consent step; it waits)
        try:
            if already_answered(at, ch, c["id"]):
                c.update(status="answered_before", at=Y.iso())
                return
            got = api("POST", "comments", at, {"snippet": {"parentId": c["id"], "textOriginal": c["reply"]}}, part="snippet")
        except urllib.error.HTTPError as e:
            c["tries"] = c.get("tries", 0) + 1
            c["why"] = f"HTTP {e.code}"
            if c["tries"] >= 3 or e.code in (400, 403, 404):
                c["status"] = "failed"
            Y.log(f"{ch}: reply to {c['id']} failed: HTTP {e.code}")
            return
        except (urllib.error.URLError, OSError, ValueError) as e:
            Y.log(f"{ch}: reply to {c['id']}: {type(e).__name__} (next pass)")
            return
        c.update(status="sent", reply_id=got.get("id"), at=Y.iso())
        state["sent"][f"{ch}|{today}"] = state["sent"].get(f"{ch}|{today}", 0) + 1
        state["next_send_at"] = Y.iso(Y.now() + timedelta(minutes=random.randint(*GAP_MIN), seconds=random.randint(0, 59)))
        Y.log(f"{ch}: answered «{c['text'][:40]}» on {c['video']} ({c['kind']})")
        return


# ------------------------------------------------------------------ OAuth (link + code, the owner's)
def auth_link(ch: str) -> int:
    c = client()
    if not c:
        print(f"missing {CLIENT}: the owner's OAuth client (Google Cloud: YouTube Data API v3 enabled, an "
              "OAuth client of type Desktop, the consent screen In production)")
        return 2
    st = secrets.token_urlsafe(16)
    s = load()
    s.setdefault("oauth_state", {})[ch] = st
    Y.save_json(STATE, s)
    q = {"client_id": c["client_id"], "redirect_uri": REDIRECT, "response_type": "code", "scope": SCOPE,
         "access_type": "offline", "prompt": "consent", "state": st, "login_hint": CHANNELS[ch]["hint"]}
    print("https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(q))
    return 0


def auth_code(ch: str, given: str) -> int:
    c = client()
    if not c:
        print(f"missing {CLIENT}")
        return 2
    code = given.strip()
    if code.startswith("http"):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(code).query)
        want = (load().get("oauth_state") or {}).get(ch)
        if want and (q.get("state") or [""])[0] != want:
            print("the link's state does not match the last --auth-link of this channel: not used")
            return 2
        code = (q.get("code") or [""])[0]
    if not code:
        print("no code in what was given")
        return 2
    body = urllib.parse.urlencode({"client_id": c["client_id"], "client_secret": c["client_secret"], "code": code,
                                   "redirect_uri": REDIRECT, "grant_type": "authorization_code"}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token", data=body), timeout=30) as r:
            tok = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        print(f"Google refused the code: HTTP {e.code} (a code works once, for minutes: make a new link)")
        return 2
    if not tok.get("refresh_token"):
        print("Google gave no refresh token (the consent must be given again with --auth-link)")
        return 2
    mine = api("GET", "channels", tok["access_token"], part="id,snippet", mine="true")
    ids = [i.get("id") for i in mine.get("items") or []]
    if CHANNELS[ch]["id"] not in ids:
        print(f"the account that consented owns {ids or 'no channel'}, not {ch}'s {CHANNELS[ch]['id']}: not kept")
        return 2
    SECRETS.mkdir(mode=0o700, parents=True, exist_ok=True)
    tf = token_file(ch)
    tmp = tf.with_suffix(".tmp")
    tmp.write_text(json.dumps({"refresh_token": tok["refresh_token"], "scope": tok.get("scope"), "channel": CHANNELS[ch]["id"],
                               "at": Y.iso()}), "utf-8")
    tmp.chmod(0o600)
    tmp.replace(tf)
    print(f"ok: {ch} can answer comments as its channel (token kept in {tf}, 600)")
    return 0


# ------------------------------------------------------------------ one pass
def one_pass() -> int:
    state = load()
    vids = our_videos()
    today = Y.now().astimezone(Y.TEHRAN).date().isoformat()
    if state.get("full_scan_day") == today:  # (every video once a day; the last 14 days each pass)
        recent = Y.now() - timedelta(days=14)
        vids = [v for v in vids if (Y.parse(v.get("at")) or Y.now()) >= recent]
    else:
        state["full_scan_day"] = today
    by_ch: dict[str, int] = {}
    for v in vids:
        try:
            got = read_comments(v["id"])
        except (urllib.error.URLError, OSError, ValueError):
            continue
        for c in got:
            if c["id"] in state["comments"] or c["author_channel"] in OWN:
                continue
            state["comments"][c["id"]] = {**c, "video": v["id"], "channel": v["channel"], "video_kind": v["kind"],
                                          "w": v.get("w"), "status": "new", "seen_at": Y.iso()}
            by_ch[v["channel"]] = by_ch.get(v["channel"], 0) + 1
    if by_ch:
        Y.log("new comments: " + ", ".join(f"{k} {n}" for k, n in by_ch.items()))
    plan(state)
    answer_questions(state)
    Y.save_json(STATE, state)
    send_one(state)
    Y.save_json(STATE, state)
    return 0


def status() -> int:
    s = load()
    counts: dict[str, int] = {}
    for c in s["comments"].values():
        k = f"{c['channel']}:{c.get('status')}"
        counts[k] = counts.get(k, 0) + 1
    print(json.dumps(counts, ensure_ascii=False, sort_keys=True))
    for ch in CHANNELS:
        print(f"{ch}: token {'yes' if token_file(ch).exists() else 'NO (owner consent)'}")
    for c in s["comments"].values():
        if c.get("status") in ("ready", "needs_answer"):
            print(f"  {c['channel']} {c['status']:12} {c['video']} «{c['text'][:60]}»")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--auth-link", choices=list(CHANNELS))
    ap.add_argument("--auth-code", nargs=2, metavar=("CH", "URL_OR_CODE"))
    a = ap.parse_args()
    if a.status:
        return status()
    if a.auth_link:
        return auth_link(a.auth_link)
    if a.auth_code:
        if a.auth_code[0] not in CHANNELS:
            ap.error("CH is bjtech or dotcoin")
        return auth_code(*a.auth_code)
    with open(LOCK, "w") as lk:
        try:
            fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 0
        try:
            return one_pass()
        except RuntimeError as e:
            Y.log(f"error: {str(e)[:200]}")
            return 1


if __name__ == "__main__":
    sys.exit(main())

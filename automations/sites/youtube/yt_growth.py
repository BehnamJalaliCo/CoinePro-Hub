#!/usr/bin/env python3
"""YouTube growth, the Studio side (owner 2026-11-30: «همه رو بساز»): series playlists, community polls
and the pinned question, for both channels where Studio lets the profile do it.

One pass (yt-growth.timer, every 20 minutes, user Hub; never 00:00-08:10 Tehran), at most ONE Studio job:
  1. PLAYLISTS (both channels): every video and Short of the last 14 days goes once into its subject's
     series playlist (SERIES: the flow it came from, then words of its title; the last series is the
     channel's general one). A playlist is created the first time it is needed (`playlist_new`), a video
     is added with `playlist_add` (its row's checkbox only while unchecked). At most PLAYLIST_DAY jobs a
     day per channel.
  2. POLL (DotCoin only: dotcoin.me owns it; an Editor gets no composer on @behnamjalali-tech): a text
     poll on POLL_DAYS at POLL_AT, the newest long video's own poll (the session writes it in
     out/shorts.json `poll`; long_shorts.py keeps it). No poll of its own: no post (never a canned one).
  3. PINNED QUESTION (DotCoin long videos): the long video's own question (out/shorts.json `pin`) as the
     channel's comment, pinned (`comment_pin`), once, after the video is public.
The channel uploaders' lock is held for each job (never two jobs on the youtube-web profile at once).
State: /home/Hub/sites/yt-growth.json (600).

    yt_growth.py            one pass (the timer)
    yt_growth.py --status   the playlists and what waits
    yt_growth.py --dry-run  plan and print
"""
from __future__ import annotations

import argparse
import fcntl
import json
import re
import sys
from datetime import time, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import long_shorts as LS  # noqa: E402
import ytweb as Y  # noqa: E402

STATE, LOCK = Y.HOME / "yt-growth.json", Y.HOME / "yt-growth.lock"
RECENT_DAYS, PLAYLIST_DAY, TRIES = 14, 12, 3
POLL_DAYS, POLL_AT = (5, 0, 2), time(19, 30)  # Saturday, Monday, Wednesday (Python weekday), Tehran
SERIES = {
    "dotcoin": [
        {"name": "اخبار ارز دیجیتال", "flows": ("dotcoin_reels_2",),
         "desc": "خبرهای مهم بازار کریپتو، کوتاه و بدون هیجان؛ هر خبر با معنی‌اش برای تو. از دات کوین.",
         "words": r"خبر|بایننس|ETF|SEC|بانک مرکزی|قانون|تصویب|برزیل|هک شد|ورشکست"},
        {"name": "امنیت و کیف پول ارز دیجیتال", "flows": (),
         "desc": "کیف پول ارز دیجیتال، عبارت بازیابی، امنیت و ترفندهای کلاهبرداری؛ کوتاه و کاربردی از دات کوین.",
         "words": r"کیف ?‌?پول|امنیت|بازیابی|seed|کلاهبردار|تقلبی|اسکم|فیشینگ|تراست ?‌?ولت|ولت|رمز عبور|هک"},
        {"name": "ترید و بازار کریپتو", "flows": (),
         "desc": "اسپات، فیوچرز، اهرم، صرافی و رفتار بازار؛ مفهوم‌های ترید به زبان ساده. از دات کوین.",
         "words": r"ترید|فیوچرز|اسپات|اهرم|لیکوئید|ترس و طمع|بازار|کندل|لانگ|استاپ|تحلیل"},
        {"name": "آموزش ارز دیجیتال از صفر", "flows": (),
         "desc": "بلاک‌چین، بیت‌کوین، توکن و هر مفهوم پایه‌ی کریپتو، از صفر و به زبان ساده. از دات کوین.",
         "words": r""},
    ],
    "bjtech": [
        {"name": "اخبار هوش مصنوعی", "flows": ("bjtech_breaking", "bjtech_flash"),
         "desc": "خبرهای تازه‌ی هوش مصنوعی و تکنولوژی، همان روز؛ و معنی‌اش برای تو. بهنام جلالی.",
         "words": r"فوری|معرفی شد|منتشر شد|رسماً|عرضه شد|خاموش شد|تعطیل شد|حالا |آورد|اضافه کرد"},
        {"name": "ابزارها و ترفندهای هوش مصنوعی", "flows": (),
         "desc": "ابزار، ریپو، پرامپت و ترفندهای کاربردی هوش مصنوعی که همین امروز به کارت میاد. بهنام جلالی.",
         "words": r"ابزار|ترفند|ریپو|GitHub|گیت‌هاب|پرامپت|Claude Code|Codex|کدنویسی|افزونه|اکستنشن|سایت"},
        {"name": "معرفی و مقایسه مدل‌های هوش مصنوعی", "flows": (),
         "desc": "GPT، Gemini، Claude و بقیه: معرفی، مقایسه و اینکه کدوم برای کار تو بهتره. بهنام جلالی.",
         "words": r"GPT|Gemini|جمنای|Claude|کلود|Astra|Argon|Carbon|DeepSeek|دیپ‌سیک|Grok|Llama|Haiku|Opus|Sonnet|Hydrogen|Fable"},
        {"name": "هوش مصنوعی به زبان ساده", "flows": (),
         "desc": "مفهوم‌های هوش مصنوعی و تکنولوژی، کوتاه و ساده؛ از توکن تا ایجنت. بهنام جلالی.",
         "words": r""},
    ],
}
ACCOUNT = {"dotcoin": "youtube-web", "bjtech": "youtube-bj"}


def load() -> dict:
    s = Y.load_json(STATE)
    for k in ("playlists", "videos", "polls", "pins", "jobs"):
        s.setdefault(k, {})
    return s


def save(s: dict) -> None:
    Y.save_json(STATE, s)


# ------------------------------------------------------------------ the channels' videos
def videos() -> list[dict]:
    """Every video and Short of the last RECENT_DAYS, with its title and (reel Shorts) its flow."""
    out = []
    import yt_comments as C  # (its list of our uploads)
    cutoff = Y.now() - timedelta(days=RECENT_DAYS)
    for v in C.our_videos():
        if (Y.parse(v.get("at")) or Y.now()) >= cutoff:
            out.append(v)
    refs = sorted({str(v.get("w")) for v in out if re.fullmatch(r"W-\d{3,9}", str(v.get("w") or ""))})
    flows = {}
    if refs:
        for r in Y.sql("SELECT w.ref, w.run_meta -> 'flow' ->> 'key' AS key FROM work.work w WHERE w.ref IN ("
                       + ",".join(f"'{x}'" for x in refs) + ")"):
            flows[r["ref"]] = r.get("key") or ""
    for v in out:
        v["flow"] = flows.get(str(v.get("w") or ""), "")
    return out


def series_of(ch: str, v: dict) -> str:
    text = re.split(r"[|#]", str(v.get("title") or ""))[0]  # (the title's head: never its keyword tail)
    for s in SERIES[ch]:
        if v.get("flow") in s["flows"] and v.get("kind") == "short":
            return s["name"]
    for s in SERIES[ch]:
        if s["words"] and re.search(s["words"], text, re.I):
            return s["name"]
    return SERIES[ch][-1]["name"]


# ------------------------------------------------------------------ jobs
def jobs_today(state: dict, ch: str) -> int:
    return int(state["jobs"].get(f"{ch}|{Y.now().astimezone(Y.TEHRAN).date()}", 0))


def count_job(state: dict, ch: str) -> None:
    k = f"{ch}|{Y.now().astimezone(Y.TEHRAN).date()}"
    state["jobs"][k] = int(state["jobs"].get(k, 0)) + 1


def playlist_step(state: dict, dry: bool) -> bool:
    """One playlist job (create or add); True when a job ran."""
    for v in videos():
        ch = v["channel"]
        key = f"{ch}|{v['id']}"
        rec = state["videos"].get(key) or {}
        if rec.get("status") in ("done", "failed") or jobs_today(state, ch) >= PLAYLIST_DAY:
            continue
        name = series_of(ch, v)
        pl = state["playlists"].get(f"{ch}|{name}") or {}
        if dry:
            Y.log(f"would put {key} «{str(v.get('title'))[:50]}» into «{name}»" + ("" if pl.get("made") else " (new playlist)"))
            continue
        with LS.channel_lock(ch) as ok:
            if not ok:
                return False
            count_job(state, ch)
            if not pl.get("made"):
                desc = next(s["desc"] for s in SERIES[ch] if s["name"] == name)
                ans = Y.call({"account": ACCOUNT[ch], "task": "playlist_new", "prompt": name, "description": desc,
                              "timeout_s": 150})
                made = bool(ans.get("ok")) and name in str(ans.get("text_md") or "")
                state["playlists"][f"{ch}|{name}"] = {"made": made, "at": Y.iso(), "why": "" if made else Y.why(ans)}
                Y.log(f"{ch}: playlist «{name}» {'created' if made else 'NOT created: ' + Y.why(ans)}")
                return True
            ans = Y.call({"account": ACCOUNT[ch], "task": "playlist_add", "prompt": "playlist", "video_id": v["id"],
                          "style": name, "timeout_s": 180})
        if ans.get("error") in ("busy", "expired", "refused") or str(ans.get("error") or "").startswith("http_"):
            return True
        ok = bool(ans.get("ok")) and name in str(ans.get("text_md") or "")
        rec = {"playlist": name, "tries": rec.get("tries", 0) + 1, "at": Y.iso(), "title": v.get("title")}
        rec["status"] = "done" if ok else ("failed" if rec["tries"] >= TRIES else "retry")
        if not ok:
            rec["why"] = Y.why(ans)
        state["videos"][key] = rec
        Y.log(f"{key}: {'into' if ok else 'NOT into'} «{name}»" + ("" if ok else f" ({rec['why']})"))
        return True
    return False


# ------------------------------------------------------------------ the poll and the pinned question (DotCoin)
def extras() -> list[dict]:
    """The long videos' own poll and question (long_shorts.py's state: out/shorts.json `poll` / `pin`)."""
    out = []
    for v in (Y.load_json(LS.STATE).get("videos") or {}).values():
        long_ = v.get("long") or {}
        if v.get("channel") == "dotcoin" and long_.get("id") and v.get("public_at"):
            out.append({"ref": v["ref"], "long": long_, "public_at": v["public_at"], "poll": v.get("poll"), "pin": v.get("pin")})
    return sorted(out, key=lambda x: x["public_at"], reverse=True)


def poll_step(state: dict, dry: bool) -> bool:
    now = Y.now().astimezone(Y.TEHRAN)
    if now.weekday() not in POLL_DAYS or now.time() < POLL_AT or now.time() > time(22, 30):
        return False
    day = now.date().isoformat()
    if day in state["polls"]:
        return False
    cand = next((x for x in extras() if isinstance(x.get("poll"), dict)
                 and not any(p.get("ref") == x["ref"] for p in state["polls"].values())), None)
    if not cand:
        return False
    poll = cand["poll"]
    opts = [str(o).strip()[:65] for o in poll.get("options") or [] if str(o).strip()][:3]
    q = str(poll.get("question") or "").strip()
    if len(opts) != 3 or not q:
        state["polls"][day] = {"ref": cand["ref"], "status": "skipped", "why": "the poll needs a question and 3 options"}
        return False
    if dry:
        Y.log(f"would post the poll of {cand['ref']}: {q} / {opts}")
        return False
    with LS.channel_lock("dotcoin") as ok:
        if not ok:
            return False
        ans = Y.call({"account": "youtube-web", "task": "post_poll", "prompt": q, "description": opts[0], "tags": opts[1],
                      "style": opts[2], "timeout_s": 180})
    done = bool(ans.get("ok")) and q[:20] in " ".join(str(ans.get("text_md") or "").split())
    state["polls"][day] = {"ref": cand["ref"], "question": q, "status": "done" if done else "check",
                           "at": Y.iso(), "why": "" if done else Y.why(ans)}
    Y.log(f"dotcoin: community poll {'posted' if done else 'NOT confirmed (look in Studio)'}: {q}")
    return True


def pin_step(state: dict, dry: bool) -> bool:
    for x in extras():
        vid = x["long"]["id"]
        if vid in state["pins"] or not str(x.get("pin") or "").strip():
            continue
        if Y.now() - (Y.parse(x["public_at"]) or Y.now()) > timedelta(days=3):
            state["pins"][vid] = {"status": "skipped", "why": "older than 3 days"}
            continue
        text = " ".join(str(x["pin"]).split())[:500]
        if dry:
            Y.log(f"would pin under {vid}: {text}")
            return False
        with LS.channel_lock("dotcoin") as ok:
            if not ok:
                return False
            head = " ".join(re.sub(r"[^\w\s،؟?!:‌]", " ", text).split()[:6])  # (the comment's first words: its thread)
            ans = Y.call({"account": "youtube-web", "task": "comment_pin", "prompt": text, "video_id": vid, "style": head,
                          "timeout_s": 180})
        seen = " ".join(str(ans.get("text_md") or "").split())
        done = bool(ans.get("ok")) and text[:20] in seen and re.search(r"Pinned|پین", seen, re.I) is not None
        state["pins"][vid] = {"status": "done" if done else "check", "text": text, "at": Y.iso(),
                              "why": "" if done else Y.why(ans) + " " + seen[:120]}
        Y.log(f"dotcoin: pinned question under {vid} {'done' if done else 'NOT confirmed (look on the page)'}")
        return True
    return False


def one_pass(dry: bool) -> int:
    if Y.quiet_now() or Y.now().astimezone(Y.TEHRAN).time() > time(23, 30):
        return 0
    state = load()
    try:
        ran = pin_step(state, dry) or poll_step(state, dry) or playlist_step(state, dry)
    finally:
        if not dry:
            save(state)
    return 0 if ran or True else 0


def status() -> int:
    s = load()
    print("playlists:", json.dumps(s["playlists"], ensure_ascii=False))
    done = sum(1 for v in s["videos"].values() if v.get("status") == "done")
    print(f"videos in playlists: {done}; waiting/failed: " + json.dumps(
        {k: v for k, v in s["videos"].items() if v.get("status") != "done"}, ensure_ascii=False)[:800])
    print("polls:", json.dumps(s["polls"], ensure_ascii=False))
    print("pins:", json.dumps(s["pins"], ensure_ascii=False))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.status:
        return status()
    with open(LOCK, "w") as lk:
        try:
            fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 0
        return one_pass(a.dry_run)


if __name__ == "__main__":
    sys.exit(main())

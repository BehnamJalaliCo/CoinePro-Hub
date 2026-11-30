#!/usr/bin/env python3
"""The weekly YouTube report of both channels (owner 2026-11-30: «همه رو بساز»), from PUBLIC data only.

Every day at 09:00 Tehran (yt-report.timer, user Hub) a snapshot of every video and Short the uploaders put up
(their state files): its public views and likes (YouTube's own web API, signed out) and the channels'
subscriber counts, kept in /home/Hub/sites/youtube-weekly/snapshots.json. On Mondays the report of the last
7 days is written to /home/Hub/sites/youtube-weekly/<date>.md: subscribers gained, views gained per channel and
per kind (long video / reel Short / Short cut from a long video), the top 10 by views gained, the series
(subject playlists) that grew most, the comments (answered or waiting), what the automations did.
Retention and subscribers gained PER video are Studio-only (YouTube Analytics): not read, so the profile
that uploads for both channels is never used for a report.

    yt_report.py              the snapshot, and on Monday (Tehran) the report
    yt_report.py --report     the report now (from the snapshots there are)
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import time
import urllib.error
import urllib.request
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import yt_comments as C  # noqa: E402
import yt_growth as G  # noqa: E402
import ytweb as Y  # noqa: E402

OUT = Y.HOME / "youtube-weekly"
SNAP = OUT / "snapshots.json"
CTX = {"client": {"clientName": "WEB", "clientVersion": "2.20251120.01.00", "hl": "en", "gl": "US"}}
KIND_FA = {"long": "ویدیوی بلند", "short": "شورتِ ریلز", "cut": "شورتِ بریده از ویدیوی بلند"}
NAME = {"bjtech": "Behnam Jalali | AI & Tech (@behnamjalali-tech)", "dotcoin": "Dot Coin (@DotCoin-me)"}


def post(ep: str, body: dict) -> dict:
    req = urllib.request.Request(f"https://www.youtube.com/youtubei/v1/{ep}?prettyPrint=false",
                                 data=json.dumps({"context": CTX, **body}).encode(), headers=C.UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8", "replace") or "{}")


def num(s: str) -> int:
    s = s.replace(",", "").strip()
    mult = 1000 if s.endswith("K") else 1_000_000 if s.endswith("M") else 1
    try:
        return int(float(s.rstrip("KM")) * mult)
    except ValueError:
        return 0


def stats(video_id: str) -> dict:
    """The video's OWN counts (its videoViewCountRenderer: the page also lists other videos' views)."""
    d = post("next", {"videoId": video_id})
    vv = (C.find(d, "videoViewCountRenderer", []) or [{}])[0]
    text = str(((vv.get("viewCount") or {}).get("simpleText")) or "")
    m = re.search(r"([\d.,]+[KM]?)\s+views?", text)
    views = num(m.group(1)) if m else (0 if re.search(r"No views", text) else None)
    s = json.dumps(d, ensure_ascii=False)
    likes = re.findall(r"like this video along with ([\d,]+) other", s)
    return {"views": views, "likes": num(likes[0]) if likes else 0}


def subscribers(channel_id: str) -> int | None:
    s = json.dumps(post("browse", {"browseId": channel_id}), ensure_ascii=False)
    got = re.findall(r"(\d[\d.,]*[KM]?) subscribers?", s)
    return num(got[0]) if got else None


def snapshot() -> dict:
    snaps = Y.load_json(SNAP)
    snaps.setdefault("days", {})
    day = Y.now().astimezone(Y.TEHRAN).date().isoformat()
    vids = {}
    for v in all_videos():
        try:
            st = stats(v["id"])
        except (urllib.error.URLError, OSError, ValueError):
            continue
        vids[v["id"]] = {**st, "channel": v["channel"], "kind": v["kind"], "title": v.get("title"), "at": v.get("at"),
                         "w": v.get("w")}
        time.sleep(0.4)
    subs = {}
    for ch, c in C.CHANNELS.items():
        try:
            subs[ch] = subscribers(c["id"])
        except (urllib.error.URLError, OSError, ValueError):
            subs[ch] = None
    snaps["days"][day] = {"at": Y.iso(), "videos": vids, "subscribers": subs}
    for old in sorted(snaps["days"])[:-60]:  # (two months kept)
        snaps["days"].pop(old, None)
    OUT.mkdir(parents=True, exist_ok=True)
    Y.save_json(SNAP, snaps)
    return snaps


def all_videos() -> list[dict]:
    """Every upload of the state files, whatever its age (the report's base)."""
    keep, C.MAX_AGE_DAYS = C.MAX_AGE_DAYS, 3650
    try:
        return C.our_videos()
    finally:
        C.MAX_AGE_DAYS = keep


def fa(n: object) -> str:
    return str(n).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def report() -> Path:
    snaps = Y.load_json(SNAP).get("days") or {}
    if not snaps:
        raise RuntimeError("no snapshot yet")
    days = sorted(snaps)
    now_d = days[-1]
    week_ago = (Y.now().astimezone(Y.TEHRAN).date() - timedelta(days=7)).isoformat()
    base_d = next((d for d in reversed(days) if d <= week_ago), days[0])
    cur, base = snaps[now_d], snaps[base_d]
    since = Y.now() - timedelta(days=7)
    lines = [f"# گزارش هفتگی یوتیوب — {fa(now_d)}", "",
             f"بازه: از عکسِ {fa(base_d)} تا {fa(now_d)} (داده‌ی عمومی یوتیوب؛ ماندگاری و سابسکرایبِ هر ویدیو فقط در "
             "Studio Analytics است و خوانده نشد).", ""]
    comments = C.load()["comments"].values()
    growth = G.load()
    long_shorts = Y.load_json(Y.HOME / "long-shorts.json").get("videos") or {}
    for ch in C.CHANNELS:
        vids = {k: v for k, v in cur["videos"].items() if v["channel"] == ch}
        first = base_d == now_d  # (the first report: no week-old snapshot yet, so the totals rank)
        gain = {k: (v.get("views") or 0) - (0 if first else ((base["videos"].get(k) or {}).get("views") or 0))
                for k, v in vids.items()}
        s_now, s_base = (cur.get("subscribers") or {}).get(ch), (base.get("subscribers") or {}).get(ch)
        new = [v for v in vids.values() if (Y.parse(v.get("at")) or Y.now()) >= since]
        lines += [f"## {NAME[ch]}", "",
                  f"- **سابسکرایبر:** {fa(s_now)}" + (f" ({'+' if s_now - s_base >= 0 else ''}{fa(s_now - s_base)} در این بازه)"
                                                     if isinstance(s_now, int) and isinstance(s_base, int) and base_d != now_d else ""),
                  f"- **بازدیدِ تازه‌ی این بازه:** {fa(sum(gain.values()))} (همه‌ی بازدیدها: {fa(sum((v.get('views') or 0) for v in vids.values()))})",
                  f"- **آپلودهای این هفته:** " + "، ".join(f"{fa(sum(1 for v in new if v['kind'] == k))} {KIND_FA[k]}"
                                                         for k in ("long", "short", "cut")), ""]
        lines += ["| نوع | تعداد | بازدیدِ تازه | میانه‌ی بازدیدِ هر ویدیو |", "|---|---|---|---|"]
        for k in ("long", "short", "cut"):
            ks = [x for x, v in vids.items() if v["kind"] == k]
            med = statistics.median([vids[x].get("views") or 0 for x in ks]) if ks else 0
            lines.append(f"| {KIND_FA[k]} | {fa(len(ks))} | {fa(sum(gain[x] for x in ks))} | {fa(int(med))} |")
        top = sorted(vids, key=lambda x: gain[x], reverse=True)[:10]
        lines += ["", "**ده ویدیوی پربازدیدِ این هفته (بازدیدِ تازه):**" if not first
                  else "**ده ویدیوی پربازدید (همه‌ی بازدیدها: اولین گزارش، هنوز عکسِ یک هفته پیش نیست):**", ""]
        for x in top:
            v = vids[x]
            lines.append(f"1. {str(v.get('title') or x)[:90]} — {fa(gain[x])} بازدید، {fa(v.get('likes') or 0)} لایک "
                         f"({KIND_FA[v['kind']]}) https://youtu.be/{x}")
        series: dict[str, int] = {}
        for x, v in vids.items():
            name = G.series_of(ch, {**v, "flow": ""})
            series[name] = series.get(name, 0) + gain[x]
        lines += ["", "**موضوع‌ها (سری‌ها) به ترتیب بازدیدِ تازه:** " + "، ".join(
            f"{n} {fa(g)}" for n, g in sorted(series.items(), key=lambda kv: kv[1], reverse=True)), ""]
        cs = [c for c in comments if c["channel"] == ch]
        cnt = {k: sum(1 for c in cs if c.get("status") == k) for k in ("sent", "ready", "needs_answer", "skip")}
        lines += [f"- **کامنت‌ها:** {fa(len(cs))} خوانده‌شده؛ جواب‌داده {fa(cnt['sent'])}، آماده‌ی جواب {fa(cnt['ready'])}"
                  f"{' (منتظرِ اجازه‌ی API مالک)' if not C.token_file(ch).exists() else ''}، سؤالِ منتظرِ جواب {fa(cnt['needs_answer'])}",
                  f"- **شورت‌های بریده از ویدیوی بلند:** " + fa(sum(1 for v in long_shorts.values() if v.get("channel") == ch
                                                                for s in v.get("shorts") or [] if s.get("status") == "done"))
                  + " آپلودشده، " + fa(sum(1 for v in long_shorts.values() if v.get("channel") == ch
                                           for s in v.get("shorts") or [] if s.get("status") == "ready")) + " در نوبت",
                  f"- **پلی‌لیست‌ها:** " + fa(sum(1 for k, v in growth["videos"].items() if k.startswith(ch + "|") and v.get("status") == "done"))
                  + " ویدیو در سری‌ها", ""]
    polls = [p for p in growth["polls"].values() if p.get("status") == "done" and (Y.parse(p.get("at")) or since) >= since]
    pins = [p for p in growth["pins"].values() if p.get("status") == "done" and (Y.parse(p.get("at")) or since) >= since]
    lines += [f"_نظرسنجیِ کامیونیتیِ دات کوین این هفته: {fa(len(polls))}؛ سؤالِ پین‌شده: {fa(len(pins))}._", ""]
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{now_d}.md"
    path.write_text("\n".join(lines) + "\n", "utf-8")
    return path


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if not a.report:
        snapshot()
    if a.report or Y.now().astimezone(Y.TEHRAN).weekday() == 0:
        p = report()
        Y.log(f"weekly report: {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

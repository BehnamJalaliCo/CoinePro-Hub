#!/usr/bin/env python3
"""A page's reel numbers for its workshop session (growth scout's third brief, 2026-12-07: the «viral
sequel» rule of bjtech-reels). Read only: one SELECT on IG-Hub's account_posts over ssh (the same path as
watch/growth_scout.py), nothing written there.

Every 2 hours (systemd/bjtech-stats.timer, as Hub) it writes the page's reels of the last 14 days with their
views, the page's 14-day median, the 5x line and the sequel that is due (if any) to
/home/studio/kits/<kit>/stats.json (as studio, via sudo; the workshop's sessions cannot ssh). sync.sh never
overwrites it (the kit's source has no stats.json) and kits_sync_ws2.sh carries it to workshop 2.

A reel is VIRAL when it passed 5x the median within 24 h of its posting: seen at or over the line by a run
made while the reel was at most SEEN_H hours old (the state file keeps when each reel first crossed). A
sequel is DUE for VIRAL_DUE_H hours after the crossing, until a later reel of the page opens with «پارت ۲»
(or «پارت ۳» …: the viral's part + 1).

usage: page_stats.py [--account behnamjalali_tech] [--kit bjtech-reels] [--print]   (--print: no writes)
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

# ⟨2026-12-18⟩ pages of the SECOND Meta app live on the second IG-Hub (box ighub-2, database ighub2):
# @behnamjalali_tech (the old @behnamjalali.tech was disabled) and @dontcallzero
IG2 = frozenset({"behnamjalali_tech", "dontcallzero"})


def igq(account: str) -> list[str]:
    box, db = ("ighub-2", "ighub2") if account in IG2 else ("ighub", "ighub")
    return ["ssh", "-p", "1367", "-i", "/home/Hub/.ssh/hubcenter_ed25519", "-o", "BatchMode=yes",
            "-o", "ConnectTimeout=20", "hub@65.109.212.82",
            f"sudo incus exec {box} -- su postgres -c 'psql -d {db} -X -A -t -P pager=off'"]
STATE_DIR = Path("/home/Hub/sites/page-stats")
DAYS = 14
FACTOR = 5.0
SEEN_H = 26  # a crossing counts when seen while the reel is ≤ 24 h old (+2 h: the timer's step)
VIRAL_DUE_H = 48
MATURE_H = 24  # the median is taken over reels at least this old (a fresh reel's views say little yet)
FA_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
PART = re.compile(r"(?:پارت|part|قسمت)\s*([0-9۰-۹]+)", re.I)


def fetch(account: str) -> list[dict]:
    if not re.fullmatch(r"[A-Za-z0-9._]{1,40}", account):
        raise SystemExit(f"bad account {account!r}")
    sql = f"""SELECT coalesce(json_agg(r ORDER BY r.posted_at DESC), '[]') FROM (
  SELECT p.id, p.posted_at, p.views, p.reach, p.saved, p.shares, p.follows, p.comments_count AS comments,
         round(p.watch_avg_ms/1000.0, 1) AS watch_s, p.caption, p.permalink, p.insights_at
  FROM account_posts p JOIN ig_accounts a ON a.id = p.account_id
  WHERE a.username = '{account}' AND p.posted_at > now() - interval '{DAYS} days'
    AND (p.product_type = 'REELS' OR p.media_type = 'VIDEO')) r;"""
    r = subprocess.run(igq(account), input=sql.encode(), capture_output=True, timeout=180)
    if r.returncode != 0:
        raise SystemExit(f"IG-Hub query failed: {r.stderr.decode('utf-8', 'replace')[:300]}")
    return json.loads(r.stdout.decode("utf-8") or "[]")


def ts(s: str) -> datetime:
    return datetime.fromisoformat(s)


def first_line(caption: str | None) -> str:
    return next((ln.strip() for ln in (caption or "").splitlines() if ln.strip()), "")[:160]


def part_of(caption: str | None) -> int:
    m = PART.search(first_line(caption))
    return int(m.group(1).translate(FA_DIGITS)) if m else 1


def build(account: str, kit: str, rows: list[dict], state: dict, now: datetime) -> dict:
    for r in rows:
        r["age_h"] = round((now - ts(r["posted_at"])).total_seconds() / 3600, 1)
    mature = [r["views"] for r in rows if r["views"] is not None and r["age_h"] >= MATURE_H]
    pool = mature or [r["views"] for r in rows if r["views"] is not None]
    median = statistics.median(pool) if pool else 0
    line = round(FACTOR * median)
    crossed = state.setdefault("crossed", {})
    for r in rows:
        if median and r["views"] is not None and r["views"] >= line and r["age_h"] <= SEEN_H:
            crossed.setdefault(r["id"], {"at": now.isoformat(timespec="minutes"), "views": r["views"],
                                         "age_h": r["age_h"], "line": line})
    # the state keeps a crossing only as long as the reel is in the window
    ids = {r["id"] for r in rows}
    state["crossed"] = {k: v for k, v in crossed.items() if k in ids}
    reels = []
    for r in rows:
        c = state["crossed"].get(r["id"])
        reels.append({
            "posted_tehran": (ts(r["posted_at"]) + timedelta(hours=3, minutes=30)).strftime("%Y-%m-%d %H:%M"),
            "age_h": r["age_h"], "views": r["views"], "x_median": round(r["views"] / median, 1)
            if median and r["views"] is not None else None,
            "viral": bool(c), "reach": r["reach"], "saves": r["saved"], "shares": r["shares"],
            "follows": r["follows"], "comments": r["comments"], "watch_s": r["watch_s"],
            "first_line": first_line(r["caption"]), "permalink": r["permalink"], "id": r["id"],
        })
    sequel = None
    for r in rows:  # newest first: the newest viral whose sequel is still open
        c = state["crossed"].get(r["id"])
        if not c or now - ts(c["at"]) > timedelta(hours=VIRAL_DUE_H):
            continue
        want = part_of(r["caption"]) + 1
        later = [x for x in rows if ts(x["posted_at"]) > ts(r["posted_at"]) and part_of(x["caption"]) == want]
        sequel = {
            "due": not later,
            "part": want,
            "viral_first_line": first_line(r["caption"]),
            "viral_caption": (r["caption"] or "")[:1200],
            "viral_permalink": r["permalink"],
            "viral_posted_tehran": (ts(r["posted_at"]) + timedelta(hours=3, minutes=30)).strftime("%Y-%m-%d %H:%M"),
            "viral_views": r["views"], "x_median": round(r["views"] / median, 1) if median else None,
            "crossed_at_utc": c["at"],
            "due_until_utc": (ts(c["at"]) + timedelta(hours=VIRAL_DUE_H)).isoformat(timespec="minutes"),
            "done_by": later[0]["permalink"] if later else None,
        }
        break
    return {
        "account": account, "kit": kit,
        "generated_at_utc": now.isoformat(timespec="minutes"),
        "stale_after_utc": (now + timedelta(hours=8)).isoformat(timespec="minutes"),
        "median_views_14d": median, "viral_line": line, "factor": FACTOR,
        "rule": "viral = at least factor x the 14-day median within 24 h of posting; sequel = due until "
                "due_until_utc or until a later reel's caption opens with «پارت <part>»",
        "sequel": sequel,
        "reels": reels,
    }


def write_kit(kit: str, doc: dict) -> None:
    dst = f"/home/studio/kits/{kit}/stats.json"
    data = json.dumps(doc, ensure_ascii=False, indent=1).encode()
    subprocess.run(["sudo", "-n", "-u", "studio", "tee", dst + ".new"], input=data, check=True,
                   stdout=subprocess.DEVNULL, timeout=60)
    subprocess.run(["sudo", "-n", "-u", "studio", "mv", dst + ".new", dst], check=True, timeout=60)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--account", default="behnamjalali_tech")
    ap.add_argument("--kit", default="bjtech-reels")
    ap.add_argument("--print", action="store_true", help="print the document, write nothing")
    a = ap.parse_args()
    if not re.fullmatch(r"[a-z0-9-]{1,40}", a.kit):
        raise SystemExit(f"bad kit {a.kit!r}")
    state_file = STATE_DIR / f"{a.account}.json"
    try:
        state = json.loads(state_file.read_text())
    except (OSError, ValueError):
        state = {}
    doc = build(a.account, a.kit, fetch(a.account), state, datetime.now(UTC))
    if a.print:
        print(json.dumps({k: v for k, v in doc.items() if k != "reels"}, ensure_ascii=False, indent=1))
        for r in doc["reels"]:
            print(f"{r['posted_tehran']}  {r['views']!s:>6}  x{r['x_median']}  {'VIRAL ' if r['viral'] else ''}"
                  f"{r['first_line'][:70]}")
        return 0
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    state_file.write_text(json.dumps(state, ensure_ascii=False, indent=1))
    write_kit(a.kit, doc)
    s = doc["sequel"]
    print(f"{a.account}: {len(doc['reels'])} reels, median {doc['median_views_14d']}, line {doc['viral_line']}, "
          f"sequel {'DUE part ' + str(s['part']) if s and s['due'] else 'none' if not s else 'done'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

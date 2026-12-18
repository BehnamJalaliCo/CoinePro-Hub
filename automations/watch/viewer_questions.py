#!/usr/bin/env python3
"""«سؤال شما» — real viewer questions for the weekly reply reel (the growth scout's 12-08 17:30Z brief #3).

bjtech, fxbyfx and dot.coin.me each make ONE reel a week whose frame 0 is a REAL comment of the page's own
viewers (username blurred), answered in the page's normal format. The workshop's sessions cannot reach IG-Hub,
so this host job reads the candidates (read only: one SELECT on IG-Hub's `comments` over ssh, the same path as
growth_scout.py) and writes them to /home/studio/kits/<kit>/questions.json (as studio, via sudo). sync.sh never
overwrites it (the kit's source has no questions.json) and kits_sync_ws2.sh carries it to workshop 2.

What is a candidate: a top-level comment of the last WINDOW_DAYS days on one of the page's posts, not by the page,
not hidden or deleted, 4+ words, asking something (a «؟»/«?» or a question word), no link, @mention or phone
number, and not a question already answered: a «سؤال شما» reel's topic carries « · q<comment id>», so every id
found in the page's hub publications (media.publications.topic_fa) is `used`. NO USERNAME is ever written: only
its length (`user_len`), so the card can draw a blurred name of a believable width. The session still judges:
a question worth a reel, decent, on the page's subject; none = the slot keeps its normal lane (never invent one).

usage: viewer_questions.py [--print]   (--print: print the candidates, write nothing)
Run by viewer-questions.timer (every 6 h).
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import UTC, datetime, timedelta

PAGES = {"behnamjalali_tech": "bjtech-reels", "fxbyfx": "fxbyfx-reels", "dot.coin.me": "dotcoin-reels"}
WINDOW_DAYS = 28
KEEP = 12
PG = "coinepro-hq-postgres-1"
# ⟨2026-12-18⟩ pages of the SECOND Meta app live on the second IG-Hub (box ighub-2, database ighub2):
# @behnamjalali_tech (the old @behnamjalali.tech was disabled) and @dontcallzero
IG2 = frozenset({"behnamjalali_tech", "dontcallzero"})


def igq(account: str) -> list[str]:
    box, db = ("ighub-2", "ighub2") if account in IG2 else ("ighub", "ighub")
    return ["ssh", "-p", "1367", "-i", "/home/Hub/.ssh/hubcenter_ed25519", "-o", "BatchMode=yes",
            "-o", "ConnectTimeout=20", "hub@65.109.212.82",
            f"sudo incus exec {box} -- su postgres -c 'psql -d {db} -X -A -t -P pager=off'"]
QWORDS = re.compile(
    r"(چطور|چطوری|چجوری|چگونه|چرا|چیه|چیست|کدوم|کدام|آیا|^میشه|^می‌شه|چقدر|کجا|فرق|بهتره|یا\s+نه|"
    r"یعنی\s+چی|سوال|سؤال|راهنمایی)")
PERSIAN = re.compile(r"[\u0600-\u06FF]")
BAD = re.compile(r"https?://|www\.|@\w|(?:\+?98|0)9\d{9}|[۰-۹0-9]{10,}")
FA_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")


def fetch(account: str) -> list[dict]:
    if not re.fullmatch(r"[A-Za-z0-9._]{1,40}", account):
        raise SystemExit(f"bad account {account!r}")
    sql = f"""SELECT coalesce(json_agg(r ORDER BY r.at DESC), '[]') FROM (
  SELECT c.comment_id AS id, c.text, c.at, length(coalesce(c.from_username, '')) AS user_len,
         c.rule_id IS NOT NULL AS keyword_rule, p.permalink, p.posted_at,
         left(regexp_replace(coalesce(p.caption, ''), '\\s+', ' ', 'g'), 120) AS reel_first_line
  FROM comments c JOIN ig_accounts a ON a.id = c.account_id
  LEFT JOIN account_posts p ON p.id = c.media_id
  WHERE a.username = '{account}' AND c.at > now() - interval '{WINDOW_DAYS} days'
    AND c.parent_id IS NULL AND c.deleted_at IS NULL AND NOT c.hidden
    AND c.from_id IS DISTINCT FROM a.ig_user_id
    AND lower(coalesce(c.from_username, '')) <> lower(coalesce(a.username, ''))
    AND length(coalesce(c.text, '')) BETWEEN 15 AND 400) r;"""
    r = subprocess.run(igq(account), input=sql.encode(), capture_output=True, timeout=180)
    if r.returncode != 0:
        raise SystemExit(f"IG-Hub query failed: {r.stderr.decode('utf-8', 'replace')[:300]}")
    return json.loads(r.stdout.decode("utf-8") or "[]")


def used_ids(account: str) -> set[str]:
    r = subprocess.run(["docker", "exec", PG, "psql", "-U", "postgres", "-d", "hq", "-X", "-A", "-t", "-c",
                        "SELECT coalesce(topic_fa, '') FROM media.publications WHERE account = '"
                        + account.replace("'", "") + "' AND topic_fa ~ 'q[0-9]{6,}'"],
                       capture_output=True, timeout=60)
    return set(re.findall(r"q(\d{6,})", r.stdout.decode("utf-8", "replace").translate(FA_DIGITS)))


def score(text: str) -> float:
    """2 for a question mark, 1 for a question word (both = 3), plus up to 0.9 for a fuller question; 0 = none."""
    q = ("؟" in text or "?" in text) * 2 + (1 if QWORDS.search(text) else 0)
    return q + min(len(text.split()), 18) / 20 if q else 0


def build(account: str, kit: str, now: datetime) -> dict:
    used = used_ids(account)
    out, seen = [], set()
    for c in fetch(account):
        text = " ".join((c.get("text") or "").split())
        letters = [ch for ch in text if ch.isalpha()]
        if (c["id"] in used or len(text.split()) < 3 or BAD.search(text) or text in seen
                or not letters or sum(bool(PERSIAN.match(ch)) for ch in letters) < 0.6 * len(letters)):
            continue  # answered, too short, a link / mention / phone, a duplicate, or not Persian
        s = score(text)
        if s < 1:
            continue
        seen.add(text)
        out.append({
            "id": c["id"], "text": text, "at_utc": c["at"], "user_len": int(c.get("user_len") or 8),
            "keyword_rule": bool(c.get("keyword_rule")), "score": round(s, 2),
            "reel": {"permalink": c.get("permalink"), "first_line": c.get("reel_first_line") or "",
                     "posted_utc": c.get("posted_at")},
        })
    out.sort(key=lambda x: x["at_utc"], reverse=True)  # newest first among equals
    out.sort(key=lambda x: -x["score"])
    return {
        "account": account, "kit": kit,
        "generated_at_utc": now.isoformat(timespec="minutes"),
        "stale_after_utc": (now + timedelta(hours=30)).isoformat(timespec="minutes"),
        "window_days": WINDOW_DAYS,
        "rule": "real top-level viewer comments that ask something; never edit their meaning, never invent one; "
                "the username is NEVER here (user_len only: draw it blurred); answered ids are left out "
                "(a «سؤال شما» topic ends with « · q<id>»)",
        "used": sorted(used),
        "questions": out[:KEEP],
    }


def write_kit(kit: str, doc: dict) -> None:
    dst = f"/home/studio/kits/{kit}/questions.json"
    data = json.dumps(doc, ensure_ascii=False, indent=1).encode()
    subprocess.run(["sudo", "-n", "-u", "studio", "tee", dst + ".new"], input=data, check=True,
                   stdout=subprocess.DEVNULL, timeout=60)
    subprocess.run(["sudo", "-n", "-u", "studio", "mv", dst + ".new", dst], check=True, timeout=60)


def main() -> int:
    show = "--print" in sys.argv
    now = datetime.now(UTC)
    rc = 0
    for account, kit in PAGES.items():
        try:
            doc = build(account, kit, now)
        except SystemExit as e:
            print(f"{account}: {e}")
            rc = 1
            continue
        if show:
            print(f"== {account} ({len(doc['questions'])} candidates, {len(doc['used'])} used)")
            for q in doc["questions"]:
                print(f"  {q['score']:>4}  {q['text'][:110]}")
            continue
        write_kit(kit, doc)
        print(f"{account}: {len(doc['questions'])} candidates -> /home/studio/kits/{kit}/questions.json")
    return rc


if __name__ == "__main__":
    sys.exit(main())

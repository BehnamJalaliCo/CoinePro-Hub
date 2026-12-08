#!/usr/bin/env python3
"""The growth & innovation scout (owner 2026-12-06): «یه مهندس قوی توی بازار … به همه پیج ها مشرف باشه …
جلوتر از بازار و محتوا باشه … فقط با خودت در ارتباط باشه … آستانه مصرفی داشته باشه».

Three times a day (timer) it gathers every page's real numbers from IG-Hub (posts with views, watch time,
saves, shares, follows; daily reach and followers) into one data pack, then Claude Opus 5.5 reads the pack,
the page kits and its own journal, looks at the market (Instagram/YouTube, competitors, what wins now) with a
capped number of web lookups, and writes a short brief of concrete changes. The brief goes to the lead
session (tmux CoinePro-HQ) as `[SCOUT …]`; the lead decides and applies. The scout changes nothing itself.

Off: `growth_scout` in owner.settings.flows_off. --dry: build the pack and print it, no model.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

PG = "coinepro-hq-postgres-1"
OFF_KEY = "growth_scout"
HOME = Path("/home/Hub/growth-scout")
JOURNAL = HOME / "JOURNAL.md"
TMUX = "CoinePro-HQ"
MODEL = "claude-opus-5-5"
MAX_TURNS = 45
TIMEOUT_S = 1800
BAO = "http://127.0.0.1:8200/v1/kv/data/claude-runtime/"
BAO_TOKEN = Path("/home/Hub/.secrets/openbao-admin.token")
ACCOUNTS = ("oauth-2", "oauth")
IGQ = ["ssh", "-p", "1367", "-i", "/home/Hub/.ssh/hubcenter_ed25519", "-o", "BatchMode=yes",
       "hub@65.109.212.82", "sudo incus exec ighub -- su postgres -c 'psql -d ighub -X -A -F \"|\" -P pager=off'"]
KITS = "/home/Hub/CoinePro-Hub/automations/kits"

PACK_SQL = r"""
\echo '## Pages: followers now / 7 days ago / 14 days ago; daily reach (last 7 days)'
SELECT a.username, a.status, a.closed_at IS NOT NULL AS closed,
  (SELECT followers FROM account_days d WHERE d.account_id=a.id ORDER BY day DESC LIMIT 1) AS f_now,
  (SELECT followers FROM account_days d WHERE d.account_id=a.id AND day <= current_date-7 ORDER BY day DESC LIMIT 1) AS f_7d,
  (SELECT followers FROM account_days d WHERE d.account_id=a.id AND day <= current_date-14 ORDER BY day DESC LIMIT 1) AS f_14d,
  (SELECT string_agg(coalesce(reach,0)::text, ',' ORDER BY day) FROM account_days d WHERE d.account_id=a.id AND day > current_date-8) AS reach_7d,
  (SELECT string_agg(coalesce(follows,0)::text, ',' ORDER BY day) FROM account_days d WHERE d.account_id=a.id AND day > current_date-8) AS follows_7d
FROM ig_accounts a WHERE a.status <> 'paused' OR a.closed_at IS NOT NULL ORDER BY a.username;
\echo '## Followers by day, last 14 days per page (Meta days = Pacific time; the last day is still running): the count at the day''s end, the change vs the day before, and that day''s reels (Tehran time, views). Per-reel follows are empty: judge follows by this table'
SELECT username, day, followers, f_change, reels FROM (
  SELECT a.username, d.day, d.followers,
    d.followers - lag(d.followers) OVER (PARTITION BY d.account_id ORDER BY d.day) AS f_change,
    (SELECT string_agg(to_char(p.posted_at AT TIME ZONE 'Asia/Tehran','MM-DD HH24:MI') || ' ' || coalesce(p.views,0) || 'v '
        || left(regexp_replace(coalesce(p.caption,''),'\s+',' ','g'),40), ' ; ' ORDER BY p.posted_at)
     FROM account_posts p WHERE p.account_id = d.account_id AND p.media_type = 'VIDEO'
       AND (p.posted_at AT TIME ZONE 'America/Los_Angeles')::date = d.day) AS reels
  FROM account_days d JOIN ig_accounts a ON a.id = d.account_id
  WHERE (a.status <> 'paused' OR a.closed_at IS NOT NULL) AND d.day > current_date - 16
) t WHERE day > current_date - 15 ORDER BY username, day;
\echo '## Reels and posts of the last 14 days (Tehran time), newest first'
SELECT a.username, to_char(p.posted_at AT TIME ZONE 'Asia/Tehran','MM-DD HH24:MI') AS at_teh, p.media_type, p.product_type,
  p.views, p.reach, p.like_count AS likes, p.comments_count AS comments, p.saved, p.shares, p.follows, p.profile_visits,
  round(p.watch_avg_ms/1000.0,1) AS watch_s, left(regexp_replace(coalesce(p.caption,''),'\s+',' ','g'),110) AS caption, p.permalink
FROM account_posts p JOIN ig_accounts a ON a.id=p.account_id
WHERE p.posted_at > now() - interval '14 days' ORDER BY a.username, p.posted_at DESC;
"""


def sql_hub(q: str) -> str:
    r = subprocess.run(["docker", "exec", PG, "psql", "-U", "postgres", "-d", "hq", "-X", "-A", "-F", "|", "-P",
                        "pager=off", "-c", q], capture_output=True, timeout=120)
    return r.stdout.decode("utf-8", "replace")


def off() -> bool:
    out = sql_hub(f"SELECT coalesce('{OFF_KEY}' = ANY(flows_off), false) FROM owner.settings WHERE id = 1")
    return "\nt\n" in out


def pack() -> str:
    r = subprocess.run(IGQ, input=PACK_SQL.encode(), capture_output=True, timeout=300)
    ig = r.stdout.decode("utf-8", "replace") or f"(IG-Hub data unavailable: {r.stderr.decode()[:200]})"
    flows = sql_hub("SELECT key, account, state, kind, schedule->'hours' AS hours, "
                    "jsonb_array_length(coalesce(schedule->'stories','[]')) AS stories, cycle "
                    "FROM automations.flows WHERE state <> 'off' ORDER BY account, key")
    yt = sql_hub("SELECT to_char(at,'MM-DD HH24:MI') AS at, channel, account, outcome, url FROM media.publish_log "
                 "WHERE at > now() - interval '7 days' AND channel ILIKE '%youtube%' ORDER BY at DESC LIMIT 40")
    return (f"# Data pack {datetime.now(UTC):%Y-%m-%d %H:%M} UTC\n\n{ig}\n\n## The hub's flows (what each page "
            f"posts; hours in Tehran)\n{flows}\n\n## YouTube publishes logged by the hub, 7 days (DotCoin "
            f"and bjtech longs publish through host uploaders NOT logged here)\n{yt}\n")


def tokens() -> list[str]:
    out = []
    for name in ACCOUNTS:
        try:
            req = urllib.request.Request(BAO + name, headers={"X-Vault-Token": BAO_TOKEN.read_text().strip()})
            with urllib.request.urlopen(req, timeout=10) as r:
                tok = json.load(r)["data"]["data"].get("token")
            if tok:
                out.append(tok)
        except Exception:  # noqa: BLE001
            continue
    return out


BRIEF = """You are the holding's GROWTH & INNOVATION ENGINEER for its Instagram pages and YouTube channels (crypto,
trading, forex, tech/AI). The owner's goal: fast ORGANIC follower growth
with few reels — take the market from competitors. You are the "eye of God" over every page: you know who wins
what in the market, why, and what our pages must do next. You advise ONLY the lead engineer (who builds the
content pipelines and decides); you change nothing yourself.

Read first: the data pack {pack}, your own journal {journal} (what you advised before, what was tried, results —
never repeat advice already given unless its result is in; check whether past advice worked), and the page kits
under {kits}/<page>-*/README.md and */DIRECTION.md when you need how a page's content is made today.

Pages (IG username → language/audience): behnamjalali.tech (fa, tech & AI news; its strength = innovation),
theprochart (fa, trading charts → pro-chart.com), bitmart (fa, money facts/stories), dot.coin.me (fa, crypto
education → dotcoin.me), zarib100x (fa, crypto trading, exchange campaigns), fxbyfx (fa, forex).
Exchange campaigns (WEEX, LBank, Ourbit referral offers) run 1–2 a week on zarib100x and dot.coin.me.
The owner's experience: on his old page, an excited, slightly exaggerated face-to-camera "this exchange gives you
$100 bonus right now, no conditions" got 100k comments — hooks, energy, a concrete offer and a comment trigger win.
The owner's taste: bitmart's topics are good but its edit looks cheap and amateur; quality must look premium.
Rules you never break: no fake claims or invented numbers about exchanges; no mass-produced/duplicate content
(YouTube inauthentic-content policy); no night posting 00:00–08:10 Tehran; pages are
young and were suspended once for volume — volume rises step by step (≤ ~1.5–2x a week).
The owner's standing decisions (2026-12-06/07; never advise against them, never re-raise them as OWNER items):
- theprochart's video making is OWNER-LOCKED: never advise changing its reels, hooks, covers, kit or flows; report
  its numbers only.
- Comment → DM (keyword → private reply with buttons) is ALREADY built into IG-Hub for every page; no ManyChat or
  other tool is needed. Advise the comment WORD and the DM's content, never a tool to connect.
- The owner will not appear on camera for now: no face-to-camera or owner-voice ideas.
- Trial reels are OFF by the owner's decision.
- Every page except behnamjalali.tech is restricted in Account Status; the owner knows and has checked. Do not ask
  for Account Status checks; read low reach on those pages in that light.

Do this run:
1. From the pack: per page, what worked (top 3 posts by views/follows/watch time vs the page median) and WHY
   (hook, topic, format, length, hour), what failed, the trend (followers, reach). Be specific, cite the posts.
   Follows: the per-reel `follows` column is empty; judge follows by the «Followers by day» table (the day's
   follower change next to that day's reels).
2. Market: at most {web} web lookups in total (WebSearch/WebFetch). Look for what is winning NOW in our niches
   (Persian crypto Instagram, US crypto reels, Arabic crypto, AI/tech news reels, cartoon drama Shorts): formats,
   hooks, trends, sounds, series ideas, and one or two named competitors and their winning card. Spend lookups only
   where they change a decision.
3. Write the BRIEF (English, ≤ 45 lines): the 5–10 highest-impact changes, ranked, each = page(s) → exactly what to
   change in the content/pipeline (hook pattern, format, edit style, topic series, CTA/comment word, hour, volume
   step, cover) → why (evidence) → how to measure next run. Include at least one genuinely NEW idea (innovation)
   per run. Mark anything that needs the owner (money, his face/voice, accounts) as OWNER.
Your final message = the BRIEF only (the runner files each item's title line in your journal itself; write each
item's first line as **N. pages → change**).
"""


def run_model(pack_path: Path) -> str:
    prompt = BRIEF.format(pack=pack_path, journal=JOURNAL, kits=KITS, web=15)
    for tok in tokens():
        try:
            r = subprocess.run(
                ["claude", "-p", prompt, "--model", MODEL, "--max-turns", str(MAX_TURNS),
                 "--allowedTools", "Read,Grep,Glob,WebSearch,WebFetch",
                 "--add-dir", str(HOME), "--add-dir", KITS, "--output-format", "text"],
                capture_output=True, timeout=TIMEOUT_S, cwd=str(HOME),
                env=dict(os.environ, CLAUDE_CODE_OAUTH_TOKEN=tok))
            if r.returncode == 0 and r.stdout.strip():
                return r.stdout.decode("utf-8", "replace").strip()
        except subprocess.TimeoutExpired:
            continue
    return ""


def tell_lead(text: str) -> bool:
    one = " ".join(text.split())[:6000]
    r = subprocess.run(["tmux", "send-keys", "-t", TMUX, "-l", one], capture_output=True)
    if r.returncode:
        return False
    time.sleep(1)
    return subprocess.run(["tmux", "send-keys", "-t", TMUX, "Enter"], capture_output=True).returncode == 0


def main() -> int:
    dry = "--dry" in sys.argv
    if off():
        print("growth_scout is off (flows_off)")
        return 0
    (HOME / "data").mkdir(parents=True, exist_ok=True)
    JOURNAL.touch(exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%MZ")
    p = HOME / "data" / f"pack-{stamp}.md"
    p.write_text(pack())
    for old in sorted((HOME / "data").glob("pack-*.md"))[:-30]:
        old.unlink()
    if dry:
        print(p.read_text()[:4000])
        return 0
    brief = run_model(p)
    if not brief:
        print("no brief (model unavailable)")
        return 1
    (HOME / f"brief-{stamp}.md").write_text(brief)
    titles = [ln.strip() for ln in brief.splitlines() if re.match(r"^\*\*\d+\.", ln.strip())]
    with JOURNAL.open("a") as j:
        j.write(f"\n## {stamp} (brief-{stamp}.md)\n" + "\n".join(f"- {t}" for t in titles) + "\n")
    msg = (f"[SCOUT {stamp} — growth & innovation scout's brief, not the owner] {brief} | file: "
           f"{HOME}/brief-{stamp}.md. Decide, apply what is right, tell the owner in short Persian what changed.")
    print("told lead:", tell_lead(msg))
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""The automations' watchman (owner 2026-12-06): «یه ایجنت در حد هایکو بذار بالا سرشون … مشکلی بود بیاد به تو بگه».

Every run (timer, every 2 h) gathers plain facts with SQL and curl (cheap, no model), and only when
something is wrong asks Claude Haiku for a short triage, then hands the report to the lead session
(the owner's chat, tmux session CoinePro-HQ) so the problem gets fixed. One issue is reported again
only after REPEAT_H hours. Reports are kept in ~/.local/state/autowatch/.

Off: `auto_watch` in owner.settings.flows_off. Dry run: --dry (prints, sends nothing).
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

PG = "coinepro-hq-postgres-1"
OFF_KEY = "auto_watch"
STATE = Path.home() / ".local/state/autowatch"
REPEAT_H = 6
TMUX = "CoinePro-HQ"
MODEL = "claude-haiku-5-5"
BAO = "http://127.0.0.1:8200/v1/kv/data/claude-runtime/"
BAO_TOKEN = Path("/home/Hub/.secrets/openbao-admin.token")
ACCOUNTS = ("oauth-2", "oauth")
URLS = {
    "hq": "https://hq.coinepro.com/",
    "tradeyar_public_api": "https://tradeyar.trade-future.ir/api/v1/public/performance/summary?window=all",
    "trade-future.ir": "https://trade-future.ir/",
    "prochart_prices": "https://pro-chart.com/api/crypto/prices",
    "ig-hub": "https://ig-hub.ir/api/health",
    "dotcoin.me": "https://dotcoin.me/",
}


def sql(q: str) -> list[list[str]]:
    r = subprocess.run(["docker", "exec", PG, "psql", "-U", "postgres", "-d", "hq", "-X", "-At", "-F", "\t", "-c", q],
                       capture_output=True, timeout=120)
    if r.returncode:
        return [["SQL_ERROR", r.stderr.decode()[:200]]]
    return [ln.split("\t") for ln in r.stdout.decode().splitlines() if ln.strip()]


def off() -> bool:
    rows = sql(f"SELECT coalesce('{OFF_KEY}' = ANY(flows_off), false) FROM owner.settings WHERE id = 1")
    return bool(rows) and rows[0][0] == "t"


def facts() -> dict[str, list]:
    f: dict[str, list] = {}
    f["open_alerts_6h"] = sql(
        """SELECT to_char(a.opened_at,'HH24:MI'), fl.key, a.kind, a.day, left(a.note_fa,120)
             FROM automations.alerts a JOIN automations.flows fl ON fl.id = a.flow_id
            WHERE a.closed_at IS NULL AND a.opened_at > now() - interval '6 hours' ORDER BY a.opened_at""")
    f["late_flow_items"] = sql(
        """SELECT run_meta->'flow'->>'key', ref, status, run_meta->'flow'->>'publish_at'
             FROM work.work WHERE parent_id IS NULL AND run_meta ? 'flow'
              AND (run_meta->'flow'->>'publish_at')::timestamptz < now() - interval '30 minutes'
              AND (run_meta->'flow'->>'publish_at')::timestamptz > now() - interval '30 hours'
              AND (status NOT IN ('delivered','cancelled','done','closed')
                   OR (status = 'delivered' AND NOT (run_meta->'flow' ? 'sent')))
            ORDER BY run_meta->'flow'->>'publish_at'""")
    # ⟨2026-12-07⟩ a flow that is ON but has sent nothing for 26 h (fxbyfx went
    # quiet for days unnoticed): its last sent day per flow
    f["flows_silent_26h"] = sql(
        """SELECT fl.key, coalesce(to_char(max((w.run_meta->'flow'->>'sent')::timestamptz),'MM-DD HH24:MI'),'never')
             FROM automations.flows fl LEFT JOIN work.work w ON w.parent_id IS NULL
              AND w.run_meta->'flow'->>'key' = fl.key AND w.run_meta->'flow' ? 'sent'
            WHERE fl.state = 'on' AND fl.updated_at < now() - interval '30 hours'
              AND jsonb_array_length(coalesce(fl.schedule->'days','[]')) = 7
              -- event flows (breaking.py starts them only when real news lands): silence = no news, not a fault
              AND fl.key NOT IN ('bjtech_breaking','bjtech_flash','bjtech_tg_breaking')
            GROUP BY fl.key
           HAVING coalesce(max((w.run_meta->'flow'->>'sent')::timestamptz), 'epoch') < now() - interval '26 hours'
            ORDER BY 1""")
    f["failed_publish_jobs_3h"] = sql(
        """SELECT to_char(created_at,'HH24:MI'), work_ref, coalesce(error_code,''), left(summary_in,70)
             FROM infra.server_jobs WHERE kind = 'publish' AND state = 'failed'
              AND created_at > now() - interval '3 hours' ORDER BY created_at""")
    f["failed_claude_jobs_3h"] = sql(
        """SELECT count(*) FROM infra.server_jobs WHERE kind = 'claude' AND state = 'failed'
              AND created_at > now() - interval '3 hours' HAVING count(*) >= 3""")
    f["picture_players_held"] = sql(
        """SELECT player, login_state, web_state, to_char(web_error_until,'MM-DD HH24:MI'),
                  left(coalesce(web_last_failure::text,''),80), to_char(web_last_ok_at,'MM-DD HH24:MI')
             FROM substitutes.players
            WHERE web_error_until > now() OR login_state <> 'signed_in' AND player = 'gpt'""")
    f["picture_calls_stuck"] = sql(
        """SELECT player, count(*), to_char(min(created_at),'HH24:MI') FROM substitutes.calls
            WHERE state = 'queued' AND created_at < now() - interval '90 minutes'
              AND created_at > now() - interval '1 day' GROUP BY player""")
    f["picture_calls_failing_3h"] = sql(
        """SELECT player, state_reason, count(*) FROM substitutes.calls
            WHERE state = 'failed' AND created_at > now() - interval '3 hours'
            GROUP BY 1, 2 HAVING count(*) >= 3""")
    f["runners_silent"] = sql(
        """SELECT s.name, to_char(r.last_used_at,'MM-DD HH24:MI') FROM infra.runners r
             JOIN infra.servers s ON s.id = r.server_id
            WHERE r.revoked_at IS NULL AND r.last_used_at < now() - interval '10 minutes'""")
    f["claude_accounts"] = sql(
        """SELECT key, status FROM llm.connections WHERE key LIKE 'claude-max%' AND status <> 'disabled'
              AND status NOT IN ('enabled','ready')""")
    down = []
    for name, url in URLS.items():
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "curl/8 hub-autowatch"})
            with urllib.request.urlopen(req, timeout=20) as r:
                code = r.status
        except urllib.error.HTTPError as e:
            code = e.code
        except Exception as e:  # noqa: BLE001
            code = f"error {type(e).__name__}"
        if not (isinstance(code, int) and code < 400):
            down.append([name, str(code)])
    f["sites_down"] = down
    # ⟨2026-12-07⟩ LBank's API (lbankverify.com, Cloudflare) refused the new IP since the move; LBank
    # is whitelisting 65.109.212.82: report the day it opens (once), so TradeYar can be checked at once
    try:
        req = urllib.request.Request("https://fmapi.lbankverify.com/", headers={"User-Agent": "curl/8"})
        with urllib.request.urlopen(req, timeout=20) as r:
            lb = r.status
    except urllib.error.HTTPError as e:
        lb = e.code
    except Exception:  # noqa: BLE001
        lb = 0
    mark = STATE / "lbank_open"
    if lb != 403 and lb != 0 and not mark.exists():
        f["lbank_opened"] = [["fmapi.lbankverify.com", str(lb), "LBank no longer blocks our IP: check TradeYar"]]
        mark.write_text(str(lb))
    du = subprocess.run(["df", "--output=pcent", "/"], capture_output=True, text=True).stdout.split()[-1]
    if int(du.rstrip("%")) >= 85:
        f["disk_full"] = [["/", du]]
    return f


PROBLEM_KEYS = ("flows_silent_26h", "open_alerts_6h", "late_flow_items", "failed_publish_jobs_3h", "failed_claude_jobs_3h",
                "picture_players_held", "picture_calls_stuck", "picture_calls_failing_3h", "runners_silent",
                "claude_accounts", "sites_down", "disk_full", "lbank_opened")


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


def triage(problems: dict) -> str:
    prompt = (
        "You are the watchman of a content-automation hub (Instagram reels/stories, YouTube longs, "
        "Telegram, TradeYar/Pro-Chart sites). Below are FACTS gathered now "
        f"(UTC {datetime.now(UTC):%Y-%m-%d %H:%M}, Tehran = UTC+3:30). Write a SHORT triage in English for "
        "the engineer who fixes things: at most 8 lines, most urgent first, each line = what is wrong + "
        "the likely cause from the facts + where to look. No preamble, no advice to the owner. Facts:\n"
        + json.dumps(problems, ensure_ascii=False, indent=1)[:12000]
    )
    for tok in tokens():
        try:
            r = subprocess.run(["claude", "-p", prompt, "--model", MODEL, "--max-turns", "1",
                                "--output-format", "text"], capture_output=True, timeout=240,
                               env=dict(os.environ, CLAUDE_CODE_OAUTH_TOKEN=tok))
            if r.returncode == 0 and r.stdout.strip():
                return r.stdout.decode("utf-8", "replace").strip()
        except subprocess.TimeoutExpired:
            continue
    return "(no model triage: raw facts only)"


def tell_lead(text: str) -> bool:
    one = " ".join(text.split())[:3500]
    r = subprocess.run(["tmux", "send-keys", "-t", TMUX, "-l", one], capture_output=True)
    if r.returncode:
        return False
    time.sleep(1)
    return subprocess.run(["tmux", "send-keys", "-t", TMUX, "Enter"], capture_output=True).returncode == 0


def main() -> int:
    dry = "--dry" in sys.argv
    if off():
        print("auto_watch is off (flows_off)")
        return 0
    STATE.mkdir(parents=True, exist_ok=True)
    # ⟨2026-12-08⟩ the growth scout's reel views at a fixed age (~3 h / ~24 h): one more snapshot each run
    if not dry:
        try:
            subprocess.run([sys.executable, "-I", str(Path(__file__).with_name("growth_scout.py")), "--snap"],
                           capture_output=True, timeout=180)
        except (OSError, subprocess.TimeoutExpired):
            pass
    f = facts()
    problems = {k: f[k] for k in PROBLEM_KEYS if f.get(k)}
    # ⟨2026-12-07⟩ self-heal: browser-web's Playwright driver dies now and then («Assertion error»,
    # «Invalid InterceptionId») and every picture call answers browser_unavailable until a restart
    dead = [r for r in f.get("picture_calls_failing_3h", []) if len(r) > 1 and r[1] == "browser_unavailable"]
    # only while it is still down: a call that finished well after the last browser_unavailable means the
    # browser came back by itself (12-07 17:04: 69 queued calls failed in one second, then all went well)
    # ⟨2026-12-09⟩ per player (gemini sat on «profile browser is not running» 04:00–06:20 while gpt, held for
    # its quota, had an old done call that cancelled the heal): a player is healed by its OWN later success only
    dead = [r for r in dead if not sql(f"""SELECT 1 FROM substitutes.calls WHERE player = '{r[0]}' AND state = 'done'
            AND finished_at > (SELECT max(finished_at) FROM substitutes.calls WHERE player = '{r[0]}'
                               AND state_reason = 'browser_unavailable')""")]
    healed = STATE / "browser_restart"
    if dead and not dry and (not healed.exists() or time.time() - healed.stat().st_mtime > 3600):
        rc = subprocess.run(["docker", "restart", "coinepro-hq-browser-web-1"], capture_output=True).returncode
        healed.touch()
        f["self_heal"] = [["browser-web restarted", f"rc={rc}"]]
        problems["self_heal"] = f["self_heal"]
    seen_p = STATE / "seen.json"
    try:
        seen = json.loads(seen_p.read_text())
    except (OSError, ValueError):
        seen = {}
    now = time.time()
    seen = {k: v for k, v in seen.items() if now - v < 48 * 3600}
    fresh = {}
    for k, rows in problems.items():
        for row in rows:
            sig = hashlib.sha1(json.dumps([k, row[:3]], ensure_ascii=False).encode()).hexdigest()[:16]
            if now - seen.get(sig, 0) >= REPEAT_H * 3600:
                fresh.setdefault(k, []).append(row)
                seen[sig] = now
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%MZ")
    (STATE / f"facts-{stamp}.json").write_text(json.dumps(f, ensure_ascii=False, indent=1))
    for old in sorted(STATE.glob("facts-*.json"))[:-100]:
        old.unlink()
    if not fresh:
        print(f"{stamp}: all clear ({len(problems)} known issue kinds, none new)")
        if not dry:
            seen_p.write_text(json.dumps(seen))
        return 0
    note = triage(fresh)
    report = (f"[AUTOWATCH {stamp} — automated watchman report, not the owner] "
              f"{note} | facts: {json.dumps(fresh, ensure_ascii=False)[:1500]} | "
              f"full: {STATE}/facts-{stamp}.json. Check and fix; tell the owner in short Persian only if it matters.")
    (STATE / f"report-{stamp}.txt").write_text(report)
    print(report)
    if not dry:
        seen_p.write_text(json.dumps(seen))
        print("told lead:", tell_lead(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())

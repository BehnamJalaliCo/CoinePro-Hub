"""Read-only status evidence for the two existing monitors. No models or dispatches."""
import json
import os
import re
import subprocess
import tempfile
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

STATE = Path.home() / ".local/state/autowatch"
TZ = ZoneInfo("Asia/Tehran")
SOURCE = Path(__file__).with_suffix(".sql")
FIELDS = "id category flow day work order since status detail phase notified".split()
LABEL = {"alert": "هشدار", "work": "تحویل عقب‌افتاده", "publication": "رسید انتشار"}
CLOSED = {"alert_closed": "هشدار بسته شد", "handoff_recorded": "تحویل ثبت شد",
          "publication_recorded": "انتشار در ستاد ثبت شد", "cancelled": "لغو ثبت‌شده",
          "inactive": "جریان متوقف است", "closed_without_handoff": "پرونده بدون رسید تحویل بسته شد"}


def query():
    command = ["docker", "exec", "coinepro-hq-postgres-1", "psql", "-U", "postgres",
               "-d", "hq", "-X", "-qAt", "-F", "\t", "-v", "ON_ERROR_STOP=1", "-c",
               "BEGIN READ ONLY; SET LOCAL statement_timeout='5s'; SET LOCAL lock_timeout='500ms'; "
               + SOURCE.read_text() + "\nROLLBACK;"]
    data = subprocess.run(command, capture_output=True, timeout=12, check=True)
    return data.stdout.decode().splitlines()


def stamp(ts):
    return datetime.fromtimestamp(ts, TZ).strftime("%Y-%m-%d %H:%M")


def evolve(rows, before, now):
    old = before.get("pending", {})
    pending, changes, known = {}, [], set()
    for line in rows:
        values = line.split("\t")
        if len(values) != len(FIELDS) or not all(re.fullmatch(r"[a-zA-Z0-9_.-]{1,72}", v) for v in values):
            raise ValueError("unexpected evidence format")
        item = dict(zip(FIELDS, values))
        code = item["id"]
        if code in known or item["category"] not in LABEL:
            raise ValueError("unknown or duplicate evidence")
        known.add(code)
        item["since"] = int(item["since"])
        state = item["status"]
        if state == "rechecking" and item["category"] == "publication":
            # A moved schedule gets a new grace period, not a recovery receipt.
            if code in old:
                pending[code] = dict(old[code], **item)
            continue
        if state != "open":
            if state not in CLOSED:
                raise ValueError("unknown outcome")
            if code in old:
                changes.append(dict(item, observed=now))
            continue
        item["first_seen"] = old.get(code, {}).get("first_seen", now)
        item["checks"] = old.get(code, {}).get("checks", 0) + 1
        pending[code] = item
    # Loss of visibility is not proof of recovery. Missing records stay unconfirmed.
    for code in old.keys()-known:
        pending[code] = dict(old[code], status="unconfirmed")
    history = changes + [e for e in before.get("history", [])
                         if e["observed"] >= now - 7*86400 and e["id"] not in pending]
    return {"at": now, "pending": pending, "history": history[:250], "changes": changes}


def action(row):
    if row["status"] == "rechecking":
        return "زمان ثبت‌شده تغییر کرده است. تا تأیید مقصد دوباره ارسال نکن."
    if row["status"] == "unconfirmed":
        return "ردیف قابل مشاهده نیست، منبع و دامنه را دوباره بررسی کن."
    if row["category"] == "publication":
        return "رسید مقصد را با پرونده تطبیق بده. دوباره ارسال نکن."
    if row["detail"] == "cap_reached":
        return "اجرای آخر و بودجه را بررسی کن. سقف به تنهایی دلیل توقف نیست."
    if row["phase"] == "blocked":
        return "علت توقف و مالک رفع مانع را از پرونده بررسی کن."
    if row["phase"] == "waiting":
        return "پاسخ مورد انتظار و وضعیت کنترل کیفیت را بررسی کن."
    return "آخرین اجرا، بستهٔ خروجی و رسید تحویل را تطبیق بده."


def line(row, now):
    refs = " ".join(dict.fromkeys(v for v in (row["work"], row["order"],
                   row["id"] if row["category"] == "publication" else "-") if v != "-"))
    age = max(0, (now-row["since"])//60)
    if row["status"] in CLOSED:
        detail = CLOSED[row["status"]]
    else:
        detail = f"{row['detail']} / {row['phase']} · {age} دقیقه · {action(row)}"
    return f"- {LABEL[row['category']]} · {row['flow']} · {row['day']} · {refs} · {detail}"


def summary(data, limit=4):
    pending, now = data["pending"], data["at"]
    lines = [f"پیگیری داخلی دو مهندس در {stamp(now)} تهران",
             "بسته شدن هشدار، ثبت تحویل و ثبت انتشار سه وضعیت جدا هستند. هیچ کار معوقی را خودکار تکرار نکن."]
    current = [r for r in pending.values() if r["status"] == "open"]
    for typ, name in LABEL.items():
        rows = [r for r in current if r["category"] == typ]
        rows.sort(key=lambda r: (r["phase"]=="blocked", now-r["since"]>86400, r["since"], r["id"]))
        lines.append(f"{name} · {len(rows)} باز · {sum(now-r['since'] >= 21600 for r in rows)} بیش از شش ساعت")
        if typ == "alert":
            lines.append(f"بدون ثبت اعلان در ستاد · {sum(r['notified']=='no' for r in rows)}")
        if typ == "work":
            lines.append(f"از این موارد · {sum(r['phase']=='blocked' for r in rows)} متوقف · {sum(r['phase']=='waiting' for r in rows)} در انتظار پاسخ")
        lines.extend(line(row, now) for row in rows[:limit])
    rechecking = [r for r in pending.values() if r["status"] == "rechecking"]
    lines.append(f"در مهلت بررسی مجدد انتشار · {len(rechecking)}")
    lines.extend(line(row, now) for row in rechecking[:limit])
    missing = [r for r in pending.values() if r["status"] == "unconfirmed"]
    lines.append(f"نیازمند راستی‌آزمایی دوباره · {len(missing)}")
    lines.extend(line(row, now) for row in missing[:limit])
    # A quiet cycle may not generate a review. Preserve recent transitions for
    # the next regular report, including the scout's later read-only sample.
    changes = [r for r in data["history"] if limit is None or now-r["observed"]<=86400]
    lines.append(f"تغییر وضعیت مستند · {len(changes)}")
    lines.extend(line(row, now) + " · " + stamp(row["observed"]) for row in changes[:limit])
    return "\n".join(lines)


def save(path, text):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as tmp:
        tmp.write(text+"\n")
    os.replace(tmp.name, path)


def inspect(write=False):
    state = STATE / "followup.json"
    before = json.loads(state.read_text()) if state.exists() else {}
    result = evolve(query(), before, int(time.time()))
    if write:
        STATE.mkdir(parents=True, exist_ok=True)
        save(STATE / "followup.md", summary(result, None))
        save(state, json.dumps(result, ensure_ascii=False))
    return result


if __name__ == "__main__":
    print(summary(inspect()))

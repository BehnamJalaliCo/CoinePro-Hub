#!/usr/bin/env python3
"""Make The Call long: the picture ledger of ONE long (stdlib only; run in your work folder).

⟨2026-12-04⟩ The ChatGPT seat makes at most 400 pictures a Tehran day for ALL pages together (KIT/format.json); a
daily long needs ~the shots + 30 % (redos, sheets): tools/fmt.py says how many. A long never takes more than DAY_CAP
calls in one Tehran day, never has more than BATCH waiting at once (the other pages' pictures go between), and ALL of
Make The Call's longs together (two overlap: one's day 2, the next one's day 1) never take more than CHANNEL_CAP in a
Tehran day (every sibling W-*/build/pics.json in the workspace is counted). This ledger (build/pics.json) is the only
count: record every call the moment you make it.
THE SHEET GATE (owner 12-04): a shot that names a character whose sheet still holds a prop (SERIES/CAST.md says
«SHEET HOLDS …») gets no prompt: remake that sheet first (COMMON/characters/SHEETS.md), then put its new id in CAST.md.

    pics.py plan                  build/pics.json from script.md (every shot NNN, its cast, its place)
    pics.py next                  the shots you may ask for NOW (today's room, the batch room, in shot order)
    pics.py sent NNN CR-xxxx      one call made for shot NNN (also: sheet:<NAME> for a cast sheet)
    pics.py done NNN              the picture is in pics/NNN.png and you looked at it: good
    pics.py redo NNN "why"        the picture is wrong (face, hands, text, crop...): ask again (at most 2 more)
    pics.py skipped NNN per_day   the hub's day cap refused it (wait for 00:00 Tehran = 20:30 UTC)
    pics.py skipped NNN limited   ChatGPT itself is limited (see KIT/README.md «The half rule»)
    pics.py player gemini         the WHOLE long moves to Gemini (only by the half rule): every shot again
    pics.py status                the day's count, waiting, done, missing, the half point
    pics.py prompt NNN            THE prompt + file_ids for shot NNN (JSON): PROMPT_STYLE (with its PROPS sentence)
                                  + each NAMED character's look (case-insensitive, props stripped out of looks) + the
                                  place carried from the last named LOCATION + the SHOT. Use it for every call.
    pics.py lint                  every look that carries a prop/habit, every shot naming a cast member in lower case,
                                  every shot that names no place of the LOCATIONS block
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fmt  # noqa: E402  (the one length parameter: KIT/format.json)

_N = fmt.numbers()
DAY_CAP = max(160, _N["per_long_day"])  # calls of this long in one Tehran day (12-04: 160, raised for daily longs)
BATCH = _N["batch"]                     # of this long's calls waiting at once (queued or running)
CHANNEL_CAP = _N["channel_day"]         # ALL Make The Call calls in one Tehran day (the seat's rest = other pages)
REDOS = 2           # more tries of one shot after the first
TEHRAN = timezone(timedelta(hours=3, minutes=30))  # (Iran keeps no summer time since 2022)
LEDGER = Path("build/pics.json")
SHOT = re.compile(r"^(\d{3})\s*\|\s*([A-Z]):\s*(.+?)\s*\|\s*(.+)$")


def day() -> str:
    return datetime.now(TEHRAN).date().isoformat()


def load() -> dict:
    if not LEDGER.exists():
        sys.exit("no build/pics.json: run `pics.py plan` first")
    return json.loads(LEDGER.read_text())


def save(d: dict) -> None:
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    tmp = LEDGER.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=1, ensure_ascii=False))
    tmp.replace(LEDGER)


def today_calls(d: dict) -> int:
    return sum(1 for c in d["calls"] if c["day"] == day())


def channel_today(d: dict) -> int:
    """Today's calls of EVERY Make The Call long: this ledger + its siblings in the workspace (W-*/build/pics.json;
    the folder of each work is a sibling of this one)."""
    n = today_calls(d)
    here = LEDGER.resolve()
    cwd = Path.cwd().resolve()
    work = next((a for a in (cwd, *cwd.parents) if re.fullmatch(r"W-\d{3,9}", a.name)), cwd)
    ledgers = {*work.parent.glob("W-*/build/pics.json"), *work.parent.glob("W-*/build/build/pics.json")}
    for other in ledgers:
        if other.resolve() == here:
            continue
        try:
            n += sum(1 for c in json.loads(other.read_text()).get("calls") or [] if c.get("day") == day())
        except (OSError, ValueError):
            continue
    return n


def waiting(d: dict) -> list[str]:
    return [n for n, s in d["shots"].items() if s["state"] == "asked"]


def plan() -> None:
    if LEDGER.exists():
        sys.exit("build/pics.json exists (the ledger is never made twice)")
    shots = {}
    for ln in Path("script.md").read_text().splitlines():
        m = SHOT.match(ln.strip())
        if m:
            shots[m.group(1)] = {"state": "todo", "tries": 0, "why": ""}
    if not shots:
        sys.exit("script.md has no `NNN | X: line | PICTURE` shots")
    save({"player": "gpt", "shots": shots, "calls": [], "made": datetime.now(timezone.utc).isoformat()})
    print(f"planned {len(shots)} shots; player gpt; at most {DAY_CAP} calls a Tehran day, {BATCH} waiting at once, "
          f"all Make The Call longs at most {CHANNEL_CAP} a Tehran day")


def nxt() -> None:
    d = load()
    chan = channel_today(d)
    room = min(DAY_CAP - today_calls(d), BATCH - len(waiting(d)), CHANNEL_CAP - chan)
    want = [n for n, s in sorted(d["shots"].items()) if s["state"] in ("todo", "redo", "skipped")]
    if room <= 0:
        why = "today's calls are used up (next: 00:00 Tehran = 20:30 UTC)" if today_calls(d) >= DAY_CAP else \
            (f"Make The Call's longs took {chan} calls today (channel cap {CHANNEL_CAP}; next: 00:00 Tehran = 20:30 UTC)"
             if chan >= CHANNEL_CAP else f"{len(waiting(d))} calls are still waiting: look at what came back first")
        print(f"NONE now: {why}")
        return
    print("ASK " + " ".join(want[:room]) if want else "NONE: every shot is asked or done")


def mark(n: str, state: str, extra: str = "") -> None:
    d = load()
    if n.startswith("sheet:"):
        d["calls"].append({"day": day(), "shot": n, "ref": extra, "at": datetime.now(timezone.utc).isoformat()})
        save(d)
        print(f"{n}: call {extra} ({today_calls(d)}/{DAY_CAP} today)")
        return
    if n not in d["shots"]:
        sys.exit(f"no shot {n}")
    s = d["shots"][n]
    if state == "asked":
        if today_calls(d) >= DAY_CAP:
            sys.exit(f"STOP: {today_calls(d)} calls today already (cap {DAY_CAP}); wait for 00:00 Tehran")
        if channel_today(d) >= CHANNEL_CAP:
            sys.exit(f"STOP: Make The Call's longs took {channel_today(d)} calls today (cap {CHANNEL_CAP}); wait for 00:00 Tehran")
        if s["tries"] > REDOS:
            sys.exit(f"STOP: shot {n} was asked {s['tries']} times: rewrite its PICTURE line (simpler, clearer) first")
        s["tries"] += 1
        d["calls"].append({"day": day(), "shot": n, "ref": extra, "player": d["player"],
                           "at": datetime.now(timezone.utc).isoformat()})
    if state == "skipped":  # (a refused call never reached ChatGPT: it is not counted, nor tried)
        mine = [i for i, c in enumerate(d["calls"]) if c["shot"] == n]
        if mine:
            d["calls"].pop(mine[-1])
        s["tries"] = max(0, s["tries"] - 1)
    s["state"], s["why"] = state, (extra if state in ("redo", "skipped") else "")
    save(d)
    print(f"{n}: {state} ({today_calls(d)}/{DAY_CAP} calls today)")


def player(name: str) -> None:
    d = load()
    if name != "gemini" or d["player"] == "gemini":
        sys.exit("only gpt -> gemini, once (the half rule)")
    done = sum(1 for s in d["shots"].values() if s["state"] == "done")
    if done * 2 >= len(d["shots"]):
        sys.exit(f"NO: {done} of {len(d['shots'])} shots are done (half or more): wait for ChatGPT, never a mix")
    d["player"] = "gemini"
    for s in d["shots"].values():
        s.update(state="todo", tries=0, why="")
    save(d)
    print("the whole long moves to Gemini: every shot again (move pics/ to pics_gpt/ first; never mix)")


def status() -> None:
    d = load()
    by: dict[str, list[str]] = {}
    for n, s in sorted(d["shots"].items()):
        by.setdefault(s["state"], []).append(n)
    total, done = len(d["shots"]), len(by.get("done", []))
    days: dict[str, int] = {}
    for c in d["calls"]:
        days[c["day"]] = days.get(c["day"], 0) + 1
    print(f"player {d['player']} · shots {total} · done {done} · half {'PASSED' if done * 2 >= total else 'not yet'}")
    print(f"today ({day()}): {today_calls(d)}/{DAY_CAP} calls · waiting {len(waiting(d))}/{BATCH} · "
          f"all Make The Call longs {channel_today(d)}/{CHANNEL_CAP}")
    print("calls by Tehran day: " + ", ".join(f"{k} {v}" for k, v in sorted(days.items())))
    for st in ("asked", "redo", "skipped", "todo"):
        if by.get(st):
            print(f"{st}: {' '.join(by[st])}")
    if done == total:
        print("ALL DONE: every picture is in and looked at")


# ⟨2026-12-03⟩ props (owner: Dex held a burger in 18 of 21 Long 01 shots): a look is face, hair and clothes only;
# a prop appears only where the PICTURE line names it. These words in a look are cut out of it (with their clause).
PROP_WORDS = re.compile(r"\b(always|usually|eating|eats|chewing|holding|holds|carries|carrying|cup|coffee|burger|"
                        r"hot ?dog|chips|snack|food|sandwich|gum|cigarette|clipboard|keys?|phone|bag|briefcase|"
                        r"drink|bottle|can)\b", re.I)
KIT = Path(__file__).resolve().parent.parent
MAIN_SHEET = "720d78c9-0ae9-43c1-aa7c-df657cb39b2e"


def blocks(md: str, head: str) -> dict[str, str]:
    """`## CAST` / `## LOCATIONS` entries «- NAME: text» (continuation lines indented) -> {NAME: text}."""
    m = re.search(rf"^## {head}\b.*?$(.*?)(?=^## |\Z)", md, re.M | re.S)
    out: dict[str, str] = {}
    if not m:
        return out
    cur = None
    for ln in m.group(1).splitlines():
        e = re.match(r"^- ([A-Z0-9][A-Z0-9 .'&-]*?):\s*(.*)$", ln)
        if e:
            cur = e.group(1).strip()
            out[cur] = e.group(2).strip()
        elif cur and ln.startswith("  ") and ln.strip():
            out[cur] += " " + ln.strip()
    return out


def clean_look(look: str) -> tuple[str, list[str]]:
    keep, cut = [], []
    for part in re.split(r"(?<=[,;.])\s+|\s+\(", look):
        (cut if PROP_WORDS.search(part) else keep).append(part.strip(" ,;.()"))
    return ", ".join(p for p in keep if p), [c for c in cut if c]


HOLDS = re.compile(r"sheet holds", re.I)


def held_sheets() -> dict[str, str]:
    """SERIES/CAST.md (+ KIT_EP's) rows whose sheet still holds a prop («SHEET HOLDS A BURGER…»): {NAME: note}."""
    out: dict[str, str] = {}
    for f in (KIT / "series" / "CAST.md", KIT.parent / "makethecall-episodes" / "series" / "CAST.md"):
        if not f.exists():
            continue
        for ln in f.read_text().splitlines():
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if len(cells) >= 2 and HOLDS.search(cells[1]):
                name = re.sub(r"\s*\(.*", "", cells[0]).strip().upper()
                if name:
                    out.setdefault(name, cells[1][:120])
    return out


def cast_ids() -> dict[str, str]:
    """SERIES/CAST.md (+ KIT_EP's) rows «| NAME (…) | <uuid> … |» -> {NAME: uuid}."""
    ids: dict[str, str] = {}
    for f in (KIT / "series" / "CAST.md", KIT.parent / "makethecall-episodes" / "series" / "CAST.md"):
        if not f.exists():
            continue
        for ln in f.read_text().splitlines():
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if len(cells) >= 2:
                u = re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", cells[1])
                name = re.sub(r"\s*\(.*", "", cells[0]).strip().upper()
                if u and name and name not in ids:
                    ids[name] = u.group(0)
    return ids


def named(name: str, pic: str) -> bool:
    words = [name] + [w for w in name.replace(".", "").split() if len(w) > 2 and w not in ("MRS", "MR", "THE", "AGENT", "DR")]
    return any(re.search(rf"\b{re.escape(w)}\b", pic, re.I) for w in words)


def prompt(n: str) -> None:
    md = Path("script.md").read_text()
    cast, locs, ids = blocks(md, "CAST"), blocks(md, "LOCATIONS"), cast_ids()
    style = (KIT / "PROMPT_STYLE.txt").read_text().strip()
    last_loc, pic, warn = None, None, []
    for ln in md.splitlines():
        m = SHOT.match(ln.strip())
        if not m:
            continue
        for k in locs:
            if re.search(rf"\b{re.escape(k)}\b", m.group(4)):
                last_loc = k
        if m.group(1) == n:
            pic = m.group(4)
            break
    if pic is None:
        sys.exit(f"no shot {n} in script.md")
    refs, lines = [MAIN_SHEET], []
    held = held_sheets()
    for name, look in cast.items():
        if name in ("YOU",) or not named(name, pic):
            continue
        hk = next((k for k in held if k == name or k in name or name in k), None)
        if hk:
            sys.exit(f"STOP (the sheet gate): {name}'s sheet still holds a prop ({held[hk]}). Remake it first "
                     "(COMMON/characters/SHEETS.md, one gpt call), put the new id in SERIES/CAST.md, then ask again.")
        look2, cut = clean_look(look)
        if cut:
            warn.append(f"{name}: left out of the look (props only where the shot names them): {'; '.join(cut)}")
        key = next((k for k in ids if k == name or k in name or name in k), None)
        if key and ids[key] not in refs:
            refs.append(ids[key])
        elif not key:
            warn.append(f"{name}: no sheet id in SERIES/CAST.md (make the sheet first)")
        lines.append(f"{name} is exactly the character of the attached {name} sheet: {look2}.")
    if len(refs) > 4:
        warn.append(f"{len(refs) - 1} cast sheets named: at most 3 attach; keep the shot to 3 named characters")
    if last_loc:
        lines.append(f"The place (unless the shot says otherwise), {last_loc}: {locs[last_loc]}")
    text = style + "\n\n" + "\n".join(lines) + f"\n\nSHOT: {pic}\n\nWide horizontal 16:9 landscape picture."
    print(json.dumps({"shot": n, "file_ids": refs[:4], "prompt": text, "warnings": warn}, indent=1, ensure_ascii=False))


def lint() -> None:
    md = Path("script.md").read_text()
    cast, bad = blocks(md, "CAST"), 0
    for name, look in cast.items():
        _, cut = clean_look(look)
        if cut:
            bad += 1
            print(f"LOOK {name}: a prop/habit in the look (it would be in EVERY shot): {'; '.join(cut)}")
    for ln in md.splitlines():
        m = SHOT.match(ln.strip())
        if not m:
            continue
        for name in cast:
            first = name.replace(".", "").split()[-1]
            for w in re.findall(rf"\b{re.escape(first)}\b", m.group(4), re.I):
                if w != w.upper():
                    bad += 1
                    print(f"SHOT {m.group(1)}: «{w}» — write cast names in CAPITALS in PICTURE lines")
    # ⟨2026-12-03⟩ every PICTURE line names its place (a LOCATIONS name in CAPITALS): a carried place put Long 01's
    # «your street / your driveway» shots (5:10, 5:25) in the BANK lobby and the «garage» decision in the yard
    locs = blocks(md, "LOCATIONS")
    for ln in md.splitlines():
        m = SHOT.match(ln.strip())
        if m and locs and not any(re.search(rf"\b{re.escape(k)}\b", m.group(4)) for k in locs):
            bad += 1
            print(f"SHOT {m.group(1)}: names no place of LOCATIONS (write it in CAPITALS; add the place to LOCATIONS)")
    # ⟨2026-12-04⟩ STORY_BIBLE rule 5: the characters play the beats, the narrator (N) connects: ≤ 55 % of the lines
    spk = [m.group(2) for m in (SHOT.match(ln.strip()) for ln in md.splitlines()) if m]
    if spk and spk.count("N") / len(spk) > 0.55:
        bad += 1
        print(f"NARRATOR: {spk.count('N')} of {len(spk)} lines ({100 * spk.count('N') // len(spk)} %): at most 55 % "
              "(give beats to the characters: dialogue, reactions)")
    held = held_sheets()
    for name in cast:
        hk = next((k for k in held if k == name or k in name or name in k), None)
        if hk:
            bad += 1
            print(f"SHEET {name}: the sheet still holds a prop ({held[hk]}): remake it before any picture (SHEETS.md)")
    print("lint clean" if not bad else f"{bad} to fix in script.md")


def main() -> None:
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    cmd = a[0]
    if cmd == "plan":
        plan()
    elif cmd == "next":
        nxt()
    elif cmd == "sent" and len(a) >= 3:
        mark(a[1], "asked", a[2])
    elif cmd == "done" and len(a) >= 2:
        mark(a[1], "done")
    elif cmd == "redo" and len(a) >= 3:
        mark(a[1], "redo", " ".join(a[2:]))
    elif cmd == "skipped" and len(a) >= 3:
        mark(a[1], "skipped", a[2])
    elif cmd == "player" and len(a) >= 2:
        player(a[1])
    elif cmd == "status":
        status()
    elif cmd == "prompt" and len(a) >= 2:
        prompt(a[1])
    elif cmd == "lint":
        lint()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

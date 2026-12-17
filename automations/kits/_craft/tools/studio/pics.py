#!/usr/bin/env python3
"""A series' long: the picture ledger of ONE long (stdlib only; run in your work folder).

The limits in KIT/format.json are local scheduling budgets. A daily long typically needs one call
per shot plus redos and sheets. A long never takes more than DAY_CAP
calls in one Tehran day, never has more than BATCH waiting at once (the other pages' pictures go between), and ALL of
the series' longs together (two overlap: one's day 2, the next one's day 1) never take more than CHANNEL_CAP in a
Tehran day (every sibling work folder's build/pics.json in the workspace is counted: $CRAFT_WORK_GLOB, default W-*). This ledger (build/pics.json) is the only
count: record every call the moment you make it.
THE SHEET GATE (owner 12-04): a shot that names a character whose sheet still holds a prop (SERIES/CAST.md says
«SHEET HOLDS …») gets no prompt: remake that sheet first (the series' sheet guide), then put its new id in CAST.md.
KIT = $CRAFT_KIT, else the folder above this file's folder: KIT/format.json, KIT/PROMPT_STYLE.txt, KIT/series/CAST.md
(its FIRST row with a file id = the main character, whose sheet is attached to every prompt) and KIT/series/characters/.
More CAST.md files to read (a sibling kit of the same story world): $CRAFT_EXTRA_CAST (paths joined by «:»).

    pics.py plan --day YYYY-MM-DD build/pics.json from script.md (every shot NNN, its cast, its place); the day =
                                  your PUBLISH day (its caps: fmt.py --day; a nearer day's long goes first)
    pics.py next                  the shots you may ask for NOW (today's room, the batch room, in shot order)
    pics.py sent NNN <call ref>   one call made for shot NNN (also: sheet:<NAME> for a cast sheet)
    pics.py done NNN              the picture is in pics/NNN.png and you looked at it: good
    pics.py redo NNN "why"        the picture is wrong (face, hands, text, crop...): ask again (at most 2 more)
    pics.py skipped NNN per_day   the hub's day cap refused it (wait for 00:00 Tehran = 20:30 UTC)
    pics.py skipped NNN limited   only for a terminal refusal before enqueue, never for a held call
    pics.py player gpt            resume with ChatGPT Chat through the hub web player, preserving the ledger
    pics.py status                the day's count, waiting, done, missing and QC failures
    pics.py qc [--gate film|all]  ⟨2026-12-06⟩ THE PICTURE QC (owner: hands in odd places reached a published long):
                                  the hub's second eyes (pic_qc.py on a timer, every 3 min) look at every picture the
                                  moment it lands and write build/pics_qc.json; a failed picture is marked redo
                                  («QC: …»), `done` refuses it, and `--gate` (build.py runs it) exits 1 while any
                                  picture the build needs is unchecked or failed
    pics.py prompt NNN            THE prompt + file_ids for shot NNN (JSON): PROMPT_STYLE (with its PROPS sentence)
                                  + each NAMED character's look (case-insensitive, props stripped out of looks) + the
                                  place carried from the last named LOCATION + the SHOT. Use it for every call.
    pics.py lint                  every look that carries a prop/habit, every shot naming a cast member in lower case,
                                  every shot that names no place of the LOCATIONS block, every cast sheet not in
                                  SERIES/characters/
    pics.py cast NAME --sheet PATH.png --id <file uuid> --look "face, hair, clothes" --voice <Voice> --first "Long NN"
                 [--who "role"]   ⟨2026-12-04⟩ register a character (new or a remade sheet) in ONE step:
                                  SERIES/characters/<NAME>/{sheet.png, card.md}, its README row and its CAST.md row
THE CHARACTERS FOLDER (owner 2026-12-04): SERIES/characters/ holds every main character of the ONE story world. For
every ledger with a publish day (on or after format.json `characters_gate_from`, when set), `pics.py prompt` refuses a
shot that names a character whose CAST.md sheet is not registered there with the same file id: run `pics.py cast`
first. A ledger with no publish day only warns.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fmt  # noqa: E402  (the one length parameter: KIT/format.json)

_N = fmt.numbers()
DAY_CAP = max(160, _N["per_long_day"])  # calls of this long in one Tehran day (12-04: 160, raised for daily longs)
BATCH = _N["batch"]                     # of this long's calls waiting at once (queued or running)
# ALL the series' calls in one Tehran day (the seat's rest = other pages): $CRAFT_SERIES_DAY_CAP, else format.json
CHANNEL_CAP = int(os.environ.get("CRAFT_SERIES_DAY_CAP") or _N["channel_day"])
# the first publish day whose prompts need the characters folder (format.json `characters_gate_from`; "" = every
# ledger with a publish day)
CHARACTERS_FROM = str(fmt.load().get("characters_gate_from") or "")
WORK_GLOB = os.environ.get("CRAFT_WORK_GLOB", "W-*")  # the workspace's work folders (each long's own)
WORK_RE = re.compile(os.environ.get("CRAFT_WORK_RE", r"W-\d{3,9}"))
REDOS = 2           # more tries of one shot after the first
TEHRAN = timezone(timedelta(hours=3, minutes=30))  # (Iran keeps no summer time since 2022)
LEDGER = Path("build/pics.json")
QC_FILE = Path("build/pics_qc.json")  # ⟨2026-12-06⟩ the hub's picture QC verdicts (pic_qc.py), bound to each file's sha
SHOT_ID = re.compile(r"^\d{3}$")  # a film shot's key (the vertical cuts' keys: vNNN, cover_<cut>)
SHOT = re.compile(r"^(\d{3})\s*\|\s*([A-Z]):\s*(.+?)\s*\|\s*(.+)$")


def day() -> str:
    return datetime.now(TEHRAN).date().isoformat()


def load() -> dict:
    if not LEDGER.exists():
        sys.exit("no build/pics.json: run `pics.py plan` first")
    ledger = json.loads(LEDGER.read_text())
    # Old ledgers may still designate a retired source. Preserve existing receipts, attempts and shots.
    ledger["player"] = "gpt"
    return ledger


def save(d: dict) -> None:
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    tmp = LEDGER.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=1, ensure_ascii=False))
    tmp.replace(LEDGER)


def day_cap(d: dict) -> int:
    """This long's calls in one Tehran day: its OWN publish day's numbers (fmt.py --day) when the ledger has one."""
    return max(160, fmt.for_day(d["day"])["per_long_day"]) if d.get("day") else DAY_CAP


def today_calls(d: dict) -> int:
    return sum(1 for c in d["calls"] if c["day"] == day())


def siblings() -> list[dict]:
    """The series' other longs' ledgers in the workspace (WORK_GLOB/build/pics.json; each work's folder is a sibling
    of this one)."""
    here = LEDGER.resolve()
    cwd = Path.cwd().resolve()
    work = next((a for a in (cwd, *cwd.parents) if WORK_RE.fullmatch(a.name)), cwd)
    out = []
    for other in {*work.parent.glob(f"{WORK_GLOB}/build/pics.json"), *work.parent.glob(f"{WORK_GLOB}/build/build/pics.json")}:
        if other.resolve() == here:
            continue
        try:
            out.append(json.loads(other.read_text()))
        except (OSError, ValueError):
            continue
    return out


def channel_today(d: dict) -> int:
    """Today's calls of EVERY long of the series: this ledger + its siblings."""
    return today_calls(d) + sum(1 for o in siblings() for c in o.get("calls") or [] if c.get("day") == day())


def held_for_nearer(d: dict) -> int:
    """⟨2026-12-04⟩ The channel's calls kept for the longs published BEFORE this one (a nearer day goes first: a
    27-minute long asking early must never starve the next day's long): their shots still to ask. A ledger with no
    day is an older long (nearer). A ledger with no day of its own keeps nothing back (the old rule)."""
    if not d.get("day"):
        return 0
    return sum(sum(1 for s in (o.get("shots") or {}).values() if s.get("state") in ("todo", "redo", "skipped"))
               for o in siblings() if str(o.get("day") or "") < d["day"])


def waiting(d: dict) -> list[str]:
    return [n for n, s in d["shots"].items() if s["state"] == "asked"]


def plan(pub: str | None = None) -> None:
    if LEDGER.exists():
        if pub and re.fullmatch(r"\d{4}-\d{2}-\d{2}", pub):  # (an older ledger gets its publish day once)
            d = load()
            if not d.get("day"):
                d["day"] = pub
                save(d)
                print(f"the ledger's publish day: {pub} (at most {day_cap(d)} calls a Tehran day)")
                return
        sys.exit("build/pics.json exists (the ledger is never made twice)")
    if pub is not None and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", pub):
        sys.exit("--day YYYY-MM-DD: your publish day")
    shots = {}
    for ln in Path("script.md").read_text().splitlines():
        m = SHOT.match(ln.strip())
        if m:
            shots[m.group(1)] = {"state": "todo", "tries": 0, "why": ""}
    if not shots:
        sys.exit("script.md has no `NNN | X: line | PICTURE` shots")
    d = {"player": "gpt", "shots": shots, "calls": [], "made": datetime.now(timezone.utc).isoformat(),
         **({"day": pub} if pub else {})}
    save(d)
    print(f"planned {len(shots)} shots; player gpt; at most {day_cap(d)} calls a Tehran day, {BATCH} waiting at once, "
          f"all the series' longs at most {CHANNEL_CAP} a Tehran day (the longs published before yours first)"
          + ("" if pub else "; NO publish day: run `pics.py plan --day <your publish day>`"))


def nxt() -> None:
    d = load()
    chan, cap, kept = channel_today(d), day_cap(d), held_for_nearer(d)
    room = min(cap - today_calls(d), BATCH - len(waiting(d)), CHANNEL_CAP - chan - kept)
    want = [n for n, s in sorted(d["shots"].items()) if s["state"] in ("todo", "redo", "skipped")]
    if room <= 0:
        why = "today's calls are used up (next: 00:00 Tehran = 20:30 UTC)" if today_calls(d) >= cap else \
            (f"the series' longs took {chan} calls today (series cap {CHANNEL_CAP}; next: 00:00 Tehran = 20:30 UTC)"
             if chan >= CHANNEL_CAP else
             (f"{kept} of today's channel calls are kept for the longs published before yours (they go first): "
              "ask again in an hour or after 00:00 Tehran" if chan + kept >= CHANNEL_CAP else
              f"{len(waiting(d))} calls are still waiting: look at what came back first"))
        print(f"NONE now: {why}")
        return
    print("ASK " + " ".join(want[:room]) if want else "NONE: every shot is asked or done")


def qc_of(n: str) -> tuple[str, list[str]]:
    """The hub's QC verdict on pics/<n>.png as it is now: ("ok"|"failed"|"unchecked"|"missing", problems)."""
    f = Path("pics") / f"{n}.png"
    if not f.exists():
        return "missing", []
    try:
        v = (json.loads(QC_FILE.read_text("utf-8")) if QC_FILE.exists() else {}).get(n) or {}
    except ValueError:
        v = {}
    if v.get("sha") != hashlib.sha256(f.read_bytes()).hexdigest():
        return "unchecked", []
    return ("ok", []) if v.get("ok") else ("failed", list(v.get("problems") or []))


def qc_cmd(a: list[str]) -> int:
    """`pics.py qc` the table; `--gate film|all` exit 1 while a picture the build needs is unchecked or failed."""
    d = load()
    scope = a[a.index("--gate") + 1] if "--gate" in a and a.index("--gate") + 1 < len(a) else ""
    names = sorted(n for n in d["shots"] if scope != "film" or SHOT_ID.match(n))
    by: dict[str, list[str]] = {}
    for n in names:
        st, probs = qc_of(n)
        by.setdefault(st, []).append(n)
        if st == "failed":
            print(f"QC FAILED {n}: {'; '.join(probs)[:300]}")
    print("QC: " + " · ".join(f"{k} {len(v)}" for k, v in sorted(by.items())))
    if by.get("unchecked"):
        print(f"unchecked: {' '.join(by['unchecked'])}")
    if scope:
        if by.get("missing"):
            print("WAIT: missing ChatGPT images", " ".join(by["missing"][:40]))
            return 1
        bad = by.get("failed", []) + by.get("unchecked", [])
        if Path("build/QC_OVERRIDE").exists():
            print("QC gate: OVERRIDDEN by build/QC_OVERRIDE (the owner's word only)")
            return 0
        if bad:
            print(f"QC GATE CLOSED: {len(bad)} picture(s) failed or not looked at yet ({' '.join(bad[:40])}). Redo the "
                  "failed ones (`pics.py redo NNN \"<fix>\"` + ask again); the unchecked ones are looked at within "
                  "minutes (pic_qc.py, every 3 min): end the turn and build next turn.")
            return 1
        print("QC GATE OPEN: every picture the build needs passed")
    return 0


def mark(n: str, state: str, extra: str = "") -> None:
    d = load()
    if n.startswith("sheet:"):
        if not any(c.get("ref") == extra and c["shot"] == n for c in d["calls"]):
            d["calls"].append({"day": day(), "shot": n, "ref": extra, "player": "gpt",
                               "at": datetime.now(timezone.utc).isoformat()})
        save(d)
        print(f"{n}: call {extra} ({today_calls(d)}/{day_cap(d)} today)")
        return
    if n not in d["shots"]:
        sys.exit(f"no shot {n}")
    s = d["shots"][n]
    if state == "done":
        st, probs = qc_of(n)
        if st == "missing":
            sys.exit(f"WAIT: no returned ChatGPT image for {n} yet")
        if st == "failed":
            sys.exit(f"STOP: the hub's picture QC failed pics/{n}.png: {'; '.join(probs)[:400]} — "
                     f"`pics.py redo {n} \"<the fix>\"` and ask again")
    if state == "asked":
        if s["state"] in ("asked", "done"):
            sys.exit(f"KEEP: {n} is already {s['state']}. Reconcile its receipt before retrying.")
        if today_calls(d) >= day_cap(d):
            sys.exit(f"STOP: {today_calls(d)} calls today already (cap {day_cap(d)}); wait for 00:00 Tehran")
        if channel_today(d) >= CHANNEL_CAP:
            sys.exit(f"STOP: the series' longs took {channel_today(d)} calls today (cap {CHANNEL_CAP}); wait for 00:00 Tehran")
        if s["tries"] > REDOS:
            sys.exit(f"STOP: shot {n} was asked {s['tries']} times: rewrite its PICTURE line (simpler, clearer) first")
        s["tries"] += 1
        d["calls"].append({"day": day(), "shot": n, "ref": extra, "player": d["player"],
                           "at": datetime.now(timezone.utc).isoformat()})
    if state == "skipped":
        # A refusal before admission is different from a queued/held request. Never erase a receipt.
        if s["state"] == "done":
            sys.exit(f"KEEP: {n} is already done")
        if s["state"] == "asked" and extra in ("limited", "per_day", "queued", "running", "held"):
            sys.exit(f"WAIT: keep the existing request for {n} until the hub returns its final state")
    s["state"], s["why"] = state, (extra if state in ("redo", "skipped") else "")
    save(d)
    print(f"{n}: {state} ({today_calls(d)}/{day_cap(d)} calls today)")


def player(name: str) -> None:
    if name != "gpt":
        sys.exit("Only ChatGPT Chat through hub web player gpt is allowed. Keep the existing ledger.")
    d = load()
    save(d)
    print("ChatGPT Chat selected. Existing pictures, requests and shot states retained.")


def status() -> None:
    d = load()
    by: dict[str, list[str]] = {}
    for n, s in sorted(d["shots"].items()):
        by.setdefault(s["state"], []).append(n)
    film = {n: s for n, s in d["shots"].items() if SHOT_ID.match(n)}  # (vNNN / cover_<cut>: the vertical cuts')
    total, done = len(film), sum(1 for s in film.values() if s["state"] == "done")
    vert = {n: s for n, s in d["shots"].items() if n not in film}
    days: dict[str, int] = {}
    for c in d["calls"]:
        days[c["day"]] = days.get(c["day"], 0) + 1
    print(f"player {d['player']} · shots {total} · done {done}")
    print(f"today ({day()}): {today_calls(d)}/{day_cap(d)} calls · waiting {len(waiting(d))}/{BATCH} · "
          f"all the series' longs {channel_today(d)}/{CHANNEL_CAP} (kept for nearer days: {held_for_nearer(d)})"
          f" · publish day {d.get('day') or 'NOT SET (pics.py plan --day)'}")
    print("calls by Tehran day: " + ", ".join(f"{k} {v}" for k, v in sorted(days.items())))
    for st in ("asked", "redo", "skipped", "todo"):
        if by.get(st):
            print(f"{st}: {' '.join(by[st])}")
    qcf = [n for n in sorted(d["shots"]) if qc_of(n)[0] == "failed"]
    qcu = [n for n in sorted(d["shots"]) if qc_of(n)[0] == "unchecked"]
    print(f"picture QC: {len(qcf)} failed{' (' + ' '.join(qcf) + ')' if qcf else ''} · {len(qcu)} not looked at yet")
    if done == total:
        print("ALL DONE: every picture is in and looked at")
    if vert:
        vd = sum(1 for s in vert.values() if s["state"] == "done")
        print(f"the vertical cuts: {vd}/{len(vert)} done" + (" · VERTICALS DONE: the cuts may be made" if vd == len(vert)
                                                             else ""))
    elif done == total:
        print("the vertical cuts: not planned yet (pics.py vplan, after direction.json `cuts`)")


# ⟨2026-12-03⟩ props (owner: a side character held a burger in 18 of 21 shots of a first long): a look is face, hair and clothes only;
# a prop appears only where the PICTURE line names it. These words in a look are cut out of it (with their clause).
PROP_WORDS = re.compile(r"\b(always|usually|eating|eats|chewing|holding|holds|carries|carrying|cup|coffee|burger|"
                        r"hot ?dog|chips|snack|food|sandwich|gum|cigarette|clipboard|keys?|phone|bag|briefcase|"
                        r"drink|bottle|can)\b", re.I)
KIT = Path(os.environ.get("CRAFT_KIT") or Path(__file__).resolve().parent.parent)


def cast_files() -> list[Path]:
    """KIT/series/CAST.md first, then $CRAFT_EXTRA_CAST (a sibling kit's CAST.md files, «:»-joined)."""
    extra = [Path(x) for x in os.environ.get("CRAFT_EXTRA_CAST", "").split(os.pathsep) if x.strip()]
    return [KIT / "series" / "CAST.md", *extra]


def main_sheet() -> str | None:
    """The main character's sheet id: the FIRST row of KIT/series/CAST.md that holds a file id."""
    ids = cast_ids()
    return next(iter(ids.values()), None)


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
    """SERIES/CAST.md (+ $CRAFT_EXTRA_CAST) rows whose sheet still holds a prop («SHEET HOLDS A BURGER…»): {NAME: note}."""
    out: dict[str, str] = {}
    for f in cast_files():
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
    """SERIES/CAST.md (+ $CRAFT_EXTRA_CAST) rows «| NAME (…) | <uuid> … |» -> {NAME: uuid}, in file order."""
    ids: dict[str, str] = {}
    for f in cast_files():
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


UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
CHARS = KIT / "series" / "characters"


def char_dir(name: str) -> str:
    """«MRS. KOVAC» -> MRS_KOVAC (the characters folder's name of a cast member)."""
    return re.sub(r"[^A-Z0-9]+", "_", name.upper()).strip("_")


def registered(name: str, sheet_id: str) -> str | None:
    """None when SERIES/characters/<NAME>/ holds sheet.png and a card.md naming this sheet id; else what is missing."""
    d = CHARS / char_dir(name)
    if not (d / "sheet.png").is_file():
        return f"no {d.name}/sheet.png"
    try:
        card = (d / "card.md").read_text("utf-8")
    except OSError:
        return f"no {d.name}/card.md"
    return None if sheet_id in card else f"{d.name}/card.md names another sheet (remade? register the new one)"


def cast_cmd(a: list[str]) -> None:
    """pics.py cast NAME --sheet PATH --id UUID --look "..." --voice V --first "Long NN" [--who "role"]"""
    if not a or a[0].startswith("--"):
        sys.exit(__doc__)
    name = " ".join(w for w in a[0].upper().split())
    opts: dict[str, str] = {}
    rest = a[1:]
    while rest:
        if not rest[0].startswith("--") or len(rest) < 2:
            sys.exit(f"cast: «{rest[0]}»: options are --sheet --id --look --voice --first --who")
        opts[rest[0][2:]] = rest[1]
        rest = rest[2:]
    miss = [k for k in ("sheet", "id", "look", "voice", "first") if not opts.get(k)]
    if miss:
        sys.exit(f"cast: missing --{' --'.join(miss)}")
    src = Path(opts["sheet"])
    try:
        png = src.read_bytes()
    except OSError:
        sys.exit(f"cast: no sheet file {src}")
    if not png.startswith(b"\x89PNG\r\n\x1a\n"):
        sys.exit("cast: the sheet must be the creative's own PNG file")
    if not UUID.fullmatch(opts["id"]):
        sys.exit("cast: --id must be the sheet's hub file id (uuid)")
    look, cut = clean_look(opts["look"])
    if cut:
        sys.exit(f"cast: a look is face, hair and clothes only, no prop or habit: {'; '.join(cut)}")
    who = " ".join(opts.get("who", "").split())
    label = f"{name} ({who})" if who else name
    when = datetime.now(TEHRAN).date().isoformat()
    d = CHARS / char_dir(name)
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / ".sheet.png.part"
    tmp.write_bytes(png)
    tmp.replace(d / "sheet.png")
    (d / "card.md").write_text(
        f"# {label}\n\n- sheet file id (hub, company IG): {opts['id']} (registered {when})\n- look: {look}\n"
        f"- voice: {opts['voice']}\n- first story: {opts['first']}\n", "utf-8")
    # the folder's README table: one row per character
    readme = CHARS / "README.md"
    rows = readme.read_text("utf-8") if readme.exists() else (
        "# The main characters (owner 2026-12-04: one folder for the whole story)\n\n"
        "| who | folder |\n|---|---|\n")
    if not re.search(rf"^\|[^|]*\|\s*{re.escape(d.name)}\s*\|\s*$", rows, re.M):
        rows = rows.rstrip("\n") + f"\n| {label} | {d.name} |\n"
        readme.write_text(rows, "utf-8")
    # SERIES/CAST.md: the character's row replaced (a remade sheet) or added
    cast_md = KIT / "series" / "CAST.md"
    row = f"| {label} | {opts['id']} ({when}, characters/{d.name}) | {look} | {opts['voice']} | {opts['first']} |"
    lines = cast_md.read_text("utf-8").splitlines() if cast_md.exists() else [
        "| who | file id | look | voice | first long |", "|---|---|---|---|---|"]
    at = next((i for i, ln in enumerate(lines) if ln.startswith("|")
               and re.sub(r"\s*\(.*", "", ln.strip("|").split("|")[0]).strip().upper() == name), None)
    if at is not None:
        lines[at] = row
    else:
        last = max((i for i, ln in enumerate(lines) if ln.startswith("|")), default=len(lines) - 1)
        lines.insert(last + 1, row)
    cast_md.write_text("\n".join(lines) + "\n", "utf-8")
    print(f"registered {label}: characters/{d.name}/ (sheet.png, card.md), its README row and its CAST.md row")


def named(name: str, pic: str) -> bool:
    words = [name] + [w for w in name.replace(".", "").split() if len(w) > 2 and w not in ("MRS", "MR", "THE", "AGENT", "DR")]
    return any(re.search(rf"\b{re.escape(w)}\b", pic, re.I) for w in words)


# ⟨2026-12-05⟩ THE VERTICAL CUTS (owner: an early long's reel and promos were the 16:9 film letterboxed on a blurred copy,
# 60 % of the phone screen blur, the cover the same): every shot of a cut is redrawn as a 9:16 PORTRAIT (`vNNN`, the
# same moment, the same sheets) and every cut gets its own vertical cover picture (`cover_<cut>`, from direction.json
# `cuts[].cover_picture`). Their prompts swap the film's frame sentences for these.
WIDE = "WIDE HORIZONTAL 16:9 LANDSCAPE picture."
EDGES = "Keep faces and key objects away from the frame edges and out of the bottom fifth (the captions live there)."
TALL = ("TALL VERTICAL 9:16 PORTRAIT picture (a phone screen), the moment recomposed for it, never a wide picture "
        "squeezed: the subject large and close, filling the frame top to bottom.")
TALL_EDGES = ("Keep every face and key object inside the middle of the frame: away from the left and right edges, "
              "out of the top eighth and out of the bottom third (the phone's buttons and the captions live there).")
COVER_EDGES = ("A COVER: ONE big expressive face fills the upper-middle of the frame (between 15 % and 60 % of the "
               "height), the eyes sharp and readable even as a tiny thumbnail; the stake of the story clearly shown; "
               "the lower 35 % of the frame darker and calmer (the title goes there); nothing important within 12 % of "
               "the top or the bottom edge.")
CUT_KEY = re.compile(r"^(?:v(\d{3})|cover_(reel|promo[1-3]))$")


def cuts_of() -> list[dict]:
    """direction.json `cuts` (in build/, beside script.md)."""
    try:
        cuts = json.loads(Path("direction.json").read_text("utf-8")).get("cuts") or []
    except (OSError, ValueError):
        sys.exit("no direction.json with `cuts` here (run in build/)")
    return [c for c in cuts if isinstance(c, dict)]


def prompt(n: str) -> None:
    md = Path("script.md").read_text()
    cast, locs, ids = blocks(md, "CAST"), blocks(md, "LOCATIONS"), cast_ids()
    style = (KIT / "PROMPT_STYLE.txt").read_text().strip()
    m = CUT_KEY.match(n)
    shot_id = m.group(1) if m and m.group(1) else (None if m else n)
    cover = m.group(2) if m and m.group(2) else None
    last_loc, pic, warn = None, None, []
    for ln in md.splitlines():
        s = SHOT.match(ln.strip())
        if not s:
            continue
        for k in locs:
            if re.search(rf"\b{re.escape(k)}\b", s.group(4)):
                last_loc = k
        if shot_id is not None and s.group(1) == shot_id:
            pic = s.group(4)
            break
    if cover:
        cut = next((c for c in cuts_of() if c.get("name") == cover), None)
        pic = str((cut or {}).get("cover_picture") or "").strip() or None
        if pic is None:
            sys.exit(f"no `cover_picture` for the cut {cover} in direction.json (its PICTURE line: the cast in "
                     "CAPITALS, a place of LOCATIONS, one big face + the stake)")
        last_loc = next((k for k in locs if re.search(rf"\b{re.escape(k)}\b", pic)), None)
    if pic is None:
        sys.exit(f"no shot {shot_id or n} in script.md")
    if m:  # (a vertical redraw or a cover: the frame sentences of a phone screen)
        style = " ".join(style.split())
        if WIDE not in style or EDGES not in style:
            sys.exit("PROMPT_STYLE.txt's frame sentences changed (WIDE HORIZONTAL 16:9 … / Keep faces …): fix pics.py "
                     "WIDE and EDGES first")
        style = style.replace(WIDE, TALL).replace(EDGES, COVER_EDGES if cover else TALL_EDGES)
    main = main_sheet()
    refs, lines = ([main] if main else []), []
    if not main:
        warn.append("no main character sheet: KIT/series/CAST.md's first row names none (pics.py cast)")
    held = held_sheets()
    try:  # (the folder gate for a ledger with a publish day, from characters_gate_from; a ledger with no day warns)
        pub = str(json.loads(LEDGER.read_text()).get("day") or "")
        gate = bool(pub) and pub >= CHARACTERS_FROM
    except (OSError, ValueError):
        gate = True
    for name, look in cast.items():
        if name in ("YOU",) or not named(name, pic):
            continue
        hk = next((k for k in held if k == name or k in name or name in k), None)
        if hk:
            sys.exit(f"STOP (the sheet gate): {name}'s sheet still holds a prop ({held[hk]}). Remake it first "
                     "(the series' sheet guide, one gpt call), put the new id in SERIES/CAST.md, then ask again.")
        look2, cut = clean_look(look)
        if cut:
            warn.append(f"{name}: left out of the look (props only where the shot names them): {'; '.join(cut)}")
        key = next((k for k in ids if k == name or k in name or name in k), None)
        gap = registered(key, ids[key]) if key else None
        if gap and gate:
            sys.exit(f"STOP (the characters folder): {name}: {gap}. Register it first: python3 -I KIT/tools/pics.py "
                     f"cast \"{key}\" --sheet <its sheet .png> --id {ids[key]} --look \"<face, hair, clothes>\" "
                     "--voice <Voice> --first \"Long NN\" [--who \"role\"]")
        if gap:
            warn.append(f"{name}: not in SERIES/characters/ ({gap}): register it (pics.py cast)")
        if key and ids[key] not in refs:
            refs.append(ids[key])
        elif not key:
            warn.append(f"{name}: no sheet id in SERIES/CAST.md (make the sheet first)")
        lines.append(f"{name} is exactly the character of the attached {name} sheet: {look2}.")
    if len(refs) > 4:
        warn.append(f"{len(refs) - 1} cast sheets named: at most 3 attach; keep the shot to 3 named characters")
    if last_loc:
        lines.append(f"The place (unless the shot says otherwise), {last_loc}: {locs[last_loc]}")
    frame = ("Tall vertical 9:16 portrait picture." if m else "Wide horizontal 16:9 landscape picture.")
    text = style + "\n\n" + "\n".join(lines) + f"\n\nSHOT: {pic}\n\n{frame}"
    print(json.dumps({"shot": n, "file_ids": refs[:4], "prompt": text, "warnings": warn,
                      **({"placement": "instagram_story"} if m else {})}, indent=1, ensure_ascii=False))


def vplan() -> None:
    """⟨2026-12-05⟩ The vertical cuts' pictures into the ledger: `vNNN` for every shot of every cut's range and
    `cover_<cut>` for each cut (direction.json `cuts`: from/to, cover_picture, cover_title, cover_hook); once, and
    again after the cuts' ranges change (only the missing ones are added; a shot no cut uses any more is dropped
    while never asked)."""
    d = load()
    cuts = cuts_of()
    names = sorted(str(c.get("name")) for c in cuts)
    if names != ["promo1", "promo2", "promo3", "reel"]:
        sys.exit(f"direction.json `cuts` must hold reel, promo1, promo2, promo3 (has {names})")
    bad = []
    for c in cuts:
        for k in ("cover_picture", "cover_title", "cover_hook"):
            if not str(c.get(k) or "").strip():
                bad.append(f"{c['name']}: no `{k}`")
        words = len(str(c.get("cover_title") or "").split())
        if c.get("cover_title") and not 2 <= words <= 4:
            bad.append(f"{c['name']}: cover_title is {words} words (2-4, a title that means something on its own)")
        if len(str(c.get("cover_hook") or "")) > 48:
            bad.append(f"{c['name']}: cover_hook is over 48 characters (one line on the red bar)")
    if bad:
        sys.exit("vplan: " + "; ".join(bad))
    want: list[str] = []
    for c in cuts:
        a, z = int(c["from"]), int(c["to"])
        want += [f"v{i:03d}" for i in range(a, z + 1) if f"{i:03d}" in d["shots"]]
    want = sorted(set(want)) + [f"cover_{c['name']}" for c in sorted(cuts, key=lambda c: c["name"])]
    added = [k for k in want if k not in d["shots"]]
    for k in added:
        d["shots"][k] = {"state": "todo", "tries": 0, "why": ""}
    dropped = [k for k, s in list(d["shots"].items()) if CUT_KEY.match(k) and k not in want and s["state"] == "todo"]
    for k in dropped:
        del d["shots"][k]
    save(d)
    nv = sum(1 for k in want if k.startswith("v"))
    print(f"the vertical cuts: {nv} portrait redraws + {len(cuts)} covers in the ledger ({len(added)} new"
          + (f", {len(dropped)} dropped" if dropped else "") + "): `pics.py next` names them after the film's shots;"
          " ask each with placement instagram_story (9:16), its prompt from `pics.py prompt vNNN` / `cover_<cut>`, "
          "save as pics/vNNN.png / pics/cover_<cut>.png, LOOK, done or redo")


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
    # ⟨2026-12-03⟩ every PICTURE line names its place (a LOCATIONS name in CAPITALS): a carried place put a first long's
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
            print(f"SHEET {name}: the sheet still holds a prop ({held[hk]}): remake it before any picture (sheet guide)")
    ids = cast_ids()
    for name in cast:
        key = next((k for k in ids if k == name or k in name or name in k), None)
        gap = registered(key, ids[key]) if key else None
        if gap:  # (not counted: `pics.py prompt` stops at it for a ledger with a publish day)
            print(f"CHARACTER {name}: not in SERIES/characters/ ({gap}): `pics.py cast` before its pictures")
    print("lint clean" if not bad else f"{bad} to fix in script.md")


def main() -> None:
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    cmd = a[0]
    if cmd == "plan":
        plan(a[2] if len(a) >= 3 and a[1] == "--day" else None)
    elif cmd == "cast":
        cast_cmd(a[1:])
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
    elif cmd == "qc":
        sys.exit(qc_cmd(a[1:]))
    elif cmd == "lint":
        lint()
    elif cmd == "vplan":
        vplan()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

"""Read-only source catalogue for the series. Only the two gallery files are mutable.

An entry is a pointer, never an authorization. For a new attachment we replay
the director lock, web receipt and approval from disk, including withdrawals.
No photos, rejected takes, or arbitrary paths from the catalogue enter a brief.
"""
from collections import Counter
from functools import lru_cache
import hashlib
from html import escape
import json
from pathlib import Path
import re
import tempfile

import daily
import director
import shot_focus
import shot_layout


VERSION = "reference-bank-v1"
ILLUSTRATIONS = {director.sheet(name): digest for name, digest in {
    **shot_focus.FACES,
    "BORIS": "d98b9c1141608e98427699de7c39abe1f15049fcafb922baa66e32b3b066b9b7",
    "FELIX": "1dad77600aaed5c2f71bd4c8a1a6aa6ce800093c0ff486b7d5ec82f72b18085a",
    "KNOX": "7eff25b9967e8e10bef744c35d327f68471cb118f8dd29cd6159b0147d9eb2ea",
    "RYAN": "b19788285759c27e2ccc0a44f7038db0d83bf477212539fe70fb9304e8a83ee4",
    "SAM": "84f3792017f8785013ad868e4162f254130ba87cc44a4404d52b2e256d4db85b",
}.items()}
ILLUSTRATIONS["ZERO/MAIN-zero-avatar.png"] = "7b8e9403c8fc2e515cbffda935112612ddfcd52e710ee9fdedbf7e5cee1f3ac4"
ERRORS = (daily.Waiting, OSError, ValueError, TypeError, KeyError, AttributeError,
          StopIteration, IndexError, RecursionError, RuntimeError)
EPISODE = re.compile(r"ep([0-9]{2,})-long\Z")
AVOID = re.compile(r"\b(insert|macro|close[\s-]?up|close|detail|reverse|overhead|tight|"
                   r"portrait|reflection|mirror|flashback|intercut|crop|POV|silhouette|OTS|"
                   r"over.the.shoulder|split|montage|through)\b", re.I)
WIDE = re.compile(r"\b(wide|establishing|master)\b", re.I)
# Descriptive tags come from the locked board, not a second visual judgement.
OBJECTS = re.compile(r"\b(USB|drive|ring|band|glasses|spectacles|phone|receiver|lamp|desk|"
                     r"folder|file|envelope|paper|laptop|clock|watch|dial|key|keys|lock|"
                     r"mug|cup|glass|plate|bread|book|chair|counter|table|blinds|window|"
                     r"door|handle|hinge|bench|car|sedan|van|tower|sign|fence|ticket|"
                     r"pocket|bag|cuff|tie|screen|pen|drawer|wheel|washer|dryer|coin)s?\b", re.I)
EXPRESSION = re.compile(r"\b(smile\w*|frown\w*|grim\w*|fear\w*|anger|angry|shock\w*|"
                        r"worr\w*|tense|tension|calm|neutral|stoic|anxious|relief|"
                        r"silent|stare\w*|glance\w*|blink\w*|squint\w*|gaze|jaw|brows?|"
                        r"hesitat\w*|tired|weary|unsmiling|tear\w*|laugh\w*|surpris\w*)\b", re.I)
TIME = re.compile(r"\b(dawn|morning|noon|afternoon|sunset|evening|twilight|dusk|"
                  r"night|midnight|sunrise|daylight|day [0-9]+|[0-9]+ ?[ap]\.m)\b", re.I)


def _require(test):
    if not test:
        raise ValueError("Invalid reference evidence")


def _root(ep):
    _require(ep.parent.name == "episodes" and EPISODE.fullmatch(ep.name)
             and ep.resolve(strict=True) == ep and ep.is_dir())
    return ep.parent.parent


def _file(path):
    _require(path.resolve(strict=True) == path and path.is_file())
    return path


@lru_cache(maxsize=8192)
def _digest(path, version):
    return daily.sha(path)


def _sha(path):
    s = _file(path).stat()
    return _digest(path, (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns))


def _cast(root, ref):
    expected = ILLUSTRATIONS[ref]
    path = root/"characters"/ref
    _require(_sha(path) == expected)
    return dict(kind="style" if "MAIN-" in ref else "cast", actor=ref.split("/")[0],
                path=str(path.relative_to(root)), sha256=expected)


def _tags(pattern, text):
    return sorted({tag.lower() for tag in pattern.findall(text)})


def _metadata(board, panel):
    still = panel["still"]
    light = shot_layout.lighting(board, panel)
    setting = director.sets.setting(board, panel)
    cast = sorted(set(panel["visible"] + panel["detail"]))
    return dict(scene=board["scene"], location=director.sets.resolve(board, panel),
                setting=setting, light=light, time=_tags(TIME, setting+" "+light),
                visible=sorted(panel["visible"]), portrait=sorted(panel["portrait"]),
                detail=sorted(panel["detail"]), keyframe=panel["keyframe"],
                wardrobe={a: shot_layout.wardrobe(board, panel, a) for a in cast},
                objects=_tags(OBJECTS, still), expressions=_tags(EXPRESSION, still),
                establishing=bool(WIDE.search(still) and not AVOID.search(still)))


def _review(ep, name, review, row):
    prior = daily.read(_file(review))
    proof = ep/"production/director/reassessments"/(name+"-"+review.name)
    if "reassessment" not in row:
        # An incomplete or disputed reassessment is unsuitable as a reference.
        _require(prior == row and not proof.exists() and not proof.is_symlink()
                 and not proof.with_suffix(".png").exists())
        return
    change = row["reassessment"]
    _require(change["file"] == str(proof.relative_to(ep)) and change["prior"] == str(review.relative_to(ep))
             and change["sha256"] == _sha(proof) and change["original_sha256"] == _sha(review)
             and prior["sha256"] == row["sha256"] and prior["ok"] is False)
    proof_data = daily.read(proof)
    ev, decision = proof_data["evidence"], proof_data["decision"]
    _require(ev["shot"] == name and ev["candidate"] == row["sha256"] and ev["review_hash"] == _sha(review)
             and ev["direction"] == row["direction"] and ev["brief"] == row["brief"]
             and decision["ok"] is True and decision["checks"] == row["checks"]
             and all(row.get(k) == v for k, v in decision.items()))


def _still(ep, name):
    """Derive every path from a recognized ID. Never follow a receipt's filename."""
    _require(daily.SAFE_SHOT.fullmatch(name))
    root = _root(ep)
    ledger = ep/"production/images"
    pic = ep/"pics"/(name+".png")
    row = daily.read(_file(ledger/(name+".json")))
    _require(daily.approved_chat(row) and not row.get("subtitle_intrusion")
             and _sha(pic) == row["sha256"] and re.fullmatch("[0-9a-f]{64}", row["brief"])
             and row["attempt"] in (1, 2, 3))
    stem = row["brief"][:12]+"-"+str(row["attempt"])
    candidate = ledger/name/(stem+".png")
    receipt = daily.read(_file(candidate.with_suffix(".json")))
    _require(_sha(candidate) == row["sha256"] and receipt["recipe"] == row["recipe"]
             and receipt["model"] == row["model"] and all(row.get(k) == v for k, v in receipt.items()))
    result = dict(kind="still", episode=int(EPISODE.fullmatch(ep.name)[1]), shot=name,
                  path=str(pic.relative_to(root)), sha256=row["sha256"], eligible=False)
    if not row.get("direction"):
        # Early six-check web approvals are display-only, without invented scene data.
        _require(not director.locked(ep, name).exists() and not row.get("layout_policy"))
        return result
    _review(ep, name, ledger/"reviews"/name/(stem+".json"), row)
    lock = director.locked(ep, name)
    _require(_sha(lock) == row["direction"])
    data = daily.read(lock)
    shot = data["shot"]
    board_path = director.location(ep, shot["scene"])
    _require(data["board"] == _sha(board_path) and shot["id"] == name and shot["directed"] is True)
    board = daily.read(board_path)
    panel, = (p for p in board["panels"] if p["id"] == name)
    brief = ep/"production/director/briefs"/(name+".txt")
    _require(board["episode"] == result["episode"] and board["scene"] == shot["scene"]
             and panel["references"] == shot["references"] and shot["anchors"] == row["anchors"]
             and shot["prompt"] == str(brief.relative_to(ep))
             and data["canonical"] and _file(brief).read_text(encoding="utf-8").startswith(data["canonical"].rstrip()))
    inputs = [_sha(brief)] + [_cast(root, ref)["sha256"] for ref in shot["references"]]
    for anchor, digest in shot["anchors"].items():
        _require(daily.SAFE_SHOT.fullmatch(anchor) and int(anchor[1:]) < int(name[1:]))
        parent = daily.read(_file(ledger/(anchor+".json")))
        _require(daily.approved_chat(parent) and parent["sha256"] == digest
                 and not parent.get("subtitle_intrusion") and _sha(ep/"pics"/(anchor+".png")) == digest)
        inputs.append(digest)
    _require(hashlib.sha256("".join(inputs).encode()).hexdigest() == row["brief"])
    if "layout_policy" in row or "request_sha256" in row:
        if row.get("selected_file_index") == 2:
            _require(re.fullmatch(row["brief"][:12]+r"-[123]\.json", row["source_receipt"]))
            stem = row["source_receipt"][:-5]
        request = ledger/name/(stem+".txt")
        _require(_sha(request) == row["request_sha256"])
        daily.verify_focus_chain(request, row)
    meta = _metadata(board, panel)
    _require(not data.get("location") or data["location"] == meta["location"])
    eligible = bool(meta["location"] and meta["time"] and meta["establishing"]
                    and meta["keyframe"] and not meta["portrait"] and not meta["detail"]
                    and row.get("request_sha256") and row.get("subtitle_evidence") == "bottom-sixth-v1")
    result.update(meta, board_sha256=data["board"], eligible=eligible)
    return result


def _scan(ep):
    root = _root(ep)
    items, excluded = [], Counter()
    for ref in sorted(ILLUSTRATIONS):
        try:
            items.append(_cast(root, ref))
        except ERRORS:
            excluded["cast_missing_or_changed"] += 1
    for folder in sorted(ep.parent.iterdir()):
        if not EPISODE.fullmatch(folder.name) or folder.is_symlink() or not folder.is_dir():
            continue
        pics = folder/"pics"
        if not pics.is_dir() or pics.is_symlink():
            continue
        for path in sorted(pics.glob("L*.png")):
            if not daily.SAFE_SHOT.fullmatch(path.stem):
                continue
            if not (folder/"production/images"/(path.stem+".json")).is_file():
                excluded["no_web_approval"] += 1
                continue
            try:
                items.append(_still(folder, path.stem))
            except ERRORS:
                excluded["unverified"] += 1
    counts = Counter(item["kind"] for item in items)
    counts["eligible"] = sum(bool(i.get("eligible")) for i in items)
    return dict(version=VERSION, counts=dict(counts), excluded=dict(excluded), items=items)


def _html(bank):
    cards = []
    for item in bank["items"]:
        title = item.get("actor") or f'EP{item["episode"]:02d} · {item["shot"]} · {item.get("location", "")}'
        href = escape("../"+item["path"])
        tags = " · ".join(item.get("time", [])+item.get("objects", [])+item.get("expressions", []))
        looks = " ".join(f"{a} {v}" for a, v in item.get("wardrobe", {}).items())
        status = {"cast": "مدل شخصیت", "style": "سبک طراحی"}.get(item["kind"],
                    "نمای معرف تطبیق‌پذیر" if item.get("eligible") else "فقط برای بازبینی")
        cards.append(f'<article><a href="{href}"><img loading="lazy" src="{href}" alt="{escape(title)}"></a>'
                     f'<small>{status}</small><h2>{escape(title)}</h2><p>{escape(tags)}</p>'
                     f'<p>{escape(looks)}</p><p>{escape(item.get("light",""))}</p></article>')
    return """<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Don't Call Zero · مرجع تصویری</title>
<style>body{background:#121718;color:#f8eed9;margin:4%;font:16px/1.6 sans-serif}
main{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(320px,100%),1fr));gap:20px}
article{background:#212728;padding:14px;border-radius:12px;direction:ltr}
h2,small{color:#efb76f}img{width:100%;height:230px;object-fit:contain;background:#15191a}
input{padding:10px;width:min(90%,420px);margin:0 0 25px}p{font-size:14px}</style>
<h1>مرجع تصویری سریال · Don't Call Zero</h1>
<p>برچسب‌ها از استوری‌برد هستند. برای دیدن فایل اصلی روی تصویر بزنید.</p>
<input type="search" aria-label="جستجو" placeholder="ZERO، home-kitchen، L041 …">
<main>"""+"\n".join(cards)+"""</main>
<script>document.querySelector("input").oninput=function(){
const q=this.value.toLowerCase().trim().split(/\\s+/);
for(const el of document.querySelectorAll("article"))
el.hidden=!q.every(term=>el.textContent.toLowerCase().includes(term))}</script></html>
"""


def refresh(ep):
    root = _root(ep)
    dest = root/"storyboards"
    dest.mkdir(exist_ok=True)
    _require(dest.resolve(strict=True) == dest)
    bank = _scan(ep)
    for ext, text in ((".json", json.dumps(bank, ensure_ascii=False, indent=2)+"\n"), (".html", _html(bank))):
        target = dest/(VERSION+ext)
        _require(not target.is_symlink())
        if target.is_file() and target.read_text(encoding="utf-8") == text:
            continue
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=dest, delete=False) as out:
            out.write(text)
        Path(out.name).replace(target)
    return bank


ROLE = "Set geometry and light only. Follow the new action, framing and prop state."
STYLE = "Use the illustration for ink and palette alone. Leave the frame unpopulated."
IDENTITY = "Use cast sheets for identity and ink only. This beat controls wardrobe, expression and crop."
MATCH = "Use the matched frame only for shared continuity. Follow the current pose, crop and prop state."


def _extra(root, source):
    return dict(path=str(root/source["path"]), sha256=source["sha256"], role=ROLE)


def verify_extra(ep, item):
    """Replay only the selected source. Do not select a newer, different one."""
    try:
        path = Path(item["path"])
        if path.parent != ep/"pics" or path.suffix != ".png":
            return False
        source = _still(ep, path.stem)
        return bool(source["eligible"] and item == _extra(_root(ep), source))
    except ERRORS:
        return False


def select(ep, board, panel, refs):
    """Choose one earlier establishing shot, or keep the director's references alone.

    The gallery is series-wide. Automated transfer is deliberately shot-local:
    even a recurring set can change between scenes. Use the reviewed board and
    freshly verified sources if the index has not caught up with a new approval.
    """
    out = dict(cue="", additional=[], sources=[])
    try:
        root = _root(ep)
        cast = [_cast(root, ref) for ref in panel["references"]]
        paths = [root/i["path"] for i in cast]
        if not paths or paths != list(refs[:len(paths)]) or panel not in board["panels"]:
            return out
        out["sources"] = [i["path"] for i in cast]
        out["cue"] = STYLE if not (panel["visible"] or panel["portrait"] or panel["detail"]) else IDENTITY
        if len(refs) > len(paths):
            # A director-selected anchor is final, even for an intentional reverse.
            out["cue"] = MATCH
            for path in refs[len(paths):]:
                if path.parent == ep/"pics" and daily.SAFE_SHOT.fullmatch(path.stem):
                    out["sources"].append(str(path.relative_to(root)))
            return out
        if (len(refs) >= 10 or panel["portrait"] or panel["detail"] or panel["match"]
                or not daily.SAFE_SHOT.fullmatch(panel["id"]) or AVOID.search(panel["still"])
                or not WIDE.search(panel["still"]) or board["episode"] != int(EPISODE.fullmatch(ep.name)[1])):
            return out
        current = _metadata(board, panel)
        if not (current["location"] and current["time"] and current["objects"]):
            return out
        board_path = _file(director.location(ep, board["scene"]))
        if daily.read(board_path) != board:
            return out
        keys = ("scene", "location", "visible", "wardrobe", "setting", "time", "light", "objects")
        pos = board["panels"].index(panel)
        for previous in reversed(board["panels"][:pos]):
            name = previous["id"]
            if (not previous["keyframe"] or not WIDE.search(previous["still"])
                    or not daily.SAFE_SHOT.fullmatch(name) or int(name[1:]) >= int(panel["id"][1:])):
                continue
            try:
                source = _still(ep, name)
            except ERRORS:
                continue
            if (source["eligible"] and source["board_sha256"] == _sha(board_path)
                    and all(source[k] == current[k] for k in keys)):
                out["additional"] = [_extra(root, source)]
                out["sources"].append(source["path"])
                out["cue"] += " Last image: "+ROLE
                break
    except ERRORS:
        pass
    return out

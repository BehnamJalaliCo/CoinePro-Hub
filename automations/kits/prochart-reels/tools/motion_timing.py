#!/usr/bin/env python3
"""Speech-led edit decisions for the existing workshop engines. Times in seconds.
The planner suggests compositions, the renderer checks its actual cuts, not captions.
Run from a reel root or a single wide chapter. No network or media writes.
"""
import argparse
import hashlib
import json
import math
import statistics
import sys
from pathlib import Path

PLAN = Path("direction/motion-plan.json")
REVEALS = Path("direction/reveals.json")
REPORT = Path("qc/motion-timing.json")
TARGET = {"dotcoin": 5.0, "bitmart": 5.2, "zarib": 4.7, "prochart": 5.2,
          "bjtech": 4.8, "wide": 5.8, "fx": 4.6, "coinetrade": 4.6}


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1, allow_nan=False) + "\n", encoding="utf-8")


def sha(path):
    with open(path, "rb") as f:
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1024 * 512), b""):
            h.update(block)
    return h.hexdigest()


def number(v):
    x = float(v)
    if not math.isfinite(x):
        raise ValueError("nonfinite time")
    return x


def normalize(data):
    if isinstance(data, list):
        data = {"words": data}
    uncertain = set(data.get("uncertain", []))
    rows = ((ln.get("n", k), w) for k, ln in enumerate(data.get("lines") or [data])
            for w in ln["words"])
    out = []
    for i, (n, w) in enumerate(rows):
        s, e = number(w["s"]), number(w["e"])
        if s < 0 or e <= s or (i and s < out[-1]["s"] - 0.001):
            raise ValueError(f"recheck word {i} on final voice")
        out.append(dict(wi=i, w=w["w"], line=w.get("line", n), s=s, e=e, ok=i not in uncertain))
    if not out:
        raise ValueError("no aligned words")
    return out


def plan_cuts(words, target):
    # Optimize the whole timeline so an attractive local cut cannot orphan a short ending.
    choices = [(0.0, 0, "open", 0)]
    for i, w in enumerate(words[1:], 1):
        prev = words[i - 1]
        if not w["ok"] or not prev["ok"] or w["s"] < prev["e"] - .04:
            continue
        gap = w["s"] - prev["e"]
        if w["line"] != prev["line"] or prev["w"].rstrip("»").endswith((".", "!", "؟", "?", "…")):
            reason, cost = "sentence", 0
        elif gap >= .22:
            reason, cost = "breath", .85
        elif prev["w"].endswith(("،", "؛", ":", ",")):
            reason, cost = "phrase", 2.45
        elif w["w"] in ("اما", "ولی", "حالا", "بعد", "چون", "وقتی", "اگر", "اگه", "پس", "یعنی"):
            reason, cost = "turn", 2.55
        else:
            continue  # no mechanical cut in a continuous clause
        at = round(w["s"] - min(.09, max(0, gap / 2)), 3)
        choices.append((at, i, reason, cost))
    choices.append((max(w["e"] for w in words), len(words), "end", 0))
    score = [0.] + [math.inf] * (len(choices) - 1)
    back = [0] * len(choices)
    for j, (end, _, _, cost) in enumerate(choices):
        for i in range(j):
            d = end - choices[i][0]
            if d < 2.8 and not (i == 0 and j == len(choices) - 1):
                continue
            v = score[i] + ((d - target) / 1.8)**2 + cost
            if v < score[j]:
                score[j], back[j] = v, i
    cuts = []
    j = len(choices) - 1
    while j:
        i = back[j]
        at, wi, reason, _ = choices[i]
        end, last = choices[j][:2]
        cuts.append(dict(start=at, end=end, wi=wi, reason=reason,
                         text=" ".join(w["w"] for w in words[wi:last])))
        j = i
    return cuts[::-1]


def plan(profile, source, voice):
    data = read(source)
    master = sha(voice)
    if profile not in ("fx", "coinetrade") and (not isinstance(data, dict) or data.get("voice_sha256") != master):
        raise ValueError("word times do not identify this master. Run asr_words and word_times --require-final again")
    words = normalize(data)
    cuts = plan_cuts(words, TARGET[profile])
    save(PLAN, dict(version=1, profile=profile, voice=voice, source=source,
                    voice_sha256=master, words_sha256=sha(source), suggested=cuts, words=words))
    print(f"{len(cuts)} suggested shots for {len(words)} words. Review meaning, then write {REVEALS}.")


def timeline(obj):
    if isinstance(obj, list):
        rows, end = obj, None
    else:
        end = obj.get("video_end", obj.get("end"))
        rows = obj.get("shots") or obj.get("cuts")
        if not rows and obj.get("beats"):
            rows = []
            for beat in obj["beats"]:
                if not rows or rows[-1]["shot"] != beat["shot"]:
                    rows.append({"shot": beat["shot"], "start": beat["start"]})
    if not rows:
        raise ValueError("export actual shot starts and end from the renderer")
    rows = [r if isinstance(r, dict) else {"start": r} for r in rows]
    starts = [number(r.get("start", r.get("a", r.get("at")))) for r in rows]
    end = number(end if end is not None else rows[-1].get("end", rows[-1].get("b")))
    if abs(starts[0]) > .05:
        raise ValueError("include the opening shot at 0")
    for row, start, stop in zip(rows, starts, starts[1:] + [end]):
        if stop <= start or abs(number(row.get("b", row.get("end", stop))) - stop) > .10:
            raise ValueError(f"check gap/overlap at {start:.2f} in real shot list")
    return starts, end


def check(p, obj, cues):
    words = p["words"]
    starts, end = timeline(obj)
    stop = max(w["e"] for w in words)
    errors, warnings = [], []
    gaps = [round(b-a, 3) for a, b in zip(starts, starts[1:] + [end])]
    for i, (a, d) in enumerate(zip(starts, gaps)):
        if d < 2.49 and (i != len(gaps) - 1 or a < stop - .12):
            errors.append(f"{a:.2f}s: {d:.2f}s shot. Merge it and keep its gesture on the word")
        if d > 7.5:
            warnings.append(f"{a:.2f}s: check progression inside the held frame")
        if i and a < stop - .12:
            if any(w["s"] + .12 < a < w["e"] - .12 and w["ok"] for w in words):
                errors.append(f"{a:.2f}s: cut inside a word. Move to a phrase boundary")
            elif not any(w["ok"] and -.15 <= w["s"] - a <= .30 for w in words):
                warnings.append(f"{a:.2f}s: check pause and next spoken anchor")
    if len(gaps) >= 3 and statistics.median(gaps) < (3.8 if p["profile"] == "wide" else 3.35):
        errors.append("too many short shots. Combine related phrases in one composition")
    if end < stop - .08:
        errors.append("final speech is clipped")
    if end > stop + 4.0:
        errors.append(f"{end-stop:.2f}s beyond last word. Check ASR, shorten tail or write enough narration")
    if not isinstance(cues, dict) or not cues:
        errors.append("map key reveals to heard words in direction/reveals.json")
    else:
        for name, cue in cues.items():
            wi = cue["wi"]
            if type(wi) is not int or not 0 <= wi < len(words) or not words[wi]["ok"]:
                errors.append(f"{name}: use a verified word index")
                continue
            s = words[wi]["s"]
            at = number(cue.get("at", s))
            if at < 0 or at > end or abs(at - s) > .18:
                errors.append(f"{name}: reveal at {s:.2f}s with its spoken word")
            until = number(cue.get("until", next((x for x in starts if x > at + 1e-6), end)))
            kind = cue.get("kind", "fact")
            if kind not in ("accent", "fact"):
                errors.append(f"{name}: expected fact or accent")
            hold = .35 if kind == "accent" else 1.4
            if until > end + .05 or until - at < hold - 1e-6:
                errors.append(f"{name}: allow {hold}s visibility or carry the element into the next shot")
        if not any(cue.get("kind", "fact") == "fact" for cue in cues.values()):
            errors.append("include actual key reveals, not just accents")
    return dict(ok=not errors, shots=len(starts), starts=starts, end=end, median_s=round(statistics.median(gaps), 3),
                voice_end=stop, errors=errors, review=warnings)


def verify(obj):
    p = read(PLAN)
    if sha(p["voice"]) != p["voice_sha256"] or sha(p["source"]) != p["words_sha256"]:
        raise ValueError("new master/alignment. Replan before rendering")
    if p["words"] != normalize(read(p["source"])):
        raise ValueError("word map changed. Replan")
    cues = read(REVEALS)
    report = check(p, obj, cues)
    report.update(plan_sha256=sha(PLAN), reveals_sha256=sha(REVEALS))
    save(REPORT, report)
    print(f'{report["shots"]} shots, median {report["median_s"]:.2f}s. See {REPORT}')
    for msg in report["errors"] + report["review"]:
        print(msg)
    if not report["ok"]:
        raise SystemExit(1)


class RenderGate:
    """Called by each studio renderer. Only new speech-led jobs use the gate."""
    def __init__(self, root, segments):
        self.root = Path(root).resolve()
        self.segments = Path(segments).resolve()
        self.plan = read(self.root / PLAN)
        self.stamp = self.segments / "speech-v1.json"

    def cues(self):
        import re
        events = {}
        for key, cue in read(self.root / REVEALS).items():
            if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]{0,62}", key):
                raise SystemExit("use a short Latin identifier for each reveal")
            wi = cue["wi"]
            if type(wi) is not int or not 0 <= wi < len(self.plan["words"]):
                raise SystemExit(f"{key}: check its word index")
            events[key] = number(cue.get("at", self.plan["words"][wi]["s"]))
        return events

    def inputs(self):
        p = self.plan
        if sha(self.root / p["source"]) != p["words_sha256"] or sha(self.root / p["voice"]) != p["voice_sha256"]:
            raise SystemExit("voice/alignment changed. Replan before rendering")
        return {"plan": sha(self.root / PLAN), "cues": sha(self.root / REVEALS)}

    def preflight(self, timeline_data, page, fps, chunks):
        import subprocess
        subprocess.run([sys.executable, "-I", __file__, "check", "-"], cwd=self.root, check=True,
                       input=json.dumps(timeline_data), text=True)
        signature = dict(self.inputs(), page=sha(page), fps=fps, chunks=chunks)
        if any(self.segments.glob("*.done")) and (not self.stamp.exists() or read(self.stamp) != signature):
            raise SystemExit("edit changed. Archive the segment folder outside out/ and render fresh segments")
        save(self.stamp, signature)

    def sync(self, out, page):
        import subprocess
        stamp = read(self.stamp)
        render = read(self.segments / "plan.json")
        current = dict(self.inputs(), page=sha(page), fps=render["fps"], chunks=len(render["chunks"]))
        if current != stamp:
            raise SystemExit("edit changed since preflight. Re-render the new edit")
        tool = Path(__file__).resolve()
        subprocess.run([str(tool.parents[1] / "asr/venv/bin/python"), "-I",
                        str(tool.with_name("motion_sync.py")), self.plan["voice"],
                        str(Path(out).resolve()), "qc/motion-sync.json"], cwd=self.root, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    a = sub.add_parser("plan")
    a.add_argument("profile", choices=TARGET)
    a.add_argument("words", nargs="?", default="direction/word_times.json")
    a.add_argument("voice", nargs="?", default="qc/voice_final.wav")
    sub.add_parser("check").add_argument("edit", help="real timeline JSON or - for stdin")
    args = parser.parse_args()
    if args.action == "plan":
        plan(args.profile, args.words, args.voice)
    else:
        verify(json.load(sys.stdin) if args.edit == "-" else read(args.edit))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, IndexError, KeyError, TypeError) as err:
        raise SystemExit(f"motion timing: {err}")

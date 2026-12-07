#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build reusable episode.json from voice/items.json + build/asr_raw.json."""
import json
import re
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent

WORD_ALIASES = {
    "two": ["2"],
    "five": ["5", "$5"],
    "ten": ["10", "$10"],
    "thirteen": ["13", ".13"],
    "twenty-three": ["23", ".23"],
    "twenty": ["20"],
    "three": ["3"],
    "thousand": ["000", ",000"],
    "dollars": ["$10", "dollars"],
    "bucks": ["$5", "bucks"],
    "mister": ["mr", "mr."],
    "a.m.": ["am", "a", ".m."],
    "part": ["part"],
}


def norm_tok(t: str) -> str:
    return re.sub(r"[^a-z0-9']", "", t.lower())


def expand_script_tokens(words: list[str]) -> list[tuple[int, str]]:
    """Map each original script word index to comparable normalized keys."""
    out = []
    for idx, w in enumerate(words):
        nw = norm_tok(w)
        if nw == "am" and "a.m" in w.lower():
            out.append((idx, "a"))
            out.append((idx, "m"))
        elif w.lower().strip(".,!?") == "two" and idx + 1 < len(words) and "twenty-three" in words[idx + 1].lower():
            out.append((idx, "2"))
        elif "twenty-three" in w.lower():
            out.append((idx, "23"))
        elif nw == "five":
            out.append((idx, "5"))
        elif nw == "ten":
            out.append((idx, "10"))
        elif nw == "thirteen":
            out.append((idx, "13"))
        elif nw == "mister":
            out.append((idx, "mr"))
        elif nw == "thousand":
            out.append((idx, "000"))
        else:
            for part in re.split(r"[-]", nw):
                if part:
                    out.append((idx, part))
    return out


def align_words(script_text: str, asr_words: list[dict], dur: float) -> list[dict]:
    """Align exact script_text words onto ASR word timestamps (monotonic, never missing)."""
    raw_words = script_text.split()
    if not raw_words:
        return []
    if not asr_words:
        step = dur / len(raw_words)
        return [{"w": w, "s": round(i * step, 3), "e": round((i + 1) * step, 3)} for i, w in enumerate(raw_words)]

    # Build comparable token lists
    s_exp = expand_script_tokens(raw_words)
    s_keys = [k for _, k in s_exp]
    a_keys = [norm_tok(w["w"]) for w in asr_words]

    # Map each script word idx -> matched asr start/end times
    sm = SequenceMatcher(None, s_keys, a_keys, autojunk=False)
    word_spans: dict[int, list[tuple[float, float]]] = {}
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for off in range(i2 - i1):
                w_idx = s_exp[i1 + off][0]
                aw = asr_words[j1 + off]
                word_spans.setdefault(w_idx, []).append((aw["s"], aw["e"]))
        elif tag == "replace":
            # Distribute replaced span proportionally across script word indices
            span_s = asr_words[j1]["s"]
            span_e = asr_words[j2 - 1]["e"]
            w_indices = sorted({s_exp[k][0] for k in range(i1, i2)})
            for pos, w_idx in enumerate(w_indices):
                t0 = span_s + (span_e - span_s) * (pos / len(w_indices))
                t1 = span_s + (span_e - span_s) * ((pos + 1) / len(w_indices))
                word_spans.setdefault(w_idx, []).append((t0, t1))

    # Build initial start/end per script word, interpolating missing indices monotonically
    n = len(raw_words)
    starts = [None] * n
    ends = [None] * n
    for idx in range(n):
        if idx in word_spans:
            starts[idx] = min(p[0] for p in word_spans[idx])
            ends[idx] = max(p[1] for p in word_spans[idx])

    first_t = asr_words[0]["s"]
    last_t = asr_words[-1]["e"]
    # Fill gaps linearly between known anchors
    idx = 0
    while idx < n:
        if starts[idx] is not None:
            idx += 1
            continue
        j = idx
        while j < n and starts[j] is None:
            j += 1
        t0 = ends[idx - 1] if idx > 0 else first_t
        t1 = starts[j] if j < n else last_t
        cnt = j - idx
        for k in range(cnt):
            starts[idx + k] = t0 + (t1 - t0) * (k / cnt)
            ends[idx + k] = t0 + (t1 - t0) * ((k + 1) / cnt)
        idx = j

    # Ensure strictly monotonic & minimum 0.08s duration
    out = []
    prev_e = 0.0
    for i, w in enumerate(raw_words):
        s = max(prev_e, float(starts[i]))
        e = max(s + 0.08, float(ends[i]))
        e = min(e, dur)
        s = min(s, e - 0.04)
        out.append({"w": w, "s": round(s, 3), "e": round(e, 3)})
        prev_e = e
    return out


def chunk_words(words: list[dict], speaker: str, shot_end: float) -> list[dict]:
    """Group aligned words into punchy 1-3 word caption chunks."""
    chunks = []
    i = 0
    n = len(words)
    while i < n:
        # Take up to 3 words, breaking early on sentence/clause punctuation (. ! ? … ,) or natural 2-word balance
        rem = n - i
        if rem <= 3:
            take = rem
        elif rem == 4:
            take = 2
        else:
            take = 3
            # Check if word i or i+1 ends a sentence/pause
            for k in range(1, min(3, rem)):
                if words[i + k - 1]["w"][-1] in ".!?…" or (k == 2 and words[i + 1]["w"][-1] == ","):
                    take = k
                    break
            # Avoid leaving 1 orphan word unless it's punctuation-dramatic
            if rem - take == 1 and words[-1]["w"].strip(".,!?") not in ("H", "Hale", "Cash"):
                take = 2
        sub = words[i:i + take]
        i += take
        c_start = max(0.0, round(sub[0]["s"] - 0.06, 3))
        c_end = round(sub[-1]["e"] + 0.22, 3)
        chunks.append({
            "speaker": speaker,
            "start": c_start,
            "end": c_end,
            "words": sub,
        })
    for idx in range(len(chunks) - 1):
        chunks[idx]["end"] = min(chunks[idx]["end"], round(chunks[idx + 1]["start"] - 0.015, 3))
    if chunks:
        chunks[-1]["end"] = min(chunks[-1]["end"], round(shot_end - 0.05, 3))
    return chunks


def main():
    asr_data = json.load(open(ROOT / "build" / "asr_raw.json", encoding="utf-8"))
    by_name = {d["name"]: d for d in asr_data}

    # Exact gaps matching the brief timeline rules:
    # 0.0-1.0s phone RING on shot 01 before line 01
    # 0.15-0.35s between normal lines
    # 0.6s before 06 (caller's first words)
    # 2.2s Case File card after line 11
    # 1.2s of KNOCK before 13
    # 0.8s before 19
    # 2.5s hold after line 21
    gap_before = {
        1: 1.00,
        6: 0.60,
        12: 2.20,  # Case-file card after line 11 (2.2s)
        13: 1.20,  # 1.2s of KNOCK before 13
        19: 0.80,
    }

    # Per-shot creative direction (camera, fx, hud, comic words)
    shock_shots = {6, 9, 13, 17, 18}
    rain_rects = {
        1: [0, 0, 340, 740],
        2: [490, 0, 1080, 730],
        10: [0, 0, 750, 640],
        21: [90, 480, 820, 960],
    }
    hud_states = {
        5:  {"visible": True, "cash": 0,     "trust": 25, "heat": 0,  "clock": "2:13 AM"},
        6:  {"visible": True, "cash": 0,     "trust": 35, "heat": 0,  "clock": "2:13 AM"},
        7:  {"visible": True, "cash": 0,     "trust": 48, "heat": 0,  "clock": "2:13 AM"},
        8:  {"visible": True, "cash": 0,     "trust": 58, "heat": 18, "clock": "2:13 AM"},
        9:  {"visible": True, "cash": 10000, "trust": 74, "heat": 30, "clock": "2:13 AM", "cash_roll_from": 0},
        10: {"visible": True, "cash": 10000, "trust": 80, "heat": 42, "clock": "2:13 AM"},
        11: {"visible": True, "cash": 10000, "trust": 84, "heat": 52, "clock": "2:13 AM"},
        12: {"visible": True, "cash": 10000, "trust": 66, "heat": 62, "clock": "2:13 AM"},
        13: {"visible": True, "cash": 10000, "trust": 45, "heat": 74, "clock": "2:23 AM"},
        14: {"visible": True, "cash": 10000, "trust": 36, "heat": 80, "clock": "2:23 AM"},
        15: {"visible": True, "cash": 10000, "trust": 28, "heat": 86, "clock": "2:23 AM"},
        16: {"visible": True, "cash": 10000, "trust": 20, "heat": 90, "clock": "2:23 AM"},
        17: {"visible": True, "cash": 10000, "trust": 12, "heat": 94, "clock": "2:23 AM"},
        18: {"visible": True, "cash": 10000, "trust": 8,  "heat": 96, "clock": "2:23 AM"},
        19: {"visible": True, "cash": 10000, "trust": 8,  "heat": 96, "clock": "2:23 AM"},
        20: {"visible": True, "cash": 10000, "trust": 8,  "heat": 96, "clock": "2:23 AM"},
        21: {"visible": False, "cash": 10000, "trust": 8, "heat": 96, "clock": "2:23 AM"},
    }

    t_cur = 0.0
    shots = []
    all_chunks = []
    case_file_obj = None

    for sid in range(1, 22):
        # Match voice entry
        cand = [k for k in by_name if k.startswith(f"s{sid:02d}_")]
        assert len(cand) == 1, f"Missing voice item for shot {sid}"
        vname = cand[0]
        vinfo = by_name[vname]
        dur = float(vinfo["duration"])
        speaker = vinfo["speaker"]

        gap = gap_before.get(sid, 0.20)
        voice_start = round(t_cur + gap, 3)
        voice_end = round(voice_start + dur, 3)

        # Shot cut timing:
        # Shot 01 starts at 0.00 (1.0s cold open ring before line 01).
        # Shot 13 starts at t_cur (so the 1.2s KNOCK plays over shot 13 before "Two twenty-three.").
        # All other shots cut right on line start (or when prev shot ends).
        if sid == 1:
            shot_start = 0.0
        elif sid == 13:
            shot_start = round(t_cur, 3)
        else:
            shot_start = voice_start

        if shots:
            if sid == 12:
                # Hold shot 11 through the 2.2s case-file card!
                case_file_obj = {
                    "start": round(shots[-1]["voice_end"], 3),
                    "end": round(shots[-1]["voice_end"] + 2.20, 3),
                    "header": "CASE FILE · THE HOOK",
                    "body": "A stranger pays you a little first… so you'll trust him with a lot.",
                }
                shots[-1]["end"] = round(shot_start, 3)
            else:
                shots[-1]["end"] = round(shot_start, 3)

        # Align words in local voice coords, then shift by voice_start
        local_words = align_words(vinfo["script_text"], vinfo["asr_words"], dur)
        abs_words = [
            {
                "w": w["w"],
                "s": round(w["s"] + voice_start, 3),
                "e": round(w["e"] + voice_start, 3),
            }
            for w in local_words
        ]

        # Camera direction (never frozen, max total scale <= 1.40x native)
        if sid in shock_shots:
            punch_at = round(voice_start, 3)
            if sid == 9:
                for w in abs_words:
                    if w["w"].lower().startswith("ten"):
                        punch_at = w["s"]
                        break
            elif sid == 17:
                for w in abs_words:
                    if w["w"].lower().strip(".,!?") == "don't":
                        punch_at = w["s"]
                        break
            elif sid == 18:
                for w in abs_words:
                    if "hale" in w["w"].lower():
                        punch_at = w["s"]
                        break
            cam = {
                "mode": "punch_drift",
                "zoom_from": 1.02,
                "zoom_to": 1.05,
                "pan_x": 10 if sid % 2 == 0 else -10,
                "pan_y": -8,
                "punch_at": punch_at,
                "punch_zoom": 1.12,
                "shakes": [],
            }
        else:
            push = (sid % 2 == 1)
            cam = {
                "mode": "push_in" if push else "pull_out",
                "zoom_from": 1.02 if push else 1.07,
                "zoom_to": 1.07 if push else 1.02,
                "pan_x": 14 if (sid % 3 == 0) else (-14 if sid % 3 == 1 else 6),
                "pan_y": -10 if push else 10,
                "punch_at": None,
                "punch_zoom": None,
                "shakes": [],
            }

        # Micro-shakes on RING / KNOCK / BZZT
        if sid == 1:
            cam["shakes"] = [
                {"at": 0.08, "dur": 0.14, "amp": 10},
                {"at": 0.50, "dur": 0.14, "amp": 10},
            ]
        elif sid == 2:
            cam["shakes"] = [
                {"at": round(shot_start + 0.04, 3), "dur": 0.14, "amp": 14},
                {"at": round(shot_start + 0.44, 3), "dur": 0.14, "amp": 12},
            ]
        elif sid == 13:
            cam["shakes"] = [
                {"at": round(shot_start + 0.08, 3), "dur": 0.14, "amp": 18},
                {"at": round(shot_start + 0.44, 3), "dur": 0.14, "amp": 18},
            ]
        elif sid == 16:
            bz_t = round(voice_start + 0.45, 3)
            for w in abs_words:
                if "buzz" in w["w"].lower():
                    bz_t = w["s"]
                    break
            cam["shakes"] = [
                {"at": bz_t, "dur": 0.14, "amp": 13},
                {"at": round(bz_t + 0.32, 3), "dur": 0.14, "amp": 13},
            ]

        # Living FX layers
        fx = {
            "rain": sid in (1, 2, 10, 21),
            "rain_rect": rain_rects.get(sid),
            "neon_flicker": sid in (1, 12),
            "dust_motes": sid in (3, 8),
            "phone_jitter": sid in (2, 16),
            "lamp_flicker": sid == 15,
            "flashback": sid == 3,
            "vignette": 0.48 if (13 <= sid <= 18) else 0.34,
            "grain": 0.025,
        }

        # Comic sound words
        comic_words = []
        if sid == 2:
            comic_words.append({
                "text": "RRRING!",
                "start": round(shot_start + 0.04, 3),
                "end": round(shot_start + 0.85, 3),
                "x": 540,
                "y": 540,
                "rot": -9,
                "color": "#FFFFFF",
                "accent": "#FFC400",
            })
        elif sid == 9:
            ka_t = round(voice_start + 0.12, 3)
            for w in abs_words:
                if w["w"].lower().startswith("ten"):
                    ka_t = w["s"]
                    break
            comic_words.append({
                "text": "KA-CHING!",
                "start": ka_t,
                "end": round(ka_t + 0.95, 3),
                "x": 240,
                "y": 840,
                "rot": -8,
                "color": "#FFC400",
                "accent": "#FFFFFF",
            })
        elif sid == 13:
            comic_words.append({
                "text": "KNOCK KNOCK",
                "start": round(shot_start + 0.06, 3),
                "end": round(shot_start + 1.15, 3),
                "x": 540,
                "y": 720,
                "rot": -6,
                "color": "#FFFFFF",
                "accent": "#E0262B",
            })
        elif sid == 16:
            bz_t = round(voice_start + 0.45, 3)
            for w in abs_words:
                if "buzz" in w["w"].lower():
                    bz_t = w["s"]
                    break
            comic_words.append({
                "text": "BZZT!",
                "start": bz_t,
                "end": round(bz_t + 0.85, 3),
                "x": 760,
                "y": 1000,
                "rot": 9,
                "color": "#FFC400",
                "accent": "#FFFFFF",
            })

        # Title card over shot 02 after the ring (1.6 s)
        title_card = None
        if sid == 2:
            tc_s = round(shot_start + 0.58, 3)
            title_card = {
                "start": tc_s,
                "end": round(tc_s + 1.60, 3),
                "title": "THE WRONG NUMBER",
                "part": "PART 1",
            }

        shot_obj = {
            "id": sid,
            "pic": f"{sid:02d}.png",
            "voice_file": f"voice/{vname}.ogg",
            "speaker": speaker,
            "text": vinfo["script_text"],
            "start": shot_start,
            "end": voice_end,  # overwritten by next shot except 21
            "voice_start": voice_start,
            "voice_end": voice_end,
            "camera": cam,
            "fx": fx,
            "parallax": sid in (2, 10),  # verified clean on green; 17-21 checked when all arrive
            "hud": hud_states.get(sid, {"visible": False}),
            "comic_words": comic_words,
            "title_card": title_card,
            "words": abs_words,
        }
        shots.append(shot_obj)
        t_cur = voice_end

    # Ending: after line 21 hold the vote card 2.5 s
    total_dur = round(shots[-1]["voice_end"] + 2.50, 3)
    shots[-1]["end"] = total_dur

    # Build caption chunks (hide captions on shot 21 once vote CTA takes over, or keep synced to voice 21!
    # Wait: let's keep captions synced on 01..20, and on 21 show the Vote CTA screen with the exact line!)
    for sh in shots:
        if sh["id"] <= 20:
            all_chunks.extend(chunk_words(sh["words"], sh["speaker"], sh["end"]))
        else:
            # On shot 21, caption the vote line or keep cleanly integrated into vote card!
            # Keeping word-by-word captions on 21 at y=1690 or suppressed in favor of Vote Card?
            # Wait: Vote Card explicitly says: "on 21 the vote headline + «Comment OPEN or COPS» + «Part 2 follows the winning vote». Keep everything inside the IG safe area (x 60-1020, y 150-1650)."
            # So we don't duplicate captions over the vote card on shot 21!
            pass

    # the on-screen brand: optional brand.json beside this file {"label", "vote_headline"} (neutral defaults)
    try:
        brand = json.load(open(ROOT / "brand.json", encoding="utf-8"))
    except (OSError, ValueError):
        brand = {}
    ep = {
        "series": brand.get("label") or "THE SERIES",
        "brand": {"label": brand.get("label", ""), "vote_headline": brand.get("vote_headline", "WHAT WOULD YOU DO?")},
        "season": 1,
        "episode": 1,
        "title": "The Wrong Number",
        "part": "PART 1",
        "fps": 30,
        "width": 1080,
        "height": 1920,
        "duration_s": total_dur,
        "safe_area": {"x0": 60, "x1": 1020, "y0": 150, "y1": 1650},
        "colors": {
            "yellow": "#FFC400",
            "red": "#E0262B",
            "white": "#FFFFFF",
            "ink": "#0A0C10",
        },
        "case_file": case_file_obj,
        "vote_card": {
            "start": shots[18]["start"],  # shot 19
            "shot19_start": shots[18]["start"],
            "shot20_start": shots[19]["start"],
            "shot21_start": shots[20]["start"],
            "end": total_dur,
            "top_pic": "assets/stills/19.jpg",
            "top_label": "OPEN THE DOOR",
            "bottom_pic": "assets/stills/20.jpg",
            "bottom_label": "CALL THE COPS",
            "headline": brand.get("vote_headline", "WHAT WOULD YOU DO?"),
            "cta": "Comment OPEN or COPS",
            "sub": "Part 2 follows the winning vote",
        },
        "cover": {
            "pic": "pics/21.png",
            "eyebrow": brand.get("label", ""),
            "title": "THE WRONG NUMBER",
            "part": "PART 1",
            "hook": "A phone that isn't plugged in just rang.",
        },
        "shots": shots,
        "caption_chunks": all_chunks,
    }

    json.dump(ep, open(ROOT / "episode.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"Built episode.json: {len(shots)} shots, duration={total_dur:.3f}s, {len(all_chunks)} caption chunks")


if __name__ == "__main__":
    main()

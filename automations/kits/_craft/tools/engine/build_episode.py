#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the reusable 16:9 episode_long.json from script.md + direction.json + voice/items.json + build/asr_raw.json."""
import json
import re
import subprocess
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent

NUMBER_WORDS = {
    "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
    "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10",
    "eleven": "11", "twelve": "12", "thirty": "30", "forty": "40",
    "fifty": "50", "hundred": "100", "thousand": "000", "million": "million",
}


def norm_tok(t: str) -> str:
    return re.sub(r"[^a-z0-9']", "", t.lower())


def expand_script_tokens(words: list[str]) -> list[tuple[int, str]]:
    """Map each original script word index to comparable normalized keys."""
    out = []
    for idx, w in enumerate(words):
        lw = w.lower()
        nw = norm_tok(w)
        if nw == "am" and "a.m" in lw:
            out.append((idx, "a"))
            out.append((idx, "m"))
        elif nw == "pm" and "p.m" in lw:
            out.append((idx, "p"))
            out.append((idx, "m"))
        elif nw in NUMBER_WORDS:
            out.append((idx, NUMBER_WORDS[nw]))
        else:
            for part in re.split(r"[-]", nw):
                if part:
                    out.append((idx, NUMBER_WORDS.get(part, part)))
    return out


def align_words(script_text: str, asr_words: list[dict], dur: float) -> list[dict]:
    """Align exact script_text words onto ASR word timestamps (monotonic, never missing)."""
    raw_words = script_text.split()
    if not raw_words:
        return []
    if not asr_words:
        step = dur / len(raw_words)
        return [{"w": w, "s": round(i * step, 3), "e": round((i + 1) * step, 3)} for i, w in enumerate(raw_words)]

    s_exp = expand_script_tokens(raw_words)
    s_keys = [k for _, k in s_exp]
    a_keys = [norm_tok(w["w"]) for w in asr_words]

    sm = SequenceMatcher(None, s_keys, a_keys, autojunk=False)
    word_spans: dict[int, list[tuple[float, float]]] = {}
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for off in range(i2 - i1):
                w_idx = s_exp[i1 + off][0]
                aw = asr_words[j1 + off]
                word_spans.setdefault(w_idx, []).append((aw["s"], aw["e"]))
        elif tag == "replace":
            span_s = asr_words[j1]["s"]
            span_e = asr_words[j2 - 1]["e"]
            w_indices = sorted({s_exp[k][0] for k in range(i1, i2)})
            for pos, w_idx in enumerate(w_indices):
                t0 = span_s + (span_e - span_s) * (pos / len(w_indices))
                t1 = span_s + (span_e - span_s) * ((pos + 1) / len(w_indices))
                word_spans.setdefault(w_idx, []).append((t0, t1))

    n = len(raw_words)
    starts = [None] * n
    ends = [None] * n
    for idx in range(n):
        if idx in word_spans:
            starts[idx] = min(p[0] for p in word_spans[idx])
            ends[idx] = max(p[1] for p in word_spans[idx])

    first_t = asr_words[0]["s"]
    last_t = asr_words[-1]["e"]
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


def chunk_words(words: list[dict], speaker: str, shot_end: float, is_phone: bool = False) -> list[dict]:
    """Group aligned words into punchy 2-5 word caption chunks (1 word only when sentence is 1 word)."""
    chunks = []
    i = 0
    n = len(words)
    while i < n:
        rem = n - i
        if rem <= 4:
            take = rem
        elif rem == 5:
            # Break on early punctuation if present, else 5 words max
            take = 5
            for k in range(2, 4):
                if words[i + k - 1]["w"][-1] in ".!?…,:;":
                    take = k
                    break
        else:
            take = 4
            for k in range(2, min(5, rem)):
                if words[i + k - 1]["w"][-1] in ".!?…":
                    take = k
                    break
                if k >= 2 and words[i + k - 1]["w"][-1] in ",;:":
                    take = k
                    break
            # Avoid 1-word orphan tail when sentence continues
            if rem - take == 1:
                take = 3
        sub = words[i:i + take]
        i += take
        c_start = max(0.0, round(sub[0]["s"] - 0.06, 3))
        c_end = round(sub[-1]["e"] + 0.24, 3)
        chunks.append({
            "speaker": speaker,
            "is_phone": is_phone,
            "start": c_start,
            "end": c_end,
            "words": sub,
        })
    for idx in range(len(chunks) - 1):
        chunks[idx]["end"] = min(chunks[idx]["end"], round(chunks[idx + 1]["start"] - 0.015, 3))
    if chunks:
        chunks[-1]["end"] = min(chunks[-1]["end"], round(shot_end - 0.04, 3))
    return chunks


def parse_script_chapters(script_path: Path, cold_open_last: int) -> tuple[list[dict], dict[int, str]]:
    """Parse chapter headings and picture descriptions from script.md (`### CHAPTER n — TITLE`,
    `NNN | X: line | PICTURE`). The first chapter's card sits right after the cold open."""
    txt = script_path.read_text(encoding="utf-8")
    chapters = []
    pics = {}
    cur_ch = 0
    for line in txt.splitlines():
        m_ch = re.match(r"^###\s+CHAPTER\s+(\d+)\s+[—-]\s+(.+)$", line.strip())
        if m_ch:
            cur_ch = int(m_ch.group(1))
            chapters.append({"num": cur_ch, "title": m_ch.group(2).strip(), "first_shot": None})
            continue
        m_sh = re.match(r"^(\d{3})\s*\|\s*([A-Z]):\s*(.+?)\s*\|\s*(.+)$", line.strip())
        if m_sh:
            sid = int(m_sh.group(1))
            pics[sid] = m_sh.group(4).strip()
            if chapters and chapters[-1]["first_shot"] is None:
                chapters[-1]["first_shot"] = cold_open_last + 1 if cur_ch == 1 else sid
    return chapters, pics


def probe_ogg_dur(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)]
    )
    return float(out.strip())


def compute_voice_trim(ogg_path: Path, asr_words: list[dict], raw_dur: float) -> tuple[float, float, float]:
    """Trim a line to its first word - 60 ms and the END OF ITS SPEECH + 60 ms (voice_clean.speech_end: walks on
    from the ASR last word through the word's own release, and stops BEFORE Gemini TTS's tail noise bursts — the
    «crackle like lightning» the owner heard on 2026-12-03; never at the last loud sample, never mid-word)."""
    import sys
    if str(ROOT) not in sys.path:  # (-I leaves the script's folder out)
        sys.path.insert(0, str(ROOT))
    import voice_clean as VC
    sr = 48000
    pcm = VC.load_pcm(ogg_path, sr)
    dur = len(pcm) / sr
    win = int(sr * 0.02)
    rms = np.sqrt(np.convolve(pcm ** 2, np.ones(win, dtype=np.float32) / win, mode="same") + 1e-12)
    db = 20.0 * np.log10(rms)
    active = np.where(db > -44.0)[0]
    s_ac = float(active[0] / sr) if len(active) else 0.0
    w0 = float(asr_words[0]["s"]) if asr_words else s_ac
    t0 = max(0.0, round(min(s_ac, w0) - 0.060, 3))
    s_end, limit, _junk = VC.speech_end(pcm, asr_words, sr)
    t1 = round(min(s_end + VC.PAD, max(s_end, limit - 0.005), dur), 3)
    if t1 <= t0 + 0.15:
        return 0.0, round(raw_dur, 3), round(raw_dur, 3)
    return t0, t1, round(t1 - t0, 3)


# ---------------------------------------------------------------- direction.json (the long's own data)
# Everything that belongs to ONE story lives in direction.json (written by the director for each long; the
# model is direction.example.json = Long 01). This file holds no story: never put a shot number in it.
TITLE_GAP, TITLE_DUR = 0.75, 2.80
CHAPTER_GAP, CHAPTER_DUR = 0.75, 1.80
FIRST_GAP, COLD_GAP, DEFAULT_GAP = 0.85, 0.60, 0.34
CASE_GAP, PAUSE_S, END_GAP = 0.25, 1.90, 0.50


def ids(d: dict, key: str) -> set[int]:
    return {int(x) for x in d.get(key) or []}


def by_shot(d: dict, key: str) -> dict[int, object]:
    return {int(k): v for k, v in (d.get(key) or {}).items()}


def build_hud_map(d: dict, shot_ids: list[int]) -> dict[int, dict]:
    """HUD state per shot from direction.json `hud`: ranges in order, each `{"to": n, ...state}` covers the shots
    after the previous range up to n (inclusive); `{"to": n, "visible": false}` hides it (the cold open);
    `heat_step` adds that much heat per shot inside the range; `cash_roll_from` rolls the counter on that range."""
    ranges = d.get("hud") or [{"to": 10 ** 6, "visible": False}]
    m: dict[int, dict] = {}
    for sid in shot_ids:
        lo = 1
        for r in ranges:
            if sid <= int(r["to"]):
                break
            lo = int(r["to"]) + 1
        else:
            r = ranges[-1]
        if r.get("visible") is False:
            m[sid] = {"visible": False}
            continue
        st = {"visible": True}
        for k, v in r.items():
            if k in ("to", "heat_step", "visible"):
                continue
            st[k] = v
        if r.get("heat_step"):
            st["heat"] = int(r["heat"]) + (sid - lo) * int(r["heat_step"])
        m[sid] = st
    return m


def offset(spec: list, shot_start: float, voice_start: float) -> float:
    """["shot"|"voice", seconds] -> an absolute time."""
    return (shot_start if spec[0] == "shot" else voice_start) + float(spec[1])


def main():
    d = json.load(open(ROOT / "direction.json", encoding="utf-8"))
    items = json.load(open(ROOT / "voice" / "items.json", encoding="utf-8"))
    asr_path = ROOT / "build" / "asr_raw.json"
    asr_by_name = {}
    if asr_path.exists():
        asr_by_name = {a["name"]: a for a in json.load(open(asr_path, encoding="utf-8"))}

    cold = int(d.get("cold_open_last", 4))
    chapters_raw, pic_descs = parse_script_chapters(ROOT / "script.md", cold)
    shot_ids = [int(it["name"][1:4]) for it in items]
    hud_map = build_hud_map(d, shot_ids)

    # Case-file cards: exact true wording from the director (no invented claims; «Rules vary by state» where laws differ)
    case_files_cfg = {int(c["after"]): c for c in d.get("case_files") or []}

    ch_by_first_shot = {c["first_shot"]: c for c in chapters_raw}
    phone_shots = ids(d, "phone_shots")
    # Directed ambience: rain ONLY where the picture shows rain / a rainy window (0.6 s fades in build_audio.py)
    rain_cfg = by_shot(d, "rain")
    shock_shots = ids(d, "shock_shots")
    punch_cfg = by_shot(d, "punch_at")
    parallax_shots = ids(d, "parallax_shots")  # only clean mattes (qc/cut_check/ sheets)
    neon_shots, lamp_shots = ids(d, "neon_shots"), ids(d, "lamp_shots")
    dust_shots, jitter_shots, flashback_shots = ids(d, "dust_shots"), ids(d, "jitter_shots"), ids(d, "flashback_shots")
    gaps = {int(k): float(v) for k, v in (d.get("gaps") or {}).items()}
    pause_after = ids(d, "pause_after")
    shakes_cfg = by_shot(d, "shakes")
    comic_cfg = by_shot(d, "comic_words")
    dark = [(int(a), int(b)) for a, b in (d.get("vignette_dark") or [[1, cold]])]
    tc_cfg = d["title_card"]

    t_cur = 0.0
    shots = []
    title_card_obj = None
    chapter_cards = []
    case_files = []

    for item in items:
        vname = item["name"]
        sid = int(vname[1:4])
        speaker = vname.split("_")[1]
        ogg_path = ROOT / "voice" / f"{vname}.ogg"
        asr_info = asr_by_name.get(vname)
        raw_dur = float(asr_info["duration"]) if asr_info else probe_ogg_dur(ogg_path)
        raw_asr_words = asr_info["asr_words"] if asr_info else []
        t0_trim, t1_trim, dur = compute_voice_trim(ogg_path, raw_asr_words, raw_dur)
        asr_words = [
            {
                "w": w["w"],
                "s": round(max(0.0, w["s"] - t0_trim), 3),
                "e": round(min(dur, max(0.04, w["e"] - t0_trim)), 3),
                "p": w.get("p", 1.0),
            }
            for w in raw_asr_words
            if w["e"] > t0_trim and w["s"] < t1_trim
        ]

        if not shots:
            shot_start = 0.0
            voice_start = round(t_cur + FIRST_GAP, 3)
        elif sid == cold + 1:
            # after the cold open: a breath -> the Title Card (brand ring) -> Chapter 1 card -> this shot
            t_tc_s = round(t_cur + TITLE_GAP, 3)
            t_tc_e = round(t_tc_s + TITLE_DUR, 3)
            title_card_obj = {
                "start": t_tc_s,
                "end": t_tc_e,
                "eyebrow": tc_cfg.get("eyebrow", (d.get("brand") or {}).get("label", "")),
                "title": tc_cfg["title"],
                "subtitle": tc_cfg.get("subtitle", ""),
                "ring_at": round(t_tc_s + 0.05, 3),
            }
            ch1 = ch_by_first_shot[sid]
            c_s = t_tc_e
            c_e = round(c_s + CHAPTER_DUR, 3)
            chapter_cards.append({"num": ch1["num"], "label": f"CHAPTER {ch1['num']}", "title": ch1["title"],
                                  "start": c_s, "end": c_e})
            shots[-1]["end"] = t_tc_s
            shot_start = c_e
            voice_start = round(shot_start + 0.25, 3)
        elif sid in ch_by_first_shot:
            ch = ch_by_first_shot[sid]
            c_s = round(t_cur + CHAPTER_GAP, 3)
            c_e = round(c_s + CHAPTER_DUR, 3)
            chapter_cards.append({"num": ch["num"], "label": f"CHAPTER {ch['num']}", "title": ch["title"],
                                  "start": c_s, "end": c_e})
            shots[-1]["end"] = c_s
            shot_start = c_e
            voice_start = round(shot_start + 0.25, 3)
        else:
            gap = COLD_GAP if sid <= cold else gaps.get(sid, DEFAULT_GAP)
            shot_start = round(t_cur + gap * 0.45, 3)
            voice_start = round(t_cur + gap, 3)
            if shots:
                shots[-1]["end"] = shot_start

        voice_end = round(voice_start + dur, 3)

        prev_sid = shots[-1]["id"] if shots else None
        if prev_sid in case_files_cfg and shots:
            cf = case_files_cfg[prev_sid]
            cf_s = round(shots[-1]["voice_end"] + CASE_GAP, 3)
            cf_e = round(cf_s + float(cf.get("dur", 2.8)), 3)
            case_files.append({"after_shot": prev_sid, "start": cf_s, "end": cf_e, "header": cf["header"],
                               "body": cf["body"]})
            shots[-1]["end"] = cf_e
            shot_start = cf_e
            voice_start = round(cf_e + 0.25, 3)
            voice_end = round(voice_start + dur, 3)

        # «Pause here. Pick one.»: a held beat after a decision's question
        if prev_sid in pause_after and shots:
            shots[-1]["end"] = round(shots[-1]["voice_end"] + PAUSE_S, 3)
            shot_start = shots[-1]["end"]
            voice_start = round(shot_start + 0.30, 3)
            voice_end = round(voice_start + dur, 3)

        local_words = align_words(item["text"], asr_words, dur)
        abs_words = [
            {"w": w["w"], "s": round(w["s"] + voice_start, 3), "e": round(w["e"] + voice_start, 3)}
            for w in local_words
        ]

        # Camera motion: <= 1.15x native base + max canvas zoom <= 1.14 -> total <= 1.31x < 1.40x
        if sid in shock_shots:
            punch_at = round(offset(punch_cfg.get(sid, ["voice", 0.02]), shot_start, voice_start), 3)
            cam = {"mode": "punch_drift", "zoom_from": 1.015, "zoom_to": 1.045, "pan_x": 14 if sid % 2 == 0 else -14,
                   "pan_y": -8, "punch_at": punch_at, "punch_zoom": 1.10, "shakes": []}
        else:
            push = (sid % 2 == 1)
            cam = {"mode": "push_in" if push else "pull_out", "zoom_from": 1.015 if push else 1.06,
                   "zoom_to": 1.06 if push else 1.015,
                   "pan_x": 16 if (sid % 3 == 0) else (-16 if sid % 3 == 1 else 6),
                   "pan_y": -8 if push else 8, "punch_at": None, "punch_zoom": None, "shakes": []}

        # Micro-shakes on physical events: [["shot"|"voice", at, dur, amp], ...]
        cam["shakes"] = [{"at": round(offset(s, shot_start, voice_start), 3), "dur": s[2], "amp": s[3]}
                         for s in shakes_cfg.get(sid, [])]

        # Comic sound words: {"text", "from": "shot"|"voice", "s", "e", "x", "y", "rot", "color"}
        comic_words = []
        for c in comic_cfg.get(sid, []):
            base = shot_start if c.get("from", "voice") == "shot" else voice_start
            comic_words.append({"text": c["text"], "start": round(base + float(c["s"]), 3),
                                "end": round(base + float(c["e"]), 3), "x": c["x"], "y": c["y"], "rot": c["rot"],
                                "color": c["color"]})

        rc = rain_cfg.get(sid)
        fx = {
            "rain": rc is not None,
            "rain_rect": rc["rect"] if rc else None,
            "rain_gain": rc["gain"] if rc else 0.0,
            "neon_flicker": sid in neon_shots,
            "lamp_flicker": sid in lamp_shots,
            "dust_motes": sid in dust_shots,
            "phone_jitter": sid in jitter_shots,
            "flashback": sid in flashback_shots,
            "vignette": 0.44 if any(a <= sid <= b for a, b in dark) else 0.30,
            "grain": 0.022,
        }

        ch_num = 0
        for c in chapters_raw:
            if sid >= c["first_shot"]:
                ch_num = c["num"]

        shots.append({
            "id": sid,
            "chapter": ch_num,
            "pic": f"{sid:03d}.png",
            "voice_file": f"voice/{vname}.ogg",
            "voice_trim": [t0_trim, t1_trim],
            "speaker": speaker,
            "is_phone": sid in phone_shots,
            "text": item["text"],
            "picture_note": pic_descs.get(sid, ""),
            "start": shot_start,
            "end": voice_end,
            "voice_start": voice_start,
            "voice_end": voice_end,
            "camera": cam,
            "fx": fx,
            "parallax": sid in parallax_shots,
            "hud": hud_map[sid],
            "comic_words": comic_words,
            "caption_y": (d.get("caption_y") or {}).get(str(sid)),
            "words": abs_words,
        })
        t_cur = voice_end

    # End screen: the last END_SCREEN_S a clean background (room for YouTube's end-screen elements) + vote + subscribe
    end_screen_start = round(shots[-1]["voice_end"] + END_GAP, 3)
    shots[-1]["end"] = end_screen_start
    total_dur = round(end_screen_start + float(d.get("end_screen_s", 10.0)), 3)  # (12-03: 20 s static lost the viewers)

    sh_by_id = {s["id"]: s for s in shots}
    decisions = []
    for i, dc in enumerate(d.get("decisions") or [], 1):
        a, b = sh_by_id[int(dc["from"])], sh_by_id[int(dc["to"])]
        decisions.append({"id": i, "label": dc.get("label", f"DECISION {i}"), "start": a["start"], "end": b["end"],
                          "ring_at": a["start"] + 0.03, "left_title": dc["left_title"], "left_sub": dc["left_sub"],
                          "right_title": dc["right_title"], "right_sub": dc["right_sub"]})

    v = d["vote"]
    vote_card = {
        "start": sh_by_id[int(v["from"])]["start"],
        "end": total_dur,
        "end_screen_start": end_screen_start,
        "left_label": v["left_label"],
        "left_sub": v["left_sub"],
        "right_label": v["right_label"],
        "right_sub": v["right_sub"],
        "headline": v.get("headline", f"{v['left_label']} OR {v['right_label']}?"),
        "cta": v.get("cta", "Comment below — the next part follows the winning vote"),
        "sub_tease": v.get("sub_tease", "Subscribe so you don't miss what happens next"),
        # the end screen's small tag above the headline: direction.json `brand.vote_tag` (none: no tag)
        "tag": str((d.get("brand") or {}).get("vote_tag", "")),
    }

    all_chunks = []
    for sh in shots:
        all_chunks.extend(chunk_words(sh["words"], sh["speaker"], sh["end"], is_phone=sh["is_phone"]))

    # YouTube chapters (the first at 0:00; every one at least 10 s long — YouTube's own rule)
    yt_chapters = [{"time": 0.0, "title": d.get("yt_cold_open", "Cold Open")}]
    if title_card_obj:
        yt_chapters.append({"time": round(title_card_obj["start"], 1),
                            "title": d.get("yt_title_chapter", "Title: " + tc_cfg["title"].title())})
    for c in chapter_cards:
        yt_chapters.append({"time": round(c["start"], 1), "title": f"Chapter {c['num']}: {c['title']}"})
    yt_chapters.append({"time": round(end_screen_start, 1),
                        "title": d.get("yt_vote_chapter", f"Vote: {v['left_label']} or {v['right_label']}?")})
    # YouTube shows chapters only when EVERY one is at least 10 s long: a short one (the title card's, 3 s before
    # Chapter 1) is folded into the chapter before it
    kept = []
    for c in yt_chapters:
        if kept and c["time"] - kept[-1]["time"] < 10.0:
            if len(kept) == 1:  # (never the 0:00 one: the later title goes)
                continue
            kept[-1] = c
            continue
        kept.append(c)
    yt_chapters = kept

    ep = {
        "series": d.get("series", (d.get("brand") or {}).get("label") or "THE SERIES"),
        "episode_code": d["episode_code"],
        "title": d["title"],
        "subtitle": d.get("subtitle", ""),
        "fps": 30,
        "width": 1920,
        "height": 1080,
        "duration_s": total_dur,
        "safe_area": {"x0": 96, "x1": 1824, "y0": 54, "y1": 1026},
        "colors": {"yellow": "#FFC400", "red": "#E0262B", "white": "#FFFFFF", "ink": "#0A0C10", "cream": "#F5ECD7"},
        "title_card": title_card_obj,
        "chapters": chapter_cards,
        "case_files": case_files,
        "decisions": decisions,
        "vote_card": vote_card,
        "end_screen": {"start": end_screen_start, "end": total_dur},
        "thumbnail": d["thumbnail"],
        "audio": d.get("audio") or {},
        "youtube_chapters": yt_chapters,
        "shots": shots,
        "caption_chunks": all_chunks,
    }

    json.dump(ep, open(ROOT / "episode_long.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"Built episode_long.json: {len(shots)} shots, duration={total_dur:.2f}s ({total_dur/60:.2f} min), "
          f"{len(all_chunks)} caption chunks, title_card@{title_card_obj['start'] if title_card_obj else -1:.2f}s")


if __name__ == "__main__":
    main()

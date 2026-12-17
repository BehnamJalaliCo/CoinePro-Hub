#!/usr/bin/env python3
"""yt-shorts/cut.py — 3-4 vertical Shorts cut from one long video (owner 2026-11-30: «همه رو بساز»).

Runs as the studio user with the kits' render venv (Playwright + PIL):
    /home/studio/kits/prochart-reels/venv-render/bin/python -I cut.py SPEC.json

SPEC.json:
  {"channel": "bjtech" | "dotcoin",
   "video": ".../out/video.mp4", "srt": ".../out/subtitles.fa.srt", "meta": ".../out/meta.json",
   "shorts": ".../out/shorts.json" (optional: the long video's session chose the moments),
   "out": "/home/studio/long-shorts/<ref>",
   "moments": [{"start": s, "end": s, "hook": "…", "title": "…"}]   (optional, wins over `shorts`)}

What it makes, per moment (out/short-N.mp4, out/cover-N.jpg, and out/result.json for all):
  * the moment snapped to whole sentences of the long video's own timed Persian subtitles (20-40 s, a
    sentence start at the cut-in, a sentence end at the cut-out: the loop returns to the hook cleanly);
  * 1080x1920 H.264 High CRF 17, 30 fps, BT.709: the 16:9 picture whole (never a lazy centre crop of
    the long video's on-screen text) on a blurred, darkened copy of itself, in the channel's own frame:
    round logo + handle (owner rule 2026-11-19), the moment's title, a progress bar under the picture;
  * big burned-in Persian captions, 1-3 words at a time, the spoken word lit (word times from the
    subtitle cues, which the long video's kit aligned to the real voice);
  * a hook card over the picture for the first 1.5 s (in frame 0: a Short has one second);
  * the audio at -14 LUFS integrated (two-pass loudnorm, true peak -1.5 dBTP), 48 kHz AAC 192k; a
    Short that is silent anywhere for over 2 s, or quieter than -16 LUFS, fails;
  * every picture with text passes the fa-type gate (/home/studio/kits/fa-type: Chrome's own report of
    the font that drew each glyph, boxes, the number rules); a failing picture fails the Short;
  * the cover: the Short's own frame at 1.0 s (the hook card over the picture), JPEG <= 2 MB.
Nothing is published here: the hub's long_shorts.py uploads.
"""
from __future__ import annotations

import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, "/home/studio/kits/fa-type")
import fatype  # noqa: E402

FFMPEG, FFPROBE = shutil.which("ffmpeg") or "ffmpeg", shutil.which("ffprobe") or "ffprobe"
W, H, FPS = 1080, 1920, 30
# ⟨2026-11-30, review⟩ the picture is ZOOMED: a 1032-wide window of the 16:9 source's full height (its centre
# 71-84 % of the width), 1.2-1.4x a full-width 16:9, so the long video's own text reads on a phone; each moment
# gets the largest zoom whose cut-off side margins hold no text or graphics (zoom_for). The captions end by
# y 1506: YouTube's own title and buttons cover the bottom of a Short.
FRAME_X, FRAME_Y, FRAME_W = 24, 490, 1032
ZOOMS = (820, 580)  # the window's height: at most 820, at least 580 (the whole 16:9); any height between
FRAME_H = ZOOMS[0]
CAP_Y, CAP_H = 1356, 150  # the captions' zone
BAR_Y = FRAME_Y + FRAME_H + 14
HOOK_Y, HOOK_H = FRAME_Y - 40, FRAME_H + 80  # the hook card's canvas, over the picture
EDGE_ROWS, EDGE_BLOCK, PHOTO_FLAT = 0.04, 0.22, 0.25  # see zoom_for


def geometry(fh: int) -> None:
    """The layout for a window of height `fh` (module globals: one Short at a time)."""
    global FRAME_H, BAR_Y, HOOK_Y, HOOK_H
    FRAME_H, BAR_Y = fh, FRAME_Y + fh + 14
    HOOK_Y, HOOK_H = FRAME_Y - 40, fh + 80


def crop_of(fh: int, sw: int, sh: int, left: float = 0.5) -> str:
    """The source's crop for a FRAME_W x fh window: its full height; `left`: the window's left edge (a
    fraction of the width)."""
    cw = min(sw, int(round(sh * FRAME_W / fh / 2)) * 2)
    x = int(round(min(max(left * sw, 0), sw - cw) / 2)) * 2
    return f"crop={cw}:{sh}:{x}:0," if cw < sw else ""


def zoom_for(src: Path, start: float, dur: float, sw: int, sh: int) -> tuple[int, float, list]:
    """The largest zoom (and its window's left edge, a fraction of the width) that keeps every text and
    graphic of the moment whole: on 12 frames (640x360 grey, 5x5 blurred: no grain; between the long
    video's own header row and its bottom bar) the columns where strong edges cover more than EDGE_ROWS of
    the rows are content; the window must hold the span of all of them with a margin (one fixed window for
    the whole moment: the picture never pans). A photograph (its commonest grey under PHOTO_FLAT of the
    frame) may lose its sides and is not counted."""
    import numpy as np
    k = np.ones(5, dtype=np.float32) / 5
    lo, hi = 640, -1
    for i in range(12):
        t = start + 0.6 + (dur - 1.2) * i / 11
        r = run([FFMPEG, "-v", "error", "-ss", f"{t:.2f}", "-i", str(src), "-frames:v", "1", "-vf",
                 "scale=640:360,format=gray", "-f", "rawvideo", "-"], timeout=60)
        if r.returncode or len(r.stdout) != 640 * 360:
            continue
        raw = np.frombuffer(r.stdout, dtype=np.uint8).reshape(360, 640)[43:342]
        q = raw // 8
        if float(np.bincount(q.ravel()).max()) / q.size < PHOTO_FLAT:
            continue  # (a photograph)
        g = raw.astype(np.float32)
        g = np.apply_along_axis(lambda x: np.convolve(x, k, mode="same"), 1, g)
        g = np.apply_along_axis(lambda x: np.convolve(x, k, mode="same"), 0, g)
        e = (np.abs(np.diff(g, axis=1))[:-1] > 12) | (np.abs(np.diff(g, axis=0))[:, :-1] > 12)
        cov = e[4:-4, :].mean(axis=0)
        cols = [c for c in range(4, 635) if cov[c] > EDGE_ROWS]
        if cols:
            lo, hi = min(lo, cols[0]), max(hi, cols[-1])
    seen = [(lo, hi)]
    full = 640.0 * sh * FRAME_W / ZOOMS[-1] / sw  # (the whole width at the smallest window)
    if hi < 0:
        fh = ZOOMS[0]
    else:
        need = hi - lo + 2 * 640 * 0.02  # the content's span and a margin each side
        fh = int(min(ZOOMS[0], max(ZOOMS[-1], 640.0 * sh * FRAME_W / sw / max(need, 1.0)))) // 2 * 2
    win = min(640.0, 640.0 * sh * FRAME_W / fh / sw)
    if win >= min(full, 639.0):
        return fh, 0.0, seen
    centre = (lo + hi) / 2 if hi >= 0 else 320.0
    left = min(max(centre - win / 2, 0.0), 640.0 - win)
    return fh, left / 640.0, seen


MIN_S, MAX_S = 20.0, 40.0
LUFS, TP = -14.0, -1.5
KITS = Path("/home/studio/kits")

THEMES = {
    "bjtech": {
        "faces": [("FA", "fonts-bj/Estedad-Black.ttf", 900), ("FA", "fonts-bj/Estedad-ExtraBold.ttf", 800),
                  ("FA", "fonts-bj/Estedad-Bold.ttf", 700), ("LAT", "fonts-bj/Geist-Black.ttf", 900),
                  ("LAT", "fonts-bj/Geist-Bold.ttf", 700), ("MONO", "fonts-bj/GeistMono-Bold.ttf", 700)],
        "allowed": ("Estedad", "Geist"),
        "logo": "bjtech-common/brand/profile_round.png",
        "name": "بهنام جلالی", "handle": "@behnamjalali-tech",
        "ink": "#05060A", "panel": "rgba(11,13,21,.86)", "text": "#F2F4F8", "muted": "#8B91A5",
        "lit": "#22D3EE", "lit_ink": "#05060A", "lit_pill": False,
        "edge": "linear-gradient(90deg,#7B61FF,#3D8BFF,#22D3EE,#3CFFB5,#FFD166,#FF5FA2)",
        "bar": "0x22D3EE", "track": "0x1A1E2B",
        "bg_eq": "eq=brightness=-0.32:saturation=1.25:contrast=1.05",
        "title_bg": "linear-gradient(180deg,rgba(5,6,10,.92) 0%,rgba(5,6,10,.72) 70%,rgba(5,6,10,0) 100%)",
        "hook_bg": "rgba(5,6,10,.9)", "hook_text": "#F2F4F8", "hook_border": "spectrum",
        "frame_ring": "rgba(255,255,255,.16)",
        "pill_bg": "rgba(255,255,255,.08)", "pill_text": "#F2F4F8",
    },
    "dotcoin": {
        "faces": [("FA", "fonts-pro/IRANYekanXFaNum-Black.ttf", 900),
                  ("FA", "fonts-pro/IRANYekanXFaNum-ExtraBold.ttf", 800),
                  ("FA", "fonts-pro/IRANYekanXFaNum-Bold.ttf", 700), ("LAT", "fonts-pro/IRANYekanX-Black.ttf", 900),
                  ("LAT", "fonts-pro/IRANYekanX-Bold.ttf", 700), ("MONO", "fonts-pro/IRANYekanX-Bold.ttf", 700)],
        "allowed": ("IRANYekanX",),
        "logo": "dotcoin-common/brand/logo_round.png",
        "name": "دات کوین", "handle": "@DotCoin-me",
        "ink": "#000000", "panel": "rgba(0,0,0,.88)", "text": "#FFFFFF", "muted": "rgba(255,255,255,.72)",
        "lit": "#000000", "lit_ink": "#000000", "lit_pill": "#F3C242",
        "edge": "linear-gradient(90deg,#F3C242,#F3C242)",
        "bar": "0xF3C242", "track": "0x2A2A2A",
        "bg_eq": "eq=brightness=-0.22:saturation=1.05",
        "title_bg": "linear-gradient(180deg,rgba(0,0,0,.9) 0%,rgba(0,0,0,.7) 70%,rgba(0,0,0,0) 100%)",
        "hook_bg": "#F3C242", "hook_text": "#000000", "hook_border": "#000000",
        "frame_ring": "#F3C242",
        "pill_bg": "#F3C242", "pill_text": "#000000",
    },
}

# a Latin run («Claude Code», «GPT-6.2», «$1,600»): its own left-to-right isolate; never its trailing mark
# («Argon:» would show its colon on the wrong side in a right-to-left line)
_TOK = r"(?:\$[0-9][0-9.,]*[0-9]|\$[0-9]|[A-Za-z][A-Za-z0-9.,+#&/_'’-]*[A-Za-z0-9+#%]|[A-Za-z])"
LATIN_RUN = re.compile(rf"{_TOK}(?:\s+{_TOK})*")
SENT_END = re.compile(r"[.!?؟…]$")
SOFT_END = re.compile(r"[؛:،]$")
PUNCT_TRIM = "«»\"'()[]"


def log(msg: str) -> None:
    print(msg, flush=True)


def run(cmd: list[str], timeout: int = 1800, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout, **kw)


def tail(b: bytes, n: int = 3) -> str:
    return " / ".join(ln.strip()[:200] for ln in (b or b"").decode("utf-8", "replace").splitlines()[-n:])


# ------------------------------------------------------------------ the transcript
def srt_cues(path: Path) -> list[dict]:
    text = path.read_text("utf-8-sig").replace("\r", "")
    cues = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [ln for ln in block.split("\n") if ln.strip()]
        m = next((re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", ln) for ln in lines
                  if "-->" in ln), None)
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        s = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        body = " ".join(ln.strip() for ln in lines[lines.index(next(ln for ln in lines if "-->" in ln)) + 1:])
        body = re.sub(r"<[^>]+>", "", body).strip()
        if body and e > s:
            cues.append({"s": s, "e": e, "text": body})
    return cues


def weight(w: str) -> float:
    letters = re.sub(r"[\s‌«»\"'()\[\]،؛:.!?؟…,-]", "", w)
    return 1.2 + len(letters)


def words_of(cues: list[dict]) -> list[dict]:
    """Every word with its time: a cue's span shared by its words' lengths (the cues are the voice's
    own word-aligned phrases, 1-3 s each, so the error stays well under a word)."""
    out = []
    for ci, c in enumerate(cues):
        toks = c["text"].split()
        if not toks:
            continue
        ws = [weight(t) for t in toks]
        total, at = sum(ws), c["s"]
        span = c["e"] - c["s"]
        for t, wt in zip(toks, ws):
            d = span * wt / total
            out.append({"w": t, "s": round(at, 3), "e": round(at + d, 3), "cue": ci})
            at += d
    return out


def sentences(words: list[dict]) -> list[dict]:
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        nxt_gap = words[i + 1]["s"] - w["e"] if i + 1 < len(words) else 9
        # a sentence ends at its mark, or at a pause of the voice: the kits' scripts put one sentence or
        # clause per line, and each line is voiced with a breath before the next (the cues' gaps)
        if SENT_END.search(w["w"].rstrip(PUNCT_TRIM)) or nxt_gap >= 0.25:
            out.append({"a": cur[0], "b": cur[-1], "s": words[cur[0]]["s"], "e": words[cur[-1]]["e"]})
            cur = []
    if cur:
        out.append({"a": cur[0], "b": cur[-1], "s": words[cur[0]]["s"], "e": words[cur[-1]]["e"]})
    for s in out:
        s["text"] = " ".join(words[k]["w"] for k in range(s["a"], s["b"] + 1))
    return out


# ------------------------------------------------------------------ choosing the moments
HOOKY = re.compile(r"[؟?]|چرا|چطور|چی |چیه|چه کسی|کی |راز|اشتباه|هیچ[‌ ]?کس|نمی[‌ ]?دون|باورت|فقط|عجیب|خطرناک|"
                   r"بزرگ[‌ ]?ترین|اولین|آخرین|میلیون|میلیارد|درصد|٪|نکته|ترفند|مراقب|دقیقاً|واقعاً|حقیقت|"
                   r"ببین|تصور کن|فرض کن|اگه|اگر")
DEPENDENT = re.compile(r"^(و|ولی|اما|پس|یعنی|همین|این|اون|اینجا|همون|که|چون|بعد|حالا)\b")
OUTRO = re.compile(r"سابسکرایب|کانال|تلگرام|کامنت|لایک|فالو|ویدیوی بعد|قسمت بعد|ممنون|خداحافظ|دنبال کن")
# a Short goes out a day after its video: «today / tomorrow» would be wrong by then
DATED = re.compile(r"امروز|فردا|دیروز|امشب|همین هفته|این هفته|پریروز")


def score_window(sents: list[dict], i: int, j: int) -> float:
    first = sents[i]["text"]
    body = " ".join(s["text"] for s in sents[i:j + 1])
    dur = sents[j]["e"] - sents[i]["s"]
    sc = 0.0
    sc += 3.0 if re.search(r"[؟?]", first) else 0.0
    sc += 1.5 * min(3, len(HOOKY.findall(first)))
    sc += 1.0 if (sents[i]["e"] - sents[i]["s"]) <= 4.5 else -0.5
    sc -= 3.0 if DEPENDENT.search(first.strip("«» ")) else 0.0
    sc -= 6.0 if OUTRO.search(body) else 0.0
    sc -= 4.0 if DATED.search(body) else 0.0
    sc += 0.6 * min(4, len(re.findall(r"[۰-۹0-9]", body)) // 2)
    sc += 1.0 if SENT_END.search(sents[j]["text"].rstrip(PUNCT_TRIM)) else -2.0
    sc -= abs(dur - 31) / 8.0  # ~30 s Shorts keep the most viewers to the end
    return sc


def pick(sents: list[dict], duration: float, chapters: list[dict], n: int = 4) -> list[dict]:
    cands = []
    for i in range(len(sents)):
        if sents[i]["s"] < 2.0 or sents[i]["s"] > duration - 45:
            continue
        for j in range(i, len(sents)):
            d = sents[j]["e"] - sents[i]["s"]
            if d > MAX_S:
                break
            if d >= MIN_S:
                cands.append((score_window(sents, i, j), i, j))
    cands.sort(reverse=True)
    chosen: list[tuple[int, int]] = []
    used_ch: set[int] = set()

    def chapter_of(t: float) -> int:
        k = 0
        for x, c in enumerate(chapters):
            if float(c.get("at") or 0) <= t:
                k = x
        return k

    for sc, i, j in cands:
        if len(chosen) >= n:
            break
        if any(not (j < a or i > b) for a, b in chosen):
            continue
        ch = chapter_of(sents[i]["s"])
        if ch in used_ch and len(chapters) > n:
            continue
        chosen.append((i, j))
        used_ch.add(ch)
    out = []
    for i, j in sorted(chosen):
        first = sents[i]["text"].strip()
        ch = chapters[chapter_of(sents[i]["s"])] if chapters else {}
        hook = first if len(first.split()) <= 9 else str(ch.get("title") or first.split("،")[0])
        out.append({"start": sents[i]["s"], "end": sents[j]["e"], "hook": hook, "title": str(ch.get("title") or hook),
                    "source": "heuristic"})
    return out


def snap(m: dict, words: list[dict], sents: list[dict]) -> dict | None:
    """A chosen moment on whole sentences: the cut-in at the nearest sentence start, the cut-out at the
    nearest sentence end; 20-40 s (a sentence more or less when it is short)."""
    s0, e0 = float(m["start"]), float(m["end"])
    starts = sorted(sents, key=lambda s: abs(s["s"] - s0))
    ends = sorted(sents, key=lambda s: abs(s["e"] - e0))
    for a in starts[:3]:
        if abs(a["s"] - s0) > 3.0:
            break
        for b in ends[:4]:
            if b["b"] < a["a"] or abs(b["e"] - e0) > 4.0:
                continue
            # SRT and the FFmpeg seek both use milliseconds. Spend only the available
            # pause on handles. Adjacent words can touch, including at the first cue.
            first, last = round(1000 * a["s"]), round(1000 * b["e"])
            prev = round(1000 * words[a["a"] - 1]["e"]) if a["a"] else None
            nxt = round(1000 * words[b["b"] + 1]["s"]) if b["b"] + 1 < len(words) else None
            if (prev is not None and prev > first) or (nxt is not None and nxt < last):
                continue  # overlapping cues give no clean cut here
            lead = min(120, first if prev is None else max(0, first - prev - 20))
            tail = min(350, 350 if nxt is None else max(0, nxt - last - 30))
            speech = last - first
            room = round(MAX_S * 1000) - speech
            if room < 0 or speech + lead + tail < round(MIN_S * 1000):
                continue
            if lead + tail > room:
                lead = round(room * lead / (lead + tail))
                tail = room - lead
            return {**m, "start": (first - lead) / 1000, "end": (last + tail) / 1000,
                    "wa": a["a"], "wb": b["b"]}
    return None


# ------------------------------------------------------------------ text to HTML
def esc_line(text: str) -> str:
    """Escaped text, its figures by the number rules, its Latin runs isolated left-to-right (their own
    text node: the Persian number rules never read «GPT-6.2»)."""
    out, last = [], 0
    for m in LATIN_RUN.finditer(text):
        out.append(fatype.symbols(html.escape(fatype.normalize(text[last:m.start()]))))
        out.append(f'<span class="lat" dir="ltr">{html.escape(m.group(0))}</span>')
        last = m.end()
    out.append(fatype.symbols(html.escape(fatype.normalize(text[last:]))))
    return "".join(out)


def clean_word(w: str) -> str:
    return w.strip().rstrip("،؛:.!?؟…,").strip("«»\"'()[]") or w.strip()


def css(theme: dict) -> str:
    faces = "".join(f"@font-face{{font-family:{fam};src:url(file://{KITS / path});font-weight:{wt}}}"
                    for fam, path, wt in theme["faces"])
    return faces + f"""
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{W}px;height:{H}px;background:transparent;overflow:hidden}}
body{{font-family:FA;color:{theme['text']};direction:rtl;-webkit-font-smoothing:antialiased}}
.lat{{font-family:LAT;unicode-bidi:isolate}}
.mono{{font-family:MONO}}
{fatype.SYM_CSS}
"""


def page_doc(theme: dict, body: str) -> str:
    return f'<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8"><style>{css(theme)}</style></head><body>{body}</body></html>'


def chrome_html(theme: dict, title: str, logo_uri: str) -> str:
    """The still layer: the header (round logo + name + handle; «from the full video» pill), the
    title band, the picture's frame ring, the progress track's shadow, the captions' shade."""
    ring = theme["frame_ring"]
    edge = theme["edge"]
    return f"""
<div style="position:absolute;inset:0 0 auto 0;height:{FRAME_Y + 30}px;background:{theme['title_bg']}"></div>
<div style="position:absolute;left:0;right:0;top:{FRAME_Y + FRAME_H + 40}px;bottom:0;
  background:linear-gradient(180deg,rgba(0,0,0,0) 0%,rgba(0,0,0,.55) 18%,rgba(0,0,0,.72) 100%)"></div>
<div style="position:absolute;top:168px;right:44px;left:44px;height:84px;display:flex;align-items:center;gap:20px">
  <img src="{logo_uri}" style="width:78px;height:78px;border-radius:50%;border:3px solid {ring};object-fit:cover">
  <div style="display:flex;flex-direction:column;gap:2px">
    <div style="font-weight:800;font-size:34px;line-height:1.25">{html.escape(theme['name'])}</div>
    <div class="mono" dir="ltr" style="font-size:25px;color:{theme['muted']};text-align:right">{html.escape(theme['handle'])}</div>
  </div>
  <div style="margin-right:auto;display:flex;align-items:center;gap:10px;padding:10px 22px;border-radius:999px;
    background:{theme['pill_bg']};color:{theme['pill_text']};font-weight:800;font-size:26px;line-height:1.3">
    <svg viewBox="0 0 24 24" style="width:24px;height:24px"><path d="M7 4.5v15l12-7.5z" fill="currentColor"/></svg>
    <span>از ویدیوی کامل</span>
  </div>
</div>
<div style="position:absolute;top:268px;right:56px;left:56px;height:200px;display:flex;flex-direction:column;justify-content:center">
  <div style="width:120px;height:8px;border-radius:4px;background:{edge};margin-bottom:16px"></div>
  <div id="title" style="font-weight:900;font-size:{title_px(title)}px;line-height:1.42;text-wrap:balance">{esc_line(title)}</div>
</div>
<div style="position:absolute;left:{FRAME_X - 4}px;top:{FRAME_Y - 4}px;width:{FRAME_W + 8}px;height:{FRAME_H + 8}px;
  border-radius:30px;border:4px solid {ring};box-shadow:0 30px 80px rgba(0,0,0,.55)"></div>
"""


def title_px(t: str) -> int:
    n = len(t)
    return 62 if n <= 30 else 56 if n <= 44 else 50 if n <= 62 else 44


def hook_html(theme: dict, hook: str, scale: float, opacity: float) -> str:
    border = (f"border:6px solid transparent;background:linear-gradient({theme['hook_bg']},{theme['hook_bg']}) padding-box,"
              f"{theme['edge']} border-box" if theme["hook_border"] == "spectrum"
              else f"border:6px solid {theme['hook_border']};background:{theme['hook_bg']}")
    px = 84 if len(hook) <= 26 else 74 if len(hook) <= 40 else 64
    return f"""
<div style="position:absolute;left:0;top:0;width:{W}px;height:{HOOK_H}px;display:flex;align-items:center;justify-content:center;opacity:{opacity:.3f}">
  <div style="transform:scale({scale:.3f});max-width:980px;padding:38px 48px;border-radius:40px;{border};
    box-shadow:0 30px 90px rgba(0,0,0,.6);color:{theme['hook_text']};font-weight:900;font-size:{px}px;line-height:1.45;text-align:center;text-wrap:balance">{esc_line(hook)}</div>
</div>"""


def caption_html(theme: dict, group: list[str], lit: int | None) -> str:
    spans = []
    for k, w in enumerate(group):
        inner = esc_line(w)
        if k == lit and theme["lit_pill"]:
            spans.append(f'<span style="display:inline-block;padding:0 16px;margin:0 6px;border-radius:18px;'
                         f'background:{theme["lit_pill"]};color:{theme["lit_ink"]};text-shadow:none;'
                         f'box-shadow:0 0 0 5px #000,0 10px 26px rgba(0,0,0,.55);transform:scale(1.06)">{inner}</span>')
        elif k == lit:
            spans.append(f'<span style="display:inline-block;margin:0 6px;color:{theme["lit"]};transform:scale(1.08)">{inner}</span>')
        else:
            spans.append(f'<span style="display:inline-block">{inner}</span>')
    shadow = ",".join(f"{x}px {y}px 0 #000" for x, y in ((3, 3), (-3, 3), (3, -3), (-3, -3), (0, 4), (4, 0), (0, -4), (-4, 0)))
    return f"""
<div style="position:absolute;left:0;top:0;width:{W}px;height:{CAP_H}px;display:flex;align-items:center;justify-content:center">
  <div style="max-width:900px;text-align:center;font-weight:900;font-size:78px;line-height:1.45;word-spacing:6px;
    text-shadow:{shadow},0 10px 30px rgba(0,0,0,.6)">{' '.join(spans)}</div>
</div>"""


def groups_of(words: list[dict]) -> list[list[int]]:
    """Words into caption groups: at most 3 words / 20 letters, a break at punctuation or a pause."""
    out, cur, chars = [], [], 0
    for i, w in enumerate(words):
        cw = clean_word(w["w"])
        gap = w["s"] - words[i - 1]["e"] if i else 0
        if cur and (len(cur) >= 3 or chars + len(cw) > 20 or gap > 0.45):
            out.append(cur)
            cur, chars = [], 0
        cur.append(i)
        chars += len(cw) + 1
        if re.search(r"[.!?؟…،؛:]$", w["w"].rstrip("«»\"'()")):
            out.append(cur)
            cur, chars = [], 0
    if cur:
        out.append(cur)
    return out


# ------------------------------------------------------------------ rendering
class Painter:
    """One Chromium for every picture of a Short; each picture gated before it is written."""

    def __init__(self, theme: dict):
        from playwright.sync_api import sync_playwright
        self.theme = theme
        self._pw = sync_playwright().start()
        self.b = self._pw.chromium.launch(executable_path=fatype.CHROME, headless=True,
                                          args=["--no-sandbox", "--disable-gpu", "--allow-file-access-from-files"])
        self.page = self.b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        self.tmp = Path(tempfile.mkdtemp(prefix="ytshorts-page-"))
        self.problems: list[str] = []

    def shot(self, body: str, out: Path, clip: tuple[int, int] | None = None) -> bool:
        f = self.tmp / "p.html"
        f.write_text(page_doc(self.theme, body), "utf-8")
        self.page.goto(f.as_uri())
        self.page.evaluate("document.fonts.ready")
        self.page.wait_for_timeout(60)
        v = fatype.gate(self.page, fonts_allowed=self.theme["allowed"])
        if not v["ok"]:
            self.problems += [f"{out.name}: {p}" for p in v["problems"][:5]]
            return False
        kw = {"clip": {"x": 0, "y": 0, "width": W, "height": clip[1]}} if clip else {}
        self.page.screenshot(path=str(out), omit_background=True, **kw)
        return True

    def close(self) -> None:
        try:
            self.b.close()
        finally:
            self._pw.stop()
            shutil.rmtree(self.tmp, ignore_errors=True)


def logo_uri(theme: dict) -> str:
    return (KITS / theme["logo"]).as_uri()


def concat_list(items: list[tuple[Path, float]], path: Path) -> None:
    lines = ["ffconcat version 1.0"]
    for p, d in items:
        lines += [f"file '{p}'", f"duration {max(d, 1 / FPS):.4f}"]
    lines.append(f"file '{items[-1][0]}'")
    path.write_text("\n".join(lines) + "\n", "utf-8")


def loudness(src: Path, start: float, dur: float) -> dict:
    r = run([FFMPEG, "-hide_banner", "-nostdin", "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", str(src), "-vn",
             "-af", f"loudnorm=I={LUFS}:TP={TP}:LRA=11:print_format=json", "-f", "null", "-"], timeout=600)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr.decode("utf-8", "replace"))
    if not m:
        raise RuntimeError(f"loudnorm measure failed: {tail(r.stderr)}")
    return json.loads(m.group(0))


def measure_out(path: Path) -> dict:
    r = run([FFMPEG, "-hide_banner", "-nostdin", "-i", str(path), "-vn", "-af",
             "ebur128=peak=true,silencedetect=noise=-45dB:d=2", "-f", "null", "-"], timeout=600)
    err = r.stderr.decode("utf-8", "replace")
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
    tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", err)
    return {"lufs": float(i[-1]) if i else None, "true_peak": float(tp[-1]) if tp else None,
            "silences": len(re.findall(r"silence_start", err))}


def probe(path: Path) -> dict:
    r = run([FFPROBE, "-v", "error", "-show_entries", "format=duration,size:stream=codec_type,codec_name,width,height,pix_fmt",
             "-of", "json", str(path)], timeout=60)
    return json.loads(r.stdout.decode() or "{}")


def voice_fades(dur: float, first: float, last: float) -> str:
    """Keep both fades outside the selected words, with a little room for cue rounding."""
    lead = min(40, round(first * 1000) - 20)
    tail = min(250, round((dur - last) * 1000) - 40)
    filters = ""
    if lead >= 5:
        filters += f",afade=t=in:d={lead / 1000:.3f}"
    if tail >= 5:
        filters += f",afade=t=out:st={dur - tail / 1000:.3f}:d={tail / 1000:.3f}"
    return filters


def make_short(n: int, m: dict, words: list[dict], src: Path, theme: dict, painter: Painter, out_dir: Path,
               work: Path) -> dict:
    start, end = m["start"], m["end"]
    info0 = probe(src)
    # A final sentence may have less than 350 ms of media after it.
    end = min(end, round(float((info0.get("format") or {}).get("duration") or end), 3))
    dur = round(end - start, 3)
    if not MIN_S <= dur <= MAX_S or start > words[m["wa"]]["s"] or end < words[m["wb"]]["e"]:
        raise ValueError("the available media cannot contain the full sentence in 20-40 s")
    ws = [dict(words[k], s=max(0.0, words[k]["s"] - start), e=max(0.0, words[k]["e"] - start))
          for k in range(m["wa"], m["wb"] + 1)]
    d = work / f"s{n}"
    d.mkdir(parents=True, exist_ok=True)
    vs = next((x for x in info0.get("streams", []) if x.get("codec_type") == "video"), {})
    sw, sh = int(vs.get("width") or 1920), int(vs.get("height") or 1080)
    fh, left, seen = zoom_for(src, start, dur, sw, sh)
    geometry(fh)
    crop = crop_of(fh, sw, sh, left)
    log(f"short {n}: window {FRAME_W}x{fh} from {left:.3f} of the width (content span {seen})")
    # 1. the still layer
    chrome = d / "chrome.png"
    if not painter.shot(chrome_html(theme, m["title"], logo_uri(theme)), chrome):
        raise RuntimeError("the frame layer failed the fa-type gate")
    # 2. the hook card: pop in (0-0.2 s), hold, fade out (1.25-1.55 s)
    hook_items: list[tuple[Path, float]] = []
    steps = [(0.86, 1.0), (0.92, 1.0), (0.96, 1.0), (0.99, 1.0), (1.0, 1.0)]
    for k, (sc, op) in enumerate(steps):
        p = d / f"hook{k}.png"
        if not painter.shot(hook_html(theme, m["hook"], sc, op), p, clip=(W, HOOK_H)):
            raise RuntimeError("the hook card failed the fa-type gate")
        hook_items.append((p, 1 / FPS if k < len(steps) - 1 else 1.42 - 4 / FPS))
    for k, (sc, op) in enumerate(((1.02, 0.55), (1.05, 0.2))):  # a quick exit: no long double image
        p = d / f"hookf{k}.png"
        if not painter.shot(hook_html(theme, m["hook"], sc, op), p, clip=(W, HOOK_H)):
            raise RuntimeError("the hook card failed the fa-type gate")
        hook_items.append((p, 2 / FPS))
    blank = d / "blank.png"
    painter.shot("", blank, clip=(W, CAP_H))
    hook_items.append((blank, 0.1))
    concat_list(hook_items, d / "hook.txt")
    # 3. the captions: one picture per spoken word (its group, the word lit)
    cap_items: list[tuple[Path, float]] = []
    groups = groups_of(ws)
    t = 0.0
    k = 0
    for gi, g in enumerate(groups):
        texts = [clean_word(ws[i]["w"]) if i == g[-1] and not re.search(r"[؟?!]$", ws[i]["w"]) else ws[i]["w"].strip("«»")
                 for i in g]
        for pos, i in enumerate(g):
            s_i = 0.0 if (gi == 0 and pos == 0) else ws[i]["s"]
            if s_i > t + 0.01 and cap_items:
                cap_items[-1] = (cap_items[-1][0], cap_items[-1][1] + (s_i - t))
                t = s_i
            nxt = ws[g[pos + 1]]["s"] if pos + 1 < len(g) else (
                ws[groups[gi + 1][0]]["s"] if gi + 1 < len(groups) else dur)
            if pos + 1 == len(g) and gi + 1 < len(groups):
                nxt = min(nxt, ws[i]["e"] + 0.6)  # a pause: the line stays a moment, then clears
            p = d / f"cap{k:04d}.png"
            if not painter.shot(caption_html(theme, texts, pos), p, clip=(W, CAP_H)):
                raise RuntimeError(f"caption «{' '.join(texts)}» failed the fa-type gate")
            cap_items.append((p, max(1 / FPS, nxt - t)))
            t = max(t, nxt)
            k += 1
        if gi + 1 < len(groups) and ws[groups[gi + 1][0]]["s"] > t + 0.01:
            cap_items.append((blank, ws[groups[gi + 1][0]]["s"] - t))
            t = ws[groups[gi + 1][0]]["s"]
    if t < dur:
        cap_items.append((blank, dur - t + 0.2))
    concat_list(cap_items, d / "caps.txt")
    # 4. the sound: -14 LUFS (measured on this moment, then applied linearly)
    ln = loudness(src, start, dur)
    af = (f"loudnorm=I={LUFS}:TP={TP}:LRA=11:measured_I={ln['input_i']}:measured_TP={ln['input_tp']}:"
          f"measured_LRA={ln['input_lra']}:measured_thresh={ln['input_thresh']}:offset={ln['target_offset']}:"
          f"linear=true:print_format=summary{voice_fades(dur, ws[0]['s'], ws[-1]['e'])},aresample=48000")
    # 5. the picture
    mask = d / "mask.png"
    painter.shot(f'<div style="position:absolute;left:0;top:0;width:{FRAME_W}px;height:{FRAME_H}px;border-radius:26px;background:#fff"></div>',
                 mask, clip=(W, FRAME_H))
    mask_c = d / "mask_c.png"
    r = run([FFMPEG, "-v", "error", "-y", "-i", str(mask), "-vf", f"crop={FRAME_W}:{FRAME_H}:0:0,format=gray", str(mask_c)], timeout=60)
    if r.returncode:
        raise RuntimeError(f"mask: {tail(r.stderr)}")
    fc = (
        f"[0:v]fps={FPS},setsar=1,split=2[a][b];"
        f"[a]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,boxblur=10:3,"
        f"scale={W}:{H}:flags=bicubic,{theme['bg_eq']}[bg];"
        f"[b]{crop}scale={FRAME_W}:{FRAME_H}:flags=lanczos,format=rgba[fg0];[4:v]fps={FPS},format=gray[mk];"
        f"[fg0][mk]alphamerge=shortest=1[fg];"
        f"[bg][fg]overlay={FRAME_X}:{FRAME_Y}:shortest=1[v1];"
        f"[v1][1:v]overlay=0:0[v2];"
        f"color=c={theme['track']}:s={FRAME_W - 120}x8:r={FPS}:d={dur}[tr];color=c={theme['bar']}:s={FRAME_W - 120}x8:r={FPS}:d={dur}[br];"
        f"[tr][br]overlay=x='-{FRAME_W - 120}+{FRAME_W - 120}*t/{dur}':y=0:shortest=1[pb];"
        f"[v2][pb]overlay={FRAME_X + 60}:{BAR_Y}:shortest=1[v3];"
        f"[2:v]fps={FPS},format=rgba[cp];[v3][cp]overlay=0:{CAP_Y}:eof_action=pass[v4];"
        f"[3:v]fps={FPS},format=rgba[hk];[v4][hk]overlay=0:{HOOK_Y}:eof_action=pass,"
        f"format=yuv420p[vout];"
        f"[0:a]{af}[aout]"
    )
    short = out_dir / f"short-{n}.mp4"
    cmd = [FFMPEG, "-hide_banner", "-nostdin", "-loglevel", "error", "-y",
           "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", str(src),
           "-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", str(chrome),
           "-f", "concat", "-safe", "0", "-i", str(d / "caps.txt"),
           "-f", "concat", "-safe", "0", "-i", str(d / "hook.txt"),
           "-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", str(mask_c),
           "-filter_complex", fc, "-map", "[vout]", "-map", "[aout]",
           "-t", f"{dur:.3f}", "-r", str(FPS),
           "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-profile:v", "high", "-pix_fmt", "yuv420p",
           "-threads", "2", "-x264-params", "aq-mode=3",
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", str(short)]
    r = run(["nice", "-n", "12", *cmd], timeout=3600)
    if r.returncode or not short.is_file():
        raise RuntimeError(f"ffmpeg: {tail(r.stderr)}")
    # 6. the checks
    info = probe(short)
    v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), None)
    got_dur = float((info.get("format") or {}).get("duration") or 0)
    size = int((info.get("format") or {}).get("size") or 0)
    meas = measure_out(short)
    problems = []
    if (v.get("width"), v.get("height")) != (W, H) or v.get("codec_name") != "h264":
        problems.append(f"picture {v.get('codec_name')} {v.get('width')}x{v.get('height')}")
    if a is None:
        problems.append("no sound")
    if not MIN_S - 1 / FPS <= got_dur <= MAX_S + 1 / FPS:
        problems.append(f"{got_dur:.1f} s")
    if meas["lufs"] is None or abs(meas["lufs"] - LUFS) > 1.0:
        problems.append(f"loudness {meas['lufs']} LUFS")
    if meas["silences"]:
        problems.append(f"{meas['silences']} silence(s) over 2 s")
    if size > 90 * 1024 * 1024:
        problems.append(f"{size / 1e6:.0f} MB")
    # 7. the cover: the moment's own picture in the Short's frame with its hook card, no captions (a
    #    lossless still, then one JPEG of at most 2 MB)
    cover, still = out_dir / f"cover-{n}.jpg", d / "cover.png"
    hold = d / f"hook{len(steps) - 1}.png"
    cfc = (f"[0:v]setsar=1,split=2[a][b];[a]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,"
           f"boxblur=10:3,scale={W}:{H}:flags=bicubic,{theme['bg_eq']}[bg];"
           f"[b]{crop}scale={FRAME_W}:{FRAME_H}:flags=lanczos,format=rgba[fg0];[3:v]format=gray[mk];[fg0][mk]alphamerge[fg];"
           f"[bg][fg]overlay={FRAME_X}:{FRAME_Y}[v1];[v1][1:v]overlay=0:0[v2];[v2][2:v]overlay=0:{HOOK_Y},format=rgb24[vout]")
    r = run([FFMPEG, "-v", "error", "-y", "-ss", f"{start + 0.9:.3f}", "-i", str(src), "-i", str(chrome), "-i", str(hold),
             "-i", str(mask_c), "-filter_complex", cfc, "-map", "[vout]", "-frames:v", "1", str(still)], timeout=180)
    if r.returncode or not still.is_file():
        problems.append(f"cover: {tail(r.stderr)}")
    else:
        for q in (2, 3, 5):
            r = run([FFMPEG, "-v", "error", "-y", "-i", str(still), "-q:v", str(q), "-pix_fmt", "yuvj444p", str(cover)],
                    timeout=120)
            if r.returncode == 0 and cover.is_file() and cover.stat().st_size <= 2 * 1024 * 1024:
                break
        else:
            problems.append("cover over 2 MB")
    return {"n": n, "file": str(short), "cover": str(cover), "start": start, "end": end, "duration": round(got_dur, 2),
            "hook": m["hook"], "title": m["title"], "source": m.get("source", "spec"),
            "text": " ".join(w["w"] for w in ws), "lufs": meas["lufs"], "true_peak": meas["true_peak"],
            "size": size, "captions": k, "window": [FRAME_W, fh], "margins": seen, "problems": problems,
            "ok": not problems}


def load_moments(spec: dict) -> list[dict]:
    if spec.get("moments"):
        return [dict(m, source=m.get("source", "spec")) for m in spec["moments"]]
    p = spec.get("shorts")
    if p and Path(p).is_file():
        try:
            got = json.loads(Path(p).read_text("utf-8"))
            items = got.get("shorts") if isinstance(got, dict) else got
            return [dict(m, source="session") for m in items or [] if isinstance(m, dict)]
        except (OSError, ValueError):
            log("shorts.json unreadable: the moments are chosen here")
    return []


def main() -> int:
    spec = json.loads(Path(sys.argv[1]).read_text("utf-8"))
    theme = THEMES[spec["channel"]]
    src, out_dir = Path(spec["video"]), Path(spec["out"])
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = json.loads(Path(spec["meta"]).read_text("utf-8")) if spec.get("meta") else {}
    words = words_of(srt_cues(Path(spec["srt"])))
    sents = sentences(words)
    dur = float(meta.get("duration") or (words[-1]["e"] if words else 0))
    chapters = meta.get("chapters") or []
    wanted = load_moments(spec)
    moments = [x for x in (snap(m, words, sents) for m in wanted) if x]
    if len(moments) < len(wanted):
        log(f"{len(wanted) - len(moments)} given moment(s) do not fit whole sentences of 20-40 s: left out")
    if len(moments) < 3 and not spec.get("moments"):  # (moments given by hand: exactly those)
        log(f"{len(moments)} of {len(wanted)} given moments fit whole sentences of 20-40 s: the rest chosen here")
        extra = pick(sents, dur, chapters, n=4)
        for m in extra:
            if len(moments) >= 4:
                break
            mm = snap(m, words, sents)
            if mm and all(mm["end"] <= x["start"] or mm["start"] >= x["end"] for x in moments):
                moments.append(mm)
    moments = sorted(moments, key=lambda m: m["start"])[:4]
    for m in moments:
        m["hook"] = " ".join(str(m.get("hook") or "").split())[:70] or " ".join(
            words[k]["w"] for k in range(m["wa"], min(m["wb"] + 1, m["wa"] + 7)))
        m["title"] = " ".join(str(m.get("title") or m["hook"]).split())[:80]
    lint = [f"{m['hook']}: {p}" for m in moments for p in fatype.lint(fatype.normalize(m["hook"]))
            if not LATIN_RUN.search(m["hook"])]
    if lint:
        log(f"lint (fixed by normalize): {lint[:3]}")
    work = Path(tempfile.mkdtemp(prefix="ytshorts-", dir=str(out_dir)))
    painter = Painter(theme)
    results = []
    try:
        for n, m in enumerate(moments, 1):
            painter.problems = []
            try:
                res = make_short(n, m, words, src, theme, painter, out_dir, work)
            except (RuntimeError, ValueError, OSError, subprocess.TimeoutExpired) as e:
                res = {"n": n, "start": m["start"], "end": m["end"], "hook": m["hook"], "title": m["title"],
                       "ok": False, "problems": [str(e)[:300]] + painter.problems[-5:]}
            results.append(res)
            log(json.dumps({k: res.get(k) for k in ("n", "ok", "duration", "lufs", "hook", "problems")}, ensure_ascii=False))
    finally:
        painter.close()
        shutil.rmtree(work, ignore_errors=True)
    (out_dir / "result.json").write_text(json.dumps({"shorts": results}, ensure_ascii=False, indent=1), "utf-8")
    ok = sum(1 for r in results if r.get("ok"))
    log(f"RESULT {ok} of {len(results)} Shorts made")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())

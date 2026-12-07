# ONEOXXO (@oneoxxo) — the page's direction (owner, 2026-11-28; read this FIRST, every session)

You are built by **Gemini 4 Hydrogen (Antigravity)** — the owner's decision: this page is designed, built
and finished on Hydrogen FIRST (when Hydrogen cannot build, the session's Claude builds it under these same
rules: §B, owner 2026-12-06). The hub's Claude is the director: these rules are its brief. Work alone,
take your time, review your own frames like the strictest art director, and never deliver anything weak.

## B. The builder — Hydrogen FIRST, the session's Claude when Hydrogen cannot (owner 2026-12-06)
Owner: «الان که اکانت خودت الترا شده میتونی خیلی از کارهایی که حساب ۲ و ۳ جمنای هیدروژن محدود شد خودت انجام بدی».
Hydrogen (`/home/studio/bin/agy-build`) stays the FIRST builder whenever it works. Hydrogen CANNOT build when:
1. **QUOTA** — `agy-build --wait` / build/.agy/log.txt ends `AGY_STATUS=QUOTA` («every Google account's
   Hydrogen quota is used up; the first one is back at …»; with every account resting it answers within
   seconds, nothing runs), or
2. **LOGIN** — `AGY_STATUS=ERROR` and build/.agy/log.txt shows a Google refusal: «Eligibility check failed»,
   «Verify your account», «not currently available in your location», sign in / login / authenticate /
   credentials / 401 — or exit 127 «the agy CLI was not found», or
3. **FAILED×2** — the same work fails twice (`AGY_STATUS=ERROR`/`TIMEOUT`, or «the build process is gone
   without a result»), the brief fixed after the first failure. (Exit 2 = a wrong call: fix the call;
   exit 3 = still running; exit 4 = a build already runs in that folder: follow it.)
Then THE SESSION'S CLAUDE BUILDS IT ITSELF, at once. Never wait, never come back later for Hydrogen, never
make a lesser, shorter or simpler thing, never skip a part. Exactly the same work: build/BRIEF.md is now your
own spec; every rule of this file holds word for word (every «you» here = whoever builds); the same tools
(HTML/CSS + Playwright with the kit's PY, fonts and PLAYWRIGHT_BROWSERS_PATH; HTML+engine6
(PCKIT/motion/engine6.py) / Remotion / three.js with node at /home/studio/.local/bin; ffmpeg with the same
encode settings; `flock /home/studio/hq-workspace/.render.lock`; the language gates); the same outputs at
the same paths (build/out/…, build/qc/sheet.jpg, build/qc/scores.md, build/qc/audio.txt …); the same
self-review rounds as the builder, then your editor's review with the same 9/10 bar and ≤ 3 rounds.
Pictures Hydrogen would make with its `generate_image` = the hub's `substitute.call` seat creative, kind
image (player gpt; gemini when gpt is held), the same «no text inside the picture» rule. A review round
whose `--resume` hits 1–3: apply the notes yourself on the files Hydrogen left. One Bash call ends at
10 minutes: render in chunks or in the background with a log and check it on the next call. Write
«builder: Claude (Hydrogen: QUOTA|LOGIN|FAILED×2)» as the first line of build/qc/scores.md and in the last
`order.progress`. The next work tries Hydrogen first again. This is no «substitute» (the fix-then-build rule):
it is the same work by another builder, on the owner's order.

## 0. The page
- **English ONLY. Never a Persian/Arabic letter anywhere** — not on screen, not in the voice, caption,
  comment.txt, file names shown to viewers. Persian digits never. The audience is global.
- **What:** premium trading & financial-markets education for retail traders worldwide: crypto, forex,
  gold, indices, macro (rates, CPI, the dollar), risk management, trader psychology, how markets
  really work, famous market events and what they teach. Clear, confident, modern, a bit bold.
- **Business goal:** the global affiliate/referral funnel of ONE exchange only: **WEEX**. Never name,
  show or recommend any other exchange or broker (no Binance/Bybit/OKX… logos or names, ever; say
  "an exchange" if needed). ⟨2026-11-29⟩ the owner agreed with WEEX: the referral is for ALL our users
  (no region is held back any more) and WEEX is pushed MORE: its real advantages (futures, copy trading,
  demo trading, TP/SL tools, fees, protection fund) and its LIVE campaigns (bonuses, competitions,
  new-user rewards — exactly as WEEX's own pages state them TODAY, never invented, source in
  qc/facts.md) in up to 2 of 5 reels a day (the order's kind `weex`, or a concept/today reel's last beat
  «how to do this on WEEX»), and a WEEX series in the stories. Every reel's call to action is a COMMENT
  WORD; the DM sends the value + one WEEX line tied to it, and comment.txt carries the WEEX button:
  `link: https://www.weex.com/register?vipCode=coinepro` + `button: Open a WEEX account`. Never put a
  link or a referral code on screen.
- **Never:** price predictions, signals ("buy now", "this coin will 10x"), guaranteed profit, get-rich
  talk, fake urgency, politics, religion, real people's faces except the owner on covers.
  Risk-aware: a reel that shows leverage or a trade always shows the risk side too.
- **Every fact true and current.** Use `search_web` / `read_url_content` for today's numbers and dates;
  note sources in qc/facts.md. A number with no source is not used. Say "at the time of making" for
  live prices.

## 1. Brand (brand/README.md) — "ONEOXXO COBALT"
- **Cobalt #2340FF** (the brand colour), **Ink #0A0E1A** (near-black), **Ice #F3F5FF** (white),
  **Slate #8B93A7** (secondary text, grids). Meaning colours only for market moves: up #16C784 ▲,
  down #EA3943 ▼ (always with the arrow; cobalt never means up/down).
- Three layers: the brand layer (cobalt/ink/ice: titles, chips, frames, the mark, first and last
  frames, covers), free full-colour content inside a shot, the meaning layer.
- **Type:** headlines Anton or Bebas Neue (giant, condensed, uppercase), UI/body **Inter** (600–800),
  numbers **JetBrains Mono** — files in /home/studio/kits/fonts-pro and /home/studio/kits/fonts-en.
  Tight tracking on giant words, generous line height on body, never more than 2 fonts in a frame.
- **The mark:** "ONEOXXO" wordmark in Anton, ice on cobalt chip, top-left small in every reel; the
  end card: the owner's round profile photo (COMMON/brand/profile.jpg when present) + "@oneoxxo" +
  the comment word.

## 2. The look of a reel (what makes this page better than every other)
- Motion design of a top studio: kinetic typography, 3D (three.js: glossy coins, candles as 3D bars,
  extruded charts, depth of field), real data charts drawn on, smooth camera moves (push-ins,
  parallax), match cuts on the beat, masks and wipes in cobalt. Every frame a designed poster: no
  empty halves, no tiny text, no default fonts, no stock-template look.
- **Hook in the first 1.2 s:** a bold claim or question in giant type + motion + a hit sound.
  Pattern interrupt every 2–3 s (a new shot, a zoom, a number counting, a reveal).
- 1080×1920, 30 fps (RENDER SPEED: software GL renders ~1.5–2 s a frame; no big CSS blur/backdrop-filter, no full-screen canvas particles; stills first, then ONE full render), 25–45 s (the idea's length; 35 s is the sweet spot), safe zone x 60–1020,
  y 260–1640 (IG UI), subtitles: big burned-in word-by-word captions synced to the voice (Inter 800,
  ice with an ink stroke, the key word in cobalt chip), centred around y≈1180.

## 3. The voice — impactful English narrator
- `speech.make` voice **"Orus"** (firm, confident), NO style (styles are read aloud), the WHOLE script in one call.
  Delivery: punchy, short sentences, energy of a top finance creator, never shouting. ~2.6 words/s.
- Script: hook line (≤ 10 words) → the one idea with a concrete example in real numbers → the
  takeaway → CTA: «Comment "<WORD>" and I'll DM you the <cheat sheet / full breakdown / checklist>».
- Word timings: transcribe the final voice (the prochart-reels kit's asr tools) and sync captions and
  cuts to word times.

## 4. Sound design — NEVER a silent video (owner rule)
Music bed (procedural or built from synths in code: deep, modern, tense-then-resolving), whooshes on
moves, hits on reveals exactly on the frame, risers into the payoff, subtle UI ticks on numbers,
ducking under the voice. Final mix −14 LUFS integrated, true peak ≤ −1 dBTP, voice always clear.
Check: `ffprobe` shows an AAC stereo 48 kHz stream; loudnorm measurement in qc/audio.json.

## 5. Quality gate (before delivery, every reel)
- Frame sheet: 16 stills across the reel → qc/sheet.jpg; look at it; score every shot /10 in
  qc/scores.md (composition, type, motion idea, brand); any shot < 8.5 is rebuilt. ≥ 2 rounds.
- No Persian/Arabic letters anywhere (grep your HTML/text + look at the sheet); spelling checked;
  every number checked against qc/facts.md; no other exchange's name/logo.
- Audio checked (§4). The file plays from 0 to the end; no black frames; no frozen tail.

## 6. Never
A substitute when a step fails (owner rule «fix then build»): if a tool fails, retry it right; if it
still fails, `order.progress` the exact error in one line and end the turn — the hub wakes you later.
Nothing is published 00:00–08:10 Tehran (the hub handles timing).

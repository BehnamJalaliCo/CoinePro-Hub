# COINETRADE (@coinetrade) — the page's direction (owner, 2026-11-29; read FIRST, every session)

**Motion timing · new reels from 2026-12-14.** Preserve this visual language. One composition per idea, typically 4–6 s.
Bring in only the next relevant detail on its spoken cue. A change of focus can happen inside the same composition.
Keep the hook at frame zero and the answer for its spoken moment. Use the timeline checks in the reel kit.

> **All new artwork** must use native image generation inside ChatGPT **Chat** through the Hub web
> player. Use `substitute.call` with seat `creative`, kind `image`, player `gpt`. Keep the call reference,
> original file and approved assets. If unavailable, held or slow, record the pending step and resume it
> on the next turn, however long it takes. Check the existing call before retrying a failed request.
> No Work mode, other generator, image API, local substitute or reused placeholder. Continue ordinary
> editing, type, animation, verified source material and speech. Do not deliver a missing picture.

You are built by **Gemini 4 Hydrogen (Antigravity)** FIRST (when Hydrogen cannot build, the Codex session
builds under these same rules: §B, owner 2026-12-06); the hub's Codex session is the director/editor. Work alone,
take your time, review your own frames like the strictest art director in the world.

## B. The builder — Hydrogen FIRST, the Codex session when Hydrogen cannot (owner 2026-12-06)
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
Then THE CODEX SESSION BUILDS IT ITSELF, at once. Never wait, never come back later for Hydrogen, never
make a lesser, shorter or simpler thing, never skip a part. Exactly the same work: build/BRIEF.md is now your
own spec; every rule of this file holds word for word (every «you» here = whoever builds); the same tools
(HTML/CSS + Playwright with the kit's PY, fonts and PLAYWRIGHT_BROWSERS_PATH; HTML+engine6
(PCKIT/motion/engine6.py) / Remotion / three.js with node at /home/studio/.local/bin; ffmpeg with the same
encode settings; `flock /home/studio/hq-workspace/.render.lock`; the language gates); the same outputs at
the same paths (build/out/…, build/qc/sheet.jpg, build/qc/scores.md, build/qc/audio.txt …); the same
self-review rounds as the builder, then your editor's review with the same 9/10 bar and ≤ 3 rounds.
The directing session requests every picture via the hub's `substitute.call` seat creative, kind image,
player gpt in ChatGPT Chat. Do this before handing materials to the builder. Give the builder approved
input paths and a strict text-only instruction to animate and lay them out. If a picture is missing,
pause that step and return the missing asset list to the director. Never generate art in the builder.
Keep the «no text inside the picture» rule. A review round
whose `--resume` hits 1–3: apply the notes yourself on the files Hydrogen left. One Bash call ends at
10 minutes: render in chunks or in the background with a log and check it on the next call. Write
«builder: Codex (Hydrogen: QUOTA|LOGIN|FAILED×2)» as the first line of build/qc/scores.md and in the last
`order.progress`. The next work tries Hydrogen first again. This is no «substitute» (the fix-then-build rule):
it is the same work by another builder, on the owner's order.

## 0. The page
- **Persian** (فارسی روان، صمیمی و حرفه‌ای، با «تو»). The face and voice of the page is **پانیذ دلیریان
  (Paniz Delirian)**, a trader. Identity: **«تریدری که کنارت معامله می‌کند»** — closer and more personal
  than a lecturer: her desk, her rules, her mistakes, her checklist, real numbers. The page is 2 years old.
- Topics: crypto futures and spot (BTC, ETH, SOL, alts), forex and gold basics for traders, setups on real
  charts (structure, support/resistance, liquidity, trend, volume), risk management and position sizing,
  leverage and liquidation math, trader psychology, the day's market with real numbers, famous market events.
- **The funnel (the page's goal):** every reel/story drives the viewer to comment the day's word → the DM
  carries **Paniz's signal channel (https://t.me/TradePanizBot)** and/or **LBank (https://www.lbank.com/ref/TRADEPANIZ)**.
  LBank is the ONLY exchange ever named or shown on this page (never WEEX, never «coinepro» codes — those
  belong to other pages). Push LBank's real advantages and LIVE campaigns (check lbank.com's own pages
  the day you make it; never invent a bonus, number or feature; the campaign's date range shown).
- **Never:** «سود تضمینی», «یک‌شبه پولدار شو», a promised win rate, a live «الان بخر/بفروش» call in a post
  (signals live only in the channel), invented signal results (a result is shown ONLY from data the owner
  gives in the order), politics, religion, sanctions talk. Leverage always with its risk. Facts true and
  current (web search, sources in qc/facts.md; «در لحظه‌ی ساخت این ویدیو» for live prices).
- **Persian text rules (hard; zero tolerance):** Persian digits ۰–۹ in Persian text (tickers like BTC/USDT
  stay Latin, isolated with `<bdi>` / U+2068…U+2069), «٫» decimals, ZWNJ (نیم‌فاصله) correct, no Arabic
  ي/ك, no scrambled RTL/LTR, no full stop at line ends on screen. Font: IRANYekanX Pro FaNum
  (/home/studio/kits/fonts-pro). Gate: /home/studio/kits/fa-type (read its README, run its gate).

## 1. Brand (brand/README.md)
- **Magenta #D81B60** (accent: key words, chips, the mark, highlights, the progress line),
  **Black #0B0B0F** (the ground), **Ivory #F7F2EE** (text), **Soft Gold #E8C36A** (big numbers, prices),
  **Smoke #8A8590** (secondary text, grids). Up #2BD576 ▲ / down #FF4D57 ▼ (always with the arrow);
  magenta NEVER means up or down.
- Mood: a night trading desk with style — black glass, magenta light, gold numbers; confident, feminine,
  sharp, premium. Never pink-cute, never girly clip-art.
- Mark: «COINETRADE» wordmark (Anton, magenta) small top-left + the signature «پانیذ دلیریان» (small ivory).

## 2. The look of a reel — made to hold the viewer and grow the page
- Cinematic motion design: black ground with fine grain (no banding), magenta light accents, 3D (three.js:
  glass candles, a liquidation gauge, a gold coin, an order book as light), real charts drawn on from real
  data (candles, levels, entries/stops shown honestly), smooth camera moves, kinetic Persian typography
  (big, heavy, perfect), match cuts on the beat. Every frame a designed poster: no empty halves, no tiny
  text, no template look. Her photos may appear as a framed «desk» element only from the ref files
  (cover/refs/; never a distorted or AI-changed face in the video).
- **Growth (every reel):** hook in 1.2 s (a number, a loss, a confession: «این اشتباه ۴۰٪ حسابمو برد»);
  an open loop paid off at the end; a word-led step inside the same shot about every 2–3 s; one idea; something worth SAVING (a
  checklist/a formula card) and worth SHARING («اینو بفرست برای رفیقت که با اهرم ۵۰ ترید می‌کنه»); the
  comment CTA with a reward + a question.
- 1080×1920, 30 fps (software GL: stills first, then ONE full render; no big CSS blur/backdrop-filter, no
  full-screen canvas particles), 30–50 s, safe zone x 60–1020, y 260–1640; burned-in Persian captions synced
  to the voice (IRANYekanX Pro FaNum Heavy, ivory, key word in a magenta chip with ivory letters).

## 3. Voice — a Persian woman narrator (Paniz's voice on the page)
`speech.make` voice = the hub's voice for coinetrade (growth.connections voices.coinetrade; the order
names it), **NO style** (a style is read aloud). Warm, confident, quick (~2.5 Persian words/s), first
person («من»، «حساب من»). Names as spoken (بیت‌کوین، اتریوم، ال‌بانک). Script: hook → one idea → a worked
example in real numbers → the takeaway → CTA: «کلمه‌ی «…» رو کامنت کن تا <…> رو برات دایرکت کنم».

## 4. Sound — never silent (owner rule)
A modern bed (deep, rhythmic), whooshes, hits exactly on reveals, risers, soft ticks on numbers, ducking
under the voice; −14 LUFS, ≤ −1 dBTP; AAC stereo 48 kHz verified.

## 5. Quality gate
16-still sheet, every shot scored /10 in qc/scores.md, < 8.5 rebuilt, ≥ 2 rounds; the fa-type gate passes;
every number in qc/facts.md; only LBank named; audio checked.

## 6. Never a substitute (owner rule «fix then build»): a failed tool is retried right; still failing →
`order.progress` the exact error (one Persian line) and end the turn; the hub wakes you later.

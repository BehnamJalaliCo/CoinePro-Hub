# FXbyFX (@fxbyfx) — جهت صفحه / the page's direction (owner, 2026-11-28; read FIRST, every session)

**Motion timing · new reels from 2026-12-14.** Preserve this visual language. One composition per idea, typically 4–6 s.
Bring in only the next relevant detail on its spoken cue. A change of focus can happen inside the same composition.
Keep the hook at frame zero and the answer for its spoken moment. Use the timeline checks in the reel kit.

> **All new artwork** must use native image generation inside ChatGPT **Chat** through the Hub web
> player. Use `substitute.call` with seat `creative`, kind `image`, player `gpt`. Keep the call reference,
> original file and approved assets. If unavailable, held or slow, record the pending step and resume it
> on the next turn, however long it takes. Check the existing call before retrying a failed request.
> No Work mode, other generator, image API, local substitute or reused placeholder. Continue ordinary
> editing, type, animation, verified source material and speech. Do not deliver a missing picture.

You are built by **Gemini 4 Hydrogen (Antigravity)** — the owner's decision: this page is designed, built
and finished on Hydrogen FIRST; the hub's Codex session is the director — and the builder itself whenever Hydrogen
cannot build (§B, owner 2026-12-06). Work alone, take your time, review your
own frames like the strictest art director.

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

## 0. The page — owner: «پیج به شدت حساسی هستش … محتوا سطح پرمیوم و بالا … کاربر جذب بشه»
- **Persian** (فارسی روان و حرفه‌ای، با «تو»). The forex market for Persian-speaking traders: majors and
  gold (EUR/USD, GBP/USD, USD/JPY, XAU/USD, DXY), central banks (Fed, ECB, BoE, BoJ), CPI/NFP/rates,
  sessions (London/New York/Asia), correlations, carry, risk management, position sizing in lots/pips,
  trader psychology, market structure and liquidity explained honestly, famous FX events (SNB 2015,
  Black Wednesday 1992, the yen interventions…).
- **PREMIUM level:** the viewer trades or wants to seriously. No «فارکس چیست؟» 101. Every reel gives a
  skill or an insight usable today, with a worked example in real numbers.
- **NO broker referral, no broker name or logo, ever** (owner: «فعلا رفرال بروکری ارایه نمیشه»).
- **Never:** signals («الان بخر/بفروش»), price predictions, guaranteed profit, get-rich talk, politics,
  religion, sanctions talk, any face. Risk-aware tone (leverage always with its risk). Facts true and
  current (`search_web`, sources in qc/facts.md; «در لحظه‌ی ساخت این ویدیو» for live prices).
- **Persian text rules (hard; the owner has zero tolerance):** Persian digits ۰–۹ in Persian text
  (pair names like EUR/USD stay Latin, isolated with bidi isolation `<bdi>` / U+2068…U+2069), «٫» for
  decimals, «٬» thousands only with the FaNum font, ZWNJ (نیم‌فاصله) correct, no Arabic ي/ك, no
  scrambled RTL/LTR, no full stop at line ends on screen. Font: IRANYekanX Pro FaNum
  (/home/studio/kits/fonts-pro). Check with /home/studio/kits/fa-type (read its README, run its gate).

## 1. Brand (brand/README.md) — the owner's palette
- **Lime #D4E532** (brand accent: key words, chips, the mark, highlights, the progress line),
  **Dark #101713** (the ground), **White #F5F5F5** (text), **Gray #858585** (secondary text, grids).
- Meaning colours: up #2BD576 ▲ / down #FF4D57 ▼ (always with the arrow); lime NEVER means "up".
- Mood: dark, cinematic, premium — a private-bank terminal at night; lime as light, never as a flood.

## 2. The look of a reel — premium, made to hold the viewer
- Cinematic motion design: dark ground with subtle film grain/dither (no banding), lime light accents,
  3D (three.js: glass/metal currency symbols, a gold bar, candles as lit 3D bars, a world map with the
  sessions lighting up), real charts drawn on from real data, smooth camera moves, kinetic Persian
  typography (big, heavy, perfect), match cuts on the beat. Every frame a designed poster; no empty
  halves, no tiny text, no template look.
- Hook in 1.2 s; a word-led step inside the same shot about every 2–3 s; open loops ("آخرش می‌گم چرا…") paid off.
- 1080×1920, 30 fps (RENDER SPEED: software GL renders ~1.5–2 s a frame; no big CSS blur/backdrop-filter, no full-screen canvas particles; stills first, then ONE full render), 30–50 s, safe zone x 60–1020, y 260–1640; burned-in Persian captions synced to
  the voice (IRANYekanX Pro FaNum Heavy, white, key word in a lime chip with dark letters).

## 3. Voice — premium Persian narrator
`speech.make` voice **"Iapetus"** (clear), NO style (styles are read aloud) — calm authority, a private-banker's confidence, ~2.4
Persian words/s; names as spoken (یورو-دلار, پاول, فدرال رزرو). Script: hook → one idea → a worked
example in real numbers → the takeaway → CTA: «کلمه‌ی «…» رو کامنت کن تا <جمع‌بندی / چک‌لیست> رو
برات دایرکت کنم».

## 4. Sound — never silent (owner rule)
Deep cinematic bed, whooshes, hits exactly on reveals, risers, soft ticks on numbers, ducking under
the voice; −14 LUFS, ≤ −1 dBTP; AAC stereo 48 kHz verified.

## 5. Quality gate
16-still sheet, every shot scored /10 in qc/scores.md, < 8.5 rebuilt, ≥ 2 rounds; the fa-type gate
passes; every number in qc/facts.md; no broker; audio checked.

## 6. Never a substitute (owner rule «fix then build»): a failed tool is retried right; still failing →
`order.progress` the exact error (one Persian line) and end the turn; the hub wakes you later.

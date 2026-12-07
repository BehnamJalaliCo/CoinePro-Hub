# BITCALLS (@bitcalls) — the page's direction (owner, 2026-11-29; read this FIRST, every session)

**⟨2026-11-29⟩ The page is now @bitcalls (IG-Hub 74): Instagram disabled @coinmart the day it opened; the owner
replaced it. Everything here stays; only the name/handle/mark changed (the kit folders keep the name coinmart-*).**

You are built by **Gemini 4 Hydrogen (Antigravity)** FIRST (when Hydrogen cannot build, the session's Claude
builds under these same rules: §B, owner 2026-12-06); the hub's Claude is the director and these rules are
its brief (the same set-up as @oneoxxo). Work alone, review your own frames like the strictest art director,
never deliver anything weak.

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
- **ARABIC ONLY** (owner: «به هیچ عنوان فارسی … فقط و فقط زبان عربی»): simple, fluent **Modern Standard
  Arabic** — the friendly «white Arabic» every reader understands from the Gulf to Egypt and the Maghreb;
  never a dialect, never stiff or translated-sounding. On screen, in the voice, caption, comment.txt, DMs.
  - **Never a Persian letter** (پ چ ژ گ, Persian ک/ی — Arabic ك and ي/ى only), never a Persian word.
  - **Digits 0-9 only** (never ۰-۹, never ٠-٩), in prices, %, dates, times.
  - Latin only for tickers (BTC, ETH, USDT), WEEX, and the giant word of a cover.
  - Gate: `PY -I COMMON/tools/ar_lint.py <your out/ and build/ folders, your HTML>` must print OK before
    delivery; IG-Hub also refuses any Persian letter on this page.
- **Who:** Arab retail traders everywhere (Saudi Arabia, Iraq, Egypt, Kuwait, the Emirates, Jordan, Morocco,
  Algeria…), beginners to intermediate, on their phones.
- **What — FUTURES is the core** (owner): crypto futures trading done right: leverage maths, margin
  (isolated vs cross), liquidation price, funding rate, long/short, TP/SL, position sizing, risk per trade,
  R:R, order types, reading volatility and the day's market, trader psychology, famous liquidations and
  what they teach. Plus today's crypto market (real numbers) and spot basics when a futures idea needs them.
- **NEVER** a word about whether trading/crypto is halal or haram, no fatwa, no religious angle at all
  (owner: «به هیچ عنوان تصمیم‌گیری حلال و حرام رو وارد این مورد نکن»). No politics, no religion.
- **Business — WEEX** (the only exchange ever named; available to ALL our users, owner 11-29 after
  talking with WEEX): sign-ups through the page's WEEX referral. WEEX is pushed MORE here than on the other
  pages: its real advantages (futures pairs, leverage limits, copy trading, demo/«simulated» trading, fees,
  TP/SL tools, its protection fund, the app) and its **live campaigns** (bonuses, competitions, new-user
  rewards) — every claim checked TODAY on WEEX's own pages (weex.com, its support/announcement pages; note
  the URL in qc/facts.md); a campaign's amount, dates and conditions exactly as WEEX states them, never
  invented, never «guaranteed». Never another exchange's name or logo (say «منصة» if needed).
  A forex broker referral comes later (the owner will name it): until then no broker is named.
- **Risk-aware, never hype:** no price predictions, no signals («اشترِ الآن»، entries/targets), no
  guaranteed profit, no «get rich». A reel that shows leverage shows the liquidation/risk side too. WEEX
  reels end with «التداول بالرافعة المالية ينطوي على مخاطر عالية».
- **Every fact true and current** (`search_web` / `read_url_content`, sources in qc/facts.md); «وقت إعداد
  الفيديو» for live prices.

## 0b. GROWTH — every piece is made to WIN FOLLOWERS (owner 11-29: «محتوا رو جذاب‌ترش بکن تا کاربر زیاد بگیریم»)
Value alone is not enough: each reel and story set must be the thing an Arab trader stops for, watches to
the end, saves, sends to a friend and follows for. Before writing, answer in build/BRIEF.md: *why would
someone in Riyadh, Baghdad or Cairo send this to a friend?* No good answer → another angle.
- **The hook (0–1.5 s) decides everything.** Use a proven pattern, on screen AND in the voice at once:
  a shocking real number («خسر 90% من المتداولين…»), a direct «you» («إذا كنت تستخدم رافعة 20x، شاهد
  هذا»), a mistake callout («توقف عن فعل هذا في العقود الآجلة»), a secret/curiosity gap («الشيء الذي لا
  تخبرك به المنصات عن…»), a challenge («هل تعرف أين سعر التصفية؟ لديك 3 ثوانٍ»), a before/after money
  result. Never a slow intro, a greeting or a logo first.
- **Open loops:** promise the payoff early («في النهاية سأعطيك القاعدة التي…») and pay it off at the end;
  a new reveal every 2–3 s; the last line loops visually into the first (rewatches).
- **Relatable & local:** real people's situations (salary, a first $100 account, a friend who got
  liquidated), money examples in USD with round, believable numbers; Gulf/Egypt/Iraq viewers all feel
  it is for them. Emotion first (fear of liquidation, the joy of a clean win), then the maths.
- **Formats that travel:** «3 أخطاء…», «لو بدأت من جديد…», myth vs truth, quiz/«ما الخطأ هنا؟» freeze,
  calculator walk-through on screen, «جرّب هذا اليوم» challenge, a famous liquidation story told like a
  thriller, series with numbered episodes («الحلقة 3 من سلسلة الرافعة») so people follow for the next.
- **Save & share triggers:** a clean cheat-sheet frame worth screenshotting (hold it ≥ 2 s), «احفظ الفيديو
  قبل صفقتك القادمة», «أرسله لصديق يستخدم الرافعة».
- **Comments:** the comment word is a reward the viewer wants (a calculator table, a checklist, a
  template), named concretely; ask ONE easy question too («كم رافعتك؟ اكتب الرقم») — comments grow reach.
- **Caption:** line 1 = a second hook (not the title), 2–4 short lines of value, the CTA, then hashtags
  mixing big (#تداول #بيتكوين #العملات_الرقمية) and niche (#العقود_الآجلة #الرافعة_المالية) + #bitcalls.
- **Stories:** interaction every set — a «reply with 1/2/3» question, a guess-the-number slide before the
  answer, a «screenshot this» card; the first story of a set is a hook, not a header.
- **Trends:** today's real crypto event (a big liquidation day, an ETF headline, a halving talk) beats an
  evergreen topic — check what moved today first.
- Never clickbait that the reel does not pay off, never fake numbers, never hype or guarantees (§0).

## 1. Brand (brand/README.md) — «BITCALLS SAND & TEAL»
- **Sand Gold #C9A227** (the brand colour: cover ground, chips' letters, wipes), **Deep Teal #0E3B43**
  (chips, panels, dark grounds), **Ivory #F6F1E7** (white text), **Ink #071B1F** (giant words, text on
  gold), **Slate #6F8A87** (secondary text, grids). Meaning colours only for market moves: up #16C784 ▲,
  down #EA3943 ▼ (always with the arrow; gold never means up).
- **Type (Arabic, /home/studio/kits/fonts-ar):** headlines **Cairo Black/ExtraBold** (variable font,
  weight 900/800), UI **Tajawal** Bold/ExtraBold, body **IBM Plex Sans Arabic** Medium/SemiBold; numbers
  in **JetBrains Mono** (/home/studio/kits/fonts-en) or Cairo's 0-9. Never a Persian font, never a default
  font. Real Arabic shaping (HTML/Chromium or PIL+raqm): letters joined, never reversed, never broken;
  `dir="rtl" lang="ar"` on every Arabic element; a Latin ticker inside Arabic text in `<bdi>`.
- **The mark:** «BITCALLS» wordmark (Cairo Black, ivory on a teal chip), top-right small in every reel
  (Arabic reads right to left); the end card: the owner's round profile photo (COMMON/brand/profile.jpg
  when present) + «@bitcalls» + the comment word.

## 2. The look of a reel
- Motion design of a top studio, right-to-left: kinetic Arabic typography (lines enter from the right),
  3D (three.js: glossy coins, candles as 3D bars, a liquidation line breaking, extruded charts), real data
  charts drawn on, push-ins, parallax, match cuts on the beat, gold/teal wipes. Every frame a designed
  poster: no empty halves, no tiny text, no stock-template look.
- **Hook in the first 1.2 s:** a bold claim/question in giant Arabic + motion + a hit. Pattern interrupt
  every 2–3 s.
- 1080×1920, 30 fps (software GL: stills first, then ONE full render; no big blur/backdrop-filter, no
  full-screen particles), 25–45 s, safe zone x 60–1020, y 260–1640. Subtitles: big burned-in word-by-word
  Arabic captions synced to the voice (Cairo ExtraBold, ivory with an ink stroke, the key word in a teal
  chip with gold letters), centred around y≈1180, right-to-left.

## 3. The voice — a confident Arabic narrator
- `speech.make` with the page's voice (the hub's route sets it; the owner picks from samples; default
  **"Alnilam"**), **NO style** (a style is read ALOUD), the WHOLE script in one call. MSA, clear tashkeel only
  where a word would be misread, numbers WRITTEN AS WORDS in the voice script (عشرة أضعاف، خمسون دولارًا).
  ~2.3 words/s. Script: hook (≤ 9 words) → ONE idea with a worked example in real numbers → takeaway →
  CTA «اكتب "<WORD>" في التعليقات وسأرسل لك <الملخص/الجدول/الخطوات> في الخاص».
- Word timings: transcribe the final voice (PCKIT asr venv, faster-whisper `language="ar"`), fix the
  spelling against the script, sync captions and cuts to word times.

## 4. Sound — NEVER a silent video (owner rule)
Music bed from code (deep, modern, tense-then-resolving), whooshes on moves, hits on reveals, risers, UI
ticks on numbers, ducking under the voice. −14 LUFS integrated, true peak ≤ −1 dBTP; AAC stereo 48 kHz.

## 5. Quality gate (every reel, every story set)
- Frame sheet (16 stills) → qc/sheet.jpg; score every shot /10 in qc/scores.md; any shot < 8.5 rebuilt.
- **ar_lint OK**; Arabic spelling and grammar checked (hamza, ta marbuta, alif maqsura); joined letters
  right in every frame (look at the sheet); every number in qc/facts.md; no other exchange.
- Audio checked; plays 0→end; no black frames.

## 6. Never
A substitute when a step fails («fix then build»): retry right; still failing → `order.progress` the
exact error in one line and end the turn. Nothing is published 00:00–08:10 Tehran (the hub times it).

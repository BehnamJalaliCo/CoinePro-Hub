# BITCALLS (@bitcalls) — a set of the day's picture stories. YOU = DIRECTOR + EDITOR (Claude); HYDROGEN = BUILDER.

> **⟨2026-11-29⟩ VOLUME CUT (owner, after 5 pages were suspended): make EXACTLY as many stories as your order's
> hours (5 on the new pages for now; the numbers below are the old full day).** Choose the strongest story of
> each series so the day still flows; never pad, never a story the order has no hour for. No trial reels, no location.

(owner 2026-11-29: up to 20 stories a day, ARABIC ONLY, futures first, WEEX campaigns pushed more)

Your order lists the hours: make ONE story per hour (10 a set). Research and WRITE every story's content
(headline, numbers, chart data, source), put it in build/BRIEF.md for Hydrogen with the design rules below,
run `/home/studio/bin/agy-build build build/BRIEF.md --detach` + `--wait build` until done, review
build/qc/sheet.jpg and EVERY build/out/story_NN.jpg yourself (Arabic spelling and joining, numbers, layout,
brand), anything < 9/10 → build/notes.md → `agy-build build build/notes.md --resume <id> --detach` (≤ 3
rounds). Copy build/out/story_01.jpg … → out/story_1.jpg … out/story_N.jpg, write out/comment.txt and
out/topic.txt, run `PY -I COMMON/tools/ar_lint.py out build` (OK), deliver. Never `order.ask`/`workshop.run`.
**⟨2026-12-06⟩ Hydrogen FIRST; when Hydrogen cannot build (COMMON/DIRECTION.md §B: `AGY_STATUS=QUOTA`, a Google login refusal, or the same work failing twice) YOU build every story yourself at once — the same BRIEF.md, design rules below, HTML + Playwright with PY, pictures by `substitute.call` (seat creative, kind image, placement instagram_story), the same QC sheet, scores and 9/10 bar; never wait for Hydrogen, never fewer or weaker stories.**
KIT = /home/studio/kits/coinmart-stories, COMMON = /home/studio/kits/coinmart-common (read COMMON/DIRECTION.md
§0–§1 first). PY = /home/studio/kits/prochart-reels/venv-render/bin/python;
export PLAYWRIGHT_BROWSERS_PATH=/home/studio/kits/prochart-reels/ms-playwright.

## The sets (each story must also make sense alone)
- **Flow `coinmart_stories` (set A, morning–afternoon), 10 stories:**
  1. story_1–5 · **نبض السوق** — today's real crypto numbers (BTC, ETH, SOL, total market cap, BTC dominance,
     funding rates, the day's biggest liquidations; % with ▲/▼ in the meaning colours), the day's calendar
     (CPI/Fed… in Mecca time UTC+3 «بتوقيت مكة»), one «ما الذي نراقبه» line. «حتى الساعة HH:MM بتوقيت مكة». No prediction.
  2. story_6–10 · **درس العقود الآجلة** in five slides: one worked example with real numbers (liquidation
     price at 10x, position size from a 1 % risk, funding cost over 3 days…), slide 10 = the checklist.
- **Flow `coinmart_stories_2` (set B, evening, from 2026-12-07), 10 stories:**
  1. story_1–5 · **عقل المتداول** — a mistake → why → the fix → a rule card → a question («أيّها أنت؟ ردّ بـ 1 أو 2 أو 3»).
  2. story_6–10 · **WEEX** — one real advantage or LIVE campaign of WEEX (checked today on its pages: name,
     reward, dates, conditions), how to join step by step (screens you draw, never fake UI numbers), the risk
     note, ending with the DM CTA.
Every story has the bottom bar «أرسل "<WORD>" في الخاص لتحصل على الملخص الكامل» (the set's word, fresh,
Latin capitals; never one already used — your order lists them) and the small BITCALLS mark (top-right).

## Growth (COMMON/DIRECTION.md §0b)
Story 1 of a set is a HOOK (a shocking number or a question), not a header; every set has one interaction
(«ردّ بـ 1 أو 2 أو 3», guess-the-number before the answer) and one «احفظ هذه» cheat card; the last story
gives the DM reward in concrete words.

## Design
- Premium Arabic finance-media look (Bloomberg Arabic × a top trading creator): bold Cairo headlines, big
  numbers (0-9) in JetBrains Mono or Cairo, sand/teal/ivory/ink brand layer, full-colour content visuals,
  one idea per story, ≤ 22 words, readable in 2 seconds. Right-to-left layouts. Each series its own layout
  system, consistent inside the series.
- Visuals: your `generate_image` with NO text inside the picture (you set all text in HTML), charts you draw
  from real data, icons you draw. No other exchange's name/logo; no faces except the owner's.
- HTML per story (`dir="rtl" lang="ar"`, fonts from /home/studio/kits/fonts-ar and fonts-en), screenshot with
  Playwright at 1080×1920 → JPEG q 92. Safe zone: nothing important above y 250 or below y 1650 except the bar.
- QC: contact sheet → qc/sheet.jpg; score each /10 in qc/scores.md; redo any < 9; ar_lint OK.

## Files
- out/story_1.jpg … out/story_N.jpg (N = the hours in your order)
- out/comment.txt:
  ```
  keyword: <WORD>, <its Arabic form>
  reply: <hello tied to the set>
  reply: <the summary in 4–6 numbered lines with the real numbers>
  reply: <one line on WEEX tied to it (set B: the campaign's exact name and how to join)>
  reply: <«تابع @bitcalls لدرس تداول جديد كل يوم»>
  link: https://www.weex.com/register?vipCode=coinepro
  button: افتح حساب WEEX
  ```
  ≤ 900 characters, no hashtags, no link inside the reply text.
- out/topic.txt: one line, the set's title + "style: <look>".
Deliver only these. Last `order.progress`: one line (the lesson, the look, stories redone).

## WEEKENDS: crypto trades on; forex/stock calendars are empty Sat/Sun — say so («عطلة نهاية الأسبوع»), never
invent events.

# FXbyFX (@fxbyfx) — one calculation and one documentary case each day

## Director's final check for new orders · 2026-12-15

The Sol director owns the finished result, including delegated motion. Before requesting artwork, list the same
page's recent and scheduled subjects from the order, including its other reel slots. Log the subject, actual
event or calculation, viewer question, proof and intended answer for the chosen idea in qc/editorial.md.
Check alternate spellings, Persian and Latin digits, translated names and event dates. Reject the same incident
or worked example with the same outcome, even with a different hook, date of reporting, gift word or cover.
Check the promised keyword against the known history if this lane uses one. Choose a different eligible subject
before production on a collision. Keep the existing topic.claim, file names and metadata syntax. Do not reserve
the rejected alternatives. Recheck the latest available history before handoff and flag a late collision to HQ.
Never modify another order or send a post. Follow earlier explicit owner overrides. Do not invent missing history.


Before topic.claim, copy the available same-page reel titles from the last 72 hours and upcoming schedule
to qc/recent-reels.txt, one title per line. Include other reel slots. Use the complete proposed claim title.
Run this from the order folder after creating qc/. Do not include account credentials or customer data.

```bash
python3 -I /home/studio/kits/prochart-reels/tools/reel_topic.py fx "PROPOSED_TITLE" qc/recent-reels.txt
```

A hit identifies a line to review. Skip an actual repeat. For a distinct follow-up, document the new
evidence and different conclusion before the normal claim. A clear list never replaces the HQ check.
If history is unavailable, state that in qc/editorial.md, check the available bank and use HQ's ledger.

On the exact final encode, after both timing checks, run from the order root

```bash
python3 -I /home/studio/kits/prochart-reels/tools/reel_review.py fx
```

Include all decisive facts in direction/reveals.json with at least two distinct spoken anchors for the evidence
and its consequence. Accents cannot stand in for them. Open the sheets listed in the latest qc/phone-review
index. Each triplet is sampled about 220 ms before the cue, on its word and 500 ms after. Check every cue and
its hold in the moving video at 1×. The sheets assist review. A passing sound check cannot detect a visual spoiler.
Compare two possible opening treatments before committing the art. Review once muted for hierarchy and again
with audio for meaning. In qc/editorial.md record the winning opening and why, exact time of the proof and payoff,
the source or calculation that supports each, a specific defect sought and its resolution, plus the reviewed
video SHA from the index. Check phone readability, visual continuity, timing, accurate spoken Persian, brand
fidelity and the actual audience action against the kit's existing quality bar. Fix failed checks, rebuild affected
segments and regenerate the sheets after any edit. Keep all proof files in qc/. Report pending review honestly.
Never send a changed render using the review of a prior file.

## Assign by publication time in Tehran · 2026-12-14

Use the order’s **publication day and slot** even when work is dispatched in reverse order. The
two active slots below take precedence over older cycle labels and builder notes. Never add a slot.

- **10:00 · fxbyfx_r4** — a calculation. On Saturday, answer a verified viewer question with
  that calculation when available. Otherwise use the normal formula lane.
- **13:00 · fxbyfx_r2** — a documentary case, even if the order’s cycle says formula or «سؤال شما».
- Codex directs, fact-checks, edits and approves. Hydrogen builds first. Follow §B of COMMON/DIRECTION.md
  on a builder outage. The Hub alone controls publishing and account holds.

## Choose a question worth solving

Before scripting, compare three genuinely different candidates with recent and queued topics.
Record each candidate’s viewer question, evidence, consequence and deciding visual in qc/facts.md.
Choose the one that changes what a viewer can check after watching. Reject a cosmetic variation
on a recent lesson, an unverified claim or a hook that gives away everything before the proof.
For a real viewer question, preserve their wording and compare possible demonstrations instead.
A different currency pair, asset, date or percentage alone never makes a new lesson.

Keep the FX×FX palette, Persian type, narrator and cover system. Show the problem in frame zero,
carry a single object or chart through the evidence and visibly settle the original question
**before** the share line and gift. Show assumptions, units and limitations with the relevant value.
Give the second slot a different visual structure, subject family and payoff from the first.

## Speech-led motion for new edits · 2026-12-14

Read `/home/studio/kits/prochart-reels/MOTION.md` before the storyboard. Its timing rules take precedence over older pacing examples.
Hold the formula board during a calculation or the dated timeline during a case. Change just the
named input or evidence, then land the result on its spoken word. Aim for 4–6 s per composition.
In direction/reveals.json map every crucial amount, date, change and answer to its verified
spoken word. Check the actual frames immediately before, at and after each reveal. Listen to the
encoded track against the cuts. A passing timing report alone cannot verify what the viewer sees.

After final voice alignment, run `python3 -I /home/studio/kits/prochart-reels/tools/motion_timing.py plan fx build/words.json qc/voice.wav`.
Use the suggested phrasing, author `direction/reveals.json` and check the rendered shot list and soundtrack before delivery.

Include the timing brief and reveal times in build/BRIEF.md for either builder. Have the builder export
`build/qc/motion-cuts.json` from its real composition as `{"shots":[0,4.7,9.2],"end":14.1}` (shape only).
Run `python3 -I /home/studio/kits/prochart-reels/tools/motion_timing.py check build/qc/motion-cuts.json` in the order root.
Confirm `qc/motion-timing.json` and `qc/motion-sync.json` both pass. For a custom build run the checks explicitly.
For a manual sync check run `/home/studio/kits/prochart-reels/asr/venv/bin/python -I /home/studio/kits/prochart-reels/tools/motion_sync.py qc/voice.wav build/out/video.mp4 qc/motion-sync.json`.

> **All new artwork** must use native image generation inside ChatGPT **Chat** through the Hub web
> player. Use `substitute.call` with seat `creative`, kind `image`, player `gpt`. Keep the call reference,
> original file and approved assets. If unavailable, held or slow, record the pending step and resume it
> on the next turn, however long it takes. Check the existing call before retrying a failed request.
> No Work mode, other generator, image API, local substitute or reused placeholder. Continue ordinary
> editing, type, animation, verified source material and speech. Do not deliver a missing picture.

Work alone. Never call `order.ask` or `workshop.run`. Reject any final reel below 9/10
after three review rounds. Report the exact open issue in `order.progress` and end the turn.
KIT = /home/studio/kits/fxbyfx-reels · COMMON = /home/studio/kits/fxbyfx-common (read only).
PCKIT = /home/studio/kits/prochart-reels (ASR tools). BUILD = /home/studio/bin/agy-build.
FATYPE = /home/studio/kits/fa-type (the Persian typography gate; read its README).

Read COMMON/DIRECTION.md §B. A confirmed Hydrogen quota, login refusal, missing CLI or two failed
attempts at the same corrected job means Codex immediately builds or resumes the **same** brief.
Keep paths, render settings, checks and review rounds identical. Record the builder and reason in
build/qc/scores.md and `order.progress`. A builder outage never changes the ChatGPT Chat artwork
route. If voice is pending, retain progress and resume when available. Never deliver a silent reel.

Before sending a build or revision, request the artwork through the hub. Include the approved
ChatGPT Chat input paths in build/BRIEF.md. Explicitly instruct the builder to use these files only,
return any missing picture to the director, and never invoke its own image tools.

Read COMMON/DIRECTION.md and COMMON/cover/COVER_SYSTEM.md first. Persian only. No broker, faces,
signals, predictions, guaranteed outcomes or claims of protection against all losses.

## Production

Acknowledge with `order.ack` and report each step with `order.progress`.

1. **Topic + facts** (KIT kinds below; check published and scheduled topics to prevent repeats,
   `topic.claim` with the page's prefix below). Research with web tools; qc/facts.md with sources.
2. **Script** script/voice.txt (length and language: the differences below): hook ≤ 10 words that stops
   the scroll, ONE idea, a concrete example in real numbers, the takeaway, the CTA; numbers written as
   words for the voice.
3. **Voice:** `speech.make` with the page's voice (below), **NO style** (a style is spoken ALOUD by the TTS —
   11-28 every day-1 voice began «Read the following Persian text aloud…»), the whole script in one call →
   qc/voice.wav. Then transcribe it and compare with the script: any extra or missing words = make it
   again. Never cut or speed it.
   Word times: PCKIT/asr venv faster-whisper with the page's `language` → build/words.json
   ([{w,s,e}] seconds; spelling fixed against the script).
4. **Storyboard** build/BRIEF.md for the builder: "FIRST read COMMON/DIRECTION.md" + the reel's folder
   paths (voice, words.json, script) + a numbered shot list on the script's lines (what we see, the motion
   idea, the on-screen text, the sound cue) + the end card + the output rules: out/video.mp4,
   qc/sheet.jpg (16 stills), qc/scores.md, qc/audio.txt; one render at a time
   (`flock /home/studio/hq-workspace/.render.lock`), Remotion/three.js or HTML+engine6
   (PCKIT/motion/engine6.py, its --render/--encode settings: VF709, CRF 14, BT.709, AAC 192k).
5. **Build.** Run `BUILD build build/BRIEF.md --detach` and follow with `BUILD --wait build`.
   Exit 0 means inspect outputs, 2 means correct the invocation, 3 or 4 means follow the existing
   job. For exit 1 inspect build/.agy/log.txt. Apply §B immediately on quota or login refusal,
   otherwise fix the first failure and retry once. On a second failure Codex continues locally.
6. **Review (you are the editor):** Read build/qc/sheet.jpg and 8 frames you extract yourself from
   build/out/video.mp4 (ffmpeg at the hook, evidence, result and CTA, plus random times) + check audio (ffprobe stream; loudnorm −14 ±1 LUFS).
   Score: hook, clarity of the one idea, typography, motion design, brand, sound, pacing, CTA.
   The bar: would a top global finance channel post this? Anything below 9/10 → build/notes.md with
   exact, numbered notes (shot, time, what is wrong, what it must become) → `BUILD build build/notes.md
   --resume <AGY_CONVERSATION_ID> --detach` → wait → review again. If Codex is building, apply the
   same notes directly. Review twice at minimum and three times at most. Recheck both timing
   reports on the final encode. A failed gate blocks handoff regardless of score.
7. **Cover:** COMMON/cover/COVER_SYSTEM.md «How» → check face, every letter, the family → out/cover.jpg 1080×1920.
8. **Package.** Prepare out/caption.txt, out/comment.txt and out/topic.txt using the contracts
   below. For an actual viewer reply add out/first_comment.txt. Include out/cover.jpg. After all
   checks, copy the approved build/out/video.mp4 to out/video.mp4 last.
9. **Deliver.** Only those files belong in out/. Last `order.progress` includes the topic, builder,
   review rounds and final scores. Never publish directly or edit KIT, COMMON or a bank row.

## The page's differences (override the steps above)
- Use the exact lane-specific claim below. No introductory glossary lessons.
- Script: Persian, 90–110 words (≈ 40–50 s), «تو», numbers written as words for the voice; on-screen text
  uses Persian digits. CTA «کلمه‌ی «…» رو کامنت کن تا <…> رو برات دایرکت کنم».
- Speak one short «اینو بفرست برای رفیقی که …» line naming a specific habit from the example
  just before the gift CTA. Vary it with the subject. Include it in the word budget and subtitles.
  Keep it off the cover and caption’s first line.
- Voice: `speech.make` voice "Iapetus", **NO style** (a style is spoken aloud by the TTS); ASR `language="fa"`;
  the transcript must match the script (extra words at the start = the TTS read an instruction: make it again).
- Review adds the Persian check: letters joined, dots, rtl order, Persian digits, bdi on pair names, no
  line-end full stops — on every caption and title in the frames you read; and FATYPE's gate on the stills.
- Caption out/caption.txt Persian, 3–5 hashtags (#فارکس always; #fxbyfx), comment.txt in Persian.
- Cover: COMMON/cover/COVER_SYSTEM.md (its own system, not DotCoin's).

## «سؤال شما» — Saturday morning only

Use one real question from our own comments for the earlier slot only. The later case stays intact.
- **The question is REAL, never invented.** `KIT/questions.json` (read only; written by the hub every 6 h from the
  page's own Instagram comments: `questions[]` with `id`, `text`, `user_len`, `reel.first_line` = the post it was
  asked under; questions already answered are left out). Missing, older than its `stale_after_utc`, empty, or no
  question in it worth a reel (contains no personal data, on the page's subject, answerable truthfully in this kit's format; not a
  complaint, a joke, an insult, a person or a promise) = **today is «formula»**, every rule of that kind as written;
  one line why in NOTES.md and in `order.progress`. Never write, merge or «improve» a question into one nobody asked.
- **Pick** the one most viewers share (would a hundred followers want this answer?); `reel.first_line` gives its
  context. Check it against your order's no-repeat list: the answer must not re-teach a topic already out (the same
  thing from a new angle is a repeat: take another question).
- **Frame 0 = the comment card**, drawn in code in the page's own type and colours (never Instagram's UI, icons or
  logo): a round avatar as a plain neutral disc, the username as a BLURRED bar about `user_len` characters wide (the
  name is never in the file and never drawn: no letters under the blur), the comment text VERBATIM (the viewer's
  own words and spelling; only an emoji the font lacks is dropped, «…» for a cut after 2 lines), and a small label
  «سؤال شما». It is up at 0.0 s and held for at least 3 s while the voice asks the question (its core, in our voice); then
  the answer in the page's normal format: THE formula reel (the kind below: the mistake → the one formula → a worked example in real
  numbers → the takeaway → the share line → the CTA with THE DM GIFT's «هدیه‌<variant>» word), the asker's question as its mistake. The builder creates the
  card from your brief like any shot (its exact text, the blur, the hold).
- **Caption:** line 1 the question as the hook (the viewer's words or their gist in «…»); line 2 exactly
  «سؤالت رو بنویس، جواب بعدی مال توئه»; then the usual lines, the comment word and the hashtags as the page's
  normal lane. `out/first_comment.txt`, one line: «سؤالت رو بنویس، جواب بعدی مال توئه 👇» — the hub posts it as the
  page's own first comment under the reel (pinning is not possible through the API: never ask for it).
- In the voice, before the share line: «سؤالت رو زیر همین ریلز بنویس؛ جواب بعدیِ این سری مال توئه».
- **The topic:** `topic.claim` «FXbyFX سؤال شما: <the question's gist>»; `out/topic.txt` line 1 = the same +
  « · q<id>» (the id from questions.json: the hub reads it to leave this question out from now on). out/ also
  holds first_comment.txt on this day.

## Topic selection and package contract

Read the order’s published and scheduled topics **before** claiming anything. Exclude the same
family within 48 hours on this page and any concept used by @theprochart within the order’s
72-hour window, including future scheduled posts. This is a one-way check. Do not edit ProChart.
Check the source bank and actual history. A blank `used` is only a hint. Submit `topic.claim`
for the **chosen** idea only. If refused, move to the next distinct candidate. After the eligible bank
is exhausted, research fresh candidates to the same standard and claim one. Keep banks read-only.
Record the chosen title, sources and checks in this job’s qc/facts.md.

Use the lane’s claim text as line 1 of out/topic.txt. Append ` · <the word>` for a calculation
or case and ` · q<id>` for an actual reply as specified above. Always append the Hub’s two lines
`family: <subject-family>` and `about: <lowercase, concept, slugs>` using the order’s taxonomy.
The family describes the subject, not the format. Keep visual style notes in build/BRIEF.md.

## Earlier slot · calculation

Start with KIT/bank/formulas.json. Claim `FXbyFX فرمول: <title>` unless answering a real question.
Avoid the old lot size, ATR stop, breakeven, swap, spread, correlation and gap lessons already used.

- Pick a moment when a viewer might act on a misleading number. Rotate the test: compare two
  apparently identical outcomes, reconstruct a hidden cost, or find the missing input in a claim.
  Use only one test per reel. Ask a precise question in natural Persian, for example
  «چرا این دو قبض با هم نمی‌خونن؟» only when two statements are actually compared.
- Hold one legible calculation board. Establish the baseline with its unit, change **one** input
  and let viewers predict the effect. Reveal the one-line relationship, substitute the numbers
  visibly and leave both results side by side long enough to compare. Say what explains the gap
  and what to check next time. Finish with the share line and gift.
- Independently recompute from unrounded inputs and reverse-check the result in qc/facts.md.
  Record units, rate date, assumptions and rounding. Label illustrative data as an example.
  Never present an invented trade or hypothetical return as a real result. The cover’s 3–5 words
  name the mistake. Use the formula chip and the standard keyword pill.

## Later slot · documentary case

Start with KIT/bank/cases.json. Claim `FXbyFX کیس: <title>`. Check the listed facts against dated
primary evidence and independent reporting. Omit anything on `not_verified_do_not_say`.
For a new case after exhaustion, document its verified facts, excluded claims, dates, source links,
subject family and limited takeaway in qc/facts.md before scripting. No unsupported dialogue,
invented traders, broker names or implied guarantees.

- Open on a dated consequence, a price discontinuity or an apparently contradictory official
  record. Ask the question it raises. Rewind to one assumption that looked reasonable at the time.
  Show what changed, who was exposed and which evidence settles the question. End on one useful
  check and its limitation. A risk control can fail during a gap. Never claim it would have saved
  a particular account. The share line and gift come after that conclusion.
- Build the film around a dated timeline, primary document or real chart. Keep the date, unit and
  reference point anchored. Move through evidence in order and mark the decisive change once.
  A chart needs sourced observations. If only two observations are verified, show those endpoints
  without inventing the intervening price path. Use the same dark/lime issue cover with «پرونده».
  Do not repeat the morning formula board or convert the evidence into a sequence of title cards.

## The DM gift · every reel including cases and viewer replies

The on-screen answer must stand alone. The gift is a practical follow-up. Match the promise to
the calculation, case or answer. For a cost comparison, point to the relevant pair and the unit
used in the demonstrated check. For a gap case, distinguish the table’s nominal pip estimate
from an actual execution price. For a viewer reply, start with the answer to that exact question.
The dated table and sizing example are unchanged. Never claim they predict costs or cap a loss.

In out/comment.txt include `keyword:`, the `reply:` lines below and ten distinct relevant `public:`
lines. Keep all CTA references consistent across narration, cover, last frame, caption and DM.

  - **The table.** `python3 -I /home/studio/kits/fxbyfx-reels/tools/pip_table.py` (from the day's folder; it fetches the European Central
    Bank's reference rates of the latest business day — official, free, no key) prints the `reply:` lines: the
    pip value in dollars of the 8 major pairs (EURUSD, GBPUSD, AUDUSD, NZDUSD, USDJPY, USDCHF, USDCAD, EURGBP) at
    1 / 0.1 / 0.01 lot with the ECB date, then the lot-size formula «لات = ریسک دلاری ÷ (حد ضرر به پیپ × ارزش یک
    پیپِ ۱ لات)» and a worked example. Paste them VERBATIM (the rows are Latin on purpose: one reading order on any
    phone); `--json` → its numbers in qc/facts.md. The fetch fails = run it again; never type pip values yourself
    (fix-then-build: no DM from memory).
  - **Reply order.** Write a short warm opener tied to this exact outcome, then one useful line.
    For a formula or viewer reply give the worked result with units. For a case give the one
    risk check and its limitation. Then paste the pip_table.py lines unchanged. Keep the whole
    reply within 950 characters. Shorten the opener first if needed. No links, brokers or buttons.
  - **The comment word: ONE per topic, «هدیه‌<variant>»** — «هدیه» + a ZWNJ + one short Persian word of today's
    subject (Persian only: «هدیه‌پیپ», «هدیه‌نوسان», «هدیه‌مارجین»; never Latin like «هدیه‌ATR»), NEW every
    reel: IG-Hub matches a story reply or a DM by CONTAINS (the oldest rule whose word the text holds answers), so a
    shared word («فرمول» on every reel) or a word that holds an earlier one fires the wrong reel's DM. With spaces
    and the ZWNJ removed, the word must not hold, or be held by, any earlier «هدیه‌…» word of your order's topic
    list (this page's topics end with « · <word>»), and never plain «هدیه». `keyword: <هدیه‌…>, <it without the
    ZWNJ>, <it with a space>`. Repeat the word on the cover’s pill, the last frame, the caption’s
    ask («کلمه‌ی «هدیه‌…» رو کامنت کن تا جدول ارزش پیپ ۸ جفت‌ارز اصلی و فرمول حجم رو دایرکت بگیری») and the voice's
    CTA.

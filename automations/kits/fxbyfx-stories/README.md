# FXbyFX (@fxbyfx) — Persian picture stories for the ordered hours

> **All new artwork** must use native image generation inside ChatGPT **Chat** through the Hub web
> player. Use `substitute.call` with seat `creative`, kind `image`, player `gpt`. Keep the call reference,
> original file and approved assets. If unavailable, held or slow, record the pending step and resume it
> on the next turn, however long it takes. Check the existing call before retrying a failed request.
> No Work mode, other generator, image API, local substitute or reused placeholder. Continue ordinary
> editing, type, animation, verified source material and speech. Do not deliver a missing picture.

## Scope and order · 2026-12-14

Read COMMON/DIRECTION.md §§B, 0 and 1 first. KIT is /home/studio/kits/fxbyfx-stories and
COMMON is /home/studio/kits/fxbyfx-common. Both are read-only. Work inside the current order.
Codex selects the subject, verifies the evidence, writes the copy, briefs the builder and
approves every final frame. Work alone. Never use `order.ask` or `workshop.run`.

Let **N be the number of ordered story hours**, currently six. The dated Tehran order controls
the count and sequence, including shortened days. Story 1 goes to the first hour and story N to
the last. Never invent extra slots, change schedules or publish directly. No trial reels or location.

## Make the day useful even to a viewer who opens one story

Pick one concrete question a Persian-speaking trader can resolve with evidence. Compare recent
and scheduled topics, including both reels. Choose a different check, consequence and visual
from the latest posts. Keep one coherent thread through the day. Each frame needs enough context
to stand alone and a complete insight before its DM bar. Never withhold the answer for a DM.

For six hours, use these six roles in order. Change the question and demonstration every day.

1. **نبض بازار** — anchor one verified observation to its instrument, timestamp and comparison
   period. Make the point in a sentence. Avoid a wall of unrelated quotes.
2. **تقویم** — what exactly is scheduled, at what Tehran time, and what the published metric
   measures. If no relevant event is verified, use a dated comparison with a prior release.
3. **آزمایش** — present a believable mistake and work a small example with units. Expose one
   hidden assumption. Mark any hypothetical figures as an example.
4. **کنترل نتیجه** — change one input, hold the rest fixed, and show both outcomes on the same
   scale. State what explains the difference. Give the check the viewer can repeat.
5. **ذهن معامله‌گر** — connect a real decision trap to one observable clue and a short self-check.
   For example, show how to distinguish a changed assumption from a changed result.
6. **پرونده** — settle a related misconception using a dated historical record. End with the
   practical limit of the day’s lesson. No unverified quote, trading signal or profit promise.

With fewer hours, combine related roles while retaining an independent takeaway for each frame.
A single slot gets one complete worked example. With more hours add distinct sourced checks or
examples tied to the same question. Never pad with title, recap or CTA-only frames.

In qc/facts.md log sources, dates, units and recomputation per story. Use original releases and
reliable data. These are scheduled assets, often prepared the prior evening. Label each observation
with its actual as-of time. Distinguish the publish date chip from the observation date. Never
present a future release, stale quote or closed session as live. For a Tehran weekend or market
holiday use the latest verified close, labelled by date, and confirmed upcoming events with
Tehran dates and hours. Verify local conversions including daylight-saving changes at the source.

## Creative brief

- PERSIAN ONLY. Address the viewer as «تو». Use IRANYekanX Pro FaNum from
  /home/studio/kits/fonts-pro, correct RTL, ZWNJ, Persian digits, decimal «٫», and <bdi>
  isolation for Latin pairs. No line-end full stops. Use the fa-type gate on every story.
  No brokers, faces, referrals, trading signals, predictions or guaranteed results.
- Retain the FX×FX mark and brand. Dark #101713 ground, Lime #D4E532 accent, White #F5F5F5
  primary type, Gray #858585 secondary. Gains use ▲ #2BD576 and declines ▼ #FF4D57.
  Lime draws attention without implying direction.
- Use one clear focal point and up to 25 words per story. The main idea must read in two
  seconds at phone size. Carry the date, grid, type and small mark across the sequence.
  Vary the evidence itself, for example an annotated quote, calendar strip, worked ledger,
  two aligned scales, decision fork and dated document. Avoid six reskinned headline cards.
- Request each story’s original text-free visual from ChatGPT Chat via the route above with
  placement `instagram_story`. Include its approved input path in build/BRIEF.md. Set text
  in HTML. Draw charts only from verified data. The builder only lays out approved assets,
  text and data. Return missing assets to the director. Never substitute another generator.
- Keep the mark, facts and DM bar inside x 60–1020 and y 260–1640. One daily word in Persian,
  tied to the worked example. Use the ordered word if fixed, otherwise a fresh word.
  Strip spaces and ZWNJ when checking against taken words. Reject equality and containment
  in either direction. Put «کلمه‌ی «…» رو دایرکت کن» on every frame with that same word.

## Build and review

1. Write build/BRIEF.md with the ordered hours, number of frames, exact copy, data, visual,
   layout, artwork path and CTA per frame. Give the builder the rules above and the file contract
   below. Render HTML with Playwright, PY = /home/studio/kits/prochart-reels/venv-render/bin/python,
   PLAYWRIGHT_BROWSERS_PATH=/home/studio/kits/prochart-reels/ms-playwright.
2. Hydrogen first. Run `/home/studio/bin/agy-build build build/BRIEF.md --detach` and follow with
   `/home/studio/bin/agy-build --wait build`. Exit 0 means inspect outputs, 2 means correct the
   invocation, 3 or 4 means follow the existing build. On exit 1 inspect build/.agy/log.txt.
   Apply COMMON/DIRECTION.md §B. Confirmed `AGY_STATUS=QUOTA`, login refusal, missing CLI or
   two failures of the same job after a correction mean Codex immediately finishes the same
   brief with the same tools, approved assets, output paths and review. Log builder and cause
   in build/qc/scores.md and `order.progress`. A builder outage never changes the art route.
3. Inspect build/qc/sheet.jpg showing all N frames and open **each** build/out/story_NN.jpg
   at full and phone size. Require 1080×1920 JPEG, quality 92, sRGB. Run /home/studio/kits/fa-type
   per its README. Compare all numbers to qc/facts.md. Check Persian, source labels, timing,
   contrast, mobile legibility, visual hierarchy, cropping and DM word on every image.
4. Score each story in build/qc/scores.md. Review two to three rounds. For any score below
   9/10 record the numbered change in build/notes.md and apply it locally if Codex is building.
   For Hydrogen use `/home/studio/bin/agy-build build build/notes.md --resume <id> --detach`
   and follow as above. If a check still fails, report it in `order.progress`, preserve progress
   and withhold the incomplete package.

## Delivery

Prepare the complete set outside out/ first. Copy the approved images in hour order, converting
build/out/story_01.jpg to out/story_1.jpg and likewise through out/story_N.jpg with no leading
zero in out/. Deliver **only** the N numbered images plus these two files.

- out/comment.txt contains a single daily DM in Persian, ≤ 900 characters, no links or hashtags.
  Start with `keyword: <daily word>`, follow with one `reply:` line greeting the viewer in the
  context of the example, then four to six numbered `reply:` lines with the example’s inputs,
  calculation, result, limitation and reusable check. Close with a short Persian invitation to
  follow. Do not copy the reels’ gift keyword or promise a different resource on different frames.
- out/topic.txt contains one line with the day’s lesson title and `style: <look>`.

Last `order.progress` reports the topic, builder, approved count and revised frames.

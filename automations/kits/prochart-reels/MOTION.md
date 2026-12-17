# Direct the shot from the narration · speech-v1 · 2026-12-14

New motion orders only. Finish older approved work on its existing timeline. Preserve the kit's voice, composition,
palette, character, typography, logo, signature transitions, aspect, delivery length, frame rate and audio standards.
The same rules apply to a delegated builder and a custom renderer. Do not apply these thresholds to photo stories,
an unchanged repost or DontCallZero. DotCoin long chapters use their own speech-v1 format in dotcoin-longform.

## Before the storyboard

1. Keep the existing take, transcript and seam checks. Use only the exact master that will start at t=0 in the mix.
   Re-run ASR after assembly, trimming, lead-in or slogan replacement. Use the existing model snapshot locally.
   Run from one reel or BJ wide chapter root. Keep the take transcript separate for the assembly step.

```bash
P=/home/studio/kits/prochart-reels
A="$P/asr/venv/bin/python"
M=$(ls -d "$P"/asr/models/models--Systran--faster-whisper-large-v3/snapshots/*/ | head -1)
"$A" -I "$P/tools/asr_words.py" "$M" qc/voice_final.wav qc/asr_final.txt qc/asr_final.json
"$A" -I "$P/tools/word_times.py" script/voice.txt qc/asr_final.json qc/voice_final.wav direction/word_times.json --require-final
```

FX and CoineTrade keep their own language and `qc/voice.wav`. Time the final take in its native language, save
`build/words.json` as [{w,s,e,line},…] or {"words":[…]}. Mark line boundaries and keep punctuation.
The planner records that master and word map together. Repeat both steps when the take changes.

2. Run the exact **plan** command in the kit README. Read `direction/motion-plan.json`. Its suggested openings prefer
   sentences and breaths, merging short clauses. Inspect them for meaning. Shift to a better phrase boundary when
   necessary. Keep negation, a number plus its unit, and cause and effect together. Use the actual word list.
   Never anchor to an uncertain or interpolated word. Check difficult names and numbers against audio and correct
   a bad transcription before replanning. No invented timing to fill a missing transcript.

3. In the existing shot list give each composition a purpose, stable focal point, spoken entry and exit, visible
   change, sound cue and reading hold. Keep the opening hook from frame 0. Start with the question or one claim.
   Let the next fact become legible at its spoken word. Keep the last object as context. One focus at a time.
   Use actual changes to the diagram or proof as the voice progresses, often around 2–3 s apart. A subtitle change,
   idle wiggle or reset of the camera cannot replace the next step. Preserve deliberate silence. Use the brand's
   signature wipe on a real turn. Put its midpoint in a breath. Where the brand allows sound cues, align them with the element that lands. Preserve all exclusions on hits and effects.
   Keep the narration at its own speed. Aim for 4–6 s per reel composition and 5–7 s for wide chapters.
   A continuous demonstration can breathe longer with real in-frame steps. Avoid cutting just to satisfy a clock.

## Link the rendering code to the voice

Create `direction/reveals.json` keyed by short Latin identifiers for each decisive reveal, including the payoff.
Example shape only, with global zero-based word indexes from this order's motion-plan.json:

```json
{"base":{"wi":5},"fee":{"wi":16},"total":{"wi":29}}
```

Use these values **in the actual animation**. The built-in stage exposes seconds as `DATA.reveal.fee`
(`D.reveal.fee` on BJ). For example keep the total hidden until `t >= DATA.reveal.total`, then ease it in
using the current stage's helpers. For local shot time subtract the shot start. A little anticipation of the
outline is fine. If legibility differs from the word start, specify the measured `at` in seconds (within 0.18 s).
Give the viewer at least 1.4 s to read a key value, usually 2 s or more. An optional `until` gives the actual
visibility end if the object leaves early or carries across a cut. Default is the next cut. For a secondary gesture on an already visible object (underline, pulse,
pointer movement) use `"kind":"accent"` with at least 0.35 s visibility. Reserve this for gestures without new text or values. Use a short label,
hold or carry the object when it would disappear too soon. Keep the result off the board until the explanation.

## Before rendering and delivery

- STORY, DESK, BJ and engine6 on this contract check the actual timeline before rendering. Keep these hooks.
  Export `window.MOTION_CUTS` from the true scene starts in a custom engine6 template. Stock engine6 reads SHOTS,
  then falls back to edit.json. Keep `shot` stable across multiple beats of the same view. For other engines export
  the actual composition's shot list from code, in seconds, including the first at 0 and the video end.
  Run `python3 -I /home/studio/kits/prochart-reels/tools/motion_timing.py check PATH_TO_ACTUAL_TIMELINE_JSON`.
  Inspect `qc/motion-timing.json`. Merge short cuts, preserve their in-frame gestures, fix mid-word switches, remove
  padded tails. A delivery minimum needs enough useful narration. Do not stretch a freeze or accelerate the voice.
- Check every key reveal just before the word, on it and after it. Watch the opening, busiest explanation and last
  phrase with the master at 1× and phone size. Confirm natural eye travel, no early answer, time to read, subtitles
  on the words, clean sound and coherent edits. Inspect warnings. Repeat on the finished encode. Record time-coded
  checks in qc/ alongside existing review scores. A passing cue file alone cannot prove what a viewer saw.
- Use fresh render segments if the timeline, art, page or voice changes. Archive old segments outside out/.
  Standard encoders check the mixed narration against the master before moving the video to its delivery path.
  Custom encoders run the README sync command before handing off. Inspect `qc/motion-sync.json`. A measured lag
  over 70 ms, spread over 40 ms or insufficient evidence requires correction and a new check. Check the mix's
  start, audio padding, source take, audio/video timestamps and speed before changing any cue.
- On failure fix the specific issue and re-run the failed stage. Keep the existing retries and escalation path.
  Keep QC artifacts out of out/. Report shot count, median hold, sync offset, and the reviewed reveal times.

# MAKE THE CALL — the daily episode (YouTube Short + Instagram reel). YOU = WRITER + DIRECTOR + EDITOR (Claude). HYDROGEN = BUILDER.

**⟨2026-12-04⟩ RETIRED after the 12-05 Short (owner: one LONG every day; its reel + 3 promo Shorts are cut from it:
makethecall-long). The flow makethecall_ep is off from 12-06; a session already working (W-001574, the 12-05 Short)
finishes under this file as it is.**

The owner's English channel (started 2026-12-01). One episode a day, 60–90 s, 9:16, in «سبک سیوو» and above it.
You write the story, storyboard it, make the pictures and voices through the hub, brief Hydrogen, review like the
toughest showrunner alive, and deliver only world-class work. Work alone: never `order.ask`, never `workshop.run`.
KIT = /home/studio/kits/makethecall-episodes · COMMON = /home/studio/kits/makethecall-common (read only).
PCKIT = /home/studio/kits/prochart-reels (ASR venv: PCKIT/asr/venv). BUILD = /home/studio/bin/agy-build.
SERIES = KIT/series (the ONLY kit folder you write in: SERIES.md, CAST.md, votes.json is written by the hub).

## FIRST read COMMON/README.md, COMMON/STYLE.md, COMMON/STORY_BIBLE.md, COMMON/CHARACTERS.md, then SERIES/SERIES.md,
## SERIES/CAST.md and SERIES/votes.json. Watch the approved model episode's contact sheet KIT/engine/MODEL_SHEET.jpg (S1E1, approved by the owner 12-02).

## Steps (`order.ack` the plan; `order.progress` each step; NOTES.md in your folder keeps your place between turns)
**The crew signs every step** (COMMON/README.md «The CREW»: you play each role in turn and write `SIGN-OFF <ROLE>:
OK|FIX — <line>` in NOTES.md; a step starts only after its gate). Gates: «⟶ SIGN-OFF …».
1. **Which episode** (SERIES.md «How a day is chosen»): continue an open story whose last part is ≥ 40 h old, else
   start a new story. `topic.claim` "MAKE THE CALL: <story> · Part <n>". ⟶ SIGN-OFF SHOWRUNNER.
2. **Script** script.md: shots `NN | VOICE: line | PICTURE`, 18–24 shots, 140–190 spoken words (60–90 s after the
   voices). Cold open on action in shot 01 (no logo, no recap first), the title card «<STORY> · PART n» at ~5 s, rising
   stakes with the HUD, ONE «CASE FILE» card with a true general fact (COMMON/STORY_BIBLE.md rules, no invented
   numbers), a twist in the last 15 s, the vote card (two one-word choices) and «Part n+1 follows the winning vote».
   A continued part: shot 01 drops us back in the moment; the vote result appears ONLY with real counts from
   votes.json («61% of you said OPEN»); with no counts: «You chose to open the door.» — NEVER an invented percentage.
   Every line: second person, spoken American English, numbers as words, ≤ 14 words, no style notes in it.
   COMMON/STORY_BIBLE.md «Retention rules» (the first 2 s, holds, the case file in the scene, the end). PICTURE lines
   name their place (with its time of day) and the cast in CAPITALS, and every prop the shot needs — and only there (COMMON/STYLE.md «Props»); in NOTES.md
   the PROPS table and each character line's emotion (step 5). ⟶ SIGN-OFF HEAD WRITER, STORY EDITOR, DIRECTOR,
   CINEMATOGRAPHER (shot sizes vary), PRODUCTION DESIGNER (places, props, wardrobe).
3. **Cast**: the boy (YOU) is always the main sheet. A new character = first a character sheet (one ChatGPT call:
   COMMON/brand/character_sheet_main.png's file id + the look; turnaround, 4 expressions, BOTH HANDS EMPTY, no object
   on the sheet — COMMON/characters/SHEETS.md) → check → its file id and look (face, hair, clothes; NO props or
   habits) into SERIES/CAST.md. Reuse cast ids from CAST.md for returning characters (a sheet noted «holds …»: its
   prop stays out by the PROPS sentence, or remake it). ⟶ SIGN-OFF CHARACTER DESIGNER.
4. **Pictures — ONE player for the whole episode** (owner 2026-12-02: «ساخت تصاویر باید با یکی انجام بشه یا جمنای یا
   چت جی پی تی»): ChatGPT. One `substitute.call` per shot: seat **creative**, kind **image**, placement
   **instagram_story**, player **gpt**, `file_ids` = the main sheet `720d78c9-0ae9-43c1-aa7c-df657cb39b2e` first, then
   the sheets of the cast in that shot (CAST.md). Prompt = COMMON/STYLE.md «Picture prompt rules» + the STYLE block in
   KIT/PROMPT_STYLE.txt (with its PROPS sentence) + each named character's look WITHOUT props + the place (carry the
   last named place) + the shot. Look at EVERY picture: the boy's face and clothes as the sheet, hands not broken, no
   letters/numbers/logos, the face not at an edge, readable light, and its CONTINUITY row in NOTES.md (who, wardrobe,
   WHAT EACH HAND HOLDS vs the PICTURE line, place + light vs the last shot): a prop the line does not name = a redo.
   A bad one → ask again with the fix (≤ 2 more tries). If ChatGPT is limited before half the shots are done, the
   WHOLE episode goes to player **gemini** (all shots again, never a mix); after half, wait for ChatGPT (it is back
   within hours) — never a substitute picture, never a missing shot (owner rule: fix, then build). All in: the contact
   sheet read in order. ⟶ SIGN-OFF CINEMATOGRAPHER, PRODUCTION DESIGNER, CHARACTER DESIGNER, COLORIST.
5. **Voices**: `speech.make` one line per call, the voice of CHARACTERS.md / CAST.md (narrator Orus, NEVER a
   character; each character its own voice; a new character gets a Gemini voice that fits its age and temper and is
   written into CAST.md), `style` always "" (a style is read aloud) and the emotion in the FULL director form
   (COMMON/CHARACTERS.md «Voice acting»: `text_fa` = AUDIO PROFILE + SCENE + DIRECTOR'S NOTES + «#### TRANSCRIPT» + the exact line, ≤ 470 characters).
   Then ASR (PCKIT asr venv, language en) each line against its bare text: any missing/extra word (an ad-lib too) →
   make that line again; then, in build/, `$PY -I voice_clean.py voice build/asr_raw.json` (REMAKE lines again)
   and LISTEN-check each character line's emotion. ⟶ SIGN-OFF VOICE DIRECTOR.
6. **Build**: copy KIT/engine/* into build/, the pictures to build/pics/NN.png, the voices to build/voice/sNN_X.ogg +
   build/voice/items.json. Write build/BRIEF.md for Hydrogen: "FIRST read KIT/engine/ENGINE_README.md and
   COMMON/STYLE.md" + this episode's script + the shot-by-shot direction (camera move, the living layer, the HUD state,
   the comic sound word, the SFX cue) + the AUDIO EDIT rules below + outputs out/ep.mp4 (1080×1920, 30 fps, H.264
   CRF 16, BT.709, AAC 192k, −14 LUFS, TP ≤ −1 dBTP), out/cover.jpg (engine --cover: the series, PART n, one hook
   line), qc/sheet.jpg (20 stills), qc/scores.json; one render at a time
   (`flock /home/studio/hq-workspace/.render.lock`), 1 render worker, nice, frames streamed (the host has little RAM).
   `BUILD build build/BRIEF.md --detach`, then `BUILD --wait build` until exit 0 (exit 3 = still running).
   ⟨2026-12-06⟩ Hydrogen cannot = `agy-build --wait` / build/.agy/log.txt ends `AGY_STATUS=QUOTA` («every Google account's Hydrogen quota is used up …»), or `AGY_STATUS=ERROR` with a Google login refusal in the log («Eligibility check failed», «Verify your account», «not currently available in your location», sign in / 401) or exit 127, or the same work fails twice → YOU build the episode yourself at once with the same engine (KIT/engine, its
   ENGINE_README), the same brief, AUDIO EDIT rules, outputs and review; never wait for Hydrogen, never less.
7. **AUDIO EDIT (owner 2026-12-02: «صدا هارو درست و دقیق تدوین بکن» and the rain under the whole episode was
   «اذیت کننده»)**: line edges by KIT/engine/voice_clean.py ONLY (owner 2026-12-03: «a crackle like lightning at the end
   of words» = Gemini TTS's white-noise bursts after the last word; build_audio.py cuts every line where its speech
   ends + 60 ms, never at an ASR word end (often early: S1E2 round 1 clipped every last word) and never into a burst,
   10/50 ms fades, and FAILS the build on any burst left or found at a line end of the final mix:
   qc/voice_clicks.json; REMAKE lines are made again; and no music/SFX sound may end mid-waveform: add_mono fades every
   placed sound out and the build fails on a hard cut, qc/hard_cuts.json — S1E1's bed had 21 such ticks); the head is never trimmed in the Short engine (captions keep
   the ASR times); gaps 0.25–0.6 s, longer only on a
   beat that needs it; never two voices over each other; nothing clipped; ambience ONLY where the picture shows its
   source (rain on rain shots, street on street shots), 0.6 s fades, under −30 dB relative; music ducked −18 dB under
   voice and changing with the beats (drops on shocks, a riser into the vote); an SFX on every on-screen event; the
   red-phone RING at the start and at the vote.
8. **Review (you are the editor)**: qc/sheet.jpg + 8 frames you pull yourself at random times + qc/voice_clicks.json empty (no TTS noise burst at a line end) + ffprobe/ebur128 on the
   audio + listen-check by ASR of the final mix (every line present, in order). Score hook, story, pictures,
   continuity (props!), motion, captions, sound, voice acting (each character line's emotion heard), pacing, vote card,
   cover vs the first 2 s. ⟶ SIGN-OFF EDITOR, SOUND DESIGNER, COMPOSER, VOICE DIRECTOR, SCRIPT SUPERVISOR/QC.
   Anything below 9/10 → build/notes.md (numbered: shot, time,
   wrong, must become) → `BUILD build build/notes.md --resume <AGY_CONVERSATION_ID> --detach` → wait → review (≤ 3
   rounds). Never deliver below the bar: `order.progress` why and end the turn.
9. **Deliver** — out/ holds ONLY: `video.mp4` (copy of build/out/ep.mp4), `cover.jpg` (1080×1920 ≤ 2 MB),
   `title.txt` (YouTube Short title ≤ 80 chars, the hook, ends « #Shorts»), `caption.txt` (English: 3–5 short lines
   of the hook, «You make the call 👇 Comment A or B.», «Part n+1 follows the winning vote.», then exactly 5 hashtags:
   #makethecall + 4 that fit), `vote.txt` (two lines `A: <WORD>` / `B: <WORD>`, the words viewers type),
   `topic.txt` (line 1 «<STORY> · Part n — <one-line logline>», line 2 «style: <the look>»). Then update SERIES/SERIES.md
   (the part's summary in 3 lines, the two branches you planned for the next part, open/closed) and SERIES/CAST.md.
   ⟶ SIGN-OFF GROWTH/PACKAGING (title + cover promise = the first 2 s) and SHOWRUNNER (the last yes) before video.mp4.
   Last `order.progress`: story · part, review rounds, final scores. The hub uploads the Short at the hour.

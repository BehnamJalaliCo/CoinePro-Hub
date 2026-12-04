# MAKE THE CALL — the DAILY LONG story (YouTube, 16:9, ~8 min) + its cuts. YOU = THE WHOLE FILM CREW (Claude).

**Order F-0438 / work W-001562 (Long 02): finish it under README_v1.md, not this file.**

One long video EVERY day on @MakeTheCalls (owner 2026-12-04: «هر روز یک ویدیو بلند، مثل دات‌کوین و بی‌جی‌تک»), ~8
minutes, each picture 4–6 s on screen, made by the FULL CREW because it must be outstanding; from it ONE reel/Short
(the owner posts it on Instagram himself; the hub puts the same file on YouTube Shorts) and THREE promo Shorts that
send viewers to the episode. The length is ONE parameter: `KIT/format.json` `target_minutes` (~14 once ChatGPT holds
400–500 pictures a day). **`python3 -I KIT/tools/fmt.py --day <your publish day YYYY-MM-DD>` prints every number of your long** (each publish day keeps its own length: format.json minutes_by_day) (the film's window, shots,
words, chapters, the picture caps): use ITS numbers wherever this file says «fmt».
The bar: Long 01 «You Bought a $500 Storage Unit. There Was $2 Million Inside.» (COMMON/long/long01/script.md) with
every fix of its viewer review (COMMON/STORY_BIBLE.md «Retention rules»). The video goes out at **21:00 New York**
(= 05:30 Tehran in US winter; the hub's uploader publishes it). Work alone: never `order.ask`, never `workshop.run`.
A turn has at most 60 minutes; the long takes many turns; **NOTES.md** (read it FIRST every turn) says what is done,
what waits and why.

KIT = /home/studio/kits/makethecall-long · COMMON = /home/studio/kits/makethecall-common · KIT_EP =
/home/studio/kits/makethecall-episodes (retired daily Shorts: its series/CAST.md cast may cross over) · PCKIT =
/home/studio/kits/prochart-reels (ASR venv PCKIT/asr/venv, render venv PCKIT/venv-render: PY below).
SERIES = KIT/series (the ONLY kit folder you write in: LONGS.md, CAST.md; votes.json is written by the hub).

## FIRST read COMMON/README.md (the CREW), COMMON/STYLE.md, COMMON/STORY_BIBLE.md (+ «Retention rules»),
## COMMON/CHARACTERS.md («Voice acting»), COMMON/characters/SHEETS.md, SERIES/LONGS.md, SERIES/CAST.md,
## SERIES/votes.json, KIT/engine/ENGINE_README.md (+ «Audio edit», «Cuts») and the model script COMMON/long/long01/script.md.

## The owner's rules (never change)
- **One picture player for the whole video** («یا جمنای یا چت جی پی تی»): ChatGPT (`gpt`). Never a mix inside one long.
- **Never a substitute, never a missing shot** (owner 11-27: fix, then build): a wrong picture is asked again; a
  shot that cannot be made is REWRITTEN (a simpler picture), never faked, skipped or replaced by another shot's still.
- **Never silent:** no build without every voice line; a voice quota out = wait, late with a voice.
- **Never a repeat:** your order lists the channel's topics; SERIES/LONGS.md lists every long. New story, new world.
- **Precise audio edit, no crackle** (owner 12-02/12-03): KIT/engine/ENGINE_README.md «Audio edit» is the law; its
  gates (voice_clean, the 20 ms release, the mix gate) stop the build AND the cuts: never edit them to pass.
- **Props only where a shot names them; sheets with empty hands** (owner 12-03, Dex's burger): the sheet gate below.
- **The crew signs every step** (owner 12-03), **every video gets a meticulous viewer review before it goes out**
  (PIPELINE step 6), **every Short gets its own cover** (owner 11-18).
- Not for kids; no real people's likeness; no real brands or logos; no readable text in the pictures; facts on
  cards are true and general (COMMON/STORY_BIBLE.md); never investment, legal or tax advice.

## The clock (Tehran time; the order names the day D and its hour 05:30)
| when | what |
|---|---|
| D−2 06:00 (the order; ~47 h ahead) → ~noon | Turns 1–3: story, script, direction (+ the cuts plan), cast sheets, YouTube text, voices + voice check |
| D−2 from ~noon | **Pictures**: `pics.py next` as often as it gives room (a ChatGPT picture takes ~2 min and ALL pages share ONE lane: ~110–150 calls = 4–6 h of the lane). Most of them the same Tehran day. |
| D−1 from 00:00 Tehran (20:30 UTC) | The rest and the redos; the contact sheet; **the build** (`tools/build.py`, ~1.5 h for 8 minutes + ~20 min of cuts) |
| D−1 when built | The review of the long AND of the four cuts (≤ 3 rounds of fixes) |
| **D 03:30 at the latest** | out/ complete (the hub publishes at 05:30; a package more than 90 min late waits for the next 21:00 New York) |
Two longs overlap every day (yours at day 2, the next one at day 1): the caps below are shared, so ask early.
**A PULLED order** (the last paragraph of its order says «پیش‌کشی»; owner 2026-12-04: the ChatGPT seat must never idle): the hub placed
it up to 3 days BEFORE D−2 because the picture queue was empty. Nothing else changes: same D, same 05:30 publish, same
crew, gates and caps. Do turns 1–3 and then ask the pictures at once (`pics.py next` as often as it gives room); the
build may come any time before D 03:30. More longs are open at once then: claim your story in SERIES/LONGS.md in
turn 1 so no other open long takes the same one.

**The picture budget:** the ChatGPT seat makes 400 pictures a Tehran day for ALL the owner's pages (the others take
~30–60). `KIT/tools/pics.py` keeps three caps (numbers from fmt): this long's calls in a Tehran day (160), its calls
waiting at once (20), and ALL Make The Call longs together in a Tehran day (300: it reads the sibling works' ledgers).
A refused call (`429`, «per_day»: the hub's day cap) is NOT ChatGPT's limit: `pics.py skipped NNN per_day`, write
«WAITING: 00:00 Tehran for the picture cap» in NOTES.md and end the turn; ask again after 00:00 Tehran.

**A woken turn with nothing to do** (pictures still coming, the cap, the build still running): read NOTES.md, check
the ONE thing it waits for with one command, write one line, end the turn. Never redo work, never spend a turn.

## Steps (`order.ack` the plan; `order.progress` each step; NOTES.md keeps your place)
**The crew signs every step** (COMMON/README.md «The CREW»: you play each of the 14 roles in turn; each writes
`SIGN-OFF <ROLE>: OK|FIX — <line>` in NOTES.md after ITS checks; the next step starts only after the gate's sign-offs;
an «OK» without the checks done is a lie, the next role sends the work back). Gates below: «⟶ SIGN-OFF …».
1. **Which story** (SERIES/LONGS.md): an OPEN long whose Part 2 is due (≥ 6 days old, no Part 2 in the last 7 days)
   → its Part 2, following the winning vote in SERIES/votes.json (real counts only: «61% of you said WIRE»; no counts
   = «You chose to wear the wire.» — never an invented percentage). Else the «Up next» the last long promised. Else a
   NEW standalone story from COMMON/STORY_BIBLE.md «Topics», a world unlike every block in LONGS.md and your order's
   list. `topic.claim` "MAKE THE CALL LONG: <title>". Write `out/topic.txt` now (line 1 «LONG NN «<Title>» — <one-line
   logline>», line 2 «style: <the look>») — the hub's never-twice list reads it. ⟶ SIGN-OFF SHOWRUNNER (the story
   and its one-line hook).
2. **Script** `build/script.md` in the model's format (COMMON/long/long01/script.md): the CAST block (each character's
   look in one line: face, hair, clothes — NO prop), the LOCATIONS block (each place with its time of day), then
   fmt's chapters as `### CHAPTER n — TITLE` and **fmt's shots** `NNN | X: line | PICTURE` (X = the speaker's letter,
   one line per shot; each shot = one picture on screen 4–6 s: a longer line gets a reaction shot or an insert),
   **fmt's spoken words**. An 8-minute film is tighter than Long 01: fewer scenes, every one earns its place. The
   retention spine:
   - **Cold open ≤ 20 s**: the first spoken line holds the money and the threat within 3 s; the thumbnail's money shot
     on screen in the first 5 s; a flash-forward at the climax; no logo; then the title card over a moving picture.
   - **Open loops:** by 30 s promise a payoff that lands only at the end; keep 1–2 loops open at all times.
   - **A decision every ~3 minutes** (2 in 8 minutes): the red phone rings, two choices on screen, «Pause here. Pick
     one.»; the story never makes the pick in the next line (STORY_BIBLE rule 6).
   - **Chapter cliffhangers;** re-hooks at ~25/50/75 %; explainers ≤ 15 s, acted inside the scene; **2–4 CASE FILE
     facts**, true and general.
   - **Characters play the beats: narration ≤ 55 % of the lines** (pics.py lint counts it; the narrator connects).
   - **The end (last ~45 s):** the twist, the VOTE (two one-word choices, «Comment A or B — Part 2 follows the
     winning vote»), the **teaser of the next long** (= the «Up next» you write into LONGS.md), the subscribe beat (a
     reason, never begging), then the 10 s end screen (direction.json `end_screen_s` 10, alive).
   Every line: second person, spoken American English, numbers as words, ≤ 22 words, no style notes in it.
   PICTURE: one clear moment (who, doing what, where, the light, the EMOTION word of its line), the cast by NAME in
   CAPITALS, never text; a prop only in the PICTURE line of the shot that needs it; every PICTURE line names its place
   in CAPITALS from LOCATIONS. `cd build && python3 -I KIT/tools/pics.py lint` must say «lint clean» (props in looks,
   lower-case names, places, the narrator share, the SHEET GATE). ⟶ SIGN-OFF HEAD WRITER, STORY EDITOR (read it
   aloud as a stranger: clear, no hole, no dead 20 s, facts true; time it: inside fmt's window).
3. **direction.json** (KIT/engine/ENGINE_README.md «direction.json», the model KIT/engine/direction.example.json):
   the title card, HUD ranges (every meter explained once, readable on a phone), case files (exact wording),
   decisions, the vote, shock shots, comic words, the FX lists (rain/neon/lamp only where the picture shows them), the
   music per chapter (it CHANGES with the story), an SFX cue on every on-screen event, the thumbnail, AND **`cuts`**
   (ENGINE_README «Cuts»: the reel 55–90 s that stands alone and ends on the episode's open question, three promos
   20–50 s that each end on a cliffhanger only the episode answers; each a hook ≤ 6 words, a title, a caption, a
   cover shot). In NOTES.md: the PROPS table (prop → the only shots that name it) and the performance note of every
   line (emotion, for the voices). ⟶ SIGN-OFF DIRECTOR, CINEMATOGRAPHER (sizes vary, eyelines, light), PRODUCTION
   DESIGNER (places, props table, wardrobe), COMPOSER (the score per chapter), EDITOR (the cuts' ranges).
4. **Cast — THE SHEET GATE**: YOU is always the main sheet. Returning characters: their ids in SERIES/CAST.md (and
   KIT_EP's). **A sheet that still holds a prop (CAST.md says «SHEET HOLDS …») is never attached: `pics.py prompt`
   refuses every shot that names that character** until you remake the sheet (COMMON/characters/SHEETS.md, one gpt
   call, empty hands) and put its new id in SERIES/CAST.md (the note goes). A new character = first ONE ChatGPT call
   for its sheet (seat creative, kind image, placement **banner**, player gpt, `file_ids` = the main sheet first;
   prompt: SHEETS.md's) → look at it (empty hands, no text) → its file id + look (no props) + its OWN Gemini voice
   (COMMON/CHARACTERS.md: age and temper; never the narrator's Orus) → SERIES/CAST.md.
   `python3 -I KIT/tools/pics.py sent sheet:<NAME> <CR-ref>` for each (sheets count in the day's budget).
   ⟶ SIGN-OFF CHARACTER DESIGNER.
5. **Voices** (before the pictures: a line may change): `speech.make` one line per call, the character's OWN voice of
   CAST.md (narrator Orus, never a character; the hub no longer forces Orus), `style` always "" and the emotion of the
   director's performance note in the FULL director form (COMMON/CHARACTERS.md «Voice acting»: `text_fa` = AUDIO
   PROFILE + SCENE + DIRECTOR'S NOTES + «#### TRANSCRIPT» + the exact line, ≤ 470 characters; a style is read aloud;
   hub-side the same template: COMMON/tools/voice_make.py `who`/`scene`/`emotion`) → `build/voice/sNNN_X.ogg` +
   `build/voice/items.json` (`[{"name": "s001_N", "voice": "Orus", "text": "<the exact line>"}]`). Then copy
   KIT/engine/* into build/, run the ASR (`cd build && nice $ASR -I tools/run_asr.py $MODEL`, ENGINE_README) and
   `python3 -I KIT/tools/voice_check.py` (in build/): every BAD line is made again. Then `$PY -I voice_clean.py voice
   build/asr_raw.json` (the TTS tail-noise check): CUT lines are fine, REMAKE lines are made again. LISTEN-check every
   character line: the emotion of its note is heard, nothing of the notes is spoken (an added word = BAD).
   ⟶ SIGN-OFF VOICE DIRECTOR.
6. **Pictures — ONE player, the budget kept** (`cd build && python3 -I KIT/tools/pics.py plan` once):
   - `pics.py next` names the shots you may ask for now. One `substitute.call` per shot: seat **creative**, kind
     **image**, placement **banner** (16:9, 1672×941), player **gpt**; prompt and file_ids = EXACTLY what
     `python3 -I KIT/tools/pics.py prompt NNN` prints (PROMPT_STYLE.txt with its PROPS sentence + each named
     character's look without props + the carried place + «SHOT: …»; never typed by hand; fix its warnings first; a
     STOP = the sheet gate). `pics.py sent NNN <CR-ref>` right after each call.
   - When a picture comes back: save the creative's OWN file (1672×941) as `build/pics/NNN.png`, LOOK at it (faces
     and clothes as the sheets, hands not broken, no letters/numbers/logos, faces not at an edge nor in the bottom
     fifth, the place and the light of the story) and write its CONTINUITY row in NOTES.md (who, wardrobe, WHAT EACH
     HAND HOLDS vs the PICTURE line — a prop the line does not name is a redo —, place + light vs the last shot).
     Good → `pics.py done NNN`; wrong → `pics.py redo NNN "<what>"` and ask again with the fix (≤ 2 more tries; then
     rewrite the PICTURE line simpler and ask again).
   - **The half rule:** if ChatGPT ITSELF is limited (the call ends `limited`, not the hub's `per_day`) before half
     the shots are done → `pics.py player gemini` (the WHOLE long to Gemini, never a mix). After half → wait.
   - All in: the contact sheet, read in order as the viewer will. ⟶ SIGN-OFF CINEMATOGRAPHER, PRODUCTION DESIGNER,
     CHARACTER DESIGNER, COLORIST (one palette per scene).
7. **YouTube text** (while pictures come): `out/title.txt` (≤ 70 characters, second person, the hook and the stakes,
   honest, no «#Shorts»); `out/caption.txt` = the description: 2–3 hook lines, a blank line, the chapters (the hub
   puts out/chapters.txt here when they are missing), «You make the call 👇 Comment A or B. Part 2 follows the
   winning vote.» (a Part 2: its closing question), «Every case file in this story is a real rule about <subject>.
   Rules vary by state and country. This is a story, not legal or financial advice.», «A new story every day at
   9 PM ET. Subscribe and make the next call.», then exactly 3 hashtags (#makethecall + 2 that fit); `out/tags.txt`
   (12–20 comma-separated tags, ≤ 450 characters); `out/vote.txt` (`A: WORD` / `B: WORD`); `out/pin.txt` (≤ 300
   characters: the vote question + «Reply with one word.»). ⟶ SIGN-OFF GROWTH/PACKAGING (the title and thumbnail
   promise exactly what the first 30 s deliver; the cuts' hooks and titles honest too).
8. **Build — by the kit's own tools, NOT Hydrogen** (2026-12-04: Hydrogen's only free account cannot carry a daily
   long; the engine is data-driven, so its scripts make the film). Every picture `done` (`pics.py status` says ALL
   DONE), every voice clean, `script.md`, `direction.json` (with `cuts`) in build/. A sound with no synth: write a
   `synth_<name>` in build/build_audio.py yourself (through add_mono). A HUD label: build/template.html. Then, in
   the work folder: `python3 -I KIT/tools/build.py --detach` → `build.py --wait` on later turns (exit 3 = still
   running: end the turn). The chain: ASR → stills → episode → audio (+ the CRACKLE gates) → the mix ASR check →
   the render (out/long.mp4, out/long_1440.mp4, thumbnail, chapters, qc/sheet.jpg) → the CUTS (cuts/: the reel + 3
   promos, their covers, their own gates, qc/cuts_sheet.jpg). A failed step names its fix; then `--detach --from
   <step>`. Hydrogen ONLY if the ENGINE itself must change (a new effect no direction field gives): `agy-build ...
   --model gemini-4-hydrogen-medium`, one run, its tokens written in NOTES.md (pro3 is the only account: ~22 M tokens
   a week for ALL pages).
9. **Review (you are the editor AND a stranger watching)** — the long: qc/sheet.jpg + 10 frames you pull yourself at
   random times + every decision, case file and the vote card + ffprobe/ebur128 (−14 ±0.5 LUFS, TP ≤ −1) + the mix
   ASR check (every line, in order) + qc/voice_clicks.json empty + the thumbnail at 160 px + LISTEN to every character
   line + WATCH the first 60 s, every chapter boundary and the last 60 s as a stranger (would you stay?). The cuts:
   qc/cuts_sheet.jpg + WATCH each of the four whole (the hook in frame 0, captions readable, no frame cut mid-word,
   the end card, the cover at 160 px: one readable hook, the face, the money). Score hook, story, clarity, pacing,
   characters, pictures, continuity (props!), motion, captions, sound, voice acting, music, end/vote,
   title/thumbnail promise, each cut. ⟶ SIGN-OFF EDITOR, SOUND DESIGNER, COMPOSER, COLORIST, VOICE DIRECTOR,
   SCRIPT SUPERVISOR/QC (each with its score). Anything below 9/10 → fix (build/ files, a picture redo, a voice
   remake, direction.json) → `build.py --detach --from <step>` (cuts only: `--only cuts`) → review again (≤ 3 rounds).
   Never deliver below the bar: `order.progress` why and end the turn.
10. **Deliver** — out/ holds ONLY: `title.txt`, `caption.txt`, `chapters.txt` (copy of build/out/chapters.txt),
   `tags.txt`, `vote.txt`, `pin.txt`, `topic.txt`, `thumbnail.jpg` (copy of build/out/thumbnail.jpg), and
   **`video.mp4` copied in LAST** (build/out/long_1440.mp4; the 1080p long.mp4 only if the 1440 encode failed). The
   cuts stay in the work folder's `cuts/` (NEVER in out/: out/ is the long's package): `cuts.json` + reel.mp4,
   promo1–3.mp4 and their `_cover.jpg` — every `ok`. Then update SERIES/LONGS.md (this long's block: logline, world,
   twist, decisions, case files, vote words, the two branches of its Part 2, «Up next», the cuts' hooks) and
   SERIES/CAST.md. Last `order.progress`: title, length, review rounds, scores, pictures by Tehran day, the cuts.
   The hub closes the session when video.mp4 and caption.txt are in out/. Before video.mp4 goes in:
   ⟶ SIGN-OFF GROWTH/PACKAGING and SHOWRUNNER (the last yes: «I would watch this to the last second»).

## What the hub does with it (automations/sites/makethecall/youtube.py, every 10 minutes)
- At the hour (05:30 Tehran = 21:00 New York): checks the package (16:9, fmt's window, −14 LUFS, thumbnail, chapters,
  vote), uploads it once (Public, Education, not for kids), sets the thumbnail, puts it in the «Make The Call — Long
  Stories» playlist. (The pinned comment stays OFF: it once landed under a stranger's video.)
- As soon as the work is queued: copies cuts/ (only the cuts whose gates passed) to the hub, and the reel + its
  cover + its caption to /home/Hub/makethecall/reels/<the long's day>/ for the owner's Instagram post.
- Once the long is public: the four Shorts on the next New York day (promo1 08:30, the reel 12:30, promo2 16:30,
  promo3 19:30 ET), each Public, its description with the episode's link and title, its cover as the custom
  thumbnail (checked on YouTube's public side). (The Shorts' «Related video» link: Studio refuses its picker to the
  Editor account the hub signs in with, tested 12-04 — so the promos send viewers to the CHANNEL: the hook, the end
  card and the title must make the episode worth finding.)
- The comments' votes are counted into SERIES/votes.json every 30 minutes.

# MAKE THE CALL — the DAILY LONG story (YouTube, 16:9, 27 min from the 12-08 long) + its cuts. YOU = THE WHOLE FILM CREW (Claude).

**RULE 0, ABOVE ALL (owner 2026-12-05): ORIGINAL, NEVER MASS-PRODUCED — COMMON/ORIGINALITY.md. ⟶ SIGN-OFF ORIGINALITY before
the build (showrunner + story editor); an open FIX = nothing is built or published.**

**Order F-0438 / work W-001562 (Long 02): finish it under README_v1.md, not this file.**

One long video EVERY day on @MakeTheCalls (owner 2026-12-04: «هر روز یک ویدیو بلند، مثل دات‌کوین و بی‌جی‌تک»),
**25–30 minutes (27) from the 12-08 long, a NEW picture every 4 seconds** (owner 2026-12-04 ~22:10Z/22:30Z: the
ChatGPT picture seat busy all day, top quality; the 12-06 long is 8 min and the 12-07 one 14 min with 4–6 s pictures),
made by the FULL CREW because it must be outstanding; from it ONE reel/Short
(the owner posts it on Instagram himself; the hub puts the same file on YouTube Shorts) and THREE promo Shorts that
send viewers to the episode. The length is ONE parameter: `KIT/format.json` `target_minutes` (~14 once ChatGPT holds
400–500 pictures a day). **`python3 -I KIT/tools/fmt.py --day <your publish day YYYY-MM-DD>` prints every number of your long** (each publish day keeps its own length: format.json minutes_by_day) (the film's window, shots,
words, chapters, decisions, open loops, case files, voice lines, the picture caps): use ITS numbers wherever this file
says «fmt» — they win over any number written below.

## ⟨2026-12-04⟩ THE 27-MINUTE LONG (publish days from 2026-12-08) — read with the steps below
- **THE SPINE** (owner: «محور داستانی خوبی داشته باشه که کاربر تا ثانیه آخر میخکوب بشینه» — the viewer nailed to the
  seat to the last second). ONE story, ONE goal, ONE clock:
  1. **By 1:00** the viewer knows what YOU must get / save / escape, **by when** (a clock in hours or days, on the HUD
     and said aloud) and what is lost if he fails. Every scene moves him toward or away from that goal; a scene that
     does neither is cut. No second plot, no detour longer than 30 s.
  2. **Stakes rise every chapter** (money → someone he loves → his freedom or life); never back down to lower stakes.
  3. **An open loop or a cliffhanger every 2–3 minutes** (fmt «open loops»): every chapter ends on a question only the
     next chapter answers; between chapter ends, a re-hook line («And that was not the worst part.») or a reveal.
     Never more than 3 minutes without one loop closing and a new one opening.
  4. **Acts for ~27 min:** ACT 1 (0–7) the hook, the goal, the clock, the first decision · ACT 2a (7–14) the plan meets
     complications → **the MIDPOINT TWIST at ~13–15 min** (the truth flips: an ally lies, the money is not what it
     seems — the goal stays, the way changes) · ACT 2b (14–21) the clock tightens, ALL IS LOST at ~20–21 · ACT 3
     (21–end) the last plan, the climax, **the payoff in the last minute** (the opening flash-forward and every big
     loop paid; nothing the end uses appears for the first time in ACT 3) → the twist, the VOTE, the next-story tease.
  5. **Decisions** (fmt: 4–6): each at a chapter end or an act break, never two within 3 minutes; each one matters
     (STORY_BIBLE rule 6). The vote at the end is the last one.
  6. In NOTES.md the **SPINE table** before any voice is made: `mm:ss | beat (GOAL / CLOCK / LOOP OPENED n / LOOP
     CLOSED n / TWIST / DECISION / PAYOFF) | shot NNN`, timed by the words (≈ 2.6 words a second). Gates: HEAD WRITER
     signs the spine (goal + clock by 1:00, midpoint twist, payoff); STORY EDITOR signs the timing (no gap > 3 min
     between loop events, no dead 20 s, the clock never forgotten for > 4 min); DIRECTOR signs that every chapter ends
     on a cliffhanger picture; at the review (step 9) the EDITOR watches every chapter end and the midpoint, and the
     SHOWRUNNER's last yes is «I would watch this to the last second».
- **ONE story world, its cast first** (owner 2026-12-04): SERIES/characters/ (README.md + <NAME>/sheet.png + card.md:
  sheet file id, look, voice, first story) holds every main character. The spine of the universe is **YOU + DEX + MOM
  + GRANDMA JUNE**; villains may return. Cast a long from this folder FIRST (at least two recurring characters with
  real stakes); invent a new one only when the story needs it. **Every new main character, or a remade sheet, is
  registered in the SAME turn its sheet is checked:** `python3 -I KIT/tools/pics.py cast NAME --sheet <its .png>
  --id <its hub file id> --look "<face, hair, clothes>" --voice <Voice> --first "Long NN" --who "<role>"` — it writes
  SERIES/characters/<NAME>/, its README row and its SERIES/CAST.md row (the hub copies the folder back to
  /home/Hub/makethecall/characters/ every 30 minutes). From the 12-08 long on, `pics.py prompt` STOPS at a shot that
  names a character whose sheet is not registered there with the same file id (KIT_EP's cast too).
- **Voices are the scarce part:** every shot carries ONE voice line (the engine times each picture by its line), so a
  27-minute long needs ~400 lines (fmt «voice lines»), and the Gemini voice keys made ~130–220 lines a Pacific day for
  ALL pages (then «quota»; new quota 11:30 Tehran). So: write the script chapter by chapter over turns (NOTES.md keeps
  the place), make the voices **chapter by chapter**, and as soon as a chapter's voices passed voice_check and
  voice_clean, **ask that chapter's pictures** (`pics.py next` names shots in order; ask only shots whose voices are
  done) — the picture seat never waits for the last voice, the voices never wait for the pictures. A «quota» answer =
  `order.progress` «WAITING: voice quota (11:30 Tehran)», end the turn; never a silent or a narrator-substitute line.
- **The clock of a 27-minute long:** the order comes ~47 h ahead (or earlier, pulled ahead). Script + spine: turns
  1–3; voices: as the quota gives (1–2 days); pictures: ~520 calls (fmt) at ~1.5 min each = 13+ h of the shared lane,
  over 1–2 Tehran days (`pics.py` keeps this long's day cap, the channel cap, and gives the longs published BEFORE yours
  their calls first); the build ~5–6 h (the render alone ~4–5 h: one render at a time in the workspace) + the cuts; the
  review ≤ 3 rounds (a re-render costs hours: fix with `--from` the latest step that needs it). out/ complete by D
  03:30 Tehran.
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
| D−2 from ~noon | **Pictures**: `pics.py next` as often as it gives room (a ChatGPT picture takes ~1.5–2 min and ALL pages share ONE lane: fmt's calls; a 27-min long ~520 = 13+ h of the lane, from the first chapter whose voices are done). |
| D−1 from 00:00 Tehran (20:30 UTC) | The rest and the redos; the contact sheet; **the build** (`tools/build.py`, ~1.5 h for 8 minutes, ~5–6 h for 27, + the cuts) |
| D−1 when built | The review of the long AND of the four cuts (≤ 3 rounds of fixes) |
| **D 03:30 at the latest** | out/ complete (the hub publishes at 05:30; a package more than 90 min late waits for the next 21:00 New York) |
Two longs overlap every day (yours at day 2, the next one at day 1): the caps below are shared, so ask early.
**A PULLED order** (the last paragraph of its order says «پیش‌کشی»; owner 2026-12-04: the ChatGPT seat must never idle): the hub placed
it up to 3 days BEFORE D−2 because the picture queue was empty. Nothing else changes: same D, same 05:30 publish, same
crew, gates and caps. Do turns 1–3 and then ask the pictures at once (`pics.py next` as often as it gives room); the
build may come any time before D 03:30. More longs are open at once then: claim your story in SERIES/LONGS.md in
turn 1 so no other open long takes the same one.

**The picture budget:** the ChatGPT seat makes 700 pictures a Tehran day for ALL the owner's pages (100 kept for the
others). `KIT/tools/pics.py` keeps the caps (numbers from fmt --day): this long's calls in a Tehran day, its calls
waiting at once (20), and ALL Make The Call longs together in a Tehran day (600: it reads the sibling works' ledgers),
and the longs published BEFORE yours get their remaining shots first (`pics.py plan --day <your publish day>`).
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
   logline>», line 2 «style: <the look>») — the hub's never-twice list reads it. ⟶ SIGN-OFF SHOWRUNNER + the ORIGINALITY line vs LONGS.md (COMMON/ORIGINALITY.md) (the story
   and its one-line hook).
2. **Script** `build/script.md` in the model's format (COMMON/long/long01/script.md): the CAST block (each character's
   look in one line: face, hair, clothes — NO prop), the LOCATIONS block (each place with its time of day), then
   fmt's chapters as `### CHAPTER n — TITLE` and **fmt's shots** `NNN | X: line | PICTURE` (X = the speaker's letter,
   one line per shot; each shot = one picture on screen for fmt's hold (from 12-08: ~4 s, so a line is ~8–11 words; a
   longer thought is split over two shots: the line goes on, the picture changes to a reaction or an insert),
   **fmt's spoken words**, fmt's chapters, decisions, open loops and case files; a 27-minute long: THE SPINE above,
   its table in NOTES.md first. The retention spine:
   - **Cold open ≤ 20 s**: the first spoken line holds the money and the threat within 3 s; the thumbnail's money shot
     on screen in the first 5 s; a flash-forward at the climax; no logo; then the title card over a moving picture.
   - **Open loops:** by 30 s promise a payoff that lands only at the end; keep 1–2 loops open at all times.
   - **Decisions: fmt's number** (8 min: 2; 27 min: 4–6, THE SPINE rule 5): the red phone rings, two choices on screen, «Pause here. Pick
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
   lower-case names, places, the narrator share, the SHEET GATE). ⟶ SIGN-OFF HEAD WRITER, STORY EDITOR, ORIGINALITY (COMMON/ORIGINALITY.md 1–8) (read it
   aloud as a stranger: clear, no hole, no dead 20 s, facts true; time it: inside fmt's window).
3. **direction.json** (KIT/engine/ENGINE_README.md «direction.json», the model KIT/engine/direction.example.json):
   the title card, HUD ranges (every meter explained once, readable on a phone), case files (exact wording),
   decisions, the vote, shock shots, comic words, the FX lists (rain/neon/lamp only where the picture shows them), the
   music per chapter (it CHANGES with the story), an SFX cue on every on-screen event, the thumbnail, AND **`cuts`**
   (ENGINE_README «Cuts»: the reel 55–90 s that stands alone and ends on the episode's open question, three promos
   20–50 s that each end on a cliffhanger only the episode answers; each a hook of 2–6 words that MEANS something
   alone, a title, a caption, and its cover: `cover_picture` (a vertical PICTURE line: one big face + the stake),
   `cover_title` (2–4 words) and `cover_hook` (one line ≤ 48 characters); then `pics.py vplan`: every shot of the cuts
   is redrawn as a 9:16 portrait, owner 12-05: a cut is NEVER the 16:9 film letterboxed on blur). In NOTES.md: the PROPS table (prop → the only shots that name it) and the performance note of every
   line (emotion, for the voices). ⟶ SIGN-OFF DIRECTOR, CINEMATOGRAPHER (sizes vary, eyelines, light), PRODUCTION
   DESIGNER (places, props table, wardrobe), COMPOSER (the score per chapter), EDITOR (the cuts' ranges).
4. **Cast — THE SHEET GATE**: YOU is always the main sheet. Returning characters: their ids in SERIES/CAST.md (and
   KIT_EP's). **A sheet that still holds a prop (CAST.md says «SHEET HOLDS …») is never attached: `pics.py prompt`
   refuses every shot that names that character** until you remake the sheet (COMMON/characters/SHEETS.md, one gpt
   call, empty hands) and put its new id in SERIES/CAST.md (the note goes). A new character = first ONE ChatGPT call
   for its sheet (seat creative, kind image, placement **banner**, player gpt, `file_ids` = the main sheet first;
   prompt: SHEETS.md's) → look at it (empty hands, no text) → its file id + look (no props) + its OWN Gemini voice
   (COMMON/CHARACTERS.md: age and temper; never the narrator's Orus) → **`pics.py cast NAME --sheet … --id …`** (the
   characters folder + its CAST.md row, one command, the same turn). Cast from SERIES/characters/ FIRST.
   `python3 -I KIT/tools/pics.py sent sheet:<NAME> <CR-ref>` for each (sheets count in the day's budget).
   ⟶ SIGN-OFF CHARACTER DESIGNER.
5. **Voices** (before THAT CHAPTER's pictures: a line may change; a 27-minute long: chapter by chapter, see «Voices
   are the scarce part»): `speech.make` one line per call, the character's OWN voice of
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
6. **Pictures — ONE player, the budget kept** (`cd build && python3 -I KIT/tools/pics.py plan --day <your publish
   day YYYY-MM-DD>` once):
   - `pics.py next` names the shots you may ask for now. One `substitute.call` per shot: seat **creative**, kind
     **image**, placement **banner** (16:9, 1672×941), player **gpt**; prompt and file_ids = EXACTLY what
     `python3 -I KIT/tools/pics.py prompt NNN` prints (PROMPT_STYLE.txt with its PROPS sentence + each named
     character's look without props + the carried place + «SHOT: …»; never typed by hand; fix its warnings first; a
     STOP = the sheet gate). `pics.py sent NNN <CR-ref>` right after each call.
   - **The picture feeder** (owner 2026-12-05: the seat never idles): while your turn WAITS for the workshop, the hub
     asks your next `todo` shots itself, exactly as you would (`pics.py next`, `pics.py prompt NNN` with no warning
     and no STOP, your holder, your work), and writes `pics.py sent NNN <CR-ref>` in YOUR ledger. Those are your
     calls: their pictures come into in/ as yours do; look at each and mark it done or redo, as always. It never
     asks a redo, never marks anything, and never while your turn runs (off: `pic_feeder` in flows_off).
   - **The vertical cuts' pictures** (owner 2026-12-05): after the film's shots, `pics.py next` names `vNNN` (a 9:16
     portrait redraw of shot NNN for the cuts) and `cover_<cut>`: the same call with **placement instagram_story**,
     the prompt from `pics.py prompt vNNN` / `cover_<cut>`, saved as `pics/vNNN.png` / `pics/cover_<cut>.png`, looked
     at as every picture (the face out of the bottom third: the captions and the phone's buttons live there).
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
   a week for ALL pages). **⟨2026-12-06⟩ owner: when Hydrogen cannot build, YOU make that engine change yourself at
   once** (Hydrogen cannot = `agy-build --wait` / build/.agy/log.txt ends `AGY_STATUS=QUOTA` («every Google account's Hydrogen quota is used up …»), or `AGY_STATUS=ERROR` with a Google login refusal in the log («Eligibility check failed», «Verify your account», «not currently available in your location», sign in / 401) or exit 127, or the same work fails twice): the same change in build/ (engine files, its ENGINE_README line), the same direction, gates
   and bar; never wait for Hydrogen, never a lesser effect; NOTES.md «engine change: Claude (Hydrogen: QUOTA|LOGIN|FAILED×2)».
9. **Review (you are the editor AND a stranger watching)** — the long: qc/sheet.jpg + 10 frames you pull yourself at
   random times + every decision, case file and the vote card + ffprobe/ebur128 (−14 ±0.5 LUFS, TP ≤ −1) + the mix
   ASR check (every line, in order) + qc/voice_clicks.json empty + the thumbnail at 160 px + LISTEN to every character
   line + WATCH the first 60 s, every chapter boundary and the last 60 s as a stranger (would you stay?). The cuts:
   qc/cuts_sheet.jpg + qc/cuts_covers.jpg + WATCH each of the four whole in a phone-sized window (true 9:16: no
   letterbox, no blur bar, the hook means something, captions readable and clear of the bottom 20 % and the right
   edge, the decision and end cards readable at a glance, no frame cut mid-word; the cover whole, inside the 3:4 grid
   crop and at 160 px: a meaningful title, the hook bar, the face) ⟶ SIGN-OFF VERTICAL (ENGINE_README «Cuts»). Score hook, story, clarity, pacing,
   characters, pictures, continuity (props!), motion, captions, sound, voice acting, music, end/vote,
   title/thumbnail promise, each cut. ⟶ SIGN-OFF EDITOR, SOUND DESIGNER, COMPOSER, COLORIST, VOICE DIRECTOR,
   SCRIPT SUPERVISOR/QC (each with its score). Anything below 9/10 → fix (build/ files, a picture redo, a voice
   remake, direction.json) → `build.py --detach --from <step>` (cuts only: `--only cuts`) → review again (≤ 3 rounds).
   Never deliver below the bar: `order.progress` why and end the turn.
10. **Deliver** — out/ holds ONLY: `title.txt`, `caption.txt`, `chapters.txt` (copy of build/out/chapters.txt),
   `tags.txt`, `vote.txt`, `pin.txt`, `topic.txt`, `thumbnail.jpg` (copy of build/out/thumbnail.jpg), and
   **`video.mp4` LAST, as a hard link** (`ln -f build/out/long_1440.mp4 out/video.mp4`, a copy only if the link is
   refused: a 27-minute film is ~2.9 GB and the disk is shared; the 1080p long.mp4 only if the 1440 encode failed). The
   cuts stay in the work folder's `cuts/` (NEVER in out/: out/ is the long's package): `cuts.json` + reel.mp4,
   promo1–3.mp4 and their `_cover.jpg` — every `ok`, every one vertical (cuts.json `vertical`), SIGN-OFF VERTICAL
   in NOTES.md. Then update SERIES/LONGS.md (this long's block: logline, world,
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

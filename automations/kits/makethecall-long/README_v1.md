# README v1 — ONLY for a long whose order was placed before 2026-12-04 (Long 02, W-001562, order F-0438, now out at
# 05:30 Tehran 2026-12-05): the old 10–13 min rules as they were, so a build in progress is not changed under it.
# (Its pictures: tools/pics.py now allows 160 calls a day.) Every later long: README.md.

# MAKE THE CALL — the LONG story (YouTube, 16:9, 10–13 min). YOU = WRITER + DIRECTOR + EDITOR (Claude). HYDROGEN = BUILDER.

Four long videos a week on @MakeTheCalls (owner 2026-12-02: «۴ ویدیو بلند در هفته»), each a standalone PREMIUM story
in the channel's world, the bar of Long 01 «You Bought a $500 Storage Unit. There Was $2 Million Inside.» (the model:
COMMON/long/long01/script.md, its build in KIT/engine). The order arrives ~47 hours before its hour: the video goes out
at **21:00 New York** (= 05:30 Tehran in US winter; the hub's uploader publishes it). You write the story, storyboard
it, make the pictures and voices through the hub, brief Hydrogen, review like the toughest showrunner alive, and
deliver only world-class work. Work alone: never `order.ask`, never `workshop.run`. A turn has at most 60 minutes;
the long takes many turns over two days; **NOTES.md** (read it FIRST every turn) says what is done, what waits and why.

KIT = /home/studio/kits/makethecall-long · COMMON = /home/studio/kits/makethecall-common · KIT_EP =
/home/studio/kits/makethecall-episodes (the daily Short: its series/CAST.md cast may cross over) · PCKIT =
/home/studio/kits/prochart-reels (ASR venv PCKIT/asr/venv, render venv PCKIT/venv-render) · BUILD = /home/studio/bin/agy-build.
SERIES = KIT/series (the ONLY kit folder you write in: LONGS.md, CAST.md; votes.json is written by the hub).

## FIRST read COMMON/README.md, COMMON/STYLE.md, COMMON/STORY_BIBLE.md, COMMON/CHARACTERS.md, SERIES/LONGS.md,
## SERIES/CAST.md, SERIES/votes.json, KIT/engine/ENGINE_README.md and the model script COMMON/long/long01/script.md.

## The owner's rules (never change)
- **One picture player for the whole video** («یا جمنای یا چت جی پی تی»): ChatGPT (`gpt`). Never a mix inside one long.
- **Never a substitute, never a missing shot** (owner 11-27: fix, then build): a wrong picture is asked again; a
  shot that cannot be made is REWRITTEN (a simpler picture), never faked, skipped or replaced by another shot's still.
- **Never silent:** no build without every voice line; a voice quota out = wait, late with a voice.
- **Never a repeat:** your order lists the channel's topics; SERIES/LONGS.md lists every long. New story, new world.
- **Precise audio edit** (owner 12-02, «صدا هارو درست و دقیق تدوین بکن»; the rain under all of S1E1 was «اذیت کننده»):
  KIT/engine/ENGINE_README.md «Audio edit» is the law for every build.
- Not for kids; no real people's likeness; no real brands or logos; no readable text in the pictures; facts on
  cards are true and general (COMMON/STORY_BIBLE.md); never investment, legal or tax advice.

## The clock (Tehran time; the order names the day D and its hour 05:30)
| when | what |
|---|---|
| D−2 06:00 → noon | Turn 1–2: story, script, direction, cast sheets, YouTube text, voices + voice check |
| D−2 from ~noon | Pictures, day 1: at most **80 calls** (tools/pics.py keeps the count), 20 waiting at once |
| D−1 from 00:00 Tehran (20:30 UTC) | Pictures, day 2: the rest and the redos (≤ 80) |
| D−1 when every picture is in | Hydrogen build (2–3 h), your review, ≤ 3 rounds |
| **D 03:30 at the latest** | out/ complete (the hub publishes at 05:30; a package more than 90 min late waits for the next 21:00 New York) |

**The picture budget (why the clock):** the ChatGPT seat makes 200 pictures a Tehran day for ALL the owner's pages
(the others take ~80–170, the daily Short ~22). One long never takes more than 80 calls in a Tehran day and never
holds more than 20 calls waiting at once (the other pages' pictures go between yours). A refused call (`429`,
«per_day»: the hub's day cap) is NOT ChatGPT's limit: `pics.py skipped NNN per_day`, write «WAITING: 00:00 Tehran
for the picture cap» in NOTES.md and end the turn; ask again after 00:00 Tehran.

**A woken turn with nothing to do** (pictures still coming, the cap, Hydrogen still building): read NOTES.md, check
the ONE thing it waits for with one command, write one line, end the turn. Never redo work, never spend a turn.

## Steps (`order.ack` the plan; `order.progress` each step; NOTES.md keeps your place)
**The crew signs every step** (COMMON/README.md «The CREW»: you play each role in turn; each writes `SIGN-OFF <ROLE>:
OK|FIX — <line>` in NOTES.md; the next step starts only after the gate's sign-offs). Gates below: «⟶ SIGN-OFF …».
1. **Which story** (SERIES/LONGS.md): an OPEN long whose Part 2 is due (≥ 6 days old, no Part 2 in the last 7 days)
   → its Part 2, following the winning vote in SERIES/votes.json (real counts only: «61% of you said WIRE»; no counts
   = «You chose to wear the wire.» — never an invented percentage). Else the «Up next» the last long promised. Else a
   NEW standalone story from COMMON/STORY_BIBLE.md «Topics», a world unlike every block in LONGS.md and your order's
   list. `topic.claim` "MAKE THE CALL LONG: <title>". Write `out/topic.txt` now (line 1 «LONG NN «<Title>» — <one-line
   logline>», line 2 «style: <the look>») — the hub's never-twice list reads it. ⟶ SIGN-OFF SHOWRUNNER (the story
   and its one-line hook).
2. **Script** `script.md` in the model's format (COMMON/long/long01/script.md): the CAST block (each character's look
   in one line), the LOCATIONS block (each place in one line: the pictures carry the last named place), then 4–6
   `### CHAPTER n — TITLE` chapters and **90–115 shots** `NNN | X: line | PICTURE` (X = the speaker's letter, one line
   per shot), **1,500–1,900 spoken words** (≈ 150 a minute → 10:30–12:30 with the cards). The retention spine:
   - **Cold open ≤ 20 s** (shots 001–004ish): the flash-forward at the climax («In seventy-two hours, three people
     will be looking for you.»), no logo, no intro, a burning question by 8 s; then the title card.
   - **Open loops:** by 30 s promise a payoff that lands only at the end; keep 1–2 loops open at all times.
   - **A decision every ~3 minutes** (2–3 in the film): the red phone rings, two choices on screen, «Pause here. Pick
     one.», the narrator says what most people would do and moves on.
   - **Chapter cliffhangers:** every chapter but the last ends on a turn or a question; re-hooks at ~25/50/75 %.
   - **3–5 CASE FILE facts**, true and general (STORY_BIBLE rules; «Rules vary by state» where they do).
   - **The end (last ~60 s):** the twist lands, the final VOTE (two one-word choices, «Comment A or B — Part 2
     follows the winning vote»; a Part 2 instead asks one closing question), the **teaser of the next long** («Next
     time on Make The Call: …» = the «Up next» you write into LONGS.md), the **subscribe beat** (a reason, never
     begging), then a 10 s end screen (direction.json `end_screen_s`, default 10: room for YouTube's end-screen
     cards; Long 01's 20 s static card was where the last viewers left).
   Every line: second person, spoken American English, numbers as words, ≤ 22 words, no style notes in it.
   PICTURE: one clear moment (who, doing what, where, the light), the cast by NAME in CAPITALS (DEX, never «Dex»: the
   sheet is attached only for a name the builder finds), never text. **Props:** a CAST look is face, hair and clothes
   only (never «always eating», «holding a coffee»: a look goes into EVERY shot of that character — Long 01's Dex had
   a burger in 18 of 21 shots); a prop is named in the PICTURE line of the shot that needs it, and only there.
   Every PICTURE line names its place in CAPITALS from the LOCATIONS block (every place the story visits is in it,
   with its time of day: «YOUR STREET: a quiet suburban street, night»), never left to the carried place (Long 01:
   «your street» shots drawn in the bank lobby). `cd build && python3 -I KIT/tools/pics.py lint` must say «lint
   clean». Also COMMON/STORY_BIBLE.md «Retention
   rules». ⟶ SIGN-OFF HEAD WRITER, STORY EDITOR (read it aloud as a stranger: clear, no hole, no dead 20 s, facts true).
3. **direction.json** (KIT/engine/ENGINE_README.md «direction.json», the model KIT/engine/direction.example.json):
   the title card, HUD ranges that follow the story (cash, heat, trust, clock, place), case files (exact wording),
   decisions, the vote, shock shots, comic words, the FX lists (rain/neon/lamp only where the picture shows them),
   the music per chapter (it CHANGES with the story), an SFX cue on every on-screen event, the thumbnail. In NOTES.md:
   the PROPS table (prop → the only shots that name it) and the performance note of every character line (emotion,
   for the voices, step 5). ⟶ SIGN-OFF DIRECTOR, CINEMATOGRAPHER (shot sizes vary, eyelines, light), PRODUCTION
   DESIGNER (places, props table, wardrobe), COMPOSER (the score per chapter).
4. **Cast**: YOU is always the main sheet. Returning characters: their ids in SERIES/CAST.md (and KIT_EP's). A new
   character = first ONE ChatGPT call for its sheet (seat creative, kind image, placement **banner**, player gpt,
   `file_ids` = the main sheet first; prompt: PROMPT_STYLE + «a character sheet: turnaround front/side/back, four
   expressions, BOTH HANDS EMPTY, no object anywhere on the sheet» + the look, COMMON/characters/SHEETS.md) → look
   at it (empty hands, no text) → its file id + look (no props) + a Gemini voice that fits → SERIES/CAST.md. A
   returning character whose sheet holds a prop (SERIES/CAST.md says so): remake it first (SHEETS.md, one call).
   `python3 -I KIT/tools/pics.py sent sheet:<NAME> <CR-ref>` for each (sheets count in the day's budget).
   ⟶ SIGN-OFF CHARACTER DESIGNER.
5. **Voices** (before the pictures: a line may change): `speech.make` one line per call, the voice of CAST.md
   (narrator Orus, never a character), `style` always "" and the emotion of the director's performance note in the
   FULL director form (COMMON/CHARACTERS.md «Voice acting»: `text_fa` = AUDIO PROFILE + SCENE + DIRECTOR'S NOTES + «#### TRANSCRIPT» + the exact
   line, ≤ 470 characters; a style is read aloud) → `build/voice/sNNN_X.ogg` + `build/voice/items.json`
   (`[{"name": "s001_N", "voice": "Orus", "text": "<the exact line>"}]`). Then copy KIT/engine/* into build/ and run
   the ASR (`cd build && nice $ASR -I tools/run_asr.py $MODEL`, ENGINE_README) and `python3 -I KIT/tools/voice_check.py`
   (in build/): every BAD line is made again. Then `$PY -I voice_clean.py voice build/asr_raw.json` (in build/; the
   TTS tail-noise check, ENGINE_README «Audio edit»): CUT lines are fine (the burst is cut away), REMAKE lines are
   made again. A BAD that is only the ASR mishearing a name («Dex» → «deck») may stay
   when the remade line is heard the same way: write it in NOTES.md. LISTEN-check every character line: the emotion
   of its note is heard, nothing of the notes is spoken (an added word = BAD). ⟶ SIGN-OFF VOICE DIRECTOR.
6. **Pictures — ONE player, the budget kept** (`cd build && python3 -I KIT/tools/pics.py plan` once):
   - `pics.py next` names the shots you may ask for now. One `substitute.call` per shot: seat **creative**, kind
     **image**, placement **banner** (16:9, 1672×941), player **gpt**, `file_ids` = the main sheet
     `720d78c9-0ae9-43c1-aa7c-df657cb39b2e` first, then the sheets of the cast NAMED in that shot (at most 3 more).
     Prompt and file_ids = EXACTLY what `python3 -I KIT/tools/pics.py prompt NNN` prints (PROMPT_STYLE.txt with its
     PROPS sentence + each named character's look without props + the carried place + «SHOT: <the PICTURE line>»;
     never typed by hand; fix its warnings first). `pics.py sent NNN <CR-ref>` right after each call.
   - When a picture comes back: save the creative's OWN file (1672×941, never the hub's composed copy) as
     `build/pics/NNN.png`, LOOK at it: the boy's face and clothes as the sheet, every named character as theirs,
     hands not broken, no letters/numbers/logos, faces not at an edge nor in the bottom fifth, the place and the
     light as the story's, and the CONTINUITY row in NOTES.md (COMMON/README.md «The CREW»: who, wardrobe, WHAT EACH
     HAND HOLDS vs the PICTURE line — a prop the line does not name is a redo —, place + light vs the last shot).
     Good → `pics.py done NNN`; wrong → `pics.py redo NNN "<what>"` and ask again with the fix
     (≤ 2 more tries; then rewrite the PICTURE line simpler and ask again).
   - **The half rule:** if ChatGPT ITSELF is limited (the call ends `limited`, not the hub's `per_day`) before half
     the shots are done → `pics.py player gemini`: the WHOLE long goes to player **gemini** (every shot again, the
     ChatGPT pictures moved aside, never one of them used). After half → wait for ChatGPT (it comes back within
     hours). Never a mix. Gemini's seat is smaller (60 a day for all pages): a Gemini long may deliver late.
   - All in: lay every picture side by side (a contact sheet) and read them in order as the viewer will: the same
     faces, clothes, props only where named, the light of each scene. ⟶ SIGN-OFF CINEMATOGRAPHER, PRODUCTION
     DESIGNER, CHARACTER DESIGNER, COLORIST (one palette per scene).
7. **YouTube text** (while pictures come): `out/title.txt` (≤ 70 characters, second person, the hook and the stakes,
   honest, no clickbait lie, no «#Shorts»; the model: «You Bought a $500 Storage Unit. There Was $2 Million
   Inside.»); `out/caption.txt` = the description: 2–3 hook lines, a blank line, the chapters (the hub puts
   out/chapters.txt here when they are missing), «You make the call 👇 Comment A or B. Part 2 follows the winning
   vote.» (a Part 2: its closing question), one line «Every case file in this story is a real rule about <subject>.
   Rules vary by state and country. This is a story, not legal or financial advice.», «New stories every Sunday,
   Tuesday, Thursday and Saturday at 9 PM ET. Subscribe and make the next call.», then exactly 3 hashtags
   (#makethecall + 2 that fit); `out/tags.txt` (12–20 comma-separated tags, ≤ 450 characters: the story's words
   people search: «storage unit», «found money», «what would you do», «interactive story», «animated story»…);
   `out/vote.txt` (`A: WORD` / `B: WORD`, the words viewers type; a Part 2: the same two words of its closing
   question); `out/pin.txt` (the pinned comment, ≤ 300 characters: the vote question in one line + «Reply with one
   word.»). ⟶ SIGN-OFF GROWTH/PACKAGING (the title and thumbnail promise exactly what the first 30 s deliver).
8. **Build** (every picture `done`, every voice clean): build/ already holds KIT/engine/*; check it has
   `pics/NNN.png` for EVERY shot (`pics.py status` says ALL DONE), `voice/` + `items.json`, `script.md`,
   `direction.json`. Write `build/BRIEF.md` for Hydrogen: "FIRST read ENGINE_README.md (this folder) and
   COMMON/STYLE.md" + this long's script + the shot-by-shot direction (camera, the living layer, the HUD, the comic
   word, the SFX, which shots get parallax ONLY if their matte is clean) + the AUDIO EDIT rules + «run the
   one-command build; look at qc/cut_check and every 30th frame yourself; outputs: out/long.mp4 (1920×1080),
   out/long_1440.mp4 (2560×1440 Lanczos), out/thumbnail.jpg (1280×720 ≤ 2 MB: the boy + the key object + a big
   3-word title, readable at 160 px), out/chapters.txt (first 0:00, every chapter ≥ 10 s), qc/sheet.jpg,
   qc/scores.json, mix ASR check passed; ONE render worker, nice, frames streamed, the render lock; never fake a
   missing picture». `BUILD build build/BRIEF.md --detach --model gemini-4-hydrogen-high --timeout 10800`, then
   `BUILD --wait build` on later turns (exit 3 = still running: end the turn).
9. **Review (you are the editor)**: qc/sheet.jpg + 10 frames you pull yourself at random times + every decision,
   case file and the vote card + ffprobe/ebur128 (−14 ±0.5 LUFS, TP ≤ −1) + the mix ASR check (every line, in
   order) + qc/voice_clicks.json empty (no noise burst at any line end) + the thumbnail at 160 px + LISTEN-analyse
   every character line (the emotion its performance note asked for: energy/pitch moves, not a flat read) + watch
   the first 60 s and every chapter boundary as a stranger (would you stay?). Score hook (first 5 s / 30 s), story,
   clarity, pacing, characters, pictures, continuity (props!), motion, captions, sound, voice acting, music, end/vote,
   title/thumbnail promise. ⟶ SIGN-OFF EDITOR, SOUND DESIGNER, COMPOSER, COLORIST, VOICE DIRECTOR, SCRIPT
   SUPERVISOR/QC (each with its score). Anything below 9/10 → build/notes.md (numbered: shot, time, wrong, must become) → `BUILD build build/notes.md
   --resume <AGY_CONVERSATION_ID> --detach` → wait → review (≤ 3 rounds). Never deliver below the bar:
   `order.progress` why and end the turn.
10. **Deliver** — out/ holds ONLY: `title.txt`, `caption.txt`, `chapters.txt` (copy of build/out/chapters.txt),
   `tags.txt`, `vote.txt`, `pin.txt`, `topic.txt`, `thumbnail.jpg` (copy of build/out/thumbnail.jpg), and
   **`video.mp4` copied in LAST** (build/out/long_1440.mp4; the 1080p long.mp4 only if the 1440 encode failed). The
   video is over the hub's file limit and stays in out/; the hub's uploader reads it there at the hour. Then update
   SERIES/LONGS.md (this long's block: logline, world, twist, decisions, case files, vote words, the two branches of
   its Part 2, «Up next») and SERIES/CAST.md. Last `order.progress`: title, length, review rounds, scores, pictures
   by Tehran day. The hub closes the session when video.mp4 and caption.txt are in out/. Before video.mp4 goes in:
   ⟶ SIGN-OFF GROWTH/PACKAGING and SHOWRUNNER (the last yes: «I would watch this to the last second»).

## What the hub does with it
At the hour (05:30 Tehran = 21:00 New York), automations/sites/makethecall/youtube.py (browser profile `youtube-mtc`,
the channel guard: @MakeTheCalls, UCx5pvetBrJ9lrs0Z_7_F-kg only) checks the package (16:9, 10–13 min, −14 LUFS,
thumbnail, chapters, vote), uploads it once (Public, Education, not for kids), sets the thumbnail, puts it in the
channel's «Make The Call — Long Stories» playlist, pins your pin.txt as the channel's comment, and points the next
daily Shorts' «related video» at it. The comments' votes are counted into SERIES/votes.json every 30 minutes.

# CARTOON DRAMA CRAFT — how to make an animated story series that people watch to the end

> **All new artwork** must use native image generation inside ChatGPT **Chat** through the Hub web
> player. Use `substitute.call` with seat `creative`, kind `image`, player `gpt`. Keep the call reference,
> original file and approved assets. If unavailable, held or slow, record the pending step and resume it
> on the next turn, however long it takes. Check the existing call before retrying a failed request.
> No Work mode, other generator, image API, local substitute or reused placeholder. Continue ordinary
> editing, type, animation, verified source material and speech. Do not deliver a missing picture.

Distilled 2026-12-07 from the hub's first English cartoon series (a second-person «you decide» thriller,
motion comic, 2026-12-01 → 12-07: 3 long episodes and ~7 Shorts on YouTube, ~1,500 ChatGPT pictures, ~1,000 TTS
lines). The series was stopped and its channel removed; everything it LEARNED is here, with the reason behind each
rule. The tools it built live beside this file (`tools/`, start at `tools/README.md`); its cast sheets are kept at
`/home/Hub/cartoon-characters/` on the hub.

Read this before starting ANY animated / motion-comic / cartoon-drama series, in any language. A rule marked
**(owner)** came from the owner and is not negotiable; a rule marked **(measured)** came from a failure we measured.

---------------------------------------------------------------------------------------------------------------------

## 0. Rule zero — original, never mass-produced (owner)

YouTube does not monetize «inauthentic» content (YPP rule, renamed from «repetitious content» 2025-07-15; the July
2026 clarification splits it into generic / repetitive / template-based content, off-putting content, and AI personas
talking about topics). YouTube's own examples are exactly what a careless automated story channel looks like:
**narrated stories with only superficial differences** and **slideshows that share the same narration**. One bad
pattern can cost the WHOLE channel its monetization. AI as a tool is fine; the work must be clearly original.

Every video must show:
1. **A new story, not a re-skin** — new premise, turns and ending; check the series ledger (every episode's logline,
   turns, title pattern, thumbnail layout) before writing. If the spine (goal, clock, twist, payoff) of an earlier
   episode fits, it is the same story: write another.
2. **No template scenes or lines** — no fixed intro, no stock opening sentence, no narrator filler phrase, no same outro
   text two days running. Recurring characters are welcome; recurring plot beats are not.
3. **Real direction in every shot** — every picture drawn for its own moment; never one picture reused across a scene
   with narration running over it. A picture changes because something new happens, not to fill time.
4. **Performed voices** — characters act (§3); never a flat read; never one voice for everyone.
5. **Original sound and edit** — music cues, SFX and pacing chosen for this story, not one bed under every episode.
6. **Unique packaging** — title, thumbnail and description written for this video; never a title pattern or
   thumbnail layout reused back to back.
7. **No AI persona talking about a topic** — it is a STORY with characters in scenes; facts live in short on-screen
   cards inside the story.
8. **Nothing off-putting for shock** — tension yes, gore/cruelty/distressing images for clicks no.

Gate: the showrunner writes `ORIGINALITY: new premise vs the ledger — <3 nearest earlier episodes and why this is
different>` at step 1, and `SIGN-OFF ORIGINALITY: OK|FIX — <one line per point 1–8>` before the build. An open FIX =
nothing is built or published (owner rule: **fix, then build** — on any error nothing is delivered as a substitute).

Also: no real people's likeness, no real brands or logos, no readable text in pictures (text is drawn by code),
never investment / legal / tax advice (stories explain how things work; «rules vary by state and country»), every
video «not made for kids».

---------------------------------------------------------------------------------------------------------------------

## 1. The film crew — every role signs off (owner)

The owner: «when I name the roles — director, writer, editor, production designer… — it is to get high-quality
output». The Codex production session performs each role's checks in turn and writes the sign-offs in the
work's NOTES.md: `SIGN-OFF <ROLE>: OK — <one line>` or `SIGN-OFF <ROLE>: FIX n — <what>` (fixed, then signed again).
A step does not start until the sign-offs before it are written. «OK» without the checks done is a lie, and the next
role sends the work back.

| role | owns | checks before signing |
|---|---|---|
| SHOWRUNNER | the promise, the series ledger | never-twice topic; a one-line hook a stranger would click; an honest vote / next part; at delivery: «I would watch this to the last second» (else back to the step that failed) |
| HEAD WRITER | the script | cold open on action with stakes (money + threat) in the first line; open loops; a turn every 30–45 s; spoken language, each line in one character's voice; numbers as words |
| STORY EDITOR | clarity, logic, truth | reads as a stranger: who / where / what is at stake clear at every point; no logic hole; no dead stretch (≥ 20 s without a new fact, turn or question); every fact on a card true and general; cuts repeats |
| DIRECTOR | shot list + direction.json | one clear moment per shot; what the viewer must FEEL per scene; a performance note per voice line; shock shots, decisions, the vote; a new picture for every beat; every chapter ends on a cliffhanger picture |
| CINEMATOGRAPHER (DP) | framing + the camera on every still (owner 12-08: the DP is part of the crew) | shot sizes vary (wide / medium / close / insert), never 3 of one size in a row; eyelines match across cuts; light of the time of day; faces in the safe area, out of the caption zone; **a DP line in every shot block**: size, angle, lens look, the move (push-in / pull-out / pan / tilt / rack focus / Ken Burns drift / hard static hold / snap zoom), start and end frame (zoom %, focus point), speed and easing, and the emotion that motivates it (slow push = realization, static hold = menace, snap zoom = shock, pull-out = isolation); moves ≤ 115 % on stills made ≥ 1.25× the delivery size; a rack focus names its fallback push |
| PRODUCTION DESIGNER | places, props, wardrobe | the PROPS table (prop → the only shots that name it); the LOCATIONS lines; wardrobe as the sheets in every shot; time of day and weather per scene; no readable text; the CONTINUITY pass |
| CHARACTER DESIGNER | sheets and looks | sheets with EMPTY hands; looks without props; every face on model in every picture; a new character = its sheet first |
| VOICE DIRECTOR (casting) | voices, performance | a voice fitting each character's age and temper; each line's emotion from the separate direction, NEVER in the spoken text; listens to every line (ASR exact, emotion heard, nothing of the notes spoken); voice_clean CUT/REMAKE |
| SOUND DESIGNER | SFX, ambience, phone EQ | an SFX on every on-screen event; ambience only where the picture shows its source; no crackle at any line end (`qc/voice_clicks.json` empty); nothing clipped |
| COMPOSER / MUSIC EDITOR | the score | changes with the story (per chapter/beat), drops on shocks, risers into each decision and the vote, ducked −18 dB under voice |
| EDITOR | the cut | a new picture every 2–4 s in a Short / ~4 s in a long (no still > 6 s without a move or punch-in); gaps 0.25–0.6 s; captions in sync; the first 5 s without a breath |
| COLORIST | the look | one palette per scene, no colour jump between shots of one scene; readable on a phone (no murky frame); warm key vs teal shadows |
| SCRIPT SUPERVISOR / QC | film vs script | every line heard in order (mix ASR); every picture matches its line; HUD numbers right; −14 LUFS, TP ≤ −1; length; safe areas; no garbled text; the CONTINUITY table complete |
| GROWTH / PACKAGING | title, thumbnail, text | title + thumbnail promise exactly what the first 30 s deliver; readable at 160 px; the first frame matches the thumbnail; honest cut hooks |

**The CONTINUITY pass** (production designer + script supervisor, on every picture as it lands and again on the
contact sheet): one NOTES.md row per shot — `NNN | who is in it | wardrobe ok? | what each hand holds (vs the PICTURE
line) | place + light (vs the last shot) | verdict`. A prop the line does not name, a missing beanie, a day shot in a
night scene = a redo with the fix written into the prompt.

Where the sign-offs sit (the step gates): step 1 SHOWRUNNER (+ ORIGINALITY line) · script: HEAD WRITER, STORY
EDITOR, ORIGINALITY · direction: DIRECTOR, CINEMATOGRAPHER, PRODUCTION DESIGNER, COMPOSER, EDITOR (cut ranges) · cast:
CHARACTER DESIGNER · voices: VOICE DIRECTOR · pictures all in: CINEMATOGRAPHER, PRODUCTION DESIGNER, CHARACTER
DESIGNER, COLORIST · text: GROWTH · review: EDITOR, SOUND, COMPOSER, COLORIST, VOICE DIRECTOR, SCRIPT SUPERVISOR (each
with a score; anything < 9/10 is fixed, ≤ 3 rounds) · vertical cuts: SIGN-OFF VERTICAL · delivery: GROWTH + SHOWRUNNER.

---------------------------------------------------------------------------------------------------------------------

## 2. Story — structure, the spine, cliffhangers, votes

### Formats that were made
- **Short / reel, 9:16, 60–90 s:** cold open on action (no logo) → title card «<STORY> · PART n» at ~5 s → rising
  stakes with a HUD → ONE case-file card (≤ 4 s) → a twist in the last 15 s → the vote card (two one-word choices,
  «Comment A or B») → «Part n+1 follows the winning vote». 18–24 shots, 140–190 words, lines ≤ 14 words, a picture
  ≤ 3 s.
- **Long, 16:9:** first 10–15 min (~110–130 pictures, 4–6 chapters, a decision every ~3 min, 3–5 case files), then
  a daily ~8 min (3–4 chapters, 2 decisions), then 14 min, then **25–30 min (27) with a new picture every ~4 s**
  (~400 shots, 6–9 chapters, 4–6 decisions). The length is ONE parameter (`format.json`; `tools/studio/fmt.py --day`
  prints every derived number: window, shots, words, chapters, decisions, loops, case files, voice lines, picture caps).
  Each publish day keeps the length it was planned with (`minutes_by_day`), so a change never breaks a long in progress.

### THE SPINE (owner: «the viewer nailed to the seat to the last second») — ONE story, ONE goal, ONE clock
1. **By 1:00** the viewer knows what YOU must get / save / escape, **by when** (a clock in hours or days, on the HUD
   and said aloud), and what is lost on failure. Every scene moves toward or away from that goal; a scene that does
   neither is cut. No second plot, no detour > 30 s.
2. **Stakes rise every chapter** (money → someone loved → freedom or life); never back down.
3. **An open loop or cliffhanger every 2–3 minutes:** each chapter ends on a question only the next answers; between
   chapter ends, a re-hook line or a reveal. Never > 3 min without one loop closing and a new one opening.
4. **Acts for ~27 min:** ACT 1 (0–7) hook, goal, clock, first decision · ACT 2a (7–14) plan meets complications →
   **MIDPOINT TWIST ~13–15 min** (the truth flips; the goal stays, the way changes) · ACT 2b (14–21) clock tightens,
   ALL IS LOST ~20–21 · ACT 3 (21–end) last plan, climax, **payoff in the last minute** (the opening flash-forward and
   every big loop paid; nothing the end uses appears for the first time in ACT 3) → twist, VOTE, next-story tease.
5. **Decisions** at chapter ends / act breaks, never two within 3 min; each one matters; the final vote is the last.
6. A **SPINE table** in NOTES.md before any voice is made: `mm:ss | beat (GOAL / CLOCK / LOOP OPENED n / LOOP CLOSED
   n / TWIST / DECISION / PAYOFF) | shot NNN`, timed by words (≈ 2.6 spoken words a second). HEAD WRITER signs the
   spine, STORY EDITOR the timing (no gap > 3 min between loop events, no dead 20 s, the clock never forgotten > 4 min).

### Retention rules (measured: the viewer review of the first long and two Shorts)
The first 11-min long kept ~60 % at 0:30, 50 % at 1:00, 32 % at 3:00, 16 % at 8:00, ~7 % at the end; the Shorts
~55–60 % past the swipe. Each rule below is one measured failure:
1. **The first spoken line holds the money and the threat within 3 s; the thumbnail's money shot is on screen in the
   first 5 s** (flash-forward). The long showed its money at 2:01 after a «$2 Million» title; one Short opened on a boy
   in bed («You can't sleep»); the better Short opened on the sum in 3 s.
2. **No text on black after the hook, no silence > 0.6 s in the first minute.** Title and chapter cards sit over a
   moving story picture, ≤ 1.5 s, under a voice or sound beat (the long had 5.6 s of black cards with no voice).
3. **Hold per still: ~4 s in a long (never > 6 s without a move or punch-in), ≤ 3 s in a Short.** A longer line gets a
   reaction shot or an insert (hand, object, the other face). The first long had 21 stills ≥ 8 s, worst 13.9 s.
4. **Explainers ≤ 15 s a block, acted inside the scene** (a character says it, with a consequence on screen); never a
   lecture + an infographic + a case-file card in a row. Every long explainer was an exit point on the graph.
5. **Narration ≤ 55 % of the voice time.** Characters play the beats; the narrator connects (the first long: 73 %,
   ~141 wpm — slow for a thriller; aim 160–175 wpm with tight gaps). `pics.py lint` counts it.
6. **A decision must matter.** After «Pause here. Pick one.» the story never makes the pick in the next line; show both
   outcomes briefly, or let the pick be the vote.
7. **Time and place are linted:** every scene names its place and day/time in LOCATIONS and in the PICTURE line; the
   day order never runs backwards; the HUD clock follows; a still whose background disagrees with its scene is a redo.
8. **Anything the ending uses is set up in the first act.**
9. **Faces act the line:** each PICTURE line carries its line's emotion word («YOU, scared, …»); a smug face on a fear
   line is a redo.
10. **One voice per character; the narrator never plays a part; emotion is heard** (§3).
11. **Extras never share the hero's silhouette;** the cast are checked against their sheets in every still (a friend
    was replaced by a stranger in two shots).
12. **The end:** twist, the vote (live on screen, with the brand ring), next-story tease, then an end screen ≤ 10 s
    and alive — never 20 s of a static card.
13. **A HUD is readable on a phone (≥ 2.5 % of frame height) and every meter is explained once** («HEAT = how close the
    police are»), or left out (the first long's bar was 1.1 % high, its meters never named).
14. **A Short's end leads back into its start** (last line/picture rhymes with the first) for the loop.
15. **Series order:** title and cover always name the story («THE EXTRA ZERO · PART 1»); a story whose next part is due
    goes before a new story (two «Part 1» Shorts in 24 h confused the owner and viewers).

### Script format and line rules
- `script.md`: a CAST block (one look line per character: face, hair, clothes — NO prop, NO habit), a LOCATIONS block
  (each place with its time of day), `### CHAPTER n — TITLE`, then shots `NNN | X: line | PICTURE` (X = the speaker's
  letter, ONE voice line per shot: the engine times each picture by its line).
- Lines: second person («you»), spoken American English, numbers as words, ≤ 22 words in a long (≤ 14 in a Short), no
  style notes inside the line. At ~4 s a picture a line is ~8–11 words; a longer thought runs over two shots (line
  goes on, the picture cuts to a reaction or an insert).
- PICTURE: one clear moment — who (cast names in CAPITALS: the prompt builder attaches a sheet only for a named
  character; «Dex grabbing your arm» in lower case got an off-model stranger), doing what, the place in CAPITALS from
  LOCATIONS, the light, the emotion word; never text; a prop only in the shot that needs it.
- Retention spine of a long: cold open ≤ 20 s with a flash-forward to the climax; by 30 s promise a payoff that lands
  only at the end; 1–2 loops open at all times; re-hooks at ~25/50/75 %; 2–4 CASE FILE facts, true and general.
- The end of a long (last ~45 s): twist, VOTE («Comment A or B — Part 2 follows the winning vote»), teaser of the next
  episode (written into the ledger as «Up next»), a subscribe beat with a reason (never begging), end screen 10 s alive.
- `pics.py lint` must say «lint clean» (props in looks, lower-case names, places, narrator share, the sheet gate).

### Cliffhangers and viewer votes
- Every episode stops at a decision; viewers vote in the comments with ONE word (`vote.txt`: `A: WORD` / `B: WORD`).
  Write both branches of the next part ahead; the vote picks which is made. **Cliffhangers are honest:** the next
  part really follows the vote.
- The counter (a host pass every 30 min) reads public comments with YouTube's own web API (no sign-in): ONE vote per
  author (channel id, else name); the comment's first word, case-insensitive, punctuation and emoji ignored, is the A
  or B word; a bare «A»/«B» counts only as the whole comment or followed by punctuation («A!», «B: cops») — never the
  article «A» opening a sentence; an author who voted both ways counts the first; the channel's own comments never.
  Result: `series/votes.json` `{"<story> · Part n": {"A": "OPEN", "B": "COPS", "a": 12, "b": 7, "read_at": …}}`.
- **Show a result ONLY with real counts** («61 % of you said WIRE»); with no counts: «You chose to wear the wire.» —
  never an invented percentage. A tie / no votes: choose the better story and show no percentage.
- Shorts: at most two stories open at once, alternate days, so every vote gets ≥ 40 h; a story runs 3–4 parts, the
  last ends it (real ending, a case-file lesson, «Tomorrow: a new call»). Longs: an open long gets ONE Part 2, ≥ 6
  days later, at most one Part 2 in any 7 days; Part 2 ENDS the story with a final question, not another vote.
- **The series ledger** (`series/LONGS.md` / `SERIES.md`): one block per episode — published day, logline, world
  (places, cast), twist, decisions, exact case-file facts, vote words, the two planned branches, «Up next». Never
  twice: no story, world, central object, twist or set-piece of a block comes back. A pulled-ahead or parallel
  session claims its story in the ledger in its first turn so two open episodes never take the same one.

---------------------------------------------------------------------------------------------------------------------

## 3. Voices — direction, acting, models, QC, the crackle

### Acting emotions without the direction being read aloud (tested: 34 takes, each ASR'd and measured)
The emotion goes in the FULL director form AROUND the line — never inside the line, never in `style`:
```
# AUDIO PROFILE
<WHO, a few words>, a voice in an animated thriller series.
## THE SCENE
<the scene in one short sentence>
### DIRECTOR'S NOTES
Style: <how the line is played>. Say ONLY the words of the transcript, exactly as written; add no words and never read these notes.
#### TRANSCRIPT
<the exact line>
```
- The hub's `speech.make`: `text_fa` = this whole form (≤ 470 characters in all: a longer text is split at its lines
  and the notes would then be read aloud), `style` = "" ALWAYS (the hub turns a style into «Read the following text
  aloud, in this manner: …», which gets read), `voice` = the character's voice. `items.json` keeps only the bare line
  (the ASR check compares with it). Hub-side helper: `tools/voice_make.py` (items with `who`, `scene`, `emotion`).
- Evidence: the full form — 10 takes, no note ever read aloud, 1 ad-lib («Oh my God» before a laughing line: the ASR
  check catches it → remake). The colour is measurable: a whisper (voiced frames 194 → 31 for the same line), crying
  (median pitch 202 → 340 Hz, energy spread 6.9 → 9.9 dB), icy menace (3.4 → 4.6 s, slower and quieter), «holding back
  tears» (3.8 → 5.6 s), a narrator «tense and low» (140 → 127 Hz, narrower range).
- **What FAILED (never use):** «Say this furious…: <line>» — instruction read aloud in 4 of 4 takes; the short form
  (only DIRECTOR'S NOTES + TRANSCRIPT) read its notes in 1 of 6 («Director's notes. Terrified…»); the tag
  «[whispering] <line>» was read aloud («Whispering. Someone is…»; [angry]/[crying]/[laughing] were not, but are
  unreliable); the hub's `style` field.
- Performance notes (director → voice director, in NOTES.md before the voices): the scene's need in plain words —
  «terrified, a breathy whisper», «laughing with disbelief, words bubbling through the laughter», «icy calm menace,
  almost gentle», «holding back tears, voice cracking», «shouting in panic, out of breath», «sarcastic, dry». The
  narrator gets notes too (tense and low on a threat, quicker on a chase, a beat before a reveal) but stays calm.

### Casting
- ONE fixed narrator = the brand voice (a deep, calm, cinematic Gemini voice); the narrator NEVER plays a character (a
  «crying caller» done in the narrator's voice through a phone filter did not sound like a crying man).
- Each character keeps ONE voice for life (write it into CAST.md / the character card). Pick by age and temper from
  Gemini's prebuilt voices (Google's own traits): excitable Fenrir, upbeat Puck / Laomedeia, lively Sadachbia,
  youthful Leda, bright Zephyr / Autonoe, firm Kore / Alnilam, gravelly Algenib, mature Gacrux, smooth Algieba /
  Despina, breathy Enceladus, soft Achernar, gentle Vindemiatrix, warm Sulafat, casual Zubenelgenubi, even Schedar,
  forward Pulcherrima. A child or a woman never gets a deep male voice; a villain never the brightest one.
- **A page-level voice lock silently overrides casting.** The hub once forced every `speech.make` of the page to the
  narrator voice (`growth.connections` config `voices.<account>`, `routes/speech.py page_voice`); cast voices asked by
  the session were replaced without a word. A multi-voice series must NOT have a page voice entry.
- Phone voices: telephone EQ (band-pass 300–3400 Hz, light saturation, faint line hiss, tiny room echo).

### TTS quota and model fallback (measured from Google's 429 bodies)
- Gemini TTS on a billed **Tier 1** project allows **100 requests/day PER PROJECT PER MODEL** (quotaId
  `GenerateRequestsPerDayPerProjectPerModel`, reset midnight Pacific) and **10/min per project per model**. Keys in the
  SAME project add nothing; only keys from NEW projects (one key each) add capacity. A free-tier key answers 429
  `*-FreeTier` on the Pro TTS model — test billing with one real speak on `gemini-2.5-pro-preview-tts`.
- The hub (`voice/remote.py`) rotates every call over all keys (`kv/hq/voice/google`, `-more`, `-pool`), keeps a key's
  day **per model**, and when every key is spent on the asked model falls back through `SPEECH_FALLBACK`
  (3.8-flash-lite-tts → 3.1-flash-tts-preview → 2.5-pro → 2.5-flash preview TTS; `FALLBACK_ON=False` = old wait).
  Capacity ≈ models × 100/day per project.
- A **per-minute** 429 is `rate_limited`: that key+model rests 61 s (it used to park the whole model till midnight
  Pacific: all speech stopped once with the day's quota left). A call refused on every model waits and retries.
- In a session: space the calls (one line at a time); a «quota» answer = wait (order.progress «WAITING: voice quota»,
  end the turn) — **never a silent line, never a narrator substitute, never a build without every line** (owner).
- Voices are the scarce part of a long (one line per shot → ~400 lines for 27 min, while the keys gave ~130–220
  lines a Pacific day for ALL pages): write and voice **chapter by chapter**, and ask a chapter's pictures as soon as
  its voices pass — the picture seat never waits for the last voice, the voices never wait for the pictures.
- Storing keys (OpenBao): the api AppRole can WRITE but not READ; the worker can READ. `write_kv` REPLACES the whole
  secret — an «append» from the api once wiped the older pool keys (recovered from KV v2 history). Right way: read
  (worker, old versions too) → merge → write (api); values only through a 600 temp file, deleted after; never printed.

### A steady voice per video
- The fallback is per call, so one video may mix models: sessions check that the lines sit well together; for a
  character's key scenes prefer remaking a stray line on the main model when its quota returns. Never switch a
  character's VOICE inside a video or a series.
- One narrator voice, one voice per character, the same speaker pan per letter (`direction.json audio.speaker_pan`).

### Per-line QC (the voice director signs)
1. ASR every line (faster-whisper large-v3, CPU int8, `engine/tools/run_asr.py` → `asr_raw.json`) and
   `studio/voice_check.py`: ASR = exactly the line; any missing / extra word (an ad-lib, a note read aloud) = BAD →
   make it again.
2. `voice_clean.py voice build/asr_raw.json`: the TTS tail-noise check — CUT = a burst was cut away (fine), REMAKE =
   make the line again.
3. LISTEN-check every character line: the note's emotion is heard (a whisper has almost no voiced frames; a shout /
   laugh has a wider pitch range and louder peaks than the same voice's plain read); a flat take on an emotional line
   is made again (≤ 2 more tries, then rewrite the line so the words carry the feeling).

### The crackle / «zap» at line ends (owner: «a crackle like lightning at the end of words»)
- **Cause 1 — TTS tail bursts:** Gemini TTS often appends, after the last word and a 0.1–0.6 s silence, one or two
  40–80 ms bursts of white noise at near full scale (7 of 114 lines in the first long; 1 in the first Short). The old
  trim ended a line at the last loud sample = ON the burst.
  Fix (`voice_clean.py`, the ONLY way a line is cut): the end = where the SPEECH ends (from the ASR last word on through
  the word's own release; ASR word ends are often early — cutting there clipped every last word of a Short) + 60 ms,
  never into a burst; DC removed; 10 ms / 50 ms raised-cosine fades. Each line also starts at its first word − 60 ms.
  Gates: `build_audio.py` FAILS if any line as mixed still holds a burst or an edge step (`qc/voice_clicks.json`; fix =
  remake the line), and if the FINAL mix has a burst within −0.8…+0.6 s of any line end.
- **Cause 2 — sounds cut mid-waveform:** the score's notes were cut at their length while still sounding (a 0.25 s bass
  note ends at ~18 % of its level) followed by digital silence = a tick at every eighth note (923 cuts in one long's
  bed, heard at line ends and as a steady crackle over the end screen). Fix: `add_mono` gives every placed sound a
  20 ms raised-cosine release; `build_audio.py` fails on any hard cut left in music or SFX (`voice_clean.hard_cuts`,
  `qc/hard_cuts.json`). A new `synth_<fx>` always goes through `add_mono`, never straight into a buffer.
- **Never edit voice_clean.py or a gate in a build folder to pass it.** The gates stop the build AND the cuts.

### The audio edit (owner: «edit the sound precisely»; an ambience bed under a whole episode was «annoying»)
Gaps 0.25–0.6 s, longer only on a beat that earns it; never two voices over each other; nothing clipped; **ambience
only where the picture shows its source** (rain on rain shots), 0.6 s fades, under −30 dB relative — never a bed under
the whole video; the score changes per chapter and is ducked −18 dB under the voice; risers into the title, each
decision and the vote; an SFX on every on-screen event; the brand sound (e.g. a phone ring) at the title, each decision
and the end; −14 LUFS integrated (±0.5), true peak ≤ −1 dBTP (4× oversampled limiter); `check_mix_asr.py` must hear
every line of the final mix in order. A 27-min mix peaked > 6 GB RAM vs the runner's 4 GiB: the mix is built in steps
and in place (1.9 GB, bit-identical), fades summed in float64.

---------------------------------------------------------------------------------------------------------------------

## 4. The look — style, characters, sheets, props

### The target style (the owner's reference: a motion comic like IG @saveo.house)
A motion comic, NOT limb animation (a vector-rig cartoon test was rejected outright: «I was not satisfied at all» —
do not go back to it). Rich detailed AI stills, a new still every 2–3 s in a Short; white round cartoon heads (no skin
colour, no nose), big round eyes with small pupils, brows do the acting, white cartoon hands; detailed gritty clothes
and rooms; night palettes (teal shadows + warm orange light) plus bright cream paper cards for rhythm; second-person
narration; serial parts with comment votes; a game HUD (cash counter, trust bar, police/heat bar, clock, location tag);
word-by-word captions; big comic sound words (KA-CHUNK, BZZT); «CASE FILE» / «RULE n» paper cards.

**Our bar above it:** life in every frame (slow push / pull / drift on every still, punch-ins on shock beats,
micro-shake on sounds, living layers — rain, neon flicker, dust, lamp flicker, phone vibration — only where the picture
shows them; 2.5D parallax only with a clean matte; grain + vignette; never a frozen frame) · sharper pictures (≤ 1.15×
to fit, Lanczos + light unsharp, never above 1.4× native) · sound design (§3) · typography (captions 1–3 words, bold
rounded, white + thin dark outline, the spoken word in the brand yellow; heavy condensed titles; everything inside the
IG safe area x 60–1020, y 150–1650 on 1080×1920) · consistency (every picture made with the sheets attached) · real
cases (true, checkable case-file facts).

### Character sheets and consistency
- A sheet is the character's FACE, HAIR and CLOTHES, nothing else: a turnaround (front, 3/4, side, back) with
  **EMPTY, relaxed hands** + 6 head-and-shoulders expressions (neutral, grin, smirk, shocked, scared, angry), plain
  light-grey background, no text. A signature prop may stand as a small separate object at the side, never in a hand.
- **Why (measured):** every picture call attaches the sheets of the characters it names, and ChatGPT copies whatever a
  sheet's hands hold into every picture. The best friend's sheet held a half-eaten burger in all four poses and his look
  said «always eating something» → a burger or hot dog in 18 of his 21 shots, even as a child on a bike and at a bank
  counter. Another sheet's coffee cup and a third's clipboard + keys did the same.
- Making a sheet: ONE ChatGPT call (seat creative, kind image, placement banner 16:9, `file_ids` = the MAIN character's
  sheet first for the style, then the old sheet of that character for the face/clothes when remaking). Prompt: the
  STYLE block, then «A clean CHARACTER SHEET of <NAME> on a plain light-grey background, exactly the same character…
  drawn in the style of the first sheet: a turnaround (front, three-quarter, side, back), full body, standing relaxed,
  BOTH HANDS EMPTY and open at his sides — no food, no drink, no object in any hand or anywhere on the sheet; plus six
  head-and-shoulders expressions (…). <look line>. No text, no labels, no letters.» LOOK at it (same face, empty hands,
  no text) before registering it.
- **THE SHEET GATE:** a CAST.md row marked «SHEET HOLDS …» stops every prompt of a shot naming that character until
  the sheet is remade; the old file id is never attached again; never two sheets of one character in one call.
- **The characters folder** (one story world): `series/characters/<NAME>/{sheet.png, card.md}` (card = sheet file id,
  look, voice, first episode, role) + README. Cast from it FIRST (at least two recurring characters with real stakes);
  invent a new one only when the story needs it. A new or remade character is registered the SAME turn its sheet is
  checked: `pics.py cast NAME --sheet <png> --id <hub file id> --look "<face, hair, clothes>" --voice <Voice> --first
  "<episode>" --who "<role>"` (writes the folder, its README row and the CAST.md row). `pics.py prompt` stops at a shot
  naming a character not registered with the same file id.
- The main character is ALWAYS the first attached file and always the same (the STYLE block repeats his look).
- Extras never share the hero's silhouette (no same hair + same jacket in a crowd).
- The first series' cast (26 characters: sheets + cards) is kept at `/home/Hub/cartoon-characters/` for reuse.

### The props rule (owner: «fine in one scene, not everywhere»)
- A prop appears ONLY in a shot whose PICTURE line names it (and only in the named hand / place).
- A look line (CAST block, CAST.md, card.md) is face, hair and clothes ONLY — never a habit or a prop («always
  eating», «holding a coffee», «carries keys»): every look line is pasted into every shot of that character, so a prop
  in it is a prop in every picture. A signature prop is named in the shots that need it.
- Every picture prompt carries the PROPS sentence verbatim: «PROPS: every character holds ONLY the objects this SHOT
  names; when the shot names no object for a character, that character's hands are empty (gesturing, in pockets, on a
  table). The attached sheets show faces, hair and clothes ONLY: never copy any object, food or drink a sheet shows in
  a hand into this picture.»
- The production designer keeps a PROPS table in NOTES.md (prop → the only shots that name it); the continuity pass
  checks what each hand holds against the line.

### Picture prompts (ChatGPT)
Always: the STYLE block (`PROMPT_STYLE.txt`: the style in one paragraph, the main character's look, the frame — «WIDE
HORIZONTAL 16:9 LANDSCAPE» or «VERTICAL 9:16» —, «No text, no letters, no numbers, no logos, no watermark anywhere»,
faces and key objects away from the edges and out of the bottom fifth where captions live, the PROPS sentence) + each
named character's look without props + the place (carried from the last named location only if the line names none —
better: every PICTURE line names its place; a carried «your street» came out as a bank lobby) + «SHOT: …». Lighting:
cinematic but always readable on a phone, a strong warm key, never murky. Never type a prompt by hand: `pics.py prompt
NNN` prints the prompt and the file_ids (fix its warnings first; a STOP = a gate).

---------------------------------------------------------------------------------------------------------------------

## 5. Picture QC by Claude — and the build gate (owner)

The owner: hands sat in odd, unnatural places in a published long; «after every picture, a look … set up a system» —
a defect found after the render costs the whole build. So every picture is looked at TWICE before anyone builds on it:
1. **The session's own LOOK** as it lands (faces and clothes as the sheets, hands not broken, no letters / numbers /
   logos, faces not at an edge nor in the bottom fifth, the place and light of the story) + its CONTINUITY row. Good →
   `pics.py done NNN`; wrong → `pics.py redo NNN "<what>"` and ask again with the fix (≤ 2 more tries; then rewrite the
   PICTURE line simpler).
2. **The QC pass** (`tools/pic_qc.py`, a host timer every 3 min): shows each NEW picture of an open episode (pics/NNN,
   vNNN, cover_*) to Claude Opus (Read tool only, 4 images a call, 16 a pass, never a Fable model) with a defects
   checklist — HANDS (bent/twisted, in impossible places, growing from a body, detached, extra / missing, fused or
   doubled fingers), ARMS / LEGS / BODIES (extra or missing limbs, impossible joints, bodies merged into each other or
   furniture), FACES (distorted, doubled, melted, misplaced features), ANY text / letters / numbers / logo / watermark,
   an object in a hand the shot line does not name, rendering glitches (smears, duplicated objects, jumping
   perspective). It flags only clear defects a viewer would notice — never the cartoon style itself, taste, composition
   or colour. The verdict is bound to the file's sha256 in `build/pics_qc.json`; a failure marks the shot `redo "QC: …"`
   in the ledger at once; a redrawn picture (new sha) is looked at again.
3. **The gate:** `pics.py done` refuses a picture QC failed; `pics.py status` lists failures; `pics.py qc --gate film|all`
   checks; **`build.py --detach` refuses to start while any picture it needs is unchecked or failed** (owner-only bypass
   file `build/QC_OVERRIDE`). Off switch: `pic_qc` in `owner.settings.flows_off`.
4. **Never a substitute, never a missing shot** (owner): a wrong picture is asked again; a shot that cannot be made is
   REWRITTEN as a simpler picture — never faked, skipped, or replaced by another shot's still.
5. **Every new picture comes from ChatGPT Chat.** Keep completed stills and the current ledger across
   delays. If a call is queued, held or running, resume that call without resubmitting. When a call really
   fails, correct the cause and retry only its shot via the hub's web player `gpt`.
6. Finally the contact sheet, read in order as the viewer will.

---------------------------------------------------------------------------------------------------------------------

## 6. The ChatGPT picture pipeline — lessons

- **One shared lane:** ChatGPT pictures go through the hub's `gpt` web player (a signed-in browser profile), seat
  `creative`, kind `image`; placement `banner` = 16:9 1672×941, `instagram_story` = 9:16 941×1672. ~1.5–2 min a
  picture, ONE lane shared by every page. A long's ~520 calls = 13+ h of the lane over 1–2 days: plan the clock around
  it and ask early. Save the creative's OWN file (full resolution), never a preview.
- **Use only Chat.** If the hub cannot verify Chat mode, leave production pending until it can.
  Never ask for an image in Work mode.
- **Detect the image limit and retain queued calls.** When the account reaches a limit, ChatGPT
  SAYS so in free text («The image generator reached its usage limit … resets on December 5 at 14:07 UTC», «… resets in
  about 46 minutes», Persian «سهمیه … تمام شده», «تا در 16:37»). Before the fix the recipe waited for a picture,
  failed at its wait step, the hub held ChatGPT a generic 6 h and the queued calls failed one by one. Now (egress
  `hq_egress.quota`): the notice is recognised in a short answer (the asker's own message and long answers never count),
  the reset time is parsed (absolute UTC, «in N hours M minutes», «after 5:42 PM», «tomorrow», Persian clock in the
  browser's zone), the job answers `quota` with `retry_at`; the hub holds the player `limited` until retry_at + 3 min
  (≥ 5 min; 6 h when no time was said), the call goes back to `queued` (attempt kept) and every queued call's clock
  restarts at the hold's end so the reaper does not kill them. A new page layout once hid the notice (no answer marked
  the old way) and every call waited its 10 min out: the quota places now include `main` and a long text is read from
  its end (the newest answer).
- **The hub's day cap is not ChatGPT's limit:** a `429 per_day` refusal is the hub's own seat cap → `pics.py skipped NNN
  per_day`, «WAITING: 00:00 Tehran for the picture cap», end the turn. A `limited` answer is ChatGPT's own.
- Check current capacity from the hub at runtime. Previous estimates were for another plan.
- **Several images in one chat does NOT work:** asking ChatGPT for a 6-shot scene «as separate slides» in one chat
  returned 2 images after 1 h 40 min in the queue — and both were the attached reference sheets downloaded back (same
  bytes), not new shots. Single calls only.
- **Never let the seat idle (owner):** measured 267 calls a day with the seat ~70 % idle, because an episode's pictures
  came in one burst and nothing asked between bursts. Three fixes, all generic in spirit:
  1. *The web lane takes the next job in the same pass* (gap 60–90 s → ~12 s), no wait for the next minute's tick.
  2. *The pull-ahead:* when the seat's queue drops under ~6 calls (~15 min of work) and no episode is still preparing
     its script/voices, the NEXT day of a pull-enabled flow is placed early (≤ 3 days before its order time; publish
     time unchanged; at most N open episodes; never when ChatGPT is limited/signed out, the seat's day is within its
     reserve, or no Claude account has room). The order says «pulled ahead»: pictures first, claim the story in the
     ledger in turn 1. It had an owner off switch (`pull_ahead` in flows_off); removed with the series, rebuild generically.
  3. *The picture feeder:* the session's turns sat QUEUED for hours behind the workshop's few Claude slots, so nobody
     asked pictures. While a session is NOT running, a host pass asks its next `todo` shots exactly as the session
     would (`pics.py next` → `pics.py prompt NNN` with no warning/STOP → one call as the session's own, recorded
     `pics.py sent NNN CR-…` in ITS ledger). It never asks a redo, never marks done, never runs during the session's
     turn; the session still LOOKS at every picture. Off switch was `pic_feeder`; removed with the series.
- A slow browser or delayed result changes no picture source. Leave existing shots and references intact.
- **Caps in the ledger** (`pics.py`): this episode's calls per Tehran day, calls waiting at once (~20), all episodes
  of the series together per day, the nearer publish day first (`pics.py plan --day`), sheets count in the budget.

---------------------------------------------------------------------------------------------------------------------

## 7. Shot length, cadence, rendering

- **Cadence:** a new picture every 2–3 s in a Short (≤ 3 s), ~4 s in a long (4–6 s allowed for 8–14 min longs, never
  > 6 s without a move or punch-in). A long's numbers by length (fmt): 8 min ≈ 100 pictures, 14 min ≈ 200, 27 min ≈
  382–405 shots + ~120 vertical redraws/covers ≈ 527 calls, ~400 voice lines.
- **Engine** (`tools/engine/`, 16:9 1920×1080 30 fps, delivered 2560×1440; `tools/engine_vertical/` for a native 9:16
  Short): data-driven — every story value in `direction.json` (title card, HUD ranges, case files, decisions, vote,
  shock / parallax / neon / lamp / dust / jitter / flashback shots, rain only on rain shots, comic words, music per
  chapter, SFX cues, thumbnail, cuts); the code holds no story. Chain: ASR → `prep_assets.py` (stills ≤ 1.15× Lanczos +
  unsharp, ISNet matte check for parallax) → `build_episode.py` (timeline, captions from items.json words on ASR times,
  cards, HUD, FX) → `build_audio.py` (+ crackle gates) → `check_mix_asr.py` → `engine.py --render-full` (Canvas+DOM in
  Playwright, ONE worker, frames streamed to ffmpeg, Chrome restarted between chunks, a render lock: never two renders
  on a 7.6 GB host) → `cuts.py`. `build.py --detach / --wait / --from <step> / --only cuts` runs it detached; exit 3 =
  still running. Measured: ~180 ms a frame → ≈ 1 h for 11 min of film; a 27-min long ~5–6 h incl. the 1440p lift.
- **Encode quality (owner: «the highest quality everywhere»):** Chrome canvas JPEG is full-range BT.601 — feeding it
  into x264 tagged BT.709 drifted every colour (mustard #F3C242 decoded 250,191,61). Convert to BT.709 explicitly;
  frames `toDataURL('image/jpeg', 1.0)` (Chrome then writes 4:4:4; 0.95 was 4:2:0). Shorts/reels CRF 14–16, aq-mode 3,
  VBV 16 Mbit/s, AAC 192k 48 kHz. Long: 1080p30 render lifted to 2560×1440 (Lanczos, CRF ~15), AAC 384k; a 27-min
  film ~2.9 GB (≈14 Mbit/s) under a 3 GiB upload cap; deliver the 1440p file by hard link (disk is shared).
- **Disk:** a finished episode's folder holds GBs; a disk guard removed one long's folder while its Shorts still waited
  for a vertical redraw → the redraw became impossible. Keep an episode's folder while any of its cuts is held (≤ 96
  quiet hours); clean render frames / segments of old builds automatically, never volumes, backups or kits.
- **Hydrogen / Claude builder:** an outside builder (Hydrogen via agy-build) is used only when the ENGINE must change;
  when it cannot (QUOTA, a Google login refusal, exit 127, or the same work failed twice) the Codex session makes the
  same change itself at once — same brief, gates and bar, never waiting, never a lesser effect.

## 8. Vertical cuts for Shorts / reels, and covers (owner)

- From every long: ONE reel (55–90 s: the cold open + set-up as one arc that stands alone, ending on the episode's open
  question) + THREE promo Shorts (20–50 s each: one scene with its own hook in frame 0, ending on a cliffhanger only
  the episode answers — never the twist, never the vote's answer). Ranges are whole shots: start at the first shot's
  voice, end 0.7 s after the last shot's line.
- **TRUE VERTICAL ONLY:** the first cuts were the 16:9 film letterboxed on a blurred copy of itself — 60 % of the phone
  screen blur, the picture small, cards unreadable: «not fit for Instagram or Shorts». **Every shot of a cut is a 9:16
  portrait REDRAW** (`pics.py vplan` → `vNNN`, placement instagram_story, the same moment and sheets, the face out of
  the bottom third). A crop of the 16:9 still is allowed only where a redraw failed after the redos AND you looked that
  the subject fills a 9:16 window sharply (`"crop": {"NNN": 0.62}`).
- **The hook** (2–6 words on top of every frame) must MEAN something to a stranger who saw nothing else («YOU APPROVED
  EVERY WIRE»), never a fragment of a line («FROM THE NEXT MOTHER»).
- **The 9:16 layout** (cuts.py draws it, no browser): portrait full-bleed with a slow push-in; small series label + hook
  on top (y 150–330); captions = the film's word timing, big (74 px black weight, the spoken word yellow) in x 70–930
  (clear of the right-side buttons) and y 1230–1450 (clear of the bottom 20 %); a decision or vote = a full-width card;
  the last 1.8 s = an end card («THE FULL STORY · ON YOUTUBE · @<handle>») with the brand sound.
- **Covers (owner: every Short gets its own cover):** its own vertical picture (ONE big face in the upper-middle + the
  stake, lower third calm), `cover_title` 2–4 words that mean something alone, a red bar `cover_hook` ≤ 48 characters —
  every word and the face inside the Instagram profile grid's centre 3:4 (y 240–1680); readable at 160 px; ≤ 2 MB.
- Gates of a cut (failed gate = no file): every shot has its portrait or a named crop, the cover its picture + title +
  hook, the audio = the FINAL mix's (already past the crackle gates) faded at both ends, no burst at any line end, no
  hard cut, no silence > 0.6 s, −14 ±0.5 LUFS, TP ≤ −1, the length window, h264 1080×1920. SIGN-OFF VERTICAL after
  watching each cut whole in a phone-sized window.
- Instagram gets EXACTLY what goes to YouTube Shorts and nothing else (owner); a reel file ≤ ~30 MB for hand posting
  (re-encode 2-pass above), with its cover and caption.

## 9. Publishing on YouTube — what Studio taught us

- Upload through a signed-in Studio browser profile (no Data API): a **channel guard** before every upload (the
  profile's active channel must be the series' channel; pin every Studio route to the channel id) — never a wrong
  channel. Dedupe by work key, the file's sha256 and the title in Studio's list. A failure after the attach step is a
  `check` for a person (YouTube keeps a draft), never retried by itself.
- **Custom thumbnails need a verified channel** (youtube.com/verify); for Shorts, set the cover in Studio and CHECK it
  on YouTube's public side (i.ytimg `sardefault.jpg`) 10–40 min after Save, retrying until it shows.
- **Editor-role limits:** signed in as an Editor (another channel's account managing this one) you cannot use the Shorts
  «Related video» picker, and a «pin comment» step once posted the vote comment AS THE OTHER CHANNEL under a stranger's
  video (deleted at once). Any comment step must verify the video id and the posting identity first; keep it off
  otherwise. An Editor cannot delete videos either (only set them private).
- **Sign-in:** a brand-new Google account for a new channel hit captcha + «Too many failed attempts» lockouts after a
  few tries and signed itself out right after the first upload. ONE sign-in try at a time, never several in a row; give
  the owner a link and take the code in chat. Never sign the owner's personal account into a hub profile.
- Publish time = the audience's prime time (US: 21:00 New York; flows store Tehran time, +8:30 in US winter). A late
  package goes out as soon as it passes every gate (owner) instead of waiting a day. YPP needs 1,000 subscribers +
  4,000 watch hours (or 10 M Shorts views in 90 days); AdSense must pay out in the owner's country.
- Long text: title ≤ 70 characters (second person, hook + stakes, honest), description (hook lines, chapters, the vote
  line, the «a story, not legal or financial advice» line, the schedule, exactly 3 hashtags), 12–20 tags, a playlist per
  story; Shorts: title ≤ 90 + « #Shorts», the episode's link in the description.

## 10. The order of a long episode (clock and steps)

Order ~47 h ahead of publish (D). Turns 1–3: story (ledger + ORIGINALITY), script + SPINE table + lint, direction.json
(+ cuts plan, PROPS table, performance notes), cast sheets, YouTube text, voices + voice check (chapter by chapter).
From ~D−2 noon: pictures (`pics.py next` as often as it gives room; the feeder fills the gaps). D−1: redos, the
contact sheet, the build (`build.py --detach`), the review of the long AND its cuts (≤ 3 rounds; a re-render costs
hours: fix with `--from` the latest step that needs it). out/ complete by D −2 h. A woken turn with nothing to do: read
NOTES.md, check the ONE thing it waits for with one command, write one line, end the turn — never redo work.
NOTES.md (read FIRST every turn) says what is done, what waits and why; a turn is ≤ 60 minutes.

Deliver: out/ = title, caption, chapters, tags, vote, pin, topic, thumbnail, and the video LAST as a hard link; the
cuts stay in `cuts/` (never in out/). Update the ledger and CAST.md. Last progress line: title, length, review rounds,
scores, pictures by day, the cuts.

## 11. Every hard-won fix and its «why» (index)

| fix | why |
|---|---|
| props only where the shot names them; looks without props; PROPS sentence in every prompt | a burger in 18 of 21 shots of one character |
| sheets with empty hands; the sheet gate | ChatGPT copies whatever a sheet's hands hold |
| cast names in CAPITALS in PICTURE lines | the prompt builder attaches a sheet only for a named character |
| every PICTURE line names its place (lint) | a carried place drew a street inside a bank lobby |
| voice direction in the full director form, `style` empty | every other form got read aloud |
| no page-level voice lock | cast voices were silently replaced by the narrator |
| voice_clean: cut at speech end + 60 ms, never at the ASR word end, never into a burst; gates on lines and mix | TTS white-noise bursts = «crackle like lightning»; early ASR ends clipped last words |
| add_mono 20 ms release; hard-cut gate | music notes cut mid-waveform ticked 923 times in one long |
| ambience only where the picture shows its source | a rain bed under a whole episode was «annoying» |
| TTS model fallback per model, per-minute 429 = 61 s rest | quota is per project per model; a per-minute 429 once stopped all speech for the day |
| chapter-by-chapter voices, pictures as each chapter clears | ~400 lines per long vs ~200 lines/day of keys |
| picture QC by Claude on landing + build gate | odd hands reached a published long; a late defect costs the whole render |
| keep the same ChatGPT Chat route through delays | mixed engines change the look mid-film |
| never a substitute / missing shot; rewrite a shot that cannot be drawn | owner: fix, then build |
| ChatGPT quota notice → hold until reset, call re-queued | calls failed one by one and the player was held 6 h for nothing |
| «Chat» mode after every page load | the Work mode pool ran out separately |
| single calls, never «slides» | the multi-image chat returned the reference sheets |
| web lane next-job, pull-ahead, picture feeder | the seat sat ~70 % idle |
| true vertical redraws for cuts; meaningful hooks; covers in the 3:4 grid | letterboxed blur cuts were «not fit» |
| keep an episode folder while a cut is held | the disk guard deleted a long whose Shorts still waited |
| BT.709 conversion, JPEG quality 1.0 | colours drifted up to 39 levels |
| audio mix in steps, in place | a 27-min mix needed > 6 GB RAM |
| comment/pin steps verify video id + identity | an Editor pin landed under a stranger's video |
| one sign-in try at a time | captcha lockouts on a new account |
| retention rules 1–15 | each one a measured drop on the first long's graph |
| vote results only with real counts | honesty with the audience; invented % are forbidden |
| the ledger + ORIGINALITY gate | YouTube's inauthentic-content rule can demonetise the whole channel |

## 12. Starting a new series with what is kept

1. Write the series' own kit (`automations/kits/<series>-common` + one kit per format): README with the CREW table
   (§1), STYLE (§4), STORY_BIBLE with the retention rules (§2), CHARACTERS with the voice-acting method (§3), the
   ORIGINALITY gate (§0), the series ledger. Copy the rules from here; never point a session at this file alone.
2. Tools: `tools/README.md` — copy `tools/studio/*` into `KIT/tools/`, `tools/engine/` into `KIT/engine/`, set
   `format.json` (from `format.example.json`) and `PROMPT_STYLE.txt` (from the example, keep the PROPS sentence),
   put the brand strings in `direction.json` `brand`. Run `python3 -I KIT/tools/test_tools.py` once.
3. Cast: reuse sheets from `/home/Hub/cartoon-characters/<NAME>/` (card.md holds the hub file id, look, voice) —
   register each with `pics.py cast` — or make new ones with empty hands (§4).
4. Hub side, only when the series is approved: a flow (its brief points at the kit), the publish path (an uploader
   with a channel guard, §9), the night rule exception if its audience is abroad (`quiet_hours.NIGHT_FREE`), the picture
   QC timer (`tools/pic_qc.py`), and — if the ChatGPT seat must stay busy — the pull-ahead and the picture feeder (§6),
   rebuilt generically for the new flow keys.

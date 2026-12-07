# MAKE THE CALL — project kit (start here)

**RULE 0, ABOVE ALL (owner 2026-12-05): ORIGINAL, NEVER MASS-PRODUCED — read `ORIGINALITY.md` first.** YouTube does not
monetize repetitive / template / mass-produced («inauthentic») videos; every video passes ⟶ SIGN-OFF ORIGINALITY.

The owner's English animated interactive-story channel. Started 2026-12-01. If a new session is told
«میک د کال», «کیت میک د کال», «سبک سیوو» or «اتوماسیون کانال جدید», this folder is the whole project.

## What it is
- **Name:** Make The Call. **Handles:** YouTube `@MakeTheCalls` (https://www.youtube.com/@MakeTheCalls),
  Instagram `makethecalls`. **Google account:** makethecall.tv@gmail.com (its password is in
  `/home/Hub/.secrets/google/makethecall.pw`, 600, never printed). Never use behnamjalali88 for this project.
- **Format:** second-person ("you") animated stories about money, crime, scams, business and tech, told as
  a motion comic in «سبک سیوو» (the style of IG @saveo.house, see STYLE.md). Every episode stops at a decision;
  the comments vote; the next part follows the winning vote. Real-world facts go in «case file» cards.
- **Tagline / bio:** "The red phone rings. You make the call. The comments decide what happens next."
- **Brand signature:** the main character's RED rotary phone. It rings at every decision (also the brand
  sound at the start and end of every video). Brand yellow `#FFC400`, danger red `#E0262B`.
- **Audience:** English, US first. Publish at New York prime time (see PIPELINE.md). The Tehran night rule
  does not apply to this page (`quiet_hours.NIGHT_FREE`).

## The CREW (owner 2026-12-03: «when I name the roles — director, writer, editor, production designer… — it is to get
## high-quality output»)
Every Short and every long is made by a full film crew. The session plays EVERY role, IN TURN, each with its own
checks, and writes each role's sign-off in NOTES.md: `SIGN-OFF <ROLE>: OK — <one line>` or `SIGN-OFF <ROLE>: FIX n —
<what>` (fixed, then signed again). A step does not start until the sign-offs before it are written; «OK» without the
checks done is a lie, and the next role sends the work back. The steps of the kits name the gate where each signs.

| role | owns | checks before signing |
|---|---|---|
| SHOWRUNNER | the promise, the series ledger | never-twice topic; the one-line hook a stranger would click; an honest vote/next part; at delivery: would I watch this to the end? (else back to the step that failed) |
| HEAD WRITER | the script | cold open on action with the stakes (money + threat) in the first line; open loops; a turn every 30–45 s; spoken American English; each line in one character's voice; numbers as words |
| STORY EDITOR | clarity, logic, truth | reads it as a stranger: who/where/what-is-at-stake clear at every point; no logic hole; no dead stretch (≥ 20 s without a new fact, turn or question); every case-file fact true and general; cuts what repeats |
| DIRECTOR | the shot list + direction.json | one clear moment per shot; what the viewer must FEEL in each scene; a performance note per voice line (to the voice director); the shock shots, decisions, the vote; a new picture for every beat |
| CINEMATOGRAPHER | framing | shot sizes vary (wide / medium / close / insert), never 3 of one size in a row; eyelines match across cuts; the light of the time of day; faces in the safe area, out of the caption zone |
| PRODUCTION DESIGNER (continuity & props) | places, props, wardrobe | the PROPS table in NOTES.md (prop → the only shots that name it); LOCATIONS lines; wardrobe as the sheets in every shot; time of day and weather per scene; no readable text; the CONTINUITY pass on every picture (below) |
| CHARACTER DESIGNER | the sheets and looks | sheets with EMPTY hands (characters/SHEETS.md); looks without props; every face on model in every picture; a new character = its sheet first |
| VOICE DIRECTOR (casting) | voices and performance | a voice that fits each character's age and temper (CHARACTERS.md); every line's emotion as the scene needs (angry, scared, laughing, whispering, crying) given by the separate direction, NEVER in the spoken text; listens to every line: believable, right emotion, right speed, nothing read aloud that is not in the script (ASR), voice_clean CUT/REMAKE |
| SOUND DESIGNER | SFX, ambience, phone EQ | an SFX on every on-screen event; ambience only where the picture shows its source; qc/voice_clicks.json empty (no crackle at any line end); nothing clipped |
| COMPOSER / MUSIC EDITOR | the score | changes with the story (per chapter/beat), drops on shocks, risers into each decision and the vote, ducked −18 dB under the voice, never fighting a line |
| EDITOR | the cut | a new picture every 2–4 s (no still > 6 s without a move or punch-in); gaps 0.25–0.6 s, longer only where a beat earns it; captions in sync; the first 5 s have no breath |
| COLORIST | the look of the frames | one palette per scene, no colour jump between shots of one scene; readable on a phone (no murky frame); warm key vs teal shadows |
| SCRIPT SUPERVISOR / QC | the whole film vs the script | every line heard in order (mix ASR); every picture matches its line; HUD numbers right; −14 LUFS, TP ≤ −1; length; safe areas; no garbled text; the CONTINUITY table complete |
| GROWTH / PACKAGING | title, thumbnail/cover, text | the title and thumbnail promise exactly what the video delivers (and the video delivers it in the first 30 s); readable at 160 px; the first frame matches the thumbnail; description/tags/vote words |

**The CONTINUITY pass** (production designer + script supervisor, on every picture as it arrives and again on the
contact sheet): one row per shot in NOTES.md — `NNN | who is in it | wardrobe ok? | what each hand holds (vs the
PICTURE line) | place + light (vs the last shot) | verdict`. A prop the PICTURE line does not name, a missing beanie, a
day shot in a night scene = a redo with the fix written into the prompt.

## Files
| path | what |
|---|---|
| `STYLE.md` | the visual and editing bar («سبک سیوو» and how we beat it) |
| `CHARACTERS.md` | the cast, their sheets, the voices |
| `STORY_BIBLE.md` | formats, story rules, policy guards, season 1 |
| `PIPELINE.md` | how an episode is made and published, step by step, with the tools |
| `brand/` | avatar (centered 1024 for profiles), banner 2560×1440 (safe-area fitted), main character sheet, 4 sample scenes, the saveo reference video |
| `characters/` | the cast sheets (made by ChatGPT from the main sheet); `SHEETS.md` = the sheet rule (empty hands) and the remake plan |
| `season1/ep01/` | S1E1 «The Wrong Number» (reel/short): image prompts, Hydrogen brief, voice lines |
| `long/long01/` | Long 01 «The $500 Storage Unit» (YouTube long, 16:9): script with 113 shots |
| `tools/` | the hub scripts used (queue ChatGPT pictures, fetch them, voices, refs) |
| `../makethecall-long/` | the DAILY LONG story kit (flow `makethecall_long`, every day from 2026-12-06, ~8 min = `format.json`): README, engine (direction.json, cuts.py: the reel + 3 promo Shorts), tools (pics.py, build.py, fmt.py), series/LONGS.md |
| `../makethecall-episodes/` | the daily Short kit (flow `makethecall_ep`): RETIRED after the 12-05 Short (its Shorts are cut from the long now) |

Working folders with the made pictures/voices/renders: `/home/Hub/makethecall/` (hub) and
`/home/studio/mtc-ep01/`, `/home/studio/mtc-long01/` (workshop). Images/audio/video are gitignored here.

## Owner decisions (keep)
- Quality bar: clearly above @saveo.house — premium writer, director, editor, set designer (owner 12-01).
- Pictures: ChatGPT (the hub's `gpt` player, the owner's account) first, at its emptiest hours; Gemini Pro
  accounts 4 and 5 coming (owner, by 2026-12-02). Building/assembly: Hydrogen (agy-build) FIRST; ⟨2026-12-06⟩ when Hydrogen cannot build (agy-build QUOTA, a
  Google login refusal, or failing twice — makethecall-long/README.md step 8) the session's Claude builds the same
  thing itself, same brief, rules, tools and bar, never waiting for Hydrogen. Story, storyboard
  and final review: Claude.
- **Cadence (owner 2026-12-04): ONE LONG EVERY DAY** (~8 minutes, like DotCoin and bjtech; flow makethecall_long, every
  day from 2026-12-06 at 21:00 New York), made by the full crew, and from each long ONE reel/Short (the owner posts
  the Instagram reel himself: the hub leaves it in /home/Hub/makethecall/reels/<day>/; the same file goes to YouTube
  Shorts) + THREE promo Shorts that send viewers to the episode (the channel; Related video refused to the Editor). The separate daily Short
  (makethecall_ep) ends with its 12-05 Short. Assembly by the kit's own tools (makethecall-long/tools/build.py), not
  Hydrogen (one account left, ~22 M tokens a week for every page). If ChatGPT holds 400–500 pictures a day, the long
  grows to ~14 minutes (format.json).
- Earlier cadence (owner 2026-12-02 ~21:30Z, superseded 12-04): the daily Short + **4 long videos a week** (flow makethecall_long: Sunday,
  Tuesday, Thursday and Saturday at 21:00 New York = 05:30 Tehran Mon/Wed/Fri/Sun in US winter), all automated.
- Earlier cadence (owner left it to Claude, superseded): IG 1 reel/day + YT 1 short/day for the first 2 weeks (new-page rule
  after the 11-29 suspensions), long videos 1/week at first, 2/week once the extra picture lanes work; decide
  more from measured numbers.
- Instagram is not on IG-Hub yet: the owner's Facebook account is locked (checkpoint since 11-29), so the
  tester invite waits. Until then the owner posts the reel by hand; Claude gives file + cover + caption + time.
- The AI-creator label on IG: off (cartoon characters, no realistic AI person). Every video "not made for kids".
- The vector-rig cartoon test (/home/studio/cartoon-en) was rejected: «اصلا رضایت نداشتم». Do not go back to it.

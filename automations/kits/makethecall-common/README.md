# MAKE THE CALL — project kit (start here)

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

## Files
| path | what |
|---|---|
| `STYLE.md` | the visual and editing bar («سبک سیوو» and how we beat it) |
| `CHARACTERS.md` | the cast, their sheets, the voices |
| `STORY_BIBLE.md` | formats, story rules, policy guards, season 1 |
| `PIPELINE.md` | how an episode is made and published, step by step, with the tools |
| `brand/` | avatar (centered 1024 for profiles), banner 2560×1440 (safe-area fitted), main character sheet, 4 sample scenes, the saveo reference video |
| `characters/` | the cast sheets (made by ChatGPT from the main sheet) |
| `season1/ep01/` | S1E1 «The Wrong Number» (reel/short): image prompts, Hydrogen brief, voice lines |
| `long/long01/` | Long 01 «The $500 Storage Unit» (YouTube long, 16:9): script with 113 shots |
| `tools/` | the hub scripts used (queue ChatGPT pictures, fetch them, voices, refs) |
| `../makethecall-long/` | the LONG story kit (flow `makethecall_long`, 4 a week): README, engine (direction.json), series/LONGS.md |
| `../makethecall-episodes/` | the daily Short kit (flow `makethecall_ep`) |

Working folders with the made pictures/voices/renders: `/home/Hub/makethecall/` (hub) and
`/home/studio/mtc-ep01/`, `/home/studio/mtc-long01/` (workshop). Images/audio/video are gitignored here.

## Owner decisions (keep)
- Quality bar: clearly above @saveo.house — premium writer, director, editor, set designer (owner 12-01).
- Pictures: ChatGPT (the hub's `gpt` player, the owner's account) first, at its emptiest hours; Gemini Pro
  accounts 4 and 5 coming (owner, by 2026-12-02). Building/assembly: Hydrogen (agy-build). Story, storyboard
  and final review: Claude.
- Cadence (owner 2026-12-02 ~21:30Z): the daily Short + **4 long videos a week** (flow makethecall_long: Sunday,
  Tuesday, Thursday and Saturday at 21:00 New York = 05:30 Tehran Mon/Wed/Fri/Sun in US winter), all automated.
- Earlier cadence (owner left it to Claude, superseded): IG 1 reel/day + YT 1 short/day for the first 2 weeks (new-page rule
  after the 11-29 suspensions), long videos 1/week at first, 2/week once the extra picture lanes work; decide
  more from measured numbers.
- Instagram is not on IG-Hub yet: the owner's Facebook account is locked (checkpoint since 11-29), so the
  tester invite waits. Until then the owner posts the reel by hand; Claude gives file + cover + caption + time.
- The AI-creator label on IG: off (cartoon characters, no realistic AI person). Every video "not made for kids".
- The vector-rig cartoon test (/home/studio/cartoon-en) was rejected: «اصلا رضایت نداشتم». Do not go back to it.

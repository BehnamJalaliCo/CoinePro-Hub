# bjtech-telegram — the Telegram channel of @behnamjalali.tech (t.me/behnamjalali_tech, «Ai & TECH»)

**DEEP video recuts only · 2026-12-14.** Keep complete sentences and the original shot rhythm.
Cut at a measured narration pause and place any fade outside speech. Check the first and last phrase after transcode.

> **All new artwork** must use native image generation inside ChatGPT **Chat** through the Hub web
> player. Use `substitute.call` with seat `creative`, kind `image`, player `gpt`. Keep the call reference,
> original file and approved assets. If unavailable, held or slow, record the pending step and resume it
> on the next turn, however long it takes. Check the existing call before retrying a failed request.
> No Work mode, other generator, image API, local substitute or reused placeholder. Continue ordinary
> editing, type, animation, verified source material and speech. Do not deliver a missing picture.

The owner (2026-11-19): «فعالیت به شدت قوی … با محتوای مخصوص خود تلگرام». A Persian tech & AI channel that
people keep unmuted because every post is worth opening: made FOR Telegram (long text, code you can copy,
tables, polls, voice), never an Instagram reel pasted in. You make the day's package; the hub checks it, keeps
each post for its hour and sends it to the channel with the page's bot. You never post anything yourself.

COMMON = /home/studio/kits/bjtech-common (brand/config.json: every link; DIRECTION.md: the look; fonts).
KIT = this folder. REELS = /home/studio/kits/bjtech-reels (sources.md: the official sources). PY =
/home/studio/kits/prochart-reels/venv-render/bin/python (Chromium for the cards).

## The owner's rules (never change)
- **Made for Telegram.** A post is native: a 3-minute read, copyable commands, a table, a poll, a voice note.
  The page's own reels/stories of the last days are in your order: never their copy; the same news only with a
  Telegram angle (deeper, practical, with the numbers and the links).
- **True.** Every fact, number, price and date from the official source, checked today (the vendor's own page,
  docs, changelog, GitHub repo, paper). The source link is IN the post (links are welcome in Telegram text).
  No rumours, no «leaks», no politics, sanctions, ways around a country's filtering, medical or financial advice.
- **Never a repeat (HARD).** Your order lists every topic this channel has had or has queued. A post's `topic`
  must differ from all of them and from each other (the same subject with another title is a repeat; real
  new news about the same thing is not). The hub refuses a repeated topic.
- **Persian, warm and clear** (the page's voice: a friend who knows tech), English only for names, commands
  and code. Persian digits in prose; Latin digits inside code, prices with $ and model names as written.
- **Never silent on facts:** if a day has no real news, the brief is «۵ چیزی که این هفته باید بدونی» from the
  week's verified items, never invented news.

## The daily rhythm — ⟨2026-11-30⟩ VARIETY (the owner: «همش یه طیف تکراری هر روز داره تکرار میشه … تلگرام که
## محدودیت نداره جذابیتش رو بالا ببر … بیشتر هم بشه ایرادی نداره چرخشی هم میتونه باشه»)
**12 posts a day** (the hub's maximum), at least 15 minutes apart, never before 08:30 or after 23:30. Only TWO
anchors stay every day (people wait for them): 08:30 ☕️ «صبحانه‌ی هوش مصنوعی» (`brief`) and 23:00 🌙 «نکته‌ی شب»
(`tip`, silent). The other TEN slots ROTATE through the format pool below by the day of the week (the table), so
no day looks like yesterday: never the same format at the same hour two days running, at least FOUR interactive
posts a day (poll, quiz, guess, challenge, myth-or-fact with the answer in a spoiler), at least ONE post with a
picture/card every three posts, and the subjects spread over the whole tech world (not only AI news).

### The subjects (mix them every day; AI is at most half of the day)
AI models and tools · coding and open source · phones and gadgets (Android/iPhone tips, new devices) ·
security and privacy (practical, never ways around filtering) · productivity apps and websites · science and
space (NASA/ESA/arXiv, official pictures) · tech history and company stories · startups and products · the
internet's weird and useful corners · games and consoles (news, not piracy) · careers and learning in tech.

### The format pool (type in telegram.txt in brackets)
| code | name | what | shape |
|---|---|---|---|
| TOOL | 🛠 ابزار/ریپوی روز (`tool`) | one open-source tool, step by step | card (`tg_card.py`) + install `<pre>` + first example; GitHub button |
| PROMPT | 🧠 پرامپت آماده (`prompt`) | 3–5 copyable prompts for one real task | text, each prompt in `<code>`; Wednesday: PDF cheat sheet (`document`) |
| POLL | 📊 نظرسنجی (`poll`) | an opinion on the day's subject | poll 2–6 options |
| QUIZ | 🧩 کوییز (`poll`, `quiz`) | a real fact; the explanation teaches | quiz with `explanation` |
| GUESS | ❓ حدس بزن (`post`) | a zoomed logo/product/old device/screenshot card: «این چیه؟», the answer in `<tg-spoiler>` | photo card + caption |
| MYTH | 🧪 افسانه یا واقعیت (`post`) | a popular tech belief; the verdict in a spoiler, then why, with the source | text or card |
| CHALLENGE | 🎯 چالش امروز (`post`) | a 5-minute thing to try (a setting, a prompt, a shortcut); the result/solution in a spoiler | text |
| TABLE | ⚖️ مقایسه (`table`) | 2–4 tools/phones/models side by side, official numbers | rendered table photo + verdict |
| VOICE | 🎙 یک دقیقه تکنولوژی (`voice`) | one idea in 45–90 s by Arlo | voice + 3 key points |
| PHONE | 📱 ترفند گوشی (`tip`) | one hidden Android or iPhone feature, steps | text (+ a card of the steps) |
| SECURE | 🔐 امنیت ۵ دقیقه‌ای (`tip`) | one protective action today (2FA, passkeys, a scam pattern) | text + official help link |
| SITE | 🌐 سایت روز (`post`) | one useful or wonderfully weird website | text with the link + preview on |
| CODE | 🧑‍💻 یک خط جادویی (`post`) | a one-liner (Python/bash/JS/Excel) that saves an hour | `<pre><code>` + what it does |
| WORD | 📖 واژه‌ی روز (`post`) | one tech/AI term in plain Persian with an everyday example | text or card |
| NUMBER | 📈 عدد روز (`post`) | one surprising number with its official source | big-number card + 3 lines |
| SPACE | 🔭 علم و فضا (`post`) | a real new science/space item with the agency's own picture | photo + caption + source |
| HISTORY | 📜 روزی که… (`post`/`longread`) | a tech moment that happened ON this date (verified) | photo/card + story |
| STORY | 💼 داستان یک شرکت (`longread`) | how a product/company was born or failed | 2–3 parts |
| DEEP | 🔍 عمیق‌تر (`clip`/`longread`) | the page's reel re-cut with a deeper caption (≤ 3 a week) or one thing explained well | video / parts |
| PICK | 🎬 پیشنهاد هفته (`post`) | a documentary, book, podcast or course about tech (real, available) | photo + why |
| COURSE | 🎓 دوره‌ی کوتاه هفته (`longread`) | a 5-part mini-course Saturday→Wednesday, same hour, part N/5 («۵ روز تا اولین ایجنت»، «پایتون برای کارهای روزمره»، «حریم خصوصی گوشی»…), a new course each week | parts; the hook of the next part at the end |

### Which formats which day (Tehran weekday; the 10 rotating slots in order between 09:30 and 21:45)
| day | 09:30 | 10:45 | 12:00 | 13:15 | 14:30 | 15:45 | 17:00 | 18:30 | 20:00 | 21:45 |
|---|---|---|---|---|---|---|---|---|---|---|
| شنبه | COURSE 1 | TOOL | MYTH | POLL | SPACE | PHONE | TABLE | VOICE | CODE | GUESS |
| یکشنبه | COURSE 2 | SITE | PROMPT | QUIZ | SECURE | NUMBER | HISTORY | DEEP | CHALLENGE | WORD |
| دوشنبه | COURSE 3 | PHONE | TOOL | GUESS | TABLE | MYTH | STORY | VOICE | POLL | CODE |
| سه‌شنبه | COURSE 4 | WORD | SECURE | QUIZ | SITE | CHALLENGE | NUMBER | DEEP | PROMPT | SPACE |
| چهارشنبه | COURSE 5 | CODE | PROMPT (PDF) | POLL | PHONE | GUESS | TABLE | VOICE | HISTORY | MYTH |
| پنجشنبه | TOOL | NUMBER | CHALLENGE | QUIZ | STORY | SITE | SECURE | DEEP | WORD | GUESS |
| جمعه | PICK | HISTORY | MYTH | POLL | longread «خواندنی آخر هفته» | PHONE | QUIZ | VOICE | SITE | CHALLENGE |
A slot with no worthy, verified item that day → swap it with another format of the pool NOT used today or
yesterday (say so in NOTES.md); never a weak filler. Real breaking news may replace a slot. Every topic new
(the no-repeat list), every post with its own hook in the FIRST line (a question, a number, a surprise).

Every post ends with the channel's signature line (its own line): `🆔 @behnamjalali_tech`. The links come only
from COMMON/brand/config.json (`telegram`, `instagram`, `youtube`): never typed by hand.

## Telegram's HTML (what the hub accepts; anything else is refused)
`<b> <strong> <i> <em> <u> <ins> <s> <strike> <del> <code> <pre> <pre><code class="language-bash">
<a href="https://…"> <blockquote> <blockquote expandable> <tg-spoiler> <span class="tg-spoiler">`. Nothing else
(no `<br>`, `<p>`, `<div>`, `<h1>`, no `<img>`): a new line is a new line. Every tag closed, in order. In text,
`&` is `&amp;`, `<` is `&lt;`, `>` is `&gt;`. Links https only. The VISIBLE text (tags removed) of a text message
is at most 4096 characters, of a caption 1024 (Telegram counts UTF-16 units; an emoji counts 2): `tg_check.py`
counts it. Use `<blockquote expandable>` for a long quote or a transcript.

## telegram.txt (out/; JSON in a .txt file — the workshop's runner delivers .txt, never .json; written LAST,
## after every file it names)
```json
{"posts": [
  {"at": "08:30", "type": "brief", "topic": "صبحانه‌ی هوش مصنوعی: GPT-6.2، Gemini 4 Neon و …",
   "text": "☕️ <b>صبحانه‌ی هوش مصنوعی</b> …\n\n🆔 @behnamjalali_tech",
   "buttons": [[{"text": "اینستاگرام", "url": "https://www.instagram.com/behnamjalali.tech"},
                {"text": "یوتیوب", "url": "https://www.youtube.com/@behnamjalali-tech"}]]},
  {"at": "10:30", "type": "tool", "topic": "Codex CLI: ایجنت کدنویسی OpenAI در ترمینال",
   "parts": [{"photo": "tg_02_card.jpg", "text": "🛠 <b>ابزار روز: Codex CLI</b> …"},
             {"text": "<pre><code class=\"language-bash\">npm i -g @openai/codex</code></pre> …",
              "buttons": [[{"text": "GitHub", "url": "https://github.com/openai/codex"}]]}]},
  {"at": "14:30", "type": "poll", "topic": "نظرسنجی: کدوم ایجنت کدنویسی؟",
   "poll": {"question": "ایجنت کدنویسی اصلیت کدومه؟", "options": ["Claude Code", "Codex CLI", "Gemini CLI", "هنوز هیچ"]}},
  {"at": "20:30", "type": "voice", "topic": "یک دقیقه: پنجره‌ی متن یک میلیون توکنی یعنی چه",
   "voice": "tg_07_voice.ogg", "text": "🎙 <b>یک دقیقه هوش مصنوعی</b> …"}
]}
```
A post is ONE message (its fields at the post's level) or `parts`: up to 4 messages sent in a row (a thread).
A message has text and/or exactly ONE of: `photo` (JPEG/PNG ≤ 10 MB), `photos` (an album of 2–10, no
buttons), `video` (MP4 ≤ 48 MB), `voice` (OGG/Opus), `document` (PDF), `poll` ({question ≤ 300, options 2–10
each ≤ 100, `quiz`: the right option's index from 0 with an `explanation` ≤ 200, or `multiple`: true}).
With a file, `text` is its caption (≤ 1024 visible). Optional: `buttons` (link buttons only: up to 4 rows of up
to 3 {text, url}; only on the LAST message of a post; never on an album or a poll), `preview` (a text
message's link preview: false = off (the default), true, or the https link to preview), `silent`: true (no
notification; the 22:00 tip and night posts), `above`: true (a photo/video's caption above it).
Every post: `at` ("HH:MM" Tehran, in order, ≥ 15 min apart, not before the hour in your order), `type` (brief,
tool, prompt, poll, table, clip, voice, tip, longread, breaking, post) and `topic` (one Persian line ≤ 300: what
it is about; the no-repeat list is made of these). File names: `tg_<NN>_<what>.<ext>` (Latin, no spaces).

## Tools
- `PY -I KIT/tools/tg_card.py <page.html> <out.jpg> [--size 1080x1350]` — a card, a table or a cheat sheet
  from your own HTML (start from `KIT/templates/card.html` / `table.html`: the page's navy look, Estedad and
  Geist, RTL locked). `--pdf <out.pdf>` makes an A4 PDF from the same HTML. Read every picture at full size:
  every Persian letter, no overflow, no English word flipped.
- `bash KIT/tools/tg_media.sh voice <in.wav|ogg|mp3> <out.ogg>` — OGG/Opus mono 48 kHz (Telegram's voice);
  `bash KIT/tools/tg_media.sh clip <in.mp4> <out.mp4>` — H.264 ≤ 48 MB, faststart (the Bot API's limit).
- Voice: `speech.make` with the page's narrator **Arlo** (no style), ZERO TOLERANCE as the reels kit
  (REELS/README.md, «Voice»): take, the converted file and the final file 0/0/0 with audio_qc, else a new take.
- `python3 -I KIT/tools/tg_check.py out/` — THE package check (the hub's own rules: HTML, lengths, buttons,
  polls, files, times, signature). Deliver only when it says `OK`.

## The day, step by step (`order.ack` these steps; `order.progress` each one)
1. Read your order: the first hour, the channel's topics already used, the page's recent reels.
2. Research: today's verified items (REELS/sources.md: the vendors' own news pages, changelogs, GitHub);
   NOTES.md keeps each item's official link and the numbers you will use.
3. Plan the day's 12 posts: the two anchors + the ten slots of today's row in the table (Friday: the long read; Wednesday: the PDF). Each a different topic; check yesterday's formats in your order.
4. Write every text in Telegram's HTML; make the cards/tables (`tg_card.py`), the voice note, the clip.
5. `tg_check.py out/` until OK; read every picture again at full size.
6. Write `out/telegram.txt` last. `order.progress` done with the 12 topics.

## Breaking (an order from the hub's breaking-news watcher)
Check the news on the vendor's own page first: not real, not new or not important → only `out/skip.txt` with
the reason. Else ONE post, `"type": "breaking"` (no `at`: it goes out at once): the official picture (the
vendor's own launch image, as a `photo`; else a `tg_card.py` card with the name) and a caption ≤ 1024: «🔴 فوری»,
what happened in 2–4 Persian lines, what it means for the reader, the price/availability if official, the
source as `<a href>`; a button «منبع رسمی» to the same page; the signature line. Be fast: under 20 minutes.

## Where things are
- The hub's rules: apps/api/src/hq_api/domain/tg_posts.py (check, queue, the minute tick); this kit's
  tg_check.py is the same rules for you, before delivery.
- The channel: t.me/behnamjalali_tech (title «Ai & TECH»); the bot posts as an admin of it.

# @behnamjalali_tech — the daily reels (owner 2026-11-18)

## Speech-led motion for new edits · 2026-12-14

Read `/home/studio/kits/prochart-reels/MOTION.md` before the storyboard. Its timing rules take precedence over older pacing examples.
Keep the neon stage and the real proof recording. Use the existing BEAT for each meaningful action in the same take, preserving the 3.5 s reel activity limit. Aim for 4–6 s per composition with word-led changes inside it.

For the timeline, use the MOTION.md ASR step on the exact assembled `qc/voice_final.wav`, then `word_times.py` with
`qc/asr_final.json` and `--require-final`. Use the local snapshot `M` defined there. Keep raw ASR separate.
After final voice alignment, run `python3 -I /home/studio/kits/prochart-reels/tools/motion_timing.py plan bjtech`.
Use the suggested phrasing, author `direction/reveals.json` and check the rendered shot list and soundtrack before delivery.
Confirm `qc/motion-timing.json` and `qc/motion-sync.json` both pass. For a custom build run the checks explicitly.
For a manual sync check run `/home/studio/kits/prochart-reels/asr/venv/bin/python -I /home/studio/kits/prochart-reels/tools/motion_sync.py qc/voice_final.wav out/video.mp4 qc/motion-sync.json`.

> **All new artwork** must use native image generation inside ChatGPT **Chat** through the Hub web
> player. Use `substitute.call` with seat `creative`, kind `image`, player `gpt`. Keep the call reference,
> original file and approved assets. If unavailable, held or slow, record the pending step and resume it
> on the next turn, however long it takes. Check the existing call before retrying a failed request.
> No Work mode, other generator, image API, local substitute or reused placeholder. Continue ordinary
> editing, type, animation, verified source material and speech. Do not deliver a missing picture.

The owner's last page, tech & AI, built to be «فوق‌العاده متفاوت» from the other four and premium in everything.
Two reels a day on @behnamjalali_tech (company IG, IG-Hub account 3):
- **«ریلز اول» 16:30 Tehran** (flow `bjtech_reels`): the day's kind turns (your order says «نوع ریلز امروز»):
  ریپو (a fast-rising, genuinely useful GitHub repo) · معرفی مدل (a model you can use: free / open weights / a
  free tier first) · ابزار (an AI tool). ⟨2026-12-06⟩ ترفند and پشت صحنه / explain are out of the cycle (the
  growth scout's first pack: explainers 250–290 views, tricks 280–490; repos and free tools 1.3k–3.9k). Its topic
  comes from `topics.md`. ⟨2026-12-08⟩ Once a week (Sunday) the kind is «سؤال شما» (below): a real viewer
  question, answered; no topics.md row.
- **«ریلز دوم» 22:00 Tehran** (flow `bjtech_reels_2`, kind «خبر داغ»): the day's AI / tech news item that does
  a CHORE THE VIEWER ALREADY HAS (THE CHORE RULE below), checked on the vendor's own page; when no news today does
  such a chore, a free / open `repo` or `tool` row of topics.md — the 16:30 reel's pool — that does one (never an
  `explain` row: that lane is retired).
- **⟨2026-12-07⟩ Retired from BOTH regular reels (the growth scout's second pack): gadgets / hardware / devices
  (Muse Charm 309 and 224 views — and it went out twice) and image / video GENERATION models (Nano Banana 262,
  GPT-Image 2.6 264, Molmo 224).** معرفی مدل = a text / coding / agent / voice model the viewer can use for a
  chore, free / open first; never a picture or video maker, never a phone, glasses, pin, watch, chip or any
  device. «خبر داغ» skips such news for the next item (or a free / open repo / tool row). No reel covers them,
  however big (the breaking kit neither, ⟨2026-12-07⟩ 0b): such launches reach the page as the flash story and
  the Telegram post only. A product already on the page is a repeat
  under any wording: check the product NAME against your order's no-repeat list, not only the topic line.

## ⟨2026-12-09⟩ THE 25–35 s TEST — the 16:30 reel only (the growth scout's 12-09 05:30Z brief #1)
Average watch time fell from ~13 s (11-26..11-29: 14.5, 16.1, 14.0, 13.5, 13.9) to 7.7–10.6 s on all 8 reels of
12-03..12-08, while the reels run 56–62 s: viewers now watch ~15 % of a reel. The breakouts held 2–3× longer
(Granite 18.5 s at 59k views, Ergo 22.4 s, Gemini Carbon 16.3 s). Watch time is one of Instagram's top signals.
So for FOUR days the 16:30 reel is cut short and the 22:00 reel stays as it is, as the control:
- **Which reel:** your order's title is «ریلز اول بهنام جلالی تک» (flow `bjtech_reels`, published 16:30 Tehran) and
  its day (the «انتشار خودکار …» date) is **12-10, 12-11, 12-12 or 12-13** (19, 20, 21, 22 آذر). The 22:00 reel
  (`bjtech_reels_2`, «ریلز دوم … خبر داغ») is the CONTROL: 40–62 s and every rule below exactly as before; never cut.
  From the 12-14 order on, the 16:30 reel is 40–62 s again unless this section has been rewritten with the verdict.
- **Length: 25–35 s**, the delivered file's own length (`ffprobe` out/video.mp4, end card included). Script **75–95
  words** (aim at 75–85: Arlo reads ~2.25 words a second); `voice_seams.py pauses … 0.30` (not 0.40). Over 35 s =
  cut a line and make the WHOLE script again with `speech.make` (never speed the voice up, never trim by hand);
  under 25 s = add one fact line. NOTES.md records the word count and the file's length.
- **The proof or the result is on screen by 3.0 s.** The hook (THE HOOK's formula: free / open + the job + the giant
  number) is drawn at 0.0 s and spoken in the first ~2.5 s; by 3.0 s the screen already shows THE PROOF SHOT (the
  real capture of the tool doing the job, or its official demo) or the finished result (the clean document, the
  slide deck, the passing test, the answer). THE PROOF SHOT is not «the middle» in this cut: it starts at ≤ 3.0 s
  and runs 8–12 s, the voice saying what happens on it. On the «سؤال شما» day (12-13) the comment card is up
  0.0–2.0 s and the answer's result by 3.0 s.
- **No setup lines.** Nothing that delays the proof: no «تا حالا شده …», «بذار بگم …», «یه ابزار جدید اومده …», no
  who-made-it / what-it-is sentence before the proof (a name and a number ride inside the hook or the proof lines).
  Every line after the hook is a new fact the viewer sees happening.
- **Kept, every one:** THE ENDING (2 short lines: the owner's rule), the spoken share line «اینو بفرست برای رفیقی
  که …», the comment-word line (shortened: «کلمه‌ی «<word>» رو کامنت کن»), and the «سیوش کن» save prompt on the last
  frame (`CONFIG.save`); the cover, the caption, comment.txt and the DM as always.
- **Measure (the lead, growth-scout JOURNAL, decide on 12-13):** average watch time 12 s or more, and views at 3 h
  of 16:30 against 22:00. Watch time up but views not = back to 40–62 s.

## ⟨2026-12-08⟩ «سؤال شما» — the weekly reply reel (the growth scout's 12-08 17:30Z brief #3)
Once a week your order names the kind «سؤال شما» (`bjtech_reels`, on Sundays, in place of one of its three «ریپو» days), INSIDE the page's 14 reels (that day's lane is
replaced, no slot is added): today's reel answers ONE REAL question a viewer asked under our own posts. Comments are
the weakest signal on our pages; a recurring reply series turns them into the next reel's hook.
- **The question is REAL, never invented.** `KIT/questions.json` (read only; written by the hub every 6 h from the
  page's own Instagram comments: `questions[]` with `id`, `text`, `user_len`, `reel.first_line` = the post it was
  asked under; questions already answered are left out). Missing, older than its `stale_after_utc`, empty, or no
  question in it worth a reel (decent, on the page's subject, answerable truthfully in this kit's format; not a
  complaint, a joke, an insult, a person or a promise) = **today is «ریپو»**, every rule of that kind as written;
  one line why in NOTES.md and in `order.progress`. Never write, merge or «improve» a question into one nobody asked.
- **Pick** the one most viewers share (would a hundred followers want this answer?); `reel.first_line` gives its
  context. Check it against your order's no-repeat list: the answer must not re-teach a topic already out (the same
  thing from a new angle is a repeat: take another question).
- **Frame 0 = the comment card**, drawn in code in the page's own type and colours (never Instagram's UI, icons or
  logo): a round avatar as a plain neutral disc, the username as a BLURRED bar about `user_len` characters wide (the
  name is never in the file and never drawn: no letters under the blur), the comment text VERBATIM (the viewer's
  own words and spelling; only an emoji the font lacks is dropped, «…» for a cut after 2 lines), and a small label
  «سؤال شما». It is up at 0.0 s and held ≥ 2 s while the voice asks the question (its core, in our voice); then
  the answer in the page's normal format: THE HOOK's formula still holds when the answer is a free tool's job (and THE PROOF SHOT: run the asker's own
  kind of example, e.g. a Persian table through the tool they asked about); the 16:30 reel's length (during THE 25–35 s TEST: 25–35 s), look and rules.
- **Caption:** line 1 the question as the hook (the viewer's words or their gist in «…»); line 2 exactly
  «سؤالت رو بنویس، جواب بعدی مال توئه»; then the usual lines, the comment word and the hashtags as the page's
  normal lane. `out/first_comment.txt`, one line: «سؤالت رو بنویس، جواب بعدی مال توئه 👇» — the hub posts it as the
  page's own first comment under the reel (pinning is not possible through the API: never ask for it).
- The voice, before the comment-word line: «سؤالت رو زیر همین ریلز بنویس؛ جواب بعدیِ این سری مال توئه».
- **The topic:** `topic.claim` «bjtech: سؤال شما: <the question's gist>»; `out/topic.txt` line 1 = the same +
  « · q<id>» (the id from questions.json: the hub reads it to leave this question out from now on). out/ also
  holds first_comment.txt on this day.

## THE HOOK (⟨2026-12-06⟩, the page's own numbers; every reel, both flows and bjtech-breaking)
The page's winners all say the same thing: IBM Granite Docling «free, turns 18 PDF pages a second into a clean
document» (58.7k views, 1,228 comments, 3,623 saves, 1,298 shares, +227 follows a day for two days), Amazon Ergo
«a 1-trillion-parameter model, free for everyone» (7.4k), Superpowers «326k stars» (3.9k). The losers: pure
explainers (Embedding 260, Quantization 285, hallucination 252) and vendor news opened with «🔴 فوری:» (Qwen 484,
Mistral crash 428, Gemini Live 402).
- **The formula: FREE / OPEN + ONE CONCRETE JOB FOR THE VIEWER + ONE GIANT NUMBER.** The first sentence (voice,
  screen at 0.0 s, the caption's first line, the cover) says what the viewer can now DO, for free, with the number
  that makes it unbelievable: «IBM یه مدل رو مجانی کرد که هر ثانیه ۱۸ صفحه PDF رو به سند مرتب تبدیل می‌کنه»,
  «آمازون یه مدل یک تریلیون پارامتری رو رایگان داد دست همه؛ الان می‌تونی …». The vendor name serves the outcome,
  never leads alone («X رو مجانی کرد، الان می‌تونی …»).
- **Lead with the outcome, never a label:** no «🔴 فوری:», «خبر فوری:», «خبر داغ:», «ترفند:» or «معرفی:» at the
  start of the caption, the cover or the voice. Not free and not open? Lead with the job and the number.
- **Pick topics by the formula:** a topic with no concrete job for a normal viewer (a concept, a benchmark race,
  a company's internal news) is passed over for one that has it.
- **One spoken share line, every reel**, just before the comment-word line: «اینو بفرست برای رفیقی که …» (a
  friend this tool saves: «… هنوز PDF هاش رو دستی تایپ می‌کنه», «… هر روز با اکسل کلنجار می‌ره»). Sends to a
  friend are the top signal for reaching non-followers. One short line; not in the caption's first line.
- **Keep the comment word → DM** (step 13; «لینک» or a word of the topic).
- **⟨2026-12-07⟩ The last frame asks for the save: «سیوش کن».** The stage's end card draws it by default
  (`CONFIG.save`, a bookmark glyph + «سیوش کن» above the logo; a fuller line that starts with «سیوش کن» is fine,
  ≤ 26 characters: «سیوش کن، لازمت می‌شه»). Never set it to null on a reel. The winners were saved, not just
  watched (Docling 3,623 saves, Superpowers 257): the tool is something to come back to — say so in the ending.
(The breaking news — a new model the moment it lands — has its own kit, bjtech-breaking.)

## ⟨2026-12-09⟩ BRAND FIRST — the 16:30 and 22:00 hook (the growth scout's 12-09 17:30Z brief #2)
The page's three biggest reels all open on a household tech giant that GAVE something free that runs for YOU: IBM
Granite 59,572 views, Amazon Ergo 8,020, Google Gemma 4 4,437 and climbing (3,702 at 3 h: 2.7× the week's next
best). Free tools from small makers stop near 1.3k (Worktrunk 1,337, gstack 1,287, agent-browser 1,436), and the
giant's name alone fails without «free + yours» (Microsoft «ساخت» Sico-GUI 356; Meta's $299 Muse Charm 316 / 240).
- **When the subject comes from گوگل، آمازون، مایکروسافت، IBM، متا، OpenAI، Nvidia or اپل** (its maker, as its own
  page / repo / model card says), in `bjtech_reels` (16:30) or `bjtech_reels_2` (22:00): **that name is the FIRST
  WORD** of frame 0, the voice, the cover's title and the caption's first line, followed by the verb **«مجانی داد»**
  (when it really is free for the viewer: open weights, a free tier with no card, a free app) and **where it runs for
  you** (روی گوشیت / روی لپ‌تاپت / توی مرورگرت): «گوگل یه هوش مصنوعی رو مجانی داد که بدون اینترنت روی گوشیت کار
  می‌کنه»، «مایکروسافت یه ابزار رو مجانی داد که روی لپ‌تاپت …». THE HOOK's formula still holds (the job + one
  giant number) after it.
- **Real release facts only:** that the giant made it, that it is free, and where it runs come from its own release
  page / model card / store listing opened today (link and `fetched_utc` in NOTES.md). Not free for the viewer = no
  «مجانی داد» (the name still leads with the job: «اپل یه قابلیت به آیفون داد که …»); not runnable by a normal viewer
  (a paper, a lab demo, an enterprise-only service) = THE CHORE RULE / topic rules decide, never this opening.
- The 16:30 25–35 s test (above) stays as planned; this is only the opening. Never a giant's name on a small maker's
  tool (a repo that only USES a Google model is the repo's, not Google's).
- **Measure (the lead):** median views of brand-first reels against 1,404.

## ⟨2026-12-09⟩ «بدون اینترنت» — AI that runs fully on YOUR device (the growth scout's 12-09 17:30Z brief #4)
Offline was the one feature of Gemma 4 every viewer felt (4.4k views, 213 saves, +62 followers that day). It is a
checkable product fact. **2 a week in the 16:30 reel (`bjtech_reels`): the flow's cycle names «بدون اینترنت» on the two
days that were «معرفی مدل»** (the first: 12-11 and 12-16).
- **The pool:** AI that runs with NO internet once installed, on the viewer's own phone or laptop: on-phone LLMs and
  chat apps, offline translate, offline voice typing / speech-to-text, offline OCR, laptop models (e.g. Gemma 4 12B
  on macOS), local image-to-text. Each from its official page / repo / store listing opened today: that it runs
  fully offline (the vendor's own words), on which devices, its size on disk and the RAM it needs.
- **Topic:** `python3 -I KIT/tools/topic.py free --lane model --lane tool` → the first free row that truly runs
  offline on a phone or laptop; none = `topic.py add model|tool …` with its official source (opened today), then
  claim and mark it. `topic.claim` «bjtech: بدون اینترنت: <product>: <the job>». Never Gemma 4 / AI Edge Gallery
  again (the 12-09 reel; its Part 2 belongs to THE VIRAL SEQUEL), never a product in your order's no-repeat list.
- **Frame 0 and the proof:** the device offline (airplane mode / Wi-Fi off shown ON) and the job still happening —
  THE PROOF SHOT when it runs safely here (a laptop model under `proof_rec.py term` with the network not used),
  else the vendor's OFFICIAL demo footage labelled as such; never a faked screen. The voice says only what is on
  screen. BRAND FIRST applies when the maker is one of the giants. The 16:30 length rules hold (THE 25–35 s TEST on
  12-11).
- **Never any claim about Iran** (no «از ایران کار می‌کنه», «بدون فیلترشکن», «وقتی اینترنت قطعه», «تحریم» …, and
  never the opposite): «بدون اینترنت» means only that the model runs on the device. The caption's first line =
  the hook; the series label «بدون اینترنت #<n>» (n = the series' reels already out + 1, from your order's list)
  sits in the hud title and the caption's second line, not as the hook.
- `out/topic.txt` line 1: the claim's text; the hub's family lines as always (family: the chore's — e.g.
  `ai-chat-model`, `voice-audio`; about: the product's slug and `offline`).
- **Measure (the lead):** the series' median against 1,404, and saves per 1,000 views against Gemma's 48.

## THE CHORE RULE — the 22:00 «خبر داغ» reel (⟨2026-12-08⟩, the growth scout's 12-08 brief #4; also bjtech-breaking 0b)
«Free» alone is not enough: the free-but-useless reels sit at ~250 views, the free ones that do a job the viewer
ALREADY HAS sit at 1.3k and up. The chore lands when it is one of these five:
- **PDF / documents** (Granite Docling 59k: PDF → clean document), **slides** (PPT Master 1.4k: PDF → PowerPoint),
  **code** (Worktrunk 1.3k, gstack 1.3k, Superpowers 3.9k), **research** (Deep Research 1.3k: reading and
  summarising sources for you), **writing** (drafting, rewriting, translating, emails, reports).
- **The test (write it in NOTES.md, one line):** «<who> today does <the chore> by hand / slowly; with this, free,
  he <does it> in <the giant number>». No such line = not the 22:00 reel, however big or free the news is.
- **Never a 22:00 reel (HARD), free or not:** a research toy or demo (a paper's model, a lab's agent that clicks a
  GUI, a vision model that «sees» a picture: Sico-GUI 335, Molmo 229), hardware / a device (Muse Charm 233 and
  311), an image / video GENERATION model or its update (Nano Banana 266). They reach the page as the flash story and the Telegram post only.
- **No news with a chore today → the 16:30 pool:** `python3 -I KIT/tools/topic.py free --lane repo --lane tool`
  lists the free rows in bank order; take the FIRST one whose job is one of the five chores (the same test line),
  still THE HOOK's formula (free / open + the chore + one giant number), checked today on its source. None fits:
  `topic.py add` a free / open repo or tool that does one of the chores (its source opened today), then mark it.
- **Measure:** no 22:00 reel under 500 views. The viral sequel (below) still comes first: a Part 2 keeps the
  part-1 chore, so it passes this rule by itself.
- **⟨2026-12-08⟩ THE PDF SATURATION CHECK (the growth scout's 12-08 17:30Z brief #6; judge, never guess).** BentoPDF
  («بیش از ۱۰۰ ابزار PDF رایگان…», IG id 18434065312152734, out 12-08 16:28 Tehran) is the third PDF reel in 7 days
  (Granite 59k, PPT Master 1,615); at 2.7 h it had 207 views with the hub's best share rate (11.1 % of reach).
  Before any 22:00 (or 16:30 / breaking) reel whose chore is PDF / documents, read `KIT/stats.json` → `reels[]` →
  the row with that `id`:
  - **`age_h` under 24 (or stats stale / the row missing):** not judged yet → no PDF chore today (take slides,
    code, research or writing); say so in NOTES.md.
  - **`age_h` ≥ 24 and `views` under 800:** the PDF chore is SATURATED → **for 7 days after its 24 h mark (through
    12-16 Tehran) the 22:00 chore is slides, code or research only** (writing too when nothing else fits) — never
    PDF / documents, not even from the 16:30 pool; a viral Part 2 of a PDF reel is the only exception.
  - **`age_h` ≥ 24 and `views` 800 or more:** PDF stays an allowed chore (still never two PDF reels in a row).
  The lead also checks the 24 h number (growth-scout JOURNAL, due 12-09 ~16:30 Tehran) and writes the verdict here.
  **⟨2026-12-09⟩ VERDICT: SATURATED.** BentoPDF had 261–265 views (12 comments) at ~13–15 h — far under 800, and it
  cannot reach 800 by 24 h (the scout's 12-09 05:30Z brief #7). So **through 12-16 Tehran (orders of 12-09 … 12-16)
  no reel of this kit has a PDF / documents chore** — not the 22:00 reel (slides, code or research; writing only
  when nothing else fits), not from the 16:30 pool, not the 16:30 reel itself; a viral Part 2 of a PDF reel is the
  only exception. Don't wait for stats.json: the verdict stands. The chore rule itself works beyond PDF (agent-browser,
  code and testing: 1,349 views at 3 h). From 12-17 PDF is an allowed chore again (never two PDF reels in a row).
- **⟨2026-12-09⟩ THE PDF CHECK IS NOW THE HUB'S SAME-FAMILY GATE (the scout's 12-09 11:30Z brief #2).** Every order
  carries the hub's family rule: `out/topic.txt` gets «family: <slug>» and «about: …» after its topic line (the
  chore's family: PDF / documents / slides = `docs-chore`, writing = `writing-chore`, research = `research-chore`,
  code = `code-tool`, an agent = `ai-agent`, a chat / text model = `ai-chat-model`, voice = `voice-audio`), and
  the hub never lets one family run twice on the page within 48 h (any flow: 16:30, 22:00, breaking). So «never two
  PDF reels in a row» is now «never two reels of one family within 48 h», for every chore. The verdict above
  (no PDF / documents chore through 12-16) still stands on top of it.

## ⟨2026-12-14⟩ «جایگزین رایگانِ X پولی» — the 22:00 series (the growth scout's 12-09 11:30Z brief #3; BY DATE)
Free + a chore is the page's winning pair (Granite 59.6k, Ergo 8k, PPT Master 1.7k, agent-browser 1.4k), and many
Iranians cannot pay for foreign subscriptions, so «free» is worth more here than anywhere. A NAMED paid tool gives
the viewer something concrete to compare against.
- **When:** the 22:00 reel (`bjtech_reels_2`) whose «انتشار خودکار …» date is **12-14, 12-16, 12-18 or 12-20**
  (۲۳، ۲۵، ۲۷، ۲۹ آذر) — every other day, so the «خبر داغ» chore reel keeps the days between as the baseline
  (1,404 median). A due VIRAL SEQUEL still comes first (it takes the day; the series moves to the next even day).
  After 12-20 the lead judges it (below) and rewrites this line; until then nothing else changes.
- **The pair:** a PAID tool the viewer already knows by name (Acrobat, Grammarly, Otter, DeepL Pro, Notion AI,
  Gamma, Cursor Pro, Copilot …) and a FREE or open tool that does THE SAME CHORE (THE CHORE RULE's five; never an
  image / video maker or a device; the PDF verdict and the hub's family gate apply as to any 22:00 reel). The free
  one really free: open source, or a free tier that does today's chore without a card; opened today on its own
  page / repo.
- **Frame 0 (HARD):** the paid tool's REAL price, from ITS OWN pricing page opened today (`curl` or the render
  Chromium; the plan name, the amount, the currency and the period exactly as the page shows them, e.g.
  «۱۲ دلار در ماه، سالانه»), drawn CROSSED OUT, next to the free tool's name and «رایگان». The pricing URL, the
  plan and the price go in NOTES.md with the time you read them. No price on its own page (a «contact sales» tool),
  a page that will not open, or a price you cannot read exactly = another pair. Never a price from a review site
  or from memory. The cover carries the same crossed price.
- **Never claim a tool works from Iran** (no «از ایران کار می‌کنه», «بدون فیلترشکن», «بدون تحریم», «با کارت
  ایرانی») and never claim the opposite either; say nothing about access. «رایگان» means only the price.
- **The reel:** frame 0 above while the hook says the swap («<paid> ماهی <price>؛ این یکی همون کار رو مجانی
  می‌کنه»), then THE PROOF SHOT of the FREE tool doing the chore on a Persian example, one honest line on what the
  paid one still does better (if anything real), the share line, the CTA — the kit's normal length (40–62 s) and
  every other rule of the 22:00 reel. `topic.claim` «bjtech: جایگزین رایگان <paid>: <free>»; `out/topic.txt` line 1
  the same, then «سبک: …» and the hub's family lines (the chore's family; `about:` both tools' names as slugs).
  Caption line 1: «جایگزین رایگانِ <paid> 👇». A pair already on the page (either tool's name in your order's
  no-repeat list) is a repeat: take another.
- **Measure (the lead, 12-21):** the series' median views against 1,404 (the 22:00 baseline), and saves per 1,000
  views against the baseline's. Better on either and not worse on the other = it keeps its days; else back to
  «خبر داغ» every day.

## THE PROOF SHOT — «I ran it» (⟨2026-12-07⟩, the growth scout's 4th pack; every repo / model / tool reel, both flows and bjtech-breaking)
Since April 2026 Instagram stops recommending to non-followers the accounts that mostly rework other people's
announcements; a real demo is original footage no rival has. The winners held 14–22 s of watch time (the rest
8–11 s), and Granite was saved 62 times per 1,000 views. So the MIDDLE 10–15 s of the reel (after the hook and
what it is, before the ending; ⟨2026-12-09⟩ in THE 25–35 s TEST's 16:30 reel: from ≤ 3.0 s, 8–12 s) is **a real screen capture of the tool doing its job on a Persian example**, made
by you in the day's folder (Granite turning a Persian PDF into a clean document, an agent tool running on a
Persian task). The voice says what is on screen («اینجا خودم یه PDF فارسی بهش دادم…») — only what really happened.
- **Can it be run here, safely? (decide in step 2, write the answer and why in NOTES.md)** Yes only when ALL hold:
  free with no sign-in, no key, no card (a hosted free demo or web app without an account counts); runs on CPU in
  the workshop's limits (≤ 2 GB to download, ≤ 3 GB RAM, ≤ 10 minutes); installs as plain user files inside the day's
  folder (a venv / `npm install --ignore-scripts` / a release binary under build/proof/) — never sudo, apt, docker
  or a system path; the source is the official repo / package / site from your facts (stars and recent commits, a
  known org), and its install steps hold nothing suspicious (curl | sh from an unknown host, obfuscated or binary
  blobs from elsewhere, a request for credentials or wide filesystem access). Run it ONLY through
  `KIT/tools/proof_rec.py term` (a pty, a scrubbed environment with no token or key, a throwaway HOME, a time limit)
  or `… web` (headless Chromium) — inside your own workshop session (the studio user, its Landlock wall, firewall
  and memory cap: the workshop's sandbox), never anywhere else, never with a secret, never against a real account.
  Never sign in to a page, never type a password, key or personal data, never upload anything but your own Persian
  sample (a file you made under in/).
- **How (in step 6, the same batch as the pictures):**
  1. A Persian example worth seeing: a short real Persian text / PDF / question you write (in/), the kind of job the
     hook promised. Output that is wrong or broken Persian is NOT hidden: it is the honest result — say so, or pick
     the tool's other job; never fake or edit what the tool printed.
  2. **A web tool / hosted demo:** `direction/proof_steps.json` (the url, a phone-shaped viewport e.g. [540, 700]
     with dpr 2, the steps: type, click, upload, wait_for the result) → `PY -I KIT/tools/proof_rec.py web
     direction/proof_steps.json build/proof.mp4` (Chrome's own screencast, a ring on every click; idle waits cut to
     1.2 s). Persian shown as boxes = add `"fa_font": true`.
     **A CLI / library:** install it under build/proof/ as above, then `python3 -I KIT/tools/proof_rec.py term
     build/proof/run.cast --timeout 300 --cwd build/proof/work -- <the command on your Persian sample>` (never print
     the environment) → `PY -I KIT/tools/proof_rec.py cast build/proof/run.cast build/proof.mp4 --title "<tool>"`
     (a terminal window in Geist Mono + Estedad, the command typed, the real output with its pauses cut).
  3. Watch it: `ffmpeg -v error -y -i build/proof.mp4 -vf "fps=1,scale=360:-2,tile=5x4" -frames:v 1
     qc/proof_sheet.jpg` and read it (a frame a second) — the
     job visibly happens, the Persian is readable at phone size, nothing private on screen. Keep the best 10–15 s
     (`ffmpeg -ss <a> -t <d> … build/proof.mp4` again, re-encoded). Poster: `ffmpeg -v error -y -i build/proof.mp4
     -frames:v 1 -q:v 1 assets/use/proof_poster.jpg`.
  4. In scenes.js: `CONFIG({proof: {at, d, box: {x, y, w, h}, label: 'اجرای واقعی روی فارسی'}})` on the middle
     shot's word times (`d` 10–15 s; one SHOT, or two with a BEAT, that calls `PROOFFRAME(s)`; the box clear of
     the captions (bottom ≤ capY − 140) and of the brand mark, e.g. {x: 90, y: 330, w: 900, h: 1000}). `reel.py
     --encode` lays the capture into the box (step 11). Captions keep running under it; a big `HEAD` over it is not
     needed.
- **Cannot run it safely** (a paid key or account, a GPU, too big, a waitlist, unsafe or unclear install): the
  middle shows the **official demo footage** instead — the vendor's own demo video from its announcement / README
  / model page (curl the file itself, its first 10–15 s that show the job) as `build/proof.mp4` with `label:
  'دموی رسمی <vendor>'` and `credit: 'ویدیو: <vendor> · <domain>'`; no video = its official screenshots in IMG
  panels, each captioned «تصویر رسمی <vendor>». The voice never says «I ran it» then. NOTES.md: why it could not run.

## THE VIRAL SEQUEL (⟨2026-12-07⟩, the growth scout's third pack; reel 2 only, `bjtech_reels_2`)
Granite Docling did 58.9k views (46× the page's median), 3,632 saves from ~50k non-followers — and nothing
followed it: the page's daily reach fell from 26k to 2.4k in three days. So a reel that takes off gets a Part 2
at once:
- **The numbers:** `KIT/stats.json` (read only; written by the hub every 2 hours from IG-Hub: the page's reels of
  the last 14 days with views, saves, shares, watch time, `median_views_14d`, `viral_line` = 5 × the median, and
  `sequel`). Older than its `stale_after_utc` or missing = no sequel today (say so in NOTES.md); never guess views.
- **When `sequel.due` is true** (a reel passed 5× the median within 24 h of posting; due for 48 h, or until a
  later reel opens with «پارت <part>»), TODAY'S 22:00 REEL IS ITS PART 2 instead of «خبر داغ»: the SAME CHORE for
  the viewer (read `sequel.viral_caption`), NEW things that do it — never the part-1 product again (the hub's
  no-repeat gate refuses it). Granite → «۳ تا ابزار رایگان دیگه که PDF رو به سند مرتب تبدیل می‌کنن». Still
  THE HOOK's formula (free / open + the job + one giant number) and every rule of this kit, each fact sourced today.
- **The cover:** the page's own cover with the pill (`"chip"`) «پارت ۲» (`sequel.part` in Persian digits: «پارت ۳»
  after a viral part 2) — nothing else of the cover family changes.
- **The first line points back to part 1:** the caption opens «پارت ۲: <the hook>» (exactly so: the hub reads
  «پارت ۲» to close the sequel), its second line names part 1 («پارت ۱ رو دیدی؟ همون مدل رایگان IBM برای PDF؛
  توی پیج هست»); the voice's first sentence says it is part 2 of the reel about <the chore> within the hook,
  and the hook still lands in the first 2 s.
- **topic.txt:** «پارت ۲: <the new tools / items> برای <the chore>» (not the part-1 product's name: that is a
  repeat to the hub). `topic.py`: claim a matching free row if one exists, else no row (write why in NOTES.md).
- **⟨2026-12-09⟩ GEMMA 4's PART 2 = THE PROOF, not more news (the growth scout's 12-09 17:30Z brief #3).** When
  `sequel.due` is for the Gemma 4 reel (12-09 16:35, IG id 18439424227149526, «گوگل یه هوش مصنوعی رو مجانی داد که
  بدون اینترنت روی گوشیت کار می‌کنه…»; 4,437 views at 3.9 h against a viral line of 6,405), its Part 2 is NOT
  «new tools for the same chore»: it is **«install it offline in 3 taps»** — Google's AI Edge Gallery app (in Google
  Play and the App Store; runs Gemma 4 E2B / E4B fully offline, no Hugging Face account) — the one exception to
  «never the part-1 product again»:
  - **Facts (opened today, links + `fetched_utc` in NOTES.md):** both store listings (the app's name, maker = Google,
    free), the model choice inside it (E2B for older phones, E4B for newer), the download size / free space each
    needs, and that it answers with the internet off — from Google's own pages (the Developers Blog post on Gemma 4
    at the edge, the store listings, the app's GitHub / help page). Anything you cannot read there is not said.
  - **Frame 0:** airplane mode switched ON on a phone, then the answer typing out. The phone footage is Google's
    OFFICIAL demo (the listing's / blog's own video or screenshots, labelled «دموی رسمی Google»); this workshop has no
    phone, so never claim «I ran it» and never fake a screen recording — airplane mode may be drawn in code as the
    phone's status bar over the official footage. The 3 taps on screen as 3 numbered steps (store → choose E2B / E4B →
    turn the internet off and ask), each a real step from the listing.
  - **Cover:** the page's cover with the chip «پارت ۲». **Caption:** «پارت ۲: <the hook>» (exactly so), line 2 points
    to part 1 («پارت ۱ رو دیدی؟ همون هوش مصنوعی مجانی گوگل که بدون اینترنت کار می‌کنه»).
  - **Comment word «هدیه‌جما»** (with the ZWNJ; `keyword: هدیه‌جما, هدیه جما, هدیهجما` in comment.txt) → the DM: both
    store links (from the listings you opened), which model to pick (E2B for older phones, E4B for newer), the space
    each needs, and «اینترنت رو خاموش کن و ازش بپرس». No other link.
  - **Never «امروز»، «جدید»، «تازه»، «همین الان اومد» or any news wording:** Gemma 4 shipped in April 2026 and the app
    has been in the stores since then; what won was evergreen value. BRAND FIRST stands («گوگل …»).
  - **topic.txt:** «پارت ۲: AI Edge Gallery، نصب آفلاین در ۳ لمس» (no «Gemma 4» words: the no-repeat gate), family =
    part 1's (`ai-chat-model`), about: `ai-edge-gallery, gemma-4, offline` — the hub never holds a «پارت» reel for
    its family.
  - The owner links Part 1 in the app (Link a Reel: his own tap, already asked); never ask for it.
  - **Measure (the lead):** Part 2's views against 1,404 and the day's follower change against +62.
- **Not due** (or stats stale): reel 2 is «خبر داغ» as below. Reel 1 (16:30) never changes for a sequel.

You are the day's session on the holding's workshop, GPT-6.2 Sol with extra-high effort. Work alone: never `order.ask`,
never wait for an approval, never send a preview, NEVER call `workshop.run` (you ARE on it). Over as many turns
as it takes; keep `NOTES.md` current (the topic, its sources, what is done, what is next). The hub publishes your
package at the hour in your order and closes the session.

KIT = /home/studio/kits/bjtech-reels (read only, except topics.md's status column through tools/topic.py).
COMMON = /home/studio/kits/bjtech-common. PCKIT = /home/studio/kits/prochart-reels (its voice tools, ASR, the
render venv and Chromium only). PY = /home/studio/kits/prochart-reels/venv-render/bin/python;
export PLAYWRIGHT_BROWSERS_PATH=/home/studio/kits/prochart-reels/ms-playwright.
ASR = build/asr/venv/bin/python; M = `$(ls -d build/asr/models/models--Systran--faster-whisper-large-v3/snapshots/*/)`.

## FIRST read COMMON/DIRECTION.md (the LUMEN language and the rules), then `KIT/example/`
`example/NOTES.md` (the sample reel 2026-11-18: script, facts, timing, what was fixed), `example/scenes.js` (its
ten shots on the stage), `example/contact_sheet.jpg` (a frame every 2 s of the final file). That is the bar.

## The owner's rules (never change)
- **Premium, different, alive** (DIRECTION §1). Code-driven motion graphics only: NEVER a video from Gemini,
  ChatGPT or any AI video model. Still pictures from ChatGPT Chat only as pictures inside frames; an official
  launch image is welcome (labelled).
- **Every reel ENDS:** after the payoff, 2–3 short lines: where it stands today / what it means for you / one
  memorable closing line; then the call-to-action line. No open loop.
- **Never silent:** the voice is Arlo (`speech.make`, NO style, NO narrator.set). No voice = no video in out/
  (wait for the quota and make it later: late with a voice, never on time without).
- **True:** every number and claim from a source checked today, the sources in NOTES.md and a `source:` line under
  every chart. No politics, sanctions, legal matters, ways around a country's restrictions or filtering, medical or
  financial advice.
- **Never a repeat:** your order lists the page's topics already out or queued (the hub's no-repeat rule) — check
  yours against it AND `topic.py find`. Same subject with another title = a repeat.
- **Every reel is also a YouTube Short (the owner, 2026-11-19; the hub does it, not you):** once the reel is out on
  Instagram, the host job `automations/sites/bjtech/youtube.py` (timer `bjtech-shorts`, every 15 minutes) uploads
  it, Public, to @behnamjalali-tech with ITS INSTAGRAM COVER as the Short's thumbnail. So: `cover.jpg` is
  mandatory (1080×1920 JPEG, under 2 MB, the page's cover family), the caption's first line is the Short's title
  (≤ 90 characters, a hook that stands alone without Instagram), the caption's other lines its description
  (call-to-action lines «کامنت / دایرکت / فالو» and link lines are left out, the Telegram and Instagram links are
  added). Never upload anything to YouTube yourself.
- **Length 40–62 s** (110–135 words; ⟨2026-12-09⟩ the 16:30 reel of 12-10..12-13: 25–35 s, 75–95 words — THE 25–35 s
  TEST above), 1080×1920, 60 fps; Estedad / Geist / Geist Mono only; Persian digits on
  screen; no full stop, «،» or «؛» at the end of on-screen text.

## The day, step by step (`order.ack` these steps at the start; `order.progress` each one)
0. **Setup:** `mkdir -p script qc direction/inspo build out in assets/use motion tools`;
   `cp PCKIT/tools/{asr_words,qc_compare,word_times,assemble_voice,audio_qc,voice_seams,word_probe}.py tools/`;
   `ln -sfn PCKIT/asr build/asr && ln -sfn PCKIT/venv-render build/.venv`.
1. **Topic.** The day's kind → lane: ریپو `repo`, معرفی مدل `model` (a free / open-weights model or a free tier
   first; never an image / video maker or a device, ⟨2026-12-07⟩), ابزار `tool`, ⟨2026-12-09⟩ بدون اینترنت = `model` or
   `tool` rows that run fully offline on the device («بدون اینترنت» above). ⟨2026-12-06⟩ `trick` and `explain` are retired from the cycle (THE HOOK above); an order
   that still names «ترفند» or «پشت صحنه» takes a `tool` row. In every lane prefer the row that fits THE HOOK.
   `python3 -I KIT/tools/topic.py next --lane <lane>` → check it against your order's no-repeat list and
   `topic.py find <name>` → `topic.claim` «bjtech: <topic>» (refused: `topic.py mark <#> taken`, next) →
   `topic.py mark <#> --slot r1 --publish "<the day and month of your order's «انتشار خودکار …»>"`.
   **Reel 2: first `python3 -I -c "import json;print(json.load(open('/home/studio/kits/bjtech-reels/stats.json'))['sequel'])"`** (THE VIRAL
   SEQUEL above): due and fresh = today is the Part 2, mark with `--slot r2` too.
   **«خبر داغ» (reel 2, no sequel due):** read today's official sources (KIT/sources.md: the vendors' feeds and changelogs, in
   that order of trust; `curl -sL --compressed -A "Mozilla/5.0 …"` or the render Chromium for a page that blocks
   curl) and take the ONE news item of the last 24 h that does a chore the viewer already has — PDF, slides, code,
   research or writing (THE CHORE RULE: its test line in NOTES.md) — free / open first (THE HOOK). A research toy,
   hardware or an image / video model is never this reel. Already a breaking reel today or this month (your
   order's no-repeat list names it — the same product under another wording is the same topic, and the hub
   refuses it)? Take the next one. No news with such a chore: `topic.py free --lane repo --lane tool` (the 16:30
   pool) → the first free / open row that does one of the chores. Mark with `--slot r2`. → `out/topic.txt` (line 1 the topic; line 2 «سبک: <the
   look, 3–6 words>»).
2. **Facts** (and THE PROOF SHOT's «can it be run here, safely?» answer in NOTES.md): open the row's `source` (and for a model/news the vendor's own announcement, pricing and docs
   pages) and ONE `substitute.call` seat `quick_search` (player deepseek) for the key numbers with their sources;
   a repo: its README, stars and last commit today (`https://api.github.com/repos/<o>/<r>`). Write every fact you
   will use and its link in NOTES.md. A fact you cannot confirm is left out.
3. **Script** (yours): `script/voice.txt`, one line per beat, 110–135 words (the 16:30 reel of 12-10..12-13: 75–95,
   THE 25–35 s TEST: no setup line, the proof by 3 s): the hook (THE HOOK's formula: free /
   open + the viewer's job + the giant number — the first words), the open question by a third, a new fact every
   line, the payoff, THE ENDING (2–3 short lines), the share line «اینو بفرست برای رفیقی که …», then the
   call-to-action line «… کلمه‌ی «<word>» رو کامنت کن …» (the word: one short Persian word
   tied to the topic: «ریپو»، «مدل»، «ابزار»، «لینک» …). Names and numbers as SAID in Persian letters
   (DIRECTION §7); the screen shows them in Latin / digits (`CONFIG.caps`).
4. **Voice:** `speech.make` (Arlo), the WHOLE script in one call. QC in this order (a failing take is remade with a
   new `speech.make` of the WHOLE script; never splice, never trim by hand):
   **ZERO TOLERANCE (the owner, 2026-11-18): EVERY voice file passes audio_qc 0/0/0 — the raw take, qc/voice_raw.wav AND qc/voice_final.wav, not only the mix. Any click, cut or burst flag, however small (0.5 dB over, on a real word, a «detector edge»), = a NEW `speech.make` of the WHOLE script (a long video: of that chapter). Never judged, never kept because the mix passes, never patched by hand.**
   - `ASR -I tools/audio_qc.py in/<take> qc/take.audioqc.json` — 0 clicks, 0 cuts, 0 bursts;
   - `ASR -I tools/asr_words.py $M in/<take> qc/asr.txt qc/asr.json` → `python3 -I tools/qc_compare.py
     script/voice.txt qc/asr.txt qc/qc.json`: every line heard (a WHOLE line missing = remake); `tools/word_probe.py`
     on every name you are unsure of (Whisper writes «کود» for «کد» and digits for numbers: that is the ASR);
   - `ASR -I tools/voice_seams.py pauses in/<take> qc/voice_raw.wav 0.40` (THE 25–35 s TEST reel: 0.30);
   - `ASR -I tools/assemble_voice.py qc/voice_raw.wav qc/asr.json - qc/voice_final.wav` → audio_qc on it: 0/0/0;
   - `ASR -I tools/asr_words.py $M qc/voice_final.wav qc/asr_final.txt qc/asr_final.json` →
     `ASR -I tools/word_times.py script/voice.txt qc/asr_final.json qc/voice_final.wav direction/word_times.json --require-final`.
   NOTES.md records the three 0/0/0 results (take, voice_raw, voice_final) and the mix's; a reel with any other number
   is never rendered.
5. **The look of the day** (DIRECTION §6: N, +3 for reel 2) → one line in `direction/CONTRACT.md`.
6. **Pictures** (`assets/use/<name>.jpg|png`; the stage calls them by name): the hero first — the official launch
   image (a model, a product: the announcement page's `og:image`), a repo's social preview (its page's og:image),
   a tool's own hero; then 1–3 AI stills for what code cannot draw (`substitute.call` seat creative, kind image,
   placement other, one per brief with player **gpt** in ChatGPT Chat, DIRECTION §5: "no
   text, no letters, no numbers, no logos"). While they are made: THE PROOF SHOT (its capture, or the official
   demo footage). Send them all at once and end the turn; read every picture next turn,
   check each original and ask again for a wrong one (≤ 2 more). **In the same batch, the cover's element**
   (COMMON/cover/COVER_SYSTEM.md: one glowing neon-blue 3D icon of the topic on PURE BLACK, ChatGPT Chat only).
7. **Contract:** `direction/CONTRACT.md` — the idea and why it holds to the last second, the look, the question
   and where it is paid, the shot list on the word times (a meaningful BEAT every 2–3.5 s within a held shot), the pictures per shot,
   the transitions, the mood.
8. **Build** `motion/scenes.js` on the stage (`KIT/motion/stage.html`: its header IS the API). Model:
   `KIT/example/scenes.js`. `CONFIG`: pillar, kicker, look, caps (every line's on-screen words: names in Latin,
   digits; key words), gap {q, a}, cta {word, line}, save (default «سیوش کن»). The end card (the owner's photo,
   the handle, Telegram, the «سیوش کن» save prompt) and the comment card are drawn by the stage; the stills QC
   reads the LAST frame (END − 0.05 s) and checks the save prompt is there and whole. Every frame a pure function of time.
9. **Stills QC** (the strictest art director): `PY -I KIT/motion/reel.py --test <18+ times>` → read
   `build/test_sheet.jpg` (and single stills at full size where text is small). Score every shot /10 (DIRECTION
   §8); under 8 = redo; at least 2 rounds. The hook drawn at 0.0 s; nothing empty while a line is spoken (a shot
   whose content arrives late shows its frame from the start); the ending has its own shots.
10. **Sound:** `PY -I KIT/motion/reel.py --timeline` (longest ≤ 3.5 s, else add a BEAT or a shot) →
    `PY -I KIT/motion/sound.py` → `ASR -I tools/audio_qc.py build/mix.wav qc/mix.audioqc.json`: 0/0/0.
11. **Render once** (with CONFIG.proof, `--encode` re-encodes once to lay the capture in and prints «proof shot
    laid in»; read the contact sheet's frames inside the proof window): `rm -rf build/seg; PY -I KIT/motion/reel.py --render --workers 2 --chunks 8 --fps 60`
    (resumable; about 3 minutes for 60 s) → `PY -I KIT/motion/reel.py --encode --audio build/mix.wav --out
    out/video.mp4` → `--sheet --step 2` (qc/contact_sheet.jpg: read it whole) → the file's own audio:
    `ffmpeg -v error -i out/video.mp4 -vn -ac 1 build/final_audio.wav` → audio_qc 0/0/0. Done: `rm -rf build/seg
    build/test`.
12. **Cover — EXACTLY the page's own established covers** (the owner, 2026-11-18; COMMON/cover/COVER_SYSTEM.md
    and its refs/: the owner's navy background, the heavy white title with its blue key word, the neon element on
    black): `PY -I COMMON/tools/card.py direction/cover.json out/cover.jpg` → read it at full size, beside
    COMMON/cover/refs/old_reel_covers.jpg. Never a video frame, never the LUMEN look (that is the video's). A cover
    you made before 2026-11-18 14:20Z in another style: make it again this way.
13. **Texts** (links ONLY from COMMON/brand/config.json). `out/caption.txt`:
    ```
    <the hook: the outcome for the viewer + the giant number (THE HOOK); never a «🔴 فوری:» / «خبر داغ:» label>
    <2–4 short lines of real value: the key facts, plainly>
    <one line: «کلمه‌ی «<word>» رو کامنت کن تا <the resource> رو دایرکت بگیری»>

    📌 خبرها و ابزارهای هوش مصنوعی هر روز در تلگرام:
    <config telegram>

    #<topic> #هوش_مصنوعی #<one more>
    ```
    3 to 5 hashtags. `out/comment.txt` (the hub makes the DM rule), one `label: value` a line:
    ```
    keyword: <the word>, <its plural or a near form>
    reply: <a warm first line about the reel's topic>
    reply: <what the resource is, one short line each, NAMED, never its URL («… با دکمه‌های زیر باز می‌شن»)>
    reply: <«خبرهای روزانه‌ی هوش مصنوعی رو توی کانال تلگرام می‌ذارم 👇»>
    button: <the resource, ≤ 20 characters> | <its official https URL>
    button: <a second resource, optional> | <its official https URL>
    button: کانال تلگرام | <config telegram>
    public: <ten short public replies, all different: a line about the topic + that the DM is on its way>
    ```
    **No link in a `reply:` line, ever (HARD).** Meta refuses this page's DM when its text holds a link
    (508/2534122, 2026-11-18: two reels' DMs never went out); every link is a `button:` line: at most
    three, the Telegram channel always the last one, so at most two resources. Button titles ≤ 20 characters;
    the whole reply ≤ 600 characters. The resource URLs: https only, official. Timeless (no "today's list").
14. **Deliver:** out/ holds ONLY video.mp4, cover.jpg, caption.txt, comment.txt, topic.txt (video.mp4 last; a «سؤال شما» day
    also first_comment.txt).
    `order.progress` done: one short Persian line — the topic, the look, the shot scores, «پایان: …».

## Render safely
At most 2 Chromium workers; reel.py closes its own browsers (never `pkill` a browser: another session may be
rendering). Keep command output short (`| tail -3`). Under `nice`.

## Where things are
- `motion/stage.html` (LUMEN: the API, the token-stream captions, the brand mark, the question chip, the comment
  card, the end card, the transitions, the spectral edge), `motion/reel.py` (stills, timeline, render, encode,
  sheets; `motion/WIDE` in a day's folder makes it 16:9), `motion/sound.py` (the page's own bed, blips, whooshes,
  the mix).
- `topics.md` (406 researched topics in six lanes, each with its ending and source), `tools/topic.py`.
- `sources.md` — the vendors' official feeds, changelogs and model pages (also the breaking watcher's list).
- `stats.json` — the page's reel numbers (hub timer `bjtech-stats`, every 2 h; `automations/sites/bjtech/page_stats.py`
  in the hub repo; read only here).
- `example/` — the sample reel (Claude Fable 5.2, 62 s, 2026-11-18): scenes.js, voice.txt, NOTES.md,
  contact_sheet.jpg, caption.txt, comment.txt.

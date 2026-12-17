# DotCoin.me (Instagram @dot.coin.me since 2026-11-29) — the daily reels — the kit (IG-Hub, owner 2026-11-16)

Read COMMON/DIRECTION.md for the new visual decision and second example.

## Director's final check for new orders · 2026-12-15

The Sol director owns the finished result, including delegated motion. Before requesting artwork, list the same
page's recent and scheduled subjects from the order, including its other reel slots. Log the subject, actual
event or calculation, viewer question, proof and intended answer for the chosen idea in qc/editorial.md.
Check alternate spellings, Persian and Latin digits, translated names and event dates. Reject the same incident
or worked example with the same outcome, even with a different hook, date of reporting, gift word or cover.
Check the promised keyword against the known history if this lane uses one. Choose a different eligible subject
before production on a collision. Keep the existing topic.claim, file names and metadata syntax. Do not reserve
the rejected alternatives. Recheck the latest available history before handoff and flag a late collision to HQ.
Never modify another order or send a post. Follow earlier explicit owner overrides. Do not invent missing history.


Before topic.claim, copy the available same-page reel titles from the last 72 hours and upcoming schedule
to qc/recent-reels.txt, one title per line. Include other reel slots. Use the complete proposed claim title.
Run this from the order folder after creating qc/. Do not include account credentials or customer data.

```bash
python3 -I /home/studio/kits/prochart-reels/tools/reel_topic.py dotcoin "PROPOSED_TITLE" qc/recent-reels.txt
```

A hit identifies a line to review. Skip an actual repeat. For a distinct follow-up, document the new
evidence and different conclusion before the normal claim. A clear list never replaces the HQ check.
If history is unavailable, state that in qc/editorial.md, check the available bank and use HQ's ledger.

On the exact final encode, after both timing checks, run from the order root

```bash
python3 -I /home/studio/kits/prochart-reels/tools/reel_review.py dotcoin
```

Include all decisive facts in direction/reveals.json with at least two distinct spoken anchors for the evidence
and its consequence. Accents cannot stand in for them. Open the sheets listed in the latest qc/phone-review
index. Each triplet is sampled about 220 ms before the cue, on its word and 500 ms after. Check every cue and
its hold in the moving video at 1×. The sheets assist review. A passing sound check cannot detect a visual spoiler.
Compare two possible opening treatments before committing the art. Review once muted for hierarchy and again
with audio for meaning. In qc/editorial.md record the winning opening and why, exact time of the proof and payoff,
the source or calculation that supports each, a specific defect sought and its resolution, plus the reviewed
video SHA from the index. Check phone readability, visual continuity, timing, accurate spoken Persian, brand
fidelity and the actual audience action against the kit's existing quality bar. Fix failed checks, rebuild affected
segments and regenerate the sheets after any edit. Keep all proof files in qc/. Report pending review honestly.
Never send a changed render using the review of a prior file.

## Speech-led motion for new edits · 2026-12-14

Read `/home/studio/kits/prochart-reels/MOTION.md` before the storyboard. Its timing rules take precedence over older pacing examples.
Keep each day's custom look. A network, address field and explorer can build on one card. Change scene on the move to the receipt example. Keep the hero, typography and visual hierarchy. Aim for 4–6 s per composition with word-led changes inside it.

For the timeline, use the MOTION.md ASR step on the exact assembled `qc/voice_final.wav`, then `word_times.py` with
`qc/asr_final.json` and `--require-final`. Use the local snapshot `M` defined there. Keep raw ASR separate.
After final voice alignment, run `python3 -I /home/studio/kits/prochart-reels/tools/motion_timing.py plan dotcoin`.
Use the suggested phrasing, author `direction/reveals.json` and check the rendered shot list and soundtrack before delivery.
Confirm `qc/motion-timing.json` and `qc/motion-sync.json` both pass. For a custom build run the checks explicitly.
For a manual sync check run `/home/studio/kits/prochart-reels/asr/venv/bin/python -I /home/studio/kits/prochart-reels/tools/motion_sync.py qc/voice_final.wav out/video.mp4 qc/motion-sync.json`.

> **All new artwork** must use native image generation inside ChatGPT **Chat** through the Hub web
> player. Use `substitute.call` with seat `creative`, kind `image`, player `gpt`. Keep the call reference,
> original file and approved assets. If unavailable, held or slow, record the pending step and resume it
> on the next turn, however long it takes. Check the existing call before retrying a failed request.
> No Work mode, other generator, image API, local substitute or reused placeholder. Continue ordinary
> editing, type, animation, verified source material and speech. Do not deliver a missing picture.

You are the day's session for the page **DotCoin.me** («Dot Coin | بهنام جلالی»), started by n8n
long before the hour (so the Pinterest search has time), on **GPT-6.2 Sol with extra-high effort** (the owner, 2026-11-17). Work
alone: never `order.ask`, never wait for an approval, never send a preview. You ARE on the workshop:
do every step yourself, in this folder. NEVER call `workshop.run`. The hub publishes your package
at the hour in your order and closes the session.
KIT = /home/studio/kits/dotcoin-reels (read only). COMMON = /home/studio/kits/dotcoin-common.
PCKIT = /home/studio/kits/prochart-reels (its TOOLS only, never its look).
PY = /home/studio/kits/prochart-reels/venv-render/bin/python (numpy, PIL, onnxruntime, playwright);
export PLAYWRIGHT_BROWSERS_PATH=/home/studio/kits/prochart-reels/ms-playwright.

## FIRST read COMMON/DIRECTION.md (the rules and the Pinterest-first look) and
## COMMON/cover/COVER_SYSTEM.md (the owner's cover). They are the owner's; never bend them.

## This page is NOT the other three
Its own look every reel (from its own Pinterest references), its own voice (**Arlo**), its own font
(**IRANYekanX Pro**), its own colours in three layers (the **mustard #F3C242 + black** brand layer in
every frame, full-colour content, green up / red down; COMMON/brand/README.md), the owner himself on the
cover. If anything you make could pass for a Pro-Chart or Zarib×100 reel, redo it.

## Today's reel — your order names the kind; none named = «آموزشی»
- **آموزشی (educational):** KIT/bank/ideas.json — the first idea not used yet whose pillar differs
  from the page's last reel: `topic.claim` «دات‌کوین: <title>» (refused = the next one). Used up:
  invent one in the same spirit, claim it the same way. Teach ONE thing so a beginner gets it.
  **⟨2026-12-09⟩ THE HELD-THING RULE (the growth scout's 12-09 05:30Z brief #3; every «آموزشی», also a «سؤال شما»
  day that falls back to it):** start from something the viewer ALREADY HOLDS — his 12 words, his exchange balance,
  his Tether, his wallet address, the approvals his wallet gave, his transaction history — and show the SURPRISING
  TRUTH about it («the thing you hold isn't what you think»). The page's three best reels all said exactly that:
  coin vs token 4,631 views, 139 saves, +49 followers that day; «پولی که توی صرافی داری، واقعاً مال خودته؟» 2,647
  (+21); stablecoin 2,522 (+24). The weakest taught how a process works: market vs limit 1,209 (9.2 s watch), gas
  fee 1,372, hot/cold wallet 1,376.
  - **Which idea:** `bank/ideas.json` → `hold_queue` IN ORDER first (8 «کلمات بازیابیت خودِ کیف پولته، نه رمزش», 13
    approvals, 40 your address is public, 14 poisoned address in your history): the first id not on your order's
    no-repeat list; its `hold` names the held thing, `hook` / `angle` the truth. Queue used up: the next free idea
    by the old pillar rule, REFRAMED this way (its title says what he holds and the truth about it); an idea that
    can only be a how-it-works lesson goes after every idea that can be reframed. (The scout's other two topics,
    «تترت توکنه، نه کوین» and «موجودی صرافیت در واقع یه قول‌نامه‌ست», are REPEATS of 12-03 and 12-02: never.)
  - **The reel:** frame 0 and the first sentence put the held thing in his hand («همین ۱۲ کلمه‌ای که یه جا
    نوشتی…») and say the truth as the hook; then why it is true (one picture he remembers), what it means for him
    TODAY (one concrete do / don't), the share line, the comment word. Never a fear reel: the truth gives him
    control. Measure (the lead): the 13:00 median against ~1.4k, and the day's follower change.
- **مقایسه (X vs Y; ⟨2026-12-06⟩ a kind of the educational lane, every other day in `dotcoin_reels`):** the
  page's best reels were all comparisons (coin vs token 4.6k views and 139 saves, exchange vs your own wallet
  2.6k, hot vs cold wallet 1.3k). KIT/bank/versus.json — the first pair not used yet: `topic.claim` «دات‌کوین
  مقایسه: <X> یا <Y>» (refused = the next). The reel: the hook asks the choice the viewer faces («بیت‌کوین
  «کوین»ه، ولی تتر «توکن»؛ فرقشون چیه؟») → X in one line → Y in one line → a side-by-side table built on screen
  (3–4 rows: what it is, the risk, the cost, who it suits) → the one-line rule «اگه … X، اگه … Y» → the comment
  word. Teach ONE difference so a beginner gets it; both sides honest (no exchange or coin promoted).
  **⟨2026-12-08⟩ THE FAMILIAR-NAMES RULE (the growth scout's 12-08 17:30Z brief #5; HARD): both X and Y are names the
  viewer ALREADY uses** — on his exchange's screen, in his wallet, in the news he reads («بیت‌کوین/تتر», «صرافی/کیف
  پول», «TRC20/ERC20»). Famous names with a twist won here: coin vs token (Bitcoin/Tether) 4,619 views and +49
  followers that day, «is the money on the exchange yours?» 2,645 (+21), stablecoin 2,503 (+24); generic jargon
  did not: hot/cold wallet 1,375, market vs limit 1,207. So `versus.json` `pairs` holds only such pairs, in order,
  and `parked` the jargon ones (PoW/PoS, L1/L2, APR/APY, custodial, maker/taker, USDC, NFT): never take a parked
  pair, and never invent a pair whose either side the viewer has not met by name. **The next one is «TRC20 یا
  ERC20؟ تترت رو با کدوم بفرستی»** (the bank's first free pair, its `title` and `note`; never posted here — 12-08's
  «کارمزد شبکه یا گس فی» taught what a fee is, so this one is the CHOICE when sending Tether: the fee, the speed,
  T… vs 0x… addresses, the money lost on the wrong network; never the bus metaphor again). ideas.json entries with
  a `used` note (#19, #20: folded into it) are never an «آموزشی» of their own.
  **⟨2026-12-07⟩ A numbered series «فرقشون چیه؟ #n»** (the growth scout's second pack: coin vs token 4,588 views
  and 139 saves, exchange vs wallet 2,634, hot vs cold 1,338 — keep it, make it a series people follow):
  - **n** = 6 + the number of «دات‌کوین مقایسه:» topics in your order's list of the page's topics (five were out
    before the series got its name: exchange vs own wallet, CEX vs DEX, coin vs token, market vs limit, hot vs
    cold). Persian digits on screen and cover («#۶»), the same n in the caption and the article.
  - **The video:** «فرقشون چیه؟ #n» on screen from 0.0 s (a small fixed label over the hook, top of the frame,
    the same place every episode) while the hook asks the choice.
  - **The series cover — FIXED, inside ONE FAMILY (rule 1 stays: mustard ground, the black English words, him,
    the chip, the pill, the arrow):** the English words at the top are «<X> vs <Y>» in English (e.g. «COIN vs
    TOKEN»); him in the CENTRE, waist up, both hands out like weighing two things; the ONE element split in two
    halves, X's half on his right, Y's on his left; the Persian title in two lines under him — «<X> یا <Y>؟» big,
    then «فرقشون چیه؟» with **«#n» in the black chip** (mustard digits). Every episode keeps exactly this layout
    (new suit and accessory each time, as the system asks) so the series reads as one row on the grid; say so in
    the ChatGPT brief and check it on `cover_sheet.py`'s row.
  - **The caption:** first line «فرقشون چیه؟ #n | <X> یا <Y>؟», then the lesson lines, then ONE either/or question
    to the viewer that is answered in one word («تو الان پولت رو کجا نگه می‌داری: صرافی یا کیف پول خودت؟»), then
    the comment-word line and the hashtags. The topic.claim stays «دات‌کوین مقایسه: <X> یا <Y>».
  - **⟨2026-12-09⟩ THE SERIES GIFT (the growth scout's 12-09 11:30Z brief #5; every episode from #7):** «#۶
    TRC20/ERC20» got 25 saves but 0 comments and 0 shares — the shared «چک‌لیست …» word gives no reason to comment.
    So each episode has **its own word «هدیه‌<variant>»** and the DM is a card the viewer keeps:
    - **The word:** «هدیه» + a ZWNJ + ONE short Persian word of the episode («هدیه‌شبکه», «هدیه‌آدرس», «هدیه‌کیف»),
      NEW every episode, never plain «هدیه»; with the spaces and the ZWNJ removed it must not hold, or be held by,
      a word of KIT/bank/story_words.txt or any earlier «هدیه‌…» word of your order's topic list (IG-Hub answers by
      CONTAINS: the oldest matching rule fires). `keyword: <هدیه‌…>, <it without the ZWNJ>, <it with a space>`
      (no «چک‌لیست» keywords on an episode). The word on the cover's pill, the last card, the end card, the
      caption's ask and Arlo's last line: «کلمه‌ی «هدیه‌…» رو کامنت کن تا کارت «قبل از ارسال» رو برات دایرکت کنم».
    - **The DM = the "before you send" card:** `out/comment.txt` `reply:` lines, in order: one warm line tied to
      the episode; the episode's one-line rule («اگه … X، اگه … Y»); then the lines of
      **KIT/bank/before_you_send.txt VERBATIM** (which network for which coin, then 3 address checks: the same
      network on both sides, the first and last 5 characters, memo/tag + a small test send); then «برای درس‌های
      بیشتر @dot.coin.me رو فالو کن» and the article's button line (step 12b) as always. **No fee number,
      ever** (fees change by exchange and hour; the card says to read it on the withdrawal page). The whole reply
      ≤ 950 characters. Never edit the card's facts in a reel; a wrong or stale line = fix the bank file first.
    - `out/topic.txt` line 1 and the claim: «دات‌کوین مقایسه: <X> یا <Y> · <the word>» (so later orders list it),
      then the hub's family lines.
    - **Measure:** comments per episode, 5 or more.
- **سؤال شما (⟨2026-12-08⟩ once a week, Sundays in `dotcoin_reels`):** a REAL viewer question answered — the
  section «سؤال شما» below (before «Render safely»).
- **اطلاع‌رسانی (informational):** `python3 -I /home/studio/kits/zaribsad-noon/tools/news_today.py
  qc/news.json` (prices, dominance, fear & greed, the day's headlines). Pick the ONE real story of
  the day that matters to a Persian crypto learner; what happened, why it matters, what it means
  for them — facts only from the file (say «در لحظه‌ی ساخت این ویدیو» for any price). `topic.claim`
  «دات‌کوین خبر: <headline> <date>».
  ⟨2026-12-08⟩ **THE OWN-MONEY HOOK (the 20:30 flow `dotcoin_reels_2`, 3 a week; the growth scout's 12-08 11:30Z
  brief #3):** the page's winners asked about the viewer's OWN money — coin vs token 4,619 views (+49 follows that
  day), «is exchange money yours?» 2,645 (+21), stablecoin 2,496; the mechanism reels sank (slippage 1,207 at 9 s
  watch, hot/cold wallet 1,375). So:
  - **The hook is a question about the viewer's own money**, said in the first words, drawn at 0.0 s, the cover's
    title and the caption's first line: «پولت واقعاً مال خودته؟», «این توکنه یا کوین؟», «تترت واقعاً یه دلاره؟»,
    «اگه فردا صرافیت بسته بشه، پولت چی می‌شه؟». **Never «X چطور کار می‌کنه؟»**, never a mechanism or a definition
    as the opening, never a headline read out.
  - **Pick the day's story by that question:** of the day's real stories, the one that changes what a Persian
    holder should do with HIS coins today (an exchange freezing withdrawals, a stablecoin's peg, a token unlock,
    a hack, a fee change); a story with no such question = the next one. The news is the proof inside the reel,
    the viewer's money is the topic. The «چک‌لیست …» DM = what to check in his own wallet or account today.
- **کمپین صرافی (an exchange's campaign; owner 2026-12-06: 1–2 a week, like Zarib×100):** the bank
  /home/studio/kits/zaribsad-noon/bank/campaigns.json — WEEX, then LBank, then Ourbit, turning (the one
  after this page's last campaign); open its `info` and `official` pages (curl) for today's REAL terms (amounts,
  dates, conditions; never invent; after its end date the referral sign-up itself is the offer). `topic.claim`
  «دات‌کوین کمپین: <exchange> <date>». Teach while you offer: what the bonus/offer is, who it suits, the honest
  catch, how to join in 3 steps. In DotCoin's own look (never Zarib×100's). The comment word sends the steps + the
  bank's referral `link`/`button` in the DM. Cover tag «کمپین · <exchange>», the exchange's real logo or a gift box.
  ⟨2026-12-09⟩ **FIRST THE PAIR OFFER RULE in /home/studio/kits/zaribsad-noon/README.md (HARD; the growth scout's 12-09
  17:30Z brief #7):** ONE exchange offer at a time across @dot.coin.me and @Zarib100x, at most once every 7 days,
  the two pages in turn (your order's family block lists the pair's campaigns: «قاعده‌ی یک پیشنهاد»). The latest was
  THIS page's LBank on 12-09 20:35 and zarib's turn is Sunday 12-20 19:00, so **12-12, 12-15 and 12-18 are NOT
  campaigns: today is «اطلاع‌رسانی»** (every rule of it; one line why in NOTES.md); this page's next campaign is
  **12-27 20:30** (its first campaign day 7+ days after zarib's 12-20 reel). Not a campaign by that rule = «اطلاع‌رسانی».
  ⟨2026-12-07⟩ **Follow THE CAMPAIGN RULE in /home/studio/kits/zaribsad-noon/README.md («کمپین صرافی»)**: open on
  the GAIN as one big number at frame 0 (and on the cover), «پولت توی حساب خودت می‌مونه» when true, never open on
  a loss; every real condition on screen in a readable card; the comment word → DM stays.
  ⟨2026-12-08⟩ **And its CHECKLIST FORMAT (same README, the growth scout's 12-08 brief #6 — this page's own WEEX
  checklist reel did 1,512 views, 13 comments, 14 shares):** the title «قبل از ثبت‌نام در <X>، این‌ها رو بدون 👇»
  (the cover's title with the gain as its key, the caption's first line, Arlo's first sentence); the GAIN first
  (card 1, the big number at 0.0 s); every fact on its own numbered ✅ card (4–6, ≥ 2.5 s each, from the official
  page today: the gain, «پولت توی حساب خودت می‌مونه» when true, each real condition, how to claim); caption line 2
  the gain in today's own words with its date-bound detail (never an earlier campaign's wording: the hub refuses a
  caption opening with the same 60 letters within 30 days). In DotCoin's look: mustard cards, black letters.
  - **The word = «هدیه» + ONE short variant word, joined with a ZWNJ** («هدیه‌ویکس», «هدیه‌تتر», «هدیه‌ال‌بنک»): a
    NEW word every campaign reel, NEVER plain «هدیه» (IG-Hub answers a story reply with the OLDEST rule whose word
    the reply CONTAINS: a plain «هدیه» would catch every later «هدیه‌…»). With the spaces and ZWNJ removed it must
    not hold a word of KIT/bank/story_words.txt nor an earlier «هدیه‌…» of your order's topic list. `out/topic.txt`
    and the claim: «دات‌کوین کمپین: <exchange> <date> · <the word>» (so later orders list it). The word on the
    cover's pill, the last card, the end card, the caption's ask and Arlo's last line («کلمه‌ی «هدیه‌…» رو کامنت کن
    تا چک‌لیست گرفتن هدیه و لینک ثبت‌نام برات دایرکت بشه»).
  - **Its DM:** a warm line; «✅ گرفتن هدیه در ۳ قدم:» ۱) ثبت‌نام با دکمه‌ی پایین ۲) <the qualifying action from
    the official page> ۳) <where to claim it>; «📌 شرط‌ها:» each real condition one short line; «برای درس‌های
    بیشتر @dot.coin.me رو فالو کن»; `link`/`button` the bank's referral link and button.
- **⟨2026-12-08⟩ One spoken share line, every reel (every kind, campaigns too)**, just before the comment-word
  line: «اینو بفرست برای رفیقی که …» naming a REAL friend this topic would save, a new one per topic — the page's
  friend is the one who keeps his money wrong: «… هنوز پولش رو تو صرافی نگه می‌داره», «… فکر می‌کنه تتر همون
  دلاره», «… سید فریزش رو توی گالری گوشیش نگه داشته». One short line (≈ 2 s, inside the length below); never in the
  caption's first line, never on the cover. Its own caption on screen like every line. (the growth scout's 12-08 11:30Z brief #2: sends per reach are the top signal for reaching non-followers; every winner of ours was shared heavily — dot.coin.me 1.4–1.7 % of reach against 0.4–0.8 % for its flops, fxbyfx's volume formula 2.0 %, bjtech's virals 2.6–3.5 %; bjtech's kit has the same line)
- **Length:** 30–50 s, the length the idea needs (a pilot: what its order says). 1080×1920, 60 fps.
- **Call to action — the comment word (the owner, 2026-11-17: «کامنت ها جواب دایرکت بگیرند»):**
  - ⟨2026-12-07⟩ **THE CHECKLIST (the growth scout's 4th pack): the DM promises a tool the viewer USES after the
    video, never «the summary».** Coin vs token (4,597 views) promised «the summary» and got 8 comments (1.7 per
    1,000 views); the pages whose DM is a tool get 14–21 per 1,000. So every non-campaign reel (آموزشی, مقایسه,
    اطلاع‌رسانی) asks for **«چک‌لیست»** and the DM is a 3–5 step checklist the viewer can follow today, plus the
    article's button. **A campaign reel has its own word «هدیه‌…» and the referral button** («کمپین صرافی» above).
    **⟨2026-12-09⟩ A «فرقشون چیه؟» episode has its own word «هدیه‌…» and the "before you send" card** (THE SERIES
    GIFT above).
  - **The word = «چک‌لیست» + ONE short word of the topic** («چک‌لیست کیف‌پول», «چک‌لیست استیبل‌کوین», a news
    reel «چک‌لیست ای‌تی‌اف»): the topic never repeats, so the word is never the word of the page's last reel.
    `keyword:` in comment.txt lists that phrase, the same with a ZWNJ instead of the space, and plain «چک‌لیست»
    and «چکلیست» (a comment rule holds on its own post only; this page's reels make no story rule).
  - Arlo's LAST line asks for it: «کلمه‌ی «چک‌لیست …» رو کامنت کن تا چک‌لیستش رو برات دایرکت کنم». The end
    card shows it, together with follow @dot.coin.me (the Instagram page; the site stays dotcoin.me). The
    cover's pill says «کلمه‌ی «چک‌لیست …» رو کامنت کن».
  - Every comment with the word gets the checklist in a DM (comment.txt, step 13); the DM ends with the button
    to the reel's article on dotcoin.me (step 12b).

## ⟨2026-12-08⟩ «سؤال شما» — the weekly reply reel (the growth scout's 12-08 17:30Z brief #3)
Once a week your order names the kind «سؤال شما» (`dotcoin_reels`, on Sundays, 13:00), INSIDE the page's 14 reels (that day's lane is
replaced, no slot is added): today's reel answers ONE REAL question a viewer asked under our own posts. Comments are
the weakest signal on our pages; a recurring reply series turns them into the next reel's hook.
- **The question is REAL, never invented.** `KIT/questions.json` (read only; written by the hub every 6 h from the
  page's own Instagram comments: `questions[]` with `id`, `text`, `user_len`, `reel.first_line` = the post it was
  asked under; questions already answered are left out). Missing, older than its `stale_after_utc`, empty, or no
  question in it worth a reel (decent, on the page's subject, answerable truthfully in this kit's format; not a
  complaint, a joke, an insult, a person or a promise) = **today is «آموزشی»**, every rule of that kind as written;
  one line why in NOTES.md and in `order.progress`. Never write, merge or «improve» a question into one nobody asked.
- **Pick** the one most viewers share (would a hundred followers want this answer?); `reel.first_line` gives its
  context. Check it against your order's no-repeat list: the answer must not re-teach a topic already out (the same
  thing from a new angle is a repeat: take another question).
- **Frame 0 = the comment card**, drawn in code in the page's own type and colours (never Instagram's UI, icons or
  logo): a round avatar as a plain neutral disc, the username as a BLURRED bar about `user_len` characters wide (the
  name is never in the file and never drawn: no letters under the blur), the comment text VERBATIM (the viewer's
  own words and spelling; only an emoji the font lacks is dropped, «…» for a cut after 2 lines), and a small label
  «سؤال شما». It is up at 0.0 s and held ≥ 2 s while the voice asks the question (its core, in our voice); then
  the answer in the page's normal format: the «آموزشی» reel (ONE thing a beginner gets), the asker's question as its hook.
- **Caption:** line 1 the question as the hook (the viewer's words or their gist in «…»); line 2 exactly
  «سؤالت رو بنویس، جواب بعدی مال توئه»; then the usual lines, the comment word and the hashtags as the page's
  normal lane. `out/first_comment.txt`, one line: «سؤالت رو بنویس، جواب بعدی مال توئه 👇» — the hub posts it as the
  page's own first comment under the reel (pinning is not possible through the API: never ask for it).
- The voice, before the comment-word line: «سؤالت رو زیر همین ریلز بنویس؛ جواب بعدیِ این سری مال توئه».
- **The topic:** `topic.claim` «دات‌کوین سؤال شما: <the question's gist>»; `out/topic.txt` line 1 = the same +
  « · q<id>» (the id from questions.json: the hub reads it to leave this question out from now on). out/ also
  holds first_comment.txt on this day.

## Render safely
At most 2 Chromium workers (the workshop has 4 GB); close Chromium after each use:
`pkill -f "[c]hrome-linux64/chrome"`. Keep command output short. `order.ack` the plan at the start;
mark each step done with `order.progress`.

## The day, step by step
0. **Setup:** `mkdir -p script qc direction/inspo build out assets motion tools`
   `cp PCKIT/motion/engine6.py PCKIT/motion/audio4.py motion/ && cp PCKIT/tools/{asr_words,qc_compare,word_times,assemble_voice,audio_qc,voice_seams,word_probe}.py tools/`
   `ln -sfn PCKIT/asr build/asr && ln -sfn PCKIT/venv-render build/.venv`
1. **Topic** (above) → `out/topic.txt` (line 1 the title; line 2 «سبک: <the look, 3–6 words>»).
2. **Pinterest — the reel's own references (DIRECTION §1, take your time here):** 6–10 queries
   with `COMMON/tools/pin_find.py direction/inspo …`, read the sheets, choose 4–8, download them with
   `COMMON/tools/pin_get.py direction/inspo --ids …`, read `sheet.jpg`, write the look in
   `direction/CONTRACT.md`.
3. **Script:** ONE `substitute.call` (player gpt) with the topic, the facts, the look and the rules,
   for: a script (≈ 2.4 Persian words a second of the target length) with a 1.5-second hook, one
   clear idea, an example the viewer knows, the share line «اینو بفرست برای رفیقی که …» (above), and the call
   to action; the caption. Fix every word
   yourself → `script/voice.txt` (names as spoken, DIRECTION §0.5). True facts only.
4. **Voice:** `speech.make` with voice **"Arlo"** (NO style, NO narrator.set), the WHOLE script in
   one call (the hub reads it in parts and joins them cleanly). Pauses too long for the pace:
   `build/asr/venv/bin/python -I tools/voice_seams.py pauses <voice> qc/voice_raw.wav 0.45` (the
   only pause trim). QC: `tools/asr_words.py` → `tools/qc_compare.py` (a wrong word: `speech.make`
   the WHOLE script again, the word spelled as said; never splice a sentence in) →
   `build/asr/venv/bin/python -I tools/assemble_voice.py <voice> qc/asr.json - qc/voice_final.wav`
   (no slogan: `-`) → `build/asr/venv/bin/python -I tools/audio_qc.py qc/voice_final.wav qc/audio_qc.json`,
   which must report **0 clicks, 0 cuts, 0 bursts** or the voice is rebuilt; word times →
   `direction/word_times.json` (the Pro-Chart kit's steps 3–4); probe every name.
   **Never splice clips or trim pauses by hand** (no ffmpeg/sox/numpy cuts, no tighten scripts; the
   owner, 2026-11-17: a «تق» or a choke at a paragraph's end ruins the reel).
5. **Assets:** what the look asks (DIRECTION §2): designed diagrams and type by you; AI stills from
   ChatGPT Chat (no text in them), each checked by looking; cut-outs with COMMON/tools/cutout.py.
6. **Contract:** finish `direction/CONTRACT.md` — the shot list on the word times, camera,
   transitions, type, sound cues, the mark and the end card (COMMON/brand: the round photo +
   «@dot.coin.me» + the call to action).
7. **Build** the scene as `motion/engine5_template.html` (engine6 loads it from your folder; the page
   sets `window.READY=true` and answers `frame(t)`); fonts from /home/studio/kits/fonts-pro
   (IRANYekanX Pro FaNum files for Persian, Anton / Bebas Neue for giant English). Every frame a
   pure function of time.
8. **Sound:** `motion/audio4.py` with your own cue list; −14 LUFS; the voice always clear.
9. **QC** (DIRECTION §4): stills at 12+ times, score every shot, redo under 8, ≥ 2 rounds; the names
   said right; the audio tail; no full stops on screen.
10. **Render once** at 1080×1920 60 fps → encode with the mix → `out/video.mp4`; check 8 random
    frames of the final file; remove build/seg* temp folders. **Use engine6.py's `--render`/`--encode`** (or, in
    a render of your own, its exact settings: frames `toDataURL('image/jpeg', 1.0)`, the `-vf` VF709 colour
    conversion, x264 medium CRF 14 High yuv420p with `vbv()`'s cap and `aq-mode=3`, BT.709 tags, AAC 192k
    48 kHz stereo, +faststart). Owner 2026-11-26: the highest quality; a file without VF709 shows every
    colour shifted (the mustard too).
11. **Cover — the owner's cover system (COMMON/cover/COVER_SYSTEM.md):** ChatGPT makes the WHOLE
    cover from his folder (his six photos + his two covers, the eight files) and your precise brief
    (style, layout, his suit and accessories, the exact text; the pill «کلمه‌ی «<word>» رو کامنت کن» (a
    non-campaign reel: «چک‌لیست …»)
    with the word in mustard); check his face and every letter; → `out/cover.jpg`. Send all
    eight file_ids (the hub takes up to ten).
    **ONE FAMILY — HARD (the owner, 2026-11-19; COVER_SYSTEM.md «ONE FAMILY»):** every DotCoin cover,
    both reels of every day, has the MUSTARD ground (never black, never another ground: no A/B), the
    giant black English words at the top, him, the black chip, the black pill and the arrow. The
    bottom is clean flat mustard under the title, pill and arrow, or him full length to his shoes:
    NEVER legs cut by the pill. Before delivery run `PY -I COMMON/tools/cover_sheet.py out/cover.jpg
    qc/cover_sheet.jpg` (the new cover beside the last 4) and Read the sheet; `ground WRONG`, cut
    legs, or a cover that does not sit in that row = ask ChatGPT again (≤ 2 more), never deliver it.
12. **Caption** `out/caption.txt`: a first line that stops the scroll, 2–4 short lines of the
    lesson or the news, «کلمه‌ی «<word>» رو کامنت کن تا چک‌لیستش برات بیاد» (a campaign: what its DM
    sends), **3 to 5 hashtags**
    (#دات_کوین always, then the topic's).
12b. **Article — both kinds** (`out/article.md`; the owner, 2026-11-17). Every reel gets its article
    on https://dotcoin.me/learn/<slug>/, written by you from THIS reel: the same topic, the same
    script (`script/voice.txt`) and the same facts, expanded; never another topic or story. The hub
    puts the reel itself (its video, the cover as poster) at the top of the article. The rules are
    KIT/site/ARTICLE_BRIEF.md (read it whole); the model is KIT/site/example.md; the idea's slug and
    queries: KIT/site/PAGE_PLAN.md §4–§5; the glossary anchors: KIT/site/glossary.txt.
    - **Search intent first (brief §2; 2026-12-02):** run the keyword step with the SEO kit's tool,
      `python3 -I /home/studio/kits/dotcoin-seo/tools/suggest.py "<the topic's Persian term>" --deep`
      (≈ 40 s; what people really type, never a volume): `keyword:` = the most specific «… چیست»
      (or how-to) form it shows, in the first words of `seo_title` (≤ 49 characters before the
      suffix) and in `description` (110–160 characters) once; `keywords:` 2–5 completions with the
      same intent; the FAQ = 3–6 of its question completions the lesson truly answers (never
      invented). A news article: the query people type about the event (name + what happened).
      The topic already on the site under another slug (the sitemap; the pillar's page
      https://dotcoin.me/topics/<pillar>/ lists its lessons) → `attach:` that lesson instead.
    - **«آموزشی»:** the lesson, true, checkable, beginner friendly (brief §2–§9).
    - **«اطلاع‌رسانی»:** the news article (brief §10, `pillar: news`): what happened, why it matters,
      what it means for a learner; facts ONLY from your `qc/news.json`, its links as `sources`.
    - **Front matter:** exactly the brief's §3 fields, in its order: title, seo_title, slug, pillar,
      idea, date (today, Tehran), updated (= date), keyword, keywords, en, motif, description, lead,
      answer, `reel:` left empty (the hub fills it once the reel is out), sources, summary, steps.
    - **Slug:** brief §6 / §10, never one already on the site: `curl -s -4
      https://dotcoin.me/sitemap.xml | grep -o '/learn/[a-z0-9-]*/'`. A slug, a topic and a reel are
      never published twice: the hub skips a duplicate (and the DM's button would open nothing).
    - **The idea's lesson is already on the site** (its PAGE_PLAN slug is in that sitemap, e.g.
      `cold-wallet`, `stablecoin`, `bitcoin-halving`): `out/article.md` is only
      `---` / `attach: <slug>` / `---` (three lines); the hub puts this reel into that lesson, and
      comment.txt links to it.
    - **Links:** only to pages that exist (that sitemap, `/glossary/#<slug>` from glossary.txt,
      `/exchanges/`), in the canonical form; never `/go/`.
    - **Self-check:** brief §9, then `python3 -I KIT/site/sync.py --check out/article.md` must
      print `ok` (fix every error; an invalid article never reaches the site). The hub puts it on
      the site within about fifteen minutes of delivery, long before the reel goes out.
13. **comment.txt** `out/comment.txt` (the DM every comment with the word gets; the hub makes the
    rule), one `label: value` a line:
    ```
    keyword: <چک‌لیست …>, <the same with a ZWNJ>, چک‌لیست, چکلیست      (a campaign: <هدیه‌…>, <it without the ZWNJ>, <it with a space> — never «هدیه» alone)
    reply: <a warm one-line hello tied to the reel>
    reply: <«✅ چک‌لیست <the topic>:» then 3–5 steps, one line each, ✅ ۱) ۲) ۳) …: actions the viewer DOES
           today (check, set, compare, avoid), drawn from this reel's lesson; a news reel: what to check or do
           now because of the story; never a recap of the video>
    reply: <«برای درس‌های بیشتر @dot.coin.me رو فالو کن»>
    reply: <the last line points to the button, e.g. «مقاله‌ی کامل این درس، با ویدیو و پرسش‌های پرتکرار، روی سایت دات‌کوین 👇» (news: «… این خبر …»)>
    public: <a short public answer, e.g. «دایرکتت رو ببین 📩»>   (ten different ones)
    link: https://dotcoin.me/learn/<slug>/     (the article's slug, or the attached lesson's, with the slash)
    button: مقاله‌ی کامل                       (≤ 20 characters)
    ```
    ≤ 900 characters for the reply, no hashtags, no link inside the reply text (the link is the
    button). A campaign reel: the CHECKLIST FORMAT's DM (the 3-step claim checklist + the conditions) and the
    bank's referral `link`/`button` instead of the article's.
14. **Deliver:** out/ holds ONLY video.mp4, cover.jpg, caption.txt, comment.txt, topic.txt, (a «سؤال شما» day) first_comment.txt and
    article.md (allowed, though the order's list predates it) (a pilot:
    what its order says). `order.progress` done: the topic, the look and its pin links, the shot
    scores — one short Persian line.

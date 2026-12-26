# The SEO log (newest last)

Each day's block: the data it started from (Search Console window, the numbers that drove the
decision), every change (URL, field, before → after), the new page, the index requests and the
experiments opened. The hub's own results (applied, left out, IndexNow, «Request indexing») are in
the next day's input pack (applied.json); the session copies the outcome here the day after.

## 2026-11-18 — the automation starts (built by the hub's Claude)
- Search Console (sc-domain:dotcoin.me, verified 2026-11-17, sitemap submitted 13 pages): the
  Performance report has no impressions yet (the property is two days old).
- URL inspection 2026-11-18: /learn/cryptocurrency/, /learn/stablecoin/, /learn/usdt-networks/ and
  /learn/hash/ are on Google; /learn/ethereum/ is «Crawled - currently not indexed» with no
  referring sitemap (Google read the sitemap before the page existed: submitted again).
- «Request indexing» answered «We had a problem submitting your indexing request» for every URL
  tried that day (Google's own refusal for a brand-new property); IndexNow and the sitemap carry
  the new pages meanwhile, and the request is tried again each day.
- /vip/ (TradeYar's free VIP channel) and the lesson block went live the same day.

## 2026-11-22 — the daily session (F-0152)
- **Earlier days (applied.json):** 2026-11-20 (W-000720) «waiting: out/ lacks package.zip», nothing
  published; 2026-11-21 (W-000780) «blocked: the phone review found -1 problem(s)», nothing
  published. -1 is not a finding count (the hub's review gave no count: a crash or a timeout on
  its side); the session cannot read the hub's shots. Today's package is reviewed with the same
  tool (0 findings) and its own pages only.
- **Data (Search Console, 28 days to 2026-11-21):** 22 impressions, 0 clicks, position 52.4.
  Queries: کد رفرال lbank 5 (63), کد رفرال اوربیت 4 (48.8), صرافی weex 2, ال بانک ثبت نام 2,
  ثبت نام در lbank 1, صرافی ویکس 1, دپوزیت چیست 1 (88). Pages: /exchanges/lbank/ 10,
  /exchanges/ourbit/ 4, /exchanges/weex/ 3, /learn/usdt-networks/ 2 (7.5). Indexing phase:
  22 of 29 sitemap URLs on Google; not on Google: /, coin-vs-token, metamask-guide,
  tether-reserves-sp-warning, smart-contract, bitcoin-mining, ethereum. No experiment due.
- **New page:** /learn/referral-code/ «کد رفرال چیست و در صرافی ارز دیجیتال چطور کار می‌کند؟»
  (TOPIC_MAP #36). Why: the only queries with impressions are referral/sign-up queries for our
  exchanges; suggest «کد رفرال» leads with «کد رفرال چیست» and gives the FAQ (کجاست، تغییر کد
  رفرال در ال بانک، چگونه کد رفرال بگیریم، بروکر چیست). Sources: LBank's referral FAQ, WEEX's
  referral help article (read 2026-11-22). Links out: 3 exchange pages, /exchanges/, /vip/,
  how-to-buy-crypto, glossary cex. Glossary: + referral-code, + uid.
- **Changes (one sentence each, a contextual link; no date change: link additions only):**
  - /exchanges/lbank/, /exchanges/ourbit/, /exchanges/weex/, section «کد دعوت/رفرال هنگام
    ثبت‌نام…»: + link «کد رفرال چیست» → /learn/referral-code/ (links in for the new page).
  - /learn/bitcoin/ (mining section) → /learn/bitcoin-mining/ (not on Google).
  - /learn/crypto-wallet/ (hot wallets) → /learn/metamask-guide/ (not on Google).
  - /learn/cryptocurrency/ (tokens) → /learn/coin-vs-token/ (not on Google).
  - /learn/stablecoin/ (fiat-backed) → /learn/tether-reserves-sp-warning/ (not on Google).
- **Measure:** the four unindexed targets' URL inspection on 2026-12-06 (exp-2026-11-22-02…05);
  /learn/referral-code/ indexed and its queries from 2026-12-06 (exp-2026-11-22-01).

## 2026-11-24 — the daily session (F-0182)
- **Earlier days (applied.json):** 2026-11-22 (W-001021) done: every file applied, deployed, IndexNow 200,
  sitemap submitted, /learn/referral-code/ live; «Request indexing» refused («We had a problem submitting
  your indexing request»). 2026-11-23 (F-0167): no package reached the hub (the session stalled before
  packing), nothing published that day.
- **Data (Search Console, 28 days to 2026-11-23):** 35 impressions, 1 click (CTR 2.9%), position 42.7.
  Pages: /exchanges/lbank/ 14 (59.3), /learn/usdt-networks/ 7 impr, 1 click (6.4), /exchanges/ourbit/ 6
  (46.3), /exchanges/weex/ 3, /learn/bitcoin-halving/ 2 (26), /glossary/ 2, /learn/hash/ 1 (2).
  Queries: کد رفرال lbank 7 (60.1), کد رفرال اوربیت 6 (46.3), ال بانک ثبت نام 4 (65.3), صرافی weex 2,
  هاوینگ بعدی بیت کوین 1 (8), دپوزیت چیست 1 (88). No striking-distance query and no CTR gap (all under
  50 impressions: too little data). Indexing phase: 25 of 32 sitemap URLs on Google. Not on Google: /
  (never crawled), referral-code, coin-vs-token, smart-contract, bitcoin-mining, ethereum,
  blackrock-ibit-outflows-end-2026-11. metamask-guide and tether-reserves-sp-warning are now on Google
  (targets of 2026-11-22's links; judged 2026-12-06). Experiments due: 0.
- **Health:** build + audit 0 errors / 0 warnings (32 pages); live_check all ok (/vip/, every /go/vip-*
  hop, robots keeps /go/ out); Lighthouse mobile on /exchanges/lbank/, /learn/referral-code/, /vip/:
  performance 99, accessibility 100, best practices 100, SEO 92 (robots Content-Signal, known, §8).
- **New page:** /learn/crypto-signal/ «سیگنال ارز دیجیتال چیست و چطور درست از آن استفاده کنیم؟»
  (TOPIC_MAP #1, DIRECTION §7: the VIP cluster). Evidence: suggest «سیگنال ارز دیجیتال» --deep, 148
  completions (چیست، یعنی چی، چگونه استفاده کنیم، رایگان، پولی، فیوچرز، با هوش مصنوعی، پامپ، کانال …).
  Top results (arzdigital, updated 2024-04) give no numbers: our page adds position sizing from the
  stop-loss, leverage vs risk, win rate × average win/loss and profit factor with a worked table, why a
  follower's result differs. Sources: LBank's TP/SL help article, CFTC's pump-and-dump advisory (a fact
  only). Links out: glossary stop-loss, take-profit, futures, leverage; /vip/; how-to-buy-crypto;
  /exchanges/; blackrock-ibit-outflows-end-2026-11. Glossary: + signal, take-profit, deposit.
- **Changes (link additions and glossary lines: no `updated:` change):**
  - /vip/, FAQ «کارنامه‌ی سیگنال‌ها را کجا ببینم؟»: + one sentence → /learn/crypto-signal/ (links in).
  - /learn/referral-code/, VIP paragraph: + one sentence → /learn/crypto-signal/ (links in).
  - /learn/blockchain/, «بلاک‌چین به چه کاری می‌آید»: + one sentence on smart contracts →
    /learn/smart-contract/ (not on Google; its only links in were coin-vs-token, itself unindexed, and solana).
  - /learn/crypto-signal/ → /learn/blackrock-ibit-outflows-end-2026-11/ (its first contextual link in).
  - /glossary/: + deposit «واریز (دپوزیت)» for the query «دپوزیت چیست» (1 impression, too little data).
- **Index requests first:** /learn/crypto-signal/, / (the home page has never been crawled),
  /learn/smart-contract/.
- **Measure (2026-12-08):** exp-2026-11-24-01…04: crypto-signal indexed and its queries; smart-contract
  and blackrock-ibit-outflows-end-2026-11 URL inspection; «دپوزیت چیست» position. The home page's
  inspection tomorrow.

## 2026-11-25 — reconstructed by the 2026-11-26 session (that day's memory files were left out)
- The hub applied 2026-11-25's package (W-001199): /learn/tether/ live («تتر چیست»; TOPIC_MAP #2), links in
  from how-to-buy-crypto, stablecoin, usdt-networks. Its seo/auto files (EXPERIMENTS, KEYWORDS, LOG,
  TOPIC_MAP) were LEFT OUT («changed meanwhile and in conflict»): its own block and experiments are lost;
  TOPIC_MAP #2 is set live:2026-11-25 today. «Request indexing» for /learn/tether/ refused; IndexNow 200.
- Lesson for the session: package only the seo/auto lines you add (append to LOG, add to JSON) so a
  3-way merge with the hub's copy does not conflict.

## 2026-11-26 — the daily session (F-0214)
- **Earlier days (applied.json):** 2026-11-25 as above. 2026-11-24 (W-001134) done, crypto-signal live.
- **Data (Search Console, 28 days to 2026-11-25):** unchanged from 2026-11-24 (35 impressions, 1 click,
  position 42.7; 2026-11-22/23 show 0, the GSC lag). Pages: /exchanges/lbank/ 14 (59.3), usdt-networks 7,
  1 click (6.4), ourbit 6 (46.3), weex 3, bitcoin-halving 2 (26), glossary 2, /exchanges/ 2, hash 1 (2).
  No striking-distance or CTR row (all under 50 impressions). Experiments due: 0. Index: 26 of 37 seen on
  Google. Not on Google: /, tether, proof-of-stake, bitcoin-history, south-korea-bank-stablecoin-bill,
  referral-code, coin-vs-token, smart-contract, bitcoin-mining, ethereum, blackrock-ibit-outflows-end-2026-11.
  Lesson links in: bitcoin-history 0, proof-of-stake 0, south-korea 0. Indexing phase (§2).
- **Health:** build + audit 0 errors / 0 warnings (37 pages, 38 after today); live_check all ok; Lighthouse
  mobile /exchanges/lbank/, /learn/tether/, /vip/: performance 99/99/98, accessibility 100, best practices
  100, SEO 92 (robots Content-Signal, known §8).
- **New page:** /learn/usdc/ «USDC چیست؟ یو اس دی سی به زبان ساده و فرقش با تتر» (TOPIC_MAP #6; the
  stablecoin cluster after tether). Evidence: suggest «usdc» --deep 108 completions (usdc چیست، مخفف،
  usdc e، روی کدام شبکه، بهتره یا usdt، متمرکز است، تبدیل usdc به usdt). Adds what the cluster lacked:
  reserves as Circle states them (weekly holdings, monthly Big Four assurance, USDXX), native vs USDC.e
  table, TRON support ended (Feb 2024), USDC vs USDT table, a worked transfer example. Sources: Circle
  transparency, Circle's contract-address list, Circle's TRON blog post. #29 tether-vs-usdc and usdc-e
  merged into it. Glossary: + usdc.
- **Changes (link additions; no `updated:`):**
  - /learn/stablecoin/: the USDC mention in «سه نوع اصلی» → /learn/usdc/ (link in).
  - /learn/tether/, «تتر روی کدام شبکه‌ها هست؟»: +1 sentence → /learn/usdc/ (link in).
  - /learn/usdt-networks/, after the networks table: +1 sentence → /learn/usdc/ (link in; exp-04).
  - /learn/bitcoin-halving/: +1 sentence → /learn/bitcoin-mining/, +1 sentence → /learn/bitcoin-history/
    (both not on Google; halving is indexed with impressions).
  - /learn/blockchain/, PoS bullet: +1 sentence → /learn/proof-of-stake/ (0 links in, not on Google).
  - Not done: a link to south-korea-bank-stablecoin-bill (its natural hosts are content/auto news pages
    and the topic is regulation): left for a news-to-news link by the hub's reel flow.
- **Index requests first:** /learn/usdc/, / (still not on Google), /learn/tether/, /learn/proof-of-stake/.
- **Measure (2026-12-10):** exp-2026-11-26-01…04: usdc indexed and its queries; bitcoin-mining,
  bitcoin-history, proof-of-stake inspections; usdt-networks totals (7 impr, 1 click, 6.4).

## 2026-11-27 — the daily session (F-0236)
- **Yesterday (applied.json):** 2026-11-26 (W-001219) done: /learn/usdc/ live, nothing left out, IndexNow 200;
  «Request indexing»: usdc, tether, bitcoin-halving, stablecoin requested; usdt-networks refused (Google's cap).
- **Data (Search Console, 28 days to the 2026-11-26 export):** unchanged since 2026-11-24 (35 impressions, 1 click,
  position 42.7; 2026-11-22…24 show 0, the lag). Pages: /exchanges/lbank/ 14 (59.3), usdt-networks 7, 1 click (6.4),
  ourbit 6 (46.3), weex 3, bitcoin-halving 2 (26), glossary 2, /exchanges/ 2, hash 1 (2). 7-day queries: کد رفرال اوربیت 6
  (46.3), کد رفرال lbank 6 (58.2), ال بانک ثبت نام 4 (65.2), صرافی weex 2, ثبت نام در lbank 1, هاوینگ بعدی بیت کوین 1 (8).
  No striking-distance or CTR row (all under 50 impressions). Experiments due: 0. Index: 28 of 40 seen on Google.
  Not on Google: /, fear-greed-extreme-fear-2026-11, trust-wallet-guide, tether, proof-of-stake, bitcoin-history,
  south-korea-bank-stablecoin-bill, referral-code, coin-vs-token, smart-contract, bitcoin-mining, ethereum. Indexing phase.
- **Health:** build + audit 0 errors / 0 warnings (40 pages, 41 with today's); live_check all ok (pages, /vip/, /go/vip-*,
  robots); Lighthouse mobile /exchanges/lbank/, /learn/usdc/, /vip/: performance 99/99/99, accessibility 100, best
  practices 100, SEO 92 (robots Content-Signal, known §8).
- **New page:** /learn/kyc/ «KYC چیست؟ احراز هویت در صرافی ارز دیجیتال به زبان ساده» (TOPIC_MAP #5). Why today: the only
  queries with impressions are LBank/Ourbit registration, and KYC is those readers' next step; suggest «kyc» --deep 194
  completions (چیست، مخفف، در صرافی چیست، مدارک، فرایند) and «احراز هویت صرافی» --deep (ال بانک، اوربیت، چقدر طول میکشد،
  خطرناک است، خرید احراز هویت). Covers: meaning, why exchanges ask (LBank, WEEX in their words), the steps, documents,
  review times and rejection reasons (LBank), a 3-exchange table, exchange account vs personal wallet table, a worked
  example, common mistakes (documents outside the official app, buying a verified account). Dropped: country/«ایرانی»
  completions (sanctions rule). Sources: LBank KYC FAQ, WEEX «Does WEEX require KYC», WEEX Sumsub guide.
- **Changes (link additions; no `updated:`):**
  - /learn/how-to-buy-crypto/ «قدم ۳: احراز هویت»: +1 sentence → /learn/kyc/ (link in).
  - /exchanges/lbank/ FAQ «برای احراز هویت در ال بانک چه چیزی لازم است؟»: +1 sentence → /learn/kyc/ (exp-02).
  - /exchanges/ourbit/ FAQ «بدون احراز هویت می‌شود از اوربیت استفاده کرد؟»: +1 sentence → /learn/kyc/ (exp-03).
  - /learn/kyc/ links out to /learn/trust-wallet-guide/ (not on Google; exp-04); glossary kyc → /learn/kyc/ by slug.
- **Index requests first:** /learn/kyc/, /exchanges/lbank/, /learn/how-to-buy-crypto/.
- **Measure (2026-12-11):** exp-2026-11-27-01…04: kyc indexed and its queries; lbank (14 impr, 59.3) and ourbit
  (6 impr, 46.3) totals; trust-wallet-guide inspection.

## 2026-11-28 — the daily session (F-0258)
- **Yesterday (applied.json):** 2026-11-27 (W-001247) done: /learn/kyc/ live, nothing left out, IndexNow 200; «Request
  indexing»: kyc requested, /exchanges/lbank/ refused (Google's cap).
- **Data (Search Console, 28 days to the 2026-11-27 export):** unchanged since 2026-11-24 (35 impressions, 1 click, position
  42.7; 2026-11-22…25 show 0, the lag). 7-day queries: کد رفرال lbank 1→6 (58.2), ال بانک ثبت نام 0→4 (65.2), کد رفرال اوربیت
  2→4 (44.0), هاوینگ بعدی بیت کوین 1 (8.0), دپوزیت چیست 1 (88), ثبت نام در lbank 1 (52), صرافی ویکس/weex 1 each. Pages: lbank
  14 (59.3), usdt-networks 7, 1 click (6.4), ourbit 6 (46.3), weex 3, halving 2 (26). No striking-distance or CTR row (all under
  50 impressions). Experiments due: 0. Index: 29 of 43 seen on Google (28 of 40 yesterday). Not on Google: /, binance-
  withdrawals-restored, spot-vs-futures, fear-greed-extreme-fear-2026-11, trust-wallet-guide, tether, proof-of-stake,
  bitcoin-history, south-korea-bank-stablecoin-bill, referral-code, coin-vs-token, smart-contract, bitcoin-mining, ethereum.
  Content links in = 0: spot-vs-futures, fear-greed-extreme-fear-2026-11, binance-withdrawals-restored, south-korea… Indexing phase.
- **Health:** build + audit 0 errors / 0 warnings (43 pages, 44 with today's); live_check all ok (pages, /vip/, /go/vip-*,
  robots); Lighthouse mobile /exchanges/lbank/, /learn/kyc/, /vip/: performance 99/95/98, accessibility 100, best practices
  100, SEO 92 (robots Content-Signal, known §8).
- **New page:** /learn/pump-and-dump/ «پامپ و دامپ چیست؟ از کانال پامپ تا نشانه‌هایش در ارز دیجیتال» (TOPIC_MAP #11, P1).
  Evidence: suggest «پامپ و دامپ» --deep 24 completions (چیست، در ارز دیجیتال، جعلی چیست، فرق/تفاوت، به چه فعالیتی اشاره دارد،
  اندیکاتور تشخیص، کلاهبرداری) and «کانال پامپ» (شت کوین). «پامپ» alone is a TV show (not targeted). Covers: meaning + everyday
  example, the 4 stages, pump vs dump table, real rise vs scheme table, why small caps, Telegram channels (CFTC: thousands of
  members, a cycle under 8 minutes; USENIX 2019: 412 Telegram pumps Jun 2018–Feb 2019), a worked late-buyer example, signs and
  how to stay out, pump vs signal. No strategy to take part (dropped «استراتژی پامپ و دامپ»). Sources: CFTC advisory, SEC
  Investor.gov, Xu & Livshits USENIX 2019. Glossary: + pump-and-dump. Chosen over #41 deposit (suggest is hotel/car; longform
  #92 owns the deposit how-to) and #40 (crypto-signal already covers judging a channel).
- **Changes (link additions; no `updated:`):**
  - /learn/crypto-signal/ mistakes bullet «خرید با یک پیام هیجانی»: «گروه‌های پامپ» → «[گروه‌های پامپ و دامپ](/learn/pump-and-dump/)».
  - /learn/crypto-signal/ «سیگنال فیوچرز با سیگنال اسپات…»: +1 sentence → /learn/spot-vs-futures/ (0 links in; exp-02).
  - /learn/pump-and-dump/ links out to spot-vs-futures, fear-greed-extreme-fear-2026-11 (0 links in; exp-03), coin-vs-token
    (crawled, not indexed; exp-04), crypto-signal, cryptocurrency, how-to-buy-crypto.
  - No change: /learn/bitcoin-halving/ for «هاوینگ بعدی بیت کوین» (pos 8, 1 impression): title, table and FAQ already answer it.
- **Index requests first:** /learn/pump-and-dump/, /learn/spot-vs-futures/, /.
- **Measure (2026-12-12):** exp-2026-11-28-01…04: pump-and-dump indexed and its queries; spot-vs-futures, fear-greed-…,
  coin-vs-token inspections. First earlier judgements fall due 2026-12-06 (exp-2026-11-22-*).

## 2026-11-29 — the daily session (F-0283)
- **Yesterday (applied.json):** 2026-11-28 (W-001281) done: /learn/pump-and-dump/ live, nothing left out, IndexNow 200;
  «Request indexing»: pump-and-dump requested (/ and spot-vs-futures not reached).
- **Data (Search Console, 28 days to the 2026-11-28 export):** unchanged since 2026-11-24 (35 impressions, 1 click, position
  42.7; 2026-11-22…26 show 0, the lag). 7-day queries: کد رفرال lbank 5→2 (63.0→53.0), کد رفرال اوربیت 4→2 (48.8→41.5), ال بانک
  ثبت نام 2→2 (74.0→56.5), هاوینگ بعدی بیت کوین 0→1 (8.0). No striking-distance or CTR row (all under 50 impressions).
  Experiments due: 0. Index: 31 of 45 seen on Google (29 of 43 yesterday). Not on Google: /, pump-and-dump, bitcoin-whales-
  accumulate (both new), binance-withdrawals-restored, spot-vs-futures, fear-greed-extreme-fear-2026-11, trust-wallet-guide,
  proof-of-stake, bitcoin-history, south-korea-bank-stablecoin-bill, coin-vs-token, smart-contract, bitcoin-mining, ethereum.
  Indexing phase.
- **Health:** build + audit 0 errors / 0 warnings (45 pages, 46 with today's); live_check all ok (pages, /vip/ dated ۶ آذر,
  /go/vip-*, robots); Lighthouse mobile /exchanges/lbank/, /learn/pump-and-dump/, /vip/: performance 97/98/99, accessibility
  100, best practices 100, SEO 92 (robots Content-Signal, known §8).
- **New page:** /learn/margin-trading/ «معاملات مارجین چیست؟ مارجین در ترید، فرق کراس و ایزوله و کال مارجین» (TOPIC_MAP #7,
  P1). Evidence: suggest --deep «کراس و ایزوله» 32 completions (فرق/تفاوت/معنی، در فیوچرز، کراس یا ایزوله), «معاملات مارجین» 19
  (چیست، یعنی چه، و فیوچرز), «مارجین ترید» 13 (مارجین در ترید یعنی چه، کال مارجین، مارجین آزاد), «مارجین» (سطح مارجین، رابطه
  مارجین و لوریج، فرق مارجین و فیوچرز). Dropped: حرام/حکم (religion), «در صرافی ایرانی» (sanctions rule), forex/CSS senses.
  Covers: meaning + mortgage example, margin vs leverage (terms table), how spot margin works (5 steps; Binance hourly simple
  interest, its own 1,000 USDT example), cross vs isolated (LBank's definitions, default Cross, no switch with an open
  position; table), margin level and margin call (Binance formula; cross classic 3x: call 1.3, liquidation 1.1, worked),
  a 200 USDT / 5x example cross vs isolated (table), spot margin vs perpetual futures (table), mistakes, 6 FAQ. Kept apart
  from the reserved reel `leverage` («لوریج چیست و لیکویید شدن») and longform futures-trading/long-short/funding-rate: no H2 on
  them, glossary links instead. Sources: LBank cross vs isolated, Binance margin level, Binance cross margin guide.
  Glossary: + margin-trading, cross-margin, isolated-margin, margin-call.
- **Changes (link additions; no `updated:`):**
  - /learn/crypto-signal/ «سیگنال فیوچرز با سیگنال اسپات…»: +1 sentence («به این وثیقه مارجین می‌گویند…») → /learn/margin-trading/ (exp-02).
  - /learn/how-to-buy-crypto/ step 5 note: «معاملات فیوچرز و اهرمی» → «معاملات فیوچرز و [معاملات اهرمی یا مارجین](/learn/margin-trading/)» (exp-03).
  - /learn/margin-trading/ links out to spot-vs-futures (not on Google; exp-04), crypto-signal, tether, how-to-buy-crypto, /exchanges/lbank/.
  - Not touched: the exchange pages (open exps 2026-11-27-02/03 on lbank/ourbit until 2026-12-11).
- **Index requests first:** /learn/margin-trading/, /, /learn/spot-vs-futures/.
- **Measure (2026-12-13):** exp-2026-11-29-01…04: margin-trading indexed and its queries; spot-vs-futures inspection.
  First earlier judgements fall due 2026-12-06 (exp-2026-11-22-*).

## 2026-11-30 — the daily session (F-0310)
- **Yesterday (applied.json):** 2026-11-29 (W-001322) done: /learn/margin-trading/ live, nothing left out, IndexNow 200,
  sitemap submitted; «Request indexing»: margin-trading refused (Google's cap); / and spot-vs-futures not reached.
- **Data (Search Console, 28 days to the 2026-11-29 export):** unchanged (35 impressions, 1 click, CTR 2.9%, position 42.7).
  Daily rows 2026-11-22…27 all 0: six days, longer than the usual 2–3 day lag (watch; if 0 persists, check the property).
  7-day queries all 0 now (کد رفرال lbank 7→0, کد رفرال اوربیت 6→0, ال بانک ثبت نام 4→0). Pages 28d: lbank 14 (59.3),
  usdt-networks 7, 1 click (6.4), ourbit 6 (46.3), weex 3, halving 2 (26), glossary 2, /exchanges/ 2, hash 1 (2). No striking-
  distance or CTR row. Experiments due: 0. Index: 31 of 49 seen. Not on Google: /, wallet-security-mistakes, margin-trading,
  brazil-b3-stablecoin, pump-and-dump, bitcoin-whales-accumulate, toncoin, binance-withdrawals-restored, spot-vs-futures,
  fear-greed-…, trust-wallet-guide, proof-of-stake, bitcoin-history, south-korea-…, coin-vs-token, smart-contract,
  bitcoin-mining, ethereum. pages.txt (23 Nov): indexed 26; not indexed 18 (robots 9 = /go/, crawled-not-indexed 8,
  discovered 1). Content links in = 0: toncoin, wallet-security-mistakes (+ 4 news lessons). Indexing phase.
- **Health:** build + audit 0 errors / 0 warnings (49 pages, 50 with today's); live_check all ok (pages, /vip/ dated ۶ آذر,
  /go/vip-*, robots); Lighthouse mobile /exchanges/lbank/, /learn/margin-trading/, /vip/: performance 99/98/99, accessibility
  100, best practices 100, SEO 92 (robots Content-Signal, known §8).
- **New page:** /learn/price-action/ «پرایس اکشن چیست؟ آموزش پرایس اکشن به زبان ساده در ارز دیجیتال» (TOPIC_MAP #4, P1).
  Evidence: suggest «پرایس اکشن» --deep (چیست، یعنی چه/چی، در ارز دیجیتال، کلاسیک، ict چیست، rtm، چند سبک دارد، فرق با تحلیل
  تکنیکال/ict/اسمارت مانی، به زبان ساده، صفر تا صد). Dropped: teachers' names, pdf/book, «بورس ایران». Covers: meaning + market-
  stall example, what it reads (candles, swings, support/resistance, volume), market structure (table HH/HL, LH/LL, range;
  break of structure; role reversal), pin bar / engulfing / inside bar / doji, styles table classic vs RTM vs ICT/smart money,
  price action vs indicators table, a 5-step worked example with no price, mistakes, 6 FAQ. Kept off the reserved longform
  topics (technical-analysis, chart-patterns, fibonacci, moving-average, rsi-indicator): no H2 on them. Sources: CME Group
  «Chart Types: candlestick, line, bar», CME Group «Support and Resistance». Glossary: + price-action, market-structure, pin-bar.
- **Changes (link additions; no `updated:`):**
  - /learn/crypto-signal/ «تحلیل تکنیکال» bullet: +1 sentence → /learn/price-action/ (exp-02).
  - /learn/pump-and-dump/ «اندیکاتوری نیست…» paragraph: +1 sentence → /learn/price-action/ (exp-02).
  - /learn/margin-trading/ worked example: +1 sentence (where a stop goes on the chart) → /learn/price-action/ (exp-02).
  - /learn/crypto-wallet/ after the two habits: +1 sentence → /learn/wallet-security-mistakes/ (0 links in; exp-03).
  - /learn/usdt-networks/ memo sentence: «تون» → «[تون (TON)](/learn/toncoin/)» (0 links in; exp-04).
  - /learn/bitcoin/ «بیت‌کوین چیست؟» section: +1 sentence → /learn/bitcoin-history/ (exp-05).
  - Not touched: the exchange pages (open exps 2026-11-27-02/03 until 2026-12-11); usdt-networks only got a link (its 1 click).
- **New cluster found:** #43 smart-money (suggest evidence above), candidate.
- **Index requests first:** /learn/price-action/, /learn/toncoin/, /.
- **Measure (2026-12-14):** exp-2026-11-30-01…05: price-action indexed and its queries; wallet-security-mistakes, toncoin,
  bitcoin-history inspections. First earlier judgements fall due 2026-12-06 (exp-2026-11-22-*).

## 2026-12-01 — the daily session (F-0337)
- **Yesterday (applied.json):** 2026-11-30 (W-001372) done: /learn/price-action/ live, nothing left out, IndexNow 200,
  sitemap submitted; «Request indexing»: all 5 requested (price-action, bitcoin, crypto-wallet, margin-trading, usdt-networks).
- **Data (Search Console, 28 days to the 2026-11-30 export):** unchanged (35 impressions, 1 click, CTR 2.9%, position 42.7).
  Daily rows 2026-11-22…28 all 0 (GSC lag). Pages 28d: /exchanges/lbank/ 14 (59.3), usdt-networks 7, 1 click (6.4), ourbit 6
  (46.3), weex 3, halving 2 (26), glossary 2, /exchanges/ 2, hash 1 (2). No striking-distance or CTR row. Experiments due: 0
  (first due 2026-12-06). Index: 31 of 51 seen on Google (pages.txt 27 Nov: 31 indexed, 19 not indexed: 9 robots /go/, 6
  crawled-not-indexed, 4 discovered). Content links in = 0: mt-gox (+ 5 news lessons). Indexing phase.
- **Health:** build + audit 0 errors / 0 warnings (51 pages, 52 with today's); live_check all ok (pages, /vip/ dated ۶ آذر ۱۴۰۵,
  /go/vip-*, robots); Lighthouse mobile /exchanges/lbank/, /learn/price-action/, /vip/: performance 100/97/98, accessibility
  100, best practices 100, SEO 92 (robots Content-Signal, known §8).
- **New page:** /learn/crypto-for-beginners/ «آموزش ارز دیجیتال از صفر تا صد؛ نقشه راه شروع برای مبتدی‌ها» (TOPIC_MAP #3, P1).
  Evidence: suggest «آموزش ارز دیجیتال از صفر» --deep 15 completions (از صفر تا صد، رایگان، ترید، با گوشی، خرید و فروش) +
  «شروع ارز دیجیتال» 9 (چقدر سرمایه لازم است، ساعت شروع بازار به وقت ایران، برای شروع چه باید کرد) + «ارز دیجیتال را از کجا
  شروع کنم». Covers: 4-stage learning roadmap table, 5 safe mobile-first steps, Spot vs Futures/trading table, worked 10 USDT
  beginner cycle (no fiat prices), common week-1 mistakes, 6 FAQ (capital/satoshis, 24/7 + 03:30 Tehran daily close, free
  learning, wallet vs exchange first, mobile-only, crypto vs stock market). Sources: bitcoin.org/fa/getting-started,
  ethereum.org/learn/. Links out to cornerstones + unindexed (trust-wallet-guide, wallet-security-mistakes, spot-vs-futures).
- **Changes (link additions; no `updated:`):**
  - /learn/cold-wallet/ FAQ «کیف‌پول سرد با حساب صرافی چه فرقی دارد؟»: +1 sentence → /learn/mt-gox/ (0 links in, not on Google; exp-02).
  - /learn/crypto-wallet/ FAQ «تراست ولت کیف‌پول سرد است یا گرم؟»: +1 sentence → /learn/trust-wallet-guide/ (not on Google; exp-03).
  - /learn/cryptocurrency/ «از کجا ادامه بدهم؟», /learn/how-to-buy-crypto/ intro, /learn/bitcoin/ FAQ: +1 link each → /learn/crypto-for-beginners/ (exp-01).
- **Index requests first:** /learn/crypto-for-beginners/, /learn/mt-gox/, /.
- **Measure (2026-12-15):** exp-2026-12-01-01…03: crypto-for-beginners indexed and its queries; mt-gox and trust-wallet-guide inspections.

## 2026-12-02 — the daily session (F-0360)
- **Yesterday (applied.json):** 2026-12-01 (W-001415) done: /learn/crypto-for-beginners/ live, nothing left out, IndexNow 200,
  sitemap submitted; «Request indexing»: all 4 requested (crypto-for-beginners, cold-wallet, cryptocurrency, how-to-buy-crypto).
- **Read errors today:** gsc_pages and gsc_inspect /learn/kyc/ timed out (pages.txt not refreshed; kyc inspection stale).
- **Data (Search Console, 28 days to the 2026-12-01 export):** 36 impressions, 1 click, CTR 2.8%, position 41.8. Daily rows
  2026-11-22…28 all 0; 2026-11-29: 1 impression (position 10). 7-day queries: only «lbank site:play.google.com» 1 (pos 10).
  Pages 28d: /exchanges/lbank/ 15 (56.0), usdt-networks 7, 1 click (6.4), ourbit 6 (46.3), weex 3, halving 2 (26), glossary 2,
  /exchanges/ 2, hash 1 (2). No striking-distance or CTR row; no new queries. Experiments due: 0 (first 2026-12-06).
  Index: 31 of 54 seen on Google; not on Google includes /, market-cap, crypto-for-beginners, price-action, block-explorer-guide,
  margin-trading, pump-and-dump, spot-vs-futures. Content links in = 0: market-cap, block-explorer-guide (+ 5 news lessons).
  Indexing phase.
- **Health:** build + audit 0 errors / 0 warnings (54 pages, 55 with today's); live_check all ok (pages, /vip/ dated ۹ آذر ۱۴۰۵,
  /go/vip-*, robots); Lighthouse mobile /exchanges/lbank/, /learn/crypto-for-beginners/, /vip/: performance 96/98/99,
  accessibility 100, best practices 100, SEO 92 (robots Content-Signal, known §8).
- **New page:** /learn/open-interest/ «اوپن اینترست چیست؟ معنی Open Interest در ارز دیجیتال و روش خواندن نمودار آن» (TOPIC_MAP #10,
  P1). Evidence: suggest «اوپن اینترست» --deep 7 (چیه، به چه معناست، به چه چیزی اشاره دارد، اندیکاتور، نمودار، اپن اینترست) +
  «open interest» 9 (چیست، crypto، chart، btc، indicator). Rejected today: altseason (#8: 0 completions), bitcoin-etf (#9: 3
  completions, kept for a later day). Top Persian results (wallex, bit24, ramzarz) are 2024 posts framing OI as a price-prediction
  tool. Ours: CFTC definition, the 4-case open/close table, a worked 4-trade count (volume 25 vs OI 9), OI vs volume vs market cap
  table, price × OI reading table (as common readings, not rules), TradingView path + aggregated/single and the unit trap (USD OI
  moves with price), leverage and liquidation cascades, mistakes, 6 FAQ. Funding rate and long/short stay one sentence each
  (longform #53, #78 reserved). Sources: CFTC Glossary, TradingView Help «Understanding crypto open interest» (CME blocks fetches).
  Glossary: + open-interest.
- **Changes (link additions; no `updated:`):**
  - /learn/margin-trading/ «سطح مارجین و کال مارجین» paragraph: +1 sentence (liquidations drop OI) → /learn/open-interest/ (exp-01).
  - /learn/price-action/ «حجم معامله‌ها»: +1 sentence → /learn/open-interest/ (exp-01).
  - /learn/crypto-signal/ «تحلیل تکنیکال» bullet: +1 sentence → /learn/open-interest/ (exp-01).
  - /learn/tether/ «دامیننس تتر» FAQ: «ارزش بازار» /glossary/#market-cap → /learn/market-cap/ (0 links in, not on Google; exp-02).
  - /learn/pump-and-dump/ warning-signs list: «ارزش بازار کوچک» → /learn/market-cap/ (exp-02).
  - /learn/usdt-networks/ FAQ «اگر تتر را با شبکه‌ی اشتباه بفرستم»: +1 sentence (TxID) → /learn/block-explorer-guide/ (0 in; exp-03).
- **Index requests first:** /learn/open-interest/, /learn/market-cap/, /learn/block-explorer-guide/.
- **Measure (2026-12-16):** exp-2026-12-02-01…03: open-interest indexed and its queries; market-cap and block-explorer-guide
  inspections. First judgements fall due 2026-12-06 (exp-2026-11-22-*).

## 2026-12-03 — the daily session (F-0389)
- **Yesterday (applied.json):** 2026-12-02 (W-001452) done: /learn/open-interest/ live, nothing left out, IndexNow 200, sitemap
  submitted; «Request indexing» open-interest = requested. Read errors today: none.
- **Data (Search Console, 28 days to the 2026-12-02 export):** 36 impressions, 1 click, CTR 2.8%, position 41.8; daily rows
  2026-11-22…28 and 11-30 = 0, 11-29 = 1 (pos 10). No striking-distance or CTR row, no new queries, experiments due 0 (first
  2026-12-06). Index: 31 of 57 seen; not on Google incl. /, cex-vs-dex, open-interest, market-cap, crypto-for-beginners,
  decentralized-finance, price-action. Content links in = 0: cex-vs-dex (+5 news). Indexing phase.
- **Health:** build + audit 0 errors / 0 warnings (58 pages with today's); live_check 0 FAIL (/vip/, /go/vip-*, robots);
  Lighthouse mobile /exchanges/lbank/, /learn/open-interest/, /vip/: performance 99/99/100, accessibility 100, best practices
  100, SEO 92 (robots Content-Signal, known §8).
- **New page:** /learn/risk-reward/ «ریسک به ریوارد چیست؟ محاسبه‌ی نسبت ریسک به ریوارد و جدول آن با وین ریت» (TOPIC_MAP #22).
  Evidence: suggest «ریسک به ریوارد» 8, --deep ~60 (چیست، یعنی چه، محاسبه، ۱ به ۲ / ۱ به ۳، بهترین، جدول با وین ریت، در ارز
  دیجیتال، ابزار تریدینگ ویو). Rejected: bitcoin-etf #9 (news lesson holds the keyword; «در ایران» = legal intent), divergence
  #14 (rsi/macd are longform, not live), اسکالپ / قیمت لیکوئید (suggest = cosmetics). Top Persian results (faradars, tabdeal,
  maktabkhooneh) say «۱ به ۳ بهترین است» and mix the formula's direction. Ours: long/short formulas (TradingView Help), a
  1,000-USDT worked trade (1% risk, stop 4%, target 8%, size 250, fees 0.1%/side → real 1:1.86), break-even win-rate table
  1/(1+R) with a 10-trade result column, «best ratio» answered with stop-from-structure, the TradingView reward÷risk trap,
  leverage/fees/slippage in crypto, mistakes, 6 FAQ. Stop-loss, take-profit, risk-management, tradingview-guide stay one
  sentence (reserved). Sources: TradingView Help (Long/Short Position tool), CFTC Glossary (Stop Order); CME blocks fetches.
  Glossary: + risk-reward, win-rate.
- **Changes (link additions; no `updated:`):**
  - /learn/crypto-signal/ «کارنامه» win-rate table paragraph: +1 sentence → /learn/risk-reward/ (exp-01).
  - /learn/margin-trading/ stop-loss paragraph (cross/isolated example): +1 sentence → /learn/risk-reward/ (exp-01).
  - /learn/price-action/ pin-bar «برنامه» step: +1 sentence → /learn/risk-reward/ (exp-01).
  - /learn/how-to-buy-crypto/ «صرافی متمرکز» paragraph: +1 sentence → /learn/cex-vs-dex/ (0 links in, not on Google; exp-02).
  - /learn/ethereum/ «دیفای» bullet: +1 sentence → /learn/decentralized-finance/ (not on Google; exp-03).
- **Index requests first:** /learn/risk-reward/, /learn/cex-vs-dex/, /learn/decentralized-finance/.
- **Measure (2026-12-17):** exp-2026-12-03-01…03. First judgements due 2026-12-06 (exp-2026-11-22-*).
- **For a later day:** bitcoin-etf needs the news lesson's `keyword` moved off «ای تی اف بیت کوین» (a content/auto file:
  the hub's); divergence after rsi-indicator/macd go live.

## 2026-12-05 — the daily session (F-0448)
- **Yesterday (applied.json):** 2026-12-04 (W-001542) **blocked**: «the phone review found -1 problem(s)» (the hub's reviewer
  returned -1, i.e. it did not run to a count; nothing of 12-04 applied, its new page unknown here). 2026-12-03 (W-001491):
  applied and committed but **deployed: false**, /learn/risk-reward/ live: false (404 today), «Request indexing» failed.
  The live sitemap still has 58 URLs, newest lastmod 2026-12-02: no deploy since 12-02. Read errors today: none.
- **Data (Search Console, 28 days to the 2026-12-04 export):** 36 impressions, 1 click, CTR 2.8%, position 41.8; daily rows
  2026-11-22…12-02 = 0 except 11-29 = 1. Week 11-26…12-02: 1 impression, 0 clicks (week 11-19…11-25: 30 impressions,
  1 click; the referral queries lbank/ourbit/weex fell to 0 in the 7-day export).
  No striking-distance or CTR row, no new queries, experiments due 0 (first 2026-12-06). Index: 31 of 58 seen; not on
  Google incl. the home page / (inspected 12-01), technical-analysis, price-action, open-interest. Indexing phase.
- **Health:** build + audit 0 errors / 0 warnings (67 pages with today's: 58 live + risk-reward + market-vs-limit-order +
  7 /topics/ pages, none deployed yet); live_check 0 FAIL (/vip/, /go/vip-*, robots); Lighthouse mobile /exchanges/lbank/
  98/100/100/92, /vip/ 98/100/100/92 (robots Content-Signal, known §8); /learn/risk-reward/ = 404 (not deployed).
- **New page:** /learn/bollinger-bands/ «باند بولینگر چیست؟ آموزش اندیکاتور بولینگر باند، تنظیمات و فشردگی آن» (TOPIC_MAP
  #12). Evidence: suggest «باند بولینگر» 9/9 on-topic, --deep 30 (چیست، تنظیمات، فشردگی، و rsi، و مکدی، تریدینگ ویو، اسکالپ،
  استراتژی، سیگنال). Compared today: ایچیموکو / اسمارت مانی / امواج الیوت (suggest dominated by teachers, pdf, courses),
  خط روند (phone-number noise), استاپ لیمیت (exchange-brand how-tos), کانال سیگنال (platform/brand names). Ours: 2,264 words,
  the temperature example (mean 20, sd 2 vs 4 → %b and BandWidth table), Bollinger's own settings table (10/1.9, 20/2,
  50/2.1), tag ≠ signal / walking the band / close outside = continuation (rules 6–8), «~90% not 95%» (rule 14), squeeze,
  %b, RSI+MACD = two momentum (rule 4) → pair with volume or open interest, TradingView steps, crypto 24/7 window, mistakes,
  6 FAQ. RSI and moving average stay one sentence (longform #34, #28). Sources: bollingerbands.com rules, TradingView Help.
  Glossary: + bollinger-bands, volatility, standard-deviation.
- **Changes (link additions; no `updated:`):**
  - /learn/crypto-signal/ «تحلیل تکنیکال» bullet: +1 sentence → /learn/bollinger-bands/ (exp-01).
  - /learn/price-action/ «پرایس اکشن یا اندیکاتور؟» paragraph: +1 sentence → /learn/bollinger-bands/ (exp-01).
  - /learn/risk-reward/ «حد ضرر را نمودار تعیین می‌کند» bullet: +1 sentence → /learn/bollinger-bands/ (exp-01).
  - /learn/open-interest/ «خواندن آن کنار قیمت» last paragraph: +1 clause → /learn/technical-analysis/ (1 lesson link in,
    not on Google; exp-02).
  - /learn/how-to-buy-crypto/ under the market/limit table: +1 sentence → /learn/market-vs-limit-order/ (0 links in, dated
    12-04, not live yet; exp-03).
- **Index requests first:** /learn/bollinger-bands/, /learn/risk-reward/ (never deployed), / (home page not on Google).
- **Measure (2026-12-19):** exp-2026-12-05-01…03. First judgements due 2026-12-06 (exp-2026-11-22-*).
- **For the hub:** two days without a deploy (12-03 deployed:false, 12-04 review -1). If today's package is refused for
  the same reason, the cause is in the hub's deploy/review step, not in content (our build + audit + review are clean).

## 2026-12-06 — the daily session (F-0471)
- **Yesterday (applied.json):** 2026-12-05 (W-001579) status done, 11 files applied, commit 273e66b, but **deployed: false**:
  /learn/bollinger-bands/ live false, «Request indexing» failed (step 10 wait TimeoutError 180 s). Same as 12-03
  (W-001491). 12-04 (W-001542) blocked «review -1». Live today: sitemap 58 URLs, newest lastmod 2026-12-02; 404 for
  risk-reward, bollinger-bands, market-vs-limit-order, /topics/basics/. **No deploy since 2026-12-02** (the hub's deploy
  step). Read errors today: none.
- **Data (Search Console, 28 days to the 2026-12-05 export):** 36 impressions, 1 click, CTR 2.8%, position 41.8; daily
  rows 11-22…12-03 = 0 except 11-29 = 1. No striking-distance or CTR row, no new queries. Index: 31 of 58 seen;
  Search Console page report (30/11): not indexed 19 (robots 9 = /go/ hops, crawled-not-indexed 6, discovered 4).
  Indexing phase.
- **Experiments judged (due 2026-12-06):** exp-2026-11-22-01…05 all **keep** (too little data, under 50 impressions).
  Index since: referral-code, metamask-guide, tether-reserves-sp-warning now on Google; bitcoin-mining and coin-vs-token
  still crawled-not-indexed → next time links from strong indexed pages, not more words.
- **Health:** build + audit 0 errors / 0 warnings (69 pages with today's); live_check 0 FAIL (/vip/, /go/vip-*, robots);
  Lighthouse mobile /exchanges/lbank/ 99/100/100/92, /learn/open-interest/ 99/100/100/92, /vip/ 97/100/100/92
  (robots Content-Signal, known §8).
- **New page:** /learn/stablecoin-depeg/ «دی‌پگ شدن چیست؟ معنی دی‌پگ استیبل‌کوین و تتر به زبان ساده» (TOPIC_MAP #23).
  Evidence: suggest «دی پگ» 8/9 on-topic, --deep 14 (چیست، یعنی چه، به چه معناست، به چه وضعیتی گفته میشود، دی پگ
  شدن تتر). Rejected today: کانال سیگنال (platform/brand names), قیمت لیکوئید (cosmetics), لایه یک (0), ارز دیجیتال یا
  بورس (2), صرافی ارز دیجیتال چیست (brands/best), پلن معاملاتی (teachers/pdf), هانی پات (cyber-security mix).
  Top Persian results define the word only; ours: the token-booth example, the two conditions of a real depeg, both
  directions (premium), primary vs secondary market (Fed note), Tether's 100,000-USD minimum and fee → an arbitrage
  table (why small gaps stay), causes, a three-type table, USDC in Esfand 1401 (Circle: 3.3B at SVB, ~8%; Fed: DAI
  followed, USDT premium), «تتر به تومان ≠ دی‌پگ» table, four checks, 6 FAQ. 2,031 words, no price numbers. UST one
  sentence (terra-luna-collapse is a long video's). Glossary: + peg, depeg, arbitrage.
- **Changes (link additions; no `updated:`):**
  - /learn/stablecoin/ «پگ چطور سر جایش می‌ماند» depeg line: +1 sentence → /learn/stablecoin-depeg/ (exp-01).
  - /learn/usdc/ SVB paragraph: +1 clause → /learn/stablecoin-depeg/ (exp-01).
  - /learn/tether/ «پشتوانه تتر چیست؟» last paragraph: +1 sentence → /learn/stablecoin-depeg/ (exp-01).
  - /learn/cold-wallet/ after «عادت‌های خوب» list: +1 sentence → /learn/wallet-security-mistakes/ (not on Google; exp-02).
  - /learn/crypto-wallet/ «ارسال» paragraph: +1 sentence → /learn/block-explorer-guide/ (not on Google; exp-03).
- **Index requests first:** /learn/stablecoin-depeg/, /learn/bollinger-bands/, /learn/risk-reward/ (never deployed).
- **Measure (2026-12-20):** exp-2026-12-06-01…03; exp-2026-11-22-* again at +28 with impressions.
- **For the hub:** three packages (12-03, 12-05, and 12-04 refused) never reached the live site; the cause is the hub's
  deploy/review step, not content (our build + audit + review are clean).

## 2026-12-08 — the daily session (F-0555)
- **Yesterday (applied.json):** 2026-12-07 (W-001722) **blocked**: «the phone review found -1 problem(s)» (the hub's
  reviewer did not run to a count, as on 12-04 and 11-21); nothing of 12-07 applied, its new page unknown here.
  2026-12-06 (W-001644) done and **deployed**: /learn/stablecoin-depeg/ live, «Request indexing» requested; that deploy
  also carried risk-reward and bollinger-bands (live sitemap 71 URLs). Read errors today: none.
- **Data (Search Console, 28 days to the 2026-12-07 export):** 36 impressions, 1 click, CTR 2.8%, position 41.8; daily
  rows 11-22…12-05 = 0 except 11-29 = 1. Week over week: only «lbank site:play.google.com» 0 → 1. No striking-distance
  or CTR row, no new queries, experiments due 0. Index: 31 of 71 on Google; the sitemap last read by Google 2026-11-25
  (37 discovered). /learn/order-book/ = 0 content links in, not on Google. Indexing phase.
- **Health:** build + audit 0 errors / 0 warnings (72 pages with today's); live_check 0 FAIL (/vip/ record ۱۳ آذر,
  /go/vip-*, robots); Lighthouse mobile /exchanges/lbank/ 95/100/100/100, /learn/stablecoin-depeg/ 93/100/100/100,
  /vip/ 90/100/100/100 (SEO 100: the robots Content-Signal finding is gone).
- **New page:** /learn/leverage/ «لوریج چیست و لیکویید شدن یعنی چه؟ اهرم در ترید ارز دیجیتال به زبان ساده»
  (PAGE_PLAN §5 #7, reel idea 29 → `idea: 29`, the reel joins it; TOPIC_MAP #44, merges #39 liquidation-price).
  Evidence: suggest «لیکویید شدن» 9/9, --deep ~60 on-topic (یعنی چی، در ارز دیجیتال، در اسپات، در فیوچرز، در چه نسبت
  تعهدی، قیمت، فرمول، جلوگیری، بعد از لیکویید شدن چه کنیم); «لوریج» 9 + --deep (در ترید، ۱۰ / ۲۰ یعنی چه، بهترین برای
  مبتدی ها، جدول لوریج). Rejected today: اسکالپ (cosmetics), ایچیموکو / اسمارت مانی (teachers, pdf), رول آپ (banners),
  لایه یک (noise), استاپ لیمیت / تریلینگ استاپ (exchange brands), اسپرد (forex), آلت سیزن (0 again).
  Ours: the cloth-merchant example (10 own + 90 borrowed), leverage ≠ more profit at the same size, a leverage table
  2x…100x (size from 100 USDT, P/L per 1%, distance to liquidation with MMR 0.5% assumed: 49.7/19.6/9.5/4.5/1.5/0.5%),
  mark price, Smart Liquidation, clearance fee, insurance fund and ADL (Binance), isolated formulas long/short
  (EP×(1∓1/L)÷(1∓MMR)), a 100-USDT 10x worked example, spot ≠ liquidation, five habits, «best leverage» answered with
  stop vs liquidation distance, mistakes, 6 FAQ. 2,375 words, no price numbers. Margin modes stay in margin-trading
  (one paragraph + link). Sources: Binance Futures Liquidation Protocols, Binance liquidation-price FAQ.
- **Changes (link additions; no `updated:`):**
  - /learn/margin-trading/ «مارجین در ترید یعنی چه» 2nd paragraph: +1 sentence → /learn/leverage/ (exp-01).
  - /learn/risk-reward/ «اهرم نسبت را عوض نمی‌کند» paragraph: +1 sentence → /learn/leverage/ (exp-01).
  - /learn/open-interest/ «اوپن اینترست، اهرم و لیکویید شدن» paragraph: +1 sentence → /learn/leverage/ (exp-01).
  - /learn/how-to-buy-crypto/ (on Google) under the market/limit table: +1 sentence → /learn/order-book/ (0 links in,
    not on Google; exp-02).
- **Index requests first:** /learn/leverage/, /learn/order-book/, /learn/margin-trading/.
- **Measure (2026-12-22):** exp-2026-12-08-01…02.
- **For a later day:** swing-trading (suggest 10/10 + 7/7) and stochastic (7/7) are the strongest open clusters.
- **For the hub:** the -1 review blocked 2 of the last 5 days (12-04, 12-07) with clean content; today's package
  touches 5 lessons + seo/auto only (few pages for the phone review).

## 2026-12-09 — the daily session (F-0575)
- **Yesterday (applied.json):** 2026-12-08 (W-001783) done and **deployed**: 10 files applied, /learn/leverage/ live,
  IndexNow 200, «Request indexing» requested for leverage, /glossary/, risk-reward. Nothing left out. Read errors today: none.
- **Data (Search Console, 28 days to the 2026-12-08 export):** 36 impressions, 1 click, CTR 2.8%, position 41.8; daily
  rows 11-23…12-06 = 0 except 11-29 = 1. Week over week: «lbank site:play.google.com» 1 → 0. No striking-distance or
  CTR row, no new queries. Pages: /exchanges/lbank/ 15 (pos 56), /learn/usdt-networks/ 7 (1 click, pos 6.4), ourbit 6,
  weex 3, bitcoin-halving 2 (26), glossary 2 (48.5), /exchanges/ 2, hash 1 (2). Index: 31 of 75 on Google; the home page
  still not on Google (inspected 12-07); sitemap last read by Google 2026-11-25 (37 discovered); page report 04/12:
  indexed 31, not indexed 19 (robots 9 = /go/, crawled-not-indexed 6, discovered 4). Indexing phase.
- **Health:** build + audit 0 errors / 0 warnings (76 pages with today's); live_check 0 FAIL (/vip/ record ۱۳ آذر ۱۴۰۵,
  /go/vip-*, robots); Lighthouse mobile /exchanges/lbank/ 98/100/100/100, /learn/leverage/ 96/100/100/100,
  /vip/ 98/100/100/100.
- **Experiments judged (due 2026-12-08):** exp-2026-11-24-01…04 all **keep** (too little data, under 50 impressions).
  Index since: crypto-signal and blackrock-ibit-outflows now on Google; smart-contract still crawled-not-indexed (12 links
  in, last crawl 11-20: waits for a recrawl, not more links); glossary 1 → 2 impressions, position 88 → 48.5.
- **New page:** /learn/swing-trading/ «سوئینگ تریدینگ چیست و سوئینگ تریدر کیست؟ نوسان‌گیری چندروزه در ارز دیجیتال
  به زبان ساده» (TOPIC_MAP #19). Evidence: suggest «سوئینگ ترید» 10/10, «سوئینگ تریدینگ» 7/7, --deep: سوئینگ تریدر
  کیست/یعنی چه، سوئینگ در ترید/ارز دیجیتال، سوئینگ های و سوئینگ لو، سوئینگ پوینت، ماژور و مینور، سوئینگ گیری.
  Top Persian results (nobitex 1405, arzdigital 1403, bitpin 1400…) skip funding, the 24/7 market, how a swing point is
  confirmed, stop placement and position sizing. Ours: the hiking-trail example, swing high/low by the left/right-candle
  rule (TradingView Pivot Points High Low) and why it confirms late, major/minor, a style table (scalp/day/swing/long
  term), crypto differences (24/7; Binance funding every 8 h at 00/08/16 UTC = 03:30/11:30/19:30 Tehran, who pays, a
  10-day hold = 30 fundings, hypothetical 0.01% on 1,000 USDT = 3 USDT; leverage vs multi-day pullbacks), three
  strategy frames (pullback, range, breakout + Bollinger squeeze), a worked sizing example (1,000 USDT, 1% risk, 4% stop
  → 250 USDT, 8% target → 1:2, 5x → 50 margin, liquidation ~20% away), six mistakes, 6 FAQ. 2,357 words, no price
  numbers. Sources: Binance Academy swing trading (updated 2026-07-06), Binance funding FAQ, TradingView pivot help.
  Rejected today: واگرایی (9/9, but rsi/macd are long videos not yet live; next), سبک های معاملاتی (a hub over #18-20,
  on hold #45), اسکالپینگ/دی تریدینگ (rows in today's table; own pages later), خط روند / حمایت و مقاومت (gold, SIM noise).
  Glossary: + swing-trading, swing-point, funding-rate.
- **Changes (link additions; no `updated:`):**
  - /learn/crypto-signal/ signal-duration paragraph: +1 sentence → /learn/swing-trading/ (exp-01).
  - /learn/price-action/ «سقف‌ها و کف‌ها»: +1 sentence → /learn/swing-trading/ (exp-01).
  - /learn/risk-reward/ «بهترین ریسک به ریوارد» take-profit bullet: +1 sentence → /learn/swing-trading/ (exp-01).
  - /learn/usdt-networks/ (on Google, the site's only click) fee bullet: +1 sentence → /learn/network-fee/ (0 links in,
    not on Google; exp-02).
  - /learn/bitcoin/ (on Google) «استخراج» section: +1 sentence → /learn/bitcoin-energy/ (0 links in, not on Google; exp-03).
- **Index requests first:** /learn/swing-trading/, /learn/network-fee/, /learn/bitcoin-energy/.
- **Measure (2026-12-23):** exp-2026-12-09-01…03; exp-2026-11-24-* again at +28 (2026-12-22).
- **For a later day:** divergence (#14, 9/9) once rsi-indicator is live, else as its own page linking swing-trading;
  stochastic (#17, 7/7); scalping (#18) and day-trading (#20), then the #45 hub. Still 0 content links in: nft, xrp and
  the news lessons (bitcoin-quantum-security-plan, brazil-b3-stablecoin, south-korea-bank-stablecoin-bill …).

## 2026-12-13 — the daily session (F-0673)

- **Latest outcome in applied.json:** 2026-12-10, W-001848, deployed /learn/divergence/. 10 files applied, none left out;
  IndexNow 200, sitemap submitted. Google indexing requests accepted for divergence, blockchain and swing-trading.
  The swing-trading request failed on 12-09; the 12-10 retry was accepted. No entries for 12-11 or 12-12. Input read errors: 0.
- **Data:** 28-day export 2026-12-12: 36 impressions, 1 click, 2.8% CTR, average position 41.8.
  Dec 9 → 10: 0 → 0 clicks and impressions. 7-day query export: lbank site:play.google.com 1 → 0,
  no new queries. No matching striking-distance queries or CTR gaps under kit thresholds. LBank leads with 15
  impressions, and usdt-networks has the only click (7 impressions). URL inspection: 36/79 indexed. The separate
  Pages snapshot dated 12-07 reports 31 indexed and 19 unindexed (9 robots exclusion, 6 crawled, 4 discovered).
  Google last read the sitemap on 11-25 (37 discovered), separately from the latest submission. Home is reachable (200,
  self-canonical) and last inspected as not indexed (12-07); current sample is too thin for title experiments.
- **16 judgements due (11-26 through 11-29): keep, too little data.** LBank page 14 → 15 impressions,
  Ourbit 6 → 6, bitcoin-halving 2 → 2, USDT networks 7 → 7 (1 click both windows), other experiments had no
  reported page rows. USDC, Proof of Stake and KYC currently indexed; Trust Wallet, pump-and-dump, spot-vs-futures,
  fear-and-greed news, coin-vs-token and margin-trading still not indexed in the provided inspections.
  No causal lift claimed. Each experiment has its own +28-day recheck (12-24 through 12-27).
- **New lesson /learn/bitcoin-etf/, TOPIC_MAP #9:** main intent «etf بیت کوین چیست». The mixed seed returned 9 base
  and 16 distinct expanded suggestions; the full Persian seed returned 0. Educational coverage: share vs transferable
  BTC, spot and dated futures, asset value vs transaction price (worked percentage and timing example), order hours,
  rolls, secondary-market volume vs creation/redemption (worked share example), 5 FAQs. Primary sources: iShares IBIT,
  ProShares BITO and CFTC futures primer. No new cluster promoted without evidence. The article distinguishes the
  evergreen intent from the historical IBIT outflow news (before: the news metadata and H2 targeted the ETF definition).
- **Existing pages changed:**
  - /learn/bitcoin/: keys subsection previously ended after explaining addresses; added a link to the new ETF lesson
    when describing what the reader receives with direct ownership (exp-02, indexed source).
  - /learn/blackrock-ibit-outflows-end-2026-11/: generic ETF keyword/H2 and flow explanation → news-specific metadata,
    H2, step and FAQs focused on IBIT and net basket creations/redemptions; added prospectus citation and link to the
    evergreen lesson; updated the review date for this substantive correction (exp-03).
  - /learn/blockchain/: examples section previously had zero links to /learn/nft/; added one editorial link to the
    token-ownership example. Target had zero incoming editorial links and was not on Google (12-08) (exp-04).
  - /glossary/: added definitions of Bitcoin ETF and NAV; the ETF term's slug points to the new lesson (exp-05).
- **Index queue priorities:** the ETF lesson, NFT, and refreshed IBIT news. Measurements 12-27 and 01-10:
  URL inspection and crawl date, page/query impressions and position, clicks and CTR once sample is adequate.
- **Health:** live-check 0 failures and six VIP redirect hops validated without following the tracker. Lighthouse mobile
  LBank 94/100/100/100, divergence and VIP 98/100/100/100; no SEO failures. Full local site build and SEO audit:
  80 pages, 0 errors, 0 warnings.

## 2026-12-14 — the daily session (F-0763)

- **Previous outcome (applied.json, 2026-12-13, W-002070):** all 9 files applied; none left out. Bitcoin ETF live, IndexNow sent by the site sync, sitemap submitted. Google accepted requests for the ETF lesson and the IBIT news page. The 12-13 URL inspection already showed Bitcoin ETF indexed. Input errors: 0.
- **Data:** 28-day export 12-13: 36 impressions, 1 click, 2.8% CTR, average position 41.8. Week 12-05–11: 0 impressions, 0 clicks vs 1 and 0 the prior week. The reported day-over-day rows 12-10 and 12-11 were both zero. No new queries, no eligible striking-distance or CTR rows. USDT networks had 7 impressions and the only click; LBank had 15 impressions. Inspection: 37/80 indexed. Separately, the 12-07 Pages snapshot reported 31 indexed and 19 not indexed (9 robots exclusions, 6 crawled, 4 discovered); the sitemap export last-read date was 11-25. Home returned 200 but its most recent inspection (12-07) did not show it on Google.
- **Experiments due on the order date:** exp-2026-11-30-01 through -05 all kept. The same-day digest CLI uses the actual date (12-13), so these were evaluated against the order date (12-14). Price action (two experiments), wallet-security mistakes, TON and Bitcoin history had no page rows and were still unavailable in the index at their 12-10/11 inspections. The 28-day property total of 36 is below 50 impressions. No effect claimed; 12-28 recheck. The earlier network-fee link experiment is still open; the USDT article already has its link.
- **New lesson /learn/testnet/ (TOPIC_MAP #33):** definition and first practice transfer. Exact query «تست نت چیست», related «شبکه تست نت»، «تست نت ارز دیجیتال»، «فاست تست نت»، plus the testnet-airdrop FAQ. The plain root is mostly ISP speed tests (9 base suggestions; 103 distinct expanded suggestions, filtered by intent). The exact question returned 1 extension «ایردراپ تست نت چیست»; the exact comparison seed returned 0 direct suggestions. Separate from all live and longform topics. Stop-limit was already covered by the order-types lesson; no duplicate built. The beginner article distinguishes same Ethereum address and separate ledgers, shows fee vs amount with a fictional worked receipt, and explains how to check for pending, failed, successful or missing transactions. Primary sources: ethereum.org Networks and Transactions, MetaMask View Testnets. The more recent EF Hoodi reschedule also confirms October Sepolia activation. Seven lesson links plus the Mainnet glossary anchor; five FAQ entries, and a generated site sharing card.
- **Existing pages (one intervention per page):**
  - /learn/blockchain/ ledger examples previously ended with public visibility; added «تمرین انتقال روی شبکهٔ آزمایشی» → /learn/testnet/ (exp-02). Source indexed on 12-11, no page performance row.
  - /learn/crypto-wallet/ receive/send previously went straight to address/network habits; inserted one practice sentence with «ارسال و دریافت در تست‌نت اتریوم» → /learn/testnet/ (exp-03). Source indexed on 12-12, no page performance row.
  - /learn/usdt-networks/ native coin for BNB Smart Chain: plain BNB → «ارز بومی BNB» linked to /learn/bnb/ (exp-04). Source indexed on 12-11, 7 impressions, 1 click, position 6.4; target previously had no incoming editorial lesson link, was not on Google on 12-10 and its 12-11 request was accepted.
  - /glossary/ added Testnet, Mainnet and Testnet faucet definitions (exp-05). Glossary indexed on 12-08, 2 impressions and 0 clicks in the 28-day export.
- **Measure:** 2026-12-28 check each source/target's index state and crawl date, and 2027-01-11 compare query and page impressions, clicks, position and CTR if the sample supports it. Index-first: /learn/testnet/, /learn/usdt-networks/, /learn/crypto-wallet/. Keep BNB on the observation list after its recent request.
- **Checks:** live check passed incl. the six first-leg VIP redirects and robots; BNB returns 200. Lighthouse mobile performance / accessibility / best practices / SEO: LBank 98/100/100/100, ETF 97/100/100/100, VIP 98/100/100/100. TradeYar's public page matched the membership terms. One Sepolia explorer restricted direct access; Blockscout's public page opened. Site audit passed at 81 pages, 0 errors and 0 warnings. Six URLs reviewed in light and dark at 390, 920 and 1440 px, 390 screenshot parts, 0 unresolved findings after correcting the new lesson's ordered list. FAQ interaction, visible/source FAQ parity, the table width, and the generated sharing card passed locally. The offline review loads no external video embeds.

## 2026-12-15 — the daily session (F-0780)

- **Previous outcome (applied.json, 2026-12-14):** Testnet deployed and live, all 9 files applied, none left out. IndexNow 200, sitemap submitted. Google added testnet, usdt-networks and crypto-wallet to its priority crawl queue. The 12-14 URL inspection shows testnet indexed. Input errors: 0.
- **Data (28-day export 12-14):** 36 impressions, 1 click, 2.8% CTR and average position 41.8. Dec 11 and 12: 0 impressions and clicks on both days. Seven-day query rows were empty, vs one impression for the LBank Play Store query in the previous export. No new query, eligible striking-distance row or CTR gap. LBank leads with 15 impressions; USDT networks has the only click (7 impressions). URL inspection: 38/82 indexed. Separately, the 12-11 Pages report had 40 indexed and 23 excluded (9 robots, 12 crawled, 2 discovered). Google’s last-read sitemap date in the export is 11-25 (37 discovered), separate from the Dec 14 resubmission. Home still not on Google in the Dec 14 inspection and returns 200 with a self-canonical.
- **Experiments (order date):** keep exp-2026-12-01-01…03; too little data (36 impressions property-wide, no page rows). Crypto for beginners (12-13), Mt. Gox (12-11) and Trust Wallet (12-11) are still absent according to inspections. Trust Wallet shows a Dec 11 crawl. Recheck 12-29. No title experiments.
- **New lesson /learn/stochastic/ (TOPIC_MAP #17):** English and Persian query variants match the same beginner intent. Google Suggest gave 47 distinct completions for the root and 19 for the expanded indicator seed, including unrelated terms that were excluded. The exact question came from the expanded «استوکاستیک چیست» probe. Related evidence for formula, settings, line values, divergence and the RSI variant is in KEYWORDS.json. Existing divergence/Bollinger lessons mention the tool only within their own scope; technical-analysis and the reserved RSI lesson have broader or different intent. Persian results reviewed: Mofid explains basics and divergence, Faradars includes both lines and a worked example but gives mismatched explanations of D, and Bitpin covers settings and types. The new lesson uses first-party formulas, a two-window thermometer example, a reproducible five-value example of both smoothing steps, and a comparison with Stochastic RSI. Sources: TradingView STOCH and STOCH RSI, Fidelity Fast Stochastic. Five FAQs. No unrelated cluster promoted.
- **Changes:** /learn/divergence/ replaced the unsupported relative-speed and failure-rate sentence in its Stochastic paragraph with a description of comparing corresponding points and a link to the new calculation lesson; confirmed that the source page was indexed (12-10), updated review date. /learn/bollinger-bands/ linked the previously unlinked Stochastic mention in the indicator-family bullet (source inspection 12-12: not indexed). /learn/crypto-signal/ added a contextual link in the slippage FAQ to the order-book depth section (source indexed 12-10, target not indexed 12-13). /glossary/ added Stochastic and Stochastic RSI definitions (2 impressions, 0 clicks, position 48.5). No repeated title changes.
- **Measurement:** 12-29 URL inspections and crawl dates for experiments 01–05. 2027-01-12 query/page impressions and position, clicks and CTR only where sample supports judgment. First indexing priorities for the hub: /learn/stochastic/, /learn/order-book/, /learn/divergence/.

## 2026-12-17 — the daily session (F-0816)

- **Latest outcome in applied.json:** the most recent recorded deployed SEO package is 2026-12-15 (W-002469). All 9 files applied, none left out. Stochastic was live, IndexNow 200, sitemap submitted. Google accepted the Stochastic and Crypto Signal requests. There is no 12-16 SEO deployment entry. The 12-16 supplemental requests for Bitcoin Weekly Losing Streak Ends, Cardano, Wallet Transfer Cancellation and Open Interest were accepted. An accepted crawl request is separate from index status. Input read errors: 0.
- **Data:** 28-day export 12-16: 36 impressions, 1 click, 2.8% CTR and average position 41.8. The 12-13 and 12-14 rows were zero for both impressions and clicks; 7-day query rows were empty in both comparisons. No new query, eligible striking-distance row or CTR gap. LBank leads with 15 impressions; USDT Networks has 7 impressions and the only click. Latest URL inspections: 43/88 sitemap URLs on Google. The 12-11 Pages report separately lists 40 indexed and 23 excluded (9 robots, 12 crawled, 2 discovered). Google last read the sitemap on 11-25 in this export (37 discovered), separate from the latest submission. The home page is reachable and self-canonical, and its 12-14 inspection still shows it absent.
- **Experiments due 12-16 and 12-17:** keep exp-2026-12-02-01…03 and exp-2026-12-03-01…03. The 28-day export has no page row for any of the six, with only 36 impressions property-wide. Open Interest, Market Cap, Block Explorer, Risk/Reward, CEX/DEX and DeFi are still not indexed at their most recent inspections (12-12 through 12-15). Recheck 12-30 and 12-31.
- **New lesson /learn/ichimoku/, TOPIC_MAP #13:** Google Suggest collected on 12-16 gave 206 distinct expanded results for the root and 10 extensions of the exact question, with query evidence in KEYWORDS.json. The root output includes unrelated names and course queries. Persian results reviewed: ACTB covers formulas and scenarios, SwapWallet adds a Bitcoin example, and Bourseiness covers the baseline definition. This lesson adds a same-column vs projected-cloud comparison with a worked example, an explicit origin-vs-placement check for Chikou, and counting conventions documented by the R package. It does not duplicate a live or reserved topic. Sources: TradingView, Fidelity and the reference manual of the ichimoku implementation. Five FAQs. Six existing lesson links. No new competitor-derived cluster promoted today.
- **Existing URLs:** /learn/price-action/ previously ended its indicator comparison with Bollinger Bands and Divergence; added a contextual link to the new cloud lesson (exp-02). /learn/stochastic/ previously went directly from its final example into FAQs; added a comparison link to the cloud lesson (exp-03). /learn/how-to-buy-crypto/ previously had no link to /learn/crypto-scams/; added a phishing link beside the registration guidance (exp-04). The source was indexed 12-13, the target was absent 12-16 and had zero incoming editorial links in the input copy. /glossary/ added entries for Ichimoku and Kumo (exp-05; glossary baseline 2 impressions and average position 48.5). Dates for editorial links preserved.
- **Index-first:** /learn/ichimoku/, /learn/crypto-scams/, /learn/price-action/. Measure source/target crawl and index state on 12-31 and compare the available page/query figures on 2027-01-14.

## 2026-12-18 — the daily session (F-0833)

- **Yesterday (applied.json):** 2026-12-17 package W-002588 deployed at 04:46 UTC. All nine files applied, none left out. Ichimoku live, IndexNow 200, sitemap submitted. The requests log records Google accepting Ichimoku, How to Buy Crypto, Home, Crypto Scams and Stop Loss vs Take Profit into its crawl queue. The 12-17 inspection shows Ichimoku indexed, while the latest inspections for Home and Crypto Scams still show absent.
- **Data:** 28-day export 12-17: 35 impressions, 1 click, CTR 2.9%, average position 40.9. Previous export: 36 impressions, 1 click, CTR 2.8%, position 41.8. Daily rows for 12-14 and 12-15 and both compared seven-day query sets have no recorded impressions or clicks. LBank leads with 14 impressions (position 54.9); USDT Networks has 7 and the only click (6.4). No new query, eligible striking-distance row or CTR gap. URL inspections: 45/93 on Google (previous pack 43/88). The separate 12-14 Pages report lists 47 indexed and 22 excluded (9 robots, 11 crawled, 2 discovered). Google last read the sitemap on 11-25 in this export (37 discovered). No input read errors.
- **Experiments:** None due today. Neither the 14-day nor 28-day checkpoint came due. Existing samples are below 50 impressions. No title/description rewrite.
- **New lesson /learn/trend-line/, TOPIC_MAP #16:** Google Suggest on 12-17 returned 156 unique deep root completions and 10 deep exact-question expansions. Retained the definition, drawing, direction, break, pullback and TradingView questions. The raw counts include telecom and off-intent results. Mofid explains market structure and pivot points (2024); Bit24 describes trend lines and drawing (2025); SwapWallet discusses wicks, bodies and chart scales (recent). The new page offers a reproducible three-candle exercise in fictional units, logs crossings separately from the prior swing, and shows how linear and logarithmic scales change the line midpoint. Checked against Fidelity's Trading Strategy Desk and the two corresponding TradingView manuals. Five FAQs and six links to live lessons. Longform and live-topic keys checked. No additional cluster had sufficiently distinct evidence for a new page today.
- **Existing URLs:** /learn/swing-trading/ went directly from the market-structure list into its divergence example; added a line linking swing points to drawing a trend line (exp-02). /learn/divergence/ went directly from the five-rule checklist to confirmation delay; added a link to the distinct use of two points when drawing a price trend line (exp-03). Both source URLs are indexed and neither has a page row in the 28-day export.
- **Existing URLs, continued:** /learn/ichimoku/ had plain text for the simple moving average in its midpoint comparison; linked it to /learn/moving-average/ (exp-04). The source was indexed and the target absent in the 12-17 inspection; neither has a 28-day page row. /glossary/ added stable anchors for trend line and its break (exp-05; baseline 2 impressions, 0 clicks, position 48.5, indexed). Existing article dates and previous substantive revision dates are preserved.
- **Measure:** 2027-01-01 for crawl and index state and early position/CTR; 2027-01-15 for query and page impressions/clicks. The baseline and targets are in experiments 01–05. Index-first for the hub: /learn/trend-line/, /learn/moving-average/, /learn/divergence/.
- **Live checks:** The first kit run got an intermittent connection failure on Basics; the next got failures on Home and Glossary. The three URLs returned 200 with their self-canonicals in focused checks, as did all six outbound lesson targets. VIP was 200, record 25 Azar, its six tracker first hops passed and robots kept /go/ out. Lighthouse mobile (performance/accessibility/best practices/SEO): LBank 95/100/100/100, VIP 98/100/100/100, Address Poisoning 86/100/96/100 on retry after NO_FCP (YouTube embed cookie audit), Ichimoku 95/100/100/100.
- **Local gate:** full build and audit passed at 94 pages, zero errors and warnings. Review of the new lesson, all four changed pages and VIP passed at 390, 920 and 1440 px, in both themes, with 474 screenshot parts and zero findings. Browser checks confirmed RTL, one H1, canonical URLs, the two tables, FAQ disclosure and matching structured data, contextual links and glossary anchors. The final live-check run passed all 12 canonicals, VIP, its tracker first hops and robots. The standard typographic sharing card passed at 1200×630 using the site's existing logo and template.

## 2026-12-19 — the daily session (F-0860)

- **Yesterday (applied.json):** 2026-12-18 package W-002637 deployed at 04:36 UTC. All nine files applied, none left out. Trend Line live, IndexNow 200, sitemap submitted. Google accepted Trend Line and the supplemental Address Poisoning, Ethereum Staking Exit Test, Moving Average and Velocity withdrawal deadline requests. URL inspection of Trend Line on 12-18 confirmed it indexed; Address Poisoning still absent at its latest inspection (12-17).
- **Data:** 28-day export 12-18: 31 impressions, 1 click, CTR 3.2%, average position 40.9. Previous export: 35 impressions, 1 click, CTR 2.9%, position 40.9. Daily rows for 12-15 and 12-16 both zero. Seven-day Chart exports 12-10 through 12-16 and 12-03 through 12-09 both 0 impressions and clicks, no reported query rows. No new query, eligible striking-distance or CTR gap. LBank leads with 13 impressions (58.85); USDT Networks 7 and the only click (6.43). Index: 47/97 sitemap URLs on Google (previous 45/93). The separate 12-14 Pages report has 47 indexed and 22 excluded (9 robots, 11 crawled, 2 discovered). Google last read sitemap 11-25 (37 discovered). Input errors zero. In 28-day exports compared week-on-week, Ourbit referral query moved 46.33 to 44.0, just 6 to 4 impressions; no proven gain.
- **Experiments due on order date:** exp-2026-12-05-01 through -03, all keep. The digest ran on UTC 12-18, so evaluated against order day 12-19. Bollinger Bands and Market vs Limit (12-12) not indexed; Technical Analysis now indexed (12-16, baseline absent 12-03). None has page or query row, 31 impressions total property-wide. Recheck 01-02 (+28). No ranking conclusion or CTR rewrite.
- **New lesson /learn/elliott-wave/, TOPIC_MAP #15:** 102 distinct Google Suggest deep root completions (12-18, including names and books). Exact definition from root, deep exact-question 0. Retained definitions, recognition, rules, correction, descending form, drawing and drawbacks. P1 #8 Altseason returned 0; P1 #40 channel-directory suggestions (9) overlap the existing Crypto Signal evaluation section and list-channel intent. Kept in candidate bank. Persian results reviewed: Mofid (April 2026) covers laws and ratios, Iran Exchange (Nov 2026) definitions and rules, Arzdigital (2019) structure and Fibonacci. Faradars was in results but its fetch failed DNS. The lesson teaches same-degree selection, a fictional-unit reproducible exercise, and rule-specific invalidation rather than a prediction. Checked EWI rule guide, Waveopedia corrective waves and TradingView official tool guide (three sources on the page), also EWI impulse reference. Live/reserved-topic keys checked. Six links to lessons, two glossary anchors, two tables, five FAQs.
- **Existing URLs:** /learn/trend-line/ had the two-anchor explanation with no wave-count link; added one contextual sentence on wave-length relations (exp-02). /learn/swing-trading/ had the major/minor paragraph ending in the Price Action link; added one contextual sentence on wave degrees and subwaves (exp-03). Both indexed, no page rows. /learn/crypto-wallet/ had advice to compare only the ends; changed to full destination comparison against recipient receive screen and linked Address Poisoning (exp-04). /learn/usdt-networks/ had the same partial comparison in step 3; changed to full verified deposit address, retained small test transfer and linked Address Poisoning (exp-05). Primary validation: Trezor and Ledger address poisoning guides (sources in that existing lesson). Both sources indexed; USDT Networks baseline 7 impressions, 1 click, CTR 14.29%, position 6.43; Address Poisoning absent 12-17. Both real content edits have updated: 2026-12-19. /glossary/ added Elliott Wave and Impulse wave definitions (exp-06, indexed, 2 impressions, 0 clicks, position 48.5). Link-only article dates preserved.
- **Measure:** 2027-01-02 early crawl/index and available position/CTR; 2027-01-16 query/page impressions and clicks. Index-first for the hub: /learn/elliott-wave/, /learn/usdt-networks/, /learn/crypto-wallet/. Address Poisoning already requested 12-18; watch its next inspection. Weekly 12-12 through 12-18 deployed five SEO lessons (Bitcoin ETF, Testnet, Stochastic, Ichimoku, Trend Line). VIP had no visible GSC row; preceding 24h to 12-18 14:00 UTC recorded 25 VIP-route clicks (20 page routes, 5 lesson route), not a weekly total.
- **Live checks:** all 12 canonicals, VIP, its six tracker first hops and robots passed. VIP record date 27 Azar. Lighthouse mobile: LBank 98/100/100/100 (LCP 2.0s, CLS 0), DCA 98/100/96/100 (LCP 2.0s, CLS .001), VIP 97/100/100/100 (LCP 2.1s, CLS .001); all SEO 100. No tracking endpoints followed beyond the site's redirects.
- **Local gate:** final full build/audit passed, 98 pages, zero errors and warnings. Review of new lesson, five edited URLs and VIP in 390/920/1440 px, dark/light, 508 screenshot parts and zero findings; visually checked all parts. Transient incomplete footer captures in Trend Line and Glossary resolved via focused repeat; final new lesson independently re-reviewed after clarifying the five-wave motive-phase wording, with identical HTML hashes for the six other reviewed pages. Browser checks: 5 visible FAQ answers matched FAQPage after moving the Markdown link to body, two tables fit their 358 px containers, six lesson URLs/two glossary anchors present, all canonicals, RTL and H1 passed. All nine outbound/edited lesson URLs returned 200/self-canonical. Existing USDT Networks YouTube embed is blocked by local review routing; official oEmbed returned 200 with correct video title and thumbnail. Existing site OG template preview passed 1200×630. No new audio or standalone artwork in this SEO package. Pack preflight on ten allowed files passed.

## 2026-12-21 — the daily session (F-0900)

- **Yesterday (applied.json):** no applied result for 2026-12-20 in the day's pack. Latest result was 2026-12-19 W-002687: done/deployed, no files left out, Elliott Wave URL live, IndexNow 200, sitemap submitted and Google accepted its indexing request. No inferred result for Dec 20.
- **Data:** 28-day export 12-20 had 5 impressions, 1 click, CTR 20%, average position 5.36. Prior available logged export 12-18 had 31 impressions and 1 click. The smaller sample changes the weighted average, so this is not evidence of ranking growth. Both compared seven-day Chart exports and the days 12-17/18 show 0 impressions and clicks. USDT Networks 3 impressions, 1 click, position 5; Hash 1 impression, position 2; LBank 1 impression, position 10. Only visible query `lbank site:play.google.com`; no new query, eligible striking-distance or CTR row. URL inspection 50/102 sitemap URLs on Google. Separate Pages report 12-14: 47 indexed/22 excluded (9 robots, 11 crawled, 2 discovered). Google last read sitemap 11-25 (37 discovered); input errors zero. Indexing-phase approach.
- **Experiments due:** exp-2026-12-06-01 through -03, keep with too little data. Stablecoin Depeg, Wallet Security Mistakes and Block Explorer Guide have no visible 28-day page rows and were still absent at 12-12, 12-18 and 12-13 inspections respectively. Recheck at +28 (2027-01-03). Existing links are preserved; no ranking conclusion.
- **28-day follow-up:** exp-2026-11-22-01 through -05 (checkpoint 12-20) retained on 12-21. Referral Code, MetaMask and Tether Reserves news indexed; Bitcoin Mining and Coin vs Token still absent. None has a page/query performance row. Recorded current observation separately from the earlier 14-day verdicts.
- **New lesson /learn/scalping/ (TOPIC_MAP #18):** topic ledger accepted (3e8c1136-11a3-48ee-be19-f12ebae1561d). Google Suggest 12-20: 50 root deep and 9 exact-question expansions including cosmetics/other off-intent results. Retained definition, trading, crypto, method and indicator questions. P1 Altseason returned zero; P1 channel results (9) remain directory intent overlapping existing Crypto Signal evaluation. Stop-limit deep root produced 41 results but its primary is already a live alias and FAQ. Scalping is distinct from Swing Trading (only style comparison) and all reserved long-video slugs/keyword keys. Persian results Arzdigital (2024), Bit24 (2024), Bitpin (2023, updated 2026): cover strategy, indicators and cost. Our page focuses on the separate reference and execution ledger, avoids double-counting spread/slippage after using actual fills, and includes a worked fictional-point example of net results, partial fills and an explicit practice register. Verified first-party Kraken Learn strategy, support trading glossary and fee mechanics, also fetched the English strategy locally. Binance Academy returned HTTP 202 without body, omitted. Five FAQs, six contextual lesson links, exchanges and one glossary anchor. No price quotes, trade signals or promises.
- **Changes:** /learn/swing-trading/ style table introduction: previously unlinked Scalping → link to /learn/scalping/ (exp-02). /learn/crypto-signal/ time dependency paragraph: added one line about short-trade reference vs execution and link to new lesson (exp-03). Both indexed, no page rows. /learn/how-to-buy-crypto/ registration step 4: added contextual link to /learn/two-factor-authentication/ (exp-04). /learn/price-action/ support/resistance subsection: added contextual link to /learn/support-resistance/ (exp-05). Both source URLs indexed, no performance rows, and both target URLs had zero editorial inbound links and were unindexed in 12-20 and 12-19 inspections respectively. Existing article dates preserved (editorial links only). /glossary/ added five term anchors and concise definitions (exp-06, indexed, no current 28-day performance row). New page and five interventions.
- **Measure:** 2027-01-04 for crawl/index and available position/CTR; 2027-01-18 for page/query impressions and clicks. Index-first /learn/scalping/, /learn/two-factor-authentication/, /learn/support-resistance/. Keep index status separate from performance data.
- **Live checks:** all 12 canonicals, VIP, six tracker first hops and robots passed. VIP record 27 Azar. Lighthouse mobile performance/accessibility/best-practices/SEO: USDT Networks 87/100/96/100 (LCP 2.0s, CLS 0), Dogecoin 96/100/96/100 (LCP 2.3s, CLS 0), VIP 99/100/100/100 (LCP 1.8s, CLS .001). No SEO audit failures.
- **Local gate:** final full build/audit passed at 103 pages, zero errors and warnings. Review of new lesson, five edited URLs and VIP at 390/920/1440 px, both themes, 560 parts, 0 findings; visually reviewed all parts. The first review exposed repeated list numbering, fixed in the Markdown and rebuilt. An interrupted tool session continued its browser review after the reported process exit; it completed with zero findings. Some full-page desktop light captures resized the viewport or showed blank tail parts; separately captured 85 viewport-only screenshots across six URLs at 1440 px with full navigation and footer visible, using the same overflow/direction checks and zero findings. Final browser checks verified five FAQ controls and FAQPage matching, one five-item ordered list, three tables fit 358 px, all contextual links, glossary anchors, canonical, H1 and RTL. Existing automatic OG sharing-card template preview passed at 1200×630. All 12 linked existing URLs 200/self-canonical. No independent media needed by the content-only SEO package.

## 2026-12-22 — the daily session (F-0919)

- **Yesterday (applied.json):** 2026-12-21 package W-002795 status `done`, `deployed: true`, `left_out: []`, `/learn/scalping/` live (`true`), IndexNow `200`, sitemap `submitted`. Requests on `2026-12-21`: `scalping`, `binance-kucoin-transfer-restrictions`, `support-resistance` and `tron` `requested`; `two-factor-authentication` `refused` (Google cap). Inspection shows `/learn/scalping/` already indexed (`2026-12-21`). Input read errors: `0`.
- **Data:** 28-day export to `2026-12-21`: `0` clicks, `1` impression (`/exchanges/lbank/`, query `lbank site:play.google.com`, position `10.0`). Daily rows `2026-12-06..19` and both 7-day comparisons show `0` clicks and `0` impressions. No eligible striking-distance or CTR gap rows. URL inspections: `52/104` sitemap URLs on Google (up from `50/102`; newly indexed: `scalping`, `smart-contract`). Separate Pages snapshot (`2026-12-18`): `61` indexed, `21` excluded (`9` robots `/go/*`, `11` crawled-not-indexed, `1` discovered). Sitemap last read `2026-11-25` (`37` discovered). Home `/` live `200` with self-canonical, last inspected `2026-12-14` (not on Google). TradeYar VIP (`in/vip.json`): 218 days, 1,942 trades, 63.5% win rate, 1.8 profit factor; 16 redirect clicks in 24h to `2026-12-21T14:00Z`.
- **Experiments judged:** `exp-2026-12-08-01` (`/learn/leverage/`) and `exp-2026-12-08-02` (`/learn/order-book/`) both **keep** (too little data: `0` reported page/query impressions in 28d export, property total `1`; both still absent in inspections `2026-12-14` and `2026-12-13`; recheck at +28 on `2027-01-05`). 28-day follow-up for `exp-2026-11-24-01..04` (`2026-12-22` checkpoint): all **keep** (`0` reported impressions; `smart-contract` now indexed `2026-12-20`, others remain indexed).
- **New lesson /learn/day-trading/ (TOPIC_MAP #20):** primary «دی تریدینگ چیست», secondary «دی ترید چیست، دی تریدر کیست، ترید روزانه چیست، ترید روزانه ارز دیجیتال، آموزش دی تریدینگ». Google Suggest (`2026-12-21`): «دی ترید» 24 deep, «دی تریدینگ» 12 deep, «ترید روزانه» 30 deep (off-intent TradingView DNS, forex, gold and Iran stock queries filtered). Completes the trading-styles triad alongside `scalping` and `swing-trading`, unlocking #45 `trading-styles` (`candidate`). Covers definition + flower-stand example, comparison table vs scalping/swing/long-term, 24/7 crypto vs stock settlement (`T+1` vs immediate spot exchange settlement, UTC `00:00` = `03:30` Tehran daily reset, avoiding 8h funding when closed same day), Kraken strategy classification & order-execution tools, worked fictional-unit accounting example (`1,000` units, `1%` per trade, `2%` daily max-loss pause limit, maker/taker/slippage impact), 4 mistakes and 5 FAQs. Verified HTTP 200 primary sources: Kraken Learn `day-trading-strategies`, SEC Investor.gov `day-trading` glossary, FINRA `frequent-intraday-trading` (Binance Academy returned HTTP 202 without body, omitted).
- **Existing pages (editorial links; article `date:`/`updated:` preserved):**
  - `/learn/scalping/` (indexed `2026-12-21`): style comparison section -> added contextual sentence linking `/learn/day-trading/` (`exp-02`).
  - `/learn/swing-trading/` (indexed `2026-12-16`): style table intro -> linked «دی تریدینگ (Day Trading)» to `/learn/day-trading/` (`exp-03`).
  - `/learn/margin-trading/` (indexed): no-stop-loss mistake bullet -> added contextual link to `/learn/stop-loss-vs-take-profit/` (previously `0` editorial links in, unindexed `2026-12-16`; `exp-04`).
  - `/learn/tether/` (indexed): networks list -> linked «ترون» to `/learn/tron/` (previously `0` editorial links in, unindexed `2026-12-18`; `exp-05`).
  - `/learn/cryptocurrency/` (indexed): investing/trading bullet -> added contextual sentence linking `/learn/dca/` (previously `0` editorial links in, unindexed `2026-12-18`; `exp-06`).
  - `/glossary/`: added `day-trading` («دی تریدینگ (ترید روزانه)»).
- **Index requests first:** `/learn/day-trading/`, `/learn/stop-loss-vs-take-profit/`, `/learn/tron/`, `/learn/dca/`. Measure on `2027-01-05` (+14d inspection/crawl) and `2027-01-19` (+28d performance).
- **Live checks & Lighthouse:** `live_check.py` 0 FAIL (12 canonicals OK, `/vip/` 200 record `۳۰ آذر ۱۴۰۵`, 6 `/go/vip-*` hops OK, `robots.txt` keeps `/go/` out). Lighthouse mobile (perf/acc/bp/seo): `/exchanges/lbank/` `97/100/100/100` (LCP 2.0s, CLS 0.004), `/learn/scalping/` `98/100/100/100` (LCP 2.1s, CLS 0), `/vip/` `99/100/100/100` (LCP 1.8s, CLS 0.001).
- **Local gate:** full `build.sh` passed (`105` pages, `0` errors, `0` warnings). `review.sh` on `/learn/day-trading/`, `/learn/scalping/`, `/learn/swing-trading/`, `/learn/margin-trading/`, `/learn/tether/`, `/learn/cryptocurrency/`, `/glossary/` and `/vip/` at 390/920/1440 px light & dark: `8` pages, `639` screenshot files, `0` findings; screenshots visually inspected (clean RTL/LTR isolation, tables inside containers, FAQPage JSON-LD parity verified).

## 2026-12-24 — the daily session (F-0963)

- **Previous outcome (applied.json):** `2026-12-23` (`W-002903`) was **blocked** (`the phone review found -1 problem(s)`); nothing from `2026-12-23` deployed. `2026-12-22` (`W-002838`) done and deployed (`/learn/day-trading/` live and indexed `2026-12-22`, IndexNow `200`, sitemap submitted). Spare indexing requests on `2026-12-23` accepted for `france-stablecoin-swap-tax`, `multisig`, `binance-withdrawals-restored`, `bitcoin-history`, `stablecoin-depeg`, `bitcoin-energy`, `bitcoin-mining`, `bitcoin-whales-accumulate`. Input read errors: `0`.
- **Data:** 28-day export to `2026-12-23`: `1` click, `2` impressions, `50.0%` CTR, position `7.0` (`/learn/testnet/` `1` click, `1` impression, position `4.0` on `2026-12-20`; `/exchanges/lbank/` `0` clicks, `1` impression, position `10.0` on `lbank site:play.google.com`). URL inspections: `61/109` sitemap URLs on Google (home `/` is now on Google `2026-12-23`, along with `proof-of-stake` and `tonkeeper-guide`). Separate Pages snapshot (`2026-12-18`): `61` indexed, `21` excluded (`9` robots `/go/*`, `11` crawled-not-indexed, `1` discovered); sitemap last read `2026-11-25` (`37` discovered). No striking-distance or CTR gap rows eligible yet. TradeYar VIP (`in/vip.json`): `220` days, `1,953` trades, `63.6%` win rate, `1.81` profit factor (`1` دی `۱۴۰۵`); `24` redirect clicks in 24h to `2026-12-23T14:00Z`.
- **Experiments judged:**
  - `exp-2026-12-09-01..03` (due `2026-12-23`, missed because `12-23` blocked): all **keep** (too little data, `0` reported impressions; `swing-trading` indexed `2026-12-16`, `network-fee` and `bitcoin-energy` not yet indexed; recheck `2027-01-06`).
  - `exp-2026-12-10-01..03` (due `2026-12-24`): all **keep** (too little data, `0` reported impressions; `divergence` and `xrp` indexed, `satoshi-nakamoto` crawled `Dec 10` not yet indexed; recheck `2027-01-07`).
  - `exp-2026-11-26-01..04` (+28d recheck `2026-12-24`): all **keep** (`/learn/proof-of-stake/` moved from not indexed to indexed `2026-12-18`; `usdc`, `bitcoin-halving`, `usdt-networks` remain indexed; `0` reported impressions in current 28d window).
- **New lesson /learn/smart-money/ (TOPIC_MAP #43):** primary «اسمارت مانی چیست», secondary «اسمارت مانی یعنی چی، سبک اسمارت مانی چیست، استراتژی اسمارت مانی چیست، فرق اسمارت مانی با پرایس اکشن، فرق اسمارت مانی با ict، اوردر بلاک چیست، fvg در اسمارت مانی چیست». Google Suggest (`2026-12-23`): «اسمارت مانی» `172` deep completions, «اسمارت مانی چیست» `9`, «اوردر بلاک چیست» `9`. Covers dual meaning (institutional capital vs SMC chart-reading), wholesale-market liquidity/slippage analogy, Wyckoff Composite Man & Spring origin, order-book stop-loss liquidity pools, BOS vs CHoCH, Liquidity Sweep, Order Block, FVG, comparison table (classic price action vs SMC vs ICT vs RTM), worked `1,000`-unit `1%` risk example, `5` common mistakes, and `5` FAQs (`2,187` words). Verified HTTP `200` primary sources: StockCharts ChartSchool Wyckoff Tutorial, Kraken Support Trading Glossary, TradingView Pivot Points High Low.
- **Existing pages (editorial links; `date:`/`updated:` preserved):**
  - `/learn/price-action/` (indexed `2026-12-17`): ICT/Smart Money paragraph -> added contextual sentence linking «اسمارت مانی در ارز دیجیتال» to `/learn/smart-money/` (`exp-2026-12-24-02`).
  - `/learn/swing-trading/` (indexed `2026-12-16`): swing points section -> added contextual sentence linking «سبک اسمارت مانی (SMC)» to `/learn/smart-money/` (`exp-2026-12-24-03`).
  - `/learn/cold-wallet/` (indexed): good habits section -> added contextual sentence linking «کیف پول چندامضایی» to `/learn/multisig/` (`0` editorial links in, unindexed `2026-12-22`; `exp-2026-12-24-04`).
  - `/learn/proof-of-stake/` (indexed `2026-12-18`): linked existing mention «کاردانو» to `/learn/cardano/` (`0` editorial links in, unindexed `2026-12-15`; `exp-2026-12-24-05`).
  - `/learn/bitcoin/` (indexed): 21M cap section -> added contrasting sentence linking «شبکهٔ دوج‌کوین» to `/learn/dogecoin/` (`0` editorial links in, unindexed `2026-12-21`; `exp-2026-12-24-06`).
  - `/glossary/`: added `smart-money` (links to `/learn/smart-money/`), `order-block`, and `fair-value-gap` (`exp-2026-12-24-07`).
- **Index requests first:** `/learn/smart-money/`, `/learn/multisig/`, `/learn/cardano/`, `/learn/dogecoin/`. Measure on `2027-01-07` (+14d) and `2027-01-21` (+28d).
- **Live checks & Lighthouse:** `live_check.py` `0` FAIL (`12` canonicals OK, `/vip/` `200` record `۱ دی ۱۴۰۵`, `6` `/go/vip-*` hops OK, `robots.txt` keeps `/go/` out). Lighthouse mobile (perf/acc/bp/seo): `/learn/testnet/` `98/100/100/100` (LCP `2.1s`, CLS `0`), `/learn/paribu-withdrawals-halted-2026-12/` `89/100/100/100` (LCP `2.5s`, CLS `0`), `/vip/` `94/100/100/100` (LCP `2.1s`, CLS `0.001`).


## 2026-12-25 — the daily session (F-0983)

- **Yesterday (applied.json):** `2026-12-24` (`W-002937`) `status: done`, `deployed: true`, `left_out: []` (`11` files applied, `/learn/smart-money/` live and indexed `2026-12-24`, IndexNow `200`, sitemap `submitted`). Indexing requests on `2026-12-24`: `smart-money`, `bitcoin`, `cold-wallet` accepted; `proof-of-stake` hit daily quota (`Quota exceeded`); supplemental requests accepted for `paribu-withdrawals-halted-2026-12`, `tac-bridge-third-hack-2026`, `block-explorer-guide`, `bollinger-bands`. Input read errors: `0`.
- **Data:** 28-day export to `2026-12-24`: `1` click, `2` impressions, `50.0%` CTR, position `7.0` (`/learn/testnet/` `1` click, `1` impression, `100.0%` CTR, position `4.0` on `2026-12-20`; `/exchanges/lbank/` `0` clicks, `1` impression, position `10.0`). Daily rows `2026-12-09..22` all `0` except `2026-12-20`. No striking-distance or CTR gap rows eligible yet (`<50` impressions; indexing phase). URL inspections: `66/113` sitemap URLs on Google (`47` not on Google). Separate `pages.txt` snapshot (`2026-12-21`): `72` indexed, `24` not indexed (`9` robots `/go/*`, `14` crawled-not-indexed, `1` discovered-not-indexed); sitemap last read `2026-11-25` (`37` discovered). TradeYar VIP (`in/vip.json`): `221` days, `1,961` trades, `63.6%` win rate, `1.82` profit factor (`2026-12-24T14:03Z`); `16` redirect clicks in 24h.
- **Experiments judged:** No 14-day experiments due (`2026-12-11` had no package). Four `+28d` rechecks (`exp-2026-11-27-01..04`): all **keep** (too little data `<50` impressions; `/learn/kyc/`, `/exchanges/lbank/`, `/exchanges/ourbit/` remain indexed; `/learn/trust-wallet-guide/` still `URL is not on Google` after `2026-12-11` crawl with `7` editorial links in, awaits recrawl).
- **New lesson `/learn/trading-styles/` (`TOPIC_MAP` #45):** primary «سبک های معاملاتی ارز دیجیتال», secondary «انواع سبک های معاملاتی، سبک های معاملاتی ترید، بهترین سبک معاملاتی، سبک های معاملاتی کریپتو، سبک های معاملاتی پرایس اکشن». Google Suggest (`2026-12-25`): «سبک های معاملاتی» `9/9` + `13` deep, «انواع سبک های معاملاتی» `4`, «بهترین سبک معاملاتی» `6`. Completes the hub over `scalping`, `day-trading`, `swing-trading`, and `dca` / long-term investing. Separates time-horizon styles (scalping, day trading, swing trading, position/DCA) from analytical approaches (classic price action, Smart Money/ICT, classic TA/indicators, fundamental/on-chain), includes two comparison tables, a worked `1,000`-unit `1%` risk comparison showing fee/frequency impact, 5 common mistakes, 5 steps, and 5 FAQs. Verified HTTP `200` primary sources: Kraken Learn `crypto-trading-strategies`, Kraken Learn `day-trading-strategies`, FINRA `frequent-intraday-trading`. Outbound links to `scalping`, `day-trading`, `swing-trading`, `dca`, `price-action`, `smart-money`, `technical-analysis`, `exchange-fees`, `spot-vs-futures`, `risk-reward`, `/exchanges/`, and 4 glossary anchors.
- **Existing pages (editorial links; `date:`/`updated:` preserved):**
  - `/learn/scalping/` (indexed `2026-12-21`): style comparison section -> added 1 sentence linking «سبک‌های معاملاتی ارز دیجیتال» to `/learn/trading-styles/` (`exp-2026-12-25-02`).
  - `/learn/day-trading/` (indexed `2026-12-22`): style comparison section -> added 1 sentence linking «سبک‌های معاملاتی ارز دیجیتال» to `/learn/trading-styles/` (`exp-2026-12-25-03`).
  - `/learn/how-to-buy-crypto/` (indexed `2026-12-22`): Step 1 fee bullet -> linked «کارمزد صرافی ارز دیجیتال» to `/learn/exchange-fees/` (`0` editorial links in, unindexed `2026-12-24`; `exp-2026-12-25-04`).
  - `/learn/divergence/` (indexed `2026-12-17`): RSI divergence paragraph -> added 1 sentence linking «اندیکاتور RSI چیست» to `/learn/rsi-indicator/` (`0` editorial links in, unindexed `2026-12-24`; `exp-2026-12-25-05`).
  - `/topics/market/` (indexed `2026-12-22`): added 1 sentence linking «سبک‌های معاملاتی ارز دیجیتال» to `/learn/trading-styles/` (`exp-2026-12-25-06`).
  - `/glossary/`: added `trading-styles` (auto-links to `/learn/trading-styles/`) and `position-trading` (`exp-2026-12-25-07`).
- **Index requests first:** `/learn/trading-styles/`, `/learn/exchange-fees/`, `/learn/rsi-indicator/`, `/learn/dca/`. Measure on `2027-01-08` (+14d) and `2027-01-22` (+28d).
- **Live checks & Lighthouse:** `live_check.py` `0` FAIL (`12` canonicals OK, `/vip/` `200` record `۳ دی ۱۴۰۵`, `6` `/go/vip-*` hops OK, `robots.txt` keeps `/go/` out). TradeYar public VIP terms verified. Lighthouse mobile (perf/acc/bp/seo): `/learn/testnet/` `96/100/100/100` (LCP `1.9s`), `/learn/smart-money/` `89/100/100/100` (LCP `2.1s`), `/vip/` `98/100/100/100` (LCP `2.1s`).

## 2026-12-26 — the daily session (F-1004)
- **Yesterday (applied.json):** `2026-12-25` (`W-002967`) `status: done`, `deployed: true`, `left_out: []` (`11` files applied, `/learn/trading-styles/` live, IndexNow `200`, sitemap `submitted`). Session `requests`: `[]`; supplemental `2026-12-25` priority crawl requests accepted (`requested`) for 8 pages (`/topics/defi/`, `exchange-fees`, `rsi-indicator`, `tether-freeze-singapore-recovery`, `brazil-b3-stablecoin`, `cex-vs-dex`, `coin-vs-token`, `decentralized-finance`). Input read errors: `0`.
- **Data:** 28-day export to `2026-12-25`: `1` click, `2` impressions, `50.0%` CTR, position `7.0` (`/learn/testnet/` `1` click, `1` impression, `100.0%` CTR, position `4.0` on `2026-12-20`; `/exchanges/lbank/` `0` clicks, `1` impression, position `10.0`). Daily rows `2026-12-10..23` all `0` except `2026-12-20`. No striking-distance or CTR gap rows eligible yet (`<50` impressions; indexing phase). URL inspections: `69/117` sitemap URLs on Google (`48` not on Google; up from `66/113` yesterday and `50/100` on `2026-12-19`). Separate `pages.txt` snapshot (`2026-12-21`): `72` indexed, `24` not indexed (`9` robots `/go/*`, `14` crawled-not-indexed, `1` discovered-not-indexed); sitemap last read `2026-11-25` (`37` discovered). TradeYar VIP (`in/vip.json`): `222` days, `1,970` trades, `63.7%` win rate, `1.83` profit factor, 30d `103` trades / `68.9%` win rate (`2026-12-25T12:50Z`); `9` redirect clicks in 24h.
- **Experiments judged:** `digest.md` shows `0` 14-day experiments due (`2026-12-12` had no package). Four `+28d` rechecks (`exp-2026-11-28-01..04`): all **keep** (too little data `<50` impressions; `/learn/pump-and-dump/` is now indexed `URL is on Google` on `2026-12-16`; `/learn/spot-vs-futures/`, `/learn/fear-greed-extreme-fear-2026-11/`, and `/learn/coin-vs-token/` still `URL is not on Google` — `coin-vs-token` received supplemental indexing request on `2026-12-25`).
- **New lesson `/learn/crypto-signal-checklist/` (`TOPIC_MAP` #40, P1):** primary «بهترین کانال سیگنال ارز دیجیتال», secondary «کانال سیگنال معتبر، تشخیص کانال سیگنال معتبر، بهترین کانال سیگنال دهی ارز دیجیتال، کانال سیگنال ارز دیجیتال تلگرام، کانال سیگنال رایگان معتبر». Google Suggest (`2026-12-26`): «بهترین کانال سیگنال ارز دیجیتال» `9` base + `22` deep, «کانال سیگنال ارز دیجیتال» `9` base + `62` deep, «کانال سیگنال معتبر» `3`. Complements `/learn/crypto-signal/` (what a signal is and sizing) by teaching how to audit a signal channel: 7-point verification checklist (pre-result timestamping, unedited history, complete SL/TP/Entry/market parameters, Profit Factor + sample size, timeframe clarity, fee model transparency, leverage discipline), comparison table (verifiable vs showcase channel), worked 100-trade comparison (85% WR losing -5% raw / -15% after fees vs 58% WR gaining +65.6% raw with PF 2.30), free vs paid vs VIP exchange-linked models, 7 Telegram red flags, 4-step adoption workflow, 5 steps, and 5 Suggest-backed FAQs. Verified HTTP `200` primary sources: SEC Investor.gov `social-media-and-investment-fraud-investor-alert`, CFTC `beware_virtual_currency_pump_dump.html`, LBank `34530619355801`. Outbound links to `crypto-signal`, `risk-reward`, `pump-and-dump`, `spot-vs-futures`, `leverage`, `crypto-scams`, `/exchanges/`, `/vip/`, and 4 glossary anchors (`stop-loss`, `take-profit`, `win-rate`, `profit-factor`, `slippage` — 5 glossary links).
- **Existing pages (editorial links; `date:`/`updated:` preserved):**
  - `/learn/crypto-signal/` (indexed `2026-12-18`): track record section -> added 1 sentence linking «بهترین کانال سیگنال ارز دیجیتال» to `/learn/crypto-signal-checklist/` (`exp-2026-12-26-02`).
  - `/learn/pump-and-dump/` (indexed `2026-12-16`): comparison with crypto signals -> added link «تشخیص کانال سیگنال ارز دیجیتال معتبر» to `/learn/crypto-signal-checklist/` (`exp-2026-12-26-03`).
  - `/learn/risk-reward/` (unindexed `2026-12-21`): next-step section -> added link «چک‌لیست تشخیص کانال سیگنال معتبر» to `/learn/crypto-signal-checklist/` (`exp-2026-12-26-04`).
  - `/topics/market/` (indexed `2026-12-22`): added link «بهترین کانال سیگنال ارز دیجیتال» to `/learn/crypto-signal-checklist/` (`exp-2026-12-26-05`).
  - `/learn/decentralized-finance/` (indexed `2026-12-25`): next-step paragraph -> added 1 sentence linking «وب ۳ چیست» to `/learn/web3/` (`0` editorial links in, unindexed `2026-12-25`; `exp-2026-12-26-06`).
  - `/topics/defi/` (indexed `2026-12-25`): added 1 sentence linking «وب ۳ چیست» to `/learn/web3/` (`exp-2026-12-26-07`).
  - `/learn/crypto-scams/` (indexed): method 4 heading -> linked «ایردراپ جعلی» to `/learn/fake-airdrop/` (`0` editorial links in, unindexed `2026-12-25`; `exp-2026-12-26-08`).
  - `/learn/toncoin/` (unindexed `2026-12-18`): wallet paragraph -> linked «تون‌کیپر» to `/learn/tonkeeper-guide/` (`0` editorial links in, unindexed `2026-12-23`; `exp-2026-12-26-09`).
  - `/glossary/`: added `profit-factor` and `signal-channel` (`exp-2026-12-26-10`).
- **Index requests first:** `/learn/crypto-signal-checklist/`, `/learn/web3/`, `/learn/fake-airdrop/`, `/learn/tonkeeper-guide/`. Measure on `2027-01-09` (+14d) and `2027-01-23` (+28d).
- **Live checks & Lighthouse:** `live_check.py` `0` FAIL (`12` canonicals OK, `/vip/` `200` record `۴ دی ۱۴۰۵`, `6` `/go/vip-*` hops OK, `robots.txt` keeps `/go/` out). TradeYar public VIP terms verified. Lighthouse mobile (perf/acc/bp/seo): `/learn/testnet/` `85/100/100/100` (LCP `2.1s`), `/learn/trading-styles/` `80/100/100/100` (LCP `2.3s`), `/vip/` `63/100/100/100` (LCP `2.9s`); `0` SEO fails.

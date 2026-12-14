# The SEO topic map: one cluster, one page

The clusters the daily SEO session may build a NEW page for. It picks the day's cluster from
Search Console first (a query the site already shows for with no page of its own, a striking-
distance query a new page would serve better), then from this map by priority, after checking
Google suggest that day. Statuses: `candidate` → `live:<date>` (its page) → `refreshed:<date>`.

**Never here** (somebody else owns them; the package gate refuses them):
- the long videos' 122 lessons (kit dotcoin-longform `topics.md`): their page is made with their
  video, and a page made earlier would stop that video's upload;
- the live lessons and their topic keys (`seo/PAGE_PLAN.md` §7);
- prices, predictions, signals, «which coin to buy», sanctions, legal or tax questions.

The reel bank's ideas (`ideas.json`, `PAGE_PLAN.md` §5) may become an SEO page when the data says
it is the day's best opportunity; the reel made later on that topic then joins the page (sync.py)
instead of writing a second one.

| # | Slug | Primary query | Secondary queries | Intent | Pillar | Links (to / from) | Priority | Status |
|---|---|---|---|---|---|---|---|---|
| 1 | `crypto-signal` | سیگنال ارز دیجیتال چیست | کانال سیگنال ارز دیجیتال، سیگنال فیوچرز، سیگنال رایگان | info → VIP | market | /vip/, futures-trading (when live), stop-loss | P1 | live:2026-11-24 |
| 2 | `tether` | تتر چیست | تتر چیست به زبان ساده، تتر usdt، پشتوانه تتر | info | basics | stablecoin, usdt-networks, how-to-buy-crypto | P1 | live:2026-11-25 |
| 3 | `crypto-for-beginners` | آموزش ارز دیجیتال از صفر | شروع ارز دیجیتال، ارز دیجیتال برای مبتدی ها، آموزش ارز دیجیتال از صفر تا صد، آموزش بازار ارز دیجیتال از صفر | hub / path | basics | cryptocurrency, blockchain, bitcoin, stablecoin, crypto-wallet, trust-wallet-guide, wallet-security-mistakes, how-to-buy-crypto, spot-vs-futures, usdt-networks, /exchanges/ (links in: cryptocurrency, how-to-buy-crypto, bitcoin) | P1 | live:2026-12-01 |
| 4 | `price-action` | پرایس اکشن چیست | پرایس اکشن یعنی چه، آموزش پرایس اکشن، پرایس اکشن در ارز دیجیتال، پرایس اکشن کلاسیک، پرایس اکشن ict چیست، پرایس اکشن rtm | info | market | crypto-signal, margin-trading, pump-and-dump, spot-vs-futures, how-to-buy-crypto, /exchanges/ (links in: crypto-signal, pump-and-dump, margin-trading, glossary price-action) | P1 | live:2026-11-30 |
| 5 | `kyc` | kyc چیست | احراز هویت صرافی ارز دیجیتال، kyc مخفف چیست، مدارک احراز هویت صرافی، احراز هویت در صرافی چقدر طول میکشد | info / how-to | exchange | how-to-buy-crypto, /exchanges/ (links in: how-to-buy-crypto, /exchanges/lbank/, /exchanges/ourbit/, glossary kyc) | P1 | live:2026-11-27 |
| 6 | `usdc` | usdc چیست | یو اس دی سی، فرق تتر و usdc | info | basics | stablecoin, tether, usdt-networks (links in: stablecoin, tether, usdt-networks) | P1 | live:2026-11-26 |
| 7 | `margin-trading` | معاملات مارجین چیست | مارجین در ترید چیست، فرق کراس و ایزوله، فرق معاملات مارجین و فیوچرز، کال مارجین در ترید، سطح مارجین چیست | info | market | spot-vs-futures, crypto-signal, tether, how-to-buy-crypto, /exchanges/lbank/ (links in: crypto-signal, how-to-buy-crypto, glossary margin-trading) | P1 | live:2026-11-29 |
| 8 | `altseason` | آلت سیزن چیست | فصل آلت کوین ها، شاخص آلت سیزن | info | market | altcoins (video), bitcoin-dominance | P1 | candidate (2026-12-02: suggest «آلت سیزن»، «آلت سیزن چیست»، «التسیزن» = 0 completions; low evidence; 2026-12-08 again 0) |
| 9 | `bitcoin-etf` | etf بیت کوین چیست | صندوق etf بیت کوین چیست، نماد etf بیت کوین، نمودار etf بیت کوین، اسپات و فیوچرز | info | market | bitcoin, crypto-wallet, spot-vs-futures, market-vs-limit-order, blackrock-ibit-outflows-end-2026-11, /exchanges/, glossary (links in: bitcoin, blackrock-ibit-outflows-end-2026-11, glossary) | P1 | live:2026-12-13 (suggest «etf بیت کوین»: 9 base, 16 deep; evergreen vs IBIT news separated) |
| 10 | `open-interest` | اوپن اینترست چیست | اوپن اینترست به چه معناست، open interest چیست، اندیکاتور اوپن اینترست، نمودار اوپن اینترست، اپن اینترست | info | market | spot-vs-futures, market-cap, price-action, margin-trading, crypto-signal, pump-and-dump, /exchanges/ (links in: margin-trading, price-action, crypto-signal, glossary open-interest); funding-rate and long-short stay longform (#53, #78) | P1 | live:2026-12-02 |
| 11 | `pump-and-dump` | پامپ و دامپ چیست | پامپ و دامپ در ارز دیجیتال، پامپ و دامپ جعلی چیست، فرق پامپ و دامپ، کانال پامپ شت کوین | info / safety | myths | crypto-signal, coin-vs-token, spot-vs-futures, fear-greed-extreme-fear-2026-11, cryptocurrency, how-to-buy-crypto (links in: crypto-signal, glossary pump-and-dump) | P1 | live:2026-11-28 |
| 12 | `bollinger-bands` | باند بولینگر چیست | اندیکاتور باند بولینگر، بولینگر باند آموزش، تنظیمات باند بولینگر، فشردگی باند بولینگر، باند بولینگر و rsi، بولینگر باند در تریدینگ ویو | info | market | price-action, technical-analysis, risk-reward, open-interest, crypto-signal, margin-trading, pump-and-dump, spot-vs-futures; rsi-indicator / moving-average stay longform (links in: crypto-signal, price-action, risk-reward) | P2 | live:2026-12-05 |
| 13 | `ichimoku` | ایچیموکو چیست | آموزش ایچیموکو، ابر ایچیموکو | info | market | technical-analysis (video) | P2 | candidate |
| 14 | `divergence` | واگرایی چیست | واگرایی مثبت و منفی، واگرایی مخفی، واگرایی rsi، واگرایی در ارز دیجیتال، واگرایی یعنی چه، واگرایی مکدی، سه پوش واگرایی | info | market | technical-analysis, swing-trading, price-action, bollinger-bands, risk-reward, leverage, open-interest, /exchanges/; rsi-indicator and macd (videos) once live (links in: swing-trading, price-action, bollinger-bands; glossary divergence, hidden-divergence, rsi, macd) | P2 | live:2026-12-10 (suggest «واگرایی» --deep ~60 on-topic, «واگرایی چیست» 30, «واگرایی rsi» 42) |
| 15 | `elliott-wave` | امواج الیوت چیست | آموزش امواج الیوت | info | market | technical-analysis (video), fibonacci (video) | P2 | candidate |
| 16 | `trend-line` | خط روند چیست | رسم خط روند، شکست خط روند | info / how-to | market | support-resistance, chart-patterns (video) | P2 | candidate |
| 17 | `stochastic` | اندیکاتور استوکاستیک | استوکاستیک rsi | info | market | rsi-indicator (video) | P2 | candidate (2026-12-08: suggest «استوکاستیک» 7/7 on-topic; links rsi-indicator once live) |
| 18 | `scalping` | اسکالپینگ چیست | اسکالپینگ در ترید چیست، اسکالپینگ در ارز دیجیتال، اسکالپ | info | market | swing-trading, trading-psychology (video), risk-reward | P2 | candidate (2026-12-09: suggest «اسکالپینگ» 9, 8 on-topic; «اسکالپ» alone = cosmetics; today one row of swing-trading's table) |
| 19 | `swing-trading` | سوئینگ تریدینگ چیست | سوئینگ ترید چیست، سوئینگ تریدر کیست، سوئینگ در ترید چیست، سوئینگ های و سوئینگ لو، سوئینگ پوینت چیست، استراتژی سوئینگ تریدینگ، سوئینگ گیری در ترید | info | market | price-action, risk-reward, leverage, spot-vs-futures, bollinger-bands, market-vs-limit-order, technical-analysis, /exchanges/ (links in: crypto-signal, price-action, risk-reward; glossary swing-trading, swing-point, funding-rate) | P2 | live:2026-12-09 (suggest «سوئینگ ترید» 10/10, «سوئینگ تریدینگ» 7/7, --deep: swing high/low, swing point, major/minor, سوئینگ گیری) |
| 20 | `day-trading` | دی تریدینگ چیست | دی تریدر کیست، دی ترید چیست، ترید روزانه ارز دیجیتال | info | market | scalping, swing-trading | P2 | candidate (2026-12-09: suggest «دی ترید» 9, 7 on-topic; today one row of swing-trading's table) |
| 21 | `trading-plan` | پلن معاملاتی چیست | نوشتن پلن معاملاتی | how-to | market | risk-management, trading-psychology (video) | P2 | candidate |
| 22 | `risk-reward` | ریسک به ریوارد چیست | نسبت ریسک به ریوارد، ریسک به ریوارد چگونه محاسبه میشود، ریسک به ریوارد در ارز دیجیتال، جدول ریسک به ریوارد و وین ریت، ریسک به ریوارد ۱ به ۲، بهترین ریسک به ریوارد | info | market | crypto-signal, margin-trading, price-action, spot-vs-futures, open-interest, pump-and-dump, /vip/, /exchanges/ (links in: crypto-signal, margin-trading, price-action, glossary risk-reward, win-rate) | P2 | live:2026-12-03 |
| 23 | `stablecoin-depeg` | دی پگ شدن چیست | دی پگ چیست، دی پگ شدن تتر، دی پگ به چه وضعیتی گفته میشود، معنی دی پگ، دی پگ شدن یعنی چه | info | basics | stablecoin, tether, usdc, usdt-networks, decentralized-finance, cex-vs-dex, market-cap (links in: stablecoin, usdc, tether); terra-luna-collapse (video) stays one sentence | P2 | live:2026-12-06 (suggest «دی پگ» 8/9 on-topic, --deep 14) |
| 24 | `layer-1` | لایه یک بلاک چین چیست | لایه اول، شبکه لایه یک | info | defi | layer-2, blockchain-trilemma (video) | P2 | candidate |
| 25 | `rollup` | رول آپ چیست | zk rollup، optimistic rollup | info | defi | layer-2, zero-knowledge-proof (video) | P2 | candidate |
| 26 | `sidechain` | ساید چین چیست | زنجیره جانبی | info | defi | layer-2, crypto-bridge | P3 | candidate |
| 27 | `blockchain-use-cases` | کاربرد بلاک چین | کاربردهای بلاک چین در زندگی | info | basics | blockchain | P2 | candidate |
| 28 | `crypto-vs-stocks` | ارز دیجیتال یا بورس | فرق ارز دیجیتال و سهام | comparison | basics | cryptocurrency, bitcoin-vs-gold (video) | P2 | candidate |
| 29 | `tether-vs-usdc` | فرق تتر و usdc | تتر یا usdc | comparison | basics | tether, usdc | P3 | merged into usdc (2026-11-26: its H2 «فرق USDC و تتر (USDT) چیست؟» + table; one page per intent) |
| 30 | `bitcoin-address-types` | انواع آدرس بیت کوین | آدرس سگویت، تپروت، legacy | info | security | wallet-address (video), send-bitcoin-guide (video) | P3 | candidate |
| 31 | `honeypot-token` | توکن هانی پات چیست | ارز هانی پات، تشخیص هانی پات | safety | security | rug-pull (video), crypto-scams (video) | P2 | candidate |
| 32 | `crypto-faucet` | فاست ارز دیجیتال چیست | faucet | info | basics | airdrop | P3 | candidate |
| 33 | `testnet` | تست نت چیست | شبکه تست نت، تست نت ارز دیجیتال، فاست تست نت، تست نت و مین نت | info / first transfer practice | basics | blockchain, ethereum, crypto-wallet, metamask-guide, network-fee, block-explorer-guide, smart-contract, glossary; links in: blockchain, crypto-wallet | P3 | live:2026-12-14 (root seed is noisy; deep suggestions include the exact crypto definition, network, faucet and testnet-airdrop queries; same-address/different-ledger walkthrough) |
| 34 | `crypto-glossary-beginner` | اصطلاحات ارز دیجیتال | واژه های ارز دیجیتال برای مبتدی | hub | terms | /glossary/ | P3 | candidate |
| 35 | `crypto-exchange-guide` | صرافی ارز دیجیتال چیست | صرافی ارز دیجیتال چطور کار می کند | info | exchange | cex-vs-dex, /exchanges/ | P2 | candidate |
| 36 | `referral-code` | کد رفرال چیست | کد دعوت صرافی، رفرال | info | exchange | /exchanges/, /vip/ | P2 | live:2026-11-22 |
| 37 | `limit-stop-order` | سفارش استاپ لیمیت چیست | stop limit، تفاوت استاپ مارکت و استاپ لیمیت | info | market | market-vs-limit-order, stop-loss | P2 | candidate |
| 38 | `oco-order` | سفارش oco چیست | سفارش او سی او | info | market | limit-stop-order, take-profit (video) | P3 | candidate |
| 39 | `liquidation-price` | قیمت لیکوئید شدن | محاسبه قیمت لیکوئید | info | market | leverage, margin-trading | P2 | merged into leverage (2026-12-08: #44; «قیمت لیکویید شدن» is its H2; suggest «قیمت لیکوئید» alone = cosmetics) |
| 40 | `crypto-signal-checklist` | بهترین کانال سیگنال ارز دیجیتال | چطور کانال سیگنال معتبر را بشناسیم | info → VIP | market | crypto-signal, /vip/ | P1 | candidate |
| 41 | `crypto-deposit` | دپوزیت چیست | واریز به صرافی، deposit یعنی چه | info / how-to | exchange | usdt-networks, how-to-buy-crypto | P3 | on hold (2026-11-28: suggest «دپوزیت» is mostly hotel/car/rent; the crypto deposit how-to is longform #92 `exchange-withdrawal-guide`, reserved) |
| 42 | `usdc-e` | — | usdc e چیست | — | — | — | — | merged into usdc (2026-11-26: H2 «USDC.e چیست» + FAQ; suggest «usdc» --deep) |
| 43 | `smart-money` | اسمارت مانی چیست | فرق پرایس اکشن با اسمارت مانی، اوردر بلاک چیست، ict چیست | info | market | price-action | P2 | candidate (2026-11-30: suggest «پرایس اکشن» --deep: «فرق پرایس اکشن با اسمارت مانی»، «پرایس اکشن اسمارت مانی»; check suggest before building) |
| 44 | `leverage` | لوریج چیست | لیکویید شدن یعنی چی، لوریج در ترید چیست، قیمت لیکویید شدن، اهرم در ترید چیست، لیکویید شدن در ارز دیجیتال | info | market | margin-trading, spot-vs-futures, risk-reward, open-interest, crypto-signal, order-book, /exchanges/ (links in: margin-trading, risk-reward, open-interest) | P1 | live:2026-12-08 (PAGE_PLAN §5 #7, reel idea 29: the reel joins this page; suggest «لیکویید شدن» --deep ~60 on-topic, «لوریج» 9) |
| 45 | `trading-styles` | سبک های معاملاتی ارز دیجیتال | انواع سبک های معاملاتی، بهترین سبک معاملاتی، سبک های معاملاتی ترید | hub / comparison | market | scalping, day-trading, swing-trading | P3 | on hold (2026-12-09: suggest «سبک های معاملاتی» 9/9 on-topic; build only after #18 and #20 are live, as their hub, or it competes with them) |

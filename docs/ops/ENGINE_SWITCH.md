# کلید موتور: Codex ⇄ Claude (۲۰۲۶-۱۲-۱۷)

> مالک: «هر وقت خواستیم بین کدکس و کلود مثل یک دکمه سوییچ بکنیم … بتونم اینجا بهت بگم که کدکس کنار رفت و همه چیز دست خودته، تاییدیه بدی و انجام بدی.»

**دستورها** (روی هاب با کاربر `Hub`؛ کد: `infra/engine-switch/`؛ نشانی: `/home/Hub/bin/hub-engine`):

| دستور | کار |
|---|---|
| `hub-engine status [--json]` | همهٔ لایه‌ها، ناهمخوانی (DRIFT) و مشکل‌ها |
| `hub-engine check` | پیش‌شرط‌های هر دو جهت؛ چیزی عوض نمی‌شود |
| `hub-engine to-claude [--with-codex] [--fallback …] [--dry]` | Claude موتور اصلی (با `--with-codex`، Codex کمک‌کار) |
| `hub-engine to-codex [--with-claude] [--fallback …] [--dry]` | Codex موتور اصلی (با `--with-claude`، Claude کمک‌کار) |
| `hub-engine helpers <codex\|claude\|none> [--fallback …]` | فقط کمک‌کارها و ترتیب جایگزینی |
| `hub-engine rollback` | برگشت به وضعیت پیش از آخرین جابه‌جایی |
| `hub-engine resume` | تمام کردن جابه‌جایی‌ای که وسطش قطع شده |

کلید **چیزی را حذف نمی‌کند**؛ فقط روشن و خاموش می‌کند و نام مدل‌ها را جابه‌جا می‌کند.

## ۰. موتور اصلی، کمک‌کار، جایگزین (حالت ترکیبی، مالک ۲۰۲۶-۱۲-۱۷)

> مالک: «طوری باشه که یوقت اکانت مثلا مکس یا الترا کلود رو داشتیم بتونیم کدکس رو هم برای کمک به پروژه در کنار پروژه‌ها مثل هیدروژن … استفاده بکنیم.»

سه مقدار در `infra/compose/.env` (api و worker هنگام شروع می‌خوانند؛ `apps/api/src/hq_api/engine.py`):

- `HQ_ENGINE`: **موتور اصلی** (`codex` یا `claude`). مدل پیش‌فرض کارگاه و هر کاری که مدل خودش را ندارد.
- `HQ_ENGINE_HELPERS`: **کمک‌کارها**. روندی که مدل کمک‌کار را نام ببرد (مثلاً `gpt-6.2-sol` وقتی Claude اصلی است) روی همان کمک‌کار اجرا می‌شود و به موتور اصلی نگاشت نمی‌شود. نام موتوری که نه اصلی است نه کمک‌کار، به موتور اصلی نگاشت می‌شود.
- `HQ_ENGINE_FALLBACK`: وقتی هیچ حساب Claude جا ندارد (پر، ردشده یا خاموش)، نوبت Claude **به ترتیب** کجا برود: `codex`، `hydrogen`. پیش‌فرض: کمک‌کارها، بعد Hydrogen. Hydrogen همچنان پرچم خود مالک را دارد (`hydrogen_fallback` در `flows_off`).

جابه‌جایی نوبت به Codex مثل جابه‌جایی به Hydrogen ثبت می‌شود: `usage.codex` روی کار، `run_meta.codex` روی کار روز، یک رویداد در نشست و یک خط Audit. runner مدل Sol می‌گیرد و effort ‏`max` آنجا `xhigh` می‌شود. هر دو حالت پوشش داده شده‌اند: نوبتی که هنگام شروع جا ندارد (`dispatch` / `to_codex`)، و نوبتی که وسط کار به سقف می‌خورد (`finish` → `_requeue_claude(codex=True)`). Hydrogen برای مدل‌های `gemini-*` روی هر موتوری مثل قبل کار می‌کند.

مقدار نادرست هیچ‌وقت هاب را نمی‌خواباند: نام ناشناخته کنار گذاشته می‌شود و در `engine.problems()` و `hub-engine status` دیده می‌شود.

## ۰.۱ ایمنی کلید

- **یک اجرا در یک زمان** (قفل `~/engine-switch/.lock`).
- **دفتر قدم‌به‌قدم** در `~/engine-switch/journal.json`. اگر برق یا SSH وسط کار قطع شود، اجرای بعدی تا `resume` یا `rollback` جلو نمی‌رود.
- **عکس وضعیت پیش از هر تغییر** در `~/engine-switch/state/`: فایل `.env`، ردیف‌های دیتابیس، شناسهٔ ایمیج و ابزار متنی.
- **برگشت خودکار:** اگر قدمی شکست بخورد، همهٔ قدم‌های انجام‌شده به ترتیب عکس برمی‌گردند.
- **نگهبان کد:** Codex روی همین checkout کار می‌کند. اگر نقطه‌های کلید از کد زنده پاک شده باشند، کلید می‌ایستد و می‌گوید کدام نقطه. هیچ‌وقت کار Codex را رونویسی نمی‌کند. بازگرداندن نقطه‌ها از شاخهٔ `server/engine-switch-20261217` انجام می‌شود.
- **ایمیج:** فقط وقتی ساخته می‌شود که فایل‌های کلید در آن با checkout فرق داشته باشند (مقایسهٔ sha256). ایمیج قبلی با برچسب `coinepro-hq/api:pre-engine-<زمان>` نگه داشته می‌شود. ایمیج تازه **پیش از روشن شدن** باید خودآزمایی را پاس کند: بارگذاری کل برنامه به‌علاوهٔ آزمون قواعد موتور (`infra/engine-switch/selftest_engine.py`).
- **پس از ری‌استارت** سه شرط سخت بررسی می‌شود و اگر یکی برقرار نباشد، برگشت خودکار انجام می‌شود:
  - api و worker سالم‌اند؛
  - مقدارهایی که کانتینرها واقعاً می‌خوانند همان خواسته‌شده است؛
  - `engine.describe()` داخل api همان را می‌گوید و مشکلی ندارد.
  بعد از آن `verify-live` هم اجرا و نتیجه‌اش گزارش می‌شود.
- **نوبت‌های در حال اجرا** روی همان موتوری تمام می‌شوند که با آن شروع شده‌اند.

## ۱. بررسی سرور: چه چیزی دست Claude بود و حالا دست Codex است

بررسی ۱۷ دسامبر روی میزبان Hub-Center، هر هفت Incus (`hub`، `tradeyar`، `prochart`، `ighub`، `ighub-2`، `workshop-3`، `workshop-4`)، کانتینرها، تایمرها، دیتابیس، دیسک و حافظهٔ هر دو.

| لایه | تا ~۱۲ دسامبر (Claude) | الان (Codex، از ۱۲ تا ۱۴ دسامبر) | کلید |
|---|---|---|---|
| ساخت اتوماسیون‌ها (۳۳ ردیف `automations.flows`) | Opus 5.5 روی کارگاه با Claude Code | `gpt-6.2-sol` (۱۲ روشن xhigh، ۶ روشن high، ۱۵ paused) با `codex exec` در runner (`codex_job.py`) | کد: `HQ_ENGINE` |
| کد API (۲۲ فایل) | مدل‌های Claude | نام‌های Claude به‌زور به Sol تبدیل می‌شوند و مسیر Claude **رد** می‌شود (`retired_model`) | `hq_api/engine.py` |
| کارگاه‌ها | workshop و workshop-2 | چهار کارگاه آنلاین با برچسب `codex`. workshop-3 و workshop-4 تازه‌اند (runner `/opt/hq-codex/workshop-runner`) و تقسیم بار با `studio-balance.timer` روی میزبان است | Claude Code روی هر چهار نصب شد |
| تخصیص مدل عامل‌ها (`llm.assignments`، ۴۳ ردیف) | ۵ Opus، ۲۸ Sonnet، ۱۰ Haiku؛ holding روی `claude-max` | همه Sol؛ holding روی `chatgpt-plus` (غیرفعال)؛ ۹ اتصال همه disabled | جدول دوران Claude: `claude-assignments.csv` |
| منشور ۳۳ نقش (`agents/roles`) | مدل‌های Claude | Sol | نگاشت نام در `agents/runner.py` و `clients.py` |
| نگهبان (`hub-autowatch`، هر ۲ ساعت) | Haiku، گزارش در tmux همین نشست | Sol با `codex-text`؛ گزارش به نشست Codex هاب (`hq-codex-watch-review.timer` روی میزبان) | `codex-text` ⇄ `claude-text`، relay |
| دیده‌بان رشد (`hub-growth-scout`، ۳ بار در روز) | Opus، گزارش در tmux | Sol، گزارش به نشست Codex | همان |
| داوری تصویر (`pic_qc.py`)، کامنت یوتیوب | Opus | Sol با `codex-text` | همان |
| سریال DontCallZero | Claude | تولید، کارگردانی و داوری با Sol (`codex-text`، xhigh). عکس‌ها فقط ChatGPT Chat (6 Pro، بعد Instant) طبق قانون مالک. ریل عصر به گفت‌وگوی Codex مالک (`dontcallzero-codex-delivery.timer`) | `codex-text` ⇄ `claude-text`؛ ریل‌ها با relay به همین نشست |
| نشست هر شرکت | Claude Remote-Control در tmux (از ۱۲-۰۹) | **هر دو:** `codex-company-remote.service` در hub/tradeyar/prochart/ighub و Claude RC (از ۱۲-۱۷ دوباره روشن با jalali.claude) | Codex Remote خاموش یا روشن؛ Claude RC همیشه روشن |
| حافظه | `~/.claude/projects/-home-Hub/memory/` | میزبان `/home/hub/Documents/Codex/2026-12-13/new-chat-2/outputs/PROJECT_MEMORY.md` (حدود ۴۶۵KB، از ۱۲-۱۳)، `AGENTS.md` هر Incus در `/var/lib/hq-codex/remote-*/` | این سند پل بین دو حافظه است |
| ورود Codex | — | `hq-codex-sync-auth.timer` روی میزبان (هر ۶ ساعت) نشست دسترسی را به Incusها می‌دهد | دست نمی‌خورد |
| تصویر ChatGPT (egress) | — | `chatgpt-web.yaml` نسخهٔ `2026-12-13.3`: Chat، 6 Pro، بعد Instant؛ حافظهٔ browser-web ۱۶۶۴m | به موتور ربطی ندارد؛ می‌ماند |

همچنین از Codex: مهاجرت 0072 (ادامهٔ سفارش‌ها؛ مستقیم با SQL نصب شده و Alembic هنوز 0070 است)، `studio-balance` (`placement.sql`)، `MEM_API=640m`. هیچ‌کدام وابسته به موتور نیستند و در هر دو حالت می‌مانند.

**تغییرات کد Codex commit نشده‌اند.** ۱۸۹ فایل در checkout زنده (`server/p39-deploy` روی `3b2cdbd1`) تغییر کرده‌اند. عکس آن‌ها همراه کلید روی شاخهٔ `server/engine-switch-20261217` push شد.

## ۲. کلید چه چیزی را عوض می‌کند

| # | لایه | to-claude | to-codex |
|---|---|---|---|
| ۱ | سیاست OpenBao | `hq-api` می‌تواند `kv/claude-runtime/oauth-3` را بخواند | — |
| ۲ | دیتابیس | `llm.assignments` از `claude-assignments.csv` (holding روی `claude-max-3`)؛ `claude-max-3` روشن | `llm.assignments` از آخرین عکس `before-to-claude`؛ `claude-max-3` خاموش |
| ۳ | کد و کانتینرها | `.env`: `HQ_ENGINE=claude`؛ ساخت ایمیج api (اگر کلید در آن نیست) و claude-runtime؛ بالا آمدن claude-runtime؛ `up --no-deps api worker llm-router` | `HQ_ENGINE=codex`؛ توقف claude-runtime؛ همان up |
| ۴ | ابزار متنی | `/opt/hq-codex/bin/codex-text` ← `claude-text` در جعبهٔ هاب **و در هر کارگاه** (tradeyar، workshop-3، workshop-4؛ بررسی تصویر `pic_qc` از آن استفاده می‌کند)؛ حساب کاربر studio در `/var/lib/hq-codex/studio/claude-oauth.token`؛ اصل همه‌جا `codex-text.codex` می‌ماند | اصل همه‌جا، بایت‌به‌بایت، برمی‌گردد |
| ۵ | گزارش‌ها | دو تایمر Codex روی میزبان خاموش؛ `claude-relay.timer` روشن (هر ۲ دقیقه یک مورد در tmux `CoinePro-HQ`: `[AUTOWATCH …]`، `[SCOUT …]`، `[DCZ REEL …]`) | برعکس |
| ۶ | تریدیار (۱۲-۱۸) | دو نام `claude-bridge` و `codex-bridge` به Claude: پل اصلی Claude (`tradeyar/claude-bridge:3.0.0`، حساب `oauth-3`، Sonnet، بدون docker.sock و کلید SSH) و مبدل `claude_codex_compat.py` روی نام Codex؛ آزمایش زنده (PONG)، اگر نشد خودش به Codex برمی‌گردد | فایل compose دقیق Codex (`/etc/tradeyar/engine/codex.yml`) برمی‌گردد؛ آزمایش زنده |
| ۷ | نشست‌ها | `codex-company-remote` و Claude RC در همهٔ Incusها **روی هر موتور روشن می‌مانند** (مالک ۱۲-۱۸: بیکار توکن نمی‌خورند و ورود دوباره لازم نمی‌شود) | همان |

در کد، `HQ_ENGINE` (`apps/api/src/hq_api/engine.py`) این‌ها را تعیین می‌کند:
- مدل ساخت کارگاه (`hands.MODEL`، `flows.DEFAULT_BUILD_MODEL`، `settings.workshop_model`). Codex: `gpt-6.2-sol`/high. Claude: `claude-opus-5-5`/max، مثل قبل از Codex.
- نگاشت نام‌ها: کار، منشور یا تخصیصی که با نام موتور دیگر ذخیره شده روی موتور فعلی اجرا می‌شود. Claude: Sol xhigh ← Opus، Sol high ← Sonnet. Codex: هر Claude ← Sol.
- `servers.create_job`، `dispatch`، `is_codex_job` و `runner_job`. روی Claude توکن حساب هاب مثل قبل همراه کار می‌رود. کارهای Sol که از قبل در صف‌اند روی runner Codex تمام می‌شوند.
- ردیف‌های `automations.flows` عوض **نمی‌شوند**، چون `model_on` نام را هنگام ساخت کار روز جابه‌جا می‌کند.

حساب جدید Claude (jalali.claude@gmail.com) در جایگاه سوم است: `claude-max-3` و `kv/claude-runtime/oauth-3`. توکن‌های `oauth` و `oauth-2` (دو سازمان غیرفعال‌شده) **دست نخوردند** (قانون ۵ CLAUDE.md). runner هاب حساب ۳ را اول امتحان می‌کند.

## ۳. پیش‌شرط‌ها (preflight خودش بررسی می‌کند و اگر نبود می‌ایستد)

1. **دیسک میزبان:** دست‌کم ۸ گیگ آزاد روی `/`. روز بررسی ۶٫۷ گیگ بود (۹۸٪). بعد از پاکسازی ۱۲-۱۷ به **۳۵ گیگ** رسید (۸۴٪).
2. **توکن حساب Claude برای کارگاه‌ها:** مالک یک بار `claude setup-token` را با لینک و کد انجام می‌دهد، سپس `make claude-token SLOT=3`. preflight با یک فراخوانی واقعی آزمایش می‌کند.
3. **Claude Code برای کاربر studio روی هر چهار کارگاه** (اگر Claude روشن باشد): انجام شد.
4. **runner آنلاینی که Codex دارد** (اگر Codex اصلی یا کمک‌کار باشد).
5. **نگهبان کد:** همهٔ نقطه‌های کلید در checkout زنده باشند.

(Claude Code در workshop-3 و workshop-4 روی 2.1.351 نصب شد؛ hub و tradeyar از قبل داشتند.)

## ۴. آنچه هنگام جابه‌جایی باید دانست

- **کاری که وسط ساخت است:** نوبت بعدی‌اش روی موتور جدید اجرا می‌شود. پوشه همان است، ولی نشست Codex برای Claude قابل ادامه نیست (و برعکس)، پس نوبت از روی `NOTES.md` پوشه ادامه پیدا می‌کند.
- **تغییر کد زنده:** to-claude ایمیج api را از checkout زنده می‌سازد، که کار commit‌نشدهٔ Codex را هم دارد.
- **Codex خودِ میزبان** (`/home/hub/.codex`، گفت‌وگوی مالک با Codex) خاموش نمی‌شود. فقط نشست‌های Remote شرکت‌ها و تایمرهایی که به Codex گزارش می‌دهند خاموش می‌شوند.
- بعد از هر جابه‌جایی، `hub-engine status` و یک دور `verify-live` اجرا شود.

## ۵. تریدیار در کلید (مالک ۲۰۲۶-۱۲-۱۸)

همهٔ کارهای متنی هوشمند تریدیار (سئو، بلاگ، خبر، تصویر خبر، پنل ادمین، KLEOS، ARGUS) از دو نام داکری رد می‌شوند:
- `claude-bridge`: کلاینت‌های قدیمی (`claude_client.py`).
- `codex-bridge`: ایمیج‌هایی که Codex ساخت (`CODEX_BRIDGE_URL`).

حالت در `/etc/tradeyar/codex-bridge.yml` است، فایلی که همهٔ اجراهای compose تریدیار دارند؛ پس استقرار بعدی پل‌ها حالت را نگه می‌دارد. فقط همین دو کانتینر بازساخته می‌شوند. ربات، اسکنر، معامله و وب دست نمی‌خورند.
- **ابزار:** `infra/engine-switch/tradeyar/ty-engine` با دستورهای `status`، `check`، `claude` و `codex`، که hub-engine با گام `tradeyar` صدا می‌زند.
- **فایل‌ها:** منبع‌ها در `/etc/tradeyar/engine/src`. توکن در `/etc/tradeyar/engine/claude-bridge.env` (root، 600).
- **آزمون جدا (۱۲-۱۸، با کانتینرهای موقت روی شبکهٔ جدا):** سلامت، پاسخ، ادامهٔ گفتگو با session، استریم و رد رمز اشتباه، همه سبز.
- **مدل:** Opus روی CLI ایمیج قدیمی (2.1.240) پشتیبانی نمی‌شود، پس همه Sonnet 5.5 است، مثل قبل از Codex.
- **پس از ورود حساب Claude تازه:** `hub-engine tradeyar-sync` توکن تازه را به پل می‌دهد.

## ۶. در اضطراری مالک (بدون Claude و Codex)

**Termius:** `owner@65.109.212.82`، پورت `1367`، با رمز owner. ForceCommand همان `/usr/local/bin/hub-claude` است (منبع: `infra/engine-switch/hub-door`؛ نسخهٔ قبلی `hub-claude.20261209`). اگر SSH هم بسته بود، از کنسول وب هتزنر وارد شو و `sudo hub-claude` بزن.

منو هیچ هوش مصنوعی‌ای لازم ندارد:

| # | کار |
|---|---|
| ۱–۳ | باز کردن سشن Claude هاب، سشن Codex هاب، یا سشن Claude یک شرکت (خروج بی‌توقف: Ctrl+b بعد d) |
| ۴ | وضعیت کامل (`hub-engine status`) |
| ۵ / ۶ | کل سرور ← Claude یا ← Codex. با تایپ کلمهٔ `claude` یا `codex` تأیید می‌شود. داخل tmux `engine` اجرا می‌شود و قطع گوشی آن را نمی‌بُرد |
| ۷ | برگشت به قبل از آخرین سوییچ (با تایپ `back`) |
| ۸ | ورود حساب Claude، قدیمی یا تازه (`claude-login`). توکن پنهان می‌ماند، پیش از ذخیره آزمایش می‌شود، قبلی نگه داشته می‌شود و تریدیار به‌روز می‌شود |
| ۹ | ورود حساب Codex، قدیمی یا تازه: ورود اصلی میزبان (`codex login --device-auth`)، سپس پخش به همه‌جا (`hq-codex-sync-auth`)، و یک ورود جدا برای پل Codex تریدیار |

نشست‌های Remote-Control، چه Claude شرکت‌ها و چه سشن هاب، ورود جدای خود را دارند. اگر حساب عوض شد، هر کدام را از منو باز کن و `/login` بزن.

## ۷. بازبینی و آزمون‌های ۱۲-۱۸ (پیش از هر سوییچ واقعی)

**نسخهٔ محافظت‌شده:** کلید در `/opt/hub-engine` (مالک root) است، بیرون از checkout زنده‌ای که Codex ویرایش می‌کند. منو همین نسخه را اجرا می‌کند. هر تغییری در `infra/engine-switch` باید دوباره در `/opt/hub-engine` نصب شود.

**اصلاح‌های همین بازبینی:**
- تریدیار دیگر کل سوییچ را نگه نمی‌دارد و برنمی‌گرداند؛ فقط هشدار می‌دهد.
- سوییچ به Codex ایمیج سالم را نگه می‌دارد و دوباره نمی‌سازد.
- نگهبان کد فقط وقتی جلوی سوییچ را می‌گیرد که ساخت ایمیج لازم باشد.
- «وضعیت» با خرابی پایگاه داده از کار نمی‌افتد.
- `secrets.py` به فهرست فایل‌های سنجیده اضافه شد.
- **لایهٔ ابزار متنی کارگاه‌ها اضافه شد.** پیش از این، روی Claude بررسی تصویر کارگاه‌ها هنوز به Codex وابسته بود.
- **خواندن توکن در `claude-login` درست شد.** خطی که پس از توکن می‌آمد ورود درست را رد می‌کرد.
- منو: خلاصهٔ فارسی، نتیجهٔ فارسی، ادامهٔ سوییچ نیمه‌کاره (`r`) و هشدار سوییچ نیمه‌کاره.

**آزمون‌های سبز:**
- **رفت‌وبرگشت واقعی تریدیار** (حدود ۲۵ ثانیه در هر جهت) با کلاینت‌های خود اپ: `codex_client.chat_sync`، `claude_client.chat` و `chat_stream`، روی Claude و دوباره روی Codex. فایل compose بایت‌به‌بایت برگشت و هیچ سرویس دیگری بازنشد.
- ساخت ایمیج api از کد فعلی: self-test با ۰ خطا.
  - **فرق ایمیج زنده با کد:** فقط فایل‌های کلید، به‌علاوهٔ مهاجرت `0072` Codex که اجرا نمی‌شود، چون سوییچ `--no-deps` است.
- ساخت ایمیج claude-runtime.
- ابزار متنی Claude با کاربر Hub، و با کاربر studio در سه کارگاه (متن و تصویر).
- رفت‌وبرگشت ابزار متنی workshop-4: بایت‌به‌بایت برگشت.
- `claude-login` با توکن خراب (هیچ چیز عوض نشد) و توکن درست (ذخیره، PONG). توکن روی صفحه دیده نشد.
- منو با کاربر owner، از هر دو راه ForceCommand و `sudo hub-claude`.
- اجرای سوییچ داخل tmux.
- قفل اجرای هم‌زمان و حالت سوییچ نیمه‌کاره.
- اجرای خشک هر دو جهت؛ `check` هر دو جهت آماده است.
- shellcheck و ruff روی همهٔ فایل‌ها پاک است.

## ۸. رفت‌وبرگشت واقعی کل سرور (۲۰۲۶-۱۲-۱۸، به خواست مالک)
- **تلاش اول (۰۶:۱۶Z) در مرحلهٔ پایگاه داده ایستاد:** ردیف تازهٔ `claude-max-3` با `fallback_priority = 0` قید `> 0` را می‌شکست. کلید خودش برگشت و هیچ چیز عوض نشد. اصلاح: `NULL`، مثل بقیهٔ حساب‌های اشتراکی. همهٔ دستورهای پایگاه داده هر دو جهت و rollback دستی، داخل یک تراکنش برگشت‌خورده آزموده شدند.
- **to-claude (۰۶:۱۷Z):** هر ۹ مرحله سبز. ایمیج تازه ساخته شد و از آزمون خودکار گذشت. ۴۳ تخصیص روی Claude رفتند (Sonnet ۲۸، Haiku ۱۰، Opus ۵) و `claude-max-3` روشن شد. claude-runtime با حساب‌های ۲ و ۳ بالا آمد. ابزار متنی هاب و سه کارگاه روی Claude رفتند و پل تریدیار PONG داد. `verify-live` سبز بود.
- **تماس واقعی از مسیر هاب:** روتر برای `kv/claude-runtime/oauth-3` حساب «3» را می‌فرستد. `claude-runtime /v1/run` با حساب ۳ در ۲٫۶ ثانیه «PONG» داد.
- **to-codex (۰۶:۳۹Z):** هر ۹ مرحله سبز. ایمیج نگه داشته شد (آزمون خودکار) و پل تریدیار PONG داد. `verify-live` سبز بود. ۴۳ ردیف تخصیص ردیف‌به‌ردیف با عکس پیش از آزمون مقایسه شدند: ۰ تفاوت. DRIFT هیچ.
- **زمان:** خود سوییچ حدود ۲ تا ۴ دقیقه طول می‌کشد. `make verify-live` بعد از آن ۱۰ تا ۱۳ دقیقهٔ دیگر می‌برد. حالا پیش از آن یک خط فارسی می‌گوید سوییچ کامل شده و بررسی نهایی در جریان است.

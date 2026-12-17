# کلید موتور: Codex ⇄ Claude (۲۰۲۶-۱۲-۱۷)

> مالک: «هر وقت خواستیم بین کدکس و کلود مثل یک دکمه سوییچ بکنیم … بتونم اینجا بهت بگم که کدکس کنار رفت و همه چیز دست خودته، تاییدیه بدی و انجام بدی.»

**دستور:** `hub-engine status` · `hub-engine to-claude [--dry]` · `hub-engine to-codex [--dry]`
(روی هاب با کاربر `Hub`؛ کد: `infra/engine-switch/`؛ نشانی: `/home/Hub/bin/hub-engine`).
هر اجرا یک عکس از وضعیت در `~/engine-switch/state/` و یک خط در `~/engine-switch/LOG.md` می‌گذارد. کلید **چیزی را حذف نمی‌کند**؛ فقط روشن و خاموش می‌کند و نام مدل‌ها را جابه‌جا می‌کند.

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
| ۴ | ابزار متنی | `/opt/hq-codex/bin/codex-text` ← `claude-text` (اصلش `codex-text.codex` می‌ماند) | اصل برمی‌گردد |
| ۵ | گزارش‌ها | دو تایمر Codex روی میزبان خاموش؛ `claude-relay.timer` روشن (هر ۲ دقیقه یک مورد در tmux `CoinePro-HQ`: `[AUTOWATCH …]`، `[SCOUT …]`، `[DCZ REEL …]`) | برعکس |
| ۶ | نشست‌ها | `codex-company-remote` در چهار Incus خاموش؛ Claude RC اگر خاموش بود روشن می‌شود | Codex Remote روشن؛ Claude RC هم می‌ماند |

در کد، `HQ_ENGINE` (`apps/api/src/hq_api/engine.py`) این‌ها را تعیین می‌کند:
- مدل ساخت کارگاه (`hands.MODEL`، `flows.DEFAULT_BUILD_MODEL`، `settings.workshop_model`). Codex: `gpt-6.2-sol`/high. Claude: `claude-opus-5-5`/max، مثل قبل از Codex.
- نگاشت نام‌ها: کار، منشور یا تخصیصی که با نام موتور دیگر ذخیره شده روی موتور فعلی اجرا می‌شود. Claude: Sol xhigh ← Opus، Sol high ← Sonnet. Codex: هر Claude ← Sol.
- `servers.create_job`، `dispatch`، `is_codex_job` و `runner_job`. روی Claude توکن حساب هاب مثل قبل همراه کار می‌رود. کارهای Sol که از قبل در صف‌اند روی runner Codex تمام می‌شوند.
- ردیف‌های `automations.flows` عوض **نمی‌شوند**، چون `model_on` نام را هنگام ساخت کار روز جابه‌جا می‌کند.

حساب جدید Claude (jalali.claude@gmail.com) در جایگاه سوم است: `claude-max-3` و `kv/claude-runtime/oauth-3`. توکن‌های `oauth` و `oauth-2` (دو سازمان غیرفعال‌شده) **دست نخوردند** (قانون ۵ CLAUDE.md). runner هاب حساب ۳ را اول امتحان می‌کند.

## ۳. پیش‌شرط‌های to-claude (preflight خودش بررسی می‌کند و اگر نبود می‌ایستد)

1. **دیسک میزبان:** دست‌کم ۱۲ گیگ آزاد روی `/` برای ساخت ایمیج. در روز بررسی **۶٫۷ گیگ** بود (۹۷٪).
2. **توکن حساب Claude برای کارگاه‌ها:** مالک یک بار `claude setup-token` را با لینک و کد انجام می‌دهد، سپس `make claude-token SLOT=3`. preflight با یک فراخوانی واقعی آزمایش می‌کند.
3. **Claude Code برای کاربر studio روی هر چهار کارگاه:** انجام شد. workshop-3 و workshop-4 روی 2.1.351، hub و tradeyar از قبل.

## ۴. آنچه هنگام جابه‌جایی باید دانست

- **کاری که وسط ساخت است:** نوبت بعدی‌اش روی موتور جدید اجرا می‌شود. پوشه همان است، ولی نشست Codex برای Claude قابل ادامه نیست (و برعکس)، پس نوبت از روی `NOTES.md` پوشه ادامه پیدا می‌کند.
- **تغییر کد زنده:** to-claude ایمیج api را از checkout زنده می‌سازد، که کار commit‌نشدهٔ Codex را هم دارد.
- **Codex خودِ میزبان** (`/home/hub/.codex`، گفت‌وگوی مالک با Codex) خاموش نمی‌شود. فقط نشست‌های Remote شرکت‌ها و تایمرهایی که به Codex گزارش می‌دهند خاموش می‌شوند.
- بعد از هر جابه‌جایی، `hub-engine status` و یک دور `verify-live` اجرا شود.

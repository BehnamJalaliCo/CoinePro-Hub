"""⟨2026-11-10⟩ «تأیید و انتشار» (contract §44.5): the owner's tap on a file of his own session
publishes it.

The owner, 2026-11-10: «این برو بیا و هی مهر بکن و اینو مجوز بده … آزار و اذیت میده منو». What
goes out and can be taken back (a reel, a post, a story) needs his word once, in the session, on
the file itself: no second card, no passkey. The passkey stays for money, deleting for good,
keys and access, and a destructive command on a server.

Nothing here is a new way out of the hub. Instagram, for every company, lives on IG-Hub (the
owner's decision of 2026-11-08), and a server publishes through its own runner (§26.1b, the
`publish` job: the files, the caption, a command that prints `{external_id, url}`). So the tap
makes one `publish` job on IG-Hub's server with the company's own `publish_command` (a
non-secret setting of its Instagram connection, registered by the holding's technical team with
`connection.set`). The job is the record: the session reads its publishes from the jobs.

A company whose publish command is not registered yet is never the owner's step: the technical
work is made by code, once, under the order, and the session says so.

⟨§45⟩ The owner's standing permission (2026-11-10: «به صورت خودکار از روز دوم انجام بشه … نه اینکه
هر بار من تایید کنم. ۱۰۰ تا کارگروه راه بندازم اونوقت باید روزی صد بار تایید بدم»). His word can
be given once for a working group instead of once for each output: a company's membership carries
`publish` (`auto`: the hub sends the package of each routine's delivered work by itself, on that
word; `ask`, the default: each output waits for his tap, here or in «خروجی‌ها»). Both go out through
the same job. The package is the newest output of the routine's work that holds a video (else an
image), its cover an image of the same output, its caption the output's `caption.txt`. A package
without a caption is never sent on a standing word: it waits for his tap and says so.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import re
from datetime import UTC, datetime, timedelta
from typing import Any, Literal
from uuid import UUID

from hq_api import audit, events
from hq_api.db import Tx
from hq_api.domain import connections as CN
from hq_api.domain import gate
from hq_api.domain import humanize as HZ
from hq_api.domain import order_report as OR
from hq_api.domain import servers as SV
from hq_api.errors import ApiError
from hq_api.principal import Principal

log = logging.getLogger("hq_api.session_publish")

Kind = Literal["reel", "post", "story", "carousel"]
State = Literal[
    "publishing", "scheduled", "published", "failed", "waiting_seal", "waiting_setup", "cancelled"
]  # as OR's; fmt: skip
CAPTION_MAX = 2200
TIMEOUT_S = 900
KIND_FA = {"reel": "ریلز", "post": "پست", "story": "استوری", "carousel": "اسلاید"}
OWNER_FA = "مدیر کل"
SYSTEM_FA = "سامانه"
LIVE = ("queued", "running", "awaiting_seal")
SERVICE = Principal(kind="service", code="publish", role="service")

TAPPED_FA = "«تأیید و انتشار»: {kind} «{name}» به @{account} میرود"
SETUP_FA = (
    "مسیر انتشار اینستاگرام {company} روی {server} هنوز ثبت نشده؛ تیم فنی هلدینگ وصلش میکند و "
    "خبرش همین‌جا می‌آید. کاری از تو لازم نیست."
)
SETUP_NOBODY_FA = (
    "مسیر انتشار اینستاگرام {company} روی {server} هنوز ثبت نشده و کسی در تیم فنی نیست که وصلش کند."
)
# ⟨2026-11-11⟩ the team's work for it was delivered today and the route is still not ready: no work
# is open until the next day's (connections.tech_work_of), and this says so
SETUP_AGAIN_FA = (
    "مسیر انتشار اینستاگرام {company} روی {server} هنوز ثبت نشده؛ تیم فنی هلدینگ امروز یک بار "
    "سراغش رفته و تا یک روز دیگر دوباره سراغش میرود. کاری از تو لازم نیست."
)
# the team's work for it failed (or was cancelled) a moment ago: the next one comes after a
# cool-down (connections.TECH_AFTER_FAIL), never one a tick
SETUP_SOON_FA = (
    "مسیر انتشار اینستاگرام {company} روی {server} هنوز ثبت نشده؛ تیم فنی هلدینگ سراغش رفته و "
    "کمی بعد دوباره سراغش میرود. کاری از تو لازم نیست."
)
DONE_FA = "منتشر شد: {kind} در @{account}"
FAILED_FA = "انتشار {kind} در @{account} انجام نشد: {why}"
NOT_MEDIA_FA = "فقط ویدیو یا تصویر منتشر میشود."
PICK_ACCOUNT_FA = "این شرکت چند حساب دارد؛ یکی را انتخاب کن."
# ⟨§45⟩ the standing permission
GROUPS = Principal(kind="service", code="groups", role="service")
CAPTION_NAMES = ("caption.txt", "caption.md")
# ⟨§46⟩ the package's comment rule (the word viewers are asked to comment, the private reply,
# its link), the time a publication is set for, and asking IG-Hub again how it stands
COMMENT_NAMES = ("comment.txt", "comment.md")
PENDING = "pub:"  # the command's external id while scheduled, or while Meta prepares the file
# ⟨§51⟩ the command's external id once IG-Hub cancelled the publication it held
CANCELLED = "cancelled:"
CANCEL_CODE = "publish_cancelled"  # the hub's own job, cancelled before any runner took it
TRANSIENT = ("timed_out", "not_started")  # a check the runner never answered: asked again
# a check (or a cancel) the hub itself took back before it was answered (a kill switch, the
# server detached): the publication IG-Hub holds is untouched, so it is asked about again
HELD = ("company_locked", "server_detached")
CHECK_AFTER = timedelta(seconds=90)
CHECK_EVERY = timedelta(minutes=3)
CHECK_FOR = timedelta(hours=6)
# ⟨2026-11-16⟩ the owner: «هر وقت پیجی بسته بود به محض باز شدن ... همه اونایی که موندند ارسال
# بشوند»: one IG-Hub holds for a page Instagram closed for a while (its answer says `held`) is
# asked about every 10 minutes for as long as it waits (up to the 8 days of FOLLOW_SQL), not for 6
# hours only; IG-Hub sends it once the page loads
CHECK_HELD = timedelta(minutes=10)
HELD_PAGE_FA = "پیج فعلاً در دسترس نیست (اینستاگرام بسته‌اش کرده)؛ به محض باز شدن خودش منتشر میشود"

CHECK_TIMEOUT_S = 120
# ⟨2026-11-27⟩ the owner: automation heals itself and never loses a day's post. A publication's
# job the runner never ran (`TRANSIENT`: the runner restarted or its link dropped while the hub
# handed the job over; 2026-11-20 and 2026-11-27 a story and a reel were lost so) is sent again by
# itself under the same IG-Hub key (`meta.key`: IG-Hub makes one publication per key, so a job
# that did reach it can never post twice), up to RESEND_MAX times, each after its wait; the
# publication stays scheduled/publishing meanwhile. Only the last one's failure is a failure, and
# the owner is told. A Trial Reel copy (trial_reels.py tries its own) and a rule's job are not.
RESEND_MAX = 3
RESEND_AFTER = (timedelta(minutes=2), timedelta(minutes=5), timedelta(minutes=10))
RESEND_WITHIN = timedelta(hours=3)  # a failure older than this is history, never sent again
RESENT_FA = "IG-Hub این {kind} را نگرفت (@{account})؛ دوباره فرستاده شد ({n} از {of})"
# (a notification's title is humanized: a page's handle would not survive it; the body and the
# order's steps name it)
GAVE_UP_TITLE_FA = "انتشار خودکار {kind} پس از {n} بار فرستادن انجام نشد"
SOON = timedelta(minutes=2)  # a time this near is «now»
FAR = timedelta(days=365)
CAROUSEL_MAX = 10
SCHEDULED_FA = "زمان‌بندی شد: {kind} در @{account}، {when}"
QUEUED_FA = "اینستاگرام دارد {kind} را آماده میکند (@{account})؛ نتیجه همین‌جا می‌آید"
AT = re.compile(r"^([01]?\d|2[0-3]):([0-5]\d)$")
CAPTION_FILE_MAX = 64 * 1024
SWEEP_DAYS = 3
WORK_DONE = ("done", "delivered")
AUTO_SENT_FA = "انتشار خودکار: {kind} به @{account} میرود"
AUTO_DONE_FA = "خودکار منتشر شد: {kind} در @{account}"
AUTO_FAILED_FA = "انتشار خودکار {kind} در @{account} انجام نشد: {why}"
NO_PACKAGE_FA = "کار این نوبت بسته‌ای برای انتشار نداشت (ویدیو یا تصویر با کپشن)؛ چیزی منتشر نشد."
NO_CAPTION_FA = "ویدیوی این نوبت کپشن نداشت؛ خودکار منتشر نشد و با یک لمس تو میرود."
# ⟨2026-11-11⟩ the very line the working group's page and the desk card say of a route not ready
WAIT_SETUP_FA = "مسیر انتشار این شرکت را تیم فنی وصل میکند؛ بعد خودش منتشر میشود."
ALREADY_FA = "این بسته را خودت پیش‌تر منتشر کرده‌ای؛ دوباره فرستاده نشد."
PICK_STANDING_FA = "این شرکت چند حساب دارد و حساب انتشار خودکار این کارگروه انتخاب نشده است."
HELD_TITLE_FA = "انتشار خودکار «{group}» ({company}) منتظر توست"
# ⟨§51⟩ cancelling a publication IG-Hub still holds
CANCEL_ASKED_FA = "لغو انتشار: {kind} در @{account}"
CANCEL_DONE_FA = "لغو شد: {kind} در @{account} منتشر نمیشود"
CANCEL_FAILED_FA = "لغو {kind} در @{account} انجام نشد: {why}"
CANCEL_NOTE_FA = "لغو انجام نشد ({why})؛ از تقویم خود IG-Hub هم میشود لغوش کرد."
CANCELLING_FA = "در حال لغو"
NOT_CANCELLABLE_FA = "این انتشار دیگر لغوشدنی نیست."
STILL_SENDING_FA = "فایل هنوز در راه IG-Hub است؛ چند لحظه بعد دوباره لغو کن."
# ⟨§47⟩ a package whose topic was said before is not sent by itself
DUPLICATE_FA = (
    "موضوع این نوبت پیش‌تر گفته شده («{title}»، {day})؛ خودکار منتشر نشد. اگر همین را میخواهی، "
    "با یک لمس تو میرود."
)
# ⟨§52⟩ Instagram publishes JPEG pictures only
JPEG = "image/jpeg"
JPEG_QUALITY = 92
JPEG_SIDE = 4096
NOT_A_PICTURE_FA = "تصویر «{name}» خوانده نشد و به JPEG تبدیل نشد."
FAILED_TITLE_FA = "انتشار خودکار «{group}» ({company}) انجام نشد"


SessionPublish = OR.SessionPublish


def _line(who: str, what: str) -> dict[str, Any]:
    """A step of the session as written: an account's handle and a post's link are what the
    owner reads here, so they are not passed through the humanizer (it takes them for codes)."""
    return {"at": datetime.now(UTC).isoformat(), "who_fa": who, "what_fa": what[:500]}


def _cfg(row: dict[str, Any] | None) -> dict[str, Any]:
    cfg = (row or {}).get("config") or {}
    return json.loads(cfg) if isinstance(cfg, str) else dict(cfg)


def _when(raw: Any) -> datetime | None:
    """A time with its zone, or None."""
    try:
        t = datetime.fromisoformat(str(raw))
    except ValueError:
        return None
    return t if t.tzinfo is not None else None


def _pending(j: dict[str, Any]) -> bool:
    """The command answered `pub:<id>` and no link: IG-Hub holds it for its time, or Meta is
    still preparing the file. The hub asks again (follow_up)."""
    result = OR._j(j.get("result")) or {}
    ext = str(result.get("external_id") or "")
    return str(j["state"]) == "done" and ext.startswith(PENDING) and not result.get("url")


def _waiting(meta: dict[str, Any]) -> State:
    when = _when(meta.get("scheduled_at"))
    return "scheduled" if when is not None and when > datetime.now(UTC) else "publishing"


def _resends(meta: dict[str, Any]) -> int:
    """How many times this publication was sent again by itself (`meta.resend`)."""
    try:
        return max(0, int(meta.get("resend") or 0))
    except (TypeError, ValueError):
        return 0


def _chained(meta: dict[str, Any]) -> bool:
    """A later job of a publication's chain: a question, a cancel, or a resend of its first job."""
    return bool(meta.get("check") or meta.get("cancel") or meta.get("resend"))


def _never_ran(j: dict[str, Any]) -> bool:
    """A publication's own job (not a question, a cancel, a rule or a Trial Reel copy) that ended
    without the runner running it."""
    args = OR._j(j["args"]) or {}
    meta = args.get("meta") or {}
    return (
        str(j["state"]) == "failed"
        and str(j.get("error_code") or "") in TRANSIENT
        and not (meta.get("check") or meta.get("cancel"))
        and not args.get("rule_for")
        and not args.get("trial")
    )


def _resendable(j: dict[str, Any], now: datetime | None = None) -> bool:
    """⟨2026-11-27⟩ It is sent again (follow_up): it never ran, its tries are not used up, and it
    ended within RESEND_WITHIN (an older one is history: failed)."""
    if not _never_ran(j):
        return False
    meta = (OR._j(j["args"]) or {}).get("meta") or {}
    ended = j.get("finished_at") or j.get("created_at")
    if not isinstance(ended, datetime):
        return False
    return _resends(meta) < RESEND_MAX and ended > (now or datetime.now(UTC)) - RESEND_WITHIN


def _state(j: dict[str, Any]) -> State:
    st = str(j["state"])
    meta = (OR._j(j["args"]) or {}).get("meta") or {}
    asks = meta.get("check") or meta.get("cancel")
    if st in ("queued", "running"):
        # a question (or ⟨§51⟩ a cancel) on its way: what it asks about stands as it stood
        return _waiting(meta) if asks else "publishing"
    if st == "awaiting_seal":
        return "waiting_seal"
    if st == "done":
        ext = str((OR._j(j.get("result")) or {}).get("external_id") or "")
        if ext.startswith(CANCELLED):
            return "cancelled"
        return _waiting(meta) if _pending(j) else "published"
    if str(j.get("error_code") or "") == CANCEL_CODE:
        return "cancelled"  # ⟨§51⟩ he cancelled it before it reached IG-Hub
    if meta.get("cancel"):
        return _waiting(meta)  # ⟨§51⟩ a cancel IG-Hub refused: the publication still stands
    code = str(j.get("error_code") or "")
    if meta.get("check") and (code in TRANSIENT or (st == "cancelled" and code in HELD)):
        return _waiting(meta)  # the question was never answered: it is asked again
    if _resendable(j):
        return _waiting(meta)  # ⟨2026-11-27⟩ never ran: it is sent again by itself
    return "failed"


def view(j: dict[str, Any]) -> SessionPublish:
    args = OR._j(j["args"]) or {}
    result = OR._j(j.get("result")) or {}
    s = args.get("session") or {}
    meta = args.get("meta") or {}
    files = args.get("files") or []
    state = _state(j)
    url = str(result.get("url") or "") or None
    note = None
    if state == "failed":
        note = HZ.humanize(str(j.get("summary_fa") or "")) or "پلتفرم انتشار را نپذیرفت"
    elif state == "waiting_seal":
        note = "دستور انتشار این سرور مُهر تو را میخواهد."
    elif meta.get("cancel") and state in ("scheduled", "publishing"):
        # ⟨§51⟩ a cancel on its way, or one IG-Hub refused (the publication still stands)
        if str(j["state"]) in ("queued", "running"):
            note = CANCELLING_FA
        else:
            why = HZ.humanize(str(j.get("summary_fa") or "")) or "IG-Hub نپذیرفت"
            note = CANCEL_NOTE_FA.format(why=why)[:500]
    if state in ("scheduled", "publishing") and note is None and result.get("held"):
        note = HELD_PAGE_FA
    words = (meta.get("comment") or {}).get("keywords") or []
    return SessionPublish(
        job=str(j["id"]),
        output=s.get("output"),
        file_id=str(s.get("file_id") or ""),
        file_name=s.get("file_name") or ((files or [{}])[0] or {}).get("name"),
        cover_name=s.get("cover_name")
        or next((x.get("name") for x in files if x.get("role") == "cover"), None),
        kind=args.get("kind") if args.get("kind") in KIND_FA else "post",
        account=args.get("account"),
        state=state,
        url=url if url and url.startswith(("https://", "http://")) else None,
        note_fa=note,
        at=j.get("created_at"),
        published_at=j.get("finished_at") if state == "published" else None,
        auto=bool(args.get("standing")),
        scheduled_at=_when(meta.get("scheduled_at")),
        comment=str(words[0]) if words else None,
        files=max(1, int(s.get("files") or 1)),
    )


JOB_COLS = (
    "j.id, j.state, j.args, j.result, j.summary_fa, j.error_code, j.created_at, j.finished_at"
)
JOB_SQL = f"""SELECT {JOB_COLS} FROM infra.server_jobs j
              WHERE j.kind = 'publish' AND j.args -> 'session' ->> 'order' = :ref"""  # noqa: S608
# an output's publishes, whatever asked for them (a tap in its session, a tap in «خروجی‌ها», the
# owner's standing word)
OUT_SQL = f"""SELECT {JOB_COLS} FROM infra.server_jobs j
              WHERE j.kind = 'publish' AND j.args -> 'session' ->> 'output' = :out"""  # noqa: S608


def publication_of(j: dict[str, Any]) -> tuple[str, str, str, str]:
    """What one publication is: this file of this output, as this kind, to this account."""
    args = OR._j(j["args"]) or {}
    s = args.get("session") or {}
    return (
        str(s.get("output") or ""), str(s.get("file_id") or ""),
        str(args.get("account") or ""), str(args.get("kind") or ""),
    )  # fmt: skip


def collapse(rows: list[Any], limit: int = 20) -> list[SessionPublish]:
    """⟨1.33⟩ §55.4 One row for one publication. The hub asks IG-Hub about a publication it holds
    (⟨§46⟩ `meta.check`) and cancels it (⟨§51⟩ `meta.cancel`) with further jobs of the same
    file, account and kind: the newest of them says where the publication stands and is the row
    (its `job` is what a cancel names); the job that first sent it says when (`at`). `rows`:
    the jobs newest first."""
    out: list[SessionPublish] = []
    open_chain: dict[tuple[str, str, str, str], int] = {}
    for r in rows:
        j = dict(r)
        key = publication_of(j)
        meta = (OR._j(j["args"]) or {}).get("meta") or {}
        asks = _chained(meta)
        if key in open_chain:
            out[open_chain[key]].at = j.get("created_at")
            if not asks:
                del open_chain[key]  # the job that sent it: the chain ends here
            continue
        out.append(view(j))
        if asks:
            open_chain[key] = len(out) - 1
    return out[:limit]


async def of_order(tx: Tx, ref: str) -> list[SessionPublish]:
    """The session's publishes, newest first (the jobs are the record)."""
    rows = await tx.all(JOB_SQL + " ORDER BY j.created_at DESC LIMIT 80", ref=ref)
    return collapse(rows)


OUTPUT_SQL = """SELECT d.ref, d.title, d.work_id, d.company_id, d.attachments, d.produced_with,
                       c.code AS company, c.name_fa AS company_fa, w.ref AS work_ref
                FROM cartable.deliverables d JOIN core.companies c ON c.id = d.company_id
                JOIN work.work w ON w.id = d.work_id"""


async def _route(tx: Tx, company_id: UUID) -> dict[str, Any]:
    """Where a company's Instagram goes out: its registered accounts, its publish command and
    IG-Hub's server (the company's own setting, else the holding's default). ⟨2026-11-11⟩ The
    command is the connection's own, else the holding's IG-Hub command (the `ig_hub` setting):
    the route is ready once the technical team has registered at least one account."""
    cfg = _cfg(
        await tx.first(
            "SELECT config FROM growth.connections WHERE company_id = :co AND kind = 'instagram'",
            co=company_id,
        )
    )
    hubs = CN.ig_hub()
    code = await tx.scalar("SELECT code FROM core.companies WHERE id = :co", co=company_id)
    # ⟨audit 2026-11-11⟩ a stored server that is neither IG-Hub's nor the company's own is never
    # used: the route is not ready (the technical team registers it again), and IG-Hub stands in
    where = CN.ig_server(cfg, str(code) if code is not None else None)
    accounts = [str(a).lstrip("@") for a in cfg.get("accounts") or []]
    command = CN.publish_command_of(cfg) or ""
    server_co, server_name = where or (hubs["company"], hubs["server"])
    return {
        "accounts": accounts,
        "command": command,
        "ready": bool(accounts and command and where is not None),
        "server_co": server_co,
        "server_name": server_name,
    }


async def _files(tx: Tx, d: dict[str, Any]) -> list[dict[str, Any]]:
    """The output's own files (originals of its company), in the order they were made."""
    ids = [str(a) for a in d["attachments"] or []]
    if not ids:
        return []
    return await tx.all(
        """SELECT id, name, mime, size, storage_key FROM files.files
           WHERE id = ANY(CAST(:ids AS uuid[])) AND variant = 'original' AND company_id = :co
           ORDER BY created_at, name""",
        ids=ids,
        co=d["company_id"],
    )


async def _text_of(tx: Tx, hub: Any, d: dict[str, Any], names: tuple[str, ...]) -> str | None:
    """A small text file of the output, by its name (a workshop turn leaves it in `out/`)."""
    f = next(
        (x for x in await _files(tx, d) if str(x["name"] or "").strip().lower() in names), None
    )
    if f is None or hub is None or int(f["size"] or 0) > CAPTION_FILE_MAX:
        return None

    def read() -> str:
        with open(hub.storage.local_path(f["storage_key"]), "rb") as fh:
            return fh.read(CAPTION_FILE_MAX).decode("utf-8", errors="replace")

    try:
        return (await asyncio.to_thread(read)).replace("\ufeff", "").strip() or None
    except OSError:
        return None


async def caption_of(tx: Tx, hub: Any, d: dict[str, Any]) -> str | None:
    """⟨§45⟩ The caption a package carries: the text of its `caption.txt` (a workshop turn leaves
    it in `out/` beside the video and the cover)."""
    text = await _text_of(tx, hub, d, CAPTION_NAMES)
    return text[:CAPTION_MAX] or None if text else None


COMMENT_KEYS = {
    "keywords": ("keyword", "keywords", "word", "کلمه", "کلمات", "کد", "عدد"),
    "reply": ("reply", "message", "پاسخ", "جواب", "پیام"),
    "link": ("link", "url", "لینک"),
    "public": ("public", "public_reply", "عمومی", "پاسخ عمومی", "جواب عمومی"),
    "match": ("match", "تطبیق"),
    "button": ("button", "دکمه"),
}
# ⟨2026-11-13⟩ a word that means «every comment, whatever it says» (the owner: «به غیر از تنظیم
# کلمه برای کامنت هوشمند باید یه گزینه هر کلمه ای بذاریم»)
ANY_WORDS = frozenset(
    {"*", "any", "all", "هر", "هر کلمه", "هر کلمه‌ای", "هر کامنت", "هر کامنتی", "همه"}
)


# ⟨2026-11-13⟩ the public replies under a comment, in turn (IG-Hub 1806b86: ten people in a row
# get ten different ones): at least ten, each written warmly and with its emoji. The owner: «جواب برگشت کامنت ها
# باید هر نفر متفاوت و رندوم باشد مثلا حداقل ۱۰ تا پیام مختلف داشته باشیم». A package's own
# (`public:` lines of comment.txt) come first; this pool fills them up to ten.
PUBLIC_POOL = (
    "برو دایرکتت رو چک کن، فرستادم برات؛ موفق باشی 🤍",
    "فرستادم! یه سر به دایرکتت بزن 🙌",
    "دایرکتت رو ببین، همه‌چی اون‌جاست 💌",
    "برات ارسال شد ✅ امیدوارم به کارت بیاد 🌱",
    "توی دایرکت منتظرته 🎁 روز خوبی داشته باشی",
    "ارسال شد 🚀 دایرکت رو چک کن",
    "لینکش آماده‌ست، توی دایرکتته 🔗💛",
    "حله! برات فرستادیم 😊 دایرکت رو ببین",
    "جوابت رفت توی دایرکت 📬 ممنون که همراهمونی",
    "دایرکتت رو باز کن، یه چیز خوب برات فرستادیم ✨",
)
# ⟨2026-12-01⟩ an Arabic or English page's replies are filled in its own language: the Persian pool
# under an Arabic reel made IG-Hub refuse it (`persian_on_arabic_page`, bitcalls P-000812)
PUBLIC_POOL_AR = (
    "أرسلت لك التفاصيل في الخاص 📩",
    "تفقّد رسائلك الخاصة، أرسلتها لك ✅",
    "وصلتك الرسالة في الخاص 🙌",
    "راجع الخاص، كل شيء هناك 💌",
    "تم الإرسال! بالتوفيق في تداولك 🚀",
    "أرسلنا لك الخطة، افتح الخاص 🎁",
    "الرابط بانتظارك في الخاص 🔗",
    "تم ✅ تحقّق من رسائلك",
    "ردّنا وصلك في الخاص 📬 شكراً لمتابعتك",
    "افتح رسائلك، أرسلنا لك شيئاً مفيداً ✨",
)
PUBLIC_POOL_EN = (
    "Sent it to your DMs 📩",
    "Check your DMs, it's there ✅",
    "Just sent it over 🙌",
    "Look in your inbox, everything's there 💌",
    "Done! Good luck with your trades 🚀",
    "It's waiting in your DMs 🎁",
    "The link is in your DMs 🔗",
    "Sent ✅ check your messages",
    "Reply's in your DMs 📬 thanks for following",
    "Open your DMs, we sent you something useful ✨",
)
PERSIAN_ONLY = re.compile(r"[\u067e\u0686\u0698\u06af\u06a9\u06cc]")  # پ چ ژ گ ک ی
ARABIC_SCRIPT = re.compile(r"[\u0600-\u06ff]")
LATIN = re.compile(r"[A-Za-z]")


def pool_for(*texts: Any) -> tuple[str, ...]:
    """The warm pool in the language of the rule's own words (its reply, its public lines):
    Persian letters → Persian; Arabic script without them → Arabic; Latin only → English."""
    text = " ".join(str(t) for t in texts if t)
    if PERSIAN_ONLY.search(text):
        return PUBLIC_POOL
    if ARABIC_SCRIPT.search(text):
        return PUBLIC_POOL_AR
    if LATIN.search(text):
        return PUBLIC_POOL_EN
    return PUBLIC_POOL


PUBLIC_MIN = 10
# ⟨1.37⟩ §59.6 a comment.txt (a flow's package) may carry up to 30, in the order they go out
PUBLIC_MAX = 30


def with_public(rule: dict[str, Any]) -> dict[str, Any]:
    """The comment rule with its public replies filled up to ten from the pool."""
    own = [str(x) for x in rule.get("public_replies") or [] if str(x).strip()]
    lang = pool_for(*own) if own else pool_for(rule.get("reply"))
    pool = [x for x in lang if x not in own]
    return {**rule, "public_replies": (own + pool)[: max(PUBLIC_MIN, len(own))][:10]}


# ⟨2026-11-13⟩ a DM reply reads in lines (F-0020's came as one long line): `reply:` may be given on
# several lines of comment.txt (joined), a written «\n» is a line, and a numbered step starts one
NUMBER_MARKS = (*(f"{d}\ufe0f\u20e3" for d in "123456789"), "🔟")


def reply_lines(text: str) -> str:
    t = text.replace("\\n", "\n")
    for mark in NUMBER_MARKS:
        t = t.replace(f" {mark}", f"\n{mark}")
    return "\n".join(line.strip() for line in t.split("\n")).strip()


def word_forms(words: Any) -> list[str]:
    """⟨2026-11-13⟩ Each keyword and its joined forms (F-0018: the caption asked for «بازپخش», the
    rule had «باز پخش»): spaces and half-spaces taken out as well, at most 10 words."""
    out: list[str] = []
    for w in words:
        for form in (w, w.replace("\u200c", ""), w.replace(" ", "").replace("\u200c", "")):
            form = " ".join(form.split())
            if form and form not in out:
                out.append(form)
    return out[:10]


def clean_comment(raw: Any) -> dict[str, Any] | None:
    """⟨§46⟩ A comment rule as IG-Hub takes it, or None when it has no word or no reply: up to
    10 words, the private reply, an https link (anything else is left out), public replies.
    ⟨2026-11-13⟩ `match: any` (or a word «*», «هر کامنتی»): every comment on the post is
    answered, whatever it says; its other words are kept for the story's replies."""
    if not isinstance(raw, dict):
        return None
    words = raw.get("keywords") or raw.get("keyword") or []
    if isinstance(words, str):
        words = re.split(r"[,،]", words)
    words = [str(w).strip()[:100] for w in words if str(w).strip()]
    every = str(raw.get("match") or "").strip().lower() in ANY_WORDS | {"any"} or any(
        w.lower() in ANY_WORDS for w in words
    )
    words = word_forms(w for w in words if w.lower() not in ANY_WORDS)
    reply = reply_lines(str(raw.get("reply") or raw.get("reply_text") or ""))[:1000]
    if not (words or every) or not reply:
        return None
    out: dict[str, Any] = {"keywords": words, "reply": reply}
    if every:
        out["match"] = "any"
    link = str(raw.get("link") or "").strip()
    if re.fullmatch(r"https://\S{3,1900}", link):
        out["link"] = link
        if str(raw.get("button") or "").strip():
            out["button"] = str(raw["button"]).strip()[:20]
    # ⟨2026-11-15⟩ up to three buttons, each its own title and link (IG-Hub's button template):
    # the story's DM opens the free VIP, the exchange's sign-up and the guide side by side
    buttons = [
        {"title": str(b.get("title") or "").strip()[:20], "url": str(b.get("url") or "").strip()}
        for b in raw.get("buttons") or []
        if isinstance(b, dict)
        and str(b.get("title") or "").strip()
        and re.fullmatch(r"https://\S{3,1900}", str(b.get("url") or "").strip())
    ][:3]
    if buttons:
        out["buttons"] = buttons
    public = raw.get("public_replies") or []
    if isinstance(public, str):
        public = [public]
    public = [str(x).strip()[:300] for x in public if str(x).strip()][:PUBLIC_MAX]
    if public:
        out["public_replies"] = public
    return out


def parse_comment(text: str | None) -> dict[str, Any] | None:
    """`comment.txt` of a package, one `label: value` a line, in English or Persian:
    `keyword: ۷`, `reply: این هم لینک`, `link: https://…`, `public: دایرکت را ببین`."""
    got: dict[str, Any] = {}
    for line in (text or "").splitlines():
        label, sep, value = line.partition(":")
        if not sep:
            label, sep, value = line.partition("：")
        label, value = label.strip().lower().strip("-* "), value.strip()
        if not sep or not value:
            continue
        for key, names in COMMENT_KEYS.items():
            if label in names:
                if key == "public":
                    got.setdefault("public_replies", []).append(value)
                elif key == "button" and "|" in value:
                    # ⟨2026-11-15⟩ «button: ورود رایگان VIP | https://…», up to three
                    title, _, url = value.partition("|")
                    got.setdefault("buttons", []).append(
                        {"title": title.strip(), "url": url.strip()}
                    )
                elif key == "reply" and "reply" in got:
                    got["reply"] = f"{got['reply']}\n{value}"  # a reply over several lines
                else:
                    got.setdefault(key, value)
    return clean_comment(got)


async def comment_of(tx: Tx, hub: Any, d: dict[str, Any]) -> dict[str, Any] | None:
    """⟨§46⟩ The comment rule a package carries (`comment.txt`), or None."""
    return parse_comment(await _text_of(tx, hub, d, COMMENT_NAMES))


async def of_output(tx: Tx, output: str) -> list[SessionPublish]:
    rows = await tx.all(OUT_SQL + " ORDER BY j.created_at DESC LIMIT 80", out=output)
    return collapse(rows)


async def panel(tx: Tx, output: str, hub: Any = None) -> OR.PublishPanel:
    """What the output's page shows: the company's registered accounts, the publishes of this
    output, the caption its package carries, its session (when it is one's) and ⟨§45⟩ the working
    group whose routine made it, with the owner's standing word."""
    d = await tx.first(OUTPUT_SQL + " WHERE d.ref = :r", r=output)
    if d is None:
        raise ApiError(404, "not_found", f"output {output}")
    route = await _route(tx, d["company_id"])
    run = await run_of_work(tx, d["work_id"])
    # ⟨§49⟩ the hour this company's account does best at (the sheet offers it as a time)
    from hq_api.domain import best_hour as BH
    from hq_api.domain.gov_common import owner_tz

    rule = rule_of(run["publish"]) if run else None
    handle = (rule or {}).get("account") or (
        route["accounts"][0] if len(route["accounts"]) == 1 else None
    )
    best = await BH.best(tx, d["company_id"], handle, await owner_tz(tx)) if handle else None
    return OR.PublishPanel(
        order=await OR.order_of_work(tx, d["work_id"]),
        accounts=route["accounts"],
        ready=route["ready"],
        publishes=await of_output(tx, output),
        tap=True,
        caption=await caption_of(tx, hub, dict(d)),
        comment=await comment_of(tx, hub, dict(d)),
        group=run["group_key"] if run else None,
        group_fa=run["group_fa"] if run else None,
        mode=rule["mode"] if rule else None,
        best=best if best is not None and best.enough else None,
    )


async def order_of_output(tx: Tx, output: str) -> str | None:
    """The session an output belongs to; None for an output of no session (⟨§45⟩ it is tapped
    in «خروجی‌ها» all the same)."""
    work_id = await tx.scalar("SELECT work_id FROM cartable.deliverables WHERE ref = :r", r=output)
    if work_id is None:
        raise ApiError(404, "not_found", f"output {output}")
    return await OR.order_of_work(tx, work_id)


def _to_jpeg(path: str) -> tuple[bytes, int, int]:
    """A picture as Instagram takes it: turned the way it is seen, on white where it was
    see-through, RGB, its longer side at most JPEG_SIDE."""
    import io

    from PIL import Image, ImageOps

    with contextlib.suppress(ImportError):  # HEIC from a phone
        import pillow_heif

        pillow_heif.register_heif_opener()
    with Image.open(path) as raw:
        img = ImageOps.exif_transpose(raw) or raw
        if img.mode in ("RGBA", "LA", "PA") or (img.mode == "P" and "transparency" in img.info):
            rgba = img.convert("RGBA")
            flat = Image.new("RGB", rgba.size, (255, 255, 255))
            flat.paste(rgba, mask=rgba.getchannel("A"))
            img = flat
        else:
            img = img.convert("RGB")
        img.thumbnail((JPEG_SIDE, JPEG_SIDE))
        out = io.BytesIO()
        img.save(out, "JPEG", quality=JPEG_QUALITY, optimize=True)
        return out.getvalue(), img.width, img.height


async def as_jpeg(tx: Tx, hub: Any, f: dict[str, Any], company_id: UUID) -> dict[str, Any]:
    """⟨§52⟩ Instagram publishes JPEG pictures only (IG-Hub refuses any other: `publish_jpeg_only`).
    A PNG, WebP or HEIC of an output goes out as a JPEG the hub makes from it once: a file of
    the same company that names the picture it came from (`meta.jpeg_of`). A video, and a
    picture that is a JPEG already, are returned as they are. `ValueError`: not a picture the
    hub can read."""
    mime = str(f["mime"])
    if not mime.startswith("image/") or mime == JPEG or hub is None:
        return f
    made = await tx.first(
        """SELECT id, name, mime FROM files.files
           WHERE company_id = :co AND variant = 'original' AND mime = 'image/jpeg'
             AND meta ->> 'jpeg_of' = :src ORDER BY created_at DESC LIMIT 1""",
        co=company_id,
        src=str(f["id"]),
    )
    if made is not None:
        return dict(made)
    key = f.get("storage_key") or await tx.scalar(
        "SELECT storage_key FROM files.files WHERE id = :id AND company_id = :co",
        id=f["id"],
        co=company_id,
    )
    try:
        data, width, height = await asyncio.to_thread(
            _to_jpeg, str(hub.storage.local_path(str(key)))
        )
    except Exception as exc:
        raise ValueError(str(f["name"])) from exc
    from hq_api.domain import files as F

    stem = str(f["name"] or "image").rsplit(".", 1)[0][:240] or "image"
    name = f"{stem}.jpg"
    new_key, sha = await hub.storage.put(data)
    fid = await F.insert(
        tx, company_id=company_id, name=name, mime=JPEG, size=len(data), sha256=sha,
        storage_key=new_key, kind="image", by_kind="service", by_code=SERVICE.code,
        width=width, height=height, meta={"jpeg_of": str(f["id"])},
    )  # fmt: skip
    return {"id": fid, "name": name, "mime": JPEG}


def publication_key(output: str, file_id: str, account: str, what: str) -> str:
    """One publication's own key, the same on every try: IG-Hub can refuse to make it twice."""
    import hashlib

    return hashlib.sha256(f"{output}|{file_id}|{account}|{what}".encode()).hexdigest()[:32]


async def lock_publication(tx: Tx, output: str, file_id: str, account: str, what: str) -> None:
    """Held till the transaction ends: two senders of the same publication (two taps, a tap and
    the standing sweep) are made one after the other, so the second one's `last_of` sees the
    first one's job and sends nothing."""
    await tx.exec(
        "SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))",
        k="publish:" + publication_key(output, file_id, account, what),
    )


async def _send(
    tx: Tx,
    who: Principal,
    d: dict[str, Any],
    f: dict[str, Any],
    cover: dict[str, Any] | None,
    *,
    hub: Any = None,
    what: Kind,
    account: str,
    caption: str,
    route: dict[str, Any],
    order: str | None,
    standing: dict[str, Any] | None = None,
    request_id: str | None = None,
    more: list[dict[str, Any]] | None = None,
    scheduled_at: datetime | None = None,
    comment: dict[str, Any] | None = None,
    first_comment: str | None = None,
    flow: dict[str, Any] | None = None,
    publication: dict[str, Any] | None = None,
    trial: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """One `publish` job on IG-Hub's server: the file (a reel's cover, a carousel's other
    files), the caption, the company's own command. ⟨§46⟩ `scheduled_at`: IG-Hub holds it for
    that time; `comment`: the rule made for this post alone when it is out. ⟨1.37⟩ `flow`: a
    flow line's publish step (§59.2) whose run waits for it ({run, step, automation, platform,
    rules}); its rules are made when the hub hears it is out (`d` is then the run: its ref, no
    work). ⟨1.39⟩ §60.1 the publication's permanent row is made with the job, in this transaction
    (`publication`: what the caller knows beyond the job: a flow's key, day and topic, a set's key
    and place).
    ⟨2026-11-26⟩ the owner: nothing goes out between 00:00 and 08:00 Tehran (quiet_hours): a
    time in the night, or «now» in the night, waits for the morning.
    ⟨2026-11-26⟩ `trial`: a reel's Trial Reel copy (trial_reels.py: {of: its reel's row, n: the
    try, day, of_ext: its IG-Hub id}): IG-Hub makes it a Trial Reel (MANUAL, never on the grid),
    under its own key for each try."""
    from hq_api.domain import quiet_hours as QH

    asked = scheduled_at or datetime.now(UTC)
    if QH.is_quiet(asked, account):
        scheduled_at = QH.out_of_night(asked)

    def item(x: dict[str, Any], role: str | None = None) -> dict[str, Any]:
        mime = str(x["mime"])
        kind = "video" if mime.startswith("video/") else "image"
        got = {"file_id": str(x["id"]), "name": x["name"], "mime": mime, "kind": kind}
        return {**got, "role": role} if role else got

    # ⟨§52⟩ every picture of the job is a JPEG (the file the tap named stays the publication's
    # own: `session.file_id` is the original)
    sent = await as_jpeg(tx, hub, f, d["company_id"])
    others = [await as_jpeg(tx, hub, x, d["company_id"]) for x in more or []]
    files = [item(sent), *(item(x) for x in others)]
    cover_name = cover["name"] if cover is not None else None
    if cover is not None:
        files.append(item(await as_jpeg(tx, hub, cover, d["company_id"]), "cover"))
    server = await SV.load_server(tx, route["server_name"], company=route["server_co"])
    where = f"جلسه‌ی {order}" if order else f"اجرای {d['ref']}" if flow else f"خروجی {d['ref']}"
    meta: dict[str, Any] = {
        "channel": "instagram",
        "kind": what,
        "account": account,
        "company": d["company"],
        # the cover, when there is one, is the job's second file (HQ_PUBLISH_FILE_2)
        "cover": cover is not None,
        # ⟨1.31⟩ the publication's own key, the same on a second try (IG-Hub may refuse a twin)
        "key": publication_key(str(d["ref"]), str(f["id"]), account, what),
    }
    if trial and what == "reel":
        meta["trial"] = True
        meta["key"] = publication_key(
            str(d["ref"]), str(f["id"]), account, f"reel:trial:{int(trial.get('n') or 1)}"
        )
        if trial.get("of_ext"):
            meta["trial_of"] = str(trial["of_ext"])[:60]
    if scheduled_at is not None:
        meta["scheduled_at"] = scheduled_at.isoformat()
    if comment and what != "story":
        meta["comment"] = with_public(comment)
    elif comment and comment.get("keywords"):
        # ⟨2026-11-15⟩ a story of its own (a stories flow): the account's story replies with its
        # words are answered by this rule once it is out (`_story_rule`)
        meta["story_rule"] = comment
    if (first_comment or "").strip() and what != "story":
        meta["first_comment"] = str(first_comment).strip()[:CAPTION_MAX]
    j = await SV.create_job(
        tx,
        server=server,
        kind="publish",
        args={
            "session": {
                "order": order,
                "output": d["ref"],
                "work": d["work_ref"],
                "company": d["company"],
                "file_id": str(f["id"]),
                # kept here too: a later question about this publication carries no file
                "file_name": f["name"],
                "cover_name": cover_name,
                "files": 1 + len(more or []),
            },
            **({"standing": standing} if standing else {}),
            **({"flow": flow} if flow else {}),
            **({"trial": trial} if trial and what == "reel" else {}),
            "kind": what,
            "placement": f"instagram_{what}",
            "account": account,
            "command": route["command"],
            "caption": caption.strip()[:CAPTION_MAX],
            "title_fa": str(d["title"])[:200],
            "meta": meta,
            "files": files,
        },
        actor_kind=who.kind,
        actor_code=who.code,
        work_ref=str(d["work_ref"]) if d.get("work_ref") else None,
        summary=(
            f"انتشار ریلز آزمایشی (Trial) در @{account} از {d['ref']}"
            if trial and what == "reel"
            else f"انتشار {'خودکار ' if standing or flow else ''}{KIND_FA[what]} در @{account} از {where}"
        ),
        timeout_s=TIMEOUT_S,
        request_id=request_id,
    )
    await _record(tx, j["id"], publication)
    return {**dict(j), "server_company_id": server["company_id"]}


async def _record(tx: Tx, job_id: UUID, extra: dict[str, Any] | None = None) -> None:
    """⟨1.39⟩ §60.1 the chain's row, in the job's transaction; a recording that fails never stops the
    publication (its first answer makes the row: publications.apply)."""
    from hq_api.domain import publications as PB

    try:
        async with tx.conn.begin_nested():
            await PB.record(tx, job_id, extra)
    except Exception:  # noqa: BLE001 - the publication goes out whatever its record does
        log.warning("the publication's row was not made", extra={"job": str(job_id)})


async def _follow(tx: Tx, job_id: UUID) -> None:
    """⟨1.39⟩ §60.1 a job of a chain (a question, a cancel, the hub's own cancel): its row follows."""
    from hq_api.domain import publications as PB

    try:
        async with tx.conn.begin_nested():
            await PB.apply(tx, job_id)
    except Exception:  # noqa: BLE001 - the publication's chain goes on whatever its record does
        log.warning("the publication's row did not follow", extra={"job": str(job_id)})


async def last_of(
    tx: Tx, output: str, file_id: str, account: str, what: str
) -> SessionPublish | None:
    """Where this file stands for this account and kind (its newest job), unless that failed:
    the same file is never sent twice, whatever sent it; after a failure a tap is a new try."""
    row = await tx.first(LAST_SQL, out=output, f=file_id, a=account, k=what)
    got = view(dict(row)) if row is not None else None
    # ⟨§51⟩ one he cancelled is over as well: a tap is a new publication
    return got if got is not None and got.state not in ("failed", "cancelled") else None


async def _setup_fa(tx: Tx, ref: str | None) -> str:
    """What the session says of a route that is not ready, by where the team's work stands: open
    (it is being connected), failed a moment ago (the next try after a cool-down), delivered
    today (the next try within a day), or nobody to take it."""
    from hq_api.domain import work as W

    if ref is None:
        return SETUP_NOBODY_FA
    status = await tx.scalar("SELECT status FROM work.work WHERE ref = :r", r=ref)
    if status in W.OPEN:
        return SETUP_FA
    return SETUP_SOON_FA if status in CN.TECH_DEAD else SETUP_AGAIN_FA


def when_fa(t: datetime, tz: str) -> str:
    """A time as the owner reads it: «امروز ۱۸:۳۰» is said by the app; here the clock alone."""
    from hq_api.domain.gov_common import zone

    local = t.astimezone(zone(tz))
    return f"ساعت {local:%H:%M} ({local:%Y-%m-%d})"


async def start(
    tx: Tx,
    who: Principal,
    ref: str | None,
    *,
    output: str,
    file_id: UUID,
    kind: Kind | None = None,
    caption: str | None = None,
    account: str | None = None,
    cover_file_id: UUID | None = None,
    request_id: str | None = None,
    file_ids: list[UUID] | None = None,
    scheduled_at: datetime | None = None,
    comment: dict[str, Any] | None = None,
    first_comment: str | None = None,
    hub: Any = None,
) -> SessionPublish:
    """The owner's tap. `tx` reaches every company (the session is the holding's, the file is
    its company's, the job is IG-Hub's). `ref`: the session the tap was made in; None for an
    output tapped in «خروجی‌ها» (⟨§45⟩ a working group's daily output is no session's).
    ⟨§46⟩ `file_ids`: a carousel's other files, in order; `scheduled_at`: the time he set (IG-Hub
    holds it till then; a time that near is now); `comment`: the rule for this post alone."""
    rep = None
    if ref is not None:
        rep = await OR.ensure(tx, ref)
        order = await OR.load_order(tx, ref) if rep is not None else None
        if rep is None or order is None:
            raise ApiError(404, "not_found", f"order {ref}")
        works = await OR.tree(tx, OR.root_refs(order))
        d = await tx.first(
            OUTPUT_SQL + " WHERE d.ref = :r AND d.work_id = ANY(:ids)",
            r=output,
            ids=[w["id"] for w in works],
        )
    else:
        d = await tx.first(OUTPUT_SQL + " WHERE d.ref = :r", r=output)
    if d is None:
        raise ApiError(404, "not_found", f"output {output}" + (f" of {ref}" if ref else ""))
    d = dict(d)
    if str(file_id) not in {str(a) for a in d["attachments"] or []}:
        raise ApiError(422, "validation_failed", fields={"file_id": "not a file of this output"})
    f = await tx.first(
        """SELECT id, name, mime FROM files.files
           WHERE id = :id AND variant = 'original' AND company_id = :co""",
        id=file_id,
        co=d["company_id"],
    )
    mime = str((f or {}).get("mime") or "")
    media = "video" if mime.startswith("video/") else "image" if mime.startswith("image/") else ""
    if f is None or not media:
        raise ApiError(
            422, "validation_failed", fields={"file_id": "a video or an image"},
            message_fa=NOT_MEDIA_FA,
        )  # fmt: skip
    what: Kind = kind or ("reel" if media == "video" else "post")
    if what == "reel" and media != "video":
        raise ApiError(422, "validation_failed", fields={"kind": "a reel is a video"})
    # ⟨§46⟩ a carousel: this file and 1 to 9 more of the same output, in the order given
    more: list[dict[str, Any]] = []
    others = list(dict.fromkeys(str(x) for x in file_ids or [] if str(x) != str(file_id)))
    if what == "carousel":
        mine = {str(a) for a in d["attachments"] or []}
        rows = await tx.all(
            """SELECT id, name, mime FROM files.files
               WHERE id = ANY(CAST(:ids AS uuid[])) AND variant = 'original' AND company_id = :co
                 AND (mime LIKE 'image/%' OR mime LIKE 'video/%')""",
            ids=others,
            co=d["company_id"],
        )
        by_id = {str(r["id"]): dict(r) for r in rows if str(r["id"]) in mine}
        if not 1 <= len(others) <= CAROUSEL_MAX - 1 or len(by_id) != len(others):
            raise ApiError(
                422, "validation_failed",
                fields={"file_ids": "1 to 9 more videos or images of this output"},
                message_fa="اسلاید ۲ تا ۱۰ فایل از همین خروجی میخواهد.",
            )  # fmt: skip
        more = [by_id[x] for x in others]
    elif others:
        raise ApiError(422, "validation_failed", fields={"file_ids": "only for a carousel"})
    when = None
    if scheduled_at is not None:
        if scheduled_at.tzinfo is None:
            raise ApiError(
                422, "validation_failed", fields={"scheduled_at": "a time with its zone"}
            )
        if scheduled_at > datetime.now(UTC) + FAR:
            raise ApiError(
                422, "validation_failed", fields={"scheduled_at": "at most a year ahead"}
            )
        when = scheduled_at if scheduled_at > datetime.now(UTC) + SOON else None
    rule = clean_comment(comment) if what != "story" else None
    if comment is not None and what != "story" and rule is None:
        raise ApiError(
            422, "validation_failed", fields={"comment": "a word and a reply"},
            message_fa="برای کامنت، هم کلمه لازم است و هم پاسخ.",
        )  # fmt: skip
    # ⟨2026-11-10⟩ the owner's own order: «ویدیو و کاور و کپشن رو میبریم به شرکت IG»: a reel goes out
    # with its cover, an image of the same output
    cover = None
    if cover_file_id is not None:
        if what != "reel":
            raise ApiError(422, "validation_failed", fields={"cover_file_id": "a reel's cover"})
        cover = await tx.first(
            """SELECT id, name, mime FROM files.files
               WHERE id = :id AND variant = 'original' AND company_id = :co AND mime LIKE 'image/%'""",
            id=cover_file_id,
            co=d["company_id"],
        )
        if cover is None or str(cover_file_id) not in {str(a) for a in d["attachments"] or []}:
            raise ApiError(
                422, "validation_failed",
                fields={"cover_file_id": "an image of this output"},
            )  # fmt: skip
    if await tx.scalar("SELECT control.lock_state(:co)", co=d["company_id"]) is not None:
        raise ApiError(423, "company_locked")

    route = await _route(tx, d["company_id"])
    accounts = route["accounts"]
    company_fa = str(d["company_fa"] or d["company"])
    if not route["ready"]:
        # never the owner's step: the holding's technical team registers it, once, under the order
        made = await CN.ensure_ig_publish_work(tx, d["company_id"], requested_by=d["work_id"])
        say = (await _setup_fa(tx, made)).format(company=company_fa, server=route["server_name"])
        if rep is not None:
            await OR._append_steps(tx, rep["id"], [_line(SYSTEM_FA, say)])
        return SessionPublish(
            output=d["ref"], file_id=str(file_id), file_name=f["name"], kind=what,
            state="waiting_setup", note_fa=say,
        )  # fmt: skip
    wanted = (account or "").strip().lstrip("@")
    if not wanted and len(accounts) == 1:
        wanted = accounts[0]
    if wanted not in accounts:
        raise ApiError(
            422, "validation_failed",
            fields={"account": "one of: " + ", ".join("@" + a for a in accounts[:20])},
            message_fa=PICK_ACCOUNT_FA,
        )  # fmt: skip

    # one tap, one post: the same file to the same account is not sent twice (whatever sent it)
    await lock_publication(tx, d["ref"], str(file_id), wanted, what)
    before = await last_of(tx, d["ref"], str(file_id), wanted, what)
    if before is not None:
        return before

    try:
        j = await _send(
            tx, who, d, dict(f), dict(cover) if cover is not None else None,
            hub=hub, what=what, account=wanted, caption=caption or "", route=route, order=ref,
            request_id=request_id, more=more, scheduled_at=when, comment=rule,
            first_comment=first_comment,
        )  # fmt: skip
    except ValueError as exc:  # ⟨§52⟩ a picture the hub could not read to make a JPEG of
        raise ApiError(
            422, "validation_failed", fields={"file_id": "not a readable picture"},
            message_fa=NOT_A_PICTURE_FA.format(name=str(exc)[:120]),
        ) from exc  # fmt: skip
    if what != "story":
        # ⟨§47⟩ what he sends himself was said too: a routine's output he tapped is in its
        # working group's ledger (a twin is his own choice here, so it is only noted)
        from hq_api.domain import topics as TP

        run = await run_of_work(tx, d["work_id"])
        if run is not None:
            with contextlib.suppress(ApiError):
                async with tx.conn.begin_nested():
                    await TP.of_package(
                        tx, run, d, topic_txt=await _text_of(tx, hub, d, TP.TOPIC_NAMES),
                        caption=caption or await caption_of(tx, hub, d),
                    )  # fmt: skip
    if rep is not None:
        said = TAPPED_FA.format(kind=KIND_FA[what], name=f["name"], account=wanted)
        if when is not None:
            from hq_api.domain.gov_common import owner_tz

            said += f"، {when_fa(when, await owner_tz(tx))}"
        await OR._append_steps(tx, rep["id"], [_line(OWNER_FA, said)])
    for co_id in dict.fromkeys((d["company_id"], j["server_company_id"])):
        await audit.record(
            tx,
            who,
            company_id=co_id,
            action="publish.session",
            action_class="A3",
            target_kind="order" if ref else "deliverable",
            target_ref=ref or d["ref"],
            summary=f"the owner's «تأیید و انتشار» in {ref or 'the outputs'}: {what} {f['name']} of "
            f"{d['ref']} to @{wanted} ({d['company']}) through "
            f"{route['server_co']}:{route['server_name']}; job {j['id']}"[:500],
            request_id=request_id,
        )
    row = await tx.one(
        f"SELECT {JOB_COLS} FROM infra.server_jobs j WHERE j.id = :id",  # noqa: S608
        id=j["id"],
    )
    return view(dict(row))


# ------------------------------------------------- §45 the standing permission --
def rule_of(raw: Any) -> dict[str, Any]:
    """A membership's `publish` as the code reads it: `ask` unless the owner said `auto`.
    ⟨§46⟩ `at`: the clock time («HH:MM», the owner's zone) its package goes out at."""
    cfg = json.loads(raw) if isinstance(raw, str) else dict(raw or {})
    mode = "auto" if cfg.get("mode") == "auto" else "ask"
    account = str(cfg.get("account") or "").strip().lstrip("@") or None
    at = str(cfg.get("at") or "").strip()
    return {"mode": mode, "account": account, "story": bool(cfg.get("story")),
            "since": cfg.get("since"), "at": at if AT.fullmatch(at) else None,
            # ⟨§49⟩ `best`: the hour the account's own posts did best at, once there is a
            # month of them; until then `at`, else at once
            "best": bool(cfg.get("best"))}  # fmt: skip


def at_today(at: str | None, tz: str, now: datetime | None = None) -> datetime | None:
    """Today's «HH:MM» in the owner's zone, when it is still ahead; None: it goes out now (a
    package made after its hour is not kept for tomorrow, when the next one comes)."""
    m = AT.fullmatch(at or "")
    if m is None:
        return None
    from hq_api.domain.gov_common import zone

    local = (now or datetime.now(UTC)).astimezone(zone(tz))
    t = local.replace(hour=int(m.group(1)), minute=int(m.group(2)), second=0, microsecond=0)
    return t.astimezone(UTC) if t > local + SOON else None


RUN_SQL = """SELECT x.id AS run_id, x.routine, x.occurrence_at, x.work_id, x.note_fa, x.company_id,
                    x.group_id, g.key AS group_key, g.title_fa AS group_fa, g.state AS group_state,
                    m.publish, m.state AS member_state, w.ref AS work_ref,
                    w.status AS work_status, w.delivered_at, c.code AS company,
                    c.name_fa AS company_fa
             FROM growth.routine_runs x JOIN growth.groups g ON g.id = x.group_id
             JOIN growth.memberships m ON m.group_id = x.group_id AND m.company_id = x.company_id
             JOIN work.work w ON w.id = x.work_id
             JOIN core.companies c ON c.id = x.company_id"""


UP_CTE = """WITH RECURSIVE up(id, hops) AS (
    SELECT CAST(:w AS uuid), 0
    UNION
    SELECT COALESCE(w.parent_id, w.requested_by_work_id), up.hops + 1
    FROM work.work w JOIN up ON w.id = up.id
    WHERE COALESCE(w.parent_id, w.requested_by_work_id) IS NOT NULL AND up.hops < 20) """
UP_WHERE = " WHERE x.work_id IN (SELECT id FROM up) ORDER BY x.at DESC LIMIT 1"
SWEEP_WHERE = """ WHERE x.occurrence_at > now() - make_interval(days => :days)
    AND x.state = ANY(CAST(:st AS text[])) AND w.status = ANY(CAST(:done AS text[]))
    AND m.publish ->> 'mode' = 'auto' AND m.state = 'on' AND g.state = 'on'
    AND NOT EXISTS (SELECT 1 FROM infra.server_jobs j WHERE j.kind = 'publish'
                    AND j.args -> 'standing' ->> 'run' = x.id::text)
    ORDER BY x.occurrence_at LIMIT 50"""
LAST_WHERE = """ AND j.args -> 'session' ->> 'file_id' = :f AND j.args ->> 'account' = :a
    AND j.args ->> 'kind' = :k ORDER BY j.created_at DESC LIMIT 1"""
LAST_SQL = "".join((OUT_SQL, LAST_WHERE))  # module constants only
RUN_UP_SQL = "".join((UP_CTE, RUN_SQL, UP_WHERE))
RUN_SWEEP_SQL = "".join((RUN_SQL, SWEEP_WHERE))
RUN_OF_WORK_SQL = "".join((RUN_SQL, " WHERE x.work_id = :w"))
RUN_BY_ID_SQL = "".join((RUN_SQL, " WHERE x.id = CAST(:r AS uuid)"))


async def run_of_work(tx: Tx, work_id: UUID) -> dict[str, Any] | None:
    """The routine run a work item belongs to (itself, or up its parents and its requests)."""
    row = await tx.first(RUN_UP_SQL, w=str(work_id))
    return dict(row) if row is not None else None


async def package_of(tx: Tx, run: dict[str, Any]) -> dict[str, Any] | None:
    """What a routine's work made to go out: its newest finished output that carries a caption
    (`caption.txt`) and a video (with an image of the same output as its cover: one named
    `cover…` first) or, without a video, an image. `captioned: False`: there is a video but no
    output carries a caption with one (said to the owner; never sent). None: the work made
    nothing to publish (a report, an analysis), which is no fault."""
    works = await OR.tree(tx, [str(run["work_ref"])])
    rows = await tx.all(
        OUTPUT_SQL
        + " WHERE d.work_id = ANY(:ids) AND d.company_id = :co ORDER BY d.created_at DESC LIMIT 30",
        ids=[w["id"] for w in works],
        co=run["company_id"],
    )
    bare: dict[str, Any] | None = None
    for r in rows:
        d = dict(r)
        if (OR._j(d.get("produced_with")) or {}).get("unfinished"):
            continue
        files = await _files(tx, d)
        videos = [f for f in files if str(f["mime"]).startswith("video/")]
        images = [f for f in files if str(f["mime"]).startswith("image/")]
        images.sort(key=lambda f: not str(f["name"] or "").lower().startswith("cover"))
        captioned = any(str(f["name"] or "").strip().lower() in CAPTION_NAMES for f in files)
        if captioned and videos:
            return {"d": d, "file": dict(videos[0]), "captioned": True,
                    "cover": dict(images[0]) if images else None}  # fmt: skip
        if captioned and images:
            return {"d": d, "file": dict(images[0]), "cover": None, "captioned": True}
        if videos and bare is None:
            bare = {"d": d, "file": dict(videos[0]), "cover": None, "captioned": False}
    return bare


async def _hold(
    tx: Tx, run: dict[str, Any], why_fa: str, *, output: str | None = None, tell: bool = True
) -> str:
    """A run the standing word could not send: said once (the run's note and, when it is the
    owner's to tap, one notification with the output), never again for the same reason."""
    if (run.get("note_fa") or "") == why_fa:
        return "held"
    await tx.exec(
        "UPDATE growth.routine_runs SET note_fa = :n WHERE id = :id", id=run["run_id"], n=why_fa
    )
    if tell:
        from hq_api.domain import notify

        await notify.raise_notification(
            tx,
            company_id=run["company_id"],
            company_code=str(run["company"]),
            level="report",
            title_fa=HELD_TITLE_FA.format(
                group=run["group_fa"], company=run["company_fa"] or run["company"]
            )[:300],
            body_fa=why_fa,
            link_kind="deliverable" if output else "work",
            link_ref=output or str(run["work_ref"]),
            source_kind="system",
            source_code="publish",
            owner_action=True,
        )
    return "held"


async def publish_run(tx: Tx, hub: Any, run: dict[str, Any]) -> str:
    """⟨§45⟩ One routine run whose work is delivered goes out on the owner's standing word, if
    he gave it for this company in this working group before the run's time. Idempotent: a run
    is sent once (its jobs name it). ⟨2026-11-11⟩ The run is locked for the call: the hook after a
    deliver and the groups' tick never both send it ("busy": the other one has it)."""
    if not await tx.scalar(
        "SELECT 1 FROM growth.routine_runs WHERE id = :r FOR UPDATE SKIP LOCKED",
        r=run["run_id"],
    ):
        return "busy"
    rule = rule_of(run["publish"])
    if rule["mode"] != "auto":
        return "ask"
    if run["member_state"] != "on" or run["group_state"] != "on":
        return "off"
    if run["work_status"] not in WORK_DONE:
        return "open"
    try:
        since = datetime.fromisoformat(str(rule["since"]))
    except ValueError:
        since = None
    # only what was delivered after he gave his word: an output that was already waiting for his
    # tap when he said `auto` stays his to tap (never a surprise post of something older)
    made_at = run.get("delivered_at") or run["occurrence_at"]
    if since is not None and made_at < since:
        return "before"
    if await gate.automation_lock(tx, run["company_id"]) is not None:
        return "locked"
    # the API (a delivered work) and the worker's sweep can both reach the same run: one at a
    # time, so the second one sees the first one's job below and sends nothing
    await tx.exec(
        "SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))",
        k="publish-run:" + str(run["run_id"]),
    )
    if await tx.scalar(
        """SELECT 1 FROM infra.server_jobs j
           WHERE j.kind = 'publish' AND j.args -> 'standing' ->> 'run' = :r LIMIT 1""",
        r=str(run["run_id"]),
    ):
        return "sent"
    pkg = await package_of(tx, run)
    if pkg is None:
        return await _hold(tx, run, NO_PACKAGE_FA, tell=False)
    d, f, cover = pkg["d"], pkg["file"], pkg["cover"]
    caption = await caption_of(tx, hub, d) if pkg["captioned"] else None
    if not caption:
        return await _hold(tx, run, NO_CAPTION_FA, output=d["ref"])
    route = await _route(tx, run["company_id"])
    if not route["ready"]:
        # never the owner's step and never a push: the run (the working group's page) says the
        # line the desk card says, and every tick asks for the technical work (⟨2026-11-11⟩ an
        # open one stands; a failed or cancelled one is made again after a cool-down, a delivered
        # one once a day at most: connections.tech_work_of); the next tick after the route is
        # ready sends it
        await CN.ensure_ig_publish_work(tx, run["company_id"], requested_by=run["work_id"])
        await _hold(tx, run, WAIT_SETUP_FA, tell=False)
        return "waiting_setup"
    account = str(rule["account"] or (route["accounts"][0] if len(route["accounts"]) == 1 else ""))
    if account not in route["accounts"]:
        return await _hold(tx, run, PICK_STANDING_FA, output=d["ref"])
    kinds: list[Kind] = ["reel" if str(f["mime"]).startswith("video/") else "post"]
    if rule["story"]:
        kinds.append("story")
    # taken before the topic ledger is written (as a tap takes it before it): one order of locks
    for what in kinds:
        await lock_publication(tx, d["ref"], str(f["id"]), account, what)
    standing = {
        "run": str(run["run_id"]),
        "group": run["group_key"],
        "routine": run["routine"],
        "occurrence": run["occurrence_at"].isoformat(),
        "since": rule["since"],
    }
    # ⟨§46⟩ the hour he set for this working group (IG-Hub holds the package till then), and
    # the comment rule the package carries for this post
    from hq_api.domain.gov_common import owner_tz

    tz = await owner_tz(tx)
    when = at_today(rule["at"], tz)
    if rule["best"]:
        # ⟨§49⟩ the hour this account's posts did best at, today while it is still ahead; too
        # little data yet: his fixed hour when he set one, else now
        from hq_api.domain import best_hour as BH

        got = await BH.best(tx, run["company_id"], account, tz)
        if got.enough and got.hour:
            when = BH.next_at(int(got.hour[:2]), tz, datetime.now(UTC), tomorrow=False)
    comment = await comment_of(tx, hub, d)
    # ⟨§47⟩ a topic is never sent twice by itself: the run's own claim stands; a run that named
    # none is read from its package (`topic.txt`, else the caption's first line)
    from hq_api.domain import topics as TP

    twin = await TP.of_package(
        tx, run, d, topic_txt=await _text_of(tx, hub, d, TP.TOPIC_NAMES), caption=caption
    )
    # he may have tapped this very file himself already: the same file to the same account in
    # the same kind is never sent twice, whatever sent it (and what he sent is no twin to hold)
    todo: list[Kind] = [
        what for what in kinds
        if await last_of(tx, d["ref"], str(f["id"]), account, what) is None
    ]  # fmt: skip
    if twin is not None and todo:
        return await _hold(
            tx, run,
            DUPLICATE_FA.format(title=str(twin["title_fa"])[:120], day=f"{twin['created_at']:%Y-%m-%d}"),
            output=d["ref"],
        )  # fmt: skip
    sent: list[Kind] = []
    for what in todo:
        sent.append(what)
        j = await _send(
            tx, GROUPS, d, f, cover if what == "reel" else None,
            hub=hub, what=what, account=account, caption=caption if what != "story" else "",
            route=route, order=None, standing=standing, scheduled_at=when,
            comment=comment if what != "story" else None,
        )  # fmt: skip
        for co_id in dict.fromkeys((run["company_id"], j["server_company_id"])):
            await audit.record(
                tx,
                GROUPS,
                company_id=co_id,
                action="publish.standing",
                action_class="A3",
                target_kind="group",
                target_ref=f"{run['group_key']}:{run['company']}",
                summary=f"on the owner's standing permission of {rule['since'] or '-'}: {what} "
                f"{f['name']} of {d['ref']} ({run['routine']}) to @{account} through "
                f"{route['server_co']}:{route['server_name']}; job {j['id']}"[:500],
            )
    if not sent:
        await _hold(tx, run, ALREADY_FA, tell=False)
        return "sent"
    await tx.exec(
        "UPDATE growth.routine_runs SET note_fa = :n WHERE id = :id",
        id=run["run_id"],
        n=AUTO_SENT_FA.format(kind=KIND_FA[sent[0]], account=account)[:500],
    )
    await events.emit(
        tx, str(run["company"]), "group.run", str(run["work_ref"]),
        {"group": run["group_key"], "routine": run["routine"], "state": "publishing",
         "output": d["ref"]},
    )  # fmt: skip
    return "publishing"


async def after_delivered(hub: Any, work_id: UUID) -> str | None:
    """A work was delivered (after its commit): when it is a routine's own work, its package
    goes out on the owner's standing word. Never raises (a deliver is not undone by it); the
    groups' tick sweeps what this missed."""
    try:
        async with hub.db.tx(await hub.companies.ids()) as tx:
            row = await tx.first(RUN_OF_WORK_SQL, w=work_id)
            if row is None:
                return None
            return await publish_run(tx, hub, dict(row))
    except Exception:  # noqa: BLE001 - the sweep tries again
        log.warning("standing publish after a deliver failed", extra={"work": str(work_id)})
        return None


async def sweep(tx: Tx, hub: Any) -> int:
    """The groups' tick: every recent run of a member with the owner's standing word whose work
    is delivered and that has not gone out yet (a package that waited for its publish path, a
    deliver whose own hook was lost). Each in its own savepoint."""
    rows = await tx.all(RUN_SWEEP_SQL, days=SWEEP_DAYS, st=["queued", "done"], done=list(WORK_DONE))
    sent = 0
    for r in rows:
        try:
            async with tx.conn.begin_nested():
                if await publish_run(tx, hub, dict(r)) == "publishing":
                    sent += 1
        except Exception:  # noqa: BLE001 - one run never stops the tick
            log.warning("standing publish failed", extra={"run": str(r["run_id"])})
    return sent


async def set_rule(
    tx: Tx,
    group_id: UUID,
    company_id: UUID,
    *,
    mode: Literal["ask", "auto"],
    account: str | None = None,
    story: bool = False,
    at: str | None = None,
    best: bool = False,
) -> dict[str, Any]:
    """The owner's word for one company in one working group. `auto` with an account names one
    of the company's registered accounts (checked when there are any; a company whose path is
    not registered yet is checked when it goes out)."""
    wanted = (account or "").strip().lstrip("@") or None
    if mode == "auto":
        accounts = (await _route(tx, company_id))["accounts"]
        if accounts and wanted is None and len(accounts) == 1:
            wanted = accounts[0]
        if accounts and wanted not in accounts:
            raise ApiError(
                422, "validation_failed",
                fields={"account": "one of: " + ", ".join("@" + a for a in accounts[:20])},
                message_fa=PICK_ACCOUNT_FA,
            )  # fmt: skip
    clock = (at or "").strip() or None
    if clock is not None and AT.fullmatch(clock) is None:
        raise ApiError(
            422, "validation_failed", fields={"at": "HH:MM"},
            message_fa="ساعت انتشار را به شکل ۱۸:۳۰ بنویس.",
        )  # fmt: skip
    rule = (
        {"mode": "auto", "account": wanted, "story": bool(story), "at": clock,
         "best": bool(best), "since": datetime.now(UTC).isoformat(), "by": "owner"}
        if mode == "auto"
        else {"mode": "ask"}
    )  # fmt: skip
    await tx.exec(
        """UPDATE growth.memberships SET publish = CAST(:p AS jsonb), updated_at = now()
           WHERE group_id = :g AND company_id = :co""",
        g=group_id,
        co=company_id,
        p=json.dumps(rule, ensure_ascii=False),
    )
    return rule


def brief_block(raw: Any) -> str:
    """What a routine's work is told when the owner gave his standing word (appended to its
    brief by the groups' tick): the package, and that nobody is asked."""
    rule = rule_of(raw)
    if rule["mode"] != "auto":
        return ""
    to = f" to @{rule['account']}" if rule["account"] else ""
    also = " and as a story" if rule["story"] else ""
    at = f" at {rule['at']} (the owner's time)" if rule["at"] else ""
    if rule["best"]:
        at = " at the hour this account's posts do best (the hub chooses it)"
    return (
        "(Publishing: the owner gave this working group his standing permission. If this "
        "routine makes something to publish (a reel, a post), the hub itself publishes its "
        f"package to Instagram{to}{also}{at} when this work is delivered; nobody is asked. The "
        "package is one output that holds the video (`.mp4`), its cover (`cover.jpg`, a JPEG: "
        "Instagram publishes no PNG) and `caption.txt` (the caption with its hashtags, UTF-8, "
        "at most 2200 characters): have the workshop turn (`workshop.run`) that builds the video leave "
        "exactly these in `out/`. When the reel asks viewers to comment a word or a number, add "
        "`comment.txt` with three lines, `keyword: <that word>`, `reply: <the private message>` "
        "and `link: https://…`: whoever comments it on this post gets the reply with the link "
        "(add `match: any` to answer every comment on it, whatever it says; `keyword` is still "
        "the word the video says, and the story's replies are answered on it alone; a line "
        "`public: …` for each reply under the comment, ten at most, warm and with an emoji: "
        "those you leave out are filled from a pool), "
        "and the story of the same work, when it goes out, answers its replies with the same "
        "rule by itself. "
        "When that one turn leaves the whole package in `out/` (the video or the picture, and "
        "`caption.txt`), its end delivers this work by itself and the package goes out, so give "
        "that turn the whole package (its input files included); a turn that leaves less wakes "
        "you to finish it (another turn, then deliver); never ask "
        "the owner to approve it. Without `caption.txt` nothing is published. A routine that "
        "makes nothing to publish (a report, an analysis) delivers as usual.)"
    )


# ------------------------------------------- ⟨2026-11-13⟩ rules on a post that is out --
# The owner (F-0018): «یجوری اصلاح کن که از داخل آپ این اتفاق بیفتد چون ما تمام مسیر هارو برای همه
# شرکت ها باز کردیم». A comment rule on a published reel or post, and a story-reply rule, are made
# by IG-Hub (its key API `POST /api/v1/rules`, IG-Hub prompt 3) from one `publish` job with meta
# `rule` and no file; its command answers `rule:<id>`. A rule job carries `rule_for` (never
# `session`), so it is no publication of its own.
RULE_WHAT_FA = {
    "comment": "کامنت هوشمند", "story_reply": "جواب دایرکت استوری", "dm": "جواب دایرکت",
}  # fmt: skip
SESSION_TRIGGERS = ("comment", "story_reply")  # what the owner's own rule route takes
RULE_QUEUED_FA = "{what} برای @{account} به IG-Hub رفت: «{word}»"
RULE_DONE_FA = "{what} روشن شد: «{word}» در @{account}"
RULE_FAILED_FA = "{what} در @{account} ساخته نشد: {why}"
RULE_NOT_OUT_FA = "این انتشار هنوز بیرون نرفته است؛ قاعده بعد از انتشار گذاشته میشود."
RULE_NEEDS_FA = "برای قاعده یک کلمه و یک جواب لازم است."


def rule_body(
    trigger: str, rule: dict[str, Any], account: str, post_ids: list[str], key: str
) -> dict[str, Any]:
    """IG-Hub's rule (its `RuleIn`): the words in every joined form, the private reply, a link as
    a button, the public replies; for one post when it names one.

    ⟨1.37⟩ §59.6 a flow's rule (site_links.flow_rules) carries its own: `public_pool` (every
    public reply, filled and in the order they go out, up to 30), `buttons` (up to three, each
    with its path's UTM link) and `cooldown_days` (365, or N: one answer per person per rule)."""
    pool = rule.get("public_pool")
    public = (
        [str(x) for x in pool][:PUBLIC_MAX]
        if isinstance(pool, list) and pool
        else with_public(rule)["public_replies"]
    )
    body: dict[str, Any] = {
        "account": account.lstrip("@"),
        "trigger": trigger,
        "keywords": word_forms(rule.get("keywords") or []),
        # every comment only on its own post; a DM or a story reply is answered on its words
        "match": "any" if trigger == "comment" and rule.get("match") == "any" else "contains",
        "reply_text": reply_lines(str(rule.get("reply") or ""))[:1000],
        # under a comment only: ten, in turn (ten people in a row, ten different replies)
        "public_replies": public if trigger == "comment" else [],
        "post_ids": [p for p in post_ids if p.isdigit()],
        "name": f"HQ {RULE_WHAT_FA.get(trigger, trigger)} @{account.lstrip('@')}"[:80],
        "key": key[:200],
    }
    buttons = [
        {"title": str(b.get("title") or "باز کردن")[:20], "url": str(b["url"])}
        for b in rule.get("buttons") or []
        if isinstance(b, dict) and re.fullmatch(r"https://\S{3,1900}", str(b.get("url") or ""))
    ][:3]
    if buttons:
        body["buttons"] = buttons
    elif rule.get("link"):
        body["buttons"] = [{"title": str(rule.get("button") or "باز کردن")[:20],
                            "url": str(rule["link"])}]  # fmt: skip
    if rule.get("cooldown_days"):
        body["cooldown_days"] = max(1, min(365, int(rule["cooldown_days"])))
    return body


async def queue_rule(
    tx: Tx, who: Principal, job_id: UUID, trigger: str, raw: Any, *,
    request_id: str | None = None,
) -> dict[str, Any]:  # fmt: skip
    """One rule for a publication that is out: `comment` on its own post (a reel or a post),
    `story_reply` for the account's story replies. Answers {job, trigger, keywords}."""
    if trigger not in SESSION_TRIGGERS:
        raise ApiError(422, "validation_failed", fields={"trigger": "comment or story_reply"})
    rule = clean_comment(raw)
    if rule is None or (trigger != "comment" and not rule["keywords"]):
        # a story reply (or a DM) is answered on its words alone
        raise ApiError(422, "validation_failed", fields={"rule": "a word and a reply"},
                       message_fa=RULE_NEEDS_FA)  # fmt: skip
    first = await tx.first(
        f"SELECT {JOB_COLS} FROM infra.server_jobs j WHERE j.id = :id AND j.kind = 'publish'"  # noqa: S608
        " AND j.args ? 'session'",
        id=job_id,
    )
    if first is None:
        raise ApiError(404, "not_found", f"publication {job_id}")
    a0 = OR._j(first["args"]) or {}
    s0 = a0.get("session") or {}
    row = await tx.first(
        LAST_SQL, out=str(s0.get("output") or ""), f=str(s0.get("file_id") or ""),
        a=str(a0.get("account") or ""), k=str(a0.get("kind") or ""),
    )  # fmt: skip
    j = dict(row or first)
    now = view(j)
    if now.state != "published":
        raise ApiError(409, "validation_failed", f"it is {now.state}", message_fa=RULE_NOT_OUT_FA)
    args = OR._j(j["args"]) or {}
    s = args.get("session") or {}
    account = str(args.get("account") or "")
    ext = str((OR._j(j.get("result")) or {}).get("external_id") or "")
    posts = [ext] if trigger == "comment" and ext.isdigit() else []
    company_id = await tx.scalar(
        "SELECT id FROM core.companies WHERE code = :c", c=str(s.get("company") or "")
    )
    if company_id is None:
        raise ApiError(409, "validation_failed", "no company")
    route = await _route(tx, company_id)
    server = await SV.load_server(tx, route["server_name"], company=route["server_co"])
    key = f"rule:{trigger}:{ext or j['id']}:{','.join(rule['keywords'])}"
    body = rule_body(trigger, rule, account, posts, key)
    what = RULE_WHAT_FA[trigger]
    made = await SV.create_job(
        tx,
        server=server,
        kind="publish",
        args={"account": account, "kind": str(args.get("kind") or ""), "caption": "", "files": [],
              "command": args.get("command"), "placement": args.get("placement"),
              "rule_for": {"order": s.get("order"), "output": s.get("output"),
                           "company": s.get("company"), "trigger": trigger},
              "meta": {"kind": "rule", "rule": body, "key": key, "account": account}},
        actor_kind=who.kind,
        actor_code=who.code,
        work_ref=s.get("work"),
        summary=f"{what} برای @{account}",
        request_id=request_id,
    )  # fmt: skip
    word = body["keywords"][0] if body["keywords"] else ""
    ref = str(s.get("order") or "")
    rep = await OR.ensure(tx, ref) if ref else None
    if rep is not None:
        await OR._append_steps(tx, rep["id"], [_line(
            SYSTEM_FA, RULE_QUEUED_FA.format(what=what, account=account, word=word))])  # fmt: skip
    await audit.record(
        tx, who, company_id=company_id, action="publish.rule", action_class="A2",
        target_kind="order" if ref else "deliverable", target_ref=ref or str(s.get("output") or ""),
        summary=f"{trigger} rule on @{account} ({', '.join(body['keywords'])}); job {made['id']}"[:500],
        request_id=request_id,
    )  # fmt: skip
    return {"job": str(made["id"]), "trigger": trigger, "keywords": body["keywords"]}


async def _rule_ended(tx: Tx, j: dict[str, Any], args: dict[str, Any]) -> None:
    """A rule job ended: the session says it is on (IG-Hub's `rule:<id>`), or why not."""
    rf = args.get("rule_for") or {}
    rule = (args.get("meta") or {}).get("rule") or {}
    what = RULE_WHAT_FA.get(str(rf.get("trigger")), "قاعده")
    account = str(args.get("account") or "")
    word = (rule.get("keywords") or [""])[0]
    ext = str((OR._j(j.get("result")) or {}).get("external_id") or "")
    ok = j["state"] == "done" and ext.startswith("rule:")
    if ok:
        say = RULE_DONE_FA.format(what=what, account=account, word=word)
    else:
        why = HZ.humanize(str(j.get("summary_fa") or "")) or "IG-Hub نپذیرفت"
        say = RULE_FAILED_FA.format(what=what, account=account, why=why)
    ref = str(rf.get("order") or "")
    rep = await OR.ensure(tx, ref) if ref else None
    if rep is not None:
        await OR._append_steps(tx, rep["id"], [_line(SYSTEM_FA, say)])


SAME_OUTPUT_SQL = f"""SELECT {JOB_COLS} FROM infra.server_jobs j
    WHERE j.kind = 'publish' AND j.args -> 'session' ->> 'output' = :out
      AND j.args ->> 'account' = :a AND j.args ->> 'kind' = ANY(CAST(:kinds AS text[]))
    ORDER BY j.created_at DESC LIMIT 20"""  # noqa: S608 - constant columns
RULE_MADE_SQL = """SELECT 1 FROM infra.server_jobs j
    WHERE j.kind = 'publish' AND j.args -> 'rule_for' ->> 'output' = :out
      AND j.args ->> 'account' = :a AND j.args -> 'rule_for' ->> 'trigger' = 'story_reply'
      AND j.state IN ('queued', 'running', 'done') LIMIT 1"""


async def _story_rule(tx: Tx, args: dict[str, Any]) -> None:
    """⟨2026-11-13⟩ The comment rule of a reel or post is made for the account's story replies once
    the story of the same output is out, whichever of the two went out first, with no one's
    tap: the working group's own publish (n8n, a standing word: no order) as well as the
    owner's. The owner: «بحث دکمه نیست باید اتوماتیک پشت صحنه انجام بشه». Once per output."""
    out = str((args.get("session") or {}).get("output") or "")
    account = str(args.get("account") or "")
    if not out or not account:
        return
    if await tx.first(RULE_MADE_SQL, out=out, a=account) is not None:
        return
    rows = [
        {**dict(r), "args": OR._j(r["args"]) or {}}
        for r in await tx.all(
            SAME_OUTPUT_SQL, out=out, a=account, kinds=["reel", "post", "carousel", "story"]
        )
    ]
    comment = next(
        (c for r in rows if r["args"].get("kind") != "story"
         if (c := (r["args"].get("meta") or {}).get("comment"))),
        None,
    )  # fmt: skip
    story = next(
        (r for r in rows if r["args"].get("kind") == "story" and view(r).state == "published"),
        None,
    )
    if not comment and story is not None:
        comment = (story["args"].get("meta") or {}).get("story_rule")
    # a story reply is answered on its words alone: a rule for every comment has none to give
    if comment and comment.get("keywords") and story is not None:
        await queue_rule(tx, SERVICE, story["id"], "story_reply", {**comment, "match": "contains"})


# ---------------------------------------------- ⟨1.37⟩ §59.6 a flow's three rules --
# A flow line's publish step (lines/adapters/publish.py, `route: standing`) sends the reel and the
# story with `flow` = {run, step, automation, platform, rules}. When the hub hears the reel is out
# it makes the post's `comment` rule and the account's `dm` rule, when the story is out its
# `story_reply` rule; each once per output, each with its own UTM (site_links.flow_rules), and the
# step waiting for the reel completes (the engine's callback). A rule IG-Hub refuses is tried once
# more the way IG-Hub took rules before IGHUB_04 (ten public replies, no `cooldown_days`), then told
# once in the run's note; never dropped silently.
FLOW_RULE_MADE_SQL = """SELECT 1 FROM infra.server_jobs j
    WHERE j.kind = 'publish' AND j.args -> 'rule_for' ->> 'output' = :out
      AND j.args ->> 'account' = :a AND j.args -> 'rule_for' ->> 'trigger' = :t
      AND j.state IN ('queued', 'running', 'done') LIMIT 1"""
COMPAT_PUBLIC = 10  # what IG-Hub takes before IGHUB_04
RULE_COMPAT_FA = (
    "{what} در @{account} با ده جواب عمومی و بی فاصله‌ی تکرار ساخته شد (IG-Hub هنوز بیشتر نمیگیرد)."
)
RULE_NO_POST_FA = "{what} ساخته نشد: شناسه‌ی پست از IG-Hub نرسید."
FLOW_STORY_FAILED_FA = "استوری در @{account} منتشر نشد: {why}"
FLOW_CANCELLED_FA = "لغو شد"
FLOW_OUT_FA = "منتشر شد: {kind} در @{account}"


async def flow_note(tx: Tx, run_ref: str, say: str) -> None:
    """Told once in the run: the line run's note gains the sentence unless it holds it already."""
    if not run_ref or not say:
        return
    await tx.exec(
        """UPDATE lines.runs SET note_fa = left(CASE
               WHEN coalesce(note_fa, '') = '' THEN CAST(:n AS text)
               WHEN position(CAST(:n AS text) in note_fa) > 0 THEN note_fa
               ELSE note_fa || ' · ' || CAST(:n AS text) END, 1000), updated_at = now()
           WHERE ref = :r""",
        r=run_ref,
        n=say[:500],
    )


async def _flow_rule_job(
    tx: Tx, args: dict[str, Any], rule_for: dict[str, Any], body: dict[str, Any], key: str,
    *, compat: bool = False,
) -> None:  # fmt: skip
    """One rule job of a flow on IG-Hub's server (as queue_rule makes one), audited on its run."""
    company_id = await tx.scalar(
        "SELECT id FROM core.companies WHERE code = :c", c=str(rule_for.get("company") or "")
    )
    if company_id is None:
        return
    account = str(args.get("account") or "")
    trigger = str(rule_for.get("trigger") or "")
    route = await _route(tx, company_id)
    server = await SV.load_server(tx, route["server_name"], company=route["server_co"])
    meta: dict[str, Any] = {"kind": "rule", "rule": body, "key": key, "account": account}
    if compat:
        meta["compat"] = True
    made = await SV.create_job(
        tx,
        server=server,
        kind="publish",
        args={"account": account, "kind": str(args.get("kind") or ""), "caption": "", "files": [],
              "command": args.get("command"), "placement": args.get("placement"),
              "rule_for": rule_for, "meta": meta},
        actor_kind=SERVICE.kind,
        actor_code=SERVICE.code,
        summary=f"{RULE_WHAT_FA.get(trigger, 'قاعده')} برای @{account}",
    )  # fmt: skip
    await audit.record(
        tx, SERVICE, company_id=company_id, action="publish.rule", action_class="A2",
        target_kind="line_run", target_ref=str(rule_for.get("run") or "")[:64],
        summary=f"{trigger} rule on @{account} ({', '.join(body.get('keywords') or []) or 'any'})"
        f"{' again, as IG-Hub took rules before' if compat else ''}; job {made['id']}"[:500],
    )  # fmt: skip


async def queue_flow_rule(tx: Tx, j: dict[str, Any], args: dict[str, Any], trigger: str) -> None:
    """The flow's `trigger` rule for the output that is out, once (its key: the run, the trigger
    and the account). A comment rule needs the post's id: never one for every post."""
    flow = args.get("flow") or {}
    rule = (flow.get("rules") or {}).get(trigger)
    if not isinstance(rule, dict):
        return
    s = args.get("session") or {}
    out, account = str(s.get("output") or ""), str(args.get("account") or "")
    if await tx.first(FLOW_RULE_MADE_SQL, out=out, a=account, t=trigger) is not None:
        return
    ext = str((OR._j(j.get("result")) or {}).get("external_id") or "")
    posts = [ext] if trigger == "comment" and ext.isdigit() else []
    if trigger == "comment" and not posts:
        await flow_note(tx, str(flow.get("run") or ""),
                        RULE_NO_POST_FA.format(what=RULE_WHAT_FA[trigger]))  # fmt: skip
        return
    key = f"flow:{trigger}:{out}:{account.lstrip('@')}"
    rule_for = {"run": flow.get("run"), "step": flow.get("step"), "output": out,
                "company": s.get("company"), "trigger": trigger,
                "automation": flow.get("automation")}  # fmt: skip
    await _flow_rule_job(tx, args, rule_for, rule_body(trigger, rule, account, posts, key), key)


async def _flow_rule_ended(tx: Tx, j: dict[str, Any], args: dict[str, Any]) -> None:
    """A flow's rule job ended: on, or tried once more as IG-Hub took rules before IGHUB_04, or
    told once in the run."""
    rf = args.get("rule_for") or {}
    meta = args.get("meta") or {}
    body = meta.get("rule") or {}
    what = RULE_WHAT_FA.get(str(rf.get("trigger")), "قاعده")
    account = str(args.get("account") or "")
    ext = str((OR._j(j.get("result")) or {}).get("external_id") or "")
    ok = j["state"] == "done" and ext.startswith("rule:")
    newer = len(body.get("public_replies") or []) > COMPAT_PUBLIC or "cooldown_days" in body
    if not ok and not meta.get("compat") and newer:
        older = {**body, "public_replies": list(body.get("public_replies") or [])[:COMPAT_PUBLIC]}
        older.pop("cooldown_days", None)
        await _flow_rule_job(tx, args, rf, older, str(meta.get("key") or ""), compat=True)
        return
    if ok and not meta.get("compat"):
        return
    if ok:
        say = RULE_COMPAT_FA.format(what=what, account=account)
    else:
        why = HZ.humanize(str(j.get("summary_fa") or "")) or "IG-Hub نپذیرفت"
        say = RULE_FAILED_FA.format(what=what, account=account, why=why)
    await flow_note(tx, str(rf.get("run") or ""), say)


def _flow_entry(
    flow: dict[str, Any], kind: str, j: dict[str, Any], done: SessionPublish
) -> dict[str, Any]:
    ext = str((OR._j(j.get("result")) or {}).get("external_id") or "")
    at = done.published_at or datetime.now(UTC)
    return {"platform": str(flow.get("platform") or "instagram_reel"), "kind": kind,
            "external_id": ext if ext.isdigit() else None, "url": done.url,
            "at": at.isoformat()}  # fmt: skip


async def _flow_after(
    tx: Tx, j: dict[str, Any], args: dict[str, Any], done: SessionPublish
) -> dict[str, Any] | None:
    """A flow's publication ended (or answered): its rules once it is out; the reel's end is the
    publish step's (the engine's callback body), a story's failure is told in the run."""
    flow = args.get("flow") or {}
    kind = str(args.get("kind") or "")
    account = str(args.get("account") or "")
    run_ref = str(flow.get("run") or "")
    if done.state in ("scheduled", "publishing"):
        return None  # IG-Hub holds it: its end comes with a later question (follow_up)
    ok = done.state == "published"
    if ok:
        for trigger in ("story_reply",) if kind == "story" else ("comment", "dm"):
            try:
                async with tx.conn.begin_nested():
                    await queue_flow_rule(tx, j, args, trigger)
            except Exception:  # noqa: BLE001 - the post is out whatever its rule does
                log.warning("a flow rule was not queued", extra={"job": str(j["id"])})
                await flow_note(tx, run_ref, RULE_FAILED_FA.format(
                    what=RULE_WHAT_FA[trigger], account=account, why="خطای هاب"))  # fmt: skip
    why = FLOW_CANCELLED_FA if done.state == "cancelled" else (done.note_fa or "-")
    if kind == "story":
        if not ok:
            await flow_note(tx, run_ref, FLOW_STORY_FAILED_FA.format(account=account, why=why))
        return None
    kind_fa = KIND_FA.get(kind, "پست")
    if not ok:
        return {"run": run_ref, "step": flow.get("step"), "ok": False,
                "error_fa": FAILED_FA.format(kind=kind_fa, account=account, why=why)[:900]}  # fmt: skip
    published = [_flow_entry(flow, kind, j, done)]
    s = args.get("session") or {}
    for r in await tx.all(SAME_OUTPUT_SQL, out=str(s.get("output") or ""), a=account,
                          kinds=["story"]):  # fmt: skip
        row = {**dict(r), "args": OR._j(r["args"]) or {}}
        if (v := view(row)).state == "published":
            published.append(_flow_entry(flow, "story", row, v))
            break
    text = FLOW_OUT_FA.format(kind=kind_fa, account=account) + (
        f" · {done.url}" if done.url else ""
    )
    return {"run": run_ref, "step": flow.get("step"), "ok": True, "text": text,
            "data": {"published": published, "account": account}}  # fmt: skip


async def _flow_job_ended(hub: Any, job_id: UUID) -> bool:
    """A job of a flow (its publication or one of its rules): handled here, True; else False."""
    back: dict[str, Any] | None = None
    async with hub.db.tx(await hub.companies.ids()) as tx:
        row = await tx.first(
            f"SELECT {JOB_COLS} FROM infra.server_jobs j WHERE j.id = :id AND j.kind = 'publish'",  # noqa: S608
            id=job_id,
        )
        if row is None:
            return False
        j = dict(row)
        args = OR._j(j["args"]) or {}
        if (args.get("rule_for") or {}).get("run"):
            if j["state"] not in LIVE:
                await _flow_rule_ended(tx, j, args)
            return True
        flow = args.get("flow") or {}
        if not flow:
            return False
        if j["state"] in LIVE:
            return True
        done = view(j)
        back = await _flow_after(tx, j, args, done)
        if back is not None:
            company_id = await tx.scalar(
                "SELECT id FROM core.companies WHERE code = :c",
                c=str((args.get("session") or {}).get("company") or ""),
            )
            if company_id is not None:
                await audit.record(
                    tx, SERVICE, company_id=company_id,
                    action="publish.flow_done" if back["ok"] else "publish.flow_failed",
                    action_class="A1", target_kind="line_run",
                    target_ref=str(flow.get("run") or "")[:64],
                    summary=f"{args.get('kind')} to @{args.get('account')} for "
                    f"{flow.get('automation') or flow.get('run')}: "
                    f"{done.url or ''}{'' if back['ok'] else done.note_fa or done.state}"[:500],
                )  # fmt: skip
    if back is not None:
        from hq_api.lines import engine as LE

        try:
            await LE.on_callback(hub, back)
        except ApiError:
            log.info("the flow's publish step was not waiting", extra={"job": str(job_id)})
        except Exception:  # noqa: BLE001 - the publication's end never fails on it
            log.warning("the flow's publish step was not completed", extra={"job": str(job_id)})
    return True


async def after_job(hub: Any, job_id: UUID) -> None:
    """The publish job of a session (or ⟨§45⟩ of a standing word) ended, after its result was
    committed: the session says so (the run's note does, and a failure is told to the owner),
    and the company's audit trail keeps it. ⟨§46⟩ A publication IG-Hub holds for its time (or
    Meta is still preparing) is said once as «زمان‌بندی شد»; its end is said when a later
    question (follow_up) brings it."""
    from hq_api.domain import publications as PB
    from hq_api.domain import publish_keep as PK
    from hq_api.domain.gov_common import owner_tz

    await PB.on_job(hub, job_id)  # ⟨1.39⟩ §60.1 the chain's row follows IG-Hub's answer
    if await _flow_job_ended(hub, job_id):  # ⟨1.37⟩ §59.2 a flow line's publication or rule
        return
    kept: str | None = None
    async with hub.db.tx(await hub.companies.ids()) as tx:
        j = await tx.first(
            f"SELECT {JOB_COLS} FROM infra.server_jobs j WHERE j.id = :id AND j.kind = 'publish'",  # noqa: S608
            id=job_id,
        )
        if j is None:
            return
        j = dict(j)
        args = OR._j(j["args"]) or {}
        if args.get("rule_for"):
            # ⟨2026-11-13⟩ a rule's job, no publication of its own
            if j["state"] not in LIVE:
                await _rule_ended(tx, j, args)
            return
        s = args.get("session") or {}
        meta = args.get("meta") or {}
        standing = args.get("standing") or {}
        ref = str(s.get("order") or "")
        if not (ref or standing) or j["state"] in LIVE:
            return
        done = view(j)
        kind = KIND_FA.get(str(args.get("kind")), "پست")
        account = str(args.get("account") or "")
        rep = await OR.ensure(tx, ref) if ref else None
        run = None
        if standing:
            run = await tx.first(RUN_BY_ID_SQL, r=str(standing.get("run") or ""))
        if meta.get("cancel") and done.state != "published":
            # ⟨§51⟩ the end of a cancel: gone, or IG-Hub refused and the publication stands
            if done.state == "cancelled":
                say = CANCEL_DONE_FA.format(kind=kind, account=account)
            else:
                why = HZ.humanize(str(j.get("summary_fa") or "")) or "IG-Hub نپذیرفت"
                say = CANCEL_FAILED_FA.format(kind=kind, account=account, why=why)
            if rep is not None:
                await OR._append_steps(tx, rep["id"], [_line(SYSTEM_FA, say)])
            if run is not None and args.get("kind") != "story":
                await tx.exec(
                    "UPDATE growth.routine_runs SET note_fa = :n WHERE id = :id",
                    id=run["run_id"],
                    n=say[:500],
                )
            return
        if done.state == "cancelled":
            return  # cancelled before it reached IG-Hub: said when he cancelled it
        if done.state in ("scheduled", "publishing"):
            # not out yet: said once, when the command first answered (never for each question)
            if meta.get("check") or j["state"] != "done":
                return
            if done.state == "scheduled" and done.scheduled_at is not None:
                when = when_fa(done.scheduled_at, await owner_tz(tx))
                say = SCHEDULED_FA.format(kind=kind, account=account, when=when)
            else:
                say = QUEUED_FA.format(kind=kind, account=account)
            if rep is not None:
                await OR._append_steps(tx, rep["id"], [_line(SYSTEM_FA, say)])
            if run is not None and args.get("kind") != "story":
                await tx.exec(
                    "UPDATE growth.routine_runs SET note_fa = :n WHERE id = :id",
                    id=run["run_id"],
                    n=say[:500],
                )
            return
        ok = done.state == "published"
        if ok and s.get("order"):
            try:
                async with tx.conn.begin_nested():
                    from hq_api.domain import flows as FL

                    await FL.on_published(tx, args, done)
            except Exception:  # noqa: BLE001 - the post is out whatever its notice does
                log.warning("the flow's notice was not sent", extra={"job": str(job_id)})
        if ok and args.get("kind") in ("story", "reel", "post", "carousel"):
            try:
                async with tx.conn.begin_nested():
                    await _story_rule(tx, args)
            except Exception:  # noqa: BLE001 - the story is out whatever its rule does
                log.warning("the story's reply rule was not queued", extra={"job": str(job_id)})
        if ok:
            # ⟨1.36⟩ §58.4 confirmed: its package is kept (filed below), the rest swept in 24 h (72 until 2026-11-20)
            try:
                async with tx.conn.begin_nested():
                    kept = await PK.on_published(tx, j)
            except Exception:  # noqa: BLE001 - the publication's end never fails on it
                log.warning("the published package was not recorded", extra={"job": str(job_id)})
        company_id = await tx.scalar(
            "SELECT id FROM core.companies WHERE code = :c", c=str(s.get("company") or "")
        )
        if rep is not None:
            if ok:
                say = DONE_FA.format(kind=kind, account=account)
                say += f" · {done.url}" if done.url else ""
            else:
                say = FAILED_FA.format(kind=kind, account=account, why=done.note_fa or "-")
            await OR._append_steps(tx, rep["id"], [_line(SYSTEM_FA, say)])
        if standing:
            if ok:
                note = AUTO_DONE_FA.format(kind=kind, account=account)
                note += f" · {done.url}" if done.url else ""
            else:
                note = AUTO_FAILED_FA.format(kind=kind, account=account, why=done.note_fa or "-")
            # the reel's (or the post's) end is the run's note; a story's failure is told too
            if run is not None and (args.get("kind") != "story" or not ok):
                await tx.exec(
                    "UPDATE growth.routine_runs SET note_fa = :n WHERE id = :id",
                    id=run["run_id"],
                    n=note[:500],
                )
            if run is not None and not ok and company_id is not None:
                from hq_api.domain import notify

                await notify.raise_notification(
                    tx,
                    company_id=company_id,
                    company_code=str(run["company"]),
                    level="report",
                    title_fa=FAILED_TITLE_FA.format(
                        group=run["group_fa"], company=run["company_fa"] or run["company"]
                    )[:300],
                    body_fa=note,
                    link_kind="deliverable",
                    link_ref=str(s.get("output") or ""),
                    source_kind="system",
                    source_code="publish",
                    owner_action=True,
                )
        # ⟨2026-11-27⟩ sent again by itself and still not out: the owner hears it (a standing
        # word's run is told above)
        gave_up = not ok and (_resends(meta) > 0 or _never_ran(j))
        if gave_up and company_id is not None and not (standing and run is not None):
            from hq_api.domain import notify

            gave_up_fa = GAVE_UP_TITLE_FA.format(kind=kind, n=_resends(meta) + 1)
            why_fa = FAILED_FA.format(kind=kind, account=account, why=done.note_fa or "-")
            await notify.raise_notification(
                tx,
                company_id=company_id,
                company_code=str(s.get("company") or ""),
                level="report",
                title_fa=gave_up_fa[:300],
                body_fa=why_fa[:1000],
                link_kind="order" if ref else "deliverable",
                link_ref=ref or str(s.get("output") or ""),
                source_kind="system",
                source_code="publish",
                owner_action=True,
            )
        if company_id is not None:
            outcome = (
                f"published {done.url or ''}" if ok else f"failed ({j['error_code'] or j['state']})"
            )
            base = "publish.standing" if standing else "publish.session"
            await audit.record(
                tx,
                SERVICE,
                company_id=company_id,
                action=f"{base}_done" if ok else f"{base}_failed",
                action_class="A1",
                target_kind="group" if standing and not ref else "order",
                target_ref=ref or f"{standing.get('group')}:{s.get('company')}",
                summary=f"{args.get('kind')} to @{account} from {ref or s.get('output')}: "
                f"{outcome}"[:500],
            )
    if kept is not None:
        await PK.after_published(hub, kept)


async def cancel(
    tx: Tx, who: Principal, job_id: UUID, *, request_id: str | None = None
) -> SessionPublish:
    """⟨§51⟩ The owner takes back a publication that is not out yet (set for a time, or still
    being prepared). One that never reached IG-Hub is cancelled here; one IG-Hub holds is
    cancelled there by a `publish` job with meta `cancel` and no file (its command answers
    `cancelled:pub:<id>`, or the post's link when it went out first). `409 not_cancellable` for
    anything else. `job`: any job of that publication."""
    first = await tx.first(
        f"SELECT {JOB_COLS} FROM infra.server_jobs j WHERE j.id = :id AND j.kind = 'publish'"  # noqa: S608
        " AND j.args ? 'session'",
        id=job_id,
    )
    if first is None:
        raise ApiError(404, "not_found", f"publication {job_id}")
    a0 = OR._j(first["args"]) or {}
    s0 = a0.get("session") or {}
    row = await tx.first(
        LAST_SQL, out=str(s0.get("output") or ""), f=str(s0.get("file_id") or ""),
        a=str(a0.get("account") or ""), k=str(a0.get("kind") or ""),
    )  # fmt: skip
    j = dict(row or first)
    now = view(j)
    args = OR._j(j["args"]) or {}
    meta = dict(args.get("meta") or {})
    if now.state not in ("scheduled", "publishing"):
        raise ApiError(409, "not_cancellable", f"it is {now.state}", message_fa=NOT_CANCELLABLE_FA)
    if meta.get("cancel") and str(j["state"]) in ("queued", "running"):
        return now  # a cancel is on its way already
    s = args.get("session") or {}
    ref = str(s.get("order") or "") or None
    kind = KIND_FA.get(str(args.get("kind")), "پست")
    account = str(args.get("account") or "")
    company_id = await tx.scalar(
        "SELECT id FROM core.companies WHERE code = :c", c=str(s.get("company") or "")
    )
    result = OR._j(j.get("result")) or {}
    ext = str(meta.get("check") or meta.get("cancel") or result.get("external_id") or "")
    job = await SV.load_job(tx, j["id"], lock=True)
    if not ext.startswith(PENDING):
        # the first job itself: IG-Hub has nothing yet
        if str(job["state"]) != "queued" or job.get("dispatched_at") is not None:
            raise ApiError(
                409, "not_cancellable", "the file is on its way", message_fa=STILL_SENDING_FA
            )
        await SV.cancel(tx, job, CANCEL_CODE, "مدیر کل انتشار را لغو کرد")
        said, new_id = CANCEL_DONE_FA.format(kind=kind, account=account), j["id"]
        await _follow(tx, j["id"])
    else:
        if company_id is None:
            raise ApiError(409, "not_cancellable", message_fa=NOT_CANCELLABLE_FA)
        route = await _route(tx, company_id)
        server = await SV.load_server(tx, route["server_name"], company=route["server_co"])
        meta.pop("check", None)
        made = await SV.create_job(
            tx,
            server=server,
            kind="publish",
            args={**args, "caption": "", "files": [], "meta": {**meta, "cancel": ext}},
            actor_kind=who.kind,
            actor_code=who.code,
            work_ref=job.get("work_ref"),
            summary=f"لغو انتشار {kind} در @{account}",
            timeout_s=CHECK_TIMEOUT_S,
            request_id=request_id,
        )
        said, new_id = CANCEL_ASKED_FA.format(kind=kind, account=account), made["id"]
        await _follow(tx, made["id"])
    if ref:
        rep = await OR.ensure(tx, ref)
        if rep is not None:
            await OR._append_steps(tx, rep["id"], [_line(OWNER_FA, said)])
    if company_id is not None:
        await audit.record(
            tx,
            who,
            company_id=company_id,
            action="publish.cancel",
            action_class="A2",
            target_kind="order" if ref else "deliverable",
            target_ref=ref or str(s.get("output") or ""),
            summary=f"the owner cancelled {args.get('kind')} to @{account} of "
            f"{s.get('output')} ({ext or 'not sent yet'}); job {new_id}"[:500],
            request_id=request_id,
        )
    out = await tx.one(
        f"SELECT {JOB_COLS} FROM infra.server_jobs j WHERE j.id = :id",  # noqa: S608
        id=new_id,
    )
    return view(dict(out))


# A publication set for a later time is followed from that time on (not from the day it was
# sent: one set 10 days ahead is asked about when it is due), and one not due yet is left out of
# the batch so it never crowds out the ones that are.
FOLLOW_SQL = """SELECT j.id, j.state, j.args, j.result, j.summary_fa, j.error_code, j.created_at,
       j.finished_at, j.work_ref
FROM infra.server_jobs j
CROSS JOIN LATERAL (
    SELECT CASE WHEN j.args -> 'meta' ->> 'scheduled_at' ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}T'
                THEN CAST(j.args -> 'meta' ->> 'scheduled_at' AS timestamptz) END AS at) s
WHERE j.kind = 'publish' AND j.args ? 'session'
  AND GREATEST(j.created_at, s.at) > now() - interval '8 days'
  AND (((s.at IS NULL OR s.at <= CAST(:now AS timestamptz))
   AND ((j.state = 'done' AND j.result ->> 'external_id' LIKE 'pub:%' AND j.result ->> 'url' IS NULL)
       OR (j.state = 'failed' AND j.args -> 'meta' ? 'check'
           AND j.error_code = ANY(CAST(:transient AS text[])))
       OR (j.state = 'cancelled' AND j.args -> 'meta' ? 'check'
           AND j.error_code = ANY(CAST(:held AS text[])))
       OR (j.state = 'failed' AND j.args -> 'meta' ? 'cancel'
           AND COALESCE(j.error_code, '') <> 'publish_cancelled')
       OR (j.state = 'cancelled' AND j.args -> 'meta' ? 'cancel'
           AND j.error_code = ANY(CAST(:held AS text[])))))
   -- ⟨2026-11-27⟩ a publication's own job the runner never ran, whatever its time: sent again
   OR (j.state = 'failed' AND j.error_code = ANY(CAST(:transient AS text[]))
       AND NOT j.args -> 'meta' ? 'check' AND NOT j.args -> 'meta' ? 'cancel'
       AND NOT j.args ? 'rule_for' AND NOT j.args ? 'trial'
       AND j.finished_at > CAST(:now AS timestamptz) - CAST(:within AS interval)))
  AND NOT EXISTS (
      SELECT 1 FROM infra.server_jobs n
      WHERE n.kind = 'publish' AND n.created_at > j.created_at
        AND n.args -> 'session' ->> 'output' = j.args -> 'session' ->> 'output'
        AND n.args -> 'session' ->> 'file_id' = j.args -> 'session' ->> 'file_id'
        AND n.args ->> 'account' = j.args ->> 'account' AND n.args ->> 'kind' = j.args ->> 'kind')
ORDER BY j.created_at LIMIT 50"""


NEWER_SQL = """SELECT 1 FROM infra.server_jobs n
WHERE n.kind = 'publish' AND n.created_at > :t AND n.args -> 'session' ->> 'output' = :o
  AND n.args -> 'session' ->> 'file_id' = :f AND n.args ->> 'account' = :a AND n.args ->> 'kind' = :k
LIMIT 1"""


async def _resend(tx: Tx, j: dict[str, Any], now: datetime) -> bool:
    """⟨2026-11-27⟩ A publication's job the runner never ran goes again, the same job under the
    same IG-Hub key, once its wait is over (RESEND_AFTER: 2, 5, 10 minutes after the failure).
    Its time stays when it is still ahead; one gone by is «now». Never at night (quiet_hours):
    then it is set for the morning (IG-Hub holds it; its page's pace is IG-Hub's own). The
    session hears it as a step. True: sent."""
    from hq_api.domain import quiet_hours as QH

    args = OR._j(j["args"]) or {}
    meta = dict(args.get("meta") or {})
    n = _resends(meta)
    since = j["finished_at"] or j["created_at"]
    if now < since + RESEND_AFTER[min(n, len(RESEND_AFTER) - 1)]:
        return False
    meta["resend"] = n + 1
    when = _when(meta.get("scheduled_at"))
    if when is None or when <= now + SOON:
        meta.pop("scheduled_at", None)
        when = now
    account = str(args.get("account") or "")
    if QH.is_quiet(when, account):
        meta["scheduled_at"] = QH.out_of_night(when).isoformat()
    s = args.get("session") or {}
    kind = KIND_FA.get(str(args.get("kind")), "پست")
    try:
        async with tx.conn.begin_nested():
            # a tap, a flow or another follow-up sending the same publication meanwhile: one
            o, f, a, k = publication_of(j)
            await lock_publication(tx, o, f, a, k)
            if await tx.scalar(NEWER_SQL, t=j["created_at"], o=o, f=f, a=a, k=k):
                return False
            company_id = await tx.scalar(
                "SELECT id FROM core.companies WHERE code = :c", c=str(s.get("company") or "")
            )
            if company_id is None:
                return False
            route = await _route(tx, company_id)
            server = await SV.load_server(tx, route["server_name"], company=route["server_co"])
            made = await SV.create_job(
                tx,
                server=server,
                kind="publish",
                args={**args, "meta": meta},
                actor_kind=SERVICE.kind,
                actor_code=SERVICE.code,
                work_ref=j["work_ref"],
                summary=f"ارسال دوباره‌ی {kind} در @{account} ({n + 1} از {RESEND_MAX})",
                timeout_s=TIMEOUT_S,
            )
            await _follow(tx, made["id"])
            if s.get("order"):
                rep = await OR.ensure(tx, str(s["order"]))
                if rep is not None:
                    say = RESENT_FA.format(kind=kind, account=account, n=n + 1, of=RESEND_MAX)
                    await OR._append_steps(tx, rep["id"], [_line(SYSTEM_FA, say)])
            await audit.record(
                tx, SERVICE, company_id=company_id, action="publish.resent", action_class="A1",
                target_kind="order" if s.get("order") else "deliverable",
                target_ref=str(s.get("order") or s.get("output") or "")[:64],
                summary=f"{args.get('kind')} to @{account}: job {j['id']} never ran "
                f"({j.get('error_code')}); sent again as {made['id']} ({n + 1}/{RESEND_MAX}, "
                f"key {meta.get('key')})"[:500],
            )  # fmt: skip
    except Exception:  # noqa: BLE001 - one publication never stops the others
        log.warning("publish resend failed", extra={"job": str(j["id"])})
        return False
    log.info("publish resent", extra={"job": str(j["id"]), "try": n + 1})
    return True


async def follow_up(hub: Any, now: datetime | None = None) -> int:
    """⟨§46⟩ Every publication IG-Hub still holds (scheduled, or being prepared by Meta) is
    asked about again: a `publish` job with meta `check` and no file, 90 seconds after its time
    and then every 3 minutes, for 6 hours. Its answer is the publication's record from then on
    (the newest job is), so the session and the run hear its end as they hear any other.

    The 6 hours run from its time, or for one sent for now from its first answer
    (`meta.first_at`, carried by every question and cancel after it): never from the newest
    question, which would move them on with every answer and ask without end.

    ⟨2026-11-16⟩ One IG-Hub holds for its closed page (`held` in its answer, then `meta.held`) is
    asked about every 10 minutes for as long as it waits: IG-Hub sends it once the page loads,
    and its answer then ends it as any other."""
    now = now or datetime.now(UTC)
    asked = 0
    async with hub.db.tx(await hub.companies.ids()) as tx:
        rows = await tx.all(
            FOLLOW_SQL, transient=list(TRANSIENT), held=list(HELD), now=now,
            within=RESEND_WITHIN,
        )  # fmt: skip
        for row in rows:
            j = dict(row)
            if _never_ran(j):
                if _resendable(j, now) and await _resend(tx, j, now):
                    asked += 1
                continue
            args = OR._j(j["args"]) or {}
            meta = dict(args.get("meta") or {})
            result = OR._j(j.get("result")) or {}
            # a question that was never answered, or ⟨§51⟩ a cancel IG-Hub refused: asked again
            again = meta.get("check") or meta.pop("cancel", None)
            ext = str(again or result.get("external_id") or "")
            if result.get("held"):
                meta["held"] = True  # carried by every question after it
            held = bool(meta.get("held"))
            when = _when(meta.get("scheduled_at"))
            since = j["finished_at"] or j["created_at"]
            # a chain from before `first_at` was carried starts its window here, once
            first = _when(meta.get("first_at")) or since
            meta["first_at"] = first.isoformat()
            due = max(when, since) if when is not None else since
            due += CHECK_HELD if held else CHECK_EVERY if again else CHECK_AFTER
            if not ext.startswith(PENDING) or now < due:
                continue
            # ⟨2026-12-04⟩ IG-Hub's own quiet night holds every page till the morning (bitcalls
            # P-001026: sent 22:0xZ, out after 04:40Z, the 6 h ended 04:12Z and the hub never
            # heard of the post): the night's hours are not counted in the 6
            from hq_api.domain import quiet_hours as QH

            start = when or first
            if not held and now > start + CHECK_FOR + QH.night_between(start, now):
                continue
            try:
                async with tx.conn.begin_nested():
                    company_id = await tx.scalar(
                        "SELECT id FROM core.companies WHERE code = :c",
                        c=str((args.get("session") or {}).get("company") or ""),
                    )
                    if company_id is None:
                        continue
                    route = await _route(tx, company_id)
                    server = await SV.load_server(
                        tx, route["server_name"], company=route["server_co"]
                    )
                    asked_job = await SV.create_job(
                        tx,
                        server=server,
                        kind="publish",
                        args={**args, "caption": "", "files": [], "meta": {**meta, "check": ext}},
                        actor_kind=SERVICE.kind,
                        actor_code=SERVICE.code,
                        work_ref=j["work_ref"],
                        summary=f"پیگیری انتشار {KIND_FA.get(str(args.get('kind')), 'پست')} "
                        f"در @{args.get('account')}",
                        timeout_s=CHECK_TIMEOUT_S,
                    )
                    await _follow(tx, asked_job["id"])
                    asked += 1
            except Exception:  # noqa: BLE001 - one publication never stops the others
                log.warning("publish follow-up failed", extra={"job": str(j["id"])})
    return asked

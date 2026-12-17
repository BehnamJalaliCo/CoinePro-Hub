"""⟨2026-12-05⟩ A site's OWN usage limit, read from what its page says (stdlib only: the profile
browser runs it on the page's text, its tests run it alone).

On 2026-12-04 ~23:00Z ChatGPT's account reached its own daily image limit. ChatGPT did not draw;
its answer SAID so, in its own words each time (eleven failure screenshots, 12-04 23:20Z .. 12-05
13:55Z):

    The image generator reached its usage limit. No illustration was created. The limit resets on
    December 5 at 14:07 UTC.
    I could not create the illustration because the image generation limit was reached. It resets on
    December 5 at about 14:08 UTC.
    I could not create the courtroom illustration because image generation reached its daily usage
    limit. The limit resets at approximately 14:08 UTC on December 5.
    The image generation limit blocked the jury-room illustration. The limit resets in about 46
    minutes.
    I could not create the illustration. The image generation limit has been reached and resets in
    about 7 hours and 33 minutes.

The recipe waited for a picture, timed out (`7:wait`) and the hub held ChatGPT a generic 6 h while
the calls queued before the hold went on failing one by one (the real reset was 14:08Z). ChatGPT's
own interface notice has its own wording too ("You've hit the Plus plan limit for image generation
requests. You can create more images when the limit resets in 22 hours and 47 minutes.", "You've
reached our limit of messages per hour. Please try again later.").

`hit(text)`: whether a page's answer says a usage limit is reached; `reset_at(text, now)`: when it
says the limit ends, or None. Only a short text is read (an answer, a notice), never a whole page.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta

# a limit notice is a sentence or three; a longer text is an answer about something else
MAX_CHARS = 1500
# a reset further than this is not believed (the caller's own hold applies)
MAX_AHEAD = timedelta(hours=48)

_APOS = "['\u2019]"  # (a typographic apostrophe too)
# a usage limit by its name (never "character limit", "size limit", "time limit")
_LIMIT = re.compile(
    r"\b(?:usage|daily|hourly|weekly|rate|generation|image|images|plan|request|requests|message|"
    r"messages|creation)\s+limits?\b"
    r"|\blimits?\s+(?:for|on|of)\s+"
    r"(?:image|images|picture|pictures|generat\w*|messages|requests|creat\w*)\b"
    rf"|\byou(?:{_APOS}ve|\s+have)\s+(?:hit|reached)\s+(?:your|the|our)\b[^.!?]{{0,60}}\blimit\b",
    re.I,
)
# ... said to be reached (or when it ends)
_STATE = re.compile(
    r"\b(?:reached|hit|exceeded|blocked|maxed|used\s+up|ran\s+out|run\s+out|resets?|resetting|"
    r"try\s+again|create\s+more)\b",
    re.I,
)
# Persian (the profile's interface language): «محدودیت/سقف … تصویر/استفاده/روزانه … رسید/بازنشانی …»
_FA_LIMIT = re.compile(r"(?:محدودیت|سقف|سهمیه)")
_FA_WHAT = re.compile(r"(?:تصویر|عکس|استفاده|روزانه)")
_FA_STATE = re.compile(r"(?:رسیده|رسید|پر\s*شده|تمام\s*شده|بازنشانی|دوباره\s*امتحان)")
_FA_CLOCK = re.compile(r"(?:تا|بعد\s*از|از)\s*(?:در\s*|ساعت\s*)?([01]?\d|2[0-3]):([0-5]\d)")
_FA_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

_MONTHS = {
    m: i
    for i, names in enumerate(
        (
            ("january", "jan"),
            ("february", "feb"),
            ("march", "mar"),
            ("april", "apr"),
            ("may",),
            ("june", "jun"),
            ("july", "jul"),
            ("august", "aug"),
            ("september", "sep", "sept"),
            ("october", "oct"),
            ("november", "nov"),
            ("december", "dec"),
        ),
        1,
    )
    for m in names
}
_MONTH = (
    r"(january|february|march|april|may|june|july|august|september|october|november|december"
    r"|jan|feb|mar|apr|jun|jul|aug|sept|sep|oct|nov|dec)\.?"
)
_DATE = re.compile(
    rf"\b{_MONTH}\s+(\d{{1,2}})(?:st|nd|rd|th)?\b|\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?{_MONTH}",
    re.I,
)
_ABOUT = r"(?:(?:about|approximately|approx\.?|around|roughly|~)\s*)?"
# a clock time after at/after/until/by: «14:07», «5:42 PM», «5 pm»; then UTC/GMT and an offset
_CLOCK = re.compile(
    rf"\b(?:at|after|until|till|by|from)\s+{_ABOUT}(\d{{1,2}})(?::(\d{{2}}))?\s*([ap])\.?\s?m\b\.?"
    r"(?:\s*\(?(utc|gmt)\s*([+-]\d{1,2}(?::?\d{2})?)?\)?)?"
    rf"|\b(?:at|after|until|till|by|from)\s+{_ABOUT}(\d{{1,2}}):(\d{{2}})"
    r"(?:\s*\(?(utc|gmt)\s*([+-]\d{1,2}(?::?\d{2})?)?\)?)?",
    re.I,
)
_HOURS = re.compile(
    rf"\bin\s+{_ABOUT}(\d{{1,2}}(?:\.\d)?|an?|one)\s*(?:hours?|hrs?|h)\b"
    r"(?:\s*(?:and|,)?\s*(\d{1,2})\s*(?:minutes?|mins?|m)\b)?",
    re.I,
)
_MINUTES = re.compile(rf"\bin\s+{_ABOUT}(\d{{1,4}})\s*(?:minutes?|mins?)\b", re.I)
_HALF_HOUR = re.compile(r"\bin\s+(?:about\s+)?half\s+an\s+hour\b", re.I)
_TOMORROW = re.compile(r"\btomorrow\b|فردا", re.I)
_TODAY = re.compile(r"\b(?:today|tonight)\b", re.I)


def hit(text: str | None) -> bool:
    """Whether a short text (an answer, a notice) says the site's usage limit is reached."""
    if not text:
        return False
    t = " ".join(str(text).split())
    if not t or len(t) > MAX_CHARS:
        return False
    if _LIMIT.search(t) and _STATE.search(t):
        return True
    return bool(_FA_LIMIT.search(t) and _FA_WHAT.search(t) and _FA_STATE.search(t))


_CHAT_LIMIT_NOTICE_EN = re.compile(
    rf"^you(?:{_APOS}ve|\s+have)\s+(?:hit|reached|exceeded)\s+[^.!?]{{0,85}}"
    r"\b(?:limit|quota|allowance)\b"
    r"|^(?:(?:your|the)\s+)?(?:daily\s+|hourly\s+|weekly\s+)?"
    r"(?:message|usage|rate|image\s+generation|image\s+creation)\s+(?:limit|quota)\s+"
    r"(?:(?:has been|is)\s+)?(?:reached|exceeded)\b",
    re.I,
)
_CHAT_LIMIT_NOTICE_FA = re.compile(
    r"^به\s+(?:محدودیت|سقف|سهمیه)[^.!؟\n]{1,95}\bرسیده\s*اید\b"
    r"|^(?:فعلا[ً]?\s+)?(?:سهمیه|محدودیت|سقف)(?:ٔ|‌)?\s+"
    r"[^.!؟\n]{0,80}(?:شما|تان)[^.!؟\n]{0,45}(?:تمام|پر)\s+شده",
)


def chat_text_limit_notice(text: str) -> bool:
    """Require a direct Chat limit notice at the start, not a limit discussed in a reply."""
    normalized = " ".join(text.replace("\u200c", " ").split())
    return len(normalized) <= MAX_CHARS and bool(
        _CHAT_LIMIT_NOTICE_EN.match(normalized) or _CHAT_LIMIT_NOTICE_FA.match(normalized)
    )



_PRO_MODEL = re.compile(
    r"\b(?:gpt[-\s]*6\s+pro|6\s+pro|pro\s+(?:reasoning\s+)?model)\b"
    r"|مدل\s*(?:GPT[-\s]*6\s*)?(?:پرو|Pro)|(?:GPT[-\s]*)?6\s*(?:پرو|Pro)",
    re.I,
)
_IMAGE_LIMIT = re.compile(
    r"\b(?:image\s+(?:generation|creation)(?:\s+requests?)?|images?)\s+(?:(?:daily|weekly|usage)\s+)?(?:limits?|quota|allowance)\b"
    r"|\b(?:limits?|quota|allowance)\s+(?:for|on|of)\s+(?:image\b|images\b|creat(?:e|ing)\s+images\b)"
    r"|(?:محدودیت|سهمیه|سقف)[^.!؟،]{0,48}(?:(?:ساخت|تولید)\s+(?:عکس|تصویر)|(?:عکس|تصویر)(?:ها)?(?:یی)?\b)",
    re.I,
)


def pro_message_limit(text: str | None) -> bool:
    """A limit on the Pro chat model, separate from the image tool's quota."""
    if not text:
        return False
    normalized = " ".join(text.translate(_FA_DIGITS).replace("\u200c", " ").split())
    if not normalized or len(normalized) > MAX_CHARS:
        return False
    # Model names may occur in the UI explanation of a genuinely exhausted image tool.
    if _IMAGE_LIMIT.search(normalized) or not _PRO_MODEL.search(normalized):
        return False
    if hit(normalized):
        return True
    if re.search(r"\b(?:limit|allowance|quota)\b", normalized, re.I) and _STATE.search(normalized):
        return True
    return bool(_FA_LIMIT.search(normalized) and _FA_STATE.search(normalized))


def _offset(sign_hm: str | None) -> timedelta:
    if not sign_hm:
        return timedelta(0)
    m = re.fullmatch(r"([+-])(\d{1,2}):?(\d{2})?", sign_hm)
    if not m:
        return timedelta(0)
    d = timedelta(hours=int(m.group(2)), minutes=int(m.group(3) or 0))
    return d if m.group(1) == "+" else -d


def _date_of(t: str, now: datetime) -> tuple[int, int] | None:
    m = _DATE.search(t)
    if not m:
        return None
    month = _MONTHS.get((m.group(1) or m.group(4) or "").lower().rstrip("."))
    day = int(m.group(2) or m.group(3) or 0)
    if not month or not 1 <= day <= 31:
        return None
    return month, day


def _clock(t: str, now: datetime) -> datetime | None:
    m = _CLOCK.search(t)
    if not m:
        return None
    if m.group(1) is not None:  # with am/pm
        h, mi = int(m.group(1)), int(m.group(2) or 0)
        if not 1 <= h <= 12:
            return None
        h = h % 12 + (12 if m.group(3).lower() == "p" else 0)
        offset = _offset(m.group(5))
    else:
        h, mi = int(m.group(6)), int(m.group(7))
        offset = _offset(m.group(9))
    if h > 23 or mi > 59:
        return None
    # a time without a zone is the profile browser's own (its container runs on UTC)
    base = now.astimezone(UTC)
    date = _date_of(t, now)
    if date is not None:
        try:
            at = datetime(base.year, date[0], date[1], h, mi, tzinfo=UTC)
        except ValueError:
            return None
        if at < base - timedelta(days=180):  # «January 2» said on December 31
            at = at.replace(year=base.year + 1)
        return at - offset
    at = base.replace(hour=h, minute=mi, second=0, microsecond=0) - offset
    if _TOMORROW.search(t) or at < base - timedelta(minutes=5):
        at += timedelta(days=1)
    return at


def reset_at(text: str | None, now: datetime | None = None) -> datetime | None:
    """When the text says the limit ends (UTC), or None: a clock time first (with its date or
    «tomorrow»), then «in N hours (and M minutes)» / «in N minutes», then «tomorrow» alone (the next
    midnight UTC). A time already past or more than MAX_AHEAD away is not believed."""
    if not text:
        return None
    t = " ".join(str(text).split())[:MAX_CHARS]
    now = (now or datetime.now(UTC)).astimezone(UTC)
    at = _clock(t, now)
    if at is None:
        m = _HOURS.search(t)
        if m:
            n = m.group(1).lower()
            hours = 1.0 if n in ("a", "an", "one") else float(n)
            at = now + timedelta(hours=hours, minutes=int(m.group(2) or 0))
    if at is None:
        m = _MINUTES.search(t)
        if m:
            at = now + timedelta(minutes=int(m.group(1)))
    if at is None and _HALF_HOUR.search(t):
        at = now + timedelta(minutes=30)
    if at is None and _FA_LIMIT.search(t):
        # ⟨2026-12-07⟩ the Persian page: «… یا تا در 16:37 برای سهمیهٔ بیشتر صبر کنید» / «بعد از 16:37»,
        # a clock time in the browser's zone (UTC on the hub), the next one ahead
        m = _FA_CLOCK.search(t.translate(_FA_DIGITS))
        if m:
            at = now.replace(hour=int(m.group(1)), minute=int(m.group(2)), second=0, microsecond=0)
            if at <= now:
                at += timedelta(days=1)
    if at is None and _TOMORROW.search(t) and not _TODAY.search(t):
        at = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    if at is None or at <= now or at - now > MAX_AHEAD:
        return None
    return at

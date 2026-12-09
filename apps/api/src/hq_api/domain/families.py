"""⟨2026-12-09⟩ THE SAME-FAMILY GATE (the growth scout's 12-09 11:30Z brief #2).

The scout's packs show a reel dying when its page ran the same KIND of subject the day before, even
when the topic itself was new: bjtech's BentoPDF (11 % share rate) died at 196 views a day after PPT
Master (both PDF / documents chores); bitmart's Ponzi died at 168 the day after Enron (both fraud
stories); fxbyfx ran two drawdown-maths reels on 12-09 and the second got 121; zarib100x ran
stablecoins at 12:05 and dot.coin.me ran Tether 50 minutes later (and stablecoins two days before).

So every reel of a flow carries a FAMILY (its subject's family: «fraud-story», «docs-chore»,
«stablecoins» … — never its lane or format) and the coins / concepts it is ABOUT, as two lines of
its `topic.txt` after the topic:

    family: fraud-story
    about: enron, accounting-fraud

- one page never has two reels of one family within FAMILY_HOURS of each other (before or after);
- dot.coin.me and zarib100x (SISTERS) never run the same coin or concept within SISTER_HOURS.

Every reel order lists the page's (and its sister's) recent reels with their families, so the
session picks a free family first; the hub's last gate (flows._publish) holds a reel that still
clashes and wakes its session to make another topic, FAMILY_WAKES times; after that it goes out
all the same (the owner: volume never goes down). The old bjtech «PDF saturation» check is one case
of this rule (docs-chore within 48 h). theprochart is outside it (its video making is the owner's,
locked); a breaking-news reel and an exchange campaign (the owner's rota) are never held by it.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from hq_api.db import Tx

FAMILY_HOURS = 48
SISTER_HOURS = 72
FAMILY_WAKES = 2
SISTERS: dict[str, tuple[str, ...]] = {
    "dot.coin.me": ("zarib100x",),
    "zarib100x": ("dot.coin.me",),
}
EXEMPT_ACCOUNTS = frozenset({"theprochart"})  # the owner's locked video making: never touched
FREE_FAMILIES = frozenset({"exchange-campaign"})  # the owner's campaign rota decides those days
# the hub-wide list (a session may coin a short new slug only when none fits); the subject, not the lane
FAMILIES = (
    # crypto and money lessons, news by subject, coins by sector
    "bitcoin", "stablecoins", "exchange-custody", "wallet-keys", "networks-transfers",
    "coin-token-basics", "layer1-layer2", "defi", "memecoins", "ai-crypto", "exchange-tokens",
    "market-cycle", "etf-institutions", "regulation-tax", "hacks-security", "exchange-campaign",
    # trading (fxbyfx, zarib): the formula's subject
    "trading-basics", "drawdown-maths", "position-sizing", "risk-reward", "trading-costs",
    "indicators", "chart-structure", "trading-psychology", "macro-rates",
    # stories (bitmart, fxbyfx «case»)
    "fraud-story", "lost-crypto-story", "crash-story", "central-bank-shock", "rogue-trader",
    "leverage-blowup", "wealth-story", "business-story", "money-fact", "money-history",
    # tech (bjtech): the chore or the subject
    "docs-chore", "writing-chore", "research-chore", "code-tool", "ai-agent", "ai-chat-model",
    "voice-audio", "design-image", "privacy-security", "devices",
)  # fmt: skip
ALIASES = {
    "tether": "usdt", "bitcoin-btc": "btc", "ethereum": "eth", "solana": "sol", "ripple": "xrp",
    "stablecoin": "stablecoins", "pdf": "docs-chore", "pdf-chore": "docs-chore",
    "slides-chore": "docs-chore", "fraud": "fraud-story", "scam-story": "fraud-story",
}  # fmt: skip
FAMILY_LINE = re.compile(r"^\s*(?:family|خانواده)\s*[:：]\s*(.+?)\s*$", re.I)
ABOUT_LINE = re.compile(r"^\s*(?:about|درباره)\s*[:：]\s*(.+?)\s*$", re.I)
FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
TEHRAN = ZoneInfo("Asia/Tehran")

ROWS_SQL = """SELECT p.account, coalesce(nullif(p.topic_fa, ''), p.title_fa, '') AS t,
       coalesce(nullif(p.source ->> 'family', ''), w.run_meta -> 'flow' ->> 'family', '') AS family,
       coalesce(p.source -> 'about', w.run_meta -> 'flow' -> 'about', '[]'::jsonb) AS about,
       coalesce(p.published_at, p.scheduled_at, p.created_at) AS at,
       coalesce(p.source ->> 'work', '') AS work
  FROM media.publications p
  LEFT JOIN work.work w ON w.ref = p.source ->> 'work'
 WHERE p.account = ANY(:a) AND p.kind = 'reel' AND p.state NOT IN ('cancelled', 'failed')
   AND NOT p.source ? 'trial_of' AND coalesce(p.source ->> 'work', '') <> :w
   AND coalesce(p.published_at, p.scheduled_at, p.created_at) BETWEEN :lo AND :hi
 ORDER BY 5 DESC LIMIT 200"""

RULE_FA = (
    "قاعده‌ی خانواده (ستاد، پیشنهاد دیده‌بان رشد ۱۸ آذر): هر ریلز یک «خانواده»ی موضوعی دارد — خانواده‌ی "
    "موضوعش، نه نوع روز یا قالب (معرفی کوین، خبر، فرمول، «سؤال شما» و «کیس» هم خانواده‌ی موضوعشان را "
    "میگیرند). در out/topic.txt بعد از خط اول دو خط بنویس (این بر «یک خط»ِ کیت مقدم است):\n"
    "family: <یکی از این‌ها> — {families}\n"
    "about: <کوین‌ها با تیکر لاتین کوچک و مفهوم اصلی، با ویرگول؛ مثلاً usdt, stablecoins>\n"
    "اگر واقعاً هیچ خانواده‌ای نخورد، یک slug کوتاه انگلیسی تازه. یک خانواده در یک پیج تا ۴۸ ساعت (پیش یا "
    "پس از ساعت انتشار همین ریلز) دوباره نمی‌آید؛ اگر نوع امروزِ کیت به خانواده‌ی بسته‌ای میخورد، قالب همان "
    "نوع را نگه دار و موضوعی از خانواده‌ی آزاد بردار (یا نوع بعدی چرخه‌ی کیت). ستاد پیش از انتشار چک "
    "میکند و ریلزِ هم‌خانواده را برای ساخت دوباره برمیگرداند.\n"
    "ریلزهای این پیج در ۴۸ ساعت دور از این انتشار (خانواده): {own}."
)
SISTER_FA = (
    "\nپیج خواهر @{sister}: همان کوین یا همان مفهوم تا ۷۲ ساعت روی هر دو پیج نمی‌آید. ریلزهای @{sister} "
    "در ۷۲ ساعت دور از این انتشار: {theirs} — کوین‌ها و مفهوم‌های این‌ها امروز اینجا نه."
)
HOLD_FA = (
    "این ریلز («{topic}») منتشر نشد: خانواده‌اش «{family}» است و @{account} در ۴۸ ساعت دور از ساعت "
    "انتشارش ریلز هم‌خانواده دارد («{seen}»، {at}). قاعده‌ی خانواده‌ی ستاد: یک خانواده در یک پیج تا ۴۸ "
    "ساعت تکرار نمیشود. موضوعی از خانواده‌ی دیگر بردار (ثبت موضوع) و ریلز، کپشن، کاور و topic.txt "
    "(با خط family و about تازه) را دوباره بساز و تحویل بده."
)
SISTER_HOLD_FA = (
    "این ریلز («{topic}») منتشر نشد: «{what}» در ۷۲ ساعت دور از ساعت انتشارش روی پیج خواهر "
    "@{account} هم هست («{seen}»، {at}). قاعده‌ی ستاد: همان کوین یا مفهوم تا ۷۲ ساعت روی هر دو پیج "
    "نمی‌آید. موضوع دیگری بردار (ثبت موضوع) و ریلز، کپشن، کاور و topic.txt را دوباره بساز و تحویل بده."
)
MISSING_FA = (
    "topic.txt این ریلز خط «family: …» نداشت (قاعده‌ی خانواده در فرمان)، پس دروازه‌ی خانواده آن را "
    "نسنجید و ریلز رفت. از ریلز بعد، دو خط «family: …» و «about: …» را بعد از خط اول topic.txt بنویس."
)
PASSED_FA = (
    "قاعده‌ی خانواده بعد از {n} بار ساخت دوباره هنوز برخورد داشت ({why})؛ ریلز با همین موضوع رفت، چون "
    "حجم انتشار هرگز کم نمیشود (دستور مالک)."
)


def gated(account: str, meta: dict[str, Any] | None = None) -> bool:
    """A reel of a page under the rule (theprochart's and a stories/video/article/Telegram day: no)."""
    if not account or account in EXEMPT_ACCOUNTS:
        return False
    return not (meta or {}).get("kind")  # (a reel day's meta has no `kind`; OFF_IG_KINDS do)


def slug(text: Any) -> str:
    t = str(text or "").strip().casefold().replace("_", "-").replace("‌", "-")
    t = re.sub(r"\s+", "-", t)
    t = "".join(ch for ch in t if ch.isalnum() or ch == "-").strip("-")
    t = re.sub(r"-{2,}", "-", t)[:40]
    return ALIASES.get(t, t)


def of_topic(lines: list[str]) -> tuple[str, list[str]]:
    """`topic.txt`'s family and about lines (after the topic itself): (family, [about …])."""
    fam, about = "", []
    for ln in lines[1:]:
        if (m := FAMILY_LINE.match(ln)) and not fam:
            fam = slug(m.group(1))
        elif m := ABOUT_LINE.match(ln):
            about += [s for s in (slug(x) for x in re.split(r"[,،;؛]+", m.group(1))) if s]
    return fam, list(dict.fromkeys(about))[:8]


def _about(v: Any) -> list[str]:
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except ValueError:
            return []
    return [slug(x) for x in v if slug(x)] if isinstance(v, list) else []


def _at_fa(at: datetime) -> str:
    return f"{at.astimezone(TEHRAN):%m-%d %H:%M}".translate(FA_DIGITS)


async def rows_near(tx: Tx, account: str, at: datetime, work_ref: str = "") -> list[dict[str, Any]]:
    """The page's and its sister's reels within SISTER_HOURS of `at` (this work's own left out)."""
    span = timedelta(hours=max(FAMILY_HOURS, SISTER_HOURS))
    rows = await tx.all(
        ROWS_SQL, a=[account, *SISTERS.get(account, ())], w=work_ref, lo=at - span, hi=at + span
    )
    out = []
    for r in rows:
        d = dict(r)
        d["family"] = slug(d.get("family"))
        d["about"] = _about(d.get("about"))
        out.append(d)
    return out


async def brief(tx: Tx, account: str, at: datetime) -> str:
    """The order's block: the rule, the list, the page's reels of the last/next 48 h with their
    families and (dot.coin.me / zarib100x) the sister's of 72 h. «» for a page outside the rule."""
    if not gated(account):
        return ""
    rows = await rows_near(tx, account, at)
    own = [
        f"«{' '.join(str(r['t']).split())[:70]}» ({r['family'] or 'بی‌برچسب'}، {_at_fa(r['at'])})"
        for r in rows
        if r["account"] == account and abs(r["at"] - at) < timedelta(hours=FAMILY_HOURS)
    ]
    text = "\n" + RULE_FA.format(families="، ".join(FAMILIES), own="؛ ".join(own) or "هیچ")
    for sister in SISTERS.get(account, ()):
        theirs = [
            f"«{' '.join(str(r['t']).split())[:70]}»"
            + (f" ({'، '.join([r['family'], *r['about']] if r['family'] else r['about'])})"
               if r["family"] or r["about"] else "")
            for r in rows
            if r["account"] == sister and abs(r["at"] - at) < timedelta(hours=SISTER_HOURS)
        ]  # fmt: skip
        text += SISTER_FA.format(sister=sister, theirs="؛ ".join(theirs) or "هیچ")
    return text


async def clash(
    tx: Tx, account: str, work_ref: str, at: datetime, family: str, about: list[str]
) -> dict[str, Any] | None:
    """The page's reel of the same family within FAMILY_HOURS of `at` (`why` family), else the
    sister page's reel on one of the same coins / concepts within SISTER_HOURS (`why` sister)."""
    mine = {x for x in [family, *about] if x and x not in FREE_FAMILIES}
    if not mine:
        return None
    for r in await rows_near(tx, account, at, work_ref):
        gap = abs(r["at"] - at)
        if r["account"] == account:
            if (
                family
                and family not in FREE_FAMILIES
                and r["family"] == family
                and gap < timedelta(hours=FAMILY_HOURS)
            ):
                return {**r, "why": "family", "what": family}
        elif gap < timedelta(hours=SISTER_HOURS):
            theirs = {x for x in [r["family"], *r["about"]] if x and x not in FREE_FAMILIES}
            if same := sorted(mine & theirs):
                return {**r, "why": "sister", "what": "، ".join(same)}
    return None


def hold_text(topic: str, seen: dict[str, Any]) -> str:
    at = seen.get("at")
    when = _at_fa(at) if isinstance(at, datetime) else "—"
    fmt = HOLD_FA if seen.get("why") == "family" else SISTER_HOLD_FA
    return fmt.format(
        topic=topic[:120], family=seen.get("what", ""), what=seen.get("what", ""),
        account=seen.get("account", ""), seen=" ".join(str(seen.get("t") or "").split())[:90], at=when,
    )  # fmt: skip


def now() -> datetime:
    return datetime.now(UTC)

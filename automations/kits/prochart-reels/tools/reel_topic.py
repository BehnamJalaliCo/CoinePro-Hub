"""Spot known near repeats in the same page's recent reel titles before topic.claim.
The HQ ledger stays authoritative. This tool is local only and never reserves or posts.
"""
import argparse
import re
import unicodedata
from pathlib import Path

PAGES = {"bitmart":"bitmart", "fx":"fxbyfx", "dotcoin":"dot.coin.me"}
SAME = .8
CONTAINED_MIN = 3

_MAP = str.maketrans(
    {
        "ي": "ی", "ى": "ی", "ئ": "ی", "ك": "ک", "ة": "ه", "ۀ": "ه", "ؤ": "و",
        "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
        # the half-space and the joiners, the direction marks, the stretch (tatweel)
        "\u200c": "", "\u200d": "", "\u200e": "", "\u200f": "", "\u0640": "",
        **{chr(0x06F0 + i): str(i) for i in range(10)},
        **{chr(0x0660 + i): str(i) for i in range(10)},
    }
)  # fmt: skip
# the short vowels and the Quran's marks
_MARKS = re.compile("[\u064b-\u065f\u0670\u06d6-\u06ed]")
_WORD = re.compile(r"[^\W_]+", re.UNICODE)
# the «ی» / «ای» that ties a word to the next after a half-space («مقایسه‌ی پروچارت»)
_EZAFE = re.compile("\u200c(?:ای|ی|ي)(?![^\\W_])")
# ⟨2026-12-06⟩ lane labels before a topic, as label_key has them
LANE_LABELS = frozenset({"bjtech", "خبرفوری", "خبرداغ", "فوری", "breaking", "news"})
# ⟨2026-12-06⟩ a caption's leading marks and lane labels («🔴 فوری:», «خبر داغ:», «bjtech:»)
_LEAD = re.compile(r"^(?:[\W_]*(?:خبر\s*فوری|خبر\s*داغ|فوری|bjtech|breaking)\s*[:：-])*[\W_]*")
# words that carry no topic: «آموزش اندیکاتور RSI» and «معرفی اندیکاتور RSI» are one reel
FILLER = frozenset(
    {
        "و", "در", "به", "از", "که", "را", "با", "برای", "تا", "بر", "یا", "هم", "این", "ان",
        "یک", "ی", "ای", "است", "هست", "شد", "شود", "میشود", "چیست", "چیه", "چطور", "چگونه",
        "چرا", "کدام", "هر", "ما", "شما", "من", "تو", "او", "ها", "های", "اموزش", "معرفی",
        "ویدیو", "ویدیوی", "ریلز", "درباره", "مورد", "نگاهی", "the", "a", "an", "of", "to",
        "in", "on", "for", "and", "or", "with", "is", "are", "how", "what", "why", "this",
        "that", "video", "reel",
        # ⟨2026-12-06⟩ a lane's own label says nothing of the topic: @behnamjalali.tech said «Muse Charm»
        # on 12-03 as «خبر فوری: …» (bjtech_breaking) and on 12-05 as «bjtech: خبر داغ: …» (bjtech_reels_2)
        "خبر", "فوری", "داغ", "bjtech", "breaking", "news",
    }
)  # fmt: skip


def words(text: str, brand: frozenset[str] = frozenset()) -> list[str]:
    """The words of a title as code compares them, in their own order: letters unified (Arabic
    and Persian forms, digits), marks, half-spaces and punctuation gone, a plural's «ها»/«های»
    cut, filler words dropped (kept when nothing else is left). `brand`: the company's own name
    (brand_of), which is in every title of its and says nothing of the topic."""
    s = _EZAFE.sub(" ", unicodedata.normalize("NFKC", text or "")).translate(_MAP)
    s = _MARKS.sub("", s).lower()
    raw = _WORD.findall(s)
    out: list[str] = []
    for w in raw:
        if len(w) >= 6 and w.endswith("های"):
            w = w[:-3]
        elif len(w) >= 6 and w.endswith("ها"):
            w = w[:-2]
        out.append(w)
    kept = [w for w in out if w not in FILLER and w not in brand]
    return (kept or [w for w in out if w not in brand] or out)[:60]


def same(a: list[str], b: list[str]) -> bool:
    """Two titles are one topic: the same words in any order, the same letters once the spaces
    are out («پرو چارت» and «پروچارت»), or at least SAME of their words in common."""
    sa, sb = set(a), set(b)
    if not sa or not sb:
        return False
    if sa == sb or "".join(a) == "".join(b):
        return True
    # ⟨2026-12-06⟩ one title inside a longer one («متا دستگاه Muse Charm» in «Muse Charm، دستگاه جیبی
    # متا برای دستیار»): every word of the shorter one (three at least) is the same topic
    if min(len(sa), len(sb)) >= CONTAINED_MIN and (sa <= sb or sb <= sa):
        return True
    return len(sa & sb) / len(sa | sb) >= SAME


_MONTHS = frozenset("فروردین اردیبهشت خرداد تیر مرداد شهریور مهر ابان اذر دی بهمن اسفند".split())


def reel_angle(account: str, tokens: list[str]) -> frozenset[str]:
    """Keep the subject and angle together. An empty set never identifies a topic."""
    # The kits sometimes append the theme or a comment keyword to a title.
    core: list[str] = []
    for word in tokens:
        if word == "style" or word.startswith("هدیه"):
            break
        core.append(word)
    if account == "dot.coin.me":
        if len(core) >= 2 and core[-1] in _MONTHS and core[-2].isdecimal():
            core = core[:-2]
        # A change in the reported day or wording does not make a new pool loss.
        subject = set(core) - {"داتکوین", "سود"}
        damage = {"زیان", "اسیب", "خسارت", "هک", "سرقت", "حمله"}
        if "استخر" in subject and subject & damage:
            subject -= damage | {"استخر"}
            if subject:
                return frozenset({"pool-loss", *subject})
    elif account == "fxbyfx":
        # «کلی» by itself often means "general". Require a sizing or half-stake angle.
        subject = set(core) - {"fxbyfx", "فرمول", "معیار"}
        if subject & {"کلی", "kelly"} and (
            subject & {"نصف", "نصفش", "نیم", "half"} or {"اندازه", "موقعیت"} <= subject
        ):
            extra = subject - {"کلی", "kelly", "نصف", "نصفش", "نیم", "half", "اندازه", "موقعیت"}
            return frozenset({"kelly-size", *extra})
    elif account == "bitmart":
        # A person's name or a shared series label alone says little. Require the
        # named subject and the same concrete details, even if their order changed.
        subject = set(core) - {
            "گنج", "گمشده", "کریپتو", "پرونده", "راز", "ثروت", "فکت", "عجیب", "پول",
            "کلاهبرداری", "سقوط", "bitmart", "بیتمارت",
        }
        if len(subject) >= 4:
            return frozenset(subject)
    return frozenset()


def same_angle(account: str, a: frozenset[str], b: frozenset[str]) -> bool:
    if not a or not b:
        return False
    if account == "bitmart":
        overlap = len(a & b)
        return overlap >= 4 and 3 * overlap >= 2 * max(len(a), len(b))
    return a == b



def clean(title):
    # Titles may carry the gift word and a design suffix. Do not compare that metadata.
    core = title.split("·")[0]
    tokens = words(core)
    aliases = {"hylo": "هایلو", "kelly": "کلی"}
    return [aliases.get(t, t) for t in tokens]


def repeats(account, left, right):
    a, b = clean(left), clean(right)
    return same(a,b) or same_angle(account, reel_angle(account,a), reel_angle(account,b))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=PAGES)
    parser.add_argument("candidate")
    parser.add_argument("history", type=Path)
    args = parser.parse_args()
    if not clean(args.candidate):
        parser.error("Provide the complete title with its subject")
    recent = args.history.read_text(encoding="utf-8").splitlines()
    checked = 0
    for i, line in enumerate(recent, 1):
        if line.strip():
            checked += 1
            if repeats(PAGES[args.profile], args.candidate, line):
                raise SystemExit(f"Likely repeat of line {i}. Compare the incident, evidence and conclusion before claiming.")
    print(f"Compared {checked} titles. Review context and use topic.claim. This is not a reservation.")


if __name__ == "__main__":
    main()

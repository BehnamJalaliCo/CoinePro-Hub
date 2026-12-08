"""EP01 reel 1 — every voice line of storyboards/ep01-reel01.md (v2), one model (gemini-3.8-flash-tts).
Two-person scenes = ONE multi-speaker call (<= 2 speakers, each turn its own part + a short `style` holding the pace
and the contrast with the partner; SOUND_BIBLE §5.2). Zero's inner voice (V.O.) = one line per call in the full
director form through hq-egress (style empty). `line(s)` = the bare words the ASR must hear.
Voices (voices/CASTING.md): ZERO Algieba · ELLIS Orus · BORIS Rasalgethi · EVA Kore · RYAN Sadachbia · MAX Fenrir.
Usage: python3 items_ep01r01.py > items.json"""
import json
import re
import sys

KIND = "a Persian-dubbed animated TV crime drama"
NAT = "A real film actor, never a narrator: natural breaths, pace changes, small hesitations at the dots"
ZERO_WHO = "ZERO, 41, fired fraud analyst, low controlled baritone, calm teacher's cadence, dry"


def bare(t):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"\|[^|]*\|", " ", t))).strip()


def single(scene, style, line):
    return (f"# AUDIO PROFILE\n{ZERO_WHO}, his inner voice in {KIND}.\n## THE SCENE\n{scene}\n### DIRECTOR'S NOTES\n"
            f"Style: {style}. {NAT}. Say ONLY the transcript's words; never read these notes.\n#### TRANSCRIPT\n{line}")


def multi(name, speakers, turns, shots):
    return {"name": name, "speakers": speakers, "shots": shots, "lines": [bare(t) for _, t, _ in turns],
            "who": [s for s, _, _ in turns], "turns": [[s, t, st] for s, t, st in turns]}


items = [
    # A · INTERVIEW ROOM (shots 01-05): Ellis + Zero
    multi("A", {"Ellis": "Orus", "Zero": "Algieba"}, [
        ("Ellis", "<exhales> چهل و هفت میلیون دلار پول کثیف. <short pause> …و یه تلفن که هیچ‌کس شماره‌شو نداره.",
         "police interview room at night; a big folksy cop at a natural conversational pace, low, savouring every word, then quietly teasing"),
        ("Zero", "<breath> جواب نده، الیس… <short pause> بعضی صداها رو… دیگه نمی‌شه نشنید.",
         "cuffed; very quiet, low and still, cold menace without anger, much softer than the cop, almost gentle at the end"),
        ("Ellis", "زنت اون پشته، زیرو.", "comes right back, soft, almost kind, which makes it cruel"),
    ], ["01", "02", "03", "04", "05"]),
    # B1 · BANK 9 a.m. (shots 09-11): Boris + Zero
    multi("B1", {"Boris": "Rasalgethi", "Zero": "Algieba"}, [
        ("Boris", "صبح بخیر، زیرو. صفر خطا، صفر ترفیع. <chuckle>",
         "bank office morning; the boss, loud, mocking, bored superiority, a little laugh at the end"),
        ("Zero", "<breath> چهل و هفت واریز. همه یه کم زیرِ ده هزار… <short pause> پول هیچ‌وقت انقدر مؤدب نیست.",
         "stays QUIET and low, much softer than the boss, never matches his volume; a patient teacher, calm, precise; dry amusement at the end"),
    ], ["09", "10", "11"]),
    # B2 · BANK (shots 14-19): Boris + Zero
    multi("B2", {"Boris": "Rasalgethi", "Zero": "Algieba"}, [
        ("Boris", "گری بزرگ‌ترین مشتریِ این بانکه. <short pause> تو هیچی ندیدی.",
         "the boss leans in, suddenly quiet and slow, a warning dressed as advice; then flat, final, almost bored"),
        ("Zero", "دیدم.", "very quiet, flat, certain; a man deciding not to lie; one word"),
        ("Boris", "پس از فردا نیا.", "clipped, cold, final; answers at once"),
        ("Zero", "بوریس… <short pause> نوزده سال. <breath> من خانواده دارم.",
         "cornered, tight and low, pride fighting a plea, a slight crack on the last word, never shouting"),
        ("Boris", "همه دارن.", "tossed off over his shoulder as he walks away, careless, quick"),
    ], ["14", "15", "16", "17", "18", "19"]),
    # C1 · KITCHEN (shots 21-22): Eva + Zero
    multi("C1", {"Eva": "Kore", "Zero": "Algieba"}, [
        ("Eva", "قسط خونه سه روز دیگه‌ست. <short pause> می‌رسیم؟",
         "home kitchen at dusk; a tired wife at a natural pace, calm, clipped, practical; the question softer, she wants a yes"),
        ("Zero", "<short pause> می‌رسیم.", "warm, too easy, a reassuring lie from her husband; quiet"),
    ], ["21", "22"]),
    # C2 · KITCHEN DOORWAY (shot 23): Zero + Ryan (Ryan's turn is the one used; Zero's turn = a spare take of 22)
    multi("C2", {"Zero": "Algieba", "Ryan": "Sadachbia"}, [
        ("Zero", "می‌رسیم.", "home at night; a father, warm, too easy, a reassuring lie; quiet"),
        ("Ryan", "<breath> بابا… تو قهرمان منی.",
         "his 16-year-old son hugs him, simple and sincere, a little muffled into his father's shoulder, voice cracks slightly on the first word"),
    ], ["22", "23"]),
    # D · LAUNDROMAT (shots 26-28): Max + Zero
    multi("D", {"Max": "Fenrir", "Zero": "Algieba"}, [
        ("Max", "تو دیگه کی هستی؟", "24-hour laundromat at night; a jumpy young street guy, fast, defensive, fear under the attitude"),
        ("Zero", "<breath> حسابتو اجاره دادی؟ <short pause> یه سلول هم اجاره کردی.",
         "low and slow, every word placed, far quieter than the boy; not a threat, a fact, and kind about it"),
        ("Max", "من فقط سیصد دلار گرفتم!", "panicked, voice cracking upward, fast, disbelief; answers at once"),
    ], ["26", "27", "28"]),
]
VO = [
    ("06", "آگوا لیمپیا. یعنی «آب تمیز»… <short pause> وسط صحرا.", "His inner voice over a dawn view of his desert city.",
     "inner voice close to the mic, dry humour, a beat of silence before the last words"),
    ("07", "نوزده سال، کارم پیدا کردنِ پولِ کثیف بود.", "His inner voice; he sits alone in an empty bank office at dawn.",
     "inner voice: quiet pride, matter-of-fact, the teacher's even pace"),
    ("08", "<breath> یه روز صبح… <short pause> پیداش کردم.", "His inner voice; he spots a pattern on his screen.",
     "inner voice: slower, a held breath, the last word soft and certain"),
    ("12", "گری.", "His inner voice; his finger rests on a powerful man's photo.", "inner voice: one word, low, quiet, final"),
    ("13", "پای میزِ یکشنبه. <short pause> محبوب‌ترین مردِ شهر.", "His inner voice over a warm bakery-cafe at dawn.",
     "inner voice: dry, with a trace of respect and a trace of fear"),
    ("20", "یه کارتن. <short pause> به ایوا هیچی نگفتم.", "His inner voice; fired, he carries a box across a parking lot.",
     "inner voice: flat, hollow; the second sentence lower, ashamed"),
    ("24", "بوریس فایلو پاک کرد. <short pause> من کپی داشتم.", "His inner voice; alone in his garage at night.",
     "inner voice: quiet; a cold small satisfaction on the second sentence"),
    ("25", "یکی از حساب‌ها مال یه بچه بود… <short pause> مکس.", "His inner voice; he recognises a face on his laptop.",
     "inner voice: softer, almost sorry; the name after a beat"),
    ("29", "یه پلیس… یا یه پادشاه. <short pause> به کی زنگ بزنم؟", "His inner voice; alone in his car at midnight, phone in hand.",
     "inner voice: low, intimate, the question asked of the listener; almost a whisper at the end"),
]
for k, t, scene, style in VO:
    items.append({"name": f"V{k}", "voice": "Algieba", "who": "ZERO", "shots": [k], "line": bare(t),
                  "text": single(scene, style, t)})
for it in items:
    n = len(it.get("text", "")) or sum(len(x[1]) + len(x[2]) for x in it["turns"])
    print(it["name"], n, file=sys.stderr)
    assert n <= 620 or "turns" in it, it["name"]  # egress direct: no 470-char split (that is speech.make)
json.dump(items, sys.stdout, ensure_ascii=False, indent=1)

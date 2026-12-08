"""Reel 1 / Short 1 — every voice line of the APPROVED script (storyboards/ep01-reel01-script.md, 26 beats), one model
(gemini-3.8-flash-tts). Dialogue scenes = ONE multi-speaker call each (<= 2 speakers; each turn its own part + a short
`style` holding the pace and the contrast with the partner; SOUND_BIBLE §5.2): BANK (Boris+Zero, beats 3-13), LOT
(Gray+Zero, 15-18), KITCHEN-A (Eva+Zero, 19-20), KITCHEN-B (Ellis+Zero, 21-23). Zero's inner voice = one line per call
in the full director form through hq-egress (style empty): beats 1, 2, 14, 24, 25, 26.
The 3 marked pauses (⏸ before «دیدم», before «…چی شده؟», inside beat 26) are placed by the EDIT, never asked of the
model; every style asks for an immediate, continuous reply. `lines` = the bare words the ASR must hear.
Voices (voices/CASTING.md): ZERO Algieba · BORIS Rasalgethi · GRAY Sadaltager · EVA Kore · ELLIS Orus.
Usage: python3 items_reel1.py > items.json"""
import json
import re

KIND = "a Persian-dubbed crime drama"
ZERO_WHO = "ZERO, 41, low calm baritone, dry"
NAT = "Intimate, close mic, a real actor; brief breath at dots"


def bare(t):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)).strip()


def vo(name, beat, scene, style, line):
    text = (f"# AUDIO PROFILE\n{ZERO_WHO}, his inner voice in {KIND}.\n## THE SCENE\n{scene}\n### DIRECTOR'S NOTES\n"
            f"Style: {style}. {NAT}. Say ONLY the transcript's words; never read these notes.\n#### TRANSCRIPT\n{line}")
    assert len(text) <= 470, (name, len(text))
    return {"name": name, "voice": "Algieba", "who": "ZERO_VO", "beats": [beat], "line": bare(line), "text": text}


def multi(name, speakers, turns):
    return {"name": name, "speakers": speakers, "beats": [b for _, b, _, _ in turns],
            "who": [s for s, _, _, _ in turns], "lines": [bare(t) for _, _, t, _ in turns],
            "turns": [[s, t, st] for s, _, t, st in turns]}


Z_QUIET = "stays quiet and low, much softer than him, never matches his volume"
items = [
    vo("V01", 1, "Dawn, alone at his bank desk; he has just seen the truth on his screen.",
       "shocked but held in, low and slow, almost a whisper, the last words heavy", "امروز صبح فهمیدم بانکِ خودم داره پولِ کثیف می‌شوره."),
    vo("V02", 2, "Dawn in the empty bank office where he has worked for nineteen years.",
       "dry, tired self-irony, an even teacher's pace", "نوزده ساله اینجا پولِ کثیف پیدا می‌کنم… و هنوز منتظرِ یه ترفیعم."),
    multi("BANK", {"Boris": "Rasalgethi", "Zero": "Algieba"}, [
        ("Boris", 3, "صبح بخیر، زیرو! صفر خطا… صفر ترفیع! <laugh>",
         "bank office morning, staff arriving; the loud boss mocks him in front of everyone, natural brisk pace, laughs at his own joke"),
        ("Zero", 4, "بخند، بوریس. ولی اول اینو ببین.", "answers at once, " + Z_QUIET + "; calm, dry, a teacher"),
        ("Zero", 5, "چهل و هفت واریز، همه یه کم زیرِ ده هزار دلار… که به چشم نیاد.",
         "goes straight on, precise and calm, showing the screen; continuous, no gap"),
        ("Zero", 6, "و همه‌ش می‌ره به یه نفر: <short pause> گری.", "goes straight on, lower; the name lands quiet and final"),
        ("Boris", 7, "گری؟ صاحبِ پای میزِ یکشنبه؟ محبوب‌ترین مردِ این شهر؟",
         "comes right back, the laugh gone, incredulous, rising, quicker"),
        ("Boris", 8, "و بزرگ‌ترین مشتریِ این بانک، زیرو.", "suddenly quiet and slow, leaning in, a cold warning dressed as a smile"),
        ("Boris", 9, "تو هیچی ندیدی.", "flat, final, quiet; an order"),
        ("Zero", 10, "دیدم.", "one word, very quiet, flat and certain; a man deciding not to lie"),
        ("Boris", 11, "پس از فردا نیا.", "answers at once, clipped, cold, final"),
        ("Zero", 12, "بوریس… نوزده سال. <breath> من خانواده دارم.",
         "right away, cornered, tight and low, pride fighting a plea, a slight crack on the last word, never shouting"),
        ("Boris", 13, "همه دارن.", "tossed off at once over his shoulder as he walks away, careless, quick"),
    ]),
    vo("V14", 14, "Noon, the bank parking lot; he carries his things out in one cardboard box.",
       "flat, numb, quiet, a bitter half-smile in the voice", "نوزده سال… شد یه کارتن."),
    multi("LOT", {"Gray": "Sadaltager", "Zero": "Algieba"}, [
        ("Gray", 15, "آقای زیرو. شنیده‌ام امروز چیزی دیده‌اید.",
         "a noon parking lot; a powerful, polite businessman, soft and even, slow, every consonant finished, cold courtesy"),
        ("Zero", 16, "من هیچی ندیدم.", "answers at once, low, tight, a cornered man lying with a blank face"),
        ("Gray", 17, "خوب است. <short pause> اگر چیزی یادتان آمد، خبرم کنید.",
         "comes right back, soft, pleased, polite; a quiet hook"),
        ("Gray", 18, "من هیچ‌وقت عجله نمی‌کنم.", "goes straight on, slower and softer, patience as a threat"),
    ]),
    multi("KITA", {"Eva": "Kore", "Zero": "Algieba"}, [
        ("Eva", 19, "قسطِ خونه سه روز دیگه‌ست. <short pause> می‌رسیم؟",
         "home kitchen at dusk; a tired wife at a natural pace, clipped and practical, the question softer, she wants a yes"),
        ("Zero", 20, "می‌رسیم.", "answers instantly, warm, much too easy: a reassuring lie; quiet"),
    ]),
    multi("KITB", {"Ellis": "Orus", "Zero": "Algieba"}, [
        ("Ellis", 21, "سلام باجناق! شنیدی امروز بانکتون چی شده؟",
         "barging in the kitchen back door; a big loud folksy cop, jokey and warm, natural brisk pace"),
        ("Zero", 22, "…چی شده؟", "quiet, frozen, careful; two words, low"),
        ("Ellis", 23, "یه خبر رسیده: کوردرو پول‌شویی می‌کنه. <short pause> چیزی دیدی، اول به من زنگ بزن.",
         "answers at once, first joking, then slower and cold, eyes narrowed, the last words quiet and serious"),
    ]),
    vo("V24", 24, "Night in his garage; he pulls a taped USB stick from behind a family photo.",
       "low and slow, the steel arriving; the last words certain", "دیدم. بوریس پاکش کرد… ولی من کپی‌شو دارم."),
    vo("V25", 25, "Midnight in his parked car; two business cards on the dashboard, a phone in his hand.",
       "very quiet, weighing two choices, a short breath at each dot", "الیس… یا گری. قانون… یا پول."),
    vo("V26", 26, "Midnight in his car, his thumb above the keypad of a flip phone.",
       "very quiet and close; the first sentence flat; then the question, almost a whisper",
       "قسط سه روز دیگه‌ست. <short pause> به کی زنگ بزنم؟"),
]
if __name__ == "__main__":
    for it in items:
        print(it["name"], it.get("beats"), len(it.get("text", "")) or sum(len(t[1]) + len(t[2]) for t in it["turns"]),
              file=__import__("sys").stderr)
    print(json.dumps(items, ensure_ascii=False, indent=1))

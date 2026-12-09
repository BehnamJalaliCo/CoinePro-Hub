"""Long 1 — the YouTube deliverables (api image: Pillow). Nothing is published.
- youtube_long.json + youtube_long_description.txt: a hooky title (no banned word, STYLE_BIBLE), the bilingual
  description with CHAPTERS from the timeline (YouTube: first at 0:00, >= 3, each >= 10 s), the FULL fiction
  disclaimer in both languages, the tagline, hashtags; every line bidi-marked (STYLE_BIBLE «YouTube description»:
  the English hook first; English line = LRM … LRM, Persian line = RLM … RLM; empty lines stay empty);
  tags, made_for_kids false, ai_use true, Film & Animation.
- thumbnail.jpg 1280x720: Zero's strongest frame (L046, the dawn he sees the red dots in his own lenses), its colour
  untouched; the series title (white DON'T CALL + signal-yellow ZERO), the stake on a red bar, fa + en, «قسمت ۱».
Usage: python deliverables.py <edit dir> <pics dir> <final dir>"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from overlays_long import RED, WHITE, YELLOW, fa, inter, shadow, text, tw  # noqa: E402

E, PICS, F = (Path(a) for a in sys.argv[1:4])
T = json.load(open(E / "timeline.json"))
LRM, RLM = "‎", "‏"
BANNED = ("meth", "cocaine", "crystal", "cook", "cartel", "narco", "kilo", "dealer", "drug")
CHAPTERS = [  # (first scene, English, Persian)
    (1, "The phone nobody calls", "گوشی‌ای که هیچ‌کس شماره‌اش را ندارد"),
    (3, "Breakfast before the fall", "صبحانه"),
    (4, "Forty-seven deposits", "چهل و هفت واریز"),
    (5, "The baker", "نانوا"),
    (6, "Counter three", "باجه‌ی سه"),
    (7, "The promotion", "ترفیع"),
    (9, "Zero mistakes, zero promotions", "صفر خطا، صفر ترفیع"),
    (11, "I never hurry", "من هیچ‌وقت عجله نمی‌کنم"),
    (14, "TRAIL", "یگانِ ردّپا"),
    (15, "Will we make it?", "می‌رسیم؟"),
    (17, "The copy", "کپی"),
    (18, "La Burbuja", "لا بوربوخا"),
    (20, "Who do I call?", "به کی زنگ بزنم؟"),
    (21, "Next episode", "قسمتِ بعد"),
]
first = {c["scene"]: c["t0"] for c in T["chapters"]}


def ts(t):
    t = int(t); return f"{t // 60}:{t % 60:02d}"


def en(s): return LRM + s + LRM
def fl(s): return RLM + s + RLM


chap = []
for k, (sc, e_, f_) in enumerate(CHAPTERS):
    t = 0.0 if k == 0 else first[sc]
    nxt = first[CHAPTERS[k + 1][0]] if k + 1 < len(CHAPTERS) else T["t_end"]
    assert nxt - t >= 10, (e_, nxt - t)
    chap.append((t, e_, f_))
title = "He Found His Bank's Dirty Secret. Who Does He Call? | Don't Call Zero · Episode 1"
assert len(title) <= 100 and not any(b in title.lower() for b in BANNED)
L = [
    en("At 5 a.m. Zero's flip phone rings. By midnight he has to decide who to call: the law… or the money."),
    fl("ساعتِ پنجِ صبح گوشیِ تاشوی زیرو زنگ می‌خوره. تا نیمه‌شب باید تصمیم بگیره به کی زنگ بزنه: قانون… یا پول."),
    "",
    en("Zero has caught dirty money for nineteen years at Cordero Bank. This morning forty-seven small deposits lead "
       "to the most loved man in Agua Limpia. By noon he is fired, Gray knows his son's name, and his brother-in-law "
       "Ellis wants a name by Friday. The mortgage is due in three days."),
    fl("زیرو نوزده ساله تو بانکِ کوردرو پولِ کثیف پیدا می‌کنه. امروز صبح چهل و هفت واریزِ کوچیک به محبوب‌ترین مردِ "
       "آگوا لیمپیا می‌رسه. تا ظهر اخراج می‌شه، گری اسمِ پسرشو می‌دونه و باجناقش الیس تا جمعه یه اسم می‌خواد. "
       "قسطِ خونه سه روز دیگه‌ست."),
    "",
    en("Who would you call: Ellis or Gray? Tell us in the comments."),
    fl("تو بودی به کی زنگ می‌زدی؟ الیس یا گری؟ کامنت کن."),
    "",
    en("Chapters"),
] + [f"{ts(t)} {e_} · " + fl(f_) + LRM for t, e_, f_ in chap] + [   # a chapter line STARTS with its time (no mark
    # before it, so YouTube reads the chapter); its first strong letter is Latin = LTR; the Persian part sits in RLMs
    "",
    en("Learn the red flags with the story: guaranteed returns + a rush + “tell no one” = fraud; paid to “lend” your "
       "bank account = you are the money mule."),
    fl("نشانه‌های خطر را با داستان یاد بگیر: سودِ تضمینی + عجله + «به کسی نگو» = کلاهبرداری؛ پول گرفتن برای «قرض» "
       "دادنِ حسابِ بانکی = حاملِ پولِ کثیف شدن."),
    "",
    en("Instagram & YouTube: @dontcallzero"),
    "",
    fl("سریال dontcallzero یک مجموعه‌ی انیمیشنی جنایی و تخیلی برای بزرگسالان است. شخصیت‌ها، سازمان‌ها و اتفاقات "
       "داستان خیالی هستند. این مجموعه به جرم و پیامدهای آن می‌پردازد و فعالیت‌های غیرقانونی را تبلیغ نمی‌کند. "
       "ساخته‌شده با کمک هوش مصنوعی و روایت اختصاصی."),
    en("dontcallzero is an original fictional animated crime drama for mature audiences. All characters, "
       "organizations, and events are fictional. This series depicts crime and its consequences for storytelling "
       "purposes and does not promote illegal activities. Created using AI-assisted animation and original storytelling."),
    "",
    en("Money. Power. Consequences."),
    "",
    en("#dontcallzero #animatedseries #crimedrama #سریال_انیمیشنی #درام_جنایی"),
]
desc = "\n".join(L)
assert len(desc) <= 5000 and "<" not in desc and ">" not in desc
tags = ["Don't Call Zero", "dontcallzero", "animated series", "crime drama", "animated crime drama", "episode 1",
        "money laundering red flags", "fraud red flags", "money mule", "Persian animation", "money and power",
        "سریال انیمیشنی", "درام جنایی", "داستان جنایی", "انیمیشن فارسی"]
assert sum(len(t) + 2 for t in tags) <= 480
for t in [title] + tags:
    assert not any(b in t.lower() for b in BANNED), t
J = {"title": title, "description": desc, "tags": tags, "made_for_kids": False, "ai_use": True,
     "category": "Film & Animation", "language": "fa", "caption_language": "en",
     "channel": "https://www.youtube.com/@dontcallzero", "channel_id": "UC0BNoFURWhgqemsPBBK2F2Q",
     "video_file": "ep01-long.mp4", "thumbnail_file": "thumbnail.jpg",
     "chapters": [{"t": ts(t), "en": e_, "fa": f_} for t, e_, f_ in chap],
     "end_screen": "last 10 s (two end-screen pictures): add a subscribe element + the next/best video in Studio",
     "duration": round(T["t_end"], 2)}
json.dump(J, open(F / "youtube_long.json", "w"), ensure_ascii=False, indent=1)
(F / "youtube_long_description.txt").write_text(desc + "\n")

# ---------------------------------------------------------------- thumbnail 1280x720
W, H = 1280, 720
src = Image.open(PICS / "L046.png").convert("RGB"); iw, ih = src.size
z = 1.45; bh = ih / z; bw = bh * W / H              # the face (picture x 0.45, y 0.30) sits at x 0.30 of the thumbnail
x0 = min(max(iw * 0.45 - 0.30 * bw, 0), iw - bw); y0 = min(max(ih * 0.30 - 0.42 * bh, 0), ih - bh)
img = src.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + bw, y0 + bh)).convert("RGBA")
g = np.clip((np.arange(W) - 560) / 380, 0, 1) * 0.80
a = Image.fromarray((np.repeat(g[None, :], H, 0) * 255).astype(np.uint8))
img = Image.composite(Image.new("RGBA", (W, H), (0, 0, 0, 255)), img, a)
lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
A, B = "DON'T CALL", "ZERO"
fA, fB = inter(86, 900), inter(150, 900)
xr = W - 48
text(lay, (xr, 150), A, fA, WHITE, stroke=4, anchor="rm")
text(lay, (xr, 270), B, fB, YELLOW, stroke=5, anchor="rm")
ImageDraw.Draw(lay).rectangle((xr - tw(fB, B), 352, xr, 359), fill=YELLOW)
hook = "HIS OWN BANK. DIRTY MONEY."
fh = inter(40, 900); hw = tw(fh, hook)
ImageDraw.Draw(lay).rectangle((xr - hw - 36, 392, xr, 456), fill=RED)
text(lay, (xr - 18, 424), hook, fh, WHITE, anchor="rm")
text(lay, (xr, 512), "به کی زنگ بزنه؟", fa(58, "Black"), YELLOW, rtl=True, stroke=3, anchor="rm")
text(lay, (xr, 600), "EPISODE 1", inter(36, 800), (235, 235, 235, 255), stroke=2, anchor="rm")
text(lay, (xr - tw(inter(36, 800), "EPISODE 1") - 24, 604), "قسمت ۱", fa(38, "Bold"), (235, 235, 235, 255), rtl=True, stroke=2, anchor="rm")
lay = shadow(lay, 10, 0.7, (0, 4))
img.alpha_composite(lay)
img.convert("RGB").save(F / "thumbnail.jpg", quality=93, subsampling=0)
print("youtube_long.json, description", len(desc), "chars,", len(chap), "chapters; thumbnail.jpg")

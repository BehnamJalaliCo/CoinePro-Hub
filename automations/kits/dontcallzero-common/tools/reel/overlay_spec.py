"""timeline.json -> the overlay spec for overlays.py (subtitles as boarded + the editor's cards of ep01-reel01.md).
Usage: python3 overlay_spec.py <edit dir>  -> <edit>/overlay_spec.json"""
import json
import sys

E = sys.argv[1]
T = json.load(open(f"{E}/timeline.json"))
spec = [
    {"id": "fiction", "kind": "fiction", "fa": "داستانی است", "en": "A work of fiction"},
    {"id": "hook", "kind": "hook", "fa": "اون تلفن رو جواب نده.", "en": "DON'T ANSWER THAT PHONE."},
    {"id": "title", "kind": "title", "y": 300},
    {"id": "days", "kind": "days", "fa": "۱۹ روز قبل", "en": "19 DAYS EARLIER", "y": 310},
    {"id": "casefile", "kind": "casefile", "label_en": "RED FLAG", "label_fa": "زنگ خطر",
     "fa": "واریزهای پشت‌سرهم کمی زیرِ سقفِ گزارش = «خُردکردن وجوه». خودش جرم است و بانک‌ها گزارشش می‌کنند.",
     "en": "Repeated deposits just under the reporting limit = 'structuring'. It is a crime, and banks report it.",
     "y": 240},
    {"id": "endcard", "kind": "endcard", "logo": "/brand/avatar-main.png", "fa": "قسمت کامل رو تو یوتیوب ببین",
     "en": "Watch the full episode on YouTube", "handle": "@dontcallzero"},
]
for i, s in enumerate(T["subs"]):
    spec.append({"id": f"sub{i:02d}", "kind": "sub", "text": s["text"], "vo": s["vo"], "y_bottom": 1450})
json.dump(spec, open(f"{E}/overlay_spec.json", "w"), ensure_ascii=False, indent=1)
print(len(spec), "overlay items")

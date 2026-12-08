"""Reel 1: timeline.json -> overlay_spec.json for overlays.py: the English subtitles (script text, <= 2 lines x 32
chars, bottom at y 1450 = above the IG/Shorts lower UI, x 90-990), the fiction note (small corner text on beat 1) and
the end card. Usage: python3 reel1_overlay_spec.py <edit dir>"""
import json
import sys

E = sys.argv[1]
T = json.load(open(f"{E}/timeline.json"))
spec = [
    {"id": "fiction", "kind": "fiction", "fa": "داستانی است", "en": "A work of fiction"},
    {"id": "endcard", "kind": "endcard", "logo": "/brand/avatar-main.png", "fa": "قسمت کامل رو تو یوتیوب ببین",
     "en": "Watch the full episode on YouTube", "handle": "@dontcallzero"},
]
# a sub sits higher only where the line's key object lives in the lower band (N8: the TRAIL card Ellis slides)
LIFT = {"L23": 1250}
for i, s in enumerate(T["subs"]):
    spec.append({"id": f"sub{i:02d}", "kind": "sub", "text": s["text"], "vo": s["vo"], "y_bottom": LIFT.get(s["id"], 1450)})
json.dump(spec, open(f"{E}/overlay_spec.json", "w"), ensure_ascii=False, indent=1)
print(len(spec), "overlay items")

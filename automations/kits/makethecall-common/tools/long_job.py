# Build the ChatGPT job for a long episode: one 16:9 picture per shot, refs = main sheet + the cast sheets named.
# ⟨2026-12-03⟩ props: a look carries no prop/habit (cut out here), names match in any case, every prompt has the
# PROPS sentence (Long 01: Dex's «always eating something» + his burger sheet = a burger in 18 of 21 shots).
# The long flow's own builder is makethecall-long/tools/pics.py `prompt NNN` (same rules, any script).
import json, re, sys
PROP_WORDS = re.compile(r"\b(always|usually|eating|eats|chewing|holding|holds|carries|carrying|cup|coffee|burger|"
                        r"hot ?dog|chips|snack|food|sandwich|gum|cigarette|clipboard|keys?|phone|bag|briefcase|"
                        r"drink|bottle|can)\b", re.I)
def clean_look(look):
    parts = re.split(r"(?<=[,;.])\s+", " ".join(look.split()))
    return ", ".join(p.strip(" ,;.") for p in parts if p.strip(" ,;.") and not PROP_WORDS.search(p))
md = open(sys.argv[1]).read(); ids = json.load(open(sys.argv[2]))   # {"YOU":..., "DEX":..., ...}
lo = sys.argv[3] if len(sys.argv) > 3 else "001"; hi = sys.argv[4] if len(sys.argv) > 4 else "999"
cast = dict(re.findall(r"- (DEX|MRS\. KOVAC|VICTOR LANE|AGENT RIOS): (.*?)(?=\n- |\n\n)", md, re.S))
locs = dict(re.findall(r"- (STORAGE YARD|UNIT 47|YOUR GARAGE|BANK|DINER|CAR): (.*?)\n", md))
STYLE = ("Premium 2D cartoon illustration in EXACTLY the style of the attached character sheet(s): white smooth "
 "round cartoon heads with no skin colour and no nose, big round eyes with small black pupils, thick expressive "
 "eyebrows, plain white cartoon hands; very detailed gritty clothes and environments with textures, fabric folds and "
 "grime; bold clean dark outlines; cinematic lighting with a strong readable key light, rich colour, never murky. "
 "The main character YOU is ALWAYS exactly the boy of the first sheet: messy dark-brown hair, dark olive bomber "
 "jacket, black hoodie, dark jeans, white sneakers. WIDE HORIZONTAL 16:9 LANDSCAPE picture. No text, no letters, "
 "no numbers, no logos, no watermark anywhere. Keep faces and key objects away from the frame edges.\n"
 "PROPS: every character holds ONLY the objects this SHOT names; when the shot names no object for a character, "
 "that character's hands are empty (gesturing, in pockets, on a table). The attached sheets show faces, hair and "
 "clothes ONLY: never copy any object, food or drink a sheet shows in a hand into this picture.")
shots = []; last_loc = None
NAMES = {"DEX": ("DEX", "DEX"), "KOVAC": ("MRS. KOVAC", "KOVAC"), "VICTOR": ("VICTOR LANE", "LANE"), "RIOS": ("AGENT RIOS", "RIOS")}
for l in md.splitlines():
    m = re.match(r"(\d{3}) \| [NDKVRT]: .*? \| (.*)$", l)
    if not m: continue
    n, pic = m.groups()
    for k in locs:
        if k in pic: last_loc = k
    if not (lo <= n <= hi): continue
    refs = [ids["YOU"]]; extra = []
    for word, (full, key) in NAMES.items():
        if re.search(r"\b" + word + r"\b", pic, re.I):
            refs.append(ids[key]); extra.append(f"{full} is exactly the character of the attached {full} sheet: {clean_look(cast[full])}.")
    if last_loc:
        extra.append(f"The place (unless the shot says otherwise), {last_loc}: {locs[last_loc]}")
    prompt = STYLE + "\n\n" + "\n".join(extra) + f"\n\nSHOT: {pic}\n\nWide horizontal 16:9 landscape picture."
    shots.append({"n": n, "prompt": prompt, "refs": refs[:4]})
print(json.dumps({"placement": "banner", "brief": "Make The Call long01 shot", "shots": shots}))

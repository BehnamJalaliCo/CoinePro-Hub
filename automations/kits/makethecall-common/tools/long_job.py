# Build the ChatGPT job for a long episode: one 16:9 picture per shot, refs = main sheet + the cast sheets named.
import json, re, sys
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
 "no numbers, no logos, no watermark anywhere. Keep faces and key objects away from the frame edges.")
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
        if re.search(r"\b" + word + r"\b", pic):
            refs.append(ids[key]); extra.append(f"{full} is exactly the character of the attached {full} sheet: {' '.join(cast[full].split())}")
    if last_loc:
        extra.append(f"The place (unless the shot says otherwise), {last_loc}: {locs[last_loc]}")
    prompt = STYLE + "\n\n" + "\n".join(extra) + f"\n\nSHOT: {pic}\n\nWide horizontal 16:9 landscape picture."
    shots.append({"n": n, "prompt": prompt, "refs": refs[:4]})
print(json.dumps({"placement": "banner", "brief": "Make The Call long01 shot", "shots": shots}))

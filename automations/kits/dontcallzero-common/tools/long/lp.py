#!/usr/bin/env python3
"""EP01 Long 1 pictures — shared library (approved script storyboards/ep01-long-script.md, 265 beats, 16:9).
Beat data: episodes/ep01-long/beats.json (dumped from the script's structured source). Picture files are named by the
script's BEAT number: pics/L001.png … L265.png (beat 46 = L046 even when the script calls it «REUSE N1»).
- NEW beats: prompt from shots.py (SHOTS[g]) in the reel's house form (same HEAD idea / LOOK / TAIL), but 16:9.
- REUSE beats: the reel picture is REDRAWN WIDE — the reel prompt's own body + the original picture attached.
- A memory beat that reuses a reel picture a second time (again_of) gets the SAME wide picture as its first use.
State: episodes/ep01-long/state.json → PICS_LOG.md (rendered, one row per beat)."""
import json, os, re, sys
from pathlib import Path

sys.path.insert(0, "/home/Hub/dontcallzero/tools/reelpics")
import build_prompts as B  # noqa: E402  (LOOK, TAIL, ZERO_NOTE, AVATAR, SHEET)

HOME = Path("/home/Hub/dontcallzero")
CH = HOME / "characters"
E = HOME / "episodes/ep01-long"
PICS, PROMPTS, TRIES, CONTACT = E / "pics", E / "prompts", E / "tries", E / "contact"
REEL = HOME / "episodes/ep01-reel01"
STATE, LOG = E / "state.json", E / "PICS_LOG.md"
AVATAR = B.AVATAR
SHEET = dict(B.SHEET)
SHEET.update({k: CH / k / "sheet-v1.png" for k in ("VINCENT", "FELIX", "ADELA")})

# 2026-12-09: DCZ_GPT_MODE=work draws in ChatGPT's «کار» (Work) mode (its own usage limit; sheetjob.py sends style «کار»
# to the chatgpt-web recipe); default «چت». Same engine and prompts; compare the look with the kept pictures first.
GPT_MODE = os.environ.get("DCZ_GPT_MODE", "chat").strip().lower() or "chat"

BEATS = json.loads((E / "beats.json").read_text())
BY_G = {b["g"]: b for b in BEATS["beats"]}
SCENES = {s["n"]: s for s in BEATS["scenes"]}

HEAD = """Use the image generation tool only (draw ONE single image; no code, no Python, no questions).

Draw ONE single cinematic story frame — a still from an animated crime-drama series called "Don't Call Zero" (NOT a character sheet: no panels, no borders, no labels, no logo). Art style EXACTLY like the attached images: 2D semi-realistic graphic-novel illustration, realistic proportions and faces (not round cartoon heads), bold clean ink outlines, painterly cel shading, gritty texture on clothes and walls, film-grain dust, desert ochre / olive green / deep black palette with warm amber light, hard cinematic key light, strong rim light, deep shadows — dramatic but always readable, never murky.

IMAGE SIZE / ASPECT RATIO: 16:9 WIDE LANDSCAPE (a YouTube / cinema frame, e.g. 1672×941 or 1820×1024 pixels) — NOT 3:2, NOT 4:3, NOT square, NOT vertical; the width is 1.78 times the height. Full bleed, the highest resolution you can. Compose a little WIDER than the framing described below (a margin of extra picture on every side) because the editor will slowly move the camera on this still. The BOTTOM SIXTH of the picture stays calm and free of faces and key objects (subtitles go there); nothing important at the very left or right edge.

ATTACHED IMAGES: {attach}
Use the attached character sheets and the avatar for STYLE, FACE, HAIR and CLOTHES only — never copy the avatar's round frame, yellow ring or logo, nor a sheet's layout, labels, logo, pose or any object from a sheet.

PROPS: every character holds ONLY the objects this SHOT names; when the shot names no object for a character, that character's hands are empty (gesturing, in pockets, on a table). The attached sheets show faces, hair and clothes ONLY: never copy any object, food, drink, cash, phone or folder a sheet shows in a hand into this picture.
"""
TAIL = B.TAIL
ZERO_NOTE = dict(B.ZERO_NOTE)
ZERO_NOTE["reflection"] = "Zero's face (seen in this shot) must match the first attached image exactly (the owner's cartoon face)."

RING = "a thin gold wedding band on his LEFT ring finger"
_ZFACE = ("ZERO (the bald man of the first attached image and of the ZERO sheet — same face exactly): 41, stocky, completely "
          "bald head, full rounded dark-brown beard, black rectangular thick-frame glasses, heavy dark brows; ")
LOOK = dict(B.LOOK)
LOOK.update({
 "ZERO_SLEEP": _ZFACE + "at home before dawn, not dressed yet: a plain black crew-neck tee and dark-grey sleep trousers, barefoot; " + RING + ".",
 "ZERO_NOGLASS": ("ZERO (the bald man of the first attached image and of the ZERO sheet — same face exactly): 41, stocky, completely bald "
                  "head, full rounded dark-brown beard, heavy dark brows, NOT wearing his glasses yet; a plain black crew-neck tee; " + RING + "."),
 # 12-09: the reel's ZERO_TEE never named his trousers, so ChatGPT drew olive cargo trousers (L197 t1): same black suit trousers
 "ZERO_TEE": B.LOOK["ZERO_TEE"].replace("black crew-neck tee only;", "black crew-neck tee only, with his plain BLACK SUIT TROUSERS "
                                          "and black shoes (never olive, khaki or cargo trousers);"),
 "GRAY_COAT": B.LOOK["GRAY"] + " Over the suit a long charcoal overcoat (open).",
 "GRAY_APRON": B.LOOK["GRAY"] + " Over the suit a plain cream baker's apron (no writing), his shirt sleeves NOT rolled.",
 "ELLIS_NOGUN": (B.LOOK["ELLIS"] + " Tan work trousers, a brown leather belt with a small gold shield badge on it (the badge = a "
                 "shield with a winding trail line up to a sun, no letters). NO gun, NO holster anywhere."),
 "VINCENT": ("VINCENT (VINCENT sheet — same face exactly): 48, small paunch, thick slicked-back dark waves with grey temples, a huge "
             "white grin, heavy brows; shiny royal-blue suit, lavender shirt, wide gold paisley tie; ONE gold pinky ring with a square "
             "black stone on his RIGHT hand only."),
 "FELIX": ("FELIX (FELIX sheet — same face exactly): 29, slim, neat light-brown side-parted hair, clean-shaven young face with light "
           "freckles, thin ROUND gold wire-rimmed glasses (never rectangular, never black); dark green knitted sweater vest over a "
           "pale grey-blue buttoned shirt, thin navy knit tie, khaki chinos."),
 "ADELA": ("ADELA PREWITT (ADELA sheet — same face exactly): 78, a tiny upright widow, silver-white hair in a neat small bun, kind "
           "pale-blue eyes, soft wrinkled face; lavender button-up cardigan over a cream high-neck blouse, a small oval cameo brooch at "
           "the collar, pearl stud earrings; a thin gold wedding band on her LEFT ring finger; her enormous old tan leather handbag."),
})

# sets (the reel's wording where the reel already drew the place)
SETS = {
 "BEDROOM": "ZERO'S HOUSE, small bedroom before dawn (5 a.m.): a plain wooden bedside table, a double bed with a rumpled dark quilt, thin curtains with cold blue pre-dawn light at the edges, bare walls.",
 "HALL": "ZERO'S HOUSE, a narrow dark hallway before dawn: plain beige walls, a few family photo frames (faces too small to read, no writing), at the far end the warm lit kitchen doorway.",
 "BATH": "ZERO'S HOUSE, a small bathroom before dawn: a plain mirror over a white sink, a single bare bulb above the mirror, pale green tiles.",
 "KITCHEN": "ZERO'S HOUSE KITCHEN: warm amber pendant lamp over a wooden table, olive-green kitchen cabinets, a fridge with a child's crayon drawing (a house, a sun and four stick figures, no letters), a small old TV on the counter, a dark hallway door; a back door with a small window.",
 "OFFICE": B.OFFICE,
 "LOT": "BANK PARKING LOT, noon: bleached pale asphalt with faded white bay lines, heat haze, the bank's plain glass facade with NO signs, a few far parked cars (no logos, blank plates).",
 "LAUNDRY": B.LAUNDRY,
}


def zero_kind(z):
    return ZERO_NOTE[z]


def resolve(p: Path) -> Path:
    """A reference to an earlier long picture (pics/Lnnn.png) that is not kept yet → its latest try."""
    if p.parent == PICS and not p.exists():
        c = sorted(TRIES.glob(p.stem + "-t*.png"), key=lambda q: q.stat().st_mtime)
        c = [q for q in c if re.fullmatch(p.stem + r"-t\d+(-\d+)?\.png", q.name)]
        if c:
            return c[-1]
        print(f"warning: reference {p.name} is neither kept nor tried yet", file=sys.stderr)
    return p


def reel_body(pid: str) -> tuple[str, list[Path]]:
    """The reel prompt's own CAST + SHOT body (without HEAD/TAIL) and its attached refs."""
    p = REEL / "prompts" / f"{pid}.txt"
    t = p.read_text()
    t = t.split("into this picture.\n", 1)[1]
    t = t.split("\nABSOLUTELY NO TEXT", 1)[0]
    refs = [Path(x) for x in (REEL / "prompts" / f"{pid}.refs").read_text().split()]
    return t.strip(), refs


def build(g: int) -> tuple[str, list[Path]]:
    import shots  # noqa: E402  (local module)
    b = BY_G[g]
    fix = PROMPTS / f"L{g:03d}.fix"
    fixtxt = fix.read_text().strip() if fix.exists() else ""
    if b["kind"] == "R":
        body, refs = reel_body(b["pid"])
        orig = REEL / "pics" / f"{b['pid']}.png"
        refs = refs + [orig]
        extra = shots.REUSE.get(g, "")
        names = ["image 1 = Zero's main avatar (style anchor)"]
        for i, r in enumerate(refs[1:-1]):
            k = r.parent.name if r.parent.parent == CH else None
            names.append(f"image {i + 2} = " + (f"the {k} character sheet" if k else f"a set/continuity reference ({r.stem})"))
        names.append(f"image {len(refs)} = THE ORIGINAL FRAME of this exact moment (vertical, from the reel) — REDRAW IT WIDE")
        txt = HEAD.format(attach="; ".join(names) + ".")
        txt += ("\nTHIS IS A WIDE REDRAW of the LAST attached image (the same moment of the story, first drawn as a tall vertical "
                "frame). Keep EVERYTHING of it: the same people with the same faces, hair and clothes, the same expression and "
                "pose, the same props, the same set, the same light, colours and time of day. Recompose it for the 16:9 WIDE "
                "frame: extend the set naturally to the left and right and place the subject as the framing below says. Never "
                "stretch or squash it, never paste the vertical picture into the wide one, no borders, no blurred side bars. "
                "The shot description below was written for the vertical original: where it mentions vertical positions "
                "(upper third, bottom fifth) keep the subject's face in the upper-middle of the wide frame.\n")
        txt += "\nWIDE FRAMING FOR THIS BEAT: " + shots.reuse_framing(g) + ("\n" + extra if extra else "") + "\n"
        txt += "\nTHE ORIGINAL SHOT (for content):\n" + body + "\n"
    else:
        sheets, extra, looks, zero, body = shots.SHOTS[g]
        refs = [AVATAR] + [SHEET[k] for k in sheets] + [resolve(p) for p, _ in extra]
        names = ["image 1 = Zero's main avatar (style anchor)"] + [
            f"image {i + 2} = the {k} character sheet" for i, k in enumerate(sheets)] + [
            f"image {len(sheets) + i + 2} = {what}" for i, (_, what) in enumerate(extra)]
        txt = HEAD.format(attach="; ".join(names) + ".")
        txt += "\n" + ZERO_NOTE.get(zero, zero) + "\n"
        if looks:
            txt += "\nCAST (look):\n" + "\n".join("- " + (LOOK.get(k) or k) for k in looks) + "\n"
        txt += "\n" + body.strip() + "\n"
    if fixtxt:
        txt += "\nFIX FROM THE LAST TRY (most important): " + fixtxt + "\n"
    txt += TAIL
    PROMPTS.mkdir(parents=True, exist_ok=True)
    (PROMPTS / f"L{g:03d}.txt").write_text(txt, "utf-8")
    (PROMPTS / f"L{g:03d}.refs").write_text("\n".join(str(p) for p in refs) + "\n")
    return txt, refs


# ---------------- state + log ----------------
def load_state() -> dict:
    return json.loads(STATE.read_text()) if STATE.exists() else {"beats": {}, "events": []}


def save_state(st: dict) -> None:
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1))
    render_log(st)


RESUME = ("(after the ChatGPT image quota resets: 2026-12-09 16:57Z) cd /home/Hub/CoinePro-Hub/automations/kits/dontcallzero-common/tools/long && python3 run.py status && "
          "python3 run.py gen 126-265 >> /home/Hub/dontcallzero/episodes/ep01-long/tries/gen-main.log 2>&1   "
          "# (run it in the background; it skips kept beats and beats that already have a try; it first runs the queued redo 142 2) — then, behind it, scene by "
          "scene: python3 run.py qc <a>-<b> (6 tries per sheet, look at it) → python3 run.py keep <g> <try> PASS \"notes\" | "
          "on a fail write prompts/Lnnn.fix and python3 run.py redo <g> <try+1> (max 2 redos) → python3 run.py contact <scene>; "
          "memory beats 245 246 249 251 253: python3 run.py again <g>; end a run at a scene boundary with python3 run.py stop")


def render_log(st: dict) -> None:
    L = ["# EP01 · Long 1 — picture log (approved script storyboards/ep01-long-script.md, 21 scenes, 265 beats, 16:9)", "",
         "**RESUME:** `" + RESUME + "`", "",
         "**THEN (12-09, edit ready):** when all 265 pictures are kept, ONE command makes the final episode + QC + YouTube "
         "deliverables: `/home/Hub/CoinePro-Hub/automations/kits/dontcallzero-common/tools/long/make_long.sh final` "
         "(→ final/ep01-long.mp4, QC.md, youtube_long.json, description, thumbnail). Voices + sound are done (edit/takes, "
         "edit/mix); a missing picture renders as a marked PLACEHOLDER, so the same command also makes drafts "
         "(`make_long.sh draft`).", "",
         "Engine: ChatGPT web ONLY (hub egress chatgpt-web, player gpt, task slides, limit 1; DCZ_GPT_MODE=work = its «کار» "
         "mode, same engine), one job at a time, the hub gpt "
         "gate (no queued/running hub call, player not held) checked before every job. Never another engine: if ChatGPT is "
         "limited the run waits for the reset (logged below).",
         "Files: pics/Lnnn.png (nnn = the script's BEAT number, # column) · prompts/Lnnn.txt + .refs (+ .fix for a retry) · "
         "tries/Lnnn-tK.png · contact/scene-NN.jpg. Tools: kit tools/long/ (lp.py, shots.py, run.py). Beat data: beats.json.",
         "REUSE beats = the reel picture REDRAWN WIDE (reel prompt body + the original attached); a memory beat (second use) "
         "copies the wide picture of its first use (the edit darkens it).", "",
         "| beat | scene | script pic | tries | QC | size | notes |", "|---|---|---|---|---|---|---|"]
    for b in BEATS["beats"]:
        s = st["beats"].get(str(b["g"]))
        pid = b["pid"] if b["kind"] == "N" else f"REUSE {b['pid']}"
        if s:
            L.append(f"| L{b['g']:03d} | {b['scene']} | {pid} | {s['tries']} | {s['qc']} | {s.get('size', '')} | {s['notes']} |")
        else:
            L.append(f"| L{b['g']:03d} | {b['scene']} | {pid} | – | todo | | |")
    if st.get("events"):
        L += ["", "## Events (limits, waits, sheets)"] + ["- " + e for e in st["events"]]
    LOG.write_text("\n".join(L) + "\n")


def png_size(p: Path) -> str:
    h = p.read_bytes()[:32]
    if h[:8] == b"\x89PNG\r\n\x1a\n":
        return "%dx%d" % (int.from_bytes(h[16:20], "big"), int.from_bytes(h[20:24], "big"))
    return "?"

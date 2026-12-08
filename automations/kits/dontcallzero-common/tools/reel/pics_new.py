#!/usr/bin/env python3
"""EP01 Reel 1 (approved script storyboards/ep01-reel01-script.md) — the 8 NEW pictures N1-N8, one ChatGPT prompt each,
in the exact house form of tools/reelpics/build_prompts.py (same HEAD / LOOK / TAIL / Zero note; 9:16 941x1672).
Every on-screen character's sheet + Zero's avatar (style anchor) is attached; N4 / N8 also get the card crop from s29
(the cards must match s29's); N2 / N3 get s20 (the same parking lot + box), N6 / N7 get s22 (the same kitchen doorway).
Writes episodes/ep01-reel01/prompts/NX.txt + NX.refs. A retry's fix goes in prompts/NX.fix.
usage: pics_new.py [N1 ...]   (no args = all 8)"""
import sys
from pathlib import Path

sys.path.insert(0, "/home/Hub/dontcallzero/tools/reelpics")
import build_prompts as B  # noqa: E402  (HEAD, TAIL, LOOK, ZERO_NOTE, AVATAR, SHEET, OUT)

E = Path("/home/Hub/dontcallzero/episodes/ep01-reel01")
PICS, REFS = E / "pics", E / "prompts" / "refs"
CARD_PIE, CARD_TRAIL = REFS / "card-pie-from-s29.png", REFS / "card-trail-from-s29.png"
LOT = "BANK PARKING LOT, noon: bleached pale asphalt with faded white bay lines, heat haze, the bank's plain glass facade with NO signs, a few far parked cars (no logos, blank plates)."
KITCHEN = "ZERO'S HOUSE KITCHEN at dusk: warm amber pendant lamp, olive-green kitchen cabinets, a fridge with a child's crayon drawing (a house and a sun, no letters), a dark hallway."
PIE_CARD = ("a cream business card whose ONLY mark is a small emblem: a round lattice-top pie with ONE slice missing and a "
            "rising sun with rays in the gap — EXACTLY the pie card of the attached card reference (same drawing, same "
            "cream card, same brown ink), NO letters, NO numbers")
TRAIL_CARD = ("a cream business card whose ONLY mark is a small emblem: a shield with a winding white trail running "
              "between two hills up to a round golden sun — EXACTLY the shield card of the attached card reference "
              "(same drawing, same cream card), NO letters, NO numbers")
GRAY_COAT = (B.LOOK["GRAY"] + " Over the suit a long charcoal overcoat (open).")
ELLIS_NOGUN = (B.LOOK["ELLIS"] + " Tan work trousers, a brown leather belt with a small gold shield badge on it (the "
               "badge = a shield with a winding trail line up to a sun, no letters). NO gun, NO holster anywhere.")

# key: (sheets, extra refs [(path, what)], look lines, zero note key, body)
SHOTS = {
 "N1": (["ZERO"], [], [B.LOOK["ZERO_SUIT"]], "face",
        """SHOT N1 — the hook: the morning he finds it.
CAMERA: close-up, eye level, dead-on, 85 mm look; draw it a bit wider (the whole bald head, beard and the top of the shoulders) because the editor slowly pushes in.
FRAMING: Zero's eyes and glasses in the UPPER THIRD of the frame, his face about 60 % of the frame width; beard and black suit collar below. The TOP-LEFT corner stays calm and empty (dark blinds) — a small text tag is added there later.
EXPRESSION: SHOCKED but held in (sheet) — brows slightly raised, mouth CLOSED, absolutely still; the moment a man understands something terrible.
REFLECTION: in BOTH lenses a tiny cluster of small red dots (abstract points of light from a screen, no digits, no letters, no UI).
PROPS: none — his hands are out of frame. No monitor visible (only its red light).
SET: the BANK BACK OFFICE at dawn: behind him, soft and out of focus, window blinds striped with amber dawn light, a dim grey cubicle wall.
LIGHT: a red key light from an off-frame monitor (frame-right/below) on his face and glasses; a warm amber dawn rim light from behind on his bald head and shoulders; deep shadows."""),
 "N2": (["GRAY"], [(PICS / "s20.png", "the SET / CONTINUITY reference (the same parking lot and bank facade) — never copy its person")],
        [GRAY_COAT], None,
        """SHOT N2 — the king arrives in person.
CAMERA: medium wide shot from a slightly LOW angle (10°), 50 mm look; draw it a bit wider.
FRAMING: Gray stands perfectly upright beside a plain black sedan (no badge, no logo, a BLANK white licence plate with nothing on it), his body in the right-middle of the frame, his face in the upper third. He holds ONE small cream business card between two fingers of his RIGHT hand, in front of his chest, card face toward camera: """ + PIE_CARD + """. His left hand hangs relaxed at his side, empty.
EXPRESSION: a faint, polite smile (SMIRK, very slight); he looks toward the LEFT edge of the frame (at Zero, off-frame).
PROPS: the one cream card — NOTHING else in any hand.
SET: """ + LOT + """
LIGHT: harsh noon sun from overhead, short black shadows under him and the car, bleached bright sky, heat shimmer above the asphalt. Five fingers on each hand."""),
 "N3": (["ZERO", "GRAY"], [(PICS / "s20.png", "the CONTINUITY reference for Zero's cardboard box (same box, same mug, same face-down frame) and the parking lot")],
        [B.LOOK["ZERO_SUIT"], GRAY_COAT], "face",
        """SHOT N3 — over Gray's shoulder: the lie of a cornered man.
CAMERA: over-the-shoulder shot from a slightly HIGH angle (8°), 50 mm look.
FRAMING: in the right foreground, BLURRED and out of focus, the back of Gray's head (salt-and-pepper hair combed back) and his charcoal overcoat shoulder, filling about a quarter of the frame. Facing him, in focus, Zero in a medium close-up (head and chest), his face in the upper-middle of the frame, looking at Gray (toward frame right). Zero holds the plain cardboard box (no writing) tight against his chest with BOTH arms; a coffee mug and the BACK of a face-down picture frame poke out of the top of the box.
EXPRESSION: WORRIED hidden behind a blank face (sheet) — jaw locked, lips pressed, eyes steady.
PROPS: the cardboard box with the mug and the face-down frame — NOTHING else.
SET: """ + LOT + """
LIGHT: the same harsh noon sun from overhead; a hard glint on Zero's glasses; short black shadows. Gold wedding band on Zero's LEFT ring finger, five fingers on each visible hand."""),
 "N4": (["GRAY", "ZERO"], [(CARD_PIE, "the CARD reference (the exact card to draw)")],
        [GRAY_COAT, B.LOOK["ZERO_SUIT"]], "hands",
        """SHOT N4 — the hook sets: Gray's card goes into the box.
CAMERA: macro insert, top-down at about 60°, 50 mm macro look, shallow depth of field; draw it a bit wider.
FRAMING: looking down into the open plain cardboard box. Inside it lies a picture frame FACE-DOWN (only its plain brown cardboard back with a small metal stand is visible, no photo, no writing). Gray's RIGHT hand enters from the top-right — charcoal overcoat sleeve, crisp white shirt cuff with a silver cufflink — and lays ONE card flat on the back of the face-down frame: """ + PIE_CARD + """. At the bottom-left and bottom-right edges, Zero's fingers grip the rim of the box (black suit sleeves; his LEFT hand shows a thin gold wedding band).
PROPS: the box, the face-down frame, the one card (and a sliver of the coffee mug at the box's edge) — NOTHING else.
LIGHT: harsh noon sun from above, crisp short shadows inside the box. Exactly ONE hand of Gray, TWO hands of Zero; five fingers on every hand. No faces."""),
 "N5": (["GRAY"], [], [GRAY_COAT], None,
        """SHOT N5 — patience as a threat.
CAMERA: close-up from a slightly LOW angle (10°), 85 mm look; draw it a bit wider (head and the top of the shoulders).
FRAMING: Gray's face in the upper-middle of the frame, very still; his calm grey eyes look just LEFT of the lens (at Zero).
EXPRESSION: NEUTRAL with a polite smile that does NOT reach the eyes (sheet: between NEUTRAL and SMIRK) — patient, cold, in no hurry.
PROPS: none.
SET: behind him, soft and out of focus, a bright pale noon sky and heat shimmer over the parking lot.
LIGHT: hard top key from the noon sun carving his cheekbones; a bright rim light on his salt-and-pepper hair."""),
 "N6": (["ELLIS"], [(PICS / "s22.png", "the SET / CONTINUITY reference (the same kitchen: pendant lamp, olive cabinets) — never copy its person")],
        [ELLIS_NOGUN], None,
        """SHOT N6 — the loud cop walks in on the lie.
CAMERA: medium wide shot, eye level, 28 mm look; draw it a bit wider.
FRAMING: Ellis comes in through the kitchen's BACK DOOR (an open wooden door with a small window, dusk outside), his whole upper body and belt in frame, his face in the upper third. His LEFT hand carries a cardboard six-pack of plain brown bottles with NO labels; his RIGHT hand is raised in a loud greeting (open palm, five fingers). A wooden toothpick in the corner of his mouth. The gold shield badge shows on his belt.
EXPRESSION: a big open grin (SMIRK on the sheet, wider) — loud and friendly.
PROPS: the six-pack (no labels, no writing) and the toothpick — NOTHING else. No gun, no holster.
SET: """ + KITCHEN + """ The back door on the right side of the kitchen.
LIGHT: warm pendant-lamp key; blue dusk light through the open door behind him."""),
 "N7": (["ZERO"], [(PICS / "s22.png", "the CONTINUITY reference (the same doorway, the same black suit) — same place, a different moment")],
        [B.LOOK["ZERO_SUIT"]], "face",
        """SHOT N7 — the smile is gone.
CAMERA: medium close-up, eye level, 85 mm look; draw it a bit wider (head, shoulders and chest).
FRAMING: Zero stands in the same kitchen doorway (a frame inside the frame), his face in the upper-middle; his black suit jacket still on; his hands have just come out of his trouser pockets and hang loose at his sides (only the top of the hands may show).
EXPRESSION: WORRIED (sheet) — frozen, the forced smile gone, lips parted slightly, eyes turned to the RIGHT edge of the frame (at Ellis, off-frame).
PROPS: none.
SET: ZERO'S HOUSE, the kitchen doorway at dusk; the dark hallway behind him.
LIGHT: warm amber pendant light from above on his bald head and glasses; the cold dark hall behind him."""),
 "N8": (["ELLIS"], [(CARD_TRAIL, "the CARD reference (the exact card to draw)"),
                    (PICS / "s21.png", "the SET reference (the same kitchen table and the same black leather ledger) — never copy its person")],
        [ELLIS_NOGUN], None,
        """SHOT N8 — the joke turns cold.
CAMERA: medium close-up from a slightly LOW angle (5°), 50 mm look; draw it a bit wider (to the table top).
FRAMING: Ellis sits at the kitchen table, leaning forward toward the camera, his face in the upper-middle of the frame; a wooden toothpick in the corner of his mouth. With his RIGHT hand he slides ONE card across the table toward the camera, two fingers flat on it: """ + TRAIL_CARD + """. By his LEFT hand stands ONE plain brown bottle with NO label. At the frame's left edge, soft and out of focus, the corner of a CLOSED black leather ledger.
EXPRESSION: eyes narrowed (between SMIRK and ANGRY on the sheet) — the joke has gone cold; he smells something.
PROPS: the one card, the one bottle, the toothpick (the closed ledger lies on the table) — NOTHING else. No gun, no holster.
SET: """ + KITCHEN + """
LIGHT: warm pendant-lamp key from above; the dark kitchen behind him; dusk blue in the window."""),
}


def build(nid: str) -> None:
    sheets, extra, looks, zero, body = SHOTS[nid]
    refs = [B.AVATAR] + [B.SHEET[k] for k in sheets] + [p for p, _ in extra]
    names = ["image 1 = Zero's main avatar (style anchor)"] + [
        f"image {i + 2} = the {k} character sheet" for i, k in enumerate(sheets)] + [
        f"image {len(sheets) + i + 2} = {what}" for i, (_, what) in enumerate(extra)]
    txt = B.HEAD.format(attach="; ".join(names) + ".")
    txt += "\n" + B.ZERO_NOTE[zero] + "\n"
    txt += "\nCAST (look):\n" + "\n".join("- " + s for s in looks) + "\n"
    txt += "\n" + body.strip() + "\n"
    fix = B.OUT / f"{nid}.fix"
    if fix.exists() and fix.read_text().strip():
        txt += "\nFIX FROM THE LAST TRY (most important): " + fix.read_text().strip() + "\n"
    txt += B.TAIL
    (B.OUT / f"{nid}.txt").write_text(txt, "utf-8")
    (B.OUT / f"{nid}.refs").write_text("\n".join(str(p) for p in refs) + "\n")


if __name__ == "__main__":
    for n in (sys.argv[1:] or sorted(SHOTS)):
        build(n)
    print("ok")

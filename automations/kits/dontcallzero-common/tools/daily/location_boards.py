"""Read-only set continuity for Don't Call Zero. Sibling of director.py.

The catalogue is never a substitute for an approved picture, a source of
additional reference attachments or a reason to rewrite a frozen request.
"""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
from typing import NamedTuple

CATALOG = Path(__file__).with_name("location_boards.json")
VERSION = "2026-12-15.1"


@lru_cache(maxsize=1)
def _load():
    doc = json.loads(CATALOG.read_text(encoding="utf-8"))
    cards = {card["id"]: card for card in doc["locations"]}
    panel_map = {pid: loc for loc, card in cards.items() for pid in card["episode2"]}
    digests = doc["panel_fingerprints"]
    if (doc["version"] != VERSION or len(doc["locations"]) != len(cards)
            or len(panel_map) != sum(len(c["episode2"]) for c in cards.values())
            or len(panel_map) != 300 or panel_map.keys() != digests.keys()):
        raise ValueError("Invalid location catalogue or ambiguous board mapping")
    return cards, panel_map, digests


# Limit future matches to clear place names. An ambiguous route, generic
# office, unnamed house or two-location phone scene gets no inferred set.
_ALIASES = {
    "home-kitchen": r"(?:zero(?:'s)?|paloma(?: street)?|family|home) kitchen|kitchen (?:at|in) (?:zero's|the paloma) (?:home|house)",
    "home-garage": r"(?:zero(?:'s)?|paloma(?: street)?) garage",
    "home-hall": r"(?:zero(?:'s)?|paloma(?: street)?) (?:dark )?hall(?:way)?",
    "home-bedroom": r"(?:zero(?:'s)?|paloma(?: street)?) bedroom",
    "home-street": r"paloma street (?:house exterior|driveway)|outside zero's (?:house|home)",
    "city": r"agua limpia (?:skyline|cityscape|panorama)",
    "tower": r"(?:dry|rusted|rusty|old town) water tower",
    "road": r"old route (?:9|nine) (?:roadway|at night|drive)",
    "pies": r"sunday table (?:pies|flagship|cafe|café|pie case)",
    "bank-desk": r"(?:cordero(?:'s)?|bank) (?:back[ -]office|analyst floor)|zero's (?:old )?(?:bank )?cubicle",
    "bank-lobby": r"(?:cordero(?:'s)?|bank) (?:mosaic |front |lamb[ -]mosaic )?lobby",
    "bank-corridor": r"(?:cordero(?:'s)?|bank) (?:back[ -]office )?(?:corridor|aisle)",
    "bank-glass": r"boris(?:'s)? glass office",
    "bank-parking": r"(?:cordero(?:'s)?|bank) (?:parking lot|car park)",
    "gray-sedan": r"gray's (?:black )?sedan",
    "zero-sedan": r"zero's (?:old )?(?:beige )?sedan",
    "school": r"paloma school",
    "trail-office": r"ellis(?:'s|')? (?:trail )?(?:desk|office)|trail (?:bullpen|office)",
    "trail-interview": r"trail (?:hq )?interview (?:room|office)",
    "trail-corridor": r"trail corridor",
    "trail-steps": r"(?:covered )?trail steps",
    "trail-stop": r"(?:bus |sheltered )?(?:stop|shelter) (?:opposite|across from) trail",
    "trail-landing": r"trail (?:stair landing|half landing|stairwell)",
    "trail-facade": r"(?:outside|exterior of) trail (?:hq|headquarters)|trail facade",
    "laundry": r"inside la burbuja|la burbuja (?:coin laundry|interior|laundromat)",
    "laundry-bench": r"(?:bench outside|outside bench at) (?:the laundromat|la burbuja)",
    "sandline": r"service lane outside (?:the )?sandline|sandline service lane",
    "night-day": r"night (?:&|and) day legal",
    "donuts": r"round the clock donuts",
    "title-town": r"title town",
    "dust-stop": r"dust[ -]wall truck stop",
    "buzzard-flats": r"buzzard flats",
    "mesa-roja": r"mesa roja overlook",
    "old-town": r"don marco's courtyard",
    "sage-hills": r"(?:ellis and diana's|sage hills) backyard",
    "trail-van": r"trail(?:'s)? command van",
    "drive-in": r"double feature drive[ -]in",
    "arroyo-bridge": r"arroyo bridge",
    "silver-wash": r"silver wash trailer park",
    "quick-cactus": r"quick cactus",
    "golden-spur": r"golden spur pool hall",
    "bank-compliance": r"cordero(?:'s)? (?:fourth[ -]floor |4th[ -]floor )?(?:glass )?compliance office",
    "adrian-office": r"adrian(?:'s)? (?:failing )?(?:office|company)",
    "gray-house": r"gray's (?:dining room|house)",
    "bakery": r"sunday table central bakery",
    "dispatch": r"sandline dispatch tower",
    "rio-seco": r"rio seco(?: state correctional)? visiting room",
    "spring": r"the spring (?:tower|penthouse)",
    "court": r"agua limpia county courthouse",
    "san-ceniza": r"san ceniza salt flats|hacienda ceniza",
    "university": r"mesa roja state university",
    "sun-haven": r"sun haven",
    "cordero-square": r"cordero square exterior",
    "wash": r"the wash \(the dry arroyo\)",
    "apartment-steps": r"max's apartment steps",
    "bus-shelter": r"neighborhood bus shelter",
}


def _lookup(spec):
    if not isinstance(spec, dict):
        return []
    if "location_id" in spec:
        key = spec["location_id"]
        return [key] if isinstance(key, str) and key in _load()[0] else []
    text = spec.get("set")
    if not isinstance(text, str) or not text:
        return []
    key = " ".join(text.lower().replace("’", "'").split())
    cards, _, _ = _load()
    return [loc for loc, expr in _ALIASES.items()
            if loc in cards and re.search(r"\b(?:" + expr + r")\b", key)]


def resolve(board, panel):
    """Return one verified location id or an empty string. Never infer from a speaker alone."""
    if not isinstance(board, dict) or not isinstance(panel, dict):
        return ""
    if board.get("episode") == 2:
        _, mapping, hashes = _load()
        fields = [board.get("episode"), board.get("scene"), board.get("set"),
                  panel.get("id"), panel.get("still")]
        if not isinstance(fields[3], str) or fields[3] not in mapping:
            return ""
        if type(fields[1]) is not int or not all(isinstance(s, str) for s in fields[2:]):
            return ""
        raw = json.dumps(fields, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        if hashlib.sha256(raw).hexdigest() != hashes[fields[3]]:
            return ""
        return mapping[fields[3]]
    if type(board.get("episode")) is not int or board["episode"] <= 2:
        return ""
    if not isinstance(board.get("set"), str) or re.search(
            r"\b(?:intercut|alternat\w*|crosscut|split screen|between)\b", board["set"], re.I):
        return ""
    names = _lookup(board)
    return names[0] if len(names) == 1 else ""


# EP02 cue sheets express a relation, not a list of objects to add.
_EP2 = {
    "home-kitchen": "Keep the diagonal scratch fixed to the wood grain. The master has blinds left and doorway right. Reverse views preserve world positions.",
    "home-hall": "The unlit bedroom lies along the narrow passage from the kitchen. Keep the distant doorway dark.",
    "trail-office": "Preserve the line from desk to visitor chair. Let the cold desk light fall off into the empty office.",
    "trail-corridor": "The waiting side of the frosted pane is the corridor. Keep the unseen room diffuse.",
    "trail-interview": "Maintain the table axis and inward-opening door. Keep the visitor opposite Ellis in cool office light.",
    "sandline": "The lane is outside the fence. Maintain the passenger-side seam and the rear-to-front travel of the visitor.",
    "laundry": "Keep the indoor bench facing the washer row and a separate reflection in each curved door.",
    "trail-steps": "The rail climbs to the dry strip under the awning. Keep the rain on the exposed side.",
    "bus-shelter": "Retain the curb line, scuffed acrylic and empty lane in thin morning sun.",
    "trail-landing": "Preserve the turn between stair flights and the green interior light on the rail side.",
    "laundry-bench": "The exterior bench faces the street. The crack in the window putty marks its right end.",
    "trail-stop": "The lit office is across the street. Its doubled reflection belongs on the shelter glass.",
    "apartment-steps": "Keep the chipped step at pavement level and the source of the cold light high above it.",
}
_SHOT = {
    "L034": "Preserve both contact points. The boot rests on the crossbar. Leave uninterrupted foreground tile under the full chair foot.",
    "L035": "Show tile below the chair feet and the boot, with the chair opposite the desk. Use the office’s cold dawn light only.",
    "L288": "Look toward the dark, empty bedroom from the kitchen. A remembered voice adds no figure.",
}


# The outline contains both ends of each phone call. Its full text belongs
# to the scene board, never to a single frame on the other end of the line.
# Keep the exact approved axis as a second guard alongside resolve()'s
# episode / scene / set / panel / still fingerprint.
_AXES = {
    2: "Keep the cold office and warm kitchen on opposite eyelines.",
    3: "Stay on one side of the table. Cup and pocket carry the reversal.",
    9: "Keep her kitchen warm and his landing green, eyelines opposed.",
    14: "Contrast the cold steps with the warm hall. Everyday phones.",
    15: "Kitchen at 3 a.m. Only Eva present. The screen stays hidden until L298.",
}


class _Side(NamedTuple):
    setting: str
    axis: str
    cue: str
    actor: str


_SIDES = {
    (2, "trail-office"): _Side(
        "Day 3, dawn, TRAIL office only. Cold desk light falls off into the otherwise empty office.",
        "Hold the line from the desk to the empty visitor chair. Keep any answering look on this side of the call.",
        "TRAIL office only. Cold desk light, cool falloff along the desk-to-visitor-chair axis.",
        "ELLIS"),
    (2, "home-kitchen"): _Side(
        "Day 3, dawn, kitchen only. Amber edge light and silver blind stripes cross the scratched dark wood.",
        "Keep the chair at the table and the sightline to the empty hall clear. Preserve the reverse eyeline on the call.",
        "Kitchen only. Amber dawn edge and silver blind stripes at the scratched table, the hall beyond.",
        "ZERO"),
    (3, "trail-corridor"): _Side(
        "Day 3, morning, TRAIL corridor side of the frosted door. Cool fluorescent light across the glass.",
        "Stay outside the pane looking toward the threshold. The door opens inward.",
        "TRAIL corridor side only. Cool reflection on the frosted door, with the space beyond it diffuse.",
        "ZERO"),
    (9, "home-kitchen"): _Side(
        "Day 4, early afternoon, kitchen only. Soft cloud light on warm wood.",
        "The stove is one step from the table. Preserve the reverse eyeline and the exact hand positions in this beat.",
        "Kitchen only. Warm wood in soft afternoon cloud light. Keep the stove one step from the table.",
        "EVA"),
    (9, "trail-landing"): _Side(
        "Day 4, early afternoon, TRAIL stairwell only. Greenish interior light catches the brass rail.",
        "Keep the open rail facing the wall at the turn between flights. Follow this beat's shift of weight.",
        "TRAIL half landing only. Greenish stairwell light, brass rail opposite the wall between flights.",
        "ELLIS"),
    (14, "home-hall"): _Side(
        "Late Day 4, near midnight, dark hallway at home only. Amber night-light spill beside the unlit bedroom.",
        "Keep the wall beside the bedroom doorway. Everyday phone only if shown.",
        "Home hallway only. Amber night-light grazes the wall beside the dark bedroom doorway.",
        "ZERO"),
    (14, "apartment-steps"): _Side(
        "Late Day 4, near midnight, exterior apartment steps only. Cold light from the high landing bulb falls down the concrete.",
        "Preserve the line from the pavement up to the landing. Everyday phone only if shown.",
        "Apartment steps only. Cold landing light falls from above toward the bottom concrete tread.",
        "MAX"),
    (15, "home-hall"): _Side(
        "Day 5, 3 a.m., empty hallway. Pale spill near the threshold fades before the dark bedroom doorway.",
        "Hold the standing reverse eyeline down the passage. The remembered line is sound only. Keep the screen out of frame.",
        "Empty hallway only. Pale spill fades toward the dark bedroom doorway. The remembered voice stays offscreen.",
        ""),
}

# S14 / beats 1, 2 and 5 precede the switch. The outline explicitly places
# the switch at beat 7. Beat 20 reprises the opening pavement angle, empty.
_STEPS = _SIDES[14, "apartment-steps"]
_BEFORE_LIGHT = _STEPS._replace(
    setting="Late Day 4, near midnight, exterior apartment steps only. Dim street spill at the bottom tread. The landing bulb is still off.",
    cue="Apartment steps only. Dim street spill at the bottom tread. The landing bulb is still off.")
_STEPS_BY_SHOT = {
    "L261": _BEFORE_LIGHT, "L262": _BEFORE_LIGHT, "L265": _BEFORE_LIGHT,
    "L267": _STEPS._replace(
        setting="Late Day 4, near midnight, exterior apartment steps only. The high landing bulb just switched on, throwing cold light down the concrete.",
        cue="Apartment steps only. First instant of cold light from the high landing bulb across the concrete."),
    "L278": _STEPS._replace(
        setting="Late Day 4, near midnight, exterior apartment steps only. Dim street spill below, cold landing light above.",
        cue="Apartment steps only. From the pavement, preserve the climb from street spill into cold landing light."),
    "L280": _STEPS._replace(
        axis="Match the opening pavement angle. Leave the bottom step empty and hold on the worn chip.",
        cue="Empty apartment steps only. Match the opening angle from the pavement. Cold landing light catches the worn chip.",
        actor=""),
}
_OBJECT_ONLY = {"L023", "L028", "L162", "L280", "L288"}
_DETAIL_ONLY = {"L021", "L025", "L030", "L034", "L167", "L173", "L176", "L263", "L268", "L270"}


def _side(board, panel):
    if not isinstance(board, dict) or board.get("episode") != 2:
        return None
    scene = board.get("scene")
    if type(scene) is not int or scene not in _AXES or board.get("axis") != _AXES[scene]:
        return None
    key = resolve(board, panel)
    side = _SIDES.get((scene, key))
    if not side:
        return None
    pid = panel["id"]
    if key == "apartment-steps":
        side = _STEPS_BY_SHOT.get(pid, side)
    # A revised cast or insert must keep its own direction. Never select
    # a location by actor, especially for offscreen and remembered speech.
    visible = [] if pid in _OBJECT_ONLY or pid in _DETAIL_ONLY else [side.actor]
    detail = [side.actor] if pid in _DETAIL_ONLY else []
    if panel.get("visible") != visible or panel.get("detail") != detail or panel.get("portrait") != []:
        return None
    if key == "trail-office" and visible:
        # Unlike the tie, the open collar appears only in the scene set.
        return side._replace(setting=side.setting + " Keep the blue collar open where visible.")
    if pid in {"L023", "L028", "L162"}:
        return side._replace(axis="Stay at the surface in the approved insert. Preserve placement without adding hands or a second view.")
    return side


def setting(board, panel):
    """Return one verified side for a new brief, otherwise the original set verbatim."""
    side = _side(board, panel)
    if side:
        return side.setting
    return board.get("set", "") if isinstance(board, dict) else ""


def side_cue(board, panel):
    """Short placement and light hint for newly staged retries, never a rewrite of a lock."""
    side = _side(board, panel)
    return side.cue if side else ""


def blocking(board, panel):
    """Disambiguate inherited summary axes for uncommitted fresh briefs only."""
    original = board.get("axis", "") if isinstance(board, dict) else ""
    if not isinstance(board, dict) or board.get("episode") != 2:
        return original
    side = _side(board, panel)
    if side:
        return side.axis
    current = resolve(board, panel)
    if current == "sandline" and original == "Keep Vincent behind the glass. Track real left and right on Zero.":
        return "Preserve the closed passenger window and lane-side action. Track anatomical left and right on Zero."
    if current == "trail-stop" and original == "Return to the glass and the railing in colder dusk light.":
        return "Keep the open curb opposite the shelter bench. The lit TRAIL window is across the street."
    return original


def shot_note(board, panel):
    """One bounded cue for the visible set only. No fallback to a different episode."""
    key = resolve(board, panel)
    if not key:
        return ""
    if board["episode"] == 2:
        note = _SHOT.get(panel["id"], _EP2[key])
        if board["scene"] == 2 and key == "home-kitchen":
            note = "Warm kitchen side only. Hold the diagonal scratch in the same orientation under silver blind stripes."
        elif board["scene"] == 9 and key == "home-kitchen":
            note = "Kitchen side only. Preserve the tabletop axis and soft cloud light at home."
        elif key == "apartment-steps" and _side(board, panel) is _BEFORE_LIGHT:
            note = "Keep the chipped step at pavement level. The landing above is still dark."
    else:
        card = _load()[0][key]
        # Use the stable set label only. A future return may change dressing or light.
        note = f"Match the established geometry of {card['title']} from the same camera side. Use this scene’s own time and dressing."
    return "Location continuity (only where visible): " + note


def scene_note(spec):
    """Optional planning note. A matched name permits suggestions, never a new plot event."""
    keys = _lookup(spec)
    if not keys or len(keys) > 2:
        return ""
    cards = _load()[0]
    items = []
    for key in keys:
        card = cards[key]
        items.append(card["title"] + " · " + card["axis"])
    head = "Possible camera geography. Script, cast, time and props take priority. Keep separate sets apart. "
    return head + " ".join(items) if len(head + " ".join(items)) <= 640 else ""

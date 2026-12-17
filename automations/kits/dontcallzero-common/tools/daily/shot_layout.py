"""One-frame production view of a signed storyboard. Never the authority for acceptance."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path
import re

import director
from shot_focus import local_light, scene_evidence, continuity, prop_state
from daily import Waiting, read, sha

VERSION = "dcz-layout-1"
CATALOG = Path(__file__).with_name("ep02_layout.json")
CATALOG_HASH = "aa60401032617581ddd8f9c07dfefb872caa5b9f4eb386f44781402851b76acc"
INTRO = "Use only ChatGPT image generation in this chat. One full-bleed native 16:9 horizontal cinematic still, maximum native resolution (1672x941 or larger). No code."
ART = ("Don't Call Zero, original hand-inked graphic novel crime drama. Realistic proportions, clean confident dark contours, angular painterly cel shading, tactile cloth, readable charcoal shadows, subtle print grain. Let the local light govern the color of every highlight. "
       "One focal point. Full bleed to every edge. No legible writing, digits, logo, captions, watermarks, borders, panels or extra props.")
# Only the photographed set. Clothes come from the stage of the story and only
# the actors in this crop. Intercuts are already separated by location_boards.
LIGHT = {
    1:"Kitchen at dawn. Silver blind stripes and amber rim light on scratched dark wood. In master, blinds left and door right.",
    3:"TRAIL interview office, cool morning fluorescent light, frosted glass. Preserve the side of the table when in view.",
    4:"Sandline service lane outside the fence at blue dusk. Amber yard lamps. Keep the passenger window shut.",
    5:"Night kitchen. Warm pendant over scratched dark wood. Receipt box and envelope stay in its light wherever in view.",
    6:"Laundromat, blue morning daylight on chrome and intermittent fluorescent light. Distinct reflections in separate doors.",
    7:"Covered TRAIL steps, flat winter morning light. Brass rail, wet glass and a dry strip under the awning.",
    8:"Late morning bus shelter. Thin sunlight, scuffed acrylic, bare curb along an empty lane.",
    10:"Afternoon bench outside the laundromat, weak sun and rippled washer reflections.",
    11:"Sheltered stop opposite TRAIL, sodium light and last gray daylight at dusk.",
    12:"Evening kitchen, amber pendant, two dinner places. Laptop display turned away from camera.",
    13:"Kitchen late at night. Low counter light, dark table beyond. Hallway stays dark.",
    15:"Kitchen at 3 a.m. Blue appliance light on scratched dark wood and pale hall spill.",
}

def fingerprint(obj):
    raw=json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
    return hashlib.sha256(raw).hexdigest()

@lru_cache(maxsize=1)
def catalogue():
    data=read(CATALOG)
    if (fingerprint(data)!=CATALOG_HASH or len(data["notes"])!=300
            or data["landmarks"].keys()!=data["notes"].keys() or len(data["boards"])!=15):
        raise Waiting("Shot layout catalogue needs verification")
    return data

def camera(board,panel):
    if board["episode"]==2:
        key=panel["id"]
        pack=catalogue()
        if (pack["boards"].get(str(board["scene"]))!=fingerprint(board)
                or not director.sets.resolve(board,panel) or panel not in board["panels"]):
            raise Waiting(key+" changed scene or shot layout")
        return pack["notes"][key]
    return panel.get("layout","")

def lighting(board,panel):
    n=board["scene"]
    pid=panel["id"]
    if board["episode"]!=2:
        return director.sets.setting(board,panel)
    if director.sets.side_cue(board,panel):
        return director.sets.setting(board,panel)
    if pid in ("L259","L260"):
        return "Counter lamp off. Only pale hallway spill reaches the unlit kitchen."
    if pid=="L215":
        return "Straight down onto horizontal wooden seat slats. A warm sodium pool falls across the book, cool dusk shadows in the slat gaps. Wood fills all four edges. No horizon."
    if n==11:
        return "Sodium lamp at dusk. Cold gray ambient light, warm edges on the street side."
    if pid=="L045":
        return "Cool office fluorescent light on dull felt."
    if pid=="L069":
        return "Sandline fence against blue dusk. Amber points of light beyond it."
    if pid in {"L085","L086","L088","L091","L092","L095"}:
        return "Warm kitchen pendant at night. Keep the background soft and uncluttered."
    if pid in {"L101","L103","L113","L119"}:
        return "Indoor laundromat, blue morning on chrome under cool overhead light."
    if pid=="L222":
        return "Warm pendant light from the evening kitchen. Jacket hanging empty."
    if pid=="L281":
        return "Blue appliance glow at 3 a.m. Plain dial. Only the two clock pointers."
    if pid=="L094":
        return "Night kitchen, spill from a warm pendant on the sink."
    if pid in ("L090","L096","L100"):
        return "Warm kitchen pendant at night, scratched dark tabletop."
    if n==15:
        return LIGHT[n]+(" Cool glow from the laptop." if pid>="L295" else "")
    return LIGHT[n]

def wardrobe(board,panel,actor):
    outfit=board["wardrobe"][actor]
    if board["episode"]==2 and actor=="ELLIS" and board["scene"] in (2,3,9):
        return ("Light blue shirt fabric visible from both shoulders down both sleeves. "
                "Slightly loose gray tie. Shirtsleeves only, no outer layer."
                +(" Open collar." if board["scene"]==2 else ""))
    if board["episode"]==2:
        if actor=="ELLIS" and board["scene"]==7:
            return "Unbuttoned coat open over visibly light BLUE collar and cuffs, slightly loose gray tie."
        if actor=="MAX" and board["scene"]==8:
            return "Faded olive bomber zipped up to the neck with a continuous closed center seam. Work trousers."
        if actor=="EVA" and board["scene"]==9:
            return "Soft knitted house sweater. Sleeves rolled back above both wrists."
    if board["episode"]!=2 or actor!="ZERO":
        return outfit
    name=panel["id"]
    if board["scene"] in (3,4):
        outfit="Dark office jacket over creased olive button-front shirt with buttoned cuffs."
        if name in {"L052","L054","L059","L078","L079"}:
            outfit+=" Drive inside his own RIGHT pocket. Only the exposed edge if called for."
    if board["scene"]==5:
        outfit="Creased olive work shirt, buttoned cuffs, dried tea spot on near cuff. Shirtsleeves."
        if name<"L086":
            outfit+=" Dark jacket carried over forearm."
        elif name=="L086":
            outfit+=" Jacket being draped on chair."
        else:
            outfit+=" Jacket stays on his chair outside the action unless in view."
    return outfit

def crop_identity(board,panel,name,original):
    # A conditional ring description is a strong positive cue even when
    # only a right thumb should be visible. Specify the actual exposed area.
    if board['episode']!=2:
        return original
    n=panel['id']
    if (name=='ZERO' and n in {'L052','L078','L157','L255'}) or (name=='EVA' and n in {'L167','L173','L176','L285','L292'}):
        side='her' if name=='EVA' else 'his'
        return 'Adult. Only '+side+' bare RIGHT hand within this crop. All fingers bare, plain skin.'
    if name=='ELLIS' and board['scene']==11 and name in panel['visible']:
        # A cropped portrait can hide the crown. Describe the canonical hair
        # silhouette explicitly without importing the sheet's mouth prop.
        if n=='L204':
            return 'Near edge only: stocky shoulder, stout neck, dark razor stubble ending just above his ear. Face away.'
        return ('Stocky, 46, broad jowls, dense dark moustache. Deeply receded temples. '
                'Scalp visible through dark millimeter stubble, flat to the crown, bare behind ears. Empty lips.')
    if name=='ADELA' and n=='L206':
        return 'Only a soft edge of plum scarf at far right. Head entirely beyond the frame.'
    if name=='ADELA' and n in ('L122','L139'):
        return 'Older woman. Single gold band at the base of her LEFT ring finger beside her little finger.'
    return original

def cast(board,panel,anchors):
    live=panel["visible"]
    detail=panel["detail"]
    inset=panel["portrait"]
    order=list(dict.fromkeys(live+inset))
    info=[]
    if live:
        info.append("Only on-camera cast (within stated crop): "+", ".join(live)+". Everyone else beyond the lens.")
    if detail:
        info.append("Only the specified body detail of "+", ".join(detail)+". No face or figure for this role.")
    if inset:
        info.append("Only a printed or on-screen likeness of "+", ".join(inset)+", never physically in the scene.")
    if not order and not detail:
        info.append("Empty insert. No people or body parts.")
    if order:
        info.append("Illustrated likeness order: "+", ".join(order)+". Use only facial structure, hair and age. Re-light each face entirely for this shot. Pose, clothes and surroundings come from the scene.")

    for name in dict.fromkeys(live+detail):
        identity=director.IDENTITY.get(name,"")
        if name=="ELLIS":
            identity="Likeness from the expression portraits only. Mid-forties, close-cropped receding dark hair and dense dark moustache."
            if board['episode']==2:
                identity+=" Mouth unobstructed, nothing between his lips."
            else:
                identity+=" Use the exact prop state shown in this beat, not the pose in the portraits."
        if name in detail:
            identity={"ZERO":"Adult male. Single slim gold band on his anatomical LEFT ring finger only if visible.",
                      "EVA":"Adult female. Thin gold band on her anatomical LEFT ring finger only if visible.",
                      "VINCENT":"Gold ring on right little finger when visible.",
                      "ADELA":"Older woman's hand."}.get(name,"Adult, isolated detail.")

        identity=crop_identity(board,panel,name,identity)
        info.append(f"{name} {identity} Wardrobe where visible: "+wardrobe(board,panel,name))
    if anchors:
        info.append("Last reference is approved for continuity of shared objects and set. Keep their shapes, materials and handedness. Use the specified camera, crop, cast and moment.")
    return info

# Corrective suggestions sometimes ask for continuity props from outside the
# locked crop. Keep the failed gate and replace only the conflicting sentence.
_CONFLICTS={
    "L215": ((r"glass|frontage|street|office|reflection|opening|sign|window","Vertical overhead close insert. Unmarked wooden seat slats and the open book with its pencil fill the entire canvas."),),
    "L168": ((r"(?:empty|lower|remove|hide|uncalled-for|unrequested).*(?:phone|left hand)|(?:phone|left hand).*(?:hip|empty)","Keep the everyday phone snug to her left ear. Her bare right palm presses the overturned bill."),),
    "L016": ((r"scratch.*(?:strip|band)","Keep the full diagonal scratch on the far half of the tabletop near her hands."),),
    "L081": ((r"just above the subtitle (?:strip|band)","Scratch runs diagonally at half height, with both ends just in front of the box."),),
    "L167": ((r"ring|wedding|jewel|left hand|left thumb","Only her bare right thumb lifts the corner of the bill. Plain skin on every finger."),),
    "L173": ((r"ring|wedding|band|jewel","Right hand only, plain skin on every finger."),),
    "L176": ((r"ring|wedding|jewel|left hand","Right hand only, plain skin on every finger."),),
    "L102": ((r"just above the subtitle (?:strip|band)","Keep the trousered knee in contact with steel at half height, floor clearly below."),),
    "L126": ((r"legible|readable (?:address|name)","Show the page edge and grip. Keep the written face turned away."),),
    "L141": ((r"hood","Maroon underlayer at collar only. Faded olive bomber zipped shut."),),
    "L147": ((r"just above the subtitle (?:strip|band)","Let the shadow project past the visible joint onto the next slab, its leading edge at mid-height."),),
    "L092": ((r"box|envelope|receipt|tabletop","Frame tightly from sweater to face, counter and papers entirely outside the crop."),),
    "L027": (
        (r"resting|rest .+hand|right (?:hand|cuff)|foreground (?:right )?cuff|raised left cuff|entire hand",
         "Keep the resting hand outside the crop. Only the grip at his ear is visible. Preserve the tea stain beside the near cuff button where visible."),),
    "L042": ((r"mug|cup|tabletop","Frame the sugar directly over the blue cuff, high against his shirt."),),
    "L045": ((r"mug|cup|tabletop","Nothing on the felt except the pinned print and old pinholes."),),
    "L051": ((r"mug|cup|hand|tabletop","Keep his lips empty, cool overhead light on face and loose tie. Frame down to the shirt only."),),
    "L061": ((r"USB|drive|clip","The right pocket conceals its contents. Keep both pocket exteriors plain."),),
    "L082": ((r"counter|fruit bowl|canisters","Only the plane of the wood, envelope and receipt box."),),
    "L084": ((r"chair|jacket|Zero","Only Eva in this reverse. Her gaze goes off camera."),),
}
# Conflicts observed in older reviews. Carry corrections about framing but
# do not import a wrong count or hand into the next directing pass.
for _cut in ('L299','L300'):
    _CONFLICTS[_cut]=((r'48|forty.eight|eight icons|and 8|row of 8|[0-9]+ icons|five rows',
                      'Keep exactly 47 icons on the phone: 10, 10, 10, 10, then 7 at left.'),)
for _cut in ('L263','L264','L266','L273','L279'):
    _CONFLICTS[_cut]=((r'ring|band|left hand|left thumb|left cheek|left ear',
                      'His bare right hand alone holds this phone, with all fingers plain.'),)
_CONFLICTS['L270']=((r'creased|crease|pressed|shut|closed','The empty mouth is open just before the thumb presses the crease.'),)
_CONFLICTS['L228']=((r'between.{0,14}hands|both hands|his hands','Only his two right fingertips push the coaster under one lifted corner.'),)
_CONFLICTS['L041']=((r'left (?:hand|finger|palm|wrist)|ring finger|gold band','Keep his other hand naturally in his left trouser pocket.'),)
_CONFLICTS['L054']=((r'ring finger|gold band|left hand|hand at his chin|chin hand|hand on his chin',
                      'Both hands rest low in his lap behind the desk. Keep his elbow visibly tight to his side above the pocket.'),)
_CONFLICTS['L044']=(
    (r'left (?:hand|fingers?|palm|wrist|ring)|ring finger|gold band',
     'Zero curls his bare right hand over the chair with his left naturally screened behind it.'),
    (r'hinges?|lever|door handle|frosted inset',
     'The open frosted door is immediately behind the camera at the threshold.'),
)
_CONFLICTS['L290']=((r'screen left|thumb on the upper edge|fingers point across|at lid height',
                     'Hand reaches toward the far end of the laptop, fingers fanned toward the lens.'),)
# The photographed lid is identified in L253–255. A previous correction
# mistakenly asked for a wooden box under it. Preserve other feedback.
for _cut in ('L255','L256','L257'):
    _CONFLICTS[_cut]=((r'box|wooden lid|slab|wood lid|wooden case',
                      'Show the thin closed laptop with a black seam between its lid and base.'),)
def reconcile_feedback(name,text):
    if not text or name not in _CONFLICTS:
        return text
    parts=[]
    for sentence in re.split(r"(?<=[.!?])\s+",text):
        for pattern,replacement in _CONFLICTS[name]:
            if re.search(r"\b(?:"+pattern+r")\b",sentence,re.I):
                sentence=replacement
                break
        if sentence not in parts:
            parts.append(sentence)
    return " ".join(parts)


def consistent_note(name,text):
    # Protect the revision marker when replacing a conflicting sentence.
    tag,sep,tail=text.partition(": ")
    if sep and tag.startswith("Staging refinement "):
        return tag+sep+reconcile_feedback(name,tail)
    return reconcile_feedback(name,text)

def set_axis(board,panel):
    """Keep the geometry that is relevant to this view, without populating
    an insert with the rest of the cast or a room on the other end of a call.
    """
    if board['episode']!=2 or not panel['visible']:
        return ''
    scene=board['scene']
    key=panel['id']
    blocking=director.sets.blocking(board,panel)
    if scene==9 and 'ELLIS' in panel['visible']:
        if key in {'L165','L175'}:
            return 'Maintain the open side opposite the wall when in view.'
        return ('At the bend the open stair void and the solid wall face each other. '
                'Brass rail on slim vertical posts over open air, opposite the wall.')
    if scene==9 and 'EVA' in panel['visible'] and key in {'L161','L168'}:
        return 'The stove is one step behind her. Standing hip height matches the far table edge.'
    if scene==11 and key in {'L204','L207','L208','L210'}:
        return 'Frame the entire crown with a clear sliver of air above, while preserving the near shoulder crop if present.'
    if scene==2 and key=='L040':
        return ('Keep his whole crown below the lintel. Yellow loop drops from the closed clamshell in his right fist. '
                'Thumb across the near face. Fingers curl around the far side. Left hand braces the chair.')
    if scene==2 and 'ZERO' in panel['visible'] and key in {'L036','L038'}:
        return ('Dark empty hallway directly behind his head. Open clamshell in profile at ear: '
                'two leaves bent around a hinge at cheek level. '
                + ('See chair back, both shoulders and upper back. Sleeve runs up from behind shoulder, wrist high.'
                   if key=='L036' else 'Look across his raised near thigh toward the soft hall opening.'))
    if scene==2 and 'ELLIS' in panel['visible'] and key in {'L029','L031','L035','L039'}:
        return 'The visitor chair is directly opposite the desk, on the line of his gaze.'
    if scene==4 and 'glass' in panel['still']:
        return 'Preserve the closed passenger window and lane-side action.'
    if scene==7 and ('awning' in panel['still'] or 'rail' in panel['still']):
        return 'Rail slopes up to the dry landing. Rain outside the awning only.'
    if scene==8 and len(panel['visible'])>1 and 'wide' in panel['still'].lower():
        return 'Both men on the curb. Preserve the empty lane.'
    if scene in {11,14} and 'wide' in panel['still'].lower():
        return blocking
    return ''

def material_axis(board,panel):
    """Carry one relevant set landmark into a partial or empty view.

    Resolve against the verified side before testing the actual framing. An
    insert cannot inherit a person or a set from the other end of a call.
    Do not place an offscreen landmark just to demonstrate continuity.
    """
    if board['episode']!=2:
        return ''
    site=director.sets.resolve(board,panel)
    text=panel['still'].lower()
    key=panel['id']
    if site=='laundry-bench' and key=='L190':
        return 'At the lower putty seam of the wire glass ink the fine crack above the rounded right end of the bench.'
    if site=='laundry-bench' and re.search(r'wired glass|slat|bench|window',text):
        return 'Where the bench’s right end is visible, the putty in the window just above has one fine crack.'
    if site=='trail-stop' and key!='L215':
        return 'Only on visible shelter glass, draw a doubled reflection of one office window: two overlapping amber rectangles with crossbars, the fainter one shifted a finger width to the right.'
    if site=='bus-shelter' and re.search(r'glass|reflect|acrylic|curb|lane',text):
        return 'Scuffed acrylic beside the curb. Keep the exposed lane empty.'
    if site=='laundry' and re.search(r'row of|doors|bench|washer row',text):
        return 'Bench opposite washer row. Each curved door catches its own separate reflection.'
    if site=='apartment-steps' and re.search(r'tread|pavement|bottom step|concrete',text):
        return 'The lowest step is chipped where it meets the pavement.'
    # Table coverage in the reverse phone shots and at supper. Keep the
    # landmark conditional. Never prompt for wood in isolated sink inserts,
    # wall details or tight face reactions, even in the same kitchen.
    if site=='home-kitchen' and key in {
        'L004','L006','L009','L017','L025','L027','L036','L038','L086','L090',
        'L095','L097','L098','L099','L100','L221','L223','L224','L225','L227',
        'L228','L230','L232','L233','L234','L235','L238','L239','L249','L251',
        'L255','L256','L257','L285','L286','L287','L289','L290','L291','L292',
        'L296','L297','L300'}:
        if key not in {'L017','L025','L285','L289','L300'}:
            return 'Only if tabletop wood is exposed, keep its fine diagonal scratch sharp, both ends high in frame.'
        return 'A fine diagonal scratch runs through the exposed tabletop grain, clear at mid-height.'
    if site=='home-hall' and re.search(r'bedroom|doorway',text):
        return 'Keep the distant bedroom doorway dark wherever visible in this passage.'
    if site=='trail-interview' and 'door' in text:
        return 'Keep the inward door swing where the hinges are visible.'
    if site=='trail-corridor' and re.search(r'glass|pane',text):
        return 'The waiting side of the frosted pane is the corridor. The other room stays diffuse.'
    return ''

def compose(board,panel,anchors,brief,feedback):
    note=camera(board,panel)
    if not note:
        return ""
    frame="Cinematic frame: "+panel["still"]
    if frame not in brief.splitlines():
        raise Waiting(panel["id"]+" source frame changed")
    rows=[INTRO,"Freeze this single instant. "+note,frame]
    if re.search(r"\bbottom of (?:the )?frame\b",frame,re.I):
        rows[0]+=" Compose two depths in one uninterrupted picture: a smaller action area high in the scene, deep natural foreground below."
        rows.append("Here the story frame ends at mid-height. Place the lowest action above the quiet foreground.")
    if board["episode"]==2 and scene_evidence(board,panel):
        rows.append("Story evidence: "+scene_evidence(board,panel))
    if board["episode"]!=2:
        rows.append("Blocking context within this crop only: "+director.sets.blocking(board,panel))
        if panel["why"]!=board["turn"]:
            rows.append("Director focus within this crop: "+panel["why"])
    shared=continuity(board,panel)
    if shared:
        current=re.sub(r"(?:, as established| as in|, from| until the end of the call).*$","",shared)
        current=re.sub(r"established at L164 and still active in L177 and L180", "without interruption",current)
        rows.append("Continuing action in this crop: "+current.rstrip(".")+".")
    if (board['episode']==2 and board['scene'] in {1,2,5} and panel['id']!='L019'
            and 'ZERO' in panel['visible']+panel['detail'] and 'tea' in board['wardrobe']['ZERO'].lower()):
        rows.append("Near cuff in view: one distinct rust-brown dried tea stain with a darker tide line immediately above the button.")
    if state:=prop_state(board,panel):
        rows.append("Object state where in frame: "+state)
    if axis:=set_axis(board,panel):
        rows.append("Geography within this crop: "+axis)
    contract=local_light(board,panel)
    if contract:
        rows[0]+=" Color script: "+contract
    if board['episode']==2 and panel['id']=='L179':
        rows.append("View between two foreground posts from his right side, looking slightly down. He faces screen right. Phone against the visible ear. See the far hand high on the front of his thigh. Include both trouser knees below.")
    if board['episode']==2 and panel['id']=='L171':
        rows.append("Wall just behind the lens. His body obscures the middle of the rail. Brass only beyond his far elbow, open stairwell behind him.")
    if board["episode"]==2 and board["scene"]==9 and "ELLIS" in panel["visible"]:
        rows.append("Slim flat pocket mobile in his RIGHT hand, no cord. Keep the phone wrist near the jaw, only blue sleeve below it.")
    if board["episode"]==2:
        surface=catalogue()['surfaces'].get(panel['id'])
        if surface:
            rows.append("Surface detail inside this view only: "+surface)
    if board['episode']==2 and panel['id'] in {'L164','L166','L168','L177','L180'}:
        rows.append("Keep the full grip and wrist high beside Eva's cheek. One slim band at the very base of her left ring finger beside her pinky. Bare right hand.")
    if board['episode']==2 and panel['id'] in {'L026','L037'}:
        rows.append("Receiver at his right ear. The coiled cord curves behind the raised forearm at chest height, hidden below.")
    if board['episode']==2 and panel['id'] in {'L016','L164','L177','L239','L242','L283','L289','L296'}:
        rows.append("Keep a true side view of Eva, just one eye in the silhouette. Use scene clothing and light.")
    rows.extend(cast(board,panel,anchors))
    rows.append("Light and surroundings, only inside the requested crop: "+lighting(board,panel))
    # Never introduce an unrelated room, person or prop from a general set guide.
    if board['episode']==2 and panel['id'] in {'L005','L011','L012','L013','L014','L016','L017','L018','L019',
            'L024','L032','L033','L040','L081','L082','L084','L087','L088','L089','L093','L096',
            'L229','L237','L240','L241','L242','L252','L253','L254','L258','L260','L282','L284','L294'}:
        rows.append("Where tabletop is exposed, retain its fine diagonal scratch on the wood high in the shot, both ends clear of the near foreground.")
    if panel["visible"] and re.search(r"\b(wide|establishing|master)\b",panel["still"],re.I):
        rows.append(director.sets.shot_note(board,panel))
    elif site_detail:=material_axis(board,panel):
        rows.append("Within this crop only: "+site_detail)
    # Establishing views without people bypass the cast-specific branch.
    # A medium reverse can expose the same window. Require only an existing
    # window, never insert a new wall or daylight into a tight or night view.
    if (board['episode']==2 and director.sets.resolve(board,panel)=='home-kitchen'
            and re.search(r'\b(?:wide|master|medium|two-shot|establishing)\b',panel['still'],re.I)
            and not re.search(r'from the window side',panel['still'],re.I)
            and 'blinds' in director.sets.shot_note(board,panel).lower()
            and 'blinds' not in ' '.join(rows).lower()):
        rows.append("If the kitchen window is in frame, retain the partly lowered horizontal blinds. Keep the existing light and camera angle.")
    extra=[s for s in brief.splitlines() if s.startswith("Staging refinement ")]
    if board["episode"]==2:
        feedback=reconcile_feedback(panel["id"],feedback)
        extra=[consistent_note(panel["id"],s) for s in extra]
    rows.extend(extra)
    if feedback:
        rows.append("Specific correction within this frame: "+feedback)
    if any(re.search(r"\d+(?:\.\d+)?\s*(%|percent)",s,re.I) for s in [*extra,feedback]):
        margin="Follow the specified height. Keep the lower sixth free of hands, subjects and clues."
    else:
        margin=("All hands, faces and clues including their lowest tips belong high in the action around the middle. "
                "Let quiet natural foreground alone occupy the bottom third, seamlessly, without a bar. Preserve intentional crops.")
    if not panel["visible"] and not panel["detail"] and not extra and not feedback:
        margin=("Fit the defining shape and every story clue around the horizontal middle, well clear of the lower third. "
                "Let the natural foreground fill the lower third edge to edge without bars. Preserve intentional crops.")
    art=ART
    if board["episode"]==2 and (board["scene"] in (2,3,9) and "ELLIS" in panel["visible"]):
        rows.insert(2,"New costume for this scene. Ellis is in light blue shirtsleeves with a loose gray tie. Shirt fabric covers both shoulders. Ignore reference wardrobe.")
    if board["episode"]==2 and panel["id"] in {"L035","L041","L061","L121"} and not extra:
        margin=("Keep the wide field. Leave a deep uninterrupted foreground. Every shoe sole, fingertip and significant object "
                "must end around mid-height in the middle distance. No framing bars. Keep the requested viewpoint.")
    if board["episode"]==2 and not any(re.search(r"\d+(?:\.\d+)?\s*(%|percent)",s,re.I) for s in [*extra,feedback]):
        point,surface=catalogue()["landmarks"][panel["id"]]
        # Compose around the actual critical contour. Generic footer terms
        # invite a model to place the center, leaving its edges unprotected.
        if panel["id"] in {"L039","L044","L059","L105","L120","L149","L153","L155","L159",
                           "L161","L194","L198","L202","L210","L240","L241","L294"}:
            rows[1]=f"At mid-height place {point}. Fill the lower half with {surface}. " + rows[1]
            margin=("Single uninterrupted perspective from foreground to background. Let the original geometry "
                    "continue into the quiet lower third. Show continuous supports where in view. No dividing edge or guide.")
        else:
            rows[1]=f"At mid-height place {point}. Fill the lower half with {surface}. " + rows[1]
            margin=("Keep that lowest detail halfway down the image. Keep the entire lower third quiet, "
                    "using natural perspective all the way to the edge. Respect deliberate crops. No drawn guide.")
    if panel["detail"] and re.search(r"\b(?:wrist|hand|thumb|finger|knuckle|palm|fingertip)",panel['still'],re.I):
        if board["episode"]==2 and panel["id"] not in ("L017","L025","L052","L078","L139","L263","L268","L270"):
            margin+=" Route the forearm in from a side high up. The full exposed wrist stays level with the action."
    # A portrait reference is an identity detail, not the camera scale.
    # Establish a concrete lower framing point instead of asking the model
    # to fill the canvas with a face and simultaneously fit the whole grip.
    if board['episode']==2 and panel['id'] in {
            'L026','L027','L037','L092','L165','L169','L172','L175',
            'L264','L265','L266','L273','L279'}:
        margin=("Close portrait through the upper chest. Show both shoulders out to the sleeve seams. "
                "Face fills the upper half, chin at center height. Keep the entire grip level with the face. "
                "The bottom third is continuous clothing or soft background. Full bleed.")
    rows.extend([art,margin])
    return "\n".join(filter(None,rows))

def action_view(b,p,req):
    """Project relative composition into the canvas with subtitle clearance.
    Keep the original text, its lock and all actual crop instructions in QA.
    In particular do not move a garment or a frame edge inside a prop.
    """
    if b['episode']!=2:
        return req
    if p['id']=='L172':
        req+="\nFrame from crown to below the upper chest. Both wrists at jaw height. His bent left elbow bears down on the brass. Fold that forearm back up."
    if p['id']=='L051':
        req+="\nInclude the upper torso to the second shirt button below the knot. The whole triangular gray knot ends at mid-height."
    frame="Cinematic frame: "+p['still']
    if frame not in req.splitlines():
        raise Waiting("Missing approved frame before canvas projection")
    staged=re.sub(r"\bthe bottom of (?:the )?frame\b","the low edge of the action at mid-height",frame,flags=re.I)
    staged=re.sub(r"\blow in (?:the )?frame\b","lowest in the action at mid-height",staged,flags=re.I)
    if staged!=frame:
        req=req.replace(frame,staged,1)
    if b['scene']==11:
        # A private location name is useful to the reviewer but can turn
        # into literal signage in street scenes. Keep the approved setting.
        req=re.sub(r"\bTRAIL window\b","office window",req)
        req=re.sub(r"\bTRAIL\b","office building",req)
    # In a deliberately low composition the protected contour belongs at
    # the lower third line. The final sixth remains available for subtitles.
    # This respects both directions without changing the full still used in QA.
    if p['id'] in {'L011','L014','L033','L051','L053','L072','L158','L193','L197','L231','L256','L295'}:
        req=req.replace("a smaller action area high in the scene, deep natural foreground below.",
                        "the main action fills the upper two thirds, continuous natural foreground below.")
        req=req.replace("At mid-height place ", "At the lower third line place ",1)
        req=req.replace("Fill the lower half with ", "Fill the bottom third with ",1)
        req=req.replace("Keep that lowest detail halfway down the image.", "The lowest point touches the top boundary of the bottom third.")
        req=req.replace("the upper half, knot low", "the upper two thirds, knot low")
        req=req.replace("just below center", "at the lower third line")
        req=req.replace("at mid-height", "at the lower third line")
        req=req.replace("near mid-height", "near the lower third line")
        req=req.replace("Here the story frame ends at the lower third line. Place the lowest action above the quiet foreground.",
                        "Keep this low in the scene with a clear foreground of one third of the picture height.")
        req=req.replace("Bring the table line just under his chin.", "Frame him from crown to chest behind the table.")
        req=req.replace("on the wood high in the shot", "on the wood alongside the low action")
        req=req.replace("a broad empty plane of dark wood", "one continuous strip of dark wood")
        return re.sub(r"\bjust above the subtitle (?:band|strip)\b","at the lower third line above the natural foreground",req,flags=re.I)
    return re.sub(r"\bjust above the subtitle (?:band|strip)\b","near mid-height above the natural foreground",req,flags=re.I)


# Camera decisions for blocked establishing shots. Each keeps the complete
# cinematic frame and the original QA. Subsequent corrections still apply.
_MASTER = {
 'L041': (
    'Rear three-quarter view down the vacant hallway. The only visible hand is his RIGHT palm flat on the pane, '
    'five bare digits separated against milky glass. His other hand rests naturally inside his left trouser pocket. '
    'The open jacket reveals wrinkled olive shirting at the flank. Jacket pockets closed. '
    'See his whole stocky silhouette and both soles firmly planted around mid-height, long empty tiled floor below.',
    'Zero alone. Bald, heavy brown beard and black rectangular glasses in partial profile. Dark office jacket. '
    'Blue-white fluorescent light. Stay outside the inward-opening door. The room beyond the frosted pane is diffuse.'),
 'L102': (
    'Max in profile at right, eyes DOWN at the coin return tray. His thumb and finger seat a small silver coin '
    'halfway in a narrow dark vertical slit. His other arm is behind his body. Centre the entire return tray and '
    'the high trouser crease pressed to the enamel. Show bare enamel and loose trousers below, down to his knees.',
    'Max alone. Maroon under faded olive. Pale blue fluorescent light. Two distinct glints on two curved washer doors. '
    'The indoor bench runs parallel to the row across the aisle, its seat facing the machines.'),
 'L051': (
    'From the opposite chair see his entire head and both shoulders against the backrest. His eyes meet ours. '
    'A loose triangular gray knot hangs low between blue collar points. Put its bottom point near the lower third line. '
    'Long tie blade and plain shirt continue below to the frame edge. Hands and desk outside.',
    'Ellis alone. Broad cheeks, receding buzz cut, thick dark moustache, empty lips. Light blue shirtsleeves, no jacket. '
    'Cold ceiling tubes, soft frosted glass in the interview office.'),
 'L208': (
    'From his left side. Sky over his head and the empty slats below his belt. '
    'Left elbow at his side, extended forearm level with belt buckle, open palm over seat. '
    'His gaze goes steeply down past his hand to the unseen bag. Coat, slats and pavement below.',
    'Stocky Ellis alone, dark stubble flat against scalp, receding temples, broad cheeks, dark moustache. '
    'Open coat over light blue collar, chest and cuff. Loose gray tie. Sodium at dusk. On the glass behind him, two distinct offset images of the same amber window, '
    'one bright four-pane rectangle and a fainter copy one mullion to its right. Bare curb opposite the bench.'),
 'L228': (
    'Zero on LEFT, eyes down RIGHT at the far edge of the laptop lid. One lifted casserole corner overlaps half a round cork coaster. '
    'Two bare right fingertips push the exposed arc. Other hand below table. Show the dish, coaster and laptop bases in the upper half. '
    'The nearer half of the image is empty amber wood.',
    'Zero alone, bald with brown beard and thick rectangular black glasses. Plain henley. Amber pendant above two dinner places. '
    'Blank lid back to us. Small drive plugged in at side if visible. Fine diagonal scratch high in wood. Blinds on window if visible.'),
 'L242': (
    'Strict profile, one eye. Her near RIGHT sleeve visibly grazes the top corner of the receipt box. '
    'Bare right fingertips draw a printed bill toward her along the front of the box. Show the whole leading edge clear of the box. '
    'Torn cream envelope almost touches box. Set all on the far half. A short diagonal scratch cuts across the wood by the box.',
    'Eva alone, wrap robe over knitted sweater. Faint unrecognizable ink on bill. Low late-night counter light, dark table, '
    'blinds if visible. Distant hall dark.'),
 'L248': (
    'Place the camera just above the basin, well to the side of his eye line. He looks diagonally down off to one side toward the table, '
    'eyes below the lens. Narrow reflection on the bottom rims of his glasses. '
    'His entire beard ends at mid-height with neckline, shoulders and soft shirt folds filling the lower half.',
    'Zero alone, bald, thick rectangular black glasses, full dark brown beard. Plain henley. Dim counter light at night. '
    'Dark hall and table beyond the sink. Only if the table shows, preserve its diagonal scratch.'),
 'L290': (
    'Look diagonally down the lid from its far end. She reaches toward the camera. '
    'Show the back of her LEFT hand, palm flat, five separated digits fanning toward us. '
    'Thumb at screen left. Single thin gold glint at the root of the SECOND digit from screen RIGHT, '
    'the ring finger. Bare short finger to its right. Hand and lid high.',
    'Eva alone in a cream wrap robe, loose belt end. One attachment shows only the band position. '
    '3 a.m., dim blue appliance and pale hall spill on dark wood. Fine diagonal scratch at table center if exposed.'),
}
DESIGN_PREFIX='Shot design: '
def tried_design(ep,name):
    """The archived request, including a failed transport, consumes the head start."""
    folder=ep/'production/images'/name
    return any(DESIGN_PREFIX in f.read_text(encoding='utf-8') for f in folder.glob('*-*.txt'))

# The foreground is part of the photograph. Specify a lower boundary
# before the description so the camera allows room for the entire object.
# Some shots deliberately place the object low in the scene. The cue
# belongs at the lower third line in those shots, not at screen centre.
_LOW_ACTION=frozenset('L011 L014 L033 L051 L053 L072 L158 L193 L197 L231 L256 L295'.split())
_SAFE_CONTOURS={
    'L016': ('the far edge of the table below her folded elbows','unoccupied kitchen wood'),
    'L043': ('the wrist crease and beard tip side by side','his jacket shoulder and diffuse glass'),
    'L052': ('the lowest seam of the whole open pocket','continuous dark cloth below the opening'),
    'L078': ('the lowest sewn corner of the whole pocket','unbroken dark cloth'),
    'L251': ('both full wrists and cuffs beneath the towel at his collar','plain shirt'),
    'L256': ('the entire closed laptop edge below the two fingertips','bare dark tabletop'),
    'L208': ('the seat just below his left palm','coat and pavement below the slats'),
    'L210': ('the whole bag base below her left fist','open pavement by the glass'),
    'L217': ('the bag base and brass ring','pavement and coat fabric'),
    'L228': ('the dish base and lower coaster rim','clear near tabletop'),
    'L242': ('the bottoms of the box, bill and torn envelope','empty wood'),
    'L290': ('the bottom edge of the closed laptop beneath her hand','empty wood'),
}
def foreground(n):
    point,surface=_SAFE_CONTOURS.get(n,catalogue()['landmarks'][n])
    if n in _LOW_ACTION:
        return f'At the lower third line place {point}. Fill the bottom third with {surface}.'
    return f'At mid-height place {point}. Fill the lower half with {surface}.'

def master_design(ep,b,p,brief,feedback):
    n=p['id']
    pose,scene=_MASTER[n]
    # The first revision replaces the stale pose and jury suggestions that
    # were reviewed when authoring this particular blocking. No draft changes.
    rows=[INTRO,'Cinematic frame: '+p['still'],DESIGN_PREFIX+pose,scene,
          'First reference: face only.']
    if tried_design(ep,n):
        rows.extend(consistent_note(n,x) for x in brief.splitlines() if x.startswith('Staging refinement '))
        if feedback:
            rows.append(reconcile_feedback(n,feedback))
    elif any(x.startswith('Staging refinement ') for x in brief.splitlines()):
        rows[2]='Staging refinement. '+DESIGN_PREFIX+pose
    # These three cuts already specify both the physical point and what
    # continues below it. Never introduce a second vertical direction.
    if n not in ('L041','L102','L248'):
        rows.insert(1,foreground(n))
    rows.extend(['Quiet lower third. Full bleed.',ART])
    return '\n'.join(filter(None,rows))


# Each entry directs the photographed beat of a frozen EP02 panel. Do not
# append another pose from the previous *different* setup. Keep the text
# of that earlier instruction in the archived request, for exact replay.
STAGING=Path(__file__).with_name("ep02_staging.json")
STAGING_SHA="ad5bc726f7a4ab626335dcfba852fc5f02766aa52439af00f77244f81515e82b"
@lru_cache(maxsize=1)
def staging():
    raw=STAGING.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=STAGING_SHA:
        raise Waiting('Unverified episode staging map')
    return json.loads(raw)

# The key is the *source* cut, not the destination cut. Bind only the
# relevant attributes of the signed anchor. Full sources still go to QA.
_CARRY={
    'L002':'cream paper, table wood and room orientation',
    'L004':'door frame and kitchen positions',
    'L005':'envelope, hands and tabletop within this crop',
    'L007':'Eva’s likeness and dawn kitchen palette',
    'L033':'black flip phone, yellow cord and work shirt',
    'L044':'cup shapes, tabletop and blue cuff',
    'L051':'Ellis, shirt collar and loose gray tie at the same desk',
    'L055':'Ellis at this desk, shirt, tie and office palette',
    'L081':'receipt box, stove side and scratched wood',
    'L083':'creased olive work shirt and the dark jacket he carries',
    'L095':'cream card stock, left jacket pocket and kitchen light',
    'L115':'phone casing, jacket and chrome finish',
    'L137':'copy paper, sleeves and rail location on the covered steps',
    'L156':'bench slats, ticket and light',
    'L195':'wardrobe, end of bench and scuffed glass',
    'L198':'bag, strap, bench end and pavement',
    'L219':'bench, glass, curb, bag handles and approaching headlights',
    'L237':'dish shape, serving arrangement and dinner light',
    'L248':'henley, glasses, amber counter light and familiar diagonal scratch on the table',
    'L254':'cream envelope and tabletop',
    'L256':'henley, dish towel, closed laptop and table',
    'L261':'apartment steps, lighting, Max’s clothes and phone where visible',
    'L274':'step, landing light, jacket and phone hand',
    'L295':'Eva’s robe and laptop hinge, night lighting',
    'L001':'phone casing, hinge attachment and open yellow curl',
    'L041':'dark jacket and olive shirt on Zero',
    'L052':'wearer-right pocket cut and drive edge',
    'L062':'Zero and car surfaces',
    'L078':'wearer-right pocket and card stock',
    'L079':'jacket and cream card',
    'L086':'chair, olive shirt and draped jacket',
    'L099':'receipt box, paper and table only; crop down to hands',
    'L102':'Max, his olive bomber and washer finish',
    'L106':'shared clothes and materials, within this new camera view',
    'L142':'bench, curb side, clothes and map marks',
    'L183':'bench geometry, cast wardrobe and bag design',
    'L208':'Ellis, his coat, bench materials and doubled reflection',
    'L228':'coaster, dish, laptop and table finishes',
    'L242':'paper, box, robe and table',
    'L290':'robe, laptop and grain of wood',
    'L298':'only the icon arrangement inside the handset preview',
    'L299':'screen layout of the upright handset',
}
def transfer(b,p,anchors):
    if not anchors:
        return ''
    n=p['id']
    src=next(iter(anchors))
    item=_CARRY.get(src,'shared features of the set, clothes and recurring objects')
    if n=='L078':
        item=('the curved pocket lip and the USB on his RIGHT hip. Keep the pocket off-centre '
              'on the jacket panel below the cuff, away from the jacket front opening. '
              'Only the narrow drive edge peeks above the pocket')
    if n=='L255':
        item='counter light and the grain of the kitchen table only'
    if n=='L043':
        item='dark jacket, frosted pane and narrow metal jamb only'
    if n=='L222':
        item='pocket construction only; empty kitchen, hanging jacket'
    if n in {'L142','L183'}:
        item='wardrobe design only; new exterior, light and camera position'
    if n=='L085':
        item='the card and jacket pocket; now an indoor view'
    if n=='L062':
        item='Zero’s jacket and shirt only. New exterior, standing alongside the car'
    if n=='L083':
        item='Zero’s clothes, now indoors, carrying his jacket'
    if n=='L299':
        return 'Last reference is approved for continuity of the icon grid inside the preview only. Preserve its count and layout.'
    return ('Last reference is approved for continuity of '+item+
            '. Match the current cast, pose, crop, instant and light above.')

def player_notes(b,p):
    """Tell the image model which reference belongs to which role.
    A named character in the dialogue need not be an actor in the frame.
    """
    n=p['id']
    faces=list(dict.fromkeys(p['visible']+p['portrait']))
    if n=='L100':
        return ['Hands only: Eva’s sweater cuff and Zero’s olive button cuff. No heads or bodies.']
    if not (faces or p['detail']):
        return ['Unoccupied insert. No figures or hands.']
    out=[]
    if faces:
        out.append('Facial likeness only, in attachment order: '+', '.join(faces)+'. Relight for this scene.')
    if p['portrait']:
        out.append('Picture within the scene only, never physically present: '+', '.join(p['portrait'])+'.')
    for actor in dict.fromkeys(p['visible']+p['detail']):
        part=actor in p['detail']
        line=actor+(' (body detail only, no face): ' if part else ': ')
        if actor=='ZERO' and not part:
            line+='Bald, full brown beard, thick black rectangular glasses. '
        if actor=='ELLIS' and not part:
            line+=('Only stocky shoulder, stout nape and dark razor stubble. ' if n=='L204' else
                   'Broad cheeks, receding buzz cut, dense dark moustache, empty lips. ')
        if n=='L206' and actor=='ADELA':
            out.append('ADELA: a narrow soft edge of plum scarf only.')
            continue
        if actor=='EVA' and not part:
            line+='Chestnut waves, fine freckles. '
        outfit=wardrobe(b,p,actor)
        if n=='L052':
            outfit='Dark office jacket and creased olive cuff under the jacket sleeve.'
        if n=='L054':
            outfit='Dark office jacket over creased olive button-front shirt, smooth closed pocket.'
        if actor=='ELLIS' and b['scene']==3:
            outfit='Light blue shirtsleeves, loose gray tie. No jacket.'
        if n=='L275' and actor=='ZERO':
            outfit='Rumpled henley. Left hand open at hem.'
        line+=outfit
        out.append(line)
    return out

# These directions apply only to the explicit EP02 compositions below.
# A generic conditional ring note can turn a gaze lift into a newly raised
# left hand. Keep each narrative gesture, with concrete depth and occlusion.
_VISIBLE_GESTURE={
    "L014": "Only Zero's bare right fingertips lift from the paper. Frame his other arm behind the table edge.",
    "L040": "The chair back masks the supporting hand. Zero's bare right fist alone holds the shut phone.",
    "L043": "Show just the bare right hand against the glass. The far arm falls behind his torso.",
    "L044": "Zero's bare right fingers curl over the chair rail. His far arm rests behind the chair back. Keep Ellis's cuff gesture separate.",
    "L046": "Zero is a soft shoulder edge only. Ellis's open palm lies clearly beside the cup.",
    "L047": "The desk edge screens Zero's lap as he sits, leaving his shoulders and lifted chin in clear view.",
    "L050": "Zero leans from the waist with forearms below the desk. Only Ellis reaches across the surface, one hand per action.",
    "L052": "One bare right thumb against the drive. The curled fingertips disappear inside the pocket lining.",
    "L053": "Zero's upper arm rests along his ribs. The tabletop masks his lap and both wrists.",
    "L054": "His close elbow lies just above the pocket. Both hands rest low in his lap behind the near edge of the desk.",
    "L056": "Show only the soft shoulder of Zero in front of the desk. Ellis's eyes remain clear above both cup rims.",
    "L058": "The table screens Zero's lap. Ellis's hand stays on the inner door handle.",
    "L059": "The near fist reads through the right pocket fabric alone. The far arm passes behind Zero's body.",
    "L060": "Zero is a single diffuse shape behind frosted glass. Ellis's grip on the handle stays sharply visible.",
    "L061": "Zero stands side-on beside the car, far arm behind his body, relaxed near sleeve against the jacket.",
    "L062": "Crop through the upper chest. Both forearms fall naturally below the crop.",
    "L064": "Zero's bare right hand drops along the passenger door. His far arm is screened by his torso.",
    "L070": "Both wrists enter their own pockets until the cuffs meet the seams. The lining covers all fingers.",
    "L073": "Both fists remain inside the lining. Two distinct ridges in the cloth show the pressure of the knuckles.",
    "L075": "Only two right hands. Zero's bare right fingers take the card by its short edge. Vincent's right fingers have opened clear of it. Show his single gold signet on the shortest outer pinky beside its longer bare neighbour. Both left hands stay out of sight.",
    "L077": "Only Zero's bare right hand holds the card, dangling against his jacket. His other hand stays inside his pocket.",
    "L076": "Zero's bare right grip enters horizontally from the left. Keep the raised fist, folded fingertips and complete cuff at jaw height. The other hand stays in its pocket below the crop.",
    "L078": "Only the bare right thumb and opposing fingertip pinch the upper end of the card, clear of the drive.",
    "L079": "His bare right palm opens just above the receiving pocket. His far arm hangs behind the hip, clear of the card.",
    "L083": "Both shoulders in shirt fabric alone. The jacket folds over his left forearm and hides his left fingers. The table masks his lowered opposite arm.",
    "L085": "His folded jacket lies on his left forearm and covers his left fingertips. The bare right thumb presses from above.",
    "L086": "Zero's bare right fingers release the cloth beside the opening of the jacket’s left pocket, turned toward him. The chair back masks his supporting hand.",
    "L092": "Eva's bare right fingers wrap the kettle loop beside her cheek. Her far arm stays below the tight crop.",
    "L093": "Eva carries the kettle in her bare right hand, far arm behind her torso. Zero's bare right hand settles the bill, other hand below the table.",
    "L095": "Zero's bare right thumb and index finger draw the card from the draped jacket. His other hand stays behind the chair.",
    "L096": "Follow the same bare right wrist to the pinch on the short edge. The opposite arm stays beyond this tight crop.",
    "L097": "Zero's bare right index and middle fingers guide the card together. Only that hand enters beside the box.",
    "L098": "Zero's bare right thumb and index grip the top of the bill. His other hand rests below the tabletop.",
    "L112": "Crop through Zero's jacket at the chest. His forearms and knees stay below this seated portrait.",
    "L116": "Hold the frame on Zero's face and shoulders, with his lap below the crop and the glow on his jacket.",
    "L117": "Only Max's lowered grip enters the gap. Zero's forearms descend behind the near line of his knees.",
    "L120": "From tray height, Zero's nearer knee masks his far wrist. Keep Max's relaxed fist and both men's shoes fully visible.",
    "L124": "Both grips bracing the board belong to Ellis. The board screens Adela's envelope against her coat.",
    "L126": "Her thumb hooks around the near edge of the old envelope. The paper screens the bases of her curled fingers.",
    "L140": "Her right fingertips hold the folded paper flat against her chest. The tan bag hangs in front of her far wrist.",
    "L142": "Show Zero's bare right fingers on the ticket against his thigh. The far arm swings behind his jacket.",
    "L144": "The ticket is in Zero's bare right grip. Max's near shoulder screens the other side of Zero's waist.",
    "L145": "Only Zero's bare right grip reaches in with the ticket. Both of Max's hands remain fully visible on his knees.",
    "L148": "Show Zero's bare right fingers at the ticket edge. The far sleeve falls behind his torso.",
    "L149": "Only Zero's bare right hand and the ticket project from the left edge. Keep Max's strap grip separate.",
    "L150": "Show Zero's right side toward the lens, bare fingers extended with the ticket. His jacket conceals the far arm.",
    "L152": "Frame both faces over Zero's bare right grip. His far wrist stays behind the fall of his jacket.",
    "L153": "Keep the ticket in Zero's lowered bare right grip outside the bench silhouette. His far arm falls behind his hip.",
    "L155": "Turn Zero's right hip toward the curb. His bare right fingertips keep the ticket below the lifting hem, far wrist behind him.",
    "L158": "Zero's bare right fingertips hold the folded ticket. Max's near shoulder occludes the far side of Zero's waist.",
    "L160": "Keep the folded ticket in Zero's right fist on his thigh. Tuck his relaxed far wrist behind the near knee in perspective.",
    "L161": "Show both rolled sleeves. Her bare right fingers draw the bill forward while the receipt box screens the far fingertips.",
    "L169": "The phone rests at the far ear. Only its narrow rim peeks past her cheek, the grip screened by her hair.",
    "L178": "Look past Eva's bare right grip on the bread toward her lifted eyes. The far cheek conceals the phone grip.",
    "L189": "Crop across Zero's lapels below his beard. His forearms stay beneath the close portrait.",
    "L192": "Only the bare right thumb and fingers touch the crease. The opposite sleeve runs out through the side edge before its cuff.",
    "L194": "Keep Max's lifting grip above the suspended bag. Zero's bent knees screen his resting fingers in the low view.",
    "L196": "Rest Zero's bare right fingertips on the near thigh, with the opposite wrist behind the raised knee.",
    "L197": "Max's near shoulder screens Zero's lap to one side while the vacant slat stays clear between them.",
    "L213": "Finish the close portrait in uninterrupted plum scarf folds below Adela's chin.",
    "L223": "The near lid fills the lower profile view, screening his resting arms.",
    "L227": "Frame the steaming center of the pan between its handles, with Eva's grips beyond the side edges.",
    "L231": "Let the airborne pan span the close crop, its towel-wrapped grips continuing beyond the side edges.",
    "L232": "Eva grips both handles through the folded towel, cloth wrapped around her knuckles. The laptop screens Zero's resting hands.",
    "L233": "His forearms rest farther back on the tabletop, hands screened by the table edge from this low angle.",
    "L235": "Only the upturned right palm comes into view on the near side of the laptop.",
    "L237": "Eva draws the folded towel out with her right hand. Her far arm stays behind the pan. Zero reaches only with his right hand.",
    "L238": "Isolate their two bare right hands at opposite ends of the spoon. Their far arms remain outside the close crop.",
    "L239": "Show her left thumb over the rim, the other fingers supporting the plate from underneath. Her bare right hand holds the spoon.",
    "L240": "Zero draws himself in with his feet while the table screens both diners' laps and resting hands.",
    "L244": "Her right thumb and forefinger pinch the top corner. The broad blank sheet screens the far hand.",
    "L246": "Stay on her eyes and chin with the robe shoulders at the lower edge.",
    "L249": "Angle the bill so its near edge shows her right thumb on the fold while the paper screens the far grip.",
    "L250": "The close portrait ends at her shoulders, above the lowered paper.",
    "L251": "Lift the towel to the collar. Both cuffs high. One thin band on Zero's left ring finger. Bare right hand.",
    "L253": "A fold of cloth wraps over his left knuckles as he grips the towel. Eva's resting hands remain in her lap.",
    "L254": "Her bare right hand cups the envelope alone. The other arm stays beyond the edge of this close view.",
    "L256": "Only the tips of his bare right index and middle fingers enter this close view. The towel grip stays beyond the side edge.",
    "L258": "Follow only the withdrawing fingertips of her bare right hand into the robe cuff.",
    "L259": "His right thumb touches the switch while his far arm falls naturally behind his torso.",
    "L282": "Hold both arms relaxed beside the robe, with the far table edge screening her fingertips below the belt tip.",
    "L286": "Her right fingertips support the lower corner while the sheet screens the opposite hand.",
    "L293": "Frame her face through the tops of the robe shoulders, well above the resting arms.",
    "L294": "Keep Eva's elbow clear beside the envelope. Her forearms angle down into her lap behind the tabletop."
}

def jewelry(b,p,pose):
    n=p['id']
    if b.get('episode')==2 and n in _VISIBLE_GESTURE:
        return _VISIBLE_GESTURE[n]
    who=set(p['visible']+p['detail'])
    if 'VINCENT' in who and 'pinky' not in pose:
        return 'Vincent: gold ring only on his right little finger where visible.'
    if n in {'L013','L052','L078','L157','L167','L173','L176','L255','L263','L264','L266','L273','L279','L285','L292'}:
        return 'Only the indicated bare right hand or hands, plain fingers.'
    if not who.intersection({'ZERO','EVA','ADELA'}):
        return ''
    if n in {'L204','L206','L016','L036','L226','L230','L234','L245'}:
        return ''
    if 'left ring finger' in pose.lower():
        return 'Other fingers are bare.'
    context=p['still']+' '+pose
    if not re.search(r'hand|finger|thumb|palm|wrist|grip|arm|hold|sleeve|lift|grasp|press|take|pinch|curl|band|knuckle|wide|reach|cuff|envelope|ticket|phone|pull|give|push|bring|brace',context,re.I):
        return ''
    people=' and '.join(a.title() for a in dict.fromkeys(p['visible']+p['detail']) if a in {'ZERO','EVA','ADELA'})
    return people+': where exposed, one thin gold band at root of LEFT ring finger beside pinky. All other fingers bare.'

def light_and_set(b,p):
    n=p['id']
    site=director.sets.resolve(b,p)
    if n in {'L299','L300'}:
        return 'Kitchen at 3 a.m., blue screen light and faint hall spill.'
    plan=lighting(b,p)
    if b['scene']==4 and n!='L078':
        if n=='L062':
            return ('EXT. Blue dusk, amber sodium yard lamps. Zero stands OUTDOORS in the lane beside the parked car. '
                    'Strict profile: exactly one eye and one glasses hinge. The roof and closed passenger window are beside him, below his shoulders.')
        return ('Blue dusk. Amber yard lamps. Actors stand OUTSIDE on the lane side of the parked car, beside the closed passenger window. '
                'Trucks beyond the fence where visible.')
    if n=='L044':
        return ('Cool overhead light. Camera IN the open doorway, door itself behind lens. '
                'Look along the table from its short end. Zero at screen left facing right. '
                'Ellis at screen right facing left. The desk separates them.')
    if n in ('L046','L050'):
        axis='Cold office light. They sit opposite each other across the table. The visitor seat faces Ellis.'
        if n=='L046':
            return axis+' His empty palm faces the ceiling. His chin and eyes point up past Zero. Tall frosted pane, lever at left edge if visible.'
        return axis+' Ellis pulls the clean cream cup toward his own blue one. His thumb presses the end-call icon.'
    if n=='L047':
        return 'Cool office light. Straight horizontal line from lens to his glasses, head almost level, gaze barely raised.'
    if n in ('L058','L059','L060'):
        return ('Cool office light. Visitor seat opposite the interviewer seat. The door opens into the office. '
                'Tall frosted pane, metal lever at the free edge opposite the hinges.')
    if n=='L043':
        return 'Corridor side, cool morning light through frosted glass. Fingertips aligned together along the narrow pane edge.'
    if n=='L053':
        return 'Cool office light. Extremely shallow depth of field. Crisp glasses. The cup and saucer melt into soft cream bokeh.'
    if n=='L052':
        return 'Cold office light on cloth, knuckles and steel. Jacket fills the whole background.'
    if b['scene']==6:
        plan='Laundromat. Cool daylight and white tubes on chrome. Separate reflections in each visible washer door.'
        if n in ('L106','L108','L111','L113','L119','L120'):
            plan+=' The indoor bench faces the washer row.'
    elif b['scene']==7:
        plan='Sheltered steps, brass rail, wet glass, flat overcast sky. Dry beneath awning, rain only outside. No sun.'
    elif b['scene']==8:
        plan='Thin high daylight, scuffed acrylic bus shelter and empty lane. No low sun.'
    elif b['scene']==9:
        plan+=' '+local_light(b,p)
    elif b['scene']==14:
        plan=director.sets.setting(b,p)
    if b['scene'] in (3,6,7,8):
        plan=plan.replace('TRAIL ','')
    if b['scene']==11:
        plan=plan.replace('TRAIL','office')
    if site=='home-kitchen':
        if n not in {'L015','L016','L094','L169','L222','L245','L247','L281','L283','L298'}:
            plan+=' Fine diagonal scratch above center if tabletop exposed.'
        if 'blinds' not in plan.lower() and re.search(r'wide|medium|window',p['still'],re.I):
            plan+=' Partly lowered blinds if window in view.'
    return plan

def rendered_note(n,feedback):
    note=reconcile_feedback(n,feedback)
    note=re.sub(r'^Correct [a-z_, ]+\.\s*','',note)
    note=note.removesuffix(' Keep all other story, reference, composition and format requirements intact.')
    return note.strip()

def shot_design(ep,b,p,anchors,brief,feedback):
    n=p['id']
    pose=staging()[n]
    # The original, unchanged signed still remains in review_spec.
    frame='Cinematic frame: '+p['still']
    if frame not in brief.splitlines():
        raise Waiting(n+' lacks the original camera instruction')
    # Preserve the approved phrasing except for relative screen coordinates
    # already projected by action_view. The bottom sixth belongs to subtitles.
    frame=re.sub(r'\b(?:the )?bottom of (?:the )?frame\b','the lower third line',frame,flags=re.I)
    frame=re.sub(r'\blow in (?:the )?frame\b','low in the action above the bottom third',frame,flags=re.I)
    if b['scene']==11:
        frame=frame.replace('TRAIL window','office window').replace('TRAIL','office building')
    if n=='L300':
        frame=frame.replace(' Cut to black on the shutter click.', '')
    title=DESIGN_PREFIX+pose
    extra=[x for x in brief.splitlines() if x.startswith('Staging refinement ')]
    if extra:
        title='Staging refinement. '+title
    rows=[INTRO,foreground(n),frame,title]
    if b['scene']==2 and n<'L040' and 'ZERO' in p['visible']:
        rows.append('Open black flip phone at his right ear; rust tea stain just above visible near cuff button.')
    elif b['scene']==2 and 'ELLIS' in p['visible'] and n>'L025':
        rows.append('Desk receiver at right ear. Coiled cord hidden behind the raised forearm.')
    if b['scene']==5 and 'ZERO' in p['visible']+p['detail']:
        rows.append('Distinct rust tea stain above button where near cuff is visible.')
    if shared:=continuity(b,p):
        if b['scene']!=2:
            text=re.sub(r'(?:, as established| as in|, from| until the end of the call).*$','',shared)
            rows.append(re.sub(r'established at L164 and still active in L177 and L180','without interruption',text).rstrip('.')+'.')
    rows.extend(player_notes(b,p))
    rows.append(jewelry(b,p,pose))
    if n in ('L299','L300'):
        rows.append('Exactly 47 anonymous icons. The last three places are empty. No second display. Max appears inside the preview only.')
    else:
        rows.append(prop_state(b,p))
    surface=catalogue()['surfaces'].get(n)
    if surface:
        rows.append(surface)
    if n not in ('L299','L300') and (evidence:=scene_evidence(b,p)):
        rows.append(evidence)
    rows.append(light_and_set(b,p))
    if n not in {'L299','L300'}:
        geo=material_axis(b,p) if director.sets.resolve(b,p)!='home-kitchen' else ''
        if geo:
            rows.append(geo)
    if b['scene']==9 and 'ELLIS' in p['visible']:
        rows.append(set_axis(b,p))
    if anchors:
        rows.append(transfer(b,p,anchors))
    if tried_design(ep,n):
        if extra:
            rows.append(consistent_note(n,extra[-1]))
        if feedback and (note:=rendered_note(n,feedback)):
            rows.append('Adjustment: '+note)
    rows.extend(['Preserve this foreground depth. Keep the whole lower third clear of hands, faces and clues. One continuous view.',
        "Don't Call Zero. Original hand-inked graphic novel, realistic anatomy, clean dark contours, angular cel shadows, tactile fabrics, fine print grain. One focal point. No readable text, numbers, logos, panels, bars or extra props."])
    return '\n'.join(dict.fromkeys(filter(None,rows)))

def first_setup(b,p,anchors,brief):
    """Retain the complete established camera order on untried matched
    shots. The two experimental variants missed all twelve first takes.
    New formats stay available for correcting rejected images. Do not tag
    baseline takes as redesigned orders or change their archived history.
    """
    return action_view(b,p,compose(b,p,anchors,brief,''))


def new_matched_take(ep,shot,feedback):
    n=shot['id']
    if (feedback or not shot.get('anchors') or n in {'L100','L299','L300'}):
        return False
    ledger=ep/'production/images'
    return not (ledger/(n+'.json')).exists() and not any((ledger/n).glob('*.png'))


def for_request(ep,shot,brief,feedback):
    if not shot.get("directed") or type(shot.get("scene")) is not int:
        return ""
    lock=read(director.locked(ep,shot["id"]),{})
    if not lock or set(lock)=={"canonical"}:
        return ""
    path=director.location(ep,shot["scene"])
    if lock["shot"]!=shot or lock["board"]!=sha(path):
        raise Waiting(shot["id"]+" changed direction lock")
    board=read(path)
    panel=next(p for p in board["panels"] if p["id"]==shot["id"])
    if board["episode"]!=2 and not panel.get("layout"):
        return ""
    # Preserve manual art direction from an unknown revision by using its full
    # original request instead of compressing it. Only known extensions are mapped.
    original=lock["canonical"].rstrip()
    if not (brief.rstrip()==original or brief.startswith(original+"\n")):
        return ""
    extras=brief[len(original):].splitlines()
    known={director.sets.shot_note(board,panel),director.sets.side_cue(board,panel),
           director.frame_direction(board,panel)[0],""}
    if any(line not in known and not line.startswith("Staging refinement ") for line in extras):
        return ""
    if (board['episode']==2 and panel['id'] in _MASTER and not shot.get('anchors')
            and len(panel['visible'])==1 and not panel['portrait'] and not panel['detail']):
        camera(board,panel)  # validate signed catalogue, scene and placement
        return master_design(ep,board,panel,brief,feedback)
    if board['episode']==2 and panel['id'] in staging():
        camera(board,panel)
        if new_matched_take(ep,shot,feedback):
            return first_setup(board,panel,shot['anchors'],brief)
        return shot_design(ep,board,panel,shot.get('anchors'),brief,feedback)
    return action_view(board,panel,compose(board,panel,shot.get("anchors"),brief,feedback))


def future_layout(shot):
    """Provide safe physical placement before editorial review even for an older writer."""
    raw=shot.get("layout")
    if (isinstance(raw,str) and 50<=len(raw.strip())<=225
            and not re.search(r"[\r\n%]",raw)):
        return raw.strip()
    still=shot["still"]
    if re.search(r"\b(overhead|straight down)\b",still,re.I):
        return "Keep the lens square to the surface. Arrange the full action at mid-height and leave a broad span of the same plane below."
    if shot.get("detail"):
        return "Let the specified body detail enter from the side high in the frame. Isolate the point of contact above an uninterrupted natural foreground."
    if not shot.get("visible"):
        return "Hold the central object or site details high within the requested crop, with a quiet extension of the near surface below."
    if re.search(r"\b(wide|establishing|master)\b",still,re.I):
        return "Stage figures back from the lens. Keep their extremities and evidence in the middle distance above a deep foreground of natural scenery."
    return "Bring the precise gesture and eyeline together high in the composition. Let existing foreground or clothing continue below the action."

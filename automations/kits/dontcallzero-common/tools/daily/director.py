"""Translate a scene into a versioned shooting board and a single unambiguous Chat brief.
No inference from the clothes worn on a model sheet. No raw photos or unreviewed scene anchors.
"""
import re

import ep02
import location_boards as sets
from daily import Waiting, read, write, path_in, pinned, approved_chat, sha

VERSION = "2026-12-14.1"
CHECKS = ("scene_wardrobe", "screen_direction", "story_clue")
STYLE = """Draw ONE full-bleed native 16:9 horizontal cinematic still at maximum native resolution (target 1672x941 or larger).
Don't Call Zero. Original illustrated crime drama, realistic proportions, hand-inked graphic novel, confident clean dark contours, angular painterly cel shading and tactile cloth, readable charcoal shadows. Desert ochre and olive material palette. Respect the scene's actual light and time, including cool scenes. One dominant focal point.
Use illustrated character sheets for facial identity, build, age, hair, skin and drawing style. The scene decides clothing. No panels, collage, logos, letters, digits, watermarks, added people, spare props or captions. Preserve essential subjects and hands above the lower sixth for subtitles. Respect the requested crop, including deliberate shoulder or detail crops. Render one decisive instant only."""
SCENE_RULES = """
Establish the geography of recurring sets with a wide keyframe before a tighter reverse where the story permits.
Reference earlier shots of the same room and light. For an intercut, name just the pictured side of each cut.
Keep the action above a quiet foreground. Avoid requiring important details at the physical bottom edge.
Also provide a direction object with keys turn (the change in power, in one sentence), axis (blocking and eyelines), wardrobe (map both uppercase cast names to exact clothing here, including changes), keyframes (3 to 6 distinct ascending beat numbers among the 20). For each shot add:
- detail: array of cast names whose isolated body parts appear, for example a hand on a cup. Use [] otherwise. visible is for people present in the shot, not disembodied hands.
- portrait: array of character names for illustrated likenesses on a phone or photo only, [] otherwise. Use only a character with a supplied sheet.
- why: brief specific reason to cut here and what the viewer should notice. Specify lens feel and the single focus in still. staging must make sense without hearing the words.
- fx: one allowed foley name or null. Use practical sounds exactly on their action. Give sound to an on-screen vibration, click, shutter or significant contact. No mandatory random effect.
- match: earlier local beat number for continuity of a prop, clothes or set, or null. The matching frame guides continuity, never the pose.
Write all fields even on an empty location insert. Describe one frozen instant. Wardrobe follows in-story time. Show a costume change if it is evidence. Use the same hand, pocket and object across cuts. Favor a reaction over redundant exposition. A signature detail must have a payoff. Keep the final reveal fully legible before any vote card.
"""
SOUNDS = {"click","metal_tap","knock","rustle","phone_buzz","clock_tick","chime","key_tap",
          "creak","buzzer","cup","shutter","thump"}
IDENTITY = {
 "ZERO":"41, broad stocky build, bald, heavy brows, full rounded dark brown beard. Thick black rectangular glasses when worn. One thin gold wedding band at the base of his anatomical left ring finger, beside the little finger, only if visible. No band on his right hand.",
 "EVA":"38, chestnut waves, hazel-green eyes, faint freckles. One thin gold wedding band at the base of her anatomical left ring finger, beside the little finger, only if visible. No band on her right hand.",
 "VINCENT":"Slicked-back hair, gold ring on right little finger when visible.",
}
# The reviewed legacy screenplay uses actor-less inserts, so resolve the actual subjects explicitly.
def validate(scene, spec, library):
    d = scene.get("direction")
    cast = set(spec["cast"])
    def check(ok, why):
        if not ok:
            raise ValueError("Storyboard: " + why)
    check(isinstance(d, dict), "missing direction object")
    for field in ("axis","turn"):
        check(isinstance(d.get(field),str) and 8 <= len(d[field]) <= 450,
              'direction.'+field+' must be one string of 8 to 450 characters. Keep blocking concise.')
    looks = d.get("wardrobe")
    check(isinstance(looks,dict) and set(looks)==cast and all(isinstance(v,str) and 3<=len(v)<=300 for v in looks.values()),"wardrobe by actor")
    keys = d.get("keyframes")
    check(isinstance(keys,list) and 3<=len(keys)<=6 and all(type(n) is int and 1<=n<=20 for n in keys)
          and sorted(set(keys))==keys,"3-6 ordered keyframes")
    for i, shot in enumerate(scene["shots"],1):
        check(isinstance(shot,dict) and isinstance(shot.get("still"),str),f"beat {i} missing camera frame")
        for role,allowed in (("visible",cast),("detail",cast),("portrait",library)):
            people=shot.get(role)
            check(isinstance(people,list) and len(people)<=2 and all(isinstance(p,str) and p in allowed for p in people)
                  and len(set(people))==len(people), f"beat {i} {role}")
        check(len(set(shot["visible"]+shot["detail"]+shot["portrait"]))<=3, f"beat {i} too many simultaneous identities")
        check(isinstance(shot.get("why"),str) and 5<=len(shot["why"])<=350, f"beat {i} motivation")
        check("fx" in shot and (shot["fx"] is None or shot["fx"] in SOUNDS),f"beat {i} effect")
        match=shot.get("match")
        check("match" in shot and (match is None or type(match) is int and 1<=match<i),f"beat {i} earlier match")
        if not any(shot[k] for k in ("visible","detail","portrait")):
            check(not re.search(r"\b(fingertips?|wrists?|knuckles?|thumbs?|palms?|fingers?|elbows?)\b",shot["still"],re.I),
                  f"beat {i} identify the owner of the isolated body part")

def board(number, scene, spec, library):
    idx=scene["number"]
    offset=(idx-1)*20
    legacy=number==2 and "direction" not in scene
    if legacy:
        turn,axis,keys=ep02.BEATS[idx-1]
        d=dict(turn=turn,axis=axis,keyframes=keys,wardrobe=ep02.LOOKS[idx])
        if set(d["wardrobe"])!=set(spec["cast"]):
            raise Waiting(f"S{idx:02d}: casting changed, review EP02 continuity")
    else:
        validate(scene,spec,library)
        d=scene["direction"]
    dialogue={item["beat"]:item for item in scene["lines"]}
    panels=[]
    for i,s in enumerate(scene["shots"],1):
        n=offset+i
        if legacy:
            detail=ep02.DETAIL.get(n,"").split()
            portrait=ep02.PORTRAIT.get(n,[])
            why=ep02.LOCKS.get(n, "")
            match=ep02.MATCH.get(n)
            fx=ep02.CUES.get(n)
        else:
            detail,portrait,why,match,fx=(s[k] for k in ("detail","portrait","why","match","fx"))
            match=offset+match if match else None
        name=f"L{n:03d}"
        people=list(dict.fromkeys(s["visible"]+detail+portrait))
        if not set(people)<=set(library):
            raise Waiting(f"{name}: missing illustrated character")
        anchors=[match] if match else []
        # Prefer an earlier approved shot showing an actor in this costume, never a future frame.
        if not anchors:
            for prev in reversed(panels):
                if prev["keyframe"] and set(prev["visible"]) & set(s["visible"]+detail):
                    anchors.append(int(prev["id"][1:]))
                    break
        ids=[f"L{j:03d}" for j in anchors]
        panel=dict(id=name,keyframe=i in d["keyframes"],visible=s["visible"],detail=detail,portrait=portrait,
                   references=[sheet(p) for p in people] or ["ZERO/MAIN-zero-avatar.png"],
                   match=ids,still=s["still"],move=s["move"],why=why or d["turn"],fx=fx,
                   line=dialogue.get(i),safe_area="lower sixth; vertical action protected when selected")
        if (not legacy and isinstance(s.get("layout"),str) and 50<=len(s["layout"])<=225
                and not re.search(r"[\r\n%]",s["layout"])):
            panel["layout"]=s["layout"]
        if legacy and n in ep02.CAMERA and s["move"]=="hold":
            panel["move"],panel["camera_reason"]=ep02.CAMERA[n]
        panels.append(panel)
    return dict(version=VERSION,episode=number,scene=idx,set=spec["set"],bed=spec["bed"],
                score=spec["score"],**d,panels=panels)

def sheet(actor):
    return actor+("/sheet-v2.png" if actor=="MAX" else "/sheet-v1.png")

def location(ep,idx):
    return ep/"production"/"director"/f"S{idx:02d}.json"

def ensure(ep, number, scene, spec):
    root=ep.parent.parent/"characters"
    library={d.name for d in root.iterdir() if d.is_dir() and (root/sheet(d.name)).is_file()}
    data=board(number,scene,spec,library)
    target=location(ep,scene["number"])
    if target.exists():
        if read(target)!=data:
            raise Waiting(f"{target.name}: changed board, preserve reviewed frames and check continuity")
    else:
        write(target,data)
    return data

def season_boards(ep):
    play=read(ep/"production"/"screenplay.json")
    plan=play["outline"]
    if len(play["scenes"])!=15 or len(plan["scenes"])!=15:
        raise Waiting("Incomplete director boards")
    from register import save
    boards=[ensure(ep,plan["episode"],s,spec) for s,spec in zip(play["scenes"],plan["scenes"],strict=True)]
    save(ep,play,boards)
    location_index(ep, boards)
    return boards

def location_index(ep,boards):
    """Separate shooting guide. No change to signed scene boards, prompts or edit decisions."""
    rows=[]
    for board in boards:
        for panel in board["panels"]:
            rows.append(dict(shot=panel["id"],scene=board["scene"],location=sets.resolve(board,panel) or None,
                establishing_priority=panel["keyframe"],frame=panel["still"],move=panel["move"],
                setting=sets.setting(board,panel),blocking=sets.blocking(board,panel),set_cue=sets.shot_note(board,panel),match=panel["match"]))
    data=dict(catalog=sets.VERSION,lighting="sides-v1",episode=boards[0]["episode"],panels=rows,
              usage="Planning only. A frozen shot keeps its original references and instructions.")
    name=ep/"production"/"director"/("locations-"+sets.VERSION+"-sides-v1.json")
    if not name.exists():
        write(name,data)
    elif read(name)!=data:
        raise Waiting("Location index changed at the same version. Review the catalogue before updating it.")
    return name


def environment_anchor(ep,data,panel):
    """Use at most one earlier, verified establishing view, with the same cast and set.
    No extra attachment for a detail shot, a reverse with different cast, or an explicit match.
    """
    if panel["match"] or panel["portrait"] or panel["detail"] or len(panel["references"])>=10:
        return {}
    if re.search(r"\b(insert|macro|extreme close|detail|overhead)\b",panel["still"],re.I):
        return {}
    place=sets.resolve(data,panel)
    if not place:
        return {}
    for previous in data["panels"]:
        other=previous["id"]
        if other==panel["id"]:
            break
        if (previous["detail"] or previous["portrait"] or not previous["keyframe"]
                or set(previous["visible"])!=set(panel["visible"])
                or not re.search(r"\b(wide|establishing|master)\b",previous["still"],re.I)
                or sets.resolve(data,previous)!=place or int(other[1:])>=int(panel["id"][1:])):
            continue
        row=read(ep/"production"/"images"/(other+".json"),{})
        pic=ep/"pics"/(other+".png")
        if not pic.is_symlink() and approved_chat(row) and pinned(pic,row,"sha256"):
            return {other:row["sha256"]}
    return {}


# These individual crops are on the reviewed EP02 board. In a reverse shot
# "across the table" can describe a look, not a foreground surface.
_REACTIONS = {
    "L048","L055","L062","L065","L066","L067","L068","L112","L146","L169","L184",
    "L186","L187","L189","L191","L211","L213","L246","L248","L293",
}
_CROPS = {
    "L026": "Stay at eye level. Show the receiver at the ear and its grip above the caption area. Keep the desk below the crop.",
    "L027": "The table corner is the camera position. Show the handset hand at the ear, the resting hand outside the crop.",
    "L037": "Tight reverse at seated eye height. Hold a level gaze and a cold highlight on the tie knot above the lower sixth. Shirt fabric below, hands and desk out of frame.",
    "L038": "The table is a gaze target only. Keep the open hand on the thigh above the lower sixth. Let clothing continue below.",
    "L051": "Camera at seated eye height, level gaze, shoulders back. Keep the tie knot low but above the lower sixth. Let shirt fabric fill the bottom, hands and table out of frame.",
    "L059": "Show pressure through the jacket pocket. The fist stays inside it.",
    "L070": "The hands disappear into the pockets. Preserve the pocket openings above the lower sixth.",
    "L073": "Show knuckle pressure through fabric. Both hands remain inside the pockets.",
    "L209": "Keep the tight profile. Let the hand exit the crop as directed.",
    "L250": "Keep Eva at eye level across the dark strip of table. Let the bill sink below the frame.",
    "L251": "The table corner is the viewpoint. Keep fingers and towel together above the lower sixth.",
    "L259": "Frame the switch and thumb together above the lower sixth. The table marks the viewing position.",
    "L271": "Tight on the face. The downward look leads beyond the crop. Keep the jaw in cold light.",
    "L287": "Keep the face dominant and the soft paper edge above the lower sixth. Table height describes the camera. Leave hands out of frame.",
}


def frame_direction(data, panel):
    """Return extra direction and whether it replaces the generic hand/foreground margin."""
    if data.get("episode") != 2 or not sets.resolve(data, panel):
        return "", False
    scene=data["scene"]
    if (data.get("axis") != ep02.BEATS[scene-1][1] or data.get("wardrobe") != ep02.LOOKS[scene]
            or panel.get("detail") != [] or panel.get("portrait") != []):
        return "", False
    visible=panel.get("visible")
    pid=panel["id"]
    if visible == [] and panel.get("references") == ["ZERO/MAIN-zero-avatar.png"]:
        moment={
            "L028":"Catch the mug just settled on the pad, clear of the damp crescent on the letter.",
            "L222":"The camera looks at the unworn jacket on the hook. Focus on the loop at the pocket.",
            "L280":"Only the worn chip remains on the empty tread.",
            "L281":"Both hands are clock pointers on a plain unmarked dial.",
        }.get(pid,"")
        return ("Borrow only ink and shading from the avatar. No people, body parts, logo or lettering. "
                "Keep the pictured surfaces and crop. Leave the lower sixth clear of clues. "+moment).strip(), True
    if not visible or panel.get("references") != [sheet(name) for name in visible]:
        return "", False
    parts=[]
    if "ELLIS" in visible:
        # The sheet's hero drawing is a warm low angle with a toothpick.
        parts.append("Use Ellis's face and build only. Mouth unobstructed, nothing between his lips. "
                     "Use this shot's camera angle, gaze and light, independent of the sheet.")
        if scene in (2,3,9):
            parts.append("Ellis wears light blue shirtsleeves with a loose gray tie, no outer layer.")
    crop=_CROPS.get(pid)
    if pid in _REACTIONS:
        crop="Keep this reaction close on the face. Hands and tabletop stay outside the crop. Preserve the stated foreground and eyeline."
    if crop:
        parts.append(crop)
    return " ".join(parts), bool(crop)


def request_direction(ep, shot, brief):
    """Match the actual frame and its original or isolated setting on an unstaged request."""
    if not shot.get("directed") or type(shot.get("scene")) is not int:
        return "", False
    data=read(location(ep,shot["scene"]),{})
    panel=next((x for x in data.get("panels",[]) if x.get("id")==shot.get("id")),None)
    if not panel or data.get("episode")!=2 or panel.get("references")!=shot.get("references"):
        return "", False
    lines=brief.splitlines()
    if ("Cinematic frame: "+panel["still"] not in lines or not any(
            "Set and light, offscreen people are not requested: "+place in lines
            for place in (data["set"], sets.setting(data,panel)))):
        return "", False
    return frame_direction(data,panel)


def brief(data, panel, anchors):
    names=panel["visible"]+panel["detail"]
    refs=", ".join(dict.fromkeys(names+panel["portrait"])) or "style only, ignore the person"
    parts=[STYLE, "Sheet order: "+refs+"."]
    if anchors:
        parts.append("Last attachment is a prior approved frame for continuity only. Preserve recurring details that are in view. Do not copy its pose, its lighting from another time, or any offscreen person.")
    for role,rule in (("visible","Actors in frame"),("detail","Isolated body detail only, no full figure or face for this role"),
                      ("portrait","Illustrated likeness inside the pictured object only, no live appearance")):
        if panel[role]:
            parts.append(rule+": "+", ".join(panel[role])+".")
    if not names and not panel["portrait"]:
        parts.append("Object or location insert. No people in the room. Frame only what the shot describes.")
    for actor in dict.fromkeys(names):
        parts.append(actor+" identity: "+IDENTITY.get(actor,"as illustrated in the cast sheet")+
                     " Scene wardrobe (only where visible): "+data["wardrobe"][actor])
    parts.extend(["Set and light, offscreen people are not requested: "+sets.setting(data,panel),
                  "Blocking context only: "+sets.blocking(data,panel),
                  "Cinematic frame: "+panel["still"]])
    if panel.get("layout"):
        parts.append("Physical staging within that crop: "+panel["layout"])
    place_note=sets.shot_note(data,panel)
    if place_note:
        parts.append(place_note)
    if panel["why"]!=data["turn"]:
        parts.append("Director focus (only what is visible): "+panel["why"])
    direction,_=frame_direction(data,panel)
    if direction:
        parts.append(direction)
    return "\n".join(parts)+"\n"

def split_retry_cue(ep, shot, brief):
    """Only add a short note to an unstaged retry with the old, two-set brief."""
    if not shot.get("directed") or type(shot.get("scene")) is not int:
        return ""
    data=read(location(ep,shot["scene"]),{})
    panel=next((x for x in data.get("panels",[]) if x.get("id")==shot.get("id")),None)
    if not panel or data.get("episode")!=2:
        return ""
    cue=sets.side_cue(data,panel)
    if (not cue or cue in brief or
        "Set and light, offscreen people are not requested: "+data["set"] not in brief.splitlines() or
        "Cinematic frame: "+panel["still"] not in brief.splitlines()):
        return ""
    return cue


def locked(ep, name):
    return ep/"production"/"director"/"locks"/(name+".json")

def continuity_matches(ep, board, panel):
    """The wide laundromat shot can establish geography independently.

    The approved window insert provides the same room and chrome. Its
    contents and close lens do not carry into the wide. Keep the coin shot
    as a match for the close action that actually continues it.
    """
    matches=panel["match"]
    if (ep.name!="ep02-long" or board.get("episode")!=2 or board.get("scene")!=6
            or panel.get("id")!="L106" or matches!=["L102"]):
        return matches
    source=location(ep,6)
    if (source.is_symlink() or not source.is_file()
            or sha(source)!="6d01c4330617691a6736e4a40863ce39e55955425a87485e1bd38ffff9186605"):
        return matches
    path=locked(ep,"L106")
    if path.exists():
        lock=read(path)
        if lock.get("board")==sha(source) and set(lock.get("shot",{}).get("anchors",{}))=={"L101"}:
            return ["L101"]
        return matches
    ledger=ep/"production/images"
    prior=read(ledger/"L102.json",{})
    if approved_chat(prior) and pinned(ep/"pics/L102.png",prior,"sha256"):
        return matches
    replacement=ledger/"L101.json"
    if (not replacement.is_symlink() and replacement.is_file()
            and sha(replacement)=="5cf36140323a4f47fdc559eaaafe8c9b34bebf28019e3664b0c71fc3117e1a7d"):
        photo=ep/"pics/L101.png"
        row=read(replacement)
        if not photo.is_symlink() and approved_chat(row) and pinned(photo,row,"sha256"):
            return ["L101"]
    return matches

def resolve(ep, original, record):
    """Freeze input selection independently of later progress. Leave legacy approvals byte-for-byte intact."""
    name=original["id"]
    if record.get("ok") and not record.get("direction"):
        return original
    path=locked(ep,name)
    source=location(ep,original["scene"])
    if not source.is_file():
        raise Waiting(name+" needs a director board")
    board_hash=sha(source)
    if path.exists():
        lock=read(path)
        if lock["board"]!=board_hash or lock["original"]!=original:
            raise Waiting(name+" changed director board or source shot")
        if record.get("ok") and record["direction"]!=sha(path):
            raise Waiting(name+" changed direction approval")
        return lock["shot"]
    if record.get("ok"):
        raise Waiting(name+" missing direction receipt")
    data=read(source)
    panel=next(p for p in data["panels"] if p["id"]==name)
    anchors={}
    matches=continuity_matches(ep,data,panel)
    for earlier in matches:
        row=read(ep/"production"/"images"/(earlier+".json"),{})
        if approved_chat(row) and pinned(ep/"pics"/(earlier+".png"),row,"sha256"):
            anchors[earlier]=row["sha256"]
    if matches!=panel["match"] and set(anchors)!=set(matches):
        raise Waiting(name+" needs the verified location reference")
    if not anchors:
        anchors=environment_anchor(ep,data,panel)
    body=brief(data,panel,anchors)
    target=path.parent.parent/"briefs"/(name+".txt")
    target.parent.mkdir(parents=True,exist_ok=True)
    if not target.exists():
        target.write_text(body,encoding="utf-8")
    elif target.read_text()!=body:
        raise Waiting(name+" has an unfinished direction lock")
    shot=dict(original,prompt=str(target.relative_to(ep)),references=panel["references"],anchors=anchors,directed=True)
    write(path,dict(board=board_hash,original=original,shot=shot,canonical=body,
                    location=sets.resolve(data,panel) or None,catalog=sets.VERSION))
    return shot

def anchors_for(ep,shot):
    out=[]
    for name,digest in shot.get("anchors",{}).items():
        if not re.fullmatch(r"L\d{3}",name) or int(name[1:])>=int(shot["id"][1:]):
            raise Waiting("Invalid continuity anchor")
        p=path_in(ep/"pics",name+".png")
        row=read(ep/"production"/"images"/(name+".json"),{})
        if not approved_chat(row) or row.get("sha256")!=digest or not pinned(p,row,"sha256"):
            raise Waiting(f"{name} continuity evidence changed")
        out.append(p)
    return out

def shooting_order(ep,queue):
    """Prioritize approved-anchored and establishing shots within the earliest available scene.
    Cooldowns remain in force. A deferred shot never holds up a different ready one.
    """
    if len(queue)<2:
        return queue
    idx=queue[0][0]["scene"]
    path=location(ep,idx)
    if not path.is_file():
        return queue
    board=read(path)
    panels={p["id"]:p for p in board["panels"]}
    def priority(item):
        shot,record=item
        if shot["scene"]!=idx:
            return 10
        panel=panels[shot["id"]]
        missing=any(not (ep/"pics"/(name+".png")).is_file() for name in continuity_matches(ep,board,panel))
        return (4 if missing else 0)+(0 if panel["keyframe"] else 2)+(1 if record else 0)
    return sorted(queue,key=priority)

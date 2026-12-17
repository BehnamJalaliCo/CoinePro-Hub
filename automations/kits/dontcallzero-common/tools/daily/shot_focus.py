"""One lighting specification, locked dramatic action, and a distinct instructional layer.

The renderer gets only a tightly scoped identity reference. The independent
reviewer still sees the complete original sheets, anchors and subtitle crop.
No change is made to an illustration, review, script or existing order.
"""
import re
import subprocess
from pathlib import Path
import director
from daily import Waiting, read, sha, pinned, approved_chat

POLICY='dcz-focus-2'
# Source fingerprint -> exact, unscaled facial region of the existing cast art.
# These coordinates cannot be used on another revision of a sheet.
FACES={
    'ZERO':'5b0943d3ee4fee06fccbce2abcefaf1b55c5bfa9a4a1216c9fe97fa4da909cf1',
    'ELLIS':'ade6a5f12f602e9894caf6140a794031b72d8f96eeba463768b4b426e5e903cb',
    'EVA':'c2fa2fd371dab381ad510a067bf39e7f1dc5ad0cce496f0514995bbf11f0535f',
    'ADELA':'7e69fbb088ab7276363ea512f7d0af9331687794c77c2394d1d05320a38cf746',
    'MAX':'8babd10325c749859ada161377a3e2bb2d8b3f202625783d13c25c874f6a7e34',
    'VINCENT':'7bb86b7cf63424c127d9a87414bf8aab545c0aa18d60770f125dc3ac6949b78b',
    'GRAY':'1df9d397502a22b77f415ac1cb1f09e17326ab2b15753aa9871f23d6469a0c4a',
}
ELLIS='9499674755c434228ae53d7ebc18e85ef36b35ccd4521a885f9b2b4983bc0ae3'
# A camera and a subject can share an axis without sharing a location.
def local_light(b,p):
    if b['episode']!=2:
        return ''
    n=b['scene']
    setting=director.sets.setting(b,p).lower()
    if n==2 and 'office only' in setting:
        return "Single cool desk light. Neutral skin in dim blue shadows. No sun or warm highlights."
    if n==1 or (n==2 and 'kitchen only' in setting):
        return "Silvery white stripes from the blinds on the wood. Amber only on the rim of the subject."
    if n==3:
        return "Cool blue-white ceiling tubes only. Soft falloff. No sun, glowing rim or warm spill."
    if n==6:
        return "Pale blue morning on steel. Soft cool white ceiling light. No rim light."
    if n==7:
        return ("Flat diffuse winter skylight only, overcast. Even neutral edges on every surface, soft gray shadows. "
                "Matte brass under shelter stays dry where protected. No sun, warm rim or glowing highlights.")
    if n==8:
        return "High thin late-morning daylight through scuffed acrylic, short soft shadows. No low sun, orange glow or rim."
    if n==9:
        if 'stairwell only' in setting:
            return "Pale green fluorescent light on the brass, cool shadows. No daylight or warm rim."
        if 'kitchen only' in setting:
            return "Soft overcast daylight, neutral white highlights. Warmth only in the wood. No rim light or sunbeams."
    if n==10:
        return "Soft weak afternoon sun and pale moving reflections. No dramatic rim or sunset."
    if n==14 and 'exterior apartment steps only' in setting:
        return "Cold desaturated night, low key. Respect the current switch position."
    if n==15:
        return "Deep blue night, dim cool highlights. No sunrise or pendant light."
    return ''

def continuity(b,p):
    """Intercut calls survive a cut. Use locked story beats, never the last image or reviewer."""
    if b['episode']!=2 or not p['visible']:
        return ''
    n=p['id']
    cast=set(p['visible'])
    if b['scene']==9:
        if 'EVA' in cast and 'L164'<=n<='L180':
            return ("The call continues, established at L164 and still active in L177 and L180. "
                    "Eva's everyday mobile stays at her left ear. Her right hand is free for this action.")
        if 'ELLIS' in cast and 'L163'<=n<='L179':
            return ("The call continues. Ellis briefly lowers the mobile to his jaw, clear of the ear."
                    if n=='L172' else "The call continues. Ellis holds his mobile at his right ear as in L163.")
    if b['scene']==2:
        if 'ELLIS' in cast and 'L026'<=n<='L039':
            return "Ellis is on his office call with the desk receiver, as established in L026."
        if 'ZERO' in cast and 'L027'<=n<'L040':
            return "The black flip phone stays open at Zero's ear until the end of the call in L040."
    if b['scene']==14 and 'L264'<=n<='L279':
        if 'MAX' in cast:
            return "Max is still on the same call on his everyday phone, from L265 through L278."
        if 'ZERO' in cast:
            return "Zero is on the call with his everyday phone at his ear, from L264 through L279."
    return ''


# Factual object states distilled from adjacent signed panels. These are shared
# by staging and independent review. An object outside the crop stays outside.
# Do not replay actions from the preceding panel or transfer entire anchor sets.
def prop_state(b,p):
    if b['episode']!=2:
        return ''
    n=p['id']
    details={
        'L022': 'One man, two hands. One holds the letter, the other the desk receiver against his chest.',
        'L032': 'Returning to Zero after the cut, the open phone is now at his right ear as he slides back. Left hand free beside the envelope.',
        'L162': 'A single slice of bread on the chipped side plate. Soft focus on the slice.',
        # A visible-actor-only continuity function skips the inserts. Preserve
        # the hand carrying the action even though her face is not in view.
        'L167': 'Match on action from the preceding panel. The same bare right thumb on the edge of the bill now lifts the corner. The other hand remains occupied offscreen.',
        'L173': 'The same bare right hand has left the bill to operate the knob. Only this hand is in view.',
        'L176': 'The one slice still lies on the chipped plate, unbitten.',
        'L177': 'One slice total. The only bread is in her right hand at her lips. The chipped side plate is empty except for crumbs.',
        'L178': 'One slice total. The only bread is in her right hand, one bite missing. It almost touches the empty chipped plate.',
        'L180': 'The one slice, a bite missing, is back on the chipped plate. Her right hand turns the bill.',
        'L183': 'Only clothing carries across the interior reference into this exterior bench view.',
        'L192': 'Collar through lap only. The thumb touches the opposite sleeve.',
        'L194': 'One bag leaving the gap between them.',
        'L195': 'The center gap is clear. The one bag hangs outside his knee.',
        'L197': 'The seat between them is now empty.',
        'L198': 'One bag sliding under his end of the bench, middle seat clear.',
        'L199': 'The single bag stays under the bench at Max’s end.',
        'L200': 'One bag beneath Max’s boots, out of the gap.',
        'L202': 'Right index and middle fingers alone carry both loops high at her hip. Show a strip of coat below the bag.',
        'L203': 'Groceries still in her right hand.',
        'L210': 'Groceries in her left hand after the transfer. Bag base above the bench seat line.',
        'L215': 'Single open book and one short pencil. Blank right leaf. No hands or writing.',
        'L217': 'Left fingers stay in the grocery loops on the seat, tan shoulder bag separate.',
        'L219': 'Groceries still on the seat, left fingers in the loops. Tan handbag stays on her shoulder.',
        'L220': 'Left hand lifting just the groceries. Tan handbag stays on her shoulder.',
        'L222': 'Only the hanging jacket fabric and pocket design carry over. The phone stays hidden inside except for the yellow loop.',
        'L235': 'The only drive has just cleared its port, lying in the palm. Laptop fully shut.',
        'L236': 'The one drive is entering his pocket. Lid closed. The dish remains aloft.',
        'L237': 'Laptop shut at the far end, drive pocketed. Dish now rests flat.',
        'L238': 'Single serving spoon passing to Eva. Dish rests flat.',
        'L239': 'She uses the same serving spoon for this one piece. Other hand steadies her plate.',
        'L253': 'One towel in one hand. Laptop still shut.',
        'L255': 'His free hand touches the closed laptop at the black seam between lid and base.',
        'L256': 'The two fingers ease off the corner of the CLOSED LAPTOP. Show the thin black seam where lid and base meet. Opposite hand retains the towel.',
        'L257': 'The hand has left the shut laptop lid. The towel goes onto its rail.',
        'L277': 'Envelope stays inside his jacket. One overnight bag strap coming onto shoulder.',
        'L278': 'Envelope inside jacket. Same single bag carried by the shoulder strap.',
        'L290': 'Her left palm on the shut lid.',
        'L291': 'Her left palm remains flat on the shut lid.',
        'L292': 'The seam stays closed.',
        'L294': 'Laptop remains closed. One everyday phone beside the open envelope.',
        'L297': 'Her left hand keeps the one phone upright, rear camera facing the laptop.',
        'L299': 'Only one phone. Max appears inside its glass and nowhere in the room.',
        'L300': 'One phone with Max inside the glass only, held in her left hand.',
    }
    out=[details.get(n,'')]
    if n in {'L299','L300'}:
        out.append('Inside the handset glass keep exactly 47 anonymous icons from the approved grid: four rows of ten and a final row of seven at left. Max beside the grid. Same phone and layout; no additional screen.')
    if n=='L270':
        out.append('Immediately before pressure. The empty envelope mouth is still open.')
    if n=='L271':
        out.append('His eyes land on his own visible right thumb, just after the crease.')
    if n=='L100':
        out.append('Extreme tabletop insert of hands, bill and box only. No faces.')
    if n=='L169':
        out.append('At the end of the glance her eyes have left the scratch and reached the empty doorway.')
    if n in {'L263','L264','L266','L273','L275','L279'}:
        out.append('The bare right hand carries the phone as in the same call. His left hand is free.')
    if n in {'L265','L267','L268','L270','L271','L274','L276','L277','L278'}:
        out.append('Max holds the phone in his left hand, leaving his right hand free. Preserve the crop.')

    if n in {'L127','L129','L130','L131','L134','L135','L138','L202','L203','L207','L210','L212','L217','L219','L220'} and 'ADELA' in p['visible']:
        out.append("One slim gold band at the base of Adela’s anatomical left ring finger where exposed.")
    if n in {'L224','L226','L227','L228','L229','L230','L231','L232','L234'}:
        out.append("Where visible the single small drive stays plugged into the laptop side.")
    if n in {'L228','L229','L230'}:
        out.append('Just one round coaster under a single corner of the tilted dish.')
    if n in {'L263','L264','L266','L272','L273','L275','L279'} and ('ZERO' in p['visible']+p['detail'] or n=='L263'):
        out.append('His everyday phone is a flat mobile without hinge or strap.')
    return ' '.join(s for s in out if s)

def scene_evidence(board,panel):
    """Use facts in the approved still. Representation of written evidence is nonverbal."""
    s=panel['still']
    if board['episode']==2 and panel['id']=='L020':
        return 'Return to the same diagonal, hinge, strap attachment, scratch and direction of light. Lens exactly overhead.'
    if panel['why']!=board['turn']:
        return panel['why']
    return ''

def get_panel(ep,shot):
    key=shot['id']
    lock=read(director.locked(ep,key),{})
    if not lock or lock.get('shot')!=shot:
        raise Waiting(key+' lacks a verified board lock')
    f=director.location(ep,shot['scene'])
    if not pinned(f,lock,'board'):
        raise Waiting(key+' board changed')
    board=read(f)
    p=next(x for x in board['panels'] if x['id']==key)
    if p['references']!=shot['references']:
        raise Waiting(key+' reference order changed')
    return board,p

def include_face(panel,actor):
    return actor in panel['visible'] or actor in panel['portrait']

# Existing approved cuts serve as alternate views, in the same scene continuity.
# Every selected view is bound to the artist's original identity sheet as well.
VIEW_ACTORS={'L170':'ELLIS','L007':'EVA','L015':'EVA','L031':'ELLIS','L048':'ELLIS'}
VIEWS={
  "L170":("04e91b5c60c5de171672765454155b05e44e08680d3e72624dbd509666cc0486","775:602:50:0"),
  "L031":("760ba0662a5583b1f1dc75ee4c52e4a632ac0a0973e092395eb473753a644c5e","443:415:280:0"),
  "L048":("14aa88f464891fe9dd77b52521790d1ca69721ada75ad0e2001d020e6665bbc0","501:465:530:0"),
  "L007":("1b77722a902976068639a003408bad46dfed1236c1b65c73c28686464566343d","726:730:652:0"),
  "L015":("8811663ff96f7fa44fcb7b0427fa12a773dde797ae97d7dd9259e164a6f719cb","670:696:594:0")
}
def camera_face(b,p):
    if b['episode']!=2:
        return None
    if 'ELLIS' in p['visible'] and p['id']>'L031':
        if p['id'] in {'L165','L170','L172','L179','L209','L218'}:
            return 'L031'
        if b['scene'] in (3,7,11) and p['id']>'L048':
            return 'L048'
    if 'EVA' not in p['visible']:
        return None
    if p['id'] in {'L016','L164','L177','L239','L242','L283','L289','L296'}:
        return 'L015'
    if p['id'] in {'L081','L084','L087','L092','L099','L161','L166','L168','L169','L178','L226','L237',
                   'L238','L244','L249','L250','L254','L286','L290','L291','L294','L295'}:
        return 'L007'
    return None

def verified_view(ep,key):
    if key not in VIEWS:
        return False
    path=ep/'pics'/(key+'.png')
    info=read(ep/'production/images'/(key+'.json'),{})
    return (not path.is_symlink() and info.get('sha256')==VIEWS[key][0] and approved_chat(info)
            and pinned(path,info,'sha256') and pinned(director.locked(ep,key),info,'direction'))

def allowed_views(board,p):
    # The earlier office reverse is still valid for replay. For new lateral
    # landings a verified same-call portrait also carries the correct grip.
    ordinary=camera_face(board,p)
    choices=[ordinary] if ordinary else []
    if (board['episode']==2 and board['scene']==9 and p['id'] in {'L175','L179'}
            and 'ELLIS' in p['visible']):
        choices.insert(0,'L170')
    return choices

def choose_view(ep,shot):
    board,p=get_panel(ep,shot)
    return next((v for v in allowed_views(board,p) if verified_view(ep,v)),None)

HAND_SOURCE="d0f3228770a748ae8c7c595874acf654915f33517bf9268063be9fdda0a79578"
def wedding_reference(ep,shot):
    # This reference governs only jewelry placement. Avoid attaching a hand
    # to empty inserts, right-only grips or moments outside Eva's sequence.
    if shot['id'] not in {'L016','L084','L087','L164','L166','L168','L169','L177','L178','L180','L229','L252','L290','L296'}:
        return None
    b,p=get_panel(ep,shot)
    if b['episode']!=2 or 'EVA' not in p['visible']:
        return None
    art=ep/'pics/L006.png'
    receipt=read(ep/'production/images/L006.json',{})
    if (not art.is_symlink() and receipt.get('sha256')==HAND_SOURCE and approved_chat(receipt)
             and pinned(art,receipt,'sha256') and pinned(director.locked(ep,'L006'),receipt,'direction')):
        return 'L006'
    return None

def include_hand_instruction(request):
    request=request.replace("Last reference is approved for continuity", "Penultimate attachment is approved for continuity")
    return request+("\nThe last attachment shows Eva's LEFT hand for jewelry placement only. "
                    "Copy only the single slim band where the finger beside her little finger joins the palm. "
                    "Her pose, lighting and surroundings come from the scene. The other fingers are bare.")

def inputs(ep,shot,refs,tmp,view=None,hand=None):
    # Recompute the same projection on transport retries from the frozen source.
    # No sheet substitution from an arbitrary on-disk photo or future story beat.
    board,p=get_panel(ep,shot)
    if len(refs)!=len(p['references'])+len(shot.get('anchors',{})):
        raise Waiting('Incorrect reference count')
    if view is not None and (view not in allowed_views(board,p) or not verified_view(ep,view)):
        raise Waiting("Approved face reference changed after staging")
    result=[]
    matched=False
    for src in refs[:len(p['references'])]:
        actor=src.parent.name
        if not include_face(p,actor):
            continue
        if sha(src)!=FACES.get(actor):
            result.append(src)
            continue
        rect='271:203:298:170' if actor=='VINCENT' else '271:264:298:170'
        if view is not None and actor==VIEW_ACTORS[view]:
            src=ep/'pics'/(view+'.png')
            rect=VIEWS[view][1]
            matched=True
        elif actor=='ELLIS' and board['episode']==2 and shot['id']>'L029':
            # L029 is the validated, neutral likeness without the character
            # sheet's toothpick. Its edge includes a sliver of the receiver.
            src=ep/'pics/L029.png'
            row=read(ep/'production/images/L029.json',{})
            if (src.is_symlink() or not approved_chat(row) or row.get('sha256')!=ELLIS
                    or not pinned(src,row,'sha256') or not pinned(director.locked(ep,'L029'),row,'direction')):
                raise Waiting('Approved Ellis portrait no longer matches')
            rect='264:390:710:8'
        dest=tmp/(actor+'-identity.png')
        subprocess.run(['ffmpeg','-nostdin','-v','error','-threads','1','-i',str(src),'-filter_threads','1',
            '-vf','crop='+rect+':exact=1','-frames:v','1','-threads','1',str(dest)],check=True,timeout=25)
        result.append(dest)
    if view is not None and not matched:
        raise Waiting("Alternate view must match the pinned original character sheet")
    result.extend(refs[len(p['references']):])
    if hand is not None:
        if hand!='L006' or wedding_reference(ep,shot)!=hand:
            raise Waiting("Illustrated hand reference has changed")
        dest=tmp/'EVA-left-band.png'
        subprocess.run(['ffmpeg','-nostdin','-v','error','-threads','1','-i',str(ep/'pics/L006.png'),
            '-filter_threads','1','-vf','crop=575:475:699:236:exact=1','-frames:v','1','-threads','1',str(dest)],
            check=True,timeout=25)
        result.append(dest)
    return result


# A local revision is a *workpiece*, never an approved continuity reference.
# Keep the original in its take directory. A different shot, wrong provider,
# ambiguous anatomy, an outstanding alternative or any other failed check
# requires the ordinary redraw path. No cascading edits on edited takes.
# Only Chat can reframe previously generated art. The same lock, original
# cross-checks, exact subtitle crop and all nine gates apply afterwards.
CLEARANCE_EDIT = ('Raise the existing action group intact within the same camera setup. '
                  'Keep the whole hand and held items level with the center of the image. '
                  'Continue the same natural foreground into a deep clear lower third. '
                  'No margin, blank area, dividing line, framing bar or visible text.')
# Director-inspected takes. These are instructions for ONE new Chat image
# only. The rejected bitmap and verdict are immutable. Never infer permission
# to transplant jewelry from free text or apply this edit to a different hand.
_RING_EDIT=(
    'Move only the ring with its glint. Number the four parallel outstretched fingers in the drawing '
    'from bottom to top along the lid. Finger one, the shortest at the front edge, must be completely bare. '
    'Put the one thin gold wedding band on finger TWO from the bottom, one finger further back than its '
    'present location, exactly where that finger joins the palm. The other fingers remain bare. '
    'Keep all fingers in their existing positions.')
_PAPER_EDIT=(
    'Reframe from the same low viewpoint. Keep the entire desk action together. Move it up by a quarter '
    'of the picture height. Show the torn envelope and bill ending near the horizontal middle of the picture. '
    'Continue the existing softly lit near wood grain across a deep clear lower third. '
    'Keep the paper edges, box, touching robe sleeve and fingertip contact intact. No margins or dividing line.')
_INSPECTED={
 'L290':('36e84268725428df0496ede821a24869980a69268a8414b51052758daab684f3',
         '4e2f32d25f034121b3e668457b14e3b217b8457ca6e66b9bdd2400ec9d34ccca',
         {'props','story_clue'},'L007','L006',None,_RING_EDIT),
 'L242':('d7cee1ede3af7e5f9b3f1ac5fce746bd03a6d15125c27881ee761f5b7e10f581',
         'd563dedad1051b178c1ca15f375f39dd1c3a5f455dc085f8b0e7c798712aefca',
         {'composition'},'L015',None,True,_PAPER_EDIT),
}
# Only these manually inspected pixels can receive these specific lens
# adjustments. A match never exempts the new result from any quality gate.
_HALL={'L041':'d96e9f3c522382ef6e52269c00b213111389d203307055e598b74efe20e6d2a1'}
_LENS={
 'L047':('e2b6a8cc57d261e859243efb0fcb26d20b804a49155a1a88b6ec5f0cecee3cd1',
         '80145d3d271116da977844dee2e40c7da77b97ae709ce2e56218857c2d1da833',
         None,None,_HALL,
         'Correct the view to the height of his glasses. Level lens across the desk. '
         'He sits upright, nearly level chin and only his eyes raised a little. '
         'Retain the olive shirt, dark jacket, chair and exact frosted partition.'),
 'L052':('f1ed422e040859bd43ecc27a2dd7134e801689a39d9fa1339cfcee2d56bc677f',
         'b8396dd6d3fc96d558fcc1d514edd6da1ec59e6e7aba7c58f9a95893df0ceedb',
         None,True,_HALL,
         'Keep the right hand, thumb indentation, steel drive edge and folds together. '
         'Shift this whole view upwards a quarter of the picture height. Show both sewn '
         'ends of the pocket in the upper half, continuous dark coat cloth across the lower third.'),
 'L053':('e0b9465d157ba6fb205f36b054dc531a9a0e8b5dda7227e6524c6a7c6ccc0309',
         '5a0efbb3cb0e055f55ac17775f71800e3f47b3e851fc9d7a9d720b6050e7acd3',
         None,None,_HALL,
         'Change depth of field only. Keep his downward gaze, glasses and eyes tack sharp. '
         'Make the ENTIRE foreground cup, its handle, rim and saucer conspicuously out of focus, '
         'soft cream forms with diffuse edges. Keep their exact position. Preserve the frosted glass, shirt and jacket.'),
 'L051':('838626e289f2ab863a324242e29e07c6c3978b1535c55fb6ce0993e3e6e1547c',
         'dfab1931188e4e5da8101bed252e8290bc995f429445738d36725386922fe8d6',
         'L048',True,{},
         'Ease the camera back at eye level. Show his whole head. The loose gray knot ends at the lower third line. '
         'Continue down his long tie blade and blue shirt for a further two whole knot heights below it. '
         'Preserve his expression, direct gaze, chair and cold glass behind his head.'),
 'L248':('943f90bfd258231c42d1a936dfd254258f13bbe495de612a5d9083ee3ed4b8e6',
         '3a6dda46f1642739effc1b7d0cc3090151f5f8200eea23ac173873046429613c',
         None,True,{},
         'Ease the camera back, same angle. The entire beard should end at mid-height. '
         'Show three henley buttons beneath it and plain cloth below those. Hold his off-camera gaze, '
         'glint on the lower rims of his glasses, dark room and lit diagonal tabletop scratch intact.'),
}
_LENS_ACTIONS={r[-1]:n for n,r in _LENS.items()}

def repair_detail(row):
    if "panel" in row:
        from quality_panel import local_edit
        return local_edit(row)
    from daily import VISUAL_CHECKS
    gates=VISUAL_CHECKS+director.CHECKS
    if (row.get('ok') is not False or row.get('attempt') not in (1,2)
            or row.get('focus_policy')!=POLICY or row.get('surface_edit')
            or row.get('response_files',1)!=1 or row.get('selected_file_index')
            or row.get('engine')!='chatgpt-web/chat' or row.get('model')!='gpt-6-2-instant'
            or row.get('model_policy')!='dcz-chat-instant-v1' or row.get('fallback')
            or row.get('recipe')!='2026-12-13.3' or row.get('review_effort')!='xhigh'
            or row.get('subtitle_evidence')!='bottom-sixth-v1'
            or row.get('reassessment') or row.get('dimensions')):
        return None
    checks=row.get('checks')
    if not isinstance(checks,dict) or set(checks)!=set(gates) or any(type(checks[g]) is not bool for g in gates):
        return None
    failed=[g for g in gates if not checks[g]]
    for pic,brief,face,band,anchors,action in _LENS.values():
        if row.get('sha256')==pic:
            fixes=row.get('fixes')
            if (row.get('brief')==brief and row.get('attempt')==(1 if anchors else 2)
                    and failed==['composition'] and isinstance(fixes,dict) and set(fixes)=={'composition'}
                    and row.get('face_view')==face and not row.get('hand_view')
                    and row.get('subtitle_intrusion') is band and row.get('anchors')==anchors):
                return action
            return None
    if row.get('anchors'):
        return None
    for pic,brief,issues,face,hand,band,action in _INSPECTED.values():
        if row.get('sha256')==pic:
            fixes=row.get('fixes')
            if (row.get('brief')==brief and row.get('attempt')==2 and set(failed)==issues
                    and isinstance(fixes,dict) and set(fixes)==issues
                    and row.get('face_view')==face and row.get('hand_view')==hand
                    and row.get('subtitle_intrusion') is band):
                return action
            return None
    if len(failed)!=1 or not isinstance(row.get('fixes'),dict):
        return None
    gate=failed[0]
    detail=row['fixes'].get(gate,'')
    if not isinstance(detail,str) or not 8<=len(detail)<=250:
        return None
    # No free-form judge text can become an edit instruction. A confirmed
    # clearance-only failure has its own spatial instruction and cannot ever
    # enter the surface-edit branches.
    if row.get('subtitle_intrusion') is not None and row['subtitle_intrusion'] is not False:
        if (row['subtitle_intrusion'] is True and gate=='composition'
                and re.search(r'\b(?:wrist|hand|fingers?|pinky|fingertips?)\b',detail,re.I)
                and re.search(r'\b(?:above|raise|lift|higher|upward)\b',detail,re.I)
                and re.search(r'\b(?:strip|band|subtitle|sixth)\b',detail,re.I)
                and re.search(r'\b(?:wrist|hand|fingers?|pinky|fingertips?)\b',str(row.get('notes','')),re.I)):
            return CLEARANCE_EDIT
        return None
    if (gate=='continuity' and row.get('face_view') in ('L031','L048','L170')
            and re.search(r'\bEllis\b',detail,re.I) and re.search(r'\b(?:buzz cut|close.cropped hair)\b',detail,re.I)
            and re.search(r'\breceding temples\b',detail,re.I)):
        return ('Only on the scalp of the moustached man, replace the forelock with millimeter dark stubble. '
                'High receding temples, scalp visible, hair flat against the skull. Keep the brows and moustache identical.')
    if (gate=='continuity' and not row.get('input_digests')
            and re.search(r'\bblinds\b',detail,re.I) and re.search(r'\bleft window\b',detail,re.I)
            and re.search(r'\b(?:left chair|chair on the left)\b',detail,re.I)
            and re.search(r'\bbare panes\b',str(row.get('notes','')),re.I)):
        return ('Only in the existing left window behind the left chair, add partially lowered horizontal blinds. '
                'Preserve the amber light and dark exterior. Keep everything on and around the table exactly where it is.')
    if (gate=='composition' and re.search(r'\bvent\b',detail,re.I)
            and re.search(r'\bplain wall above the chair\b',detail,re.I)
            and re.search(r'\b(?:offscreen|beyond|outside)\b',detail,re.I)):
        return 'Remove only the vent above the visitor chair, continuing the same plain wall and shadow across that area.'
    # Remaining surface edits leave all body parts, silhouette and angle intact.
    if gate=='scene_wardrobe' and re.search(r'\btea (?:spot|stain|mark)\b',detail,re.I):
        return 'On the near cuff alone, give the dried tea spot a distinct irregular rust-brown edge just above the button.'
    if gate=='story_clue':
        if re.search(r'\bflap\b',detail,re.I) and re.search(r'\b(?:seam|edge|crease|fold)\b',detail,re.I):
            return 'On the envelope alone, make the flap seam unmistakable with a fine ink edge and a sliver of paper shadow.'
        if (re.search(r'\boffice window\b',detail,re.I)
                and re.search(r'\b(?:offset|doubled|second)\b',detail,re.I)
                and re.search(r'\breflection(?:s)?\b',detail,re.I)):
            return 'On the background pane only, reflect a lit four-pane amber window with dark mullions. Give the same rectangle a fainter offset twin a finger width to the right.'
        if re.search(r'\bbill\b',detail,re.I) and re.search(r'\b(?:print|ink|marks)\b',detail,re.I):
            return 'Turn just the curl of the bill to reveal a thin foreshortened area of soft gray printed bars. No legible characters.'
    return None

# Individually inspected original full-size takes. Both independent votes must
# agree on exactly one fault. These instructions never transfer to other art.
_MANUAL_FIXES={
    'L237':('e1cfb9688ca18858453093076de5cb9a0e62bf5acabbeed75c77a51287853d38',
            'a3ba67702b68ce8dc51e01916035d670ac96a7255c8c249cac34f56473902ec5','props',
            'On the woman’s LEFT hand holding the striped towel at screen right, add ONE slim gold wedding band. '
            'Find the shortest curled finger at far right. Put the band at the root of its immediate neighbour '
            'to the left, the THIRD of her four curled fingers from screen left, between palm and first bend. '
            'Keep all other fingers bare. Keep the towel grip, spoon hand and closed laptop unchanged.'),
    'L017':('f890c03149eb8caac67baf68873a5bb72edd67560b28784e41296ba5acc5f82f',
            '71296fe3b2ac794d4e61977b98b286d103c5f0dead94328b76f00f9d47994efc','props',
            'Move only the one gold ring. In the first picture count the four visible fingernails from left to right. '
            'The first and second fingers must be bare. Put the ring at the root of finger THREE, next to the short bare fourth finger. '
            'Preserve every fingertip and the narrow air gap above the phone.'),
    'L056':('e1a70af993cc7fbc6baab7d550312f54a02890b118939e824b2e4f9beeb06a52',
            '35443d0d9914b3ed2a17a5c1f7fb0303eb6c8502150554988622687457209ea6','composition',
            'Ease the same camera back slightly. Keep both cups and Ellis in the same relation to each other. '
            'The two mug bases end at the lower third line. Extend the bare table and soft left shoulder below them. '
            'Preserve the sharp eyes and entire crown.'),
}

def witnessed(key,row,review):
    pin=_MANUAL_FIXES.get(key)
    panel=row.get('panel') or {}
    if (not pin or row.get('sha256')!=pin[0] or review.is_symlink() or not review.is_file()
            or sha(review)!=pin[1] or read(review)!=row or row.get('surface_edit')
            or panel.get('status')!='agreed' or panel.get('cause')!='asset'
            or (panel.get('second') or {}).get('confident') is not True):
        return None
    for vote in (row,panel.get('first') or {},panel['second']):
        if vote.get('ok') is not False or [k for k,v in vote.get('checks',{}).items() if not v]==[]:
            return None
        if len(vote['checks'])!=9 or [k for k,v in vote['checks'].items() if v is False]!=[pin[2]]:
            return None
    return pin[-1]

def repair_source(ep,shot,digest,row):
    from daily import verify_focus_chain
    key=shot['id']
    manual=None
    if key in _MANUAL_FIXES:
        previous=row or read(ep/'production/images'/(key+'.json'),{})
        if previous.get('sha256')==_MANUAL_FIXES[key][0]:
            old=previous['brief'][:12]+'-'+str(previous['attempt'])
            manual=witnessed(key,previous,ep/'production/images/reviews'/key/(old+'.json'))
            if manual and not row:
                if previous.get('attempt')!=3 or previous.get('brief')==digest:
                    return None
                # A duly revised brief can carry a reviewed take from the
                # previous brief. It is still a retry and retains both records.
                row=previous
                digest=previous['brief']
    detail=manual or repair_detail(row)
    if not detail:
        return None
    from quality_panel import is_local_action
    if manual or detail in _LENS_ACTIONS or is_local_action(detail):
        if (detail in _LENS_ACTIONS and _LENS_ACTIONS[detail]!=key) or row.get('anchors')!=(shot.get('anchors') or {}):
            return None
        for anchor,digest_pin in row['anchors'].items():
            pic=ep/'pics'/(anchor+'.png')
            approved=read(ep/'production/images'/(anchor+'.json'),{})
            if (pic.is_symlink() or approved.get('sha256')!=digest_pin or not approved_chat(approved)
                    or not pinned(pic,approved,'sha256')):
                return None
            if not pinned(director.locked(ep,anchor),approved,'direction'):
                # The signed L017 design already includes the original L001
                # phone. There was no scene-direction file for that early take.
                # Require the exact archived Chat original, its original receipt,
                # and the very same attachment in the inspected workpiece.
                if (not manual or key!='L017' or anchor!='L001' or 'direction' in approved
                        or row.get('input_digests',[])[:1]!=[digest_pin]):
                    return None
                import reference_bank
                try:
                    original=reference_bank._still(ep,anchor)
                except reference_bank.ERRORS:
                    return None
                if original.get('sha256')!=digest_pin:
                    return None
    elif shot.get('anchors'):
        return None
    if detail in (_RING_EDIT,_PAPER_EDIT) and (key not in _INSPECTED or _INSPECTED[key][-1]!=detail):
        return None
    if (not re.fullmatch('L[0-9]{3}',key) or not re.fullmatch('[a-f0-9]{64}',digest) or
            row.get('brief')!=digest or not shot.get('directed')
            or not pinned(director.locked(ep,key),row,'direction')):
        return None
    folder=ep/'production/images'
    stem=digest[:12]+'-'+str(row['attempt'])
    art=folder/key/(stem+'.png')
    review=folder/'reviews'/key/(stem+'.json')
    receipt=art.with_suffix('.json')
    order=art.with_suffix('.txt')
    if (not all(x.resolve()==x and x.is_file() for x in (review,art,receipt,order))
            or not pinned(art,row,'sha256') or art.stat().st_size>8*1024*1024
            or not pinned(order,row,'request_sha256') or read(review)!=row):
        return None
    data=read(receipt)
    if (not isinstance(data,dict) or any(row.get(k)!=v for k,v in data.items())
            or not all(k in data for k in ('recipe','model','model_policy','input_digests','request_sha256'))):
        return None
    verify_focus_chain(order,data)
    return dict(stem=stem,sha256=row['sha256'],review_sha256=sha(review),action=detail)

def workpiece(ep,shot,digest,row,proof):
    if not isinstance(proof,dict) or not proof or proof!=repair_source(ep,shot,digest,row):
        raise Waiting("Artwork or unique correction changed since staging")
    return ep/'production/images'/shot['id']/(proof['stem']+'.png')

def repair_prompt(request,detail):
    from quality_panel import is_local_action,local_order
    if is_local_action(detail):
        return local_order(request,detail)
    title,rest=request.split('\n',1)
    if detail in _LENS_ACTIONS or any(detail==item[-1] for item in _MANUAL_FIXES.values()):
        frames=[x for x in rest.splitlines() if x.startswith('Cinematic frame: ')]
        if len(frames)!=1:
            raise Waiting('Expected one locked camera direction')
        return (title+'\nEdit the FIRST image in this Chat. Make only the specified local correction.\nShot design: '+detail+
                '\nKeep all other visible details of the first image, pose, light, palette and ink work exactly. '
                'Any other attachments guide character continuity only. Preserve the unbroken natural image to every edge.\n'+frames[0])
    if detail in (_RING_EDIT,_PAPER_EDIT):
        frames=[x for x in rest.splitlines() if x.startswith('Cinematic frame: ')]
        if len(frames)!=1:
            raise Waiting('Expected one camera direction for a directed edit')
        last=(' The last attachment is a detail showing which finger wears the band.' if detail==_RING_EDIT else '')
        return (title+'\nEdit the FIRST attachment in this Chat. Make this single correction only.\nShot design: '+detail+
                '\nKeep this scene, camera angle, lighting, outfit, face, full-bleed ink style and gesture. '
                'Second attachment: facial likeness only.'+last+'\n'+frames[0])
    if detail==CLEARANCE_EDIT:
        return (title+'\nReframe the FIRST attachment in this chat. '+detail+
                '\nKeep the relative hand pose, object placement, wardrobe, identity, light, perspective and frame size. '
                'Other attachments are likeness references. Match this scene:\n'+rest)
    return (title+'\nEDIT the FIRST attachment, the current drawing. One local change only: '+detail+
            '\nKeep the rest of that drawing intact, including composition, gesture, light and face. '
            'The following scene description protects continuity. Any further attachments are likeness references only.\n'+rest)


def material_evidence(b,p):
    """Distinguish a permanent surface texture from a specific plot cue.
    Apply to the same set across all viewpoints. Never exempt subjects,
    extents of meaningful objects, gestures, clothing or handheld details.
    """
    if b['episode']!=2:
        return ''
    material=director.sets.shot_note(b,p).lower()
    facts=' '.join((p['still'],p.get('why',''))).lower()
    if 'scratch' not in facts and 'scratch' not in material:
        return ''
    if re.search(r'\bscratch(?:es)?\b',facts):
        return ("The action or position in the still identifies the scratch. Verify the entire relevant mark, "
                "both ends and the requested relation to the action, including subtitle clearance.")
    return ("Maintain the familiar grain and scratch on exposed wood. Test its position for set continuity. "
            "For composition distinguish incidental surface texture from actual evidence in this particular still. "
            "Protect every hand, subject and clue, including any surface mark the action or placement depends upon.")

VIDEO_REVIEW = (
    "Judge suitability for a brief shot in the finished video at ordinary full-frame playback. "
    "Use the full image and the exact subtitle crop to verify meaningful evidence. "
    "A failing gate needs a specific visible defect that changes the beat, weakens readability, "
    "breaks recognizable identity or continuity, or will distract at playback. "
    "Tiny changes in an ordinary button, seam, fold, minor accessory, reflection highlight or "
    "background trim are optional polish when the scene still reads. Keep the gate true in that case. "
    "A tiny cue remains essential if it identifies a clue, relationship, action, callback or garment change "
    "in this cut. Check the visible state and the physical landmark that proves it. "
    "A small background overlap or a sleeve grazing something can be incidental even if the description mentions it. "
    "Fail a missing contact when it changes the physical action, reveals a clue, transfers an object or matters across the cut. "
    "Respect the actual direction and target of a meaningful look. An imperceptible difference in eye angle "
    "within the same action area does not change it. "
    "When the neckline, sleeves and silhouette establish the correct everyday garment, "
    "the exact lower button count, stitching and placket endpoint are ordinary fabric unless singled out as evidence. "
    "Separate protected faces, hands, readable foreground action and clues from an intentionally obscuring "
    "foreground surface. A lid, table, wall or step often continues through the subtitle area. "
    "If its important top edge, gap, or point of contact is already readable above the subtitles, protect that evidence. "
    "Only fail for an actual protected feature in the strip. Look for meaningful evidence in the visual, "
    "not for a reason to require another take. Treat optional polish as a short observation, never as a correction to request."
)

def subtitle_contract(panel):
    """Both blind readers see the same scope, derived solely from the shot."""
    rule=(
        "Locate the protected subjects in the full frame, then compare the exact strip. "
        "Fail even a sliver of hand, face, essential silhouette, gesture or story evidence in the strip. "
        "Protect a required garment detail when it establishes identity, action or a costume change. "
        "Protect the complete meaningful edge, including an endpoint, contact or reflection that establishes a story fact. "
        "Distinguish a continuing set surface, ordinary trim or plain fabric from a protected edge. "
        "If the complete subject and evidence remain above the strip, continuation of that background alone is scenery. "
        "Still test every visible location feature and object state for continuity. "
        "For an intrusion name the intersecting part, its position and the locked fact that makes it essential. "
        "Uncertain required evidence fails its gate.")
    if re.search(r"\b(?:at|from) (?:passenger[- ]|car[- ])?window height\b",panel['still'],re.I):
        rule+=(" Window height describes lens position. Check which part of the window establishes its required state. "
               "Protect the defining seam and any action on it. Distinguish incidental frame extensions from those details.")
    return rule

def closing_lid(b,p):
    # The scene description records the starting state. On the signed
    # timeline the lid goes down in cut 234, before the drive is removed.
    if b.get('episode')!=2 or b.get('scene')!=12:
        return ''
    n=p.get('id')
    if n=='L234':
        return 'Lid lowering, screen facing away from camera.'
    if n in ('L235','L236','L237','L238','L239','L240'):
        return 'Laptop lid fully closed where visible, display concealed.'
    return ''

def review_spec(ep,shot,brief):
    """Read the scene, not the prompts or verdicts of earlier attempts."""
    b,p=get_panel(ep,shot)
    from shot_layout import catalogue, wardrobe, fingerprint
    lines=['One full-bleed hand-inked graphic novel frame. Realistic proportions, confident contours, angular cel shading, tactile detail. No labels or readable text.',
           "Cinematic frame: "+p['still'], VIDEO_REVIEW]
    if b['episode']==2 and catalogue()['boards'].get(str(b['scene']))!=fingerprint(b):
        raise Waiting('Unexpected scene revision for QA')
    if lines[1] not in brief.splitlines():
        raise Waiting('Missing original camera direction')
    for role,label in [('visible','Actors in frame'),('detail','Only isolated body detail, no face'),('portrait','Only in a screen or print')]:
        if p[role]:lines.append(label+': '+', '.join(p[role])+'.')
    if not any(p[r] for r in ('visible','detail','portrait')):
        lines.append('Empty insert. No people or body parts.')
    for actor in dict.fromkeys(p['visible']+p['detail']):
        lines.append(actor+' '+director.IDENTITY.get(actor,'As illustrated.')+' Scene wardrobe where visible: '+wardrobe(b,p,actor))
        if actor=='ELLIS' and b['episode']==2:lines.append("Ellis has nothing between his lips.")
    setting=director.sets.setting(b,p)
    if lid:=closing_lid(b,p):
        setting=setting.replace(' and a half-open laptop.', '. '+lid)
    if b['episode']==2 and p['id'] in ('L259','L260'):
        setting='Late night kitchen. The counter light has gone out. Only hallway spill.'
    lines.append('Set and light, only where in frame: '+setting)
    lines.append('Blocking and eyeline context only: '+director.sets.blocking(b,p))
    lines.append('Geography where visible: '+director.sets.shot_note(b,p))
    if set(p["visible"]+p["detail"]) & {"EVA","ZERO","VINCENT","ADELA"}:
        lines.append("When jewelry is meaningful in this cut, verify it by tracing the actual hand from the thumb across to the little finger. "
                     "For a wedding band, the base is the proximal segment of the ring finger between the palm and first bend, immediately beside the little finger. "
                     "Check for correct hand, single band and joint position where it matters. Distinguish highlights from a second loop. Fail clearly incorrect anatomy. "
                     "If failing this check, identify the visible finger, hand, and bend that shows the error. Apply the character-specific pinky rule to Vincent instead.")
    material=material_evidence(b,p)
    if material:
        lines.append(material)
    shared=continuity(b,p)
    if shared:
        lines.append('Established continuity inside the requested crop only: '+shared)
    if state:=prop_state(b,p):
        lines.append('Object state where in frame: '+state)
    evidence=scene_evidence(b,p)
    if evidence:lines.append('Visible story evidence: '+evidence)
    if b['episode']==2:
        k=p['id']
        from frame_plan import EP02_RETRY_CUES
        if k in EP02_RETRY_CUES:
            lines.append(EP02_RETRY_CUES[k])
        if k=='L025':
            lines.append('The story evidence in this insert is the thumb opening the old handset, the hinge crossing '
                         'the tabletop mark, the hidden display and the single yellow cord. The brief does not '
                         'reveal or identify a ring. If overlapping fingers hide its exact placement, record that '
                         'as optional polish. A visible wrong placement or impossible grip still fails.')
        # Facts visible in the locked still, independent of production hints.
        if k in ('L021','L030'):
            lines.append("The bank letter must read as a folded letter or show partial print. The name is never in view.")
        elif k=='L102':
            lines.append("Check visible contact at the slot itself. Describe how the lip meets or obscures the coin. "
                         "A coin held entirely outside the slot is an earlier instant than feeding it in. "
                         "For trouser contact look for where the bent thigh meets the machine near the tray. "
                         "A lower seam or plain trouser leg may continue below that proof of contact.")
        elif k=='L106':
            from frame_plan import LAUNDRY_WIDE_CUE
            lines.append(LAUNDRY_WIDE_CUE)
        elif k=='L295':
            lines.append("The rising lid is deliberate dark foreground. Check the lid's top edge and the waking "
                         "display's effect in both eyes. Its blank back may continue through the subtitle area.")
        elif k=='L242':
            lines.append("The reveal in this shot is Eva drawing the bill, its position in front of the receipt box, "
                         "and the torn cream envelope beside it. Preserve those objects and her recognizable robe. "
                         "A narrow space between the robe sleeve and the box is ordinary fabric clearance. "
                         "The box does not need to shift, catch on the sleeve or react to it.")
        elif k=='L238':
            lines.append("The handoff and Eva’s downcast attention to the serving area at the near plate are the beat. "
                         "Check that she looks down toward the browned corner and spoon together, not elsewhere. "
                         "Do not require a more precise pupil angle between two closely adjacent targets in this view.")
        elif k=='L132':
            lines.append("The writing has not started yet. The curled leaf conceals the form face. Look for its exposed duplicate edge.")
        elif k in ('L135','L138','L139','L140'):
            lines.append("When visible, the written side bears nonverbal marks. Check the exact viewpoint and occlusions.")
    for i,ref in enumerate(p['references'],2):
        lines.append('Attachment %d: original %s illustrated sheet, identity and linework only.'%(i,ref.split('/')[0]))
    for i,name in enumerate(shot.get('anchors',{}),len(p['references'])+2):
        if b['episode']==2 and p['id']=='L106' and name=='L101':
            lines.append(f'Attachment {i}: same laundromat, chrome rims and window light. '
                         'The insert’s convex angle, wet cuff and water are outside the wide shot.')
            continue
        lines.append('Attachment %d: approved continuity image %s, shared details only.'%(i,name))
    lines.append("Last attachment: the exact subtitle strip from image 1. Check all hands, faces, essential subjects and clues. "
                 +subtitle_contract(p)+" "
                 "A hand, meaningful edge or action is never exempt. Check judgeable details rigorously. "
                 "A ring must be correct when the base of that finger is visible. Anatomically hidden surfaces cannot establish an error. "
                 "Never excuse a concealed clue required in the still. Visible writing must be nonverbal. Respect blank backs, unseen print, the time of writing and out-of-frame details. "
                 "A single still must show one physically possible decisive instant. A staging preference alone is not a story fact.")
    return '\n'.join(filter(None,lines))

def prior_staging(ep,shot,record):
    """Diagnose repeated errors on this same board at the existing revision step.

    No previous image, body text or verdict goes to the independent reviewer.
    Only typed historical evidence from this specific shot is aggregated.
    """
    from daily import VISUAL_CHECKS, SAFE_SHOT, review_outcome
    from collections import Counter
    name=shot['id']
    if not SAFE_SHOT.fullmatch(name) or not record.get("direction"):
        return ""
    if not pinned(director.locked(ep,name),record,"direction"):
        raise Waiting("Shot lock changed before revision")
    folder=ep/'production'/'images'
    root=folder/'reviews'/name
    if root.is_symlink() or (folder/name).is_symlink():
        raise Waiting("Unexpected link at revision")
    history=[]
    allowed=VISUAL_CHECKS+director.CHECKS
    for f in sorted(root.glob('*.json'),key=lambda p:p.stat().st_mtime_ns,reverse=True):
        if len(history)>=6:
            break
        if not re.fullmatch(r'[0-9a-f]{12}-[1-3]',f.stem) or f.is_symlink():
            continue
        row=read(f)
        if not isinstance(row,dict) or row.get('direction')!=record['direction']:
            continue
        row=review_outcome(f,row)
        checks=row.get('checks')
        if (row.get("ok") is not False or row.get('engine')!='chatgpt-web/chat'
                or row.get("review_effort")!='xhigh' or not isinstance(checks,dict)
                or any(type(checks.get(c)) is not bool for c in allowed)):
            continue
        img=folder/name/(f.stem+'.png')
        if img.is_symlink() or not pinned(img,row,'sha256'):
            continue
        history.append(row)
    if len(history)<2 or history[0]!=record:
        return ""
    b,p=get_panel(ep,shot)
    from shot_layout import lighting,camera,catalogue
    counts=Counter(c for r in history for c in allowed if r['checks'][c] is False)
    lower=sum(r.get('subtitle_intrusion') is True for r in history)
    repeating=[k for k in allowed if counts[k]>=2]
    restored=[k for k in repeating if record['checks'][k]]
    facts=['Keep all shot facts. This is a new physical arrangement for the same single instant.',
           'Across the last '+str(len(history))+' drawings of that exact shot, failure counts: '+str(dict(counts))+'.',
           'Staging target: '+camera(b,p),'Only this light: '+lighting(b,p)+' '+local_light(b,p)]
    if b['episode']==2:
        point,material=catalogue()['landmarks'][name]
        facts.append('Lowest action landmark at half height: '+point+'. Natural foreground below: '+material+'.')
        if surface:=catalogue()['surfaces'].get(name):
            facts.append(surface)
    if shared:=continuity(b,p):
        facts.append("In this crop only: "+shared)
    if restored:
        facts.append('These recurring issues were resolved in the latest attempt. Preserve the fix for '+', '.join(restored)+'.')
    if lower:
        facts.append('Earlier collisions in the bottom sixth: '+str(lower)+'. '
                     'Specify where the lowest contour, corners and any exposed wrist finish. '
                     'Keep a deep quiet foreground even if the latest picture solved that problem.')
    if repeating:
        facts.append('Do not echo the failed placement. Change one physical relation to the camera or set while keeping lens, crop, axis, wardrobe and action.')
    return '\n'.join(facts)


# These are projections of original, approved references only. The reviewer
# always compares the untouched sheets, complete anchor and exact strip.
ACCOUNT_GRID='e9e4087895f9fce4bdf717fee48647edd1e20d3237d63d33c5ba6eff25bf37c0'
MATERIAL_CROPS = {
    'L014': (1, 'L002', ('ZERO',), '520:210:1105:728', 'tabletop grain, scratch and dawn light'),
    'L111': (6, 'L106', ('ZERO','MAX'), '230:350:644:315', 'the original single bench and its slatted seat'),
    'L116': (6, 'L106', ('ZERO',), '230:350:644:315', 'the original bench back and seat materials'),
    'L195': (10, 'L183', ('MAX',), '470:520:590:140', 'wood, scuffed glass and satchel materials'),
}
PROJECTIONS={'L100':'hands-only-v1','L195':'bench-material-only-v1','L299':'accounts-only-v1',
             'L014':'table-material-only-v1','L111':'laundry-seat-only-v1','L116':'laundry-seat-only-v1'}
def projected_inputs(ep,shot,inputs,tmp,projection):
    if projection is None:
        return inputs
    key=shot['id']
    b,p=get_panel(ep,shot)
    if (b['episode']!=2 or not projection or PROJECTIONS.get(key)!=projection
            or b['scene'] not in (1,5,6,10,15)):
        raise Waiting('Unrecognized staging projection')
    if key=='L100':
        if (p['visible']!=['ZERO','EVA'] or list(shot['anchors'])!=['L099'] or len(inputs)!=3
                or inputs[-1]!=ep/'pics/L099.png' or inputs[-1].is_symlink()
                or not pinned(inputs[-1],shot['anchors'],'L099')):
            raise Waiting('Unverified receipt-box reference')
        return [inputs[-1]]
    if key in MATERIAL_CROPS:
        scene,anchor,cast,crop,_=MATERIAL_CROPS[key]
        src=ep/'pics'/(anchor+'.png')
        row=read(ep/'production/images'/(anchor+'.json'),{})
        if (b['scene']!=scene or tuple(p['visible'])!=cast or list(shot['anchors'])!=[anchor]
                or len(inputs)!=len(cast)+1 or inputs[-1]!=src or src.is_symlink() or not approved_chat(row)
                or row.get('sha256')!=shot['anchors'][anchor] or not pinned(src,row,'sha256')):
            raise Waiting('Unverified material reference')
        # A previous camera or body pose cannot dictate the new composition.
        # Send only the locked set detail, preserving the original art hash as evidence.
        picture=tmp/(anchor+'.png')
        subprocess.run(['ffmpeg','-nostdin','-v','error','-threads','1','-i',str(src),'-filter_threads','1',
                        '-vf','crop='+crop+':exact=1','-frames:v','1','-threads','1',str(picture)],
                       check=True,timeout=25)
        return [*inputs[:-1],picture]
    src=ep/'pics/L298.png'
    proof=read(ep/'production/images/L298.json',{})
    if (len(inputs)!=2 or inputs[1]!=src or p['portrait']!=['MAX'] or src.is_symlink()
            or shot.get('anchors')!={'L298':ACCOUNT_GRID} or not approved_chat(proof)
            or proof.get('sha256')!=ACCOUNT_GRID or not pinned(src,proof,'sha256')
            or not pinned(director.locked(ep,'L298'),proof,'direction')):
        raise Waiting('Account list reference changed')
    dst=tmp/'approved-rows.png'
    subprocess.run(['ffmpeg','-nostdin','-v','error','-threads','1','-i',str(src),'-filter_threads','1',
            '-vf','crop=930:420:377:60:exact=1','-frames:v','1','-threads','1',str(dst)],check=True,timeout=25)
    return [inputs[0],dst]

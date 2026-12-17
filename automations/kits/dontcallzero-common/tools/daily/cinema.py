"""Series-wide previsualization and immutable Chat order evidence."""
import hashlib
import json
from pathlib import Path
import re
import tempfile
import subprocess

import daily
import director
import shot_focus
import cinema_memory as memory
import cinema_reader as reader
import reference_bank as bank
import frame_plan

from daily import Waiting, read, write, sha, pinned

def require(test,message):
    if not test:
        raise Waiting(message)

def sha_text(text):
    return hashlib.sha256(text.encode()).hexdigest()

def active(ep):
    return (memory.home(ep)/'index.json').is_file()

def prepare_episode(ep,boards=None):
    """Precompute diagrams outside the gallery of shots. Keep old maps for exact replay."""
    root=memory.home(ep)
    root.mkdir(exist_ok=True,parents=True)
    require(root.resolve()==root,'Unexpected storyboard path')
    if boards is None:
        boards=[read(p) for p in sorted(root.parent.glob('S[0-9][0-9].json'))]
    shots={}
    for b in boards:
        path=director.location(ep,b['scene'])
        require(path.resolve()==path and b==read(path),'Storyboard source changed')
        origin=sha(path)
        for p in b['panels']:
            key=p['id']
            require(daily.SAFE_SHOT.fullmatch(key) and key not in shots,'Duplicate storyboard id')
            plan=frame_plan.plan(b,p)
            require(plan['shot']==key,'Mismatched geometry map')
            data=frame_plan.png(plan)
            digest=hashlib.sha256(data).hexdigest()
            target=root/(digest+'.png')
            require(not target.is_symlink(),'Unexpected diagram link')
            if not target.exists():
                with tempfile.NamedTemporaryFile(dir=root,delete=False) as t:
                    t.write(data)
                Path(t.name).replace(target)
            require(sha(target)==digest,'Camera diagram changed')
            import shot_layout
            cast=dict.fromkeys(p['visible']+p['detail'])
            shots[key]=dict(scene=b['scene'],kind=plan['kind'],map=digest,plan=plan,board=origin,
                setting=director.sets.resolve(b,p),light=shot_layout.lighting(b,p),
                wardrobe={actor:shot_layout.wardrobe(b,p,actor) for actor in cast})
    require(shots,'No approved scene boards ready')
    index=dict(cohort=memory.COHORT,episode=ep.name,shots=shots)
    if read(root/'index.json',{})!=index:
        write(root/'index.json',index)
    bank.refresh(ep)
    memory.collect(ep)
    return index

def diagram(ep,digest):
    require(isinstance(digest,str) and re.fullmatch('[a-f0-9]{64}',digest),'Invalid diagram pin')
    path=memory.home(ep)/(digest+'.png')
    require(path.resolve()==path and path.is_file() and sha(path)==digest,'Missing or changed diagram')
    return path

def originals(ep,shot,refs,tmp,digest,record,layout):
    files=shot_focus.inputs(ep,shot,refs,tmp,view=layout.get('face_view'),hand=layout.get('hand_view'))
    if 'projection' in layout:
        files=shot_focus.projected_inputs(ep,shot,files,tmp,layout['projection'])
    if 'surface_edit' in layout:
        files=[shot_focus.workpiece(ep,shot,digest,record,layout['surface_edit']),*files]
    return files

def hair_detail(ep,files,info):
    """Technical detail from the signed cast drawing. Keep the scene portrait and reference order."""
    if 'ellis_scalp' not in info:
        return []
    source=ep.parent.parent/'characters'/director.sheet('ELLIS')
    targets=[f for f in files if f.name=='ELLIS-identity.png']
    require(info.get('map_first') and len(targets)==1 and info['ellis_scalp']==shot_focus.FACES['ELLIS']
            and source.resolve()==source and sha(source)==info['ellis_scalp'],'Unverified identity detail')
    # Match the existing sheet crop workflow. Do not copy the toothpick,
    # jacket or the amber color script of the model sheet to an office shot.
    dest=targets[0].parent/'ELLIS-hairline.png'
    require(not dest.is_symlink() and not dest.exists() and dest.parent.name.startswith(('request-','staging-')),
            'Untrusted reference working directory')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-threads','1','-i',str(source),
                    '-filter_threads','1','-vf','crop=283:149:309:168:exact=1','-frames:v','1','-threads','1',
                    str(dest)],check=True,timeout=25)
    return [dest]

def emphasis(panel,plan,files,ev):
    if (ev.get('map_first') and 'ELLIS' in panel['visible']
            and any(b.get('role')=='actor' and b['label'].upper()=='ELLIS' and b['h']>=130 for b in plan['boxes'])
            and any(x.name=='ELLIS-identity.png' for x in files)):
        ev['ellis_scalp']=shot_focus.FACES['ELLIS']

STYLE_PLATE='ZERO/MAIN-zero-avatar.png'

def style_source(ep):
    # Only the series illustration, never a personal photo or a later story frame.
    root=bank._root(ep)
    try:
        cast=bank._cast(root,STYLE_PLATE)
    except (OSError,ValueError) as exc:
        raise Waiting("Style reference unavailable") from exc
    return root/cast['path'],cast['sha256']

def supplement(ep,info,files):
    extra=info['additional']
    require(isinstance(extra,list) and len(extra)<=1 and all(bank.verify_extra(ep,x) for x in extra),
            'Unverified optional continuity art')
    plate=diagram(ep,info['map'])
    art=[*files,*(Path(x['path']) for x in extra)]
    if 'style_only' in info:
        plate_path,digest=style_source(ep)
        require(not art and info['style_only']==digest and info.get('map_first') is True,
                'Style illustration cannot replace cast or continuity art')
        art.append(plate_path)
    guide=hair_detail(ep,files,info)
    return [plate,*guide,*art] if info.get('map_first') else [*art,plate]

def proof_file(order):
    return order.with_suffix('.direction.json')

def verify(order,layout):
    info=layout['cinema']
    path=proof_file(order)
    require(path.resolve()==path and isinstance(info,dict) and info.get('cohort')==memory.COHORT
            and pinned(path,info,'sha256'),'Lost direction evidence')
    ev=read(path)
    require(ev['shot']==order.parent.name and ev['file']==order.name and ev['kind']==info.get('kind')
            and ev['request_sha256']==layout['request_sha256'] and ev['director']['model']==reader.SOL
            and (ev['director']['effort']=='xhigh' or
                 (ev['director'].get('policy')==reader.STAGING_POLICY and ev['director']['effort']=='high'))
            and ev['map']==info.get('map')
            and ev['inputs'][0 if ev.get('map_first') else -1]==ev['map']
            and all(ev['director']['order'].get(k) is True for k in ('feasible','continuity','references','clear')),
            'Unconfirmed staging decision')
    require(order.parents[2].name=='production','Invalid shot evidence root')
    diagram(order.parents[3],ev['map'])
    if 'input_digests' in layout:
        require(ev['inputs']==layout['input_digests'],'Directed attachment order mismatch')
    return ev

def append_inputs(ep,shot,order,layout,files):
    ev=verify(order,layout)
    require(shot['id']==ev['shot'] and pinned(director.location(ep,shot['scene']),ev,'board'),
            'Scene changed since staging')
    inputs=supplement(ep,ev,files)
    require([sha(p) for p in inputs]==ev['inputs'],'Directed source changed')
    return inputs

def roles(files,layout,plan,extra=(),map_first=False):
    result=[]
    for i,f in enumerate(files,1):
        if i==(1 if map_first else len(files)):
            purpose=plan['cue']
        elif i==1 and 'surface_edit' in layout:
            purpose='base to edit'
        elif extra and str(f)==extra[0]['path']:
            purpose=extra[0]['role']
        elif 'avatar' in f.name:
            purpose='ink and texture only, omit this figure'
        elif f.name=='ELLIS-hairline.png':
            purpose='Ellis hairline and short stubble only, disregard its color and viewing angle'
        elif f.name=='EVA-left-band.png':
            purpose='Eva left ring placement only'
        elif f.name.endswith('-identity.png') or f.name.startswith('sheet-') or 'avatar' in f.name:
            who=f.name.split('-')[0] if 'identity' in f.name else f.parent.name
            purpose=who+' likeness only'
        else:
            purpose='shared materials and shape only'
        result.append(str(i)+' = '+purpose)
    return result

def clarify(request,files,layout,map_first=False):
    # Old orders and local edits end with the diagram. In new wide shots put it first.
    if map_first:
        # The old face pointer now names the diagram. Only use numbered roles.
        request=request.replace("First reference: face only.","")
    last=len(files)-int(not map_first)
    if 'hand_view' in layout:
        request=re.sub(r'(?i)the last attachment','Image '+str(last),request)
    n=last-int('hand_view' in layout)
    request=re.sub(r'(?i)\b(?:penultimate attachment|last reference|last attachment)\b','Image '+str(n),request)
    require('Image 0 ' not in request,'Unassigned reference in shot order')
    return request

def scale(plan):
    if (plan.get('shot')=='L101' and {'laptop','table','phone'} <= {b.get('label') for b in plan['boxes']}):
        return ('Use image 1 for camera position and relative heights. The far table edge screens the lower bodies. '
                'Place the closed laptop beside Zero’s face-down smartphone on that side of the table. Bare horizontal wood extends toward the camera. '
                'Follow the illustrations only for likeness, never for camera angle.')

    # A torso ending exactly on a desk edge is occluded, not a standing
    # figure whose feet should be shown at that height.
    figures=[b for b in plan['boxes'] if b['role'] in ('actor','back')]
    if figures and any(b.get('foreground') and b['role']=='set' and b['label']=='oak'
                       and all(f.get('base')==b['y'] for f in figures) for b in plan['boxes']):
        return ('Use image 1 for camera placement. The seated figures end at the far desk edge. '
                'The oak desk hides their laps. Preserve the requested action above the plain oak apron. '
                'Ignore the framing in the art references.')

    heads=[b['h'] for b in plan['boxes'] if b['role']=='actor']
    objects=[b for b in plan['boxes'] if b['role'] in ('hand','prop','grid')]
    notes=['Use image 1 as the camera template. Match its scale and negative space. Ignore the framing in all art references.']
    # A full-length adult can be standing or sitting. A reduced head-size
    # estimate fights the authored shoe line and makes the figure too squat.
    grounded=any(0<x.get('base',1000)<900 for x in plan['boxes'] if x['role'] in ('actor','back'))
    if grounded:
        notes[0]='Image 1 gives placement only. Preserve adult proportions and deep natural foreground within this crop. Ignore the framing in the art references.'
        if all(x.get('base',1000)<=675 for x in plan['boxes'] if x['role'] in ('actor','back')):
            notes.append('Keep the nearest full figure back in the middle distance. Leave a deep run of uninterrupted foreground below its lowest contour, including any visible trailing heel and ground contact. No enlarged foreground figure.')
    if heads and max(heads)<410 and not grounded:
        size=max(heads)
        fraction=min([(100,'a tenth'),(125,'an eighth'),(166,'a sixth'),(200,'a fifth'),(250,'a quarter'),(333,'a third'),(400,'two fifths')],key=lambda t:abs(t[0]-size))[1]
        notes.append('The largest fully visible head from crown to chin occupies about '+fraction+' of the picture height.')
    if plan.get('depth'):
        notes.append('Preserve the receding perspective of the mapped edges, with no camera roll.')
    if not grounded and objects and max(x['y']+x['h'] for x in objects)<=510:
        notes.append('Fit the full action above the midpoint. The lower half is continuous scene depth.')
    return ' '.join(notes)

def portrait_floor(b,p,plan):
    """Treat the quiet foreground as physical occlusion, without dropping story evidence."""
    if (plan.get('kind')!='close' or len(p.get('visible',()))!=1 or p.get('portrait') or p.get('detail')):
        return ''
    boxes=plan.get('boxes',())
    actors=[x for x in boxes if x['role']=='actor']
    if (len(actors)!=1 or actors[0]['label'].upper()!=p['visible'][0] or
            any(x['role'] in ('hand','shoulder','back','portrait','grid') for x in boxes)):
        return ''
    labels={x['label'] for x in boxes if x['role']!='actor'}
    text=p['still'].lower()
    if (b.get('episode')==2 and b.get('scene')==4 and p['id']=='L062'
            and p['visible']==['ZERO'] and actors[0].get('look')=='l' and labels=={'lamp'}
            and all(k in text for k in ('profile','passenger-window height','lamp','hinge'))):
        return ("In left-facing profile let the near shoulder hide the shirt buttons below the olive collar, "
                "end the amber rim at the shoulder crest, and frame the closed side pane between its pillars "
                "so the lower third holds only dark glass at left and matte jacket at right.")
    if b.get('episode')==2 and p['id'] in ('L051','L205') and p['visible']==['ELLIS'] and labels=={'tie'}:
        return ("Frame the entire loose knot between blue collar points just above the lower third, "
                "leaving a long uninterrupted blade against the shirt below it.")
    if labels or re.search(r'\b(?:hands?|fingers?|thumbs?|wrists?|rings?|pockets?|cuffs?|buttons?|ties?|knots?|'
                           r'scarf|sleeves?|grip|phone|cups?|mugs?|bill|paper|coins?|coaster|edge|foreground|bottom)\b',text):
        return ''
    return ("Keep the full chin, collar detail and light accents above the lower third, "
            "letting only plain fabric folds and quiet set tones continue to the lower edge.")


def ground_material(body,episode,key):
    # A relative position on one surface is safer than a screen coordinate
    # without a named substrate. Never alter the approved frame or a workpiece.
    old='Where tabletop is exposed, retain its fine diagonal scratch on the wood high in the shot, both ends clear of the near foreground.'
    fixed=('On exposed tabletop only, keep the short oblique scratch in the wood grain near the action. '
           'Both ends lie on that horizontal surface above the near foreground.')
    def locate(line):
        if line.startswith('Cinematic frame:'):
            return line
        line=line.replace(old,fixed)
        if episode==2 and key=='L228':
            line=line.replace('Small drive plugged in at side if visible. Fine diagonal scratch high in wood.',
                'At right a single small metal USB drive sticks out from the laptop side port beside the planted end of the dish. '
                'Leave air between drive and dish. Directly in front of this port a thin pale diagonal scratch crosses the TABLETOP grain. '
                'Both ends rest on the horizontal wood above the near foreground. Smooth unmarked wall.')
        return line
    return '\n'.join(locate(line) for line in body.split('\n'))


def camera_copy(body,episode,key):
    # On a redesigned master or second setup a previous pose can conflict
    # with the new blocking. The director sees all notes, Chat gets one pose.
    from shot_layout import _MASTER
    if episode!=2 or (key not in _MASTER and key not in {'L014','L025','L036','L038','L062','L111','L116','L122','L195','L205'}):
        return body,[]
    cues=[]
    kept=[]
    for line in body.splitlines():
        if re.match(r'^Staging refinement [0-9]+ \(keep all story details\): ',line):
            cues.append(line.partition(': ')[-1])
        elif line.strip():
            kept.append(line)
    return '\n'.join(kept),cues

def anchor_composition(b,p,plan):
    """Opt in only for the three independent medium shots."""
    if (b.get('episode')!=2 or plan.get('kind')!='medium' or not p.get('keyframe')
            or p.get('match') or p.get('id')!=plan.get('shot')):
        return ''
    key=p['id']
    labels={x['label'] for x in plan['boxes']}
    if (key=='L228' and b['scene']==12 and p['visible']==['ZERO']
            and 'pushes a round coaster into the gap with two fingers' in p['still']
            and {'dish','coaster','hand'}<=labels):
        return ('Keep the right end planted, tilt the casserole up on the left and let its base '
                'hide the right half of the cork rim, with a wedge of shadow beneath and two bare '
                'right fingertips touching the exposed left arc.')
    if (key=='L208' and b['scene']==11 and p['visible']==['ELLIS']
            and 'left palm opens toward the empty bench seat' in p['still']
            and {'bench','hand','reflection'}<=labels):
        return ('Keep the open hand level with the visible trouser waistband. Leave air below his '
                'belt-high left fingertips and above the vacant seat. Cool fill shows pale blue collar and cuff.')
    if (key=='L242' and b['scene']==13 and p['visible']==['EVA']
            and 'robe sleeve brushes the receipt box' in p['still']
            and {'bill','hand','box','envelope'}<=labels):
        return ('Let the low counter light catch both ends of a short pale diagonal scratch '
                'across the grain in a clear patch of dark wood just in front of the box, '
                'above the lower third.')
    return ''

def gesture(b,p,plan,body):
    # The untried matched-shot path in shot_layout preserves a richer base
    # brief than the retry path. Recover its shot-specific occlusion too.
    from shot_layout import _VISIBLE_GESTURE
    pose=_VISIBLE_GESTURE.get(p['id'],'') if b['episode']==2 else ''
    notes=[pose] if pose and pose not in body else []
    if b.get('episode')==2 and b.get('scene')==12:
        # L228 and L230 independently pin the same serving dish. The wide
        # before the coaster has no match image of its own.
        if p['id'] in ('L226','L227','L229','L231','L232','L236','L237'):
            notes.append('Within this crop the baking dish is cream ceramic, rectangular with rounded corners, '
                         'two short ear handles and a fitted cream cover with one central knob. Any steam escapes at its seam.')
        if p['id'] in ('L226','L232','L236') and 'EVA' in p.get('visible',[]):
            notes.append('Fold the striped towel over both grips so it wraps the knuckles on both sides. '
                         'Show rolled cuffs, wrists and thumb tips above the cloth. Both sets of curled fingers '
                         'are inside the folds, with a pinch of fabric at each handle proving her grip.')
        if p['id']=='L232' and 'empty chair' in p['still']:
            notes.append('Across the empty chair keep the short tabletop scratch on the dish side. '
                         'It slants up-right in front of Eva’s inner grip, right of the amber pendant reflection. '
                         'Smooth wood beneath the laptop at left.')
        if p['id']=='L237' and 'eases the towel' in p['still']:
            notes.append('Her working wrist enters from the central shoulder behind the pan. '
                         'Keep the right thumb and index pinching the upper towel fold, other fingers behind the cloth. '
                         'Show air between the handle and the clearing towel. Keep both ends of the tabletop scratch '
                         'on open wood in front of the towel, right of the pendant reflection, slanting up-right.')
        if p['id'] in ('L238','L239') and 'browned corner' in p['still']:
            notes.append('The same cream ceramic dish is now uncovered for serving. Where visible, '
                         'keep its rounded corners and short side handles. The cover is outside this shot.')
    if b.get('episode')==3 and b.get('scene')==1 and p['id']=='L001' and {x.get('label') for x in plan['boxes']}=={'concrete','phone','cord','spur'}:
        notes.append('Tilt one closed worn black flip phone up at left, in profile. Only the round right hinge corner touches a bright ridge of grit. '
                     'A wedge of daylight runs under the entire shell, widest at the left latch. '
                     'Its doubled yellow loop bows left and returns into a left-opening undercut. '
                     'An overhanging lip integral to the concrete pins the small bend from above. Hide the end under that lip. No loose stone or hands.')
    elif b.get('episode',0)>2 and {x.get('label') for x in plan['boxes']}=={'concrete','phone','cord'}:
        contact='latch end' if b.get('episode')==3 and b.get('scene')==1 and 'wheel stop' in b.get('axis','').lower() else 'indicated end'
        notes.append('One closed, worn black clamshell phone seen edge-on. Its yellow doubled loop runs from '
                     f'the {contact} toward the loop marker. Let the specified hinge corner touch a raised grain. '
                     'A narrow wedge of shadow opens under the opposite end. Keep the loop and the handset clear of the '
                     'plain, vertical concrete face below. No human figure or hand.')
    if b.get('episode')==3 and b.get('scene')==1 and 'disc' in p['still'].lower() and 'ZERO' in p['visible']:
        notes.append('Above Zero is one circular architectural emblem fixed to the facade, half sun and half moon, entirely unlettered. '
                     'Preserve both halves inside a single disc. Dawn sky remains plain.')
        if p['id']=='L002' and 'MAX' in p['visible']:
            notes.append('Max raises his pupils just enough to meet Zero’s eyes directly across the wheel stop. '
                         'Zero returns that look at Max. Keep the line of sight between their eyes well below the high emblem.')
    extra=anchor_composition(b,p,plan)
    if extra:
        notes.append(extra)
    if (b.get('episode')==2 and p.get('id')=='L102'
            and 'feeds coins into the slot' in p['still'] and p['visible']==['MAX']):
        notes.append('The black slot crosses the coin vertically. A thin silver semicircle protrudes '
                     'from the slit. His index fingertip presses its outer edge toward the machine. '
                     'The thumb has released it and curls back into his palm. Opposite the machines the bench runs '
                     'lengthwise along the right wall. Its seat faces across the aisle, toward the washer doors '
                     'at screen left. See its short near end at far right, with the slats receding toward the aisle’s vanishing point.')
    if b.get('episode')==2 and b.get('scene')==6 and p.get('id')=='L106':
        notes.append(frame_plan.LAUNDRY_WIDE_CUE)
        notes.append('Two people, both in the middle distance. Their reflections are partial warped traces, '
                     'one in each curved door. Zero has empty hands, a ring only where naturally legible in this wide.')
    if b.get('episode')==2 and p.get('id') in frame_plan.EP02_RETRY_CUES:
        notes.append(frame_plan.EP02_RETRY_CUES[p['id']])
    if b.get('episode')==2 and b.get('scene')==8 and p.get('id')=='L141':
        notes.append('The map lies flat on the acrylic. Its only lifting corner is the upper right, '
                     'right beneath the heel of Max’s actual palm. The paper edge disappears under the palm, '
                     'then reappears flush to the glass. His bent sleeve leads into this contact. '
                     'The other three corners lie flat. No raised idle palm or gap at the point of pressure.')
    if b.get('episode')==2 and b.get('scene')==7 and p.get('id')=='L133':
        notes.append('The brass stair rail runs behind and below the dark edge of the clipboard. '
                     'Show a visible length of that rail continuing past the supporting forearm and a small separation '
                     'between the rail and the board edge. Keep the little clipboard clip distinct near the duplicate.')
    if b.get('episode')==2 and b.get('scene')==15:
        if p.get('id')=='L291':
            notes.append('Her left palm lies on the lid with the back of the hand visible. Trace one wrist into '
                         'four lightly separated fingers and the thumb. Show one narrow band at the base of the '
                         'finger beside the little finger. The other fingers remain bare.')
        elif p.get('id')=='L293':
            notes.append('Eva’s robe crosses naturally at the chest. The waist tie stays below this crop. '
                         'She turns her pupils toward the same side as the pale bedroom doorway light. '
                         'Her chin and the relaxed shoulders fill the portrait, with only soft folds below.')
        elif p.get('id')=='L294':
            notes.append('Shift her chair back from the table enough to see the clear gap at her knees. '
                         'Place the open envelope beside her elbow within easy reach, separated from '
                         'the shut laptop and her everyday phone. Keep the floor open beneath the chair feet.')
    if b.get('episode')==2 and b.get('scene')==4 and p.get('visible'):
        # Passenger-side closeups can be misread as cabin shots. Establish
        # where the lens lives even when the approved anchor has a tighter crop.
        notes.append('Exterior. Camera and actors in the open air on the service lane beside the parked car. '
                     'Where visible the closed side window is beside them. Blue sky or fence behind the actors.')
    if b.get('episode')==2 and p['id']=='L083' and 'box at table height' in p['still']:
        notes.append('See a narrow horizontal shelf of sharply focused table in front of the box and cuff at mid-height. '
                     'One short pale diagonal scratch crosses that grain under the box corner. Show both ends before '
                     'the wood falls out of focus. One small rust-brown tea spot beside the near cuff button, distinctly '
                     'separate from its shadow. Let the jacket cover the fingers beyond this cuff.')
    if b.get('episode')==2 and p['id']=='L077' and 'front bumper' in p['still']:
        notes.append('Vincent walks into depth past the bumper. His nose and pupils follow his stride toward the distant lamps. Keep the full trailing sole against the far pavement, with a long stretch of clear road nearer us.')
    if b.get('episode')==2 and b.get('scene')==4 and p.get('visible')==['ZERO']:
        if p['id']=='L068' and 'across the passenger mirror' in p['still']:
            notes.append('In front of the fence Zero stands facing the lens. Project the entire exterior mirror '
                         'at middle left beside his cheek. His pupils turn left past the mirror. Two bright amber dots, '
                         'one on each lens away from the pupils. His near lapel closes over the shirt below its collar.')
        if p['id']=='L064' and 'door seam below' in p['still']:
            notes.append('Sight diagonally along the door. Show a short shut seam under the elbow above the handle. '
                         'The near jacket panel masks the descending seam and shirt placket below chest level. '
                         'Keep the falling bare hand clear of it. Plain paint below left, plain jacket below right.')
        elif p['id'] in ('L070','L073') and 'pockets' in p['still']:
            notes.append('Tuck both elbows back. Both sleeves end at pocket mouths high beside the jacket closure. A long plain jacket skirt continues beneath both wrists. '
                         'Only the broad unbroken folds below the pockets and diffuse set tones reach the bottom.')
    people=[box for box in plan['boxes'] if box['role']=='actor']
    if (people and not (b['episode']==2 and p.get('id') in ('L070','L073','L102')) and plan['kind'] in {'wide','medium','two-shot','over-shoulder'}
            and max(box['h'] for box in people)<=225):
        notes.append('Account for the resting arms too. Keep even the lowest visible fingertip above the lower third line. '
                     'Let the set or clothing continue below. Do not invent a gesture or reveal hidden hands.')
    return ' '.join(notes)

_CROSS={
 ('L101','L106'):'only the chrome rims, washer enamel and the blue window light in the same room. The wide sees the straight aisle and bench. No convex viewpoint, loose cuff or suspended water',
 ('L001','L023'):'closed phone casing, short yellow curl and scratched wood',
 ('L002','L024'):'kitchen geography, shirt and matching light from this new angle',
 ('L001','L025'):'phone casing, hinge attachment, wood and yellow cord only. Follow the new opening action',
 ('L041','L062'):'Zero’s dark office jacket and creased olive shirt only. New exterior, blue dusk with amber yard light',
 ('L052','L078'):'right pocket shape and exposed drive edge only. Use the new dusk light and the card action',
 ('L062','L083'):'Zero’s clothes only. Jacket now carried over his forearm, warm kitchen light',
 ('L079','L085'):'pocket fabric and card stock only where visible. The jacket is now on his forearm indoors',
 ('L106','L142'):'Zero and Max garment materials only. Max’s bomber is now zipped to the neck. Daylight at the outdoor shelter',
 ('L106','L183'):'Zero and Max garment materials only. Zero’s jacket is open now. Bench outside in afternoon light',
 ('L106','L222'):'jacket pocket construction only. Empty evening kitchen, jacket hanging on its hook',
}

def anchor_role(b,p,shot,index,files,layout,names,body):
    """Specify what crosses a cut, keeping the signed shot and attachment order intact."""
    if 'surface_edit' in layout or len(shot.get('anchors',{}))!=1:
        return body
    src=next(iter(shot['anchors']))
    pos=next((i for i,f in enumerate(files) if f.name==src+'.png'),None)
    if pos is None or src not in index:
        return body
    before=index[src]
    here=index[p['id']]
    material=shot_focus.MATERIAL_CROPS.get(p['id'])
    if material and src==material[1] and layout.get('projection')==shot_focus.PROJECTIONS[p['id']]:
        tag='Image '+str(pos+1)
        role=material[-1]+' only. Derive camera, posture and action from the current plan.'
        names[pos]=str(pos+1)+' = '+role
        return re.sub(r'^'+tag+r' is approved for continuity of .*$',tag+' supplies '+role,body,flags=re.M)
    if b['episode']==2 and src=='L228' and p['id'] in ('L234','L235','L236','L237'):
        names[pos]=str(pos+1)+' = table and dish finishes only. Use the present lid, drive and dish states.'
        return body.replace('is approved for continuity of shared objects and set. Keep their shapes, materials and handedness.',
                            'supplies table and dish finishes only. Use the present lid, drive and dish states.')
    material_insert=(b['episode']==2 and (src,p['id'])==('L101','L106'))
    if not material_insert and before['setting']==here['setting'] and before['scene']==here['scene']:
        return body
    role=_CROSS.get((src,p['id'])) if b['episode']==2 else None
    if not role:
        role=('only the outlines and materials of explicitly recurring items visible now. '
              'Use this scene’s wardrobe, object state, setting and light. Discard incidental scenery and poses')
    tag='Image '+str(pos+1)
    names[pos]=str(pos+1)+' = '+role
    old=tag+' is approved for continuity of shared objects and set. Keep their shapes, materials and handedness.'
    if old in body:
        return body.replace(old,tag+' is approved for continuity of '+role+'.')
    # Preserve a specific transfer or a shot-specific repair already present.
    if tag+' is approved for continuity of ' in body:
        return body
    return body+'\n'+tag+' supplies '+role+'.'

def cutaway_light(b,p):
    if (b.get('episode')!=3 or b.get('scene')!=1 or p.get('portrait') or p.get('visible') or p.get('detail')):
        return ''
    text=p['still'].lower()
    if 'water tower' in text:
        return 'Dawn catches the blank tank above the roof. Pale sky behind it. Empty skyline.'
    if (('hinge' in text or 'flip' in text) and 'storefront' in b.get('axis','').lower()
            and 'wheel stop' in b.get('axis','').lower()):
        return ('Daybreak in the paved strip-mall parking lot. Raking dawn light catches the rough concrete wheel stop. '
                'The parallel storefront fills the soft background, with blurred vertical window frames and the shop plinth. '
                'No open horizon, writing or figures.')
    if ('hinge' in text or 'flip' in text) and ('concrete' in text or 'wheel stop' in text):
        return 'Dawn grazing the rough concrete wheel stop. Dry grit catches the light. The entire background stays defocused.'
    return ''


def concise_direction(body,b,p):
    """Trim generated scaffolding after numbering and relighting reference roles.

    New diagram-led shots only. Preserve the locked frame verbatim, all authored
    custom lines and any unfamiliar form of a template. Never used on a workpiece.
    """
    import shot_layout as sl
    lines=[]
    key=p['id'] if b['episode']==2 else ''
    for line in body.splitlines():
        if line.startswith("Cinematic frame:"):
            lines.append(line)
            continue
        if b.get('episode')==2 and b.get('scene')==12 and 'EVA' in p.get('visible',[]):
            line=line.replace('EVA: Chestnut waves,','EVA: Shoulder-length chestnut waves,')
            line=line.replace('EVA 38, chestnut waves,','EVA 38, shoulder-length chestnut waves,')
        # A scene axis can include several future movements. It is still
        # reviewed by both readers, but should not populate a still with
        # the objects or poses of a different beat.
        if (b.get('episode')==3 and b.get('scene')==6 and '7:10' in b.get('axis','')
                and 'rear shelf' in b['axis'].lower() and 'kitchen' in b.get('set','').lower()):
            if line.startswith('Blocking context within this crop only:'):
                if frame_plan.kitchen_reverse(b,p):
                    line=('View from the near side across a dark wood table. Eva looks down-right and Zero up-left. '
                          'They meet each other’s eyes. Her hands are behind the far edge. His hands are in his lap. '
                          'A closed laptop and a separate face-down phone near Zero are the only objects on this tabletop. '
                          'The rear shelf has a family frame at left and a receipt box at right.')
                else:
                    line='Keep the near-side axis. Gray morning light from the blinds. Show only the subject of this shot.'
            if line.startswith('Light and surroundings, only inside the requested crop:'):
                line='Gray morning light. Where the dark horizontal tabletop is visible, retain its fine diagonal scratch by the action.'
            if line.startswith('Director focus within this crop:'):
                continue
        if key=='L240' and (line==sl.foreground(key) or line.startswith(sl.foreground(key)+' Freeze this single instant.')):
            line=('From the doorway, both diners seated under the amber pendant. The table screens the resting hands. '
                  'Keep both place settings, the chair feet and the soles of his shoes near mid-height. The lower third is open flooring.')
        if light:=cutaway_light(b,p):
            if line.startswith(('Blocking context within this crop only:','Director focus within this crop:')):
                continue
            if line.startswith('Light and surroundings, only inside the requested crop:'):
                line=light
        if key and (lid:=shot_focus.closing_lid(b,p)):
            line=line.replace('Laptop display turned away from camera.',lid)
        if key=='L076':
            line=line.replace('into amber light beneath his chin','into amber light beside his beard at jaw height')
        if key=='L078' and line.startswith('Light and surroundings, only inside the requested crop:'):
            line='Deep blue dusk and a thin amber reflection along one fabric ridge. Only pocket cloth at all edges.'
        if key=='L009' and 'cuff button beside the tea stain' in p['still']:
            if line=='Eva and Zero: where exposed, one thin gold band at root of LEFT ring finger beside pinky. All other fingers bare.':
                line="Only Zero's bare right fingertips show. His left hand and Eva's hands are screened by the far table edge."
            if line in (sl.DESIGN_PREFIX+sl.staging()[key],'Staging refinement. '+sl.DESIGN_PREFIX+sl.staging()[key]):
                line=("Shot design: Low two-shot down the table. Bend his right arm across his chest. Eva looks at "
                      "a bright glint on the button in the very center of one silver light stripe. The dried tea spot "
                      "touches the upper side of this fastened button. Open wood below.")
        # A hidden hand cannot transfer a wedding ring onto the visible one.
        # Only physical poses locked for the indicated episode and wearer.
        if key and line.startswith(('ZERO ','EVA ')):
            owner=line.split()[0]
            pose=sl._VISIBLE_GESTURE.get(key,'')
            who=set(p['visible']+p['detail']).intersection({'ZERO','EVA'})
            hidden_pair=who=={'ZERO','EVA'} and key in ('L093','L237','L238','L240')
            screened=key in ('L070','L073','L083','L112','L116','L189','L197','L233','L246','L250','L293','L294')
            cloth_grip=(key in ('L226','L232','L236') and b.get('scene')==12 and owner=='EVA'
                        and 'EVA' in p.get('visible',[]))
            if ((cloth_grip or hidden_pair or (who=={owner} and ('bare right' in pose or screened)))
                    and not re.search(r'left (?:finger|hand|thumb|palm|ring)|wedding|gold band',p['still']+' '+(pose if key=='L239' else ''),re.I)):
                clause=director.IDENTITY[owner].partition(' One thin gold wedding band')[2]
                if clause:
                    line=line.replace(' One thin gold wedding band'+clause,'')
        if key=='L102' and line in (sl.DESIGN_PREFIX+sl._MASTER[key][0],
                                   'Staging refinement. '+sl.DESIGN_PREFIX+sl._MASTER[key][0]):
            line=('Shot design: Standing Max, right of frame in profile, looks down at the return tray. '
                  'Just above the tray his fingertip finishes pushing one coin into the vertical slit. '
                  'Follow one continuous olive sleeve from the camera-side shoulder to the bent elbow and pushing wrist. '
                  'His far arm is hidden. Below his jacket hem a thigh fold flattens against the enamel '
                  'beside the tray. Include the whole contact patch and a long run of work trousers beneath it.')
        if key=='L102' and line==sl._MASTER[key][1]:
            line=('Max alone. Maroon under faded olive. Bright morning windows behind him cast pale blue daylight '
                  'on two chrome washer rims. Overhead white tubes. The bench and washer row run parallel. '
                  'From this angle the bench is side-on and faces the machines.')
        if key=='L062' and line==sl.foreground(key):
            line='At mid-height the lit shoulder crest meets the shadow below it. Keep the shut glass seam above that level.'
        if key=='L025' and line==sl.foreground(key):
            line='Keep the whole hand and handset above the empty near tabletop. The scratch lies in the wood beneath the hinge.'
        if key=='L014' and line in (sl.DESIGN_PREFIX+sl.staging()[key],
                                    'Staging refinement. '+sl.DESIGN_PREFIX+sl.staging()[key]):
            line=sl.DESIGN_PREFIX+frame_plan.EP02_RETRY_CUES[key]
        if key=='L014':
            line=line.replace('blinds left and door right','blinds left and open doorway to the dark hallway at right')
        if key=='L122' and line in (sl.DESIGN_PREFIX+sl.staging()[key],
                                   'Staging refinement. '+sl.DESIGN_PREFIX+sl.staging()[key]):
            line=('Shot design: Back of LEFT hand toward lens. Wrist enters from left and four spread fingers point right. '
                  'From top down: short bare pinky, ring finger with band at its base, long bare middle, bare index. '
                  'Thumb below dents the soft corner of the blank raised flap. Soft brass below the paper.')
        if key in ('L036','L038'):
            line=line.replace('Day 3, dawn, kitchen only. Amber edge light and silver blind stripes cross the scratched dark wood.',
                              'Dawn in the kitchen. Behind him an open doorway frames the empty shadowed hallway. Amber rim, silver blind stripes on visible wood.')
        if key=='L208':
            line=line.replace('Left elbow at his side, extended forearm level with belt buckle, open palm over seat.',
                              'Left elbow relaxed at his side, open palm toward seat at waistband height.')
        line=line.replace('Fine diagonal scratch above center if tabletop exposed.',
                          'On exposed horizontal tabletop only, a short diagonal scratch across the grain by the action.')
        if line=='Within this crop only: Only if tabletop wood is exposed, keep its fine diagonal scratch sharp, both ends high in frame.':
            if any('scratch' in item and 'horizontal surface' in item for item in lines):
                continue
            line='If tabletop is exposed, show both ends of a short diagonal scratch across that horizontal wood by the action.'
        if line=='Keep that lowest detail halfway down the image. Keep the entire lower third quiet, using natural perspective all the way to the edge. Respect deliberate crops. No drawn guide.':
            line='Quiet lower third. Continuous perspective. Respect the crop. No drawn guide.'
        if line=='Preserve this foreground depth. Keep the whole lower third clear of hands, faces and clues. One continuous view.':
            line='Continuous foreground. No hands, faces or clues in the lower third.'
        identity='Use only facial structure, hair and age. Re-light each face entirely for this shot. Pose, clothes and surroundings come from the scene.'
        if line.startswith('Illustrated likeness order: ') and line.endswith(identity):
            line=line.removesuffix(identity)+'Match only face, hair and age. Follow scene light, pose and clothing.'
        if line:
            lines.append(line)
    return '\n'.join(lines)


def place_lens(body,lens):
    start,_,rest=body.partition('\n')
    return '\n'.join([start,lens,rest])

def context(b,p,shot,ep,record,plan):
    panels=b['panels']
    index=panels.index(p)
    spec=shot_focus.review_spec(ep,shot,daily.path_in(ep,shot['prompt']).read_text())
    spec=spec.split('\nAttachment ')[0].split('\nLast attachment:')[0]
    prior={k:str(v)[:280] for k,v in record.get('fixes',{}).items() if k in memory.HINT}
    if record.get('checks',{}).get('composition') is False:
        if record.get('subtitle_intrusion') is True:
            prior['composition']=('Find the lowest edge of every clue, hand and meaningful wardrobe detail. '
                                  'Choose a physical foreground to occlude the continuation of each edge below it. '
                                  +prior.get('composition',''))[:410]
        else:
            prior['composition']=('Clearance alone did not resolve the framing. Reconstruct the camera, near and far limbs, '
                                  'contact points, eyeline, foreground and background from the locked moment. '
                                  +('' if record.get('panel',{}).get('escalate') else prior.get('composition','')))[:410]
    # Legacy boards put the dramatic turn of the entire scene in every
    # unnamed panel. It is not a second, immutable action in this cut.
    # Preserve the specific shot note if present, otherwise bind the
    # director to the actual instant and any signed object transition.
    beat=shot_focus.scene_evidence(b,p) or p['still']
    return dict(locked=spec,axis=director.sets.blocking(b,p),beat=beat,neighbours=[
        panels[j]['still'] if 0<=j<len(panels) else 'scene boundary' for j in (index-1,index+1)],
        geometry={k:plan.get(k) for k in ('kind','boxes','gaze','safe_y','horizon')},
        prevention=memory.lessons(ep,plan['kind']),
        failures=prior,
        disputed=record.get('panel',{}).get('disputed_gates',[]))

def direct(ep,shot,order,digest,record,request,layout):
    key=shot['id']
    b,p=shot_focus.get_panel(ep,shot)
    root=memory.home(ep)
    index=read(root/'index.json')['shots']
    if key not in index:
        index=prepare_episode(ep)['shots']
    entry=index.get(key)
    require(entry and pinned(director.location(ep,shot['scene']),entry,'board'),'No signed shot map')
    plan=entry['plan']
    require(plan==json.loads(json.dumps(frame_plan.plan(b,p))),'Outdated camera plan')
    path=proof_file(order)
    require(not path.is_symlink(),'Unexpected direction link')
    refs=daily.refs_for(shot,ep)
    with tempfile.TemporaryDirectory(prefix='staging-',dir=order.parent) as tmp:
        base=originals(ep,shot,refs,Path(tmp),digest,record,layout)
        if path.exists():
            ev=read(path)
            require(ev['brief']==digest and ev['shot']==key and ev['file']==order.name and
                    ev['base']==sha_text(request) and ev['board']==entry['board'],'Different unfinished direction')
            files=supplement(ep,ev,base)
            require([sha(x) for x in files]==ev['inputs'],'Unfinished staging changed')
        else:
            guide=bank.select(ep,b,p,refs)
            require(guide['sources'],'No verified illustrated cast reference')
            ev=dict(shot=key,file=order.name,brief=digest,kind=entry['kind'],board=entry['board'],
                    map=entry['map'],map_first='surface_edit' not in layout,base=sha_text(request),additional=guide['additional'],sources=guide['sources'])
            if ev["map_first"] and not base and not ev['additional']:
                require(not p["visible"] and not p["portrait"],"Missing visible identity")
                style_path,ev['style_only']=style_source(ep)
                if str(style_path.relative_to(ep.parent.parent)) not in ev['sources']:
                    ev['sources'].append(str(style_path.relative_to(ep.parent.parent)))
            emphasis(p,plan,base,ev)
            files=supplement(ep,ev,base)
            ev['inputs']=[sha(x) for x in files]
            names=roles(files,layout,plan,ev["additional"],ev['map_first'])
            body=clarify(request,files,layout,ev['map_first'])
            old_notes=[]
            if ev['map_first']:
                body=ground_material(body,b['episode'],key)
                body,old_notes=camera_copy(body,b['episode'],key)
                lens=scale(plan)
                lower=portrait_floor(b,p,plan)
                if lower:
                    lens+=' '+lower
                if ev.get('style_only'):
                    lens+=' Borrow only line weight, paper grain and paint handling from the illustration. Keep every person outside this frame.' if not p['detail'] else ' Borrow only ink texture and paint handling. Show only the specified body detail, no face.'
                pose=gesture(b,p,plan,body)
                if pose:
                    lens+=' '+pose
                if ev.get('ellis_scalp'):
                    lens+=' For Ellis follow the original hairline in image 2. Millimeter dark stubble flat against the skull and high recessed temples. Match the scene lighting.'
                body=anchor_role(b,p,shot,index,files,layout,names,body)
                body=place_lens(concise_direction(body,b,p),lens)
            box=context(b,p,shot,ep,record,plan)
            if old_notes:
                box['earlier_pose_suggestions']=old_notes
                box['selection_rule']='Use earlier suggestions only where compatible with the new shot design. Resolve any conflict in favor of the locked frame. Commit to one physically possible gesture.'
            coaching=memory.refine(ep,entry['kind'],p['still']+' '+body)
            box['prevention']=list(dict.fromkeys(coaching['cue']+box['prevention']))[:3]
            ev['coach']=coaching
            if coaching.get('rehearsal') and ev['map_first']:
                box['rehearsal']=memory.REHEARSE[coaching['rehearsal']]+(
                    ' Work this out privately. Use only a single concrete result in stage or keep. Never request variations or multiple images.')
            if record and record.get('ok') is False:
                # The panel may have redacted its summary after a disagreement.
                # Preserve the shared issue without replaying incompatible fixes.
                relevant=set(memory.tags(p['still']+' '+body))
                box['prior_topics']=[memory.SKILLS[k][1] for k in memory.failed_topics(record) if k in relevant][:3]
                box['prior_scope']=('Use earlier observations only when they materially affect the locked action, '
                                    'recognizable continuity or readability. Ordinary lower clothing, '
                                    'incidental folds and unimportant trim need no corrective instruction.')
            proof=read(memory.home(ep)/'lessons.json',{})
            window=proof.get('window',{})
            # A revised brief changes the digest and resets the per-brief
            # attempt counter, but it does not make this shot a first take.
            previous_shot=read(ep/'production/images'/(key+'.json'),{})
            retry_order=bool(record) or previous_shot.get('ok') is False
            protect_first=(not retry_order and not (
                proof.get('verified') is True and proof.get('errors')==0 and
                window.get('first')==100 and window.get('accepted',0)>=90 and
                window.get('scenes',0)>=5 and window.get('kinds',0)>=3))
            if protect_first:
                # The primary reader sees the map and original attachments before spending an image.
                ev['first_pass_watch']=dict(first=window.get('first',0),accepted=window.get('accepted',0))
                box['first_take_check']=(
                    'Check this newly staged setup against the most similar failed beats. Resolve only '
                    'evidence present now. Name one unmistakable silhouette or visible material boundary '
                    'for the action, the exact eyeline or object state, and a quiet physical foreground '
                    'if missing. Keep any unrelated fingers or detail outside this crop. Do not remove '
                    'required contacts. Never move a clue into another shot.')
            proposal=reader.TASK+json.dumps(dict(**box,proposed=body,roles=names),ensure_ascii=False)
            sensitive=bool(p.get('detail') or p.get('portrait') or record.get('panel',{}).get('escalate'))
            verdict=reader.decision(proposal,files,sensitive=sensitive)
            require([sha(x) for x in files]==ev['inputs'],'Staging material changed under review')
            vote=verdict['order']
            # Local edits must never turn into new staging directions.
            notes=[] if layout.get('surface_edit') else [vote['stage'],vote['keep']]
            lines=body.splitlines()
            require(lines and any(s.startswith('Cinematic frame:') for s in lines),'No locked frame in order')
            lines[0]='Deliver exactly one image file. Do not generate alternative versions or a comparison sheet. '+lines[0]
            split=2 if ev['map_first'] else 1
            text='\n'.join([*lines[:split],*notes,*lines[split:],'Reference roles in order. '+' / '.join(names)])
            ev.update(director=verdict,roles=names,prevention=box['prevention'],request=text,
                      at=daily.now().isoformat(),proposal_sha256=sha_text(proposal),request_sha256=sha_text(text))
            require(path==proof_file(order) and not path.exists() and not path.is_symlink(),
                    "Refuse to replace an existing source with a shot order")
            write(path,ev)
    layout['cinema']=dict(cohort=memory.COHORT,kind=ev['kind'],sha256=sha(path),map=ev['map'])
    layout['request_sha256']=sha_text(ev['request'])
    verify(order,layout)
    return ev['request']

def review(ep,shot,picture,refs,record):
    import quality_panel
    # Quarantine the first vote while the independent check is pending. A restart
    # or failed second reader must never cause a new billable Chat generation.
    cache=picture.with_suffix('.playback-primary.json')
    pins=[sha(x) for x in [picture,*refs,director.locked(ep,shot['id']),picture.with_suffix('.json')]]
    require(not cache.is_symlink(),'Unexpected review cache')
    if not cache.exists():
        first=daily.review_image(ep,shot,picture,refs,record)
        write(cache,dict(inputs=pins,first=first))
    data=read(cache)
    require(data['inputs']==pins,'Primary review evidence changed')
    # The first vote decides whether a second one can affect diagnosis,
    # a local repair or approval. Do not spend the second vote in advance.
    result=quality_panel.second_review(ep,shot,picture,refs,record,data['first'],reader.invoke)
    require([sha(x) for x in [picture,*refs,director.locked(ep,shot['id']),picture.with_suffix('.json')]]==pins,
            'Picture changed during independent review')
    return result

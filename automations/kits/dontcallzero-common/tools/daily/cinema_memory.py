"""Count original Chat takes across the series, never infer success from a file count."""
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
import re
import daily

COHORT="dcz-board-chat-v1"
LIMIT=100
HINT={
 "scene_wardrobe":"Check the scene garment, sleeve endpoint, wearer side and material against the signed wardrobe before using a face sheet.",
 "screen_direction":"Trace the camera side and eye target. Keep screen side distinct from anatomical side.",
 "composition":"Project the complete action high against a natural foreground. Name what plausible material continues past the lowest fingertip.",
 "story_clue":"Use silhouette, overlap, contact shadow or contrast to make the specified story evidence unambiguous.",
 "anatomy":"Account for every visible limb, joint, contact and occlusion from shoulder to fingertip. Eliminate gratuitous hands.",
 "props":"Check the number and orientation of each physical object against its state now. Distinguish an object from a reflection.",
 "continuity":"Check the distinctive hairline, face shape or set landmarks. Never inherit incidental costume or extra objects from a reference.",
 "no_artifacts":"Avoid incidental labels, doubled objects and decorative framing.",
 "lighting":"Keep the actual scene key light and shadow direction even if the portrait sheet has studio lighting.",
 "dimensions":"Preserve a single wide native 16:9 canvas."
}

def home(ep):
    return ep/'production/director/previs-v1'

def rate(data):
    n=len(data)
    wins=sum(r['ok'] for r in data)
    return dict(first=n,accepted=wins,percent=round(wins*100/n,1) if n else None)

def metrics(rows,invalid=0):
    """Use the first chronological, explicitly attested attempt only. Never reset on prompt changes."""
    rows=sorted(rows,key=lambda r:(r['time'],r['shot'],r['stem']))
    seen=set()
    fresh=[]
    repeated=[]
    issues=Counter()
    causes=Counter()
    edits=[]
    history=defaultdict(Counter)
    last={}
    for r in rows:
        key=r['shot']
        if r['current']:
            if r['first'] and key not in seen:
                fresh.append(r)
            else:
                repeated.append(r)
            if r['edit']:
                edits.append(r)
            causes[r['cause']]+=1
            issues.update(r['failed'])
        # At most one observation per shot for the feedback histogram.
        last[key]=r
        seen.add(key)
    for r in list(last.values())[-500:]:
        if not r.get('recovered'):
            history[r['kind']].update(r['failed'])
    sample=fresh[-LIMIT:]
    window=rate(sample)
    window.update(scenes=len({x['scene'] for x in sample}),kinds=len({x['kind'] for x in sample}))
    enough=window['first']==LIMIT and window['scenes']>=5 and window['kinds']>=3
    hit=enough and window['accepted']>=90 and not invalid
    return dict(**adapt(rows,fresh),cohort=COHORT,**rate(fresh),window=window,minimum=LIMIT,target=90,verified=hit,
        milestones=[m for m in (50,70,85,90) if enough and not invalid and window['accepted']>=m],
        errors=invalid,latest=fresh[-1]['shot'] if fresh else None,edits=len(edits),
        recovered=sum(bool(row.get('recovered')) for row in last.values()),
        playback_first=rate([r for r in fresh if r.get('visual_standard')=='dcz-playback-v1'][-LIMIT:]),
        saved=sum(x['ok'] for x in edits),other=len(repeated),other_ok=sum(x['ok'] for x in repeated),
        causes=dict(causes),gates=dict(issues),patterns={k:dict(v.most_common()) for k,v in history.items()},
        last_100=[dict(shot=x['shot'],ok=x['ok'],kind=x['kind'],failed=x['failed']) for x in sample])

def lessons(ep,kind):
    data=daily.read(home(ep)/'lessons.json',{})
    scores=data.get('patterns',{}).get(kind,{})
    return [HINT[k] for k,n in sorted(scores.items(),key=lambda x:-x[1]) if n and k in HINT][:2]

def collect(ep,receipts=None):
    rows=[]
    invalid=0
    local_plans=daily.read(home(ep)/'index.json',{}).get('shots',{})
    for root in sorted(ep.parent.glob('ep*-long')):
        if root.is_symlink() or not re.fullmatch('ep[0-9]+-long',root.name):
            continue
        ledger=root/'production/images'
        plans=local_plans if ep==root else daily.read(home(root)/'index.json',{}).get('shots',{})
        if not plans:
            continue
        for path in sorted((ledger/'reviews').glob('L[0-9][0-9][0-9]/*.json')):
            key=path.parent.name
            try:
                if path.is_symlink():
                    raise ValueError()
                row=daily.review_outcome(path,daily.read(path))
                proof=row.get('cinema',{})
                if not isinstance(proof,dict) or not isinstance(row.get('ok'),bool):
                    raise ValueError()
                current=proof.get('cohort')==COHORT
                if current:
                    stem=path.stem
                    if row.get('selected_file_index')==2:
                        stem=Path(row['source_receipt']).stem
                    if not re.fullmatch('[0-9a-f]{12}-[1-3]',stem):
                        raise ValueError()
                    daily.verify_focus_chain(ledger/key/(stem+'.txt'),row)
                    if row.get('engine')!='chatgpt-web/chat' or row.get('fallback') or not isinstance(row.get('first_candidate'),bool):
                        raise ValueError()
                    if row.get('first_candidate') and (row.get('attempt')!=1 or row.get('surface_edit') or row.get('selected_file_index') not in (None,1)):
                        raise ValueError()
                plan=plans.get(key,{})
                live=receipts.get(key,{}) if receipts is not None and ep==root else daily.read(ledger/(key+'.json'),{})
                ok=bool(daily._matches_approval(ledger,key,row,live))
                recovered=(live.get('review_policy')=='dcz-playback-v1' and row['ok'] is False
                           and daily.pinned(path,live.get('reassessment',{}),'original_sha256')
                           and daily._matches_approval(ledger,key,live,live))
                if current and row['ok'] and not ok:
                    invalid+=1
                panel=row.get('panel',{})
                failed=[k for k,v in row.get('checks',{}).items() if v is False and k in HINT]
                if row.get('dimensions') and not ok:
                    failed.append('dimensions')
                timestamp=datetime.fromisoformat(row['reviewed_at']).timestamp() if row.get('reviewed_at') else path.stat().st_mtime
                flags=failed_topics(row) if not ok else []
                rows.append(dict(tags=flags,shot=root.name+'/'+key,stem=path.stem,time=timestamp,current=current,
                    scene=root.name+'/'+str(plan.get('scene')),kind=proof.get('kind',plan.get('kind','unknown')),
                    edit=bool(row.get('surface_edit')),first=row.get('first_candidate') is True,ok=ok,failed=failed,
                    recovered=recovered,visual_standard=row.get('visual_standard'),
                    cause=panel.get('cause','pass' if ok else 'unclassified')))
            except (daily.Waiting,OSError,ValueError,TypeError,KeyError,IndexError,AttributeError):
                invalid+=1
    data=metrics(rows,invalid)
    data['checked']=daily.now().isoformat()
    daily.write(home(ep)/'lessons.json',data)
    return {k:v for k,v in data.items() if k not in ('last_100','patterns','learned')}

# Fixed evidence rubrics are the only learned text that can reach a subsequent
# order. No free-form reviewer note, opaque past prompt or prior vote can do so.
SKILLS = {
    'footing': (r'\b(?:heel[s]?|soles?|shoes?|feet|foot|boots?|stride|footsteps?|walking|walks|ground contact)\b', 'For a full figure place the entire contact shadow and trailing sole on the far side of the open ground. Keep the lowest heel high by using more foreground within this lens.'),
    'fastener': (r'\b(?:buttons?|buttoned|placket|zipper|fastenings?|fasteners?)\b', 'Keep a fastening tied to a visible action, clue or garment change readable above the foreground. For ordinary clothing keep its recognizable collar, cut and material. Incidental fasteners need no separate staging.'),
    'door': (r'\b(?:door|doorway|pillar|jamb|window)\b', 'Show the required gap or closed joint distinctly above the foreground. Trace its lower end and let a real nearer surface occlude the continuation before the subtitle area.'),
    'hardware': (r'\b(?:hinges?|latch(?:es)?|bolts?|keeper|lever|handle|striker|threshold|lockset)\b', 'Identify the moving edge, pivot and contact surface against the set. Make the required state of contact legible with a distinct outline and contact shadow.'),
    'vessels': (r'\b(?:mugs?|cups?|cupful|glasses of|tumblers?|saucers?)\b', 'Keep both rim and base legible for each required vessel unless intentionally cropped. Protect the entire contact footprint from the bottom strip.'),
    'ring': (r'\b(?:ring|pinky|jewelry|wedding|gold band|band on|band at|band around|band sits)\b', 'Trace the arm from its anatomical shoulder in this camera view. If an exposed ring is required, trace the thumb and knuckles. Place it only on the specified digit. Keep the adjacent digit bare. Preserve a specified little-finger signet exactly.'),
    'grip': (r'\b(?:hand|hands|grip|finger\w*|thumb\w*|knuckle\w*|nail\w*|palm)\b', 'For a one-handed grip give the screen edge or shoulder the wrist enters from in this view. Check thumb orientation against that arm. One contour per digit. Show contact or an air gap as specified.'),
    'tie': (r'\b(?:tie|knot|collar)\b', 'Check the chin, entire knot and collar against the safe area. If the tie is visible allow a long run of blade beneath the knot.'),
    'wardrobe': (r'\b(?:cuff|tea|spot|stain|fabric|sleeve|shirt)\b', 'Freeze the visible fabric, edge and cuff details for this beat. Let the existing light reveal their local contrast.'),
    'phone': (r'\b(?:phone|handset|receiver|hinge|strap|curl)\b', 'Preserve the visible end, scale, hinge state and attachment points of this particular device.'),
    'gaze': (r'\b(?:gaze|eyeline|glance|looks?|pupil\w*)\b', 'Anchor the eyes to one physical target in the camera setup. Keep head yaw and pupil direction distinct.'),
    'evidence': (r'\b(?:paper|envelope|form|crease|flap|paper seam|envelope seam|bill|folder)\b', 'Separate the required edges by value and occlusion. Preserve the correct open or sealed state.'),
    'continuity': (r'\b(?:grain|scratch|blind\w*|window|pane|reflection\w*)\b', 'Locate the one shared landmark from the approved set in the current angle. Preserve it only if the crop includes it.'),
    'expression': (r'\b(?:hair|temples|stubble|brows?|jaw|moustache|mustache)\b', 'Check the silhouette and face proportions against the identity source, retaining only this moment’s expression.'),
}
def tags(text):
    return [k for k,(pattern,_) in SKILLS.items() if re.search(pattern,text,re.I)]

def failed_topics(row):
    """Use only allowlisted subject labels. Never replay a reviewer sentence."""
    panel=row.get('panel') or {}
    votes=[v for v in (panel.get('first'),panel.get('second')) if isinstance(v,dict) and v.get('ok') is False]
    fragments=[]
    for vote in votes or [row]:
        fixes=vote.get('fixes') or {}
        for key,value in fixes.items():
            if key in HINT and not vote.get('checks',{}).get(key):
                fragments.append(str(value))
        notes=str(vote.get('notes',''))
        if vote.get('subtitle_intrusion') is True:
            # One reviewer may offer only a generic correction. Learn object
            # classes only from the actual collision, not praise elsewhere.
            impact=[v for v in re.split(r'[.!?]',notes) if re.search(
                r'\b(?:cross(?:ed|es|ing)?|enter(?:s|ed|ing)?|intrud\w+|overlap\w*|cut(?:s)? into|clipp\w+|inside (?:the )?(?:strip|band))\b',v,re.I)]
            fragments.extend(impact or ([] if fixes else [notes]))
        elif not fixes:
            fragments.append(notes)
    return tags(' '.join(fragments))

REHEARSE={
    'composition': 'Trace from the lowest hand, prop or clue to the bottom. What remains visible there? Compare two physically possible occlusions or distances within this lens. Choose the one with more continuous foreground and enough reading size. State which landmark sits safely below the action.',
    'props': 'Compare two orientations of the shared items without changing their state. Count real items and reflections separately. Describe the single silhouette or contact edge that proves placement, ownership and count.',
    'story_clue': 'Imagine the frame reduced to thumbnail size. Compare an overlap cue and a light or value cue within the same lighting. State the single strongest visible proof of this instant, not an earlier or later moment.',
    'continuity': 'Compare two ways of carrying the most recognizable outline from the authorized reference. Specify exactly what the current angle retains and what the current crop hides.',
    'anatomy': 'Trace both arms on each visible actor. Compare two plausible overlaps that preserve the essential action. Name which wrist is in front and where any hidden fingers terminate, without adding a gesture.',
    'scene_wardrobe': 'Check the exposed garment edge by edge against this scene. Compare two ways of showing the distinguishing sleeve or collar detail under the current light. Suppress stray wardrobe from the face sheet.',
    'screen_direction': 'Test the proposed eyeline from the current camera side and its reverse. Reject the mirrored reading. Specify the facing edge and a unique physical target of the gaze, keeping the locked axis.',
    'lighting': 'Trace the required key light from source to object. Compare two shadow placements within this setup. Keep the one that preserves direction and makes the clue readable.',
    'no_artifacts': 'Test a crop and a natural occlusion for incidental marks while preserving the original framing and every story clue. Keep plain unrelated surfaces.',
}

def adapt(rows,fresh):
    """Update after each verdict. Count at most once per shot and issue in the recent window."""
    memory={}
    for r in rows:
        key=r['kind'],r['shot']
        if r['ok'] or r.get('recovered'):
            memory.pop(key,None)
        elif r.get('tags'):
            memory[key]=r
    learned=defaultdict(Counter)
    for (kind,_),r in list(memory.items())[-200:]:
        learned[kind].update({k:3 if r['current'] else 1 for k in r['tags']})
    priority={}
    firsts=defaultdict(list)
    for r in fresh:
        firsts[r['kind']].append(r)
    for kind,group in firsts.items():
        subset=group[-20:]
        score=rate(subset)
        # One new failure immediately requests independent advice on the next
        # related setup. Relax only the extra pre-production advice after recovery.
        score['consult']=not subset[-1]['ok'] or score['percent']<90
        score['issues']=dict(Counter(k for r in subset if not r.get('recovered') for k in r['failed']).most_common(3))
        # A later repair never erases a failure from the first-pass signal.
        # Briefly escalate a recurrence, then retire it on a clean run.
        recent=[r for r in subset[-8:] if not r.get('recovered')]
        score['first_topics']=dict(Counter(k for r in recent if not r['ok'] for k in set(r.get('tags',[]))).most_common(6))
        counts=Counter(k for r in recent if not r['ok'] for k in set(r['failed']) if k in REHEARSE)
        ordered=sorted(counts,key=lambda k:(-counts[k],list(REHEARSE).index(k)))
        score['recurring']=[k for k in ordered if counts[k]>=2 and any(k in r['failed'] for r in recent[-3:] if not r['ok'])]
        priority[kind]=score
    return dict(learned={k:dict(v.most_common()) for k,v in learned.items()},watch=priority)

def refine(ep,kind,text):
    state=daily.read(home(ep)/'lessons.json',{})
    pressure=state.get('watch',{}).get(kind,{})
    learned=Counter(state.get('learned',{}).get(kind,{}))
    learned.update({k:4*n for k,n in pressure.get('first_topics',{}).items() if k in SKILLS})
    candidates=tags(text)
    lead=sorted((k for k in candidates if learned.get(k)),key=lambda k:-learned[k])
    issue=next((k for k in pressure.get('issues',{}) if k in HINT),None)
    cues=[SKILLS[k][1] for k in lead[:2]]
    if issue:
        cues.append(HINT[issue])
    recurrence=next((k for k in pressure.get('recurring',[]) if k in REHEARSE),None)
    return dict(consult=bool(pressure.get('consult') or recurrence),cue=cues,subjects=lead[:2],issue=issue,rehearsal=recurrence)


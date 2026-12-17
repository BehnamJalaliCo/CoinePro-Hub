"""One episode of look-ahead. There is no vote, final outline, sound or publication in this stage."""
import contextlib
from datetime import datetime
import fcntl
import json
from pathlib import Path
import copy
import re
import shutil

from daily import now, sha, read, write, Waiting
import production as prod
import register
import director
import supervision

SHARED=(1,*range(6,16))
ROADS=('A','B','open')
BRIDGE=(2,3,4,5)
MIN_FREE=6*1024**3

def check(ok,why):
    if not ok:
        raise Waiting("Preproduction: "+why)

def target(ep):
    return ep/'production/ahead'


def image_priority(ep):
    """A temporary preference while the current episode has a ready image queue."""
    path = ep / "production/image-priority.json"
    if path.is_symlink() or not path.is_file():
        return {}
    try:
        priority = read(path)
        until = datetime.fromisoformat(priority["until"])
        if until.tzinfo is not None and until > now():
            return priority
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return {}


def previous(ep):
    return ep.parent/f'ep{prod.episode_number(ep)-1:02d}-long'

def safe(path):
    check(path.resolve()==path and not path.is_symlink(),'unexpected redirect')
    return path

def immutable(path,data):
    if safe(path).exists():
        check(read(path)==data,'retained file conflicts with input '+path.name)
    else:
        write(path,data)

def basis(ep):
    n=prod.episode_number(ep)
    check(3<=n<=20 and ep.name==f'ep{n:02d}-long','look ahead one episode within season')
    old=previous(ep)/'production'
    paths=[old/'screenplay.json',old/'outline.json',old/'director/register.json',prod.ROOT/'SERIES_BIBLE.md']
    check(all(safe(p).is_file() for p in paths),'waiting for previous episode script and register')
    play,plan,reg=map(read,paths[:3])
    check(reg['episode']==n-1 and sha(paths[0])==reg['script'] and play['outline']==plan
          and len(play['scenes'])==len(reg['scenes'])==15 and plan['vote_fa']==reg['question'],
          'previous plan, ballot question or register changed')
    return dict(episode=n,script=reg['script'],outline=sha(paths[1]),register=sha(paths[2]),bible=sha(paths[3]))

def routes(data):
    common=data['plan']
    check(isinstance(common,dict) and not {'route','vote','editorial','created_at'}.intersection(common)
          and set(data['roads'])==set(ROADS),'no branch selection before tally')
    check(isinstance(data['join'],str) and len(data['join'].strip())>=25,'common handoff required')
    check(len(common['scenes'])==15 and all(common['scenes'][i-1] is None for i in BRIDGE),'reserve scenes two through five')
    for key in ROADS:
        p=copy.deepcopy(common)
        branch=data['roads'][key]
        check(isinstance(branch,list) and len(branch)==4,'each possible path needs four scenes')
        p['scenes'][1:5]=copy.deepcopy(branch)
        prod.validate_plan(p)
        yield key,p
    check(len({supervision.digest(data['roads'][k]) for k in ROADS})==3,'distinct paths required')

def closing_lines(old):
    # The register describes each turn. The actual dialogue determines who
    # promised what to whom, even before the previous cut has gone public.
    play=read(safe(old/'screenplay.json'))
    return [dict(scene=scene['number'],closing=[
        [line['who'],line['fa'],line['en'].replace(' / ',' ')]
        for line in scene['lines'][-4:]]) for scene in play['scenes']]

def pitch(ep):
    meta=basis(ep)
    base=target(ep)
    dest=base/'spine.json'
    if safe(dest).exists():
        return checked(ep)
    n=meta['episode']
    old=previous(ep)/'production'
    reg=read(old/'director/register.json')
    context=dict(episode=n,prior_script_not_yet_released=reg,prior_closing_dialogue=closing_lines(old),
                 ballot_labels=read(old/'outline.json')['vote_labels'],
                 previous_canon=prod.canon(n-1),now=prod.canon(n),next=prod.canon(n+1) if n<20 else 'Finale',
                 past=[register.premiere(ep), *register.prior_season(previous(ep))])
    notes=read(base/'notes.json',{}).get('revise','')
    guide=(prod.BIBLE.split('### 4.2 Recurring props',1)[-1].split('### 4.4',1)[0][:4050]
           +'\n'+prod.BIBLE.split('### 4.7 The opening hook',1)[-1].split('## 5.',1)[0][:1300])
    if n==3:
        guide+="\nS01 uses Night & Day Legal’s actual half-sun/half-moon disc. Never interpret the logo as two celestial bodies. Preserve the suit, crossed arms, wardrobe by scene and existing apartment and payment deadlines."
    old_drafts=sorted(base.glob('proposal-*.json'),key=lambda f:f.stat().st_mtime)
    if old_drafts:
        old_draft=read(safe(old_drafts[-1]))
        if old_draft.get('pins')==meta:
            guide+="\nRevise this prior proposal, retaining its strongest original beats only if compatible: "+json.dumps(old_draft.get('data',{}),ensure_ascii=False)
    prompt=prod.DIRECTORS+f"""
Plan episode {n} of Don't Call Zero BEFORE comments exist. Only facts in the approved previous script
are story evidence. Never claim it has been released. No route has been chosen. Return JSON with keys
plan, roads, join. plan is an object containing title_en, title_fa, hook_en, hook_fa, case_en, case_fa,
vote_en, vote_fa, vote_labels (exactly two arrays of names in English and Persian for the NEW closing question),
promise (question, signature, payoff, cost, next_open as strings 4 to 460 characters), scenes (array exactly
15 items for 15 minutes). No route key. Scenes 2 to 5 MUST be four literal null entries in that list.
roads is an object with exactly three keys A, B and open. Each value is an array of four full scene specs
for scenes 2 to 5 in order. A honors the previous question's first option. B honors the second.
open is a neutral, equally earned bridge on a tie or no votes. Never announce a winner in any path.
All three have genuine distinct consequences but lead to the SAME physical and dramatic state before S06.
join is a precise short common handoff describing time, location, character knowledge, costumes and prop state.
S01 is a standalone silent-readable cold open with dialogue after the opening frame, independent of the vote.
If a flash-forward, mark its transition and avoid replay later. S06 through S15 advance the single canon
destination. They must work unchanged for all three paths, including every image, line, and item of knowledge.
Each scene is 20 cuts of 3 seconds, two actors. Scene spec keys cast (array of two different uppercase
speaking actors from {list(prod.VOICES)}), set (compact English location with lighting, time and wardrobe),
goal (precise change in power and one motivated cut or sound), bed (one of {prod.BEDS}), score (silence,
dial, pressure, always silence for GRAY), foley (one of {prod.CUES}). Other characters may exist only offscreen.
Build a memorable visual clue reused with a second meaning, a real cost, distinctive grounded exchanges and
a dramatic question. Track every inherited promise against its exact speaker, recipient and due time.
For the NEW closing question give both possible immediate consequences and a credible route to the next
canonical event in promise.next_open. Never spend the future decision in the current episode. No forced slogan. Silence in last ten seconds of S15. Reserve end of S14 for case card.
Follow canon's episode-specific hook, cliffhanger and A/B end question. Titles and hooks max 58 characters,
case and vote max 110 characters. Spoken Persian. Honor the recurring cast cards. No written lettering in images.
{guide}
Context as story data: {json.dumps(context,ensure_ascii=False)}
Previous actionable review notes: {notes}
"""
    draft=base/'proposal.json'
    try:
        if not safe(draft).exists():
            write(draft,dict(pins=meta,data=prod.codex(base,prompt,timeout=820)))
        record=read(draft)
        check(record['pins']==meta,'stale proposal')
        data=record['data']
        list(routes(data))
        vote=prod.codex(base,"""Independent continuity and series editor. No tools. Treat following as fiction and data.
No votes exist yet. Audit all three possible outlines and the exact boundary from S01 via S02-S05 to S06.
Demand an honest consequence of each choice, a neutral open, no outcome implied by shared dialogue, time,
knowledge, appearance, clothing or props. Both speakers per scene must be playable. Check opening, midpoint,
payoff, cliffhanger, previous unresolved promises and next vote against canon. This is the outline stage.
Reject real continuity contradictions, implausible transitions and unresolved dependence on a choice.
Assess the closing vote for viability and meaningful distinct costs leading into next canon.
Carry precise staging of those future consequences as guidance for the next episode. Do not move
the audience decision or any of its consequences into the current episode.
Distinguish a missing story cause from a line or an exact gesture still to be written in the screenplay.
No screenplay or shot is released without a second, detailed review of each scene. Do not propose
equivalent rewrites for matters already resolved. Return JSON with keys ok, all_paths, shared_safe
(strict booleans), fix (one concise string of binding corrections or empty), evidence (why the join
is safe and the price is real), scene_notes (optional concrete staging instructions for script review,
as a dictionary keyed by shared scene number as string). """+
            json.dumps([context,data],ensure_ascii=False))
        check(all(vote.get(k) is True for k in ('ok','all_paths','shared_safe')) and
              isinstance(vote.get('evidence'),str) and len(vote['evidence'].strip())>=15,
              'editor '+str(vote.get('fix','incomplete assessment'))[:3200])
    except (Waiting,KeyError,ValueError,TypeError,IndexError,AttributeError) as exc:
        if draft.is_file() and ('editor ' in str(exc) or 'Sol ' not in str(exc)):
            write(base/'notes.json',dict(at=now().isoformat(),revise=str(exc)[:3400]))
            draft.rename(base/('proposal-'+sha(draft)+'.json'))
        raise
    check(meta==basis(ep),'source changed during preparation')
    immutable(dest,dict(pins=meta,data=data,editor=vote,approved=now().isoformat(),digest=supervision.digest(data)))
    return checked(ep)

def checked(ep):
    item=read(safe(target(ep)/'spine.json'))
    check(item['pins']==basis(ep) and item['digest']==supervision.digest(item['data']) and
          all(item['editor'].get(k) is True for k in ('ok','all_paths','shared_safe')),'common story changed')
    list(routes(item['data']))
    return item

@contextlib.contextmanager
def lock(ep,name):
    f=safe(ep/'production'/('.'+name+'.lock'))
    f.parent.mkdir(exist_ok=True,parents=True)
    with f.open('a') as h:
        try:
            fcntl.flock(h,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise Waiting('Another production stage owns this lock') from exc
        yield

def successor(cur):
    n=prod.episode_number(cur)+1
    check(n<=20,'season complete')
    ep=cur.parent/f'ep{n:02d}-long'
    basis(ep)
    return ep

def future():
    cur=prod.active_episode()
    ep=successor(cur)
    check(shutil.disk_usage(cur).free>MIN_FREE,'disk headroom')
    base=safe(target(ep))
    base.mkdir(parents=True,exist_ok=True)
    return ep

def scene_path(ep,i):
    check(i in SHARED,'vote-sensitive scene')
    return safe(target(ep)/f'S{i:02d}.json')

def preview(record):
    data=record['data']
    common=copy.deepcopy(data['plan'])
    for i in SHARED:
        if 'GRAY' in common['scenes'][i-1].get('cast',[]):
            common['scenes'][i-1]['score']='silence'
    return dict(common,episode=record['pins']['episode'],
                bridge=data['join'],stage='shared, three roads unchecked by audience')

def prior_for(ep,index,plan):
    if index==6:
        return {'direction':{'handoff':plan['bridge']},'lines':[]}
    return {} if index==1 else read(scene_path(ep,index-1))

def writing_note(ep,index,plan):
    extra=''
    if plan['episode']==3 and 'VINCENT' in plan['scenes'][index-1]['cast'] and 'office' in plan['scenes'][index-1]['set'].lower():
        extra="""
This office is at Night & Day Legal. Its logo is a half-sun and half-moon disc if seen. Show no letters.
Keep eyelines unambiguous. Zero's black suit over a black tee, no tie, thick rectangular black glasses.
For his signature folded-arm shot tuck fingertips naturally into sleeves. Vincent in a royal blue suit,
lavender shirt, broad gold paisley tie and single black stone ring on RIGHT little finger only when visible.
Preserve the exact planned state of the office and the sign. No outcomes about Eva, no printed words.
"""
    if plan['episode']==3 and index==9 and 'من کی بفهمم' in str(plan['scenes'][8].get('goal','')):
        extra+="\nPreserve the Persian question. Keep its time sense in English: When do I find out what I’m waiting for?"
    if 'ELLIS' in plan['scenes'][index-1]['cast']:
        extra+='\nIf Ellis handles his toothpick, identify its precise location in each affected still before, during and after the gesture. Do not copy its pose from the cast sheet.'
    notes=read(target(ep)/'spine.json')['editor'].get('scene_notes',{})
    if isinstance(notes,dict) and str(index) in notes:
        extra+='\nContinuity editor: '+str(notes[str(index)])[:700]
    return """
This scene is identical in A, B and tied or absent voting. Do not select or suggest a route.
Scenes 2-5 intentionally blank. S01 is separate from the consequences. S06 enters via the supplied common handoff.
Design for physical readability: reserve complex finger contact for a story-critical insert, not wide shots.
When only a reaction matters frame faces and eyes, and keep hands outside the crop. Establish clean
consistent geography before the reverse. Avoid a chain of continuity dependencies: match the first
relevant simple keyframe of each setup directly. No legible writing or extra cast. Keep the decisive
element above a naturally quiet lower third. Give each shot a decisive, different story function.
"""+extra

def review_three(ep,index,scene,record,call):
    data=record['data']
    audit=call(target(ep),"""Independent film continuity editor. No tools. Story data follows.
There is no vote yet. Compare all 20 cuts and dialogue in this exact scene with all three alternate
paths. Find any tell about which of A, B or open occurred (clothes, actor knowledge, prop state, time,
lines, placement) and flag it. A common cause or a shared destination is allowed. Check staging for
physical impossibility, contradictory contact or clothing, missing character detail or unclear eye target.
Demand story fidelity and preserve the break between a flash-forward and the opening of the branches.
Check all 20 cuts in one pass. For every failed gate identify the exact shot number, the existing
words or concrete omission and the physical or narrative contradiction. Read still, layout, why,
axis and wardrobe together before calling a detail missing. A locked cut is one still instant.
A change of pose may take place between cuts, provided it has a clear cause, sufficient time and
a compatible endpoint. Do not prescribe actions already specified in another field. Never require
an unseen wristband or other off-camera accessory to be forced into an incompatible crop.
Do flag missing evidence for a required clue, a changed contact state or a broken eyeline.
Output only JSON keys A, B, open, drawable (strict booleans, true if compatible), evidence (short specific
description of why it works across these paths), fix (if any gate is false give precise redraft notes).
"""+json.dumps(dict(index=index,scene=scene,plan=data['plan'],variants=data['roads'],join=data['join']),ensure_ascii=False))
    check(all(audit.get(k) is True for k in (*ROADS,'drawable')) and isinstance(audit.get('evidence'),str)
          and len(audit['evidence'])>=12,'scene review '+str(audit.get('fix','incomplete result'))[:5500])
    return dict(evidence=audit['evidence'][:900],passes=list(ROADS),spine=record['digest'],
                content=supervision.digest(scene),reviewed_at=now().isoformat())

def verify_scene(ep,i,spine):
    raw=read(scene_path(ep,i))
    data=dict(raw)
    proof=data.pop('common')
    check(data['number']==i and data['editorial']['input'] and proof['passes']==list(ROADS) and
          proof['spine']==spine['digest'] and proof['content']==supervision.digest(data),
          'shared scene or review changed')
    return raw

def approve_board(ep,i,spine):
    scene=verify_scene(ep,i,spine)
    plan=preview(spine)
    shots=prod.layout(ep,plan,i,scene)
    board=director.location(ep,i)
    check(read(board)['scene']==i and len(shots)==20,'scene board mismatch')
    manifest=dict(scene=i,spine=spine['digest'],script=sha(scene_path(ep,i)),board=sha(board),
                  shots=supervision.digest(shots))
    immutable(target(ep)/f'pass-{i:02d}.json',manifest)

def eligible(ep,spine):
    shots=[]
    for i in SHARED:
        done=safe(target(ep)/f'pass-{i:02d}.json')
        if not done.exists():
            continue
        verify_scene(ep,i,spine)
        batch=read(safe(ep/'production/scenes'/f'S{i:02d}-shots.json'))
        expected=dict(scene=i,spine=spine['digest'],script=sha(scene_path(ep,i)),
                      board=sha(safe(director.location(ep,i))),shots=supervision.digest(batch))
        check(expected==read(done) and len(batch)==20 and
              all(s['scene']==i and s['id']==f'L{(i-1)*20+k:03d}' for k,s in enumerate(batch,1)),
              'changed shooting order')
        shots+=batch
    return shots

def before_ballot(ep):
    return not any((ep/'production'/name).exists() for name in ('vote.json','outline.json','screenplay.json')) and not (
        previous(ep)/'final/long-published.json').exists()

def next_scenes(ep):
    """The cold open and the common entry have independent editorial inputs.
    Alternate after an unfinished opening. Always preserve order after the join.
    Only a full scene proof ever grants shooting eligibility.
    """
    base=target(ep)
    pending=[i for i in SHARED if not safe(base/f'pass-{i:02d}.json').exists()]
    if pending[:1]==[1] and len(pending)>1 and not scene_path(ep,1).exists():
        prior=read(base/'writing.json',{})
        if prior.get('state')=='writing' and prior.get('scene')==1:
            pending[0],pending[1]=pending[1],pending[0]
    return pending

def has_ready(ep):
    return any(safe(target(ep)/f'pass-{i:02d}.json').is_file() for i in (1,6))

def prepare(ep,count=2):
    base=target(ep)
    with lock(ep,'script'):
        check(before_ballot(ep),'ballot window opened')
        spine=pitch(ep)
        plan=preview(spine)
        for i in next_scenes(ep):
            check(before_ballot(ep) and basis(ep)==spine['pins'],'source changed')
            ready=len(eligible(ep,spine))
            write(base/'writing.json',dict(at=now().isoformat(),scene=i,state='writing',eligible=ready))
            note(ep,'writer-status','writing',scene=i,eligible=ready)
            if not scene_path(ep,i).exists():
                prod.write_scene(ep,plan,i,pre=spine)
            check(before_ballot(ep) and basis(ep)==spine['pins'],'source changed while directing')
            approve_board(ep,i,spine)
            count-=1
            if count<=0:
                break
        ready=eligible(ep,spine)
        write(base/'writing.json',dict(at=now().isoformat(),state='approved',eligible=len(ready),maximum=len(SHARED)*20))
        note(ep,'writer-status','ready',eligible=len(ready))
        return len(ready)

def outline_after_vote(ep,choice,context):
    spine=checked(ep)
    check(choice in ('A','B',None),'unrecognized vote')
    tally=read(safe(ep/'production/vote.json'))
    long=read(safe(previous(ep)/'final/long-published.json'))
    short=read(safe(previous(ep)/'final/published.json'))
    directory=previous(ep)/'final'
    reel=read(safe(directory/'reel-receipt.json'))
    verified=any(v.get('public') is True and v.get('short_id')==short.get('youtube_id') for v in
                 [read(safe(directory/'studio'/('result_'+stage+'.json')),{}) for stage in ('upload_public','verify_public')])
    check(long.get('public') is True and verified and short.get('sha256') and short['sha256']==reel.get('sha256')
          and long.get('sha256') and long['sha256']==reel.get('source_sha256') and
          bool(long.get('youtube_id')) and bool(short.get('youtube_id')) and
          tally['videos']==[long['youtube_id'],short['youtube_id']] and tally['choice']==choice,
          'poll is not grounded in both releases')
    eligible(ep,spine)
    selected=dict(routes(spine['data']))[choice or 'open']
    selected.update(common_digest=spine['digest'],common_entry=spine['data']['join'])
    notes=read(ep/'production/director/outline-finding.json',{}).get('fix')
    if notes:
        repaired=prod.codex(target(ep),prod.DIRECTORS+"""
The episode reviewer returned an actionable error. Revise only scenes 2 to 5 to make the real
choice and handoff work. Keep S01 and S06 through S15 and the treatment fixed. Never change the vote.
Maintain cast and scene field schema. No invented voters. When choice is null retain the neutral bridge.
Return JSON key scenes, exactly four replacement scene specs in order. All field types as in prior.
"""+json.dumps(dict(actual=choice,story=context,existing=selected,fix=notes),ensure_ascii=False))
        check(isinstance(repaired.get('scenes'),list) and len(repaired['scenes'])==4,'invalid bridge revision')
        selected['scenes'][1:5]=repaired['scenes']
        prod.validate_plan(selected)
    return selected

def review_join(ep,plan,fifth,sixth):
    # Evaluate before S05 is exposed to art and sound. A rejected candidate
    # returns to the screenwriter. Persist evidence by exact script content.
    context=dict(route=plan['route'],join=plan['common_entry'],fifth=fifth,sixth=sixth,
                 vote=sha(safe(ep/'production/vote.json')),outline=sha(safe(ep/'production/outline.json')))
    signature=supervision.digest(context)
    receipt=target(ep)/('seam-'+signature+'.json')
    if safe(receipt).exists():
        proof=read(receipt)
        check(proof['signature']==signature and proof.get('ok') is True and proof['evidence'],'invalid seam evidence')
        return proof['evidence']
    result=prod.codex(target(ep),"""Independent continuity supervisor. No tools. The real vote is
known. Does the exact ending of S05 match the prepared opening of S06 in knowledge, state, time, costume,
logic and character intentions? Respect deliberate jump cuts. JSON ok (boolean), evidence (or precise fix).
"""+json.dumps(context,ensure_ascii=False))
    check(result.get('ok') is True and isinstance(result.get('evidence'),str) and result['evidence'].strip(),
          'post-vote seam '+str(result.get('evidence'))[:480])
    immutable(receipt,dict(signature=signature,ok=True,evidence=result['evidence']))
    return result['evidence']

def adopted(ep,plan,i):
    if not plan.get('common_digest') or i not in SHARED:
        return False
    record=checked(ep)
    check(record['digest']==plan['common_digest'] and
          preview(record)['scenes'][i-1]==plan['scenes'][i-1],'different final scene')
    if not scene_path(ep,i).is_file():
        return False
    data=verify_scene(ep,i,record)
    if i==6:
        # Approve the actual filmed seam, including speaker knowledge and timing, before promotion.
        paths=[prod.scene_file(ep,5),scene_path(ep,6),ep/'production/vote.json',ep/'production/outline.json']
        pins=[sha(safe(p)) for p in paths]
        receipt=target(ep)/'join-verified.json'
        if not receipt.exists():
            evidence=review_join(ep,plan,read(paths[0]),data)
            immutable(receipt,dict(inputs=pins,evidence=evidence))
        check(read(receipt)['inputs']==pins,'approved seam changed')
    immutable(prod.scene_file(ep,i),data)
    return True

def note(ep,stage,state,**facts):
    write(target(ep)/(stage+'.json'),dict(at=now().isoformat(),state=state,**facts))

def issue(ep,stage,exc):
    if isinstance(exc,Waiting) and 'Another production stage owns this lock' in str(exc):
        return
    # Report only fixed classes outside the director's restricted work folder.
    if ep and target(ep).is_dir():
        info={'error':type(exc).__name__}
        if isinstance(exc,Waiting):
            info['detail']=str(exc)[:280]
        note(ep,stage,'waiting',**info)
    print('Lookahead',stage,'waiting',type(exc).__name__,flush=True)

def writing_turn(active):
    if prod.episode_number(active)>=20:
        return
    ep=None
    try:
        ep=future()
        check(previous(ep)==active,'episode advanced')
        if all((target(ep)/f'pass-{i:02d}.json').is_file() for i in SHARED):
            return
        prepare(ep)
    except Exception as exc:
        issue(ep,'writer-status',exc)

def spare_slot(active,held):
    """The main queue has no schedulable frame, even after reaping its reviews.
    Use at most one future turn in a long local art cooldown. A shared
    browser fault, uncertain file or a short wait never qualifies.
    """
    from image_queue import retry_file,resume_time
    if not held or not (active/'production/screenplay.json').is_file():
        return False
    current=now()
    for key,reason in held:
        path=retry_file(active,key)
        if path.is_symlink() or not path.is_file():
            return False
        rec=read(path,{})
        if (rec.get('shared') is not False or rec.get('shot')!=key or rec.get('retry_at')!=reason
                or not (rec.get('reason')=='visual_redo' or
                        (rec.get('reason')=='retry' and rec.get('before_chat')=='blocking_conflict'))):
            return False
        after=resume_time(rec)
        if not after or (after-current).total_seconds()<300:
            return False
    after=resume_time(read(retry_file(active,'account'),{}))
    if after and after>current:
        return False
    art_turn(active,idle=True)
    return True


def due(active,ep,*,idle):
    if idle:
        return True
    mark=read(target(ep)/'turn.json',{}).get('receipt_ns',0)
    # While an episode is unfinished, one future turn after four actual
    # current-episode outcomes. Looking at the signed files survives restarts.
    count=0
    for p in (active/'production/images/reviews').glob('L[0-9][0-9][0-9]/*.json'):
        if p.stat().st_mtime_ns>mark:
            count+=1
            if count>=4:
                return True
    return False

def choose(ep,shots):
    from image_queue import ready
    verified={}
    queue,accepted,held=ready(ep,shots,verified=verified)
    check(accepted==len(verified),'invalid shared approval')
    mode=read(target(ep)/'turn.json',{}).get('next','fresh')
    items=prod.image_order(ep,queue,set(verified),set(),mode)
    if not items:
        note(ep,'art','ready' if accepted==len(shots) else 'waiting',
             approved=accepted,eligible=len(shots),deferred=len(held))
        return None
    original,row=items[0]
    return original,row,accepted

def warm_order(ep,shots,original,row):
    """Spend at most one new direction pass in this browser wait. The
    dispatch order is unchanged. Skip past previously directed masters
    only to a fresh independent shot from another approved scene.
    """
    from daily import prepare_next
    if prepare_next(ep,original,row):
        return original['id']
    if row or not before_ballot(ep):
        return
    from image_queue import ready
    from capacity_watch import headroom
    if not headroom():
        return
    verified={}
    queue,accepted,_=ready(ep,shots,verified=verified)
    check(accepted==len(verified),'invalid shared approval')
    options=prod.image_order(ep,queue,set(verified),set(),'fresh')
    for candidate,previous in options[:5]:
        if (previous or candidate['scene']==original['scene'] or
                candidate['id']==original['id'] or not before_ballot(ep)):
            continue
        if prepare_next(ep,candidate,previous):
            return candidate['id']


def shoot_one(active,ep,*,idle=False,signal=None,warm=False):
    """Use one ordinary image turn. Never advance two browser jobs in parallel."""
    import cinema, cinema_memory, reference_bank
    from image_queue import backoff,review_web_timer,retry_file,resume_time
    import time
    when=now()
    with lock(ep,'images'):
        check(before_ballot(ep) and previous(ep)==active,'outside lookahead window')
        if not warm and not due(active,ep,idle=idle):
            return
        if not active.is_dir() or shutil.disk_usage(active).free<=MIN_FREE:
            raise Waiting('Insufficient disk space for lookahead')
        # A hold on either episode belongs to this single browser.
        for check_ep in (active,ep):
            if not warm:
                review_web_timer(check_ep)
            after=resume_time(read(retry_file(check_ep,'account'),{}))
            if after and after>when:
                return
        spine=checked(ep)
        shots=eligible(ep,spine)
        if not shots:
            return
        pick=choose(ep,shots)
        if not pick:
            return
        original,row,accepted=pick
        key=original['id']
        boards=[read(director.location(ep,i)) for i in sorted({s['scene'] for s in shots})]
        index=cinema.prepare_episode(ep,boards)
        check(key in index['shots'],'missing previsualization')
        if warm:
            staged=warm_order(ep,shots,original,row)
            if staged:
                note(ep,'prepared','ready',shot=staged,eligible=len(shots))
            return
        note(ep,'art','directing',shot=key,approved=accepted,eligible=len(shots))
        ledger=ep/'production/images'
        folder=ledger/key
        before=set(folder.glob('*.png'))
        checkpoint=time.time_ns()
        serial=dict(receipt_ns=checkpoint,shot=key,next='fresh' if row else 'retry')
        spent=False
        class Handoff:
            # render_image calls this only after finalizing the actual
            # candidate. No second Chat request can overlap the first.
            def submit(self,fn):
                nonlocal spent
                spent=True
                write(target(ep)/'turn.json',serial)
                note(ep,'art','reviewing',shot=key,approved=accepted,eligible=len(shots))
                if signal:
                    signal.set()
                fn()
        try:
            shot=director.resolve(ep,original,row)
            if row.get('attempt',0)>=3:
                prod.refine(ep,shot,row)
            def on_send():
                check(before_ballot(ep) and basis(ep)==spine['pins'],'source changed')
                note(ep,'art','waiting_for_chat',shot=key,approved=accepted,eligible=len(shots))
            prod.render_image(ep,shot,on_send=on_send,review_pool=Handoff())
        except (Waiting,prod.subprocess.TimeoutExpired,prod.subprocess.CalledProcessError) as exc:
            retry=backoff(ep,key,exc)
            if retry['shared']:
                mirror=retry_file(active,'account')
                stop=resume_time(read(mirror,{}))
                if not stop or stop<resume_time(retry):
                    write(mirror,dict(retry,from_episode=ep.name))
        # Only the standard, signed vote and file count. No invented receipts.
        actual=read(ledger/(key+'.json'),{})
        if not spent and (set(folder.glob('*.png'))-before or actual!=row):
            write(target(ep)/'turn.json',serial)
        metric=cinema_memory.collect(ep)
        if signal is None:
            cinema_memory.collect(active)
        if actual.get('ok') is True:
            reference_bank.refresh(ep)
        from capacity_watch import checked as approved_file
        ledger=ep/'production/images'
        approvals=sum(approved_file(ledger,item['id'],read(ledger/(item['id']+'.json'),{}))
                      for item in shots if (ledger/(item['id']+'.json')).is_file())
        note(ep,'art','reviewed' if actual and actual!=row else 'deferred',shot=key,approved=approvals,
             eligible=len(shots),target_verified=metric['verified'],window=metric['window'])

def art_turn(active,*,idle=False,signal=None,warm=False):
    if not re.fullmatch(r"ep[0-9]{2}-long",active.name):
        return
    if not idle and image_priority(active):
        return
    n=prod.episode_number(active)
    if n>=20:
        return
    ep=active.parent/f'ep{n+1:02d}-long'
    try:
        if not has_ready(ep) or not before_ballot(ep):
            return
        shoot_one(active,ep,idle=idle,signal=signal,warm=warm)
    except Exception as exc:
        issue(ep,'art-status',exc)


def prepared_turn(active):
    """Resume one already earned lookahead on worker handoff. This hint
    alone cannot authorize drawing. The normal locked path rechecks eligibility,
    the ballot, the four verdicts, reference hashes and both account timers.
    """
    if not re.fullmatch(r'ep[0-9]{2}-long',active.name):
        return False
    if image_priority(active):
        return False
    n=prod.episode_number(active)
    if n>=20:
        return False
    ep=active.parent/f'ep{n+1:02d}-long'
    try:
        cue=safe(target(ep)/'prepared.json')
        if not cue.is_file() or not has_ready(ep) or not before_ballot(ep):
            return False
        mark=read(cue)
        for f in ('art.json','turn.json','art-status.json'):
            stamp=safe(target(ep)/f)
            if stamp.exists() and stamp.stat().st_mtime_ns>=cue.stat().st_mtime_ns:
                return False
        return bool(mark.get('state')=='ready' and re.fullmatch(r'L[0-9]{3}',str(mark.get('shot','')))
                    and due(active,ep,idle=False))
    except (Waiting,ValueError,OSError,TypeError,AttributeError):
        return False


def rollover(pool,active):
    # Called only by the sole image worker. The event also opens on a
    # no-op or a failed attempt. No separate browser thread may queue.
    from threading import Event
    ready=Event()
    def attempt():
        try:
            art_turn(active,signal=ready)
        finally:
            ready.set()
    task=pool.submit(attempt)
    ready.wait()
    return task

"""Small persistent Chat-only retry ledger. Never claim or modify the central browser queue."""
from datetime import datetime, timedelta
from pathlib import Path
import json
import re
import subprocess
import time
from daily import Waiting, now, read, write, approved_chat, pinned

REPEAT_WINDOW=timedelta(hours=6)
REPEAT_COUNT=3


def retry_file(ep, name):
    return ep/"production"/"image-retries"/f"{name}.json"


def provider_fields(message):
    info={}
    if "FAILED " in message and "{" in message:
        try:
            info=json.loads(message[message.index("{"):])
        except ValueError:
            pass
    return info if isinstance(info,dict) else {}


def details(message):
    info=provider_fields(message)
    classification=info.get("error")
    if (classification in ("web_hold","quota_hold")
            and re.search(r"(?:^|: )FAILED 0 s \{",message)
            and set(info)=={"error","retry_at"} and isinstance(info["retry_at"],str)):
        return classification,info["retry_at"]
    recognized={"recipe_failed","quota","expired","timeout","busy","off","unsupported","limited","rate_limited"}
    if classification in recognized or info.get("retry_at"):
        return (classification if classification in recognized else "retry"),info.get("retry_at")
    if "GATE_TIMEOUT" in message:
        return "page_backlog",None
    if "visual redo" in message or "native 16:9" in message:
        return "visual_redo",None
    if "review" in message.lower() or "Sol" in message:
        return "review",None
    return "retry",None


def stage_code(exc):
    return {
        "Unresolved staging conflict before Chat":"blocking_conflict",
        "Invalid blocking note":"blocking_format",
        "Incomplete directing decision":"blocking_fields",
        "Text-only reader unavailable for gpt-6.2-sol":"director_unavailable",
    }.get(str(exc))


def backoff(ep, name, exc, when=None):
    instant=when or now()
    reason,reset=details(str(exc))
    path=retry_file(ep,name)
    prior=read(path,{})
    count=1+(prior.get("count",0) if prior.get("reason")==reason else 0)
    timed=reason in ("web_hold","quota_hold")
    shared=timed or reason in ("quota","expired","busy","off","unsupported","limited","rate_limited","page_backlog")
    # Collisions re-enter the queue gate promptly. Provider resets take precedence.
    base={"page_backlog":0.25,"busy":0.25,"expired":20,"off":10,"unsupported":30,
          "quota":60,"limited":60,"rate_limited":15,"visual_redo":2,"review":4}.get(reason,6)
    delay=base if reason=="page_backlog" else min(base*2**min(5,count-1),1 if reason=="busy" else 180)
    resume=instant+timedelta(minutes=360 if reason in ("quota","limited") else delay)
    if reset:
        try:
            provider=datetime.fromisoformat(str(reset).replace("Z","+00:00"))
            if timed and provider.tzinfo:
                # The DB timestamp already includes any upstream grace. Query
                # eligibility again on wake. Never issue a browser reservation here.
                resume=max(instant,provider)+timedelta(seconds=1)
            elif provider.tzinfo and provider>instant:
                resume=max(instant+timedelta(minutes=5),provider+timedelta(minutes=3))
                shared=True
        except ValueError:
            pass
    row={"shot":name,"at":instant.isoformat(),"reason":reason,"count":count,
         "retry_at":resume.isoformat(),"shared":shared}
    # Keep a canonical image-recipe step only. Never copy page text, URLs or response details.
    message=str(exc)
    # A returned composition does not count as a browser failure or an image.
    # Persist only a code from a fixed vocabulary, never raw model text.
    stage=stage_code(exc)
    if stage:
        row["before_chat"]=stage
    if re.search(r"(?:^|: )FAILED [0-9]{1,5} s \{",message):
        step=provider_fields(message).get("step")
        if isinstance(step,str) and re.fullmatch(
            r"(?:[0-9]{1,3}:(?:goto|wait|wait_gone|click|click_unless|attach|pause|read|fill|press|"
            r"more_images|download_image|download_images|timeout)|attach|timeout)",step):
            row["step"]=step
            code=provider_fields(message).get("guard")
            if reason=="recipe_failed" and step=="4:wait" and isinstance(code,str) and re.fullmatch(
                r"(?:primary|instant)_(?:mode|selection|loading|closed|timeout|unknown)",code):
                row["guard"]=code
    write(path,row)
    if shared:
        write(path.parent/"account.json",row)
    print("Chat retry",name,reason,row["retry_at"],flush=True)
    return row


def resume_time(record):
    return datetime.fromisoformat(record["retry_at"]) if record.get("retry_at") else None


def review_web_timer(ep):
    """Refresh a cached web deadline only after a current image gate check.
    Caller holds the episode image lock. Provider and all other waits are immutable.
    """
    import importlib.util
    path=retry_file(ep,'account')
    old=read(path,{})
    if (old.get("reason")!="web_hold" or not old.get('shared') or not old.get('retry_at')
            or path.is_symlink() or not re.fullmatch("L[0-9]{3}",str(old.get('shot','')))):
        return False
    if not now()<resume_time(old) or (now()-datetime.fromisoformat(old['at'])).total_seconds()<60:
        return False
    try:
        spec=importlib.util.spec_from_file_location('dcz_web_timer',Path(__file__).resolve().parents[1]/'sheetjob.py')
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        g=module.gate()
    except (ImportError,RuntimeError,ValueError,OSError,subprocess.SubprocessError):
        return False
    if g.get('held') is not False or g['lock'] is not None or g['busy_recent']:
        return False
    changed={**old,'previous_retry_at':old['retry_at'],'retry_at':now().isoformat(),
             'review':'cached web timer reconciled against image availability'}
    for dest in (retry_file(ep,old['shot']),path):
        if not dest.is_symlink() and read(dest,{})==old:
            write(dest,changed)
    return True


def _failed_checks(row):
    primary=row.get('panel',{}).get('first') or row
    checks=primary.get('checks',{})
    return frozenset(k for k,v in checks.items() if v is False)


def repeated_failure_until(ep, name, row, current, *, maps=None):
    """Pace repeated native redraws across prompt revisions. Existing takes can still be reviewed."""
    cinema=row.get('cinema')
    failed=_failed_checks(row)
    if row.get('ok') is not False or not cinema or not failed or not row.get('reviewed_at'):
        return None
    cutoff=current-REPEAT_WINDOW
    try:
        last_review=datetime.fromisoformat(row['reviewed_at'])
        if last_review <= cutoff:
            return None
    except (TypeError, ValueError):
        return None
    root=ep/'production'
    index=(read(root/'director/previs-v1/index.json',{}).get('shots',{}) if maps is None else maps)
    if index.get(name,{}).get('map',cinema.get('map'))!=cinema.get('map'):
        return None
    revision=root/'director/briefs'/(name+'-'+row['brief'][:12]+'.json')
    if revision.is_file() and not revision.is_symlink():
        note=read(revision,{})
        if note.get('source')=='director_note' and note.get('review')==row:
            return None
    ledger=root/'images'
    reviews=ledger/'reviews'/name
    recent=sorted((p for p in reviews.glob('*.json') if not p.is_symlink()),
                  key=lambda p:p.stat().st_mtime,reverse=True)
    stamps=[]
    pictures=set()
    for path in recent:
        attempt=read(path)
        if attempt.get('selected_file_index')==2 or attempt.get('reassessment'):
            continue
        if attempt.get('engine')!='chatgpt-web/chat' or not attempt.get('sha256'):
            continue
        if attempt.get('sha256') in pictures:
            continue
        try:
            at=datetime.fromisoformat(attempt['reviewed_at'])
        except (KeyError, TypeError, ValueError):
            continue
        if at<=cutoff or attempt.get('ok') is not False or _failed_checks(attempt)!=failed:
            break
        stamps.append(at)
        pictures.add(attempt['sha256'])
        if len(stamps)==REPEAT_COUNT:
            # A candidate already received from Chat still deserves its first review.
            if any(p.stat().st_mtime>last_review.timestamp() and not p.is_symlink()
                   and not (reviews/(p.stem+'.json')).exists() and p.with_suffix('.json').is_file()
                   for p in (ledger/name).glob('*.png')):
                return None
            return min(stamps)+REPEAT_WINDOW
    return None


def ready(ep,shots,*,pending=(),verified=None,report_empty=False,for_preflight=False,maps=None):
    from daily import playback_evidence
    current=now()
    shared=read(retry_file(ep,"account"),{})
    # Text-only direction can proceed during a browser quota wait. The
    # renderer and claim path always use the default guard.
    if not for_preflight and resume_time(shared) and resume_time(shared)>current:
        raise Waiting(f"Chat paused for {shared['reason']} until {shared['retry_at']}")
    if maps is None:
        maps=read(ep/'production/director/previs-v1/index.json',{}).get('shots',{})
    todo=[]
    held=[]
    complete=0
    for shot in shots:
        name=shot["id"]
        if name in pending:
            continue
        row=read(ep/"production"/"images"/f"{name}.json",{})
        if row.get("ok"):
            path=ep/"pics"/(name+".png")
            # Reuse an in-process check only until the file or receipt changes.
            # Continuity and render checks still independently hash the bytes.
            identity=None
            if verified is not None and path.is_file():
                st=path.stat()
                identity=(st.st_dev,st.st_ino,st.st_size,st.st_ctime_ns,st.st_mtime_ns,row.get("sha256"))
            cached=identity is not None and verified.get(name)==identity
            if (not path.is_symlink() and not (ep/"production"/"images"/f"{name}.json").is_symlink()
                    and approved_chat(row) and playback_evidence(ep/"production/images",name,row)
                    and (cached or pinned(path,row,"sha256"))):
                if identity is not None:
                    # A same-size edit within the same filesystem tick may leave timestamps identical.
                    # Count the freshly hashed approval, but only cache it after the tick has passed.
                    verified[name]=identity if time.time_ns()-st.st_ctime_ns>=1_000_000_000 else None
                complete+=1
                continue
            held.append((name,"check original approval"))
            continue
        retry=read(retry_file(ep,name),{})
        after=resume_time(retry)
        if after and after>current:
            held.append((name,retry["retry_at"]))
            continue
        if repeat:=repeated_failure_until(ep,name,row,current,maps=maps):
            held.append((name,"repeated visual checks until "+repeat.isoformat()))
            continue
        todo.append((shot,row))
    if not todo and held and not pending and not report_empty:
        raise Waiting(f"Waiting for {len(held)} deferred shots. Next {held[0]}")
    return todo,complete,held


def visual_result(ep, name, task):
    if task is None:
        return
    try:
        task.result()
    except (Waiting, subprocess.TimeoutExpired,subprocess.CalledProcessError) as exc:
        backoff(ep,name,exc)

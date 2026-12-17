"""Read-only observations for the serial's production book. No service or release capability."""
from datetime import datetime, timedelta
from math import isfinite
import daily


def checked(ledger, key, row):
    """Reuse the digest cache shared with review metrics. Never approve from a filename."""
    if (not daily.SAFE_SHOT.fullmatch(key) or not 1<=int(key[1:])<=300 or key!=f'L{int(key[1:]):03d}'
            or (ledger/(key+'.json')).is_symlink() or not isinstance(row,dict)):
        return False
    try:
        return bool(daily._matches_approval(ledger,key,row,row))
    except (ValueError,KeyError,AttributeError,TypeError):
        return False


def pace(stamps, started, tick, hours):
    left=max(started,tick-3600*hours)
    span=max(0,tick-left)
    count=sum(left<=x<=tick for x in stamps)
    return dict(approved=count,elapsed_s=round(span),per_hour=round(count*3600/span,3) if span>=60 else None)


def budget(samples, total, remaining):
    """Sensitivity analysis only. queue_seconds already contains the gate time."""
    valid=[]
    for row in samples:
        chat,queue=row.get('chat_seconds'),row.get('queue_seconds')
        if (row.get('selected_file_index',1) not in (1,None) or row.get('fallback') or
            row.get('engine','chatgpt-web/chat')!='chatgpt-web/chat' or
            any(type(n) not in (int,float) or not isfinite(n) for n in (chat,queue))
            or not 0<chat<=2500 or not 0<=queue<=2500):
            continue
        valid.append((chat,queue))
    mean=lambda index:sum(row[index] for row in valid)/len(valid) if valid else None
    chat,queue=mean(0),mean(1)
    seconds=chat+queue if valid else None
    enough=len(valid)>=5
    def cost(count,cycle):
        return round(count*cycle/.9/3600,2) if enough else None
    out=dict(measured_orders=len(valid),chat_s=round(chat,2) if valid else None,
             wait_s=round(queue,2) if valid else None,cycle_s=round(seconds,2) if valid else None,
             chat_only_h=cost(total,chat),episode_h=cost(total,seconds),remaining_h=cost(remaining,seconds),
             assumption='90% usable per request, one picture per request; excludes direction, QA and render')
    for hours in (9,24):
        limit=hours*3600*.9/total
        out[f'window_{hours}h']=dict(max_cycle_s=round(limit,2),fits_images_only=(seconds<=limit if enough else None))
    return out


def _boards(root):
    from director import continuity_matches
    boards={}
    owners=set()
    for path in sorted((root/'director').glob('S[0-9][0-9].json')):
        if path.is_symlink():
            raise ValueError('linked board')
        board=daily.read(path)
        scene=int(path.stem[1:])
        if board['scene']!=scene:
            raise ValueError('wrong scene')
        boards[scene]={}
        for panel in board['panels']:
            name=panel['id']
            if (not daily.SAFE_SHOT.fullmatch(name) or name in owners
                or not isinstance(panel['match'],list)
                or any(not daily.SAFE_SHOT.fullmatch(m) or m>=name for m in panel['match'])):
                raise ValueError('broken reference')
            owners.add(name)
            boards[scene][name]=dict(panel,match=continuity_matches(root.parent,board,panel))
    return boards


def routing(boards, approved, seen, busy, deferred, hold):
    from production import reference_load
    all_panels={name:p for scene in boards.values() for name,p in scene.items()}
    new=set(all_panels)-seen-approved
    eligible={key for key,panel in all_panels.items() if set(panel['match'])<=approved}-approved
    idle={key for key in eligible if key not in deferred and
          all(abs(int(key[1:])-int(other[1:]))>1 for other in busy)}
    loads=reference_load(boards,approved,wanted=new)
    roots=sorted((name for name in loads if name in eligible),key=lambda name:(-loads[name],name))
    return dict(mapped=len(all_panels),untried=len(new),dependency_blocked=len(new-eligible),
                missing_parent=sorted(set(loads)-set(all_panels)),available_before_hold=sorted(idle&new),
                available_now=sorted(idle&new) if not hold else [],hold=hold,
                roots=[dict(shot=k,dependants=loads[k],available=k in idle and not hold) for k in roots])


def teaser(ep, boards, approved):
    """Read the actual cut list from the pinned timeline, not a writing draft."""
    root=ep/'production'
    summary=dict(expected=30,seconds=90,approved=0,declared=False)
    if not (root/'episode.json').exists():
        return summary
    manifest=daily.read(root/'episode.json')
    edit=ep/'edit'
    revision=daily.read(root/'director/edit.json',{})
    if revision:
        edit=edit/'directed'
    path=edit/'timeline.json'
    digest=revision.get('timeline') if revision else manifest.get('timeline_sha256')
    if not digest or path.is_symlink() or not daily.pinned(path,{'pin':digest},'pin'):
        raise ValueError('unverified timeline')
    timeline=daily.read(path)
    if timeline['clips']!=manifest['reel']['clips']:
        raise ValueError('changed reel')
    beats=timeline['beats']
    starts={daily.frame(b['t0']):b['pic'] for b in beats}
    daily.intervals(timeline['clips'],{daily.frame(b['t0']):daily.frame(b['t1']) for b in beats})
    shots=[starts[c['in_frame']] for c in timeline['clips']]
    flat={key:v for s in boards.values() for key,v in s.items()}
    if len(set(shots))!=30 or not set(shots)<=set(flat):
        raise ValueError('missing or duplicate reel shots')
    missing=set(shots)-approved
    closure=set(missing)
    for name in sorted(flat,reverse=True):
        if name in closure:
            closure.update(set(flat[name]['match'])-approved)
    summary.update(declared=True,approved=30-len(missing),slots=shots,
                   missing=sorted(missing),including_dependencies=sorted(closure))
    return summary


def snapshot(ep, summary, receipts, samples, stage, retries, current, valid=None):
    """Safe to call again in the same worker. Contains IDs, counts, flags and timestamps only."""
    root=ep/'production'
    tick=current.timestamp()
    total=summary['total']
    approved=(set(valid) if valid is not None else
              {k for k,r in receipts.items() if checked(root/'images',k,r)})
    suspect=sorted(k for k,r in receipts.items() if daily.SAFE_SHOT.fullmatch(k) and r.get('ok') and k not in approved)
    missing=max(0,total-len(approved))
    stamps=[]
    for key in approved:
        stamp=daily._status_time(receipts[key].get('reviewed_at'))
        if stamp is not None and 0<stamp<=tick:
            stamps.append(stamp)
    started=min([tick,summary['since'],*stamps])
    status={k:pace(stamps,started,tick,h) for k,h in [('last_3h',3),('last_24h',24)]}
    status.update(elapsed_s=round(tick-started),verified=len(approved),remaining=missing,
                  untimed=len(approved)-len(stamps),invalid_approvals=suspect,
                  scenario_90=budget(samples,total,missing))
    warnings=[]
    if suspect:
        warnings.append('invalid_approval')
    if status['untimed']:
        warnings.append('undated_approval')
    if missing and tick-started>=3600 and not any(tick-s<3600 for s in stamps):
        warnings.append('no_verified_approval_1h')
    for h in (9,24):
        if status['scenario_90'][f'window_{h}h']['fits_images_only'] is False:
            warnings.append(f'images_exceed_{h}h')
    boards=_boards(root)
    if sum(map(len,boards.values()))<total:
        warnings.append('boards_incomplete')
    hold=bool(suspect or summary.get('account_hold'))
    busy=set()
    if stage.get('state')=='running':
        busy={k for k in [stage.get('shot'),*(stage.get('overlap') or {}).values()]
              if isinstance(k,str) and daily.SAFE_SHOT.fullmatch(k) and k not in approved}
    for pending in summary.get('pending',[]):
        if pending.get('shot') not in busy:
            continue
        if pending.get('state') in ('awaiting_retry','deferred'):
            busy.discard(pending['shot'])
        if pending.get('phase')=='gate':
            hold=True
        if pending.get('state')=='stale_request':
            hold=True
            warnings.append('stale_request')
    deferred=set(suspect)|{k for k,r in retries.items() if (daily._status_time(r.get('retry_at')) or 0)>tick}
    flow=routing(boards,approved,set(receipts),busy,deferred,hold)
    status['queue']=flow
    if busy:
        flow['in_progress']=sorted(busy)
    if flow['missing_parent']:
        warnings.append('missing_reference')
    if flow['untried'] and flow['dependency_blocked']==flow['untried']:
        warnings.append('all_fresh_depend_on_masters')
    if hold:
        warnings.append('browser_wait')
    try:
        status['teaser']=teaser(ep,boards,approved)
    except (OSError,ValueError,TypeError,KeyError,IndexError,daily.Waiting):
        warnings.append('invalid_teaser_manifest')
        status['teaser']=dict(declared=False,approved=0,expected=30)
    # 21:00 is a comparison window only. Never assign, imply or shift a publication.
    next_end=datetime.combine(current.date(),daily.EVENING,daily.TEHRAN)
    if next_end<=current:
        next_end+=timedelta(days=1)
    left=(next_end-current).total_seconds()
    status['next_21h']=dict(hours_left=round(left/3600,2),
                            required_approvals_per_hour=round(missing*3600/left,2))
    if missing and status['last_24h']['elapsed_s']>=3600 and status['last_24h']['per_hour']<missing*3600/left:
        warnings.append('below_next_evening_pace')
    # Presence is an observation, never evidence of delivery or permission to release.
    final=ep/'final'
    status['records_present']={name:not (final/name).is_symlink() and (final/name).is_file()
        and (final/name).stat().st_size>0 for name in ('long-receipt.json','reel-receipt.json',
        'release.json','published.json','long-published.json')}
    if missing and status['records_present']['reel-receipt.json']:
        warnings.append('render_record_with_missing_frames')
    status['warnings']=warnings
    status['checked']=current.isoformat()
    return status


def persian(flow):
    q=flow['queue']
    tr=flow['teaser']
    b=flow['scenario_90']
    roots='، '.join(f"{r['shot']} ({r['dependants']})" for r in q['roots'][:5]) or 'ندارد'
    lines=['# پایش ظرفیت تصویر',f"آخرین بررسی به وقت تهران {flow['checked'][11:16]}",
           f"در ۳ و ۲۴ ساعت اخیر به‌ترتیب {flow['last_3h']['approved']} و {flow['last_24h']['approved']} تأیید زمان‌دار داریم.",
           f"از {q['untried']} نمای بدون برداشت، {q['dependency_blocked']} منتظر مرجع و {len(q['available_now'])} در صف آماده‌اند.",
           f"مرجع‌ها و تعداد وابسته‌های بدون برداشت آن‌ها  {roots}",
           f"تیزر ۹۰ثانیه‌ای {tr['approved']} از ۳۰ نما، با وابستگی‌ها {len(tr['including_dependencies'])} تأیید مانده است." if tr['declared'] else 'فهرست تیزر هنوز تأیید نشده است.',
           f"برای رسیدن به ساعت ۲۱ بعدی، به {flow['next_21h']['required_approvals_per_hour']} تأیید در ساعت نیاز است."]
    if b['episode_h'] is not None:
        lines.append(f"اگر از هر ۱۰۰ درخواست ۹۰ قاب قابل استفاده باشد، زمان چت و انتظار برای یک قسمت حدود {b['episode_h']} ساعت است. کارگردانی، داوری و رندر جداست.")
        for h in (9,24):
            fit=b[f'window_{h}h']
            label='در این بازه می‌گنجد' if fit['fits_images_only'] else 'از این بازه بیشتر است'
            lines.append(f"بودجهٔ هر درخواست در {h} ساعت {fit['max_cycle_s']} ثانیه است. میانگین {b['cycle_s']} ثانیه {label}.")
    else:
        lines.append('تعداد نمونه‌های کامل برای برآورد سرعت کافی نیست.')
    if 'no_verified_approval_1h' in flow['warnings']:
        lines.append('در یک ساعت اخیر تأیید زمان‌دار جدیدی ثبت نشده است.')
    if flow['invalid_approvals']:
        lines.append(f"تعداد تأییدهای ناسازگار با فایل تصویر {len(flow['invalid_approvals'])} است.")
    if q['hold']:
        lines.append('مانع در وضعیت مرورگر، حساب یا سلامت فایل‌ها ثبت شده است.')
    lines.append('این محاسبه زمان انتشار تعیین نمی‌کند.')
    return '\n\n'.join(lines)+'\n'


def monitor(ep, summary, receipts, samples, stage, retries, current, valid):
    # A bad observation should not stop the image worker or grant an approval.
    try:
        report=snapshot(ep,summary,receipts,samples,stage,retries,current,valid)
        summary['throughput']=report
        from desk import text_file
        text_file(ep/'production/director/CAPACITY.md',persian(report))
    except (OSError,ValueError,KeyError,TypeError,IndexError,AttributeError,ImportError,daily.Waiting):
        summary.setdefault('throughput',dict(checked=current.isoformat(),warnings=['capacity_unavailable']))


def headroom(group=None,meminfo=None):
    """Allow one additional text reader only on a healthy worker. Fail closed."""
    from pathlib import Path
    root=group or Path('/sys/fs/cgroup')
    info=meminfo or Path('/proc/meminfo')
    try:
        cap=int((root/'memory.max').read_text())
        used=int((root/'memory.current').read_text())
        reclaimable=int(next(line.split()[1] for line in (root/'memory.stat').read_text().splitlines()
                             if line.startswith('inactive_file ')))
        available=1024*int(next(line.split()[1] for line in info.read_text().splitlines()
                                if line.startswith('MemAvailable:')))
        pressure=float((root/'memory.pressure').read_text().split('avg10=')[1].split()[0])
        return (cap>used>0 and 0<=reclaimable<=used and
                min(available,cap-used+reclaimable)>=3*1024**3 and pressure<1.0)
    except (OSError,ValueError,TypeError,StopIteration,IndexError):
        return False

"""One scheduling pass. No calls to the model, publication APIs or service restarts."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import fcntl
import json
import re
import subprocess
import sys
from uuid import UUID

from cover import cover_history

DIR = Path(__file__).resolve().parent
HOSTS = dict(zip(('CoinePro-Hub','TraydeYar-Bot','workshop-3','workshop-4'),cover_history.HOSTS))
INCUS = '/usr/bin/incus'
LIMIT = {'reel': 3072, 'stories': 2048, 'tg_post': 2048}


def db(sql, params=None):
    cmd = [INCUS, 'exec', 'hub', '--', 'docker','exec','-i','coinepro-hq-postgres-1',
           'psql','-w','-U','hq','-d','hq','-X','-qAt','-v','ON_ERROR_STOP=1']
    for name,value in (params or {}).items():
        cmd.extend(['-v', name+'='+value])
    tx = "BEGIN; SET LOCAL join_collapse_limit=3; SET LOCAL from_collapse_limit=3; SET LOCAL statement_timeout='5s'; SET LOCAL lock_timeout='650ms';\n"
    proc = subprocess.run(cmd, input=tx+sql+'\nCOMMIT;\n', capture_output=True, text=True, timeout=12)
    if proc.returncode:
        # Never pass database error detail / row data through to the journal.
        raise RuntimeError('database refused transaction')
    return proc.stdout.strip()


def probe(cap, jobs):
    host = HOSTS[cap['hostname']]
    unit = 'hq-workshop-runner.service' if host.startswith('workshop-') else 'hq-runner@studio.service'
    args = [unit, cap['id'], [j['work_ref'] for j in jobs], sorted({j['kit'] for j in jobs})]
    try:
        cmd = [INCUS,'exec',host,'--','/usr/sbin/runuser','-u','studio','--','/usr/bin/python3',
               '-I','-B','-c',(DIR/'probe.py').read_text()]
        proc = subprocess.run(cmd, input=json.dumps(args), capture_output=True, text=True, timeout=8,check=True)
        return json.loads(proc.stdout)
    except (ValueError, OSError, subprocess.SubprocessError):
        print('probe unavailable', host, file=sys.stderr)
        return {}


def available():
    total = int(next(l for l in Path('/proc/meminfo').read_text().splitlines()
                     if l.startswith('MemAvailable:')).split()[1])//1024
    pressure = float(Path('/proc/pressure/memory').read_text().split()[1].split('=')[1])
    return max(0,total-4096) if pressure<10 else 0


def eligible(j, caps, live):
    src, ref, kit = j['hostname'], j['work_ref'], j['kit']
    source = live.get(src)
    if (not source or ref not in source['clear'] or caps[src]['busy']<=caps[src]['slots']
            or not live.get('CoinePro-Hub',{}).get('kits',{}).get(kit)):
        return []
    choices = []
    for name,c in caps.items():
        dest = live.get(name)
        if (name==src or c['company_id']!=caps[src]['company_id'] or c['busy']>=c['slots']
                or not dest or dest['running']>=c['slots'] or ref not in dest['new']
                or dest['free']<LIMIT[j['kind']] or dest['pressure']>=10 or dest['disk']<4096
                or dest['kits'].get(kit)!=live['CoinePro-Hub']['kits'][kit]):
            continue
        choices.append(name)
    return choices


def plan(jobs, caps, live, budget):
    # Up to three destinations. Compare all feasible matches, keep the earliest
    # deadlines among equally full plans, then prefer idle nodes with more RAM.
    # Per source never move the last slots of work. One new job per target/pass.
    candidates = [(j,eligible(j,caps,live)) for j in jobs]
    best, quality = [], (0, (), ())

    def visit(start, remaining, taken, excess, indexes, targets):
        nonlocal best, quality
        key = (len(indexes), tuple(-i for i in indexes),
               tuple((-caps[d]['busy'], -live[d]['running'], live[d]['free'], d) for d in targets))
        if key>quality:
            quality=key
            best=[(jobs[i],d) for i,d in zip(indexes,targets)]
        if len(taken)>=len(caps)-1 or remaining<min(LIMIT.values()):
            return
        for i in range(start,len(candidates)):
            job, choices=candidates[i]
            cost=LIMIT[job['kind']]
            src=job['hostname']
            if remaining<cost or excess[src]<=0:
                continue
            for dest in choices:
                if dest not in taken:
                    visit(i+1,remaining-cost,taken|{dest},{**excess,src:excess[src]-1},
                          indexes+[i],targets+[dest])

    visit(0,budget,set(),{n:c['busy']-c['slots'] for n,c in caps.items()},[],[])
    return best


def move(job,dest,caps):
    src = job['hostname']
    params = dict(job=str(UUID(job['job_id'])), ref=job['work_ref'],flow=job['flow_key'],kit=job['kit'],
                  src=str(UUID(caps[src]['id'])),dst=str(UUID(caps[dest]['id'])))
    return db((DIR/'move.sql').read_text(),params)=='moved'


def run(apply):
    snapshot = json.loads(db((DIR/'snapshot.sql').read_text()))
    rows, jobs = snapshot['caps'] or [], snapshot['jobs'] or []
    caps = {c['hostname']:c for c in rows}
    if len(caps)!=len(rows) or not set(caps)<=set(HOSTS):
        raise RuntimeError('ambiguous workshops')
    jobs = [j for j in jobs if j['kind'] in LIMIT and re.fullmatch(r'W-[0-9]{6,12}',j['work_ref'])
            and re.fullmatch('[a-z0-9-]+',j['kit']) and re.fullmatch('[a-z0-9_]+',j['flow_key'])]
    if not jobs:
        if not apply:
            print({HOSTS[n]:c['busy'] for n,c in caps.items()}, 'no eligible overflow')
        return
    with ThreadPoolExecutor(4) as pool:
        live = dict(zip(caps,pool.map(lambda c:probe(c,jobs),rows)))
    if not apply:
        for name,c in caps.items():
            m = live[name]
            print(HOSTS[name],'load',c['busy'],'slots',c['slots'],'live',m.get('running'),
                  'headroom MiB',m.get('free'),'empty',len(m.get('clear',[])))
    placements = plan(jobs,caps,live,available())
    if not placements:
        print('deferred',len(jobs),'no safe target')
    failed = False
    for j,d in placements:
        src,ref = j['hostname'],j['work_ref']
        label = f"{ref} {HOSTS[src]} -> {HOSTS[d]}"
        if not apply:
            print('plan',label)
            continue
        try:
            family = j['kit'].split('-')[0]
            if family in cover_history.FAMILIES and j['kind']=='reel':
                count = cover_history.sync(HOSTS[d],family)
                print('cover references',family,count)
            # Files/heartbeats may have changed during cache preparation.
            for name in {src,d,'CoinePro-Hub'}:
                live[name] = probe(caps[name],[j])
            if d not in eligible(j,caps,live) or available()<LIMIT[j['kind']]:
                print('no longer eligible',label)
                continue
            print('assigned' if move(j,d,caps) else 'changed before commit',label)
        except Exception as exc:
            print('deferred', label, type(exc).__name__, file=sys.stderr)
            failed = True
    if failed:
        raise RuntimeError('incomplete pass')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply',action='store_true')
    args = parser.parse_args()
    with Path(__file__).open('rb') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            sys.exit(0)
        run(args.apply)

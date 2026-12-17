"""Refresh compact reference inputs only. No private workspace or model data."""
import base64
import hashlib
import json
import subprocess
import sys
from cover import cover_history as covers

FILES = ('dotcoin-reels/questions.json','fxbyfx-reels/questions.json','dotcoin-reels/site/glossary.txt')
TRANSFER = r"""
from pathlib import Path
import base64, hashlib, json, os, stat, sys, secrets
root = Path('/home/studio/kits')
files = json.loads(sys.argv[1])
incoming = json.load(sys.stdin)
out = {}
for rel in files:
    p = root / rel
    st = p.lstat()
    if not (p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid()
            and st.st_nlink==1 and st.st_size<=1024**2):
        raise ValueError('unsafe kit file')
    with p.open('rb') as f:
        data = f.read(1024**2+1)
    if len(data)!=st.st_size or p.stat().st_ctime_ns!=st.st_ctime_ns:
        raise ValueError('unstable kit input')
    if not incoming:
        out[rel]=[st.st_mtime_ns,base64.b64encode(data).decode(),hashlib.sha256(data).hexdigest()]
        continue
    stamp,b64,digest = incoming[rel]
    raw = base64.b64decode(b64,validate=True)
    if len(raw)>1024**2 or hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError('invalid kit input')
    if raw==data:
        continue
    if stamp<=st.st_mtime_ns or stat.S_IMODE(st.st_mode)!=0o664:
        out[rel]='preserved-local'
        continue
    if rel.endswith('.json'):
        doc=json.loads(raw)
        if doc['kit']!=rel.split('/')[0] or not isinstance(doc['questions'],list):
            raise ValueError('kit mismatch')
    elif not raw.decode('utf8').strip():
        raise ValueError('empty glossary')
    # Both files are read-only inputs generated centrally on hub. Never sync back.
    temp=p.with_name('.studio-'+secrets.token_hex(10))
    os.umask(0o002)
    with temp.open('xb') as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    os.utime(temp,ns=(stamp,stamp))
    if p.stat().st_ctime_ns!=st.st_ctime_ns or temp.stat().st_gid!=st.st_gid:
        raise ValueError('kit input changed')
    os.replace(temp,p)
    if p.read_bytes()!=raw:
        raise ValueError('kit checksum')
    out[rel]='updated'
print(json.dumps(out))
"""


def feed(host, source):
    if host not in ('hub','workshop-3','workshop-4'):
        raise ValueError('unexpected host')
    cmd = ['/usr/bin/incus','exec',host,'--','/usr/sbin/runuser','-u','studio','--',
           '/usr/bin/python3','-I','-B','-c',TRANSFER,json.dumps(FILES)]
    data = subprocess.run(cmd, input=json.dumps(source), capture_output=True, text=True, timeout=10, check=True)
    return json.loads(data.stdout)


def refresh():
    failures = 0
    source = feed('hub', {})
    for path in FILES:
        timestamp, body, digest = source[path]
        raw = base64.b64decode(body,validate=True)
        if not (isinstance(timestamp,int) and 0<len(raw)<=1024**2 and hashlib.sha256(raw).hexdigest()==digest):
            raise ValueError('source corruption')
    for host in ('workshop-3','workshop-4'):
        try:
            changes = feed(host,source)
            print(host, 'updated',list(k for k in FILES if changes.get(k)=='updated'),
                  'preserved',list(k for k in FILES if changes.get(k)=='preserved-local'))
        except Exception as exc:
            print('input sync error',host,type(exc).__name__,file=sys.stderr)
            failures += 1
    for family in covers.FAMILIES:
        try:
            recent = covers.collect(family)
            print(family,'covers',len(recent))
        except Exception as exc:
            print('retained last cover references',family,type(exc).__name__,file=sys.stderr)
            failures += 1
            continue
        for host in covers.HOSTS:
            try:
                covers.store(host,family,recent)
            except Exception as exc:
                print('cover sync error',host,family,type(exc).__name__,file=sys.stderr)
                failures += 1
    return int(bool(failures))


if __name__=='__main__':
    sys.exit(refresh())

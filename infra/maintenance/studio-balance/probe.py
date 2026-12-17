"""Read-only, executed as studio inside one Incus. Return only non-secret evidence."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

HOME = Path('/home/studio')
CONFIG = HOME / '.config/hq-runner'
CGROUP = Path('/sys/fs/cgroup')
MB = 1024**2


def room(root):
    limit = (root / 'memory.max').read_text().strip()
    if limit == 'max':
        return 2**30
    stats = dict(x.split() for x in (root / 'memory.stat').read_text().splitlines())
    used = int((root / 'memory.current').read_text()) - int(stats['inactive_file'])
    return (int(limit) - used) // MB


def empty(ref, known):
    path = HOME / 'hq-workspace' / ref
    record = known.get(ref, {})
    if not isinstance(record, dict) or set(record) - {'closed_at', 'created_at', 'last_used_at'} or record.get('closed_at'):
        return False
    if not os.path.lexists(path):
        return True
    return (not path.is_symlink() and path.is_dir() and path.owner() == 'studio'
            and not any(path.iterdir()))


def fingerprint(name):
    """Match kit instructions, tools and variable per-page question inputs."""
    root = HOME / 'kits' / name
    files = [root / 'README.md', root / 'questions.json', root / 'site/glossary.txt']
    family = name.split('-')[0]
    if name == 'bjtech-telegram':
        files += [root.parent/'bjtech-common/brand/config.json', root.parent/'bjtech-reels/sources.md']
    for base in (root, root.parent / (family + '-common')):
        for sub in ('tools', 'bank'):
            for pattern in ('*.py', '*.md', '*.json'):
                files.extend(sorted((base / sub).glob(pattern)))
    if not files[0].is_file():
        return None
    h = hashlib.sha256()
    for path in files:
        if path.is_file():
            h.update(str(path).encode())
            file_hash = hashlib.sha256()
            with path.open('rb') as stream:
                for block in iter(lambda: stream.read(1024 * 128), b''):
                    file_hash.update(block)
            h.update(file_hash.digest())
    return h.hexdigest()


def inspect(args):
    unit, expected, refs, kits = args
    state = json.loads((CONFIG / 'state.json').read_text())
    known = json.loads((CONFIG / 'workspaces.json').read_text())
    props = subprocess.check_output(['/usr/bin/systemctl','show',unit,'-p','ActiveState','-p','User',
                                     '-p','ControlGroup'], text=True)
    spec = dict(x.split('=', 1) for x in props.splitlines())
    if (os.getuid() != HOME.stat().st_uid or not os.getuid() or spec['User'] != 'studio'
            or spec['ActiveState'] != 'active' or state['state'] != 'online'
            or state['via'] != 'private' or state['server_id'] != expected
            or not -5 <= time.time()-state['last_ok_at'] < 75
            or any(not re.fullmatch('W-[0-9]{6,12}', ref) for ref in refs)
            or any(not re.fullmatch('[a-z0-9-]+', kit) for kit in kits)):
        return {}
    group = CGROUP / spec['ControlGroup'].lstrip('/')
    age = float((CGROUP / 'memory.pressure').read_text().split()[1].split('=')[1])
    return dict(running=state['running_jobs'], free=min(room(CGROUP),room(group)), pressure=age,
                disk=shutil.disk_usage(HOME/'hq-workspace').free//MB,
                clear=[ref for ref in refs if empty(ref,known)],
                new=[ref for ref in refs if ref not in known and not os.path.lexists(HOME/'hq-workspace'/ref)],
                kits={name:fingerprint(name) for name in kits})


if __name__ == '__main__':
    print(json.dumps(inspect(json.load(sys.stdin))))

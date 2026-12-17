"""Transfer a bounded, atomic cover reference sheet, never a workshop's work tree."""
import base64
import hashlib
import json
import re
import subprocess

HOSTS = ("hub", "tradeyar", "workshop-3", "workshop-4")
FAMILIES = {"bitmart": "bitmart_cover.jpg", "zaribsad": "z100x_cover.jpg"}
PYTHON = "/home/studio/kits/prochart-reels/venv-render/bin/python"

# Run as the tenant, including image decoding. Neither files nor image libraries
# from a workshop are opened as root. No user-controlled path crosses hosts.
_REMOTE = r"""
import base64, hashlib, io, json, os, re, secrets, stat, sys
family, filename, action, *args = sys.argv[1:]
DIR = os.O_DIRECTORY | os.O_NOFOLLOW
READ = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW

def walk(fd, *parts, create=False):
    for part in parts:
        if create:
            try:
                os.mkdir(part, 0o700, dir_fd=fd)
            except FileExistsError:
                pass
        new = os.open(part, DIR, dir_fd=fd)
        if create and os.fstat(new).st_uid != os.getuid():
            raise ValueError("invalid cache directory")
        os.close(fd)
        fd = new
    return fd

home = walk(os.open("/", DIR), "home", "studio")
if not os.getuid() or os.getuid() != os.fstat(home).st_uid:
    raise RuntimeError("expected studio")
if action == "put":
    folder = walk(home, ".cache", "studio-covers", family, create=True)
    name = "recent-v1.json"
    payload = sys.stdin.buffer.read(12*1024*1024)
    if hashlib.sha256(payload).hexdigest() != args[0]:
        raise ValueError("damaged transfer")
    doc = json.loads(payload)
    if doc["family"] != family or len(doc["covers"]) > 4:
        raise ValueError("invalid sheet")
    for item in doc["covers"]:
        if hashlib.sha256(base64.b64decode(item["jpeg"], validate=True)).hexdigest() != item["sha256"]:
            raise ValueError("bad cover digest")
    try:
        meta = os.stat(name, dir_fd=folder, follow_symlinks=False)
        if not stat.S_ISREG(meta.st_mode) or meta.st_uid != os.getuid() or meta.st_nlink != 1:
            raise ValueError("invalid cache path")
        with os.fdopen(os.open(name, READ, dir_fd=folder), "rb") as stream:
            if stream.read(len(payload)+1) == payload:
                print(args[0])
                sys.exit(0)
    except FileNotFoundError:
        pass
    tmp = ".recent-" + secrets.token_hex(12)
    fd = os.open(tmp, os.O_CREAT | os.O_WRONLY | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=folder)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, name, src_dir_fd=folder, dst_dir_fd=folder)
    except BaseException:
        try:
            os.unlink(tmp, dir_fd=folder)
        except FileNotFoundError:
            pass
        raise
    with os.fdopen(os.open(name, READ, dir_fd=folder), "rb") as stream:
        print(hashlib.sha256(stream.read(len(payload)+1)).hexdigest())
    sys.exit(0)

root = walk(home,"hq-workspace")
def cover(ref):
    if not re.fullmatch(r"W-[0-9]{6,12}", ref):
        return
    work = os.open(ref, DIR, dir_fd=root)
    try:
        qc = os.open("qc", DIR, dir_fd=work)
        try:
            fd = os.open(filename, READ, dir_fd=qc)
        finally:
            os.close(qc)
    finally:
        os.close(work)
    with os.fdopen(fd, "rb") as stream:
        meta = os.fstat(fd)
        if (not stat.S_ISREG(meta.st_mode) or meta.st_uid != os.getuid()
                or meta.st_nlink != 1 or not 0 < meta.st_size <= 2*1024*1024):
            return
        data = stream.read(meta.st_size+1)
        if len(data) != meta.st_size or os.fstat(fd).st_ctime_ns != meta.st_ctime_ns:
            return
        return meta.st_mtime_ns, data

if action == "list":
    rows = []
    for ref in os.listdir(root):
        try:
            result = cover(ref)
            if result:
                stamp, data = result
                rows.append([stamp, ref, hashlib.sha256(data).hexdigest()])
        except (FileNotFoundError, NotADirectoryError, PermissionError, IsADirectoryError):
            continue
        except OSError as exc:
            import errno
            if exc.errno != errno.ELOOP:
                raise
    print(json.dumps(rows))
elif action == "read":
    from PIL import Image
    result = cover(args[0])
    if not result:
        sys.exit(0)
    stamp, data = result
    if str(stamp) != args[1] or hashlib.sha256(data).hexdigest() != args[2]:
        raise ValueError("cover changed")
    try:
        with Image.open(io.BytesIO(data),formats=["JPEG"]) as im:
            if im.size != (1080,1920):
                sys.exit(0)
            im.load()
    except (OSError,ValueError,Image.DecompressionBombError):
        sys.exit(0)
    sys.stdout.buffer.write(data)
else:
    raise ValueError("invalid action")
"""


def _call(host, family, action, *args, data=b""):
    if host not in HOSTS or family not in FAMILIES:
        raise ValueError("unknown workshop or family")
    cmd = ["/usr/bin/incus", "exec", host, "--", "/usr/sbin/runuser", "-u", "studio",
           "--", PYTHON, "-I", "-B", "-c", _REMOTE, family, FAMILIES[family], action, *args]
    proc = subprocess.run(cmd, input=data, capture_output=True, timeout=20)
    if proc.returncode:
        raise RuntimeError(f"cover history {action} failed on {host}")
    return proc.stdout


def collect(family):
    rows = []
    for host in HOSTS:
        for stamp, ref, digest in json.loads(_call(host, family, "list")):
            if (not re.fullmatch("W-[0-9]{6,12}",ref) or not re.fullmatch("[0-9a-f]{64}",digest)
                    or type(stamp) is not int or stamp <= 0):
                raise ValueError("invalid cover metadata")
            rows.append((stamp, ref, digest, host))
    selected = []
    refs, digests = set(), set()
    for stamp, ref, digest, host in sorted(rows, reverse=True):
        if ref in refs:
            continue
        refs.add(ref)  # A previous rendering of this work is never current.
        if digest in digests:
            continue
        data = _call(host, family, "read", ref, str(stamp), digest)
        if not data:
            continue
        if not data.startswith(b"\xff\xd8") or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("corrupt source JPEG")
        digests.add(digest)
        selected.append(dict(ref=ref, mtime_ns=stamp, sha256=digest, jpeg=base64.b64encode(data).decode()))
        if len(selected)==4:
            break
    return selected[::-1]


def plan(family):
    """Read-only preflight, safe for printing. No output media or credentials."""
    return [{k:v for k,v in row.items() if k != "jpeg"} for row in collect(family)]


def sync(host: str, family: str) -> int:
    if host not in HOSTS or family not in FAMILIES:
        raise ValueError("unknown workshop or family")
    return store(host, family, collect(family))


def store(host, family, covers):
    data = json.dumps(dict(family=family, covers=covers), separators=(",",":")).encode()
    digest = hashlib.sha256(data).hexdigest()
    if _call(host, family, "put", digest, data=data).strip() != digest.encode():
        raise ValueError("destination digest mismatch")
    return len(covers)

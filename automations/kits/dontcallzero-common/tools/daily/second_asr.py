"""Independent check of unclear dialogue using the local Whisper large-v3 weights."""
import json
import os
from pathlib import Path
import re
import subprocess

from daily import now, read, sha, write

WEIGHTS = "/home/studio/kits/prochart-reels/asr/models"
TRANSCRIBE = """
import sys, json, numpy as np
from pathlib import Path
from faster_whisper import WhisperModel
model_dir, = Path('/local/models--Systran--faster-whisper-large-v3/snapshots').glob('*/model.bin')
model = WhisperModel(str(model_dir.parent), device='cpu', compute_type='int8',
                     cpu_threads=2, local_files_only=True)
def listen(x):
    segments,_ = model.transcribe(x, language='fa', beam_size=5, vad_filter=False,
                                  condition_on_previous_text=False, temperature=0)
    return ' '.join(s.text.strip() for s in segments)
x = np.frombuffer(sys.stdin.buffer.read(), dtype='<f4').copy()
i,j = map(int,sys.argv[1:])
assert 0 < i < j < len(x)
print(json.dumps(dict(context=listen(x), solo=listen(x[i:j])),ensure_ascii=False))
"""


def room():
    group = Path("/sys/fs/cgroup")
    try:
        cap = int((group/"memory.max").read_text())
        used = int((group/"memory.current").read_text())
        stats = dict(line.split() for line in (group/"memory.stat").read_text().splitlines())
        free = cap - used + int(stats["inactive_file"])
        pressure = float((group/"memory.pressure").read_text().split("full avg10=")[1].split()[0])
        return free >= 6 * 1024**3 and pressure < 5
    except (OSError, KeyError, ValueError, IndexError):
        return False


def normalize(text):
    return " ".join(re.sub(r"[^\w\s]", "", text.replace("ي","ی").replace("ك","ک")).split())


def agrees(want, result):
    line = normalize(want)
    surrounding = " " + normalize(result["context"]) + " "
    return (len(line.split()) >= 4 and normalize(result["solo"]) == line
            and surrounding.count(" " + line + " ") == 1)


def eligible(stats, first):
    return (stats.get("speaker_ok") is True and stats.get("bursts") == []
            and stats.get("edge", 1) <= 0.02 and 0.45 <= stats.get("len",0) <= 8.5
            and bool(first.get("heard")) and first.get("sim", 1) < 0.77)


def listen(paths):
    parts = [subprocess.check_output(
        ["ffmpeg","-v","error","-nostdin","-threads","1","-i",str(path),
         "-ar","16000","-ac","1","-f","f32le","pipe:1"],timeout=20) for path in paths]
    a, b = len(parts[0])//4, len(parts[1])//4
    command = ["docker","run","-i","--rm","--pull","never","--network","none",
        "--user", f"{os.getuid()}:{os.getgid()}", "--cpus","2","--memory","3900m",
        "--memory-swap","4156m","--read-only","--tmpfs","/tmp:size=64m",
        "-e","HOME=/tmp","-e","HF_HUB_OFFLINE=1","-v",WEIGHTS+":/local:ro",
        "--entrypoint","python","coinepro-hq/stt:0.1.0","-B","-c",TRANSCRIBE,str(a),str(a+b)]
    p = subprocess.run(command, input=b"".join(parts), capture_output=True, timeout=300, check=True)
    return json.loads(p.stdout.decode().splitlines()[-1])


def confirmed(takes, label, want):
    """No prompt or reference transcript goes to ASR. Keep every rejection and hash all three clips."""
    try:
        stats = read(takes/"pieces.qc.json")[label]
        first = read(takes/"piece_asr.json")[label]
        if not eligible(stats, first) or first.get("want") != want:
            return False
        paths = sorted((takes/"chained").glob("L[0-9][0-9][0-9].wav"))
        i = paths.index(takes/"chained"/(label+".wav"))
        if i == 0 or i == len(paths)-1:
            return False
        clips = paths[i-1:i+2]
        signature = {path.name:sha(path) for path in clips}
        receipt = takes/("second-asr-"+label+".json")
        result = read(receipt,{})
        if result.get("sha256") != signature or result.get("model") != "large-v3":
            if not room():
                return False
            result = dict(listen(clips), sha256=signature, model="large-v3", at=now().isoformat())
            if signature != {path.name:sha(path) for path in clips}:
                return False
            write(receipt,result)
        return agrees(want,result)
    except (OSError, ValueError, TypeError, KeyError, IndexError, subprocess.SubprocessError) as e:
        print("Secondary ASR unavailable",label,type(e).__name__,flush=True)
        return False

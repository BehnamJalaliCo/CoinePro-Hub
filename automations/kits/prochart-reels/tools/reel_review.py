"""Small-screen review of the actual edit. Run from a new reel workspace after the sync check."""
import argparse
import hashlib
import json
import math
import subprocess
import tempfile
from pathlib import Path


def digest(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else legacy_digest(f)


def legacy_digest(f):
    h = hashlib.sha256()
    for chunk in iter(lambda: f.read(1024 * 1024), b""):
        h.update(chunk)
    return h.hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def read(path):
    return Path(path).read_text(encoding="utf-8")


def rows(profile, plan, reveals, timing, sync):
    require(plan["profile"] == profile, "wrong kit selected")
    require(timing["ok"] is True and sync["ok"] is True and sync["status"] == "pass",
            "resolve timing and audio failures first")
    require(abs(sync["video_s"] - timing["end"]) <= .11, "timeline length differs from the encode")
    words = plan["words"]
    end = float(timing["end"])
    facts = []
    for name, cue in reveals.items():
        if cue.get("kind", "fact") != "fact":
            continue
        wi = cue["wi"]
        require(type(wi) is int and 0 <= wi < len(words) and words[wi]["ok"], "unverified word")
        word = words[wi]
        t = float(cue.get("at", word["s"]))
        require(math.isfinite(t) and abs(t - word["s"]) <= .18 and 0 <= t <= end - 1.39, "invalid cue")
        facts.append(dict(cue=name, word=word["w"], wi=wi, t=t))
    require(len({x["wi"] for x in facts}) >= 2, "map both the evidence and its consequence to distinct spoken words")
    facts.sort(key=lambda x: x["t"])
    return [dict(cue="@open", t=0), *facts, dict(cue="@close", t=max(0, end - 1))]


def extract(video, folder, facts):
    # Decode once with a single decoder thread. Keep only the selected frames.
    for row in facts:
        t = row["t"]
        row["frames"] = [round(30 * max(0, t + d)) for d in (-.22, 0, .50)]
    indexes = sorted({n for row in facts for n in row["frames"]})
    select = "+".join("eq(n,%d)" % n for n in indexes)
    common = ["ffmpeg", "-nostdin", "-v", "error", "-filter_threads", "1", "-threads", "1"]
    with tempfile.TemporaryDirectory(dir=folder) as td:
        subprocess.run([*common, "-i", str(video), "-an", "-vf",
                        "fps=30,select='" + select + "',scale=270:480:flags=lanczos,setsar=1",
                        "-fps_mode", "vfr", "-threads", "1", "-q:v", "2", str(Path(td)/"%04d.jpg")],
                       check=True, timeout=360)
        frames = {n: Path(td) / ("%04d.jpg" % i) for i, n in enumerate(indexes, 1)}
        require(len(list(Path(td).glob("*.jpg"))) == len(frames), "missing frames in encode")
        for i, row in enumerate(facts):
            row["sheet"] = "%03d.jpg" % i
            group = b"".join(frames[n].read_bytes() for n in row["frames"])
            subprocess.run([*common, "-f", "image2pipe", "-c:v", "mjpeg", "-i", "-",
                            "-vf", "tile=3x1:padding=3", "-frames:v", "1", "-threads", "1",
                            "-q:v", "2", "-update", "1", str(folder / row["sheet"])],
                           check=True, input=group, timeout=30)


def review(profile):
    video = Path("build/out/video.mp4" if profile == "fx" else "out/video.mp4")
    plan, reveals, timing, sync = (Path(s) for s in ("direction/motion-plan.json", "direction/reveals.json",
                                                   "qc/motion-timing.json", "qc/motion-sync.json"))
    p, r, tm, sm = [json.loads(read(f)) for f in (plan, reveals, timing, sync)]
    require(tm["plan_sha256"] == digest(plan) and tm["reveals_sha256"] == digest(reveals),
            "rerun motion timing on this cut and these cues")
    require(digest(p["voice"]) == p["voice_sha256"] and digest(p["source"]) == p["words_sha256"],
            "voice or alignment changed")
    require(sync.stat().st_mtime_ns >= video.stat().st_mtime_ns, "run motion_sync on this exact encode")
    facts = rows(profile, p, r, tm, sm)
    fingerprint = digest(video)
    root = Path("qc/phone-review")
    root.mkdir(exist_ok=True, parents=True)
    folder = Path(tempfile.mkdtemp(prefix=fingerprint[:10]+"-", dir=root))
    extract(video, folder, facts)
    require(fingerprint == digest(video), "render changed during review")
    info = dict(video_sha256=fingerprint, plan_sha256=digest(plan), reveals_sha256=digest(reveals),
                fps_grid=30, samples=facts, verdict="needs_visual_review")
    (folder / "index.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{folder} · {len(facts)} sheets. Review before, on and after each word. No automatic visual pass.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=["bitmart", "fx", "dotcoin"])
    try:
        review(parser.parse_args().profile)
    except (OSError, KeyError, TypeError, IndexError, ValueError, subprocess.SubprocessError) as err:
        raise SystemExit(f"Review incomplete: {err}")

#!/usr/bin/env python3
"""Finish the existing DontCallZero EP01 pipeline after every picture passes review."""

import argparse
import fcntl
import hashlib
import json
from pathlib import Path
import subprocess
import sys


EPISODE = Path("/home/Hub/dontcallzero/episodes/ep01-long")
KIT_TOOLS = Path(__file__).resolve().parent
REQUIRED_DELIVERABLES = ("QC.md", "thumbnail.jpg", "youtube_long.json", "youtube_long_description.txt")


def load_json(path):
    with path.open() as handle:
        return json.load(handle)


def has_content(path):
    return path.is_file() and path.stat().st_size > 0


def check_inputs(episode):
    beats_file = episode / "beats.json"
    state_file = episode / "state.json"
    if not all(has_content(path) for path in (beats_file, state_file)):
        return None, "Waiting for the storyboard and picture review ledger"
    beats = load_json(beats_file)["beats"]
    reviewed = load_json(state_file)["beats"]
    ids = {int(beat["g"]) for beat in beats}
    if ids != set(range(1, 266)) or len(beats) != len(ids):
        raise ValueError("EP01 must have one storyboard record for each of its 265 shots")

    pictures = [episode / "pics" / f"L{number:03d}.png" for number in sorted(ids)]
    pending = [
        path.stem for number, path in zip(sorted(ids), pictures)
        if reviewed.get(str(number), {}).get("qc") != "PASS" or not has_content(path)
    ]
    if pending:
        return None, f"Waiting for {len(pending)} reviewed pictures: " + ", ".join(pending)

    edit = episode / "edit"
    inputs = [beats_file, edit / "timeline.json", edit / "mix" / "master.wav",
              edit / "mix" / "stem_dx.wav"]
    if not all(has_content(path) for path in inputs):
        return None, "Waiting for the existing timeline and mastered audio"

    stamp = hashlib.sha256()
    for path in [*inputs, *pictures, *sorted(KIT_TOOLS.glob("*.py")), KIT_TOOLS / "make_long.sh"]:
        status = path.stat()
        stamp.update(f"{path.name}:{status.st_size}:{status.st_mtime_ns}\n".encode())
    return stamp.hexdigest(), None


def result_identity(path):
    if not has_content(path):
        return None
    status = path.stat()
    return {"size": status.st_size, "mtime_ns": status.st_mtime_ns}


def video_complete(video, timeline_path):
    if not has_content(video):
        return False
    raw = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height",
         "-of", "json", str(video)],
        capture_output=True, check=False,
    )
    if raw.returncode:
        return False
    probe = json.loads(raw.stdout)
    streams = probe.get("streams", [])
    duration = float(probe.get("format", {}).get("duration", 0))
    expected = load_json(timeline_path)["t_end"]
    return (abs(expected - duration) < 0.1
            and any(s["codec_type"] == "audio" for s in streams)
            and any(s["codec_type"] == "video" and (s.get("width"), s.get("height")) == (1920, 1080)
                    for s in streams))


def verify_delivery(final):
    names = [*REQUIRED_DELIVERABLES, "qc_ep01-long.json", "qc_ep01-long_asr.json"]
    if not all(has_content(final / name) for name in names):
        raise ValueError("One or more QC, thumbnail or YouTube metadata files are missing")
    qc = load_json(final / "qc_ep01-long.json")
    mix_qc = load_json(final / "qc_ep01-long_asr.json")
    if not qc["frames"] or qc["frames_bad"] or any(
        frame["match"] == "PLACEHOLDER" for frame in qc["frames"]
    ):
        raise ValueError("The rendered picture check found a mismatch or a placeholder")
    if qc["pause_counts"]["UNMARKED"]:
        raise ValueError("The dialogue check found an unmarked pause")
    if not -14.5 <= qc["loudness"]["I"] <= -13.5 or qc["loudness"]["TP"] > -1:
        raise ValueError("The rendered audio is outside the episode loudness targets")
    if mix_qc["bursts_at_line_ends"]:
        raise ValueError("The audio QC found noise at dialogue boundaries")


def save(path, values):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(values, indent=2) + "\n")
    temporary.replace(path)


def build(episode, check):
    # EP01 is a released master. A later change in the shared renderer
    # must never trigger a new cut of an already published episode.
    published = episode / "final" / "long-published.json"
    if published.exists():
        if load_json(published).get("public") is not True:
            raise ValueError("EP01 publication receipt needs review. Automatic rebuild blocked")
        if not has_content(episode / "final" / "ep01-long.mp4"):
            raise ValueError("Published EP01 missing locally. Recover the archived master")
        print("EP01 is public. Preserving the released cut")
        return
    input_id, waiting = check_inputs(episode)
    if waiting:
        print(waiting)
        return
    final = episode / "final"
    final.mkdir(exist_ok=True)
    video = final / "ep01-long.mp4"
    receipt = final / ".build-receipt.json"
    attempt = final / ".build-attempt.json"
    existing = load_json(receipt) if has_content(receipt) else {}
    if (existing.get("inputs") == input_id and existing.get("video") == result_identity(video)
            and all(has_content(final / name) for name in REQUIRED_DELIVERABLES)):
        print("EP01 final has already passed production QC")
        return
    if check:
        print("Ready to run the EP01 production build")
        return

    previous = load_json(attempt) if has_content(attempt) else {}
    from_step = "render"
    if (previous.get("inputs") == input_id and result_identity(video) != previous.get("original_video")
            and video_complete(video, episode / "edit" / "timeline.json")):
        from_step = "qc"
    else:
        save(attempt, {"inputs": input_id, "original_video": result_identity(video)})

    subprocess.run(["bash", "-c", 'FROM="$1" exec "$2" final', "dontcallzero-build",
                    from_step, str(KIT_TOOLS / "make_long.sh")], check=True)
    if not video_complete(video, episode / "edit" / "timeline.json"):
        raise ValueError("The final MP4 lacks the expected video, audio or runtime")
    verify_delivery(final)
    save(receipt, {"inputs": input_id, "video": result_identity(video)})
    print("EP01 final passed production QC")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report readiness without building")
    args = parser.parse_args()
    try:
        if args.check:
            build(EPISODE, check=True)
            return
        with (EPISODE / ".finish.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                print("The EP01 production build is already active")
                return
            build(EPISODE, check=False)
    except (OSError, KeyError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f"EP01 build failed: {error}")


if __name__ == "__main__":
    main()

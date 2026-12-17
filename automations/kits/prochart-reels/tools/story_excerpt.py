#!/usr/bin/env python3
"""Cut a companion Story from the start of the final reel. Read word_times.py's
final-voice map, which uses the same zero as both Pro-Chart and Zaribsad mixes.

python3 -I story_excerpt.py direction/word_times.json out/video.mp4 out/story.mp4
"""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

LIMIT = 59.8
MAX_BYTES = 100_000_000
STOP = re.compile(r'[.!?؟…۔][»”’"\')\]\s\u200e\u200f]*$')


def seconds(value):
    t = float(value)
    if not math.isfinite(t) or t < 0:
        raise ValueError("invalid or negative timestamp in the voice map or media")
    return t


def plan(data, duration, fps):
    """Return the cut and fade start in seconds. A fade must fit wholly in a gap."""
    words = []
    for line in data["lines"]:
        items = line["words"]
        for i, word in enumerate(items):
            s, e = seconds(word["s"]), seconds(word["e"])
            if e <= s or (words and s < words[-1][0]):
                raise ValueError("word spans are empty or out of order, regenerate final word times")
            last = i == len(items) - 1
            text = (line.get("text") or word["w"]) if last else word["w"]
            words.append((s, e, last, bool(STOP.search(text))))
    if not words:
        raise ValueError("no aligned words in the final voice map")
    if max(w[1] for w in words) > duration + 0.02:
        raise ValueError("voice ends beyond the reel, check the final mix and word times")
    if duration <= LIMIT:
        return duration, None  # preserve an already complete reel, including its own tail

    pauses = [(seconds(a), seconds(b)) for a, b in data.get("pauses", [])]
    if any(a >= b for a, b in pauses):
        raise ValueError("invalid pause in the final voice map")
    candidates = []
    through = 0.0
    for i, (_, end, line_end, sentence) in enumerate(words):
        through = max(through, end)  # alignment can give neighbouring words overlapping ends
        if through >= LIMIT:
            break
        nxt = words[i + 1][0] if i + 1 < len(words) else duration
        if nxt <= through:
            continue
        # The kit measures quiet in the isolated narration, before music is added.
        # Older maps without measurements need an explicit sentence gap.
        gaps = pauses
        if not pauses and sentence and nxt - through >= 0.20:
            gaps = [(through, nxt)]
        for a, b in gaps:
            left = round(max(through, a) + 0.040, 6)
            right = min(LIMIT, nxt - 0.030, b - 0.020, through + 0.55)
            cut = math.floor(right * fps + 1e-8) / fps
            if cut - left < 0.025:
                continue
            fade = max(left, cut - 0.50)
            # Prefer a complete thought over the next few words, staying close to the limit.
            score = cut + (2.5 if sentence else 0.8 if line_end else 0) + min(0.30, cut - fade)
            candidates.append((score, cut, fade))
    if not candidates:
        raise ValueError("no clean pause or separated sentence before 59.8 s, check the narration and timings")
    _, cut, fade = max(candidates)
    return cut, fade


def probe(path):
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration:stream=codec_type,codec_name,duration,width,height,avg_frame_rate,pix_fmt,sample_rate",
        "-of", "json", str(path)])
    doc = json.loads(raw)
    streams = doc.get("streams", [])
    video = next((s for s in streams if s["codec_type"] == "video"), None)
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    if not video or not audio:
        raise ValueError("the reel and the Story both require video and audio")
    return seconds(doc["format"]["duration"]), video, audio


def render(timings, source, output):
    if output.resolve() in (source.resolve(), timings.resolve()):
        raise ValueError("use a separate output file for the Story")
    length, video, audio = probe(source)
    fps = float(Fraction(video["avg_frame_rate"]))
    if fps <= 0:
        raise ValueError("missing reel frame rate")
    data = json.loads(timings.read_text(encoding="utf-8-sig"))
    cut, fade = plan(data, length, fps)
    if min(seconds(t.get("duration", length)) for t in (video, audio)) < cut - 1 / fps:
        raise ValueError("the source audio or video ends before the planned Story cut")

    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(source),
           "-map", "0:v:0", "-map", "0:a:0", "-t", f"{cut:.6f}"]
    if fade is not None:
        cmd += ["-af", f"afade=t=out:st={fade:.6f}:d={cut - fade:.6f}"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "14", "-profile:v", "high",
            "-pix_fmt", "yuv420p", "-maxrate", "12M", "-bufsize", "12M", "-x264-params", "aq-mode=3",
            "-threads:v", "2", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
            "-color_range", "tv", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart", "-f", "mp4"]
    # No partial MP4 in out/. Replace the delivery name only after the checks pass.
    with tempfile.NamedTemporaryFile(dir=output.parent, suffix=".part", delete=False) as handle:
        temp = Path(handle.name)
    try:
        subprocess.run(cmd + [str(temp)], check=True)
        got, v, a = probe(temp)
        if got > LIMIT or abs(got - cut) > 1 / fps or temp.stat().st_size >= MAX_BYTES:
            raise ValueError("Story failed the duration or 100 MB size check")
        if (v["codec_name"] != "h264" or v["pix_fmt"] != "yuv420p" or a["codec_name"] != "aac"
                or a["sample_rate"] != "48000" or any(v[k] != video[k] for k in ("width", "height"))
                or min(seconds(t["duration"]) for t in (v, a)) < cut - 1 / fps):
            raise ValueError("Story failed its video or audio stream check")
        temp.replace(output)
    finally:
        temp.unlink(missing_ok=True)
    print(json.dumps({"duration": got, "cut": round(cut, 6), "fade_start": None if fade is None else round(fade, 6)}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("timings", "source", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        render(args.timings, args.source, args.output)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ArithmeticError, subprocess.CalledProcessError) as err:
        print(f"Story was not written. Do not deliver a stale Story. {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

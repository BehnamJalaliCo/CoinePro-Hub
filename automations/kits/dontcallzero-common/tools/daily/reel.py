"""Cut the Instagram/YouTube master from the same approved long MP4."""

import json
from pathlib import Path
import subprocess
import tempfile

FPS = 30
FRAMES = 90 * FPS
CTA_FRAMES = 4 * FPS


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *map(str, args)], check=True)


def media(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration:stream=codec_type,codec_name,width,height,nb_frames,r_frame_rate,duration",
         "-of", "json", str(path)], capture_output=True, check=True,
    )
    return json.loads(result.stdout)


def verify(path, size, frames):
    info = media(path)
    video = next((s for s in info["streams"] if s["codec_type"] == "video"), {})
    audio = next((s for s in info["streams"] if s["codec_type"] == "audio"), {})
    seconds = frames / FPS
    if (video.get("codec_name") != "h264" or (video.get("width"), video.get("height")) != size
            or video.get("r_frame_rate") != "30/1" or int(video.get("nb_frames", "0")) != frames
            or audio.get("codec_name") != "aac" or abs(float(audio.get("duration", 0)) - seconds) > 0.05
            or abs(float(info["format"]["duration"]) - seconds) > 0.05):
        raise ValueError(f"{path.name} has unexpected dimensions, codecs, frame count or duration")
    ffmpeg("-xerror", "-threads", "2", "-i", path, "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-")


def intervals(clips, boundaries):
    if not isinstance(clips, list) or len(clips) != 30:
        raise ValueError("Select 30 different shots from the final episode")
    used = []
    for clip in clips:
        start, end = clip["in_frame"], clip["out_frame"]
        if type(start) is not int or type(end) is not int or boundaries.get(start, -1) < end:
            raise ValueError("An excerpt must begin at a long-cut shot boundary and stay within the shot")
        if end - start != 3 * FPS or any(start < right and end > left for left, right in used):
            raise ValueError("Each excerpt must have exactly three seconds of unique footage")
        used.append((start, end))
    if clips[0]["purpose"] != "hook" or clips[-1]["purpose"] != "cliffhanger":
        raise ValueError("The opening and ending need an editorial hook and cliffhanger")
    if not all(c["purpose"] == "build" for c in clips[1:-1]):
        raise ValueError("Label the middle excerpts as story buildup")
    # Adjacent selected shots already have proper dialogue cuts in the long mix.
    runs = []
    for left, right in used:
        if runs and runs[-1][1] == left:
            runs[-1] = (runs[-1][0], right)
        else:
            runs.append((left, right))
    return runs


def portrait_options(episode,edit,timeline,clips):
    """Use only the reviewer-certified focus, never guess a central crop."""
    lookup={round(b["t0"]*FPS):b for b in timeline["beats"]}
    subtitles={s["id"]:s for s in timeline["subs"]}
    options={}
    index=json.loads((edit/"overlays"/"index.json").read_text())
    for clip in clips[:-2]:  # Leave the CTA clear.
        start=clip["in_frame"]
        b=lookup[start]
        label=b["pic"]
        review=json.loads((episode/"production"/"images"/(label+".json")).read_text())
        mid=review.get("portrait_x")
        if type(mid) is not int or not 130<=mid<=700 or not review.get("direction"):
            continue
        if any(o["id"]!="watermark" and o["t0"]<b["t1"] and o["t1"]>b["t0"] for o in timeline["overlays"]):
            continue
        if max(b["dp"]["z"])>1.01:
            continue
        # 4:5 subject window protects more width than a full-bleed crop, excluding burned subtitles.
        x=max(0,min(908,round((mid*1.92-346)/2)*2))
        info={"x":x,"shot":label}
        if label in subtitles:
            sub=subtitles[label]
            if index["sub_"+label]["y"]<864:
                continue
            info["sub"]=[round(sub["t0"]-b["t0"],5),round(sub["t1"]-b["t0"],5)]
        options[start]=info
    return options


def cut(source, target, clips, boundaries, font, portraits=None, edit=None):
    selected = intervals(clips, boundaries)
    portraits=portraits or {}
    if portraits:
        selected=[(c["in_frame"],c["out_frame"]) for c in clips]
    source = source.resolve()
    target = target.resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".reel-", dir=target.parent) as folder:
        scratch = Path(folder)
        title = scratch / "series.txt"
        title.write_text("DON'T CALL ZERO", encoding="utf-8")
        # Preserve the 16:9 composition and burned-in subtitles in the foreground.
        # The background is the same frame, defocused, with fixed title and handle in safe areas.
        background = ("scale=600:1068:force_original_aspect_ratio=increase,crop=600:1068,"
                      "boxblur=18:3,scale=1080:1920,eq=brightness=-0.19:saturation=0.70")
        header = f"fontfile='{font}':fontcolor=white:x=(w-text_w)/2:expansion=none"
        layout = (f"[0:v]fps=30,split=2[wide][fill];[fill]{background}[bg];"
                  "[wide]scale=1080:608:flags=lanczos[fg];[bg][fg]overlay=0:590,"
                  f"drawtext={header}:fontsize=48:y=388:textfile='{title}',"
                  f"drawtext={header}:fontsize=36:y=1500:text=@dontcallzero,setsar=1[v]")
        pieces = []
        for i, (start, end) in enumerate(selected):
            part = scratch / f"part-{i}.mp4"
            # Read precisely to the frame, and dip ends by 70 ms to prevent audible edit clicks.
            length = (end - start) / FPS
            fade = f"afade=t=in:st=0:d=0.07,afade=t=out:st={length - 0.07:.6f}:d=0.07"
            extra=[]
            framing=layout
            if start in portraits:
                option=portraits[start]
                face=f"crop=692:864:{option['x']}:0,scale=1080:1348:flags=lanczos,setsar=1"
                framing=(f"[0:v]fps=30,split=2[wide][fill];[fill]{background}[bg];"
                         f"[wide]{face}[fg];[bg][fg]overlay=0:235,"
                         f"drawtext={header}:fontsize=48:y=120:textfile='{title}',"
                         f"drawtext={header}:fontsize=36:y=1610:text=@dontcallzero,setsar=1")
                if "sub" in option:
                    t0,t1=option["sub"]
                    extra=["-i",edit/"overlays"/("sub_"+option["shot"]+".png")]
                    framing+=("[composed];[1:v]scale=1080:-2:flags=lanczos,format=rgba[sub];"
                              f"[composed][sub]overlay=x=0:y=1390:enable='between(t,{t0},{t1})'")
                framing+="[v]"
            ffmpeg("-ss", f"{start / FPS:.6f}", "-threads", "2", "-i", source, *extra,
                   "-filter_complex_threads", "2", "-filter_complex", framing, "-map", "[v]", "-map", "0:a:0",
                   "-af", fade, "-t", f"{length:.6f}", "-c:v", "libx264", "-threads", "3", "-preset", "fast",
                   "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", part)
            pieces.append(part)

        # Concatenate decoded segments on the 30fps grid. AAC packet padding cannot shift later cuts.
        args = [arg for path in pieces for arg in ("-threads", "1", "-i", path)]
        durations = [end - start for start, end in selected]
        trims = "".join(
            f"[{i}:v:0]trim=end_frame={frames},setpts=PTS-STARTPTS[v{i}];"
            f"[{i}:a:0]atrim=end_sample={frames * 1600},asetpts=PTS-STARTPTS[a{i}];"
            for i, frames in enumerate(durations)
        )
        channels = "".join(f"[v{i}][a{i}]" for i in range(len(pieces)))
        combined = scratch / "verified.mp4"
        cta = (f"drawtext={header}:fontsize=58:y=1290:text=WATCH THE FULL EPISODE:"
               f"enable='gte(t,{(FRAMES - CTA_FRAMES) / FPS})',"
               f"drawtext={header}:fontsize=43:y=1368:text=ON YOUTUBE:"
               f"enable='gte(t,{(FRAMES - CTA_FRAMES) / FPS})'")
        ffmpeg(*args, "-filter_complex_threads", "2", "-filter_complex",
               f"{trims}{channels}concat=n={len(pieces)}:v=1:a=1[cut][sound];[cut]{cta}[v];"
               "[sound]loudnorm=I=-14:TP=-1.2:LRA=11[a]",
               "-map", "[v]", "-map", "[a]", "-r", "30", "-t", "90",
               "-c:v", "libx264", "-threads", "3", "-preset", "fast", "-crf", "18",
               "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
               "-ar", "48000", "-movflags", "+faststart", combined)
        verify(combined, (1080, 1920), FRAMES)
        combined.replace(target)

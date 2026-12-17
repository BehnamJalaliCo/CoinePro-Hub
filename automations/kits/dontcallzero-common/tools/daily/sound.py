"""Generate and validate the actors' dialogue. Reuse the series cast, engine, aligner and mastering chains."""
import json
import os
from pathlib import Path
import subprocess
import sys
import wave

from daily import KIT, CID, EN, FA, Waiting, now, read, write, sha, loudness
from production import ACTING, VOICES, SCENES, SHOTS, codex, scene_file, require

TOOLS = KIT / "tools"
LONG = TOOLS / "long"
ENGINE = "gemini-3.8-flash-tts"
UID = f"{os.getuid()}:{os.getgid()}"
SPEAK = """import os,sys,json
payload=json.loads(sys.stdin.readline())
os.environ["MODEL"]="gemini-3.8-flash-tts"
os.environ["ITEMS"]=json.dumps(payload)
os.environ["PACE"]="8"
exec(compile(sys.stdin.read(),"speak_long.py","exec"))
"""


def voice_items(scene):
    turns = scene["lines"]
    middle = len(turns) // 2
    chunks = [turns] if len(turns) <= 9 else [turns[:middle], turns[middle:]]
    if any(len({s["who"] for s in group}) != 2 for group in chunks):
        chunks = [turns]
    items = []
    for order, group in enumerate(chunks):
        speakers = {line["who"].title(): VOICES[line["who"]] for line in group}
        require(len(speakers) == 2, "each conversational recording requires exactly two speakers")
        items.append({
            "name": f"SC{scene['number']:02d}T{order}",
            "scene": scene["number"],
            "speakers": speakers,
            "who": [line["who"] for line in group],
            "beats": [(scene["number"] - 1) * SHOTS + line["beat"] for line in group],
            "lines": [line["fa"] for line in group],
            "turns": [[line["who"].title(), line["fa"], ACTING.get(line["who"], "Persian dub.") + " " + line["style"]]
                      for line in group],
        })
    return items


def isolated_lines(scene, remaining, version):
    """Request only failed lines, in the same voices, using the existing single-actor format."""
    jobs = []
    for line in scene["lines"]:
        beat = (scene["number"]-1)*SHOTS + line["beat"]
        if f"L{beat:03d}" not in remaining:
            continue
        actor = line["who"]
        style = ACTING.get(actor, "Natural Persian voice.") + " " + line["style"][:70]
        pace = "Measured diction" if version%2 else "Slightly slower, with clean consonants"
        script = ("# AUDIO PROFILE\n"+actor.title()+", a voice in an original Persian drama.\n"
                  "## THE SCENE\nA conversation.\n### DIRECTOR'S NOTES\n"+style+
                  " "+pace+". Say only the transcript. No music, effects or spoken notes.\n"
                  "#### TRANSCRIPT\n"+line["fa"])
        jobs.append({"name":f"ADR{beat:03d}","voice":VOICES[actor],"who":[actor],"beats":[beat],
                     "lines":[line["fa"]],"text":script,"scene":scene["number"]})
    return jobs


def record(takes, items):
    for item in items:
        path = takes / f"run-{item['name']}.out"
        if path.exists():
            continue
        data = json.dumps([item]) + "\n" + (LONG / "speak_long.py").read_text()
        result = subprocess.run(["docker", "exec", "-i", "coinepro-hq-worker-1", "python", "-c", SPEAK],
                                input=data, text=True, capture_output=True, timeout=600)
        lines = result.stdout.splitlines()
        audio = [line for line in lines if line.startswith(f"B64 {item['name']} ")]
        codes = [line.split()[2] for line in lines if line.startswith("META ") and len(line.split()) >= 3]
        if result.returncode or len(audio) != 1 or not codes or codes[-1] != "ok":
            if codes:
                reason = codes[-1]
            else:
                reason = next((name for name in ("ConnectTimeout", "ReadTimeout", "ProtocolError", "ConnectError",
                              "JSONDecodeError", "KeyError", "ValueError", "RuntimeError", "RateLimitError")
                              if name in result.stderr), "no response")
            raise Waiting(f"Gemini voice {item['name']} unavailable: {reason}")
        temporary = path.with_suffix(".part")
        temporary.write_text(audio[0] + "\n")
        temporary.replace(path)
        cast=item.get("speakers") or {item["who"][0].title():item["voice"]}
        write(takes / f"{item['name']}.json", {"model":ENGINE, "speakers":cast, "at":now().isoformat(),
                                               "sha256":sha(path)})
        print("Gemini recorded", item["name"], flush=True)


def check_take(takes, items):
    script = {f"L{beat:03d}": line for item in items for beat,line in zip(item["beats"],item["lines"])}
    qc = read(takes / "pieces.qc.json")
    heard = read(takes / "piece_asr.json")
    failures = []
    unsure = {}
    for label, line in script.items():
        stats = qc.get(label, {})
        asr = heard.get(label, {})
        voice = takes / "chained" / f"{label}.wav"
        if (not stats or stats.get("bursts") or stats.get("edge", 1) > 0.02 or not voice.exists()
                or not asr.get("heard") or not 0.45 <= stats.get("len", 0) <= 8.5):
            failures.append(label)
        elif asr["sim"] < 0.77:
            unsure[label] = {"written": line, "heard": asr["heard"]}
    if unsure:
        assessment = codex(takes, "You are a Persian dubbing editor. Cross-check these Whisper-small outputs "
                           "against the original lines. Distinguish phonetic spelling variation from wrong, dropped, "
                           "repeated or extra words or spoken direction notes. Return only a JSON object with "
                           "an array named reject of IDs whose spoken audio needs another take. Data: "
                           + json.dumps(unsure, ensure_ascii=False))
        require(isinstance(assessment.get("reject"), list) and set(assessment["reject"]) <= unsure.keys(), "ASR review")
        write(takes / "dialogue-review.json", assessment)
        failures.extend(assessment["reject"])
    return failures


def scene_audio(ep, scene):
    index = scene["number"]
    root = ep / "edit" / "takes" / f"S{index:02d}"
    receipt = root / "approved.json"
    fingerprint = sha(scene_file(ep, index))
    if receipt.exists():
        approved = read(receipt)
        require(approved["script"] == fingerprint, f"scene {index} changed after recording")
        if "files" in approved:
            return {k:root/v for k,v in approved["files"].items()}
        old = root / approved["folder"]
        return {k:old/"chained"/f"{k}.wav" for k in read(old / "pieces.qc.json")}
    items = voice_items(scene)
    remaining = {f"L{beat:03d}" for item in items for beat in item["beats"]}
    selected = {}
    for n in range(1,8):
        takes = root / f"take-{n}"
        # Retain clean performances. Repeat only the exchanges with failed lines.
        exchanges = [item for item in items if any(f"L{beat:03d}" in remaining for beat in item["beats"])]
        if (takes / "items.json").exists():
            exchanges = read(takes / "items.json")["items"]
        else:
            if n >= 3:
                exchanges=isolated_lines(scene,remaining,n)
            write(takes / "items.json", {"items":exchanges})
        record(takes, exchanges)
        if not (takes / "chain-ok.json").exists():
            with (takes / "production.log").open("w") as log:
                result = subprocess.run(["bash",str(LONG / "run_voices.sh"),str(takes)],
                                        stdout=log, stderr=subprocess.STDOUT, timeout=1800,
                                        env={**os.environ,"CPUS":"2","THREADS":"2"})
            require(result.returncode == 0, f"scene {index} alignment failed, see its production.log")
            require("chain level gate: OK" in (takes / "production.log").read_text(), f"scene {index} loudness check")
            write(takes / "chain-ok.json", {"at":now().isoformat()})
        answer = takes / "audition.json"
        if not answer.exists():
            write(answer,{"failed_lines":check_take(takes, exchanges),"at":now().isoformat()})
        bad = read(answer)["failed_lines"]
        for label in sorted(remaining - set(bad)):
            path = takes/"chained"/(label+".wav")
            if path.exists():
                selected[label]=str(path.relative_to(root))
                remaining.remove(label)
        if n >= 2 and remaining and not (root/f"take-{n+1}"/"audition.json").exists():
            # Only retry recognition for dialogue that failed twice. Keep both auditions.
            from second_asr import confirmed
            original = {f"L{beat:03d}":line for item in items
                        for beat,line in zip(item["beats"],item["lines"],strict=True)}
            first = root/"take-1"
            earlier = set(read(first/"audition.json")["failed_lines"])
            for label in sorted(remaining & earlier):
                if confirmed(first, label, original[label]):
                    selected[label]=str((first/"chained"/(label+".wav")).relative_to(root))
                    remaining.remove(label)
                    print("Verified original line using independent ASR",index,label,flush=True)
        if remaining:
            print("Dialogue retake", index, sorted(remaining), flush=True)
            continue
        write(receipt, {"model":ENGINE, "script":fingerprint, "at":now().isoformat(), "files":selected})
        return {k:root/v for k,v in selected.items()}
    raise Waiting(f"Scene {index} needs a revised performance for {sorted(remaining)} after seven takes")


def api_tool(ep, tool, *args):
    command = ["docker", "run", "--rm", "--network", "none", "--user", UID, "--cpus", "2", "--memory", "3g",
               "--env", "OPENBLAS_NUM_THREADS=1", "-v", f"{KIT}:/k:ro", "-v", f"{ep}:/episode",
               "-v", f"{KIT.parents[2]}/design/fonts/pro/fanum:/hub/design/fonts/pro/fanum:ro",
               "--entrypoint", "python", "coinepro-hq/api:0.1.0", "/k/tools/daily/" + tool, *args]
    subprocess.run(command, timeout=1800, check=True)


def duration(voice):
    with wave.open(str(voice)) as w:
        return w.getnframes() / w.getframerate()


def trailer_notes(ep,play,recordings):
    dest=ep/"edit"/"trailer.json"
    if dest.exists():
        return
    available={}
    for scene in play["scenes"]:
        number=scene["number"]
        lines={line["beat"]:line["fa"] for line in scene["lines"]}
        for beat,shot in enumerate(scene["shots"],1):
            name=f"L{(number-1)*SHOTS+beat:03d}"
            if (beat <= (13 if number==15 else 18)
                    and recordings.get(name,{}).get("length",0)<=2.79):
                available[name]=[shot["still"],lines.get(beat,"")]
    prompt=("You are the trailer editor for an original Persian animated series. Use only these eligible "
            "3-second shots, each identified by L###. Pick exactly 30 different shots in playback order "
            "for a 90-second vertical teaser. Open immediately on an arresting visual hook. Use Persian "
            "dialogue in short intelligible exchanges intercut with reaction shots, increase suspense, "
            "and end just BEFORE a revelation. No spoilers, no clips whose meaning relies on unseen shots. "
            "The final four seconds have the YouTube call to action. Return one JSON object with shot_ids "
            "(ordered list of 30 strings) and edit_notes (short explanation). Do not use tools. Shots: "
            +json.dumps(available,ensure_ascii=False))
    for _ in range(2):
        response=codex(ep/"edit",prompt)
        ids=response.get("shot_ids")
        if (isinstance(ids,list) and len(ids)==30 and all(isinstance(s,str) for s in ids)
                and len(set(ids))==30 and set(ids)<=available.keys()):
            write(dest,response)
            return
        prompt+="\nReview the response before submitting: 30 unique eligible IDs are required."
    raise Waiting("Trailer editor must select 30 uncut three-second shots")


def produce(ep):
    edit = ep / "edit"
    if (ep / "production" / "episode.json").exists():
        return
    recordings = {}
    holds = []
    for index in range(1,SCENES + 1):
        scene = read(scene_file(ep, index), {})
        if not scene:
            if holds:
                raise Waiting(" | ".join(holds))
            raise Waiting(f"Dialogue ready through scene {index-1}, waiting for the writer")
        try:
            takes = scene_audio(ep, scene)
        except Waiting as exc:
            if "after seven takes" not in str(exc):
                raise
            holds.append(str(exc))
            continue
        for label,voice in takes.items():
            recordings[label] = {"file":str(voice.relative_to(edit)), "length":duration(voice)}
        print("Approved voices for scene",index,flush=True)
    if holds:
        raise Waiting(" | ".join(holds))
    screenplay = read(ep / "production" / "screenplay.json", {})
    require(screenplay, "waiting for all screenplay scenes")
    write(edit / "recordings.json", recordings)
    trailer_notes(ep,screenplay,recordings)
    api_tool(ep, "edit.py")
    subprocess.run(["bash", str(TOOLS / "reel" / "master.sh"), str(edit / "mix" / "premix.wav"),
                    str(edit / "mix" / "master")], check=True, timeout=900)
    loudness(edit / "mix" / "master.wav")
    spec = screenplay["outline"]
    timeline = read(edit / "timeline.json")
    require(abs(duration(edit / "mix" / "master.wav") - timeline["t_end"]) < .04, "master duration")
    title = f"{spec['title_en']} | Don't Call Zero · Episode {spec['episode']}"
    lines = [(spec["hook_en"],"\u200e"),(spec["hook_fa"],"\u200f"),(spec["vote_en"],"\u200e"),
             (spec["vote_fa"],"\u200f"),(EN,"\u200e"),(FA,"\u200f"),("#dontcallzero #animatedseries","\u200e")]
    description = "\n\n".join(f"{mark}{text}{mark}" for text,mark in lines)
    require(len(title) <= 100 and len(description) < 5000 and not set("<>") & set(title + description), "metadata")
    write(ep / "final" / "youtube_long.json", {"title":title,"description":description,
          "tags":["Don't Call Zero","Persian animation","crime drama",f"Episode {spec['episode']}"],
          "channel_id":CID,"made_for_kids":False,"ai_use":True})
    manifest={"shots":screenplay["shots"],
          "reel":{"hook_en":spec["hook_en"], "hook_fa":spec["hook_fa"], "clips":timeline["clips"]},
          "script_sha256":sha(ep/"production"/"screenplay.json"), "voice_engine":ENGINE,
          "master_sha256":sha(edit/"mix"/"master.wav"),"timeline_sha256":sha(edit/"timeline.json"),
          "recordings_sha256":sha(edit/"recordings.json")}
    from supervision import check_edit
    report=check_edit(ep,timeline,manifest)
    write(ep/"production"/"director"/"edit-preflight.json",report)
    write(ep/"production"/"episode.json",manifest)

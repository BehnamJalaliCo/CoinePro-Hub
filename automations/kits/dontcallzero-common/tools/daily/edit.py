"""Frame-accurate edit using the series' approved lettering, score and recorded cast."""
import json
import math
from pathlib import Path
import sys
import wave

import numpy as np

TOOLS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TOOLS / "long"), str(TOOLS / "reel")]
import overlays_long as graphics
import sfx

EP = Path("/episode")
EDIT = EP / "edit"
FPS = 30
SR = 48000
SPF = SR // FPS
MOVES = {
    "hold": {"z": [1., 1.]},
    "push": {"z": [1.01, 1.075], "e":"inout", "c":[[.5,.5],[.5,.478]]},
    "pull": {"z": [1.075, 1.01], "e":"inout", "c":[[.5,.478],[.5,.5]]},
    "left": {"z": [1.075, 1.075], "e":"inout", "c":[[.527,.5],[.473,.5]]},
    "right":{"z": [1.075, 1.075], "e":"inout", "c":[[.473,.5],[.527,.5]]},
}


def read(path):
    return json.loads(path.read_text())


def put(path, data):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    temporary.replace(path)


def timeline(play, recordings):
    cursor = 0
    beats, voices, subs, clips, effects = [], [], [], [], []
    for scene in play["scenes"]:
        number = scene["number"]
        spoken = {line["beat"]: line for line in scene["lines"]}
        board=read(EP/"production"/"director"/f"S{number:02d}.json")
        if board["episode"]!=play["outline"]["episode"] or len(board["panels"])!=20:
            raise ValueError("Inconsistent scene board")
        candidates = []
        for i, shot in enumerate(scene["shots"], 1):
            ident = len(beats)+1
            label = f"L{ident:03d}"
            line = spoken.get(i)
            start = cursor
            length = recordings[label]["length"] if line else 0
            # Reserve 100 ms before the line plus room for the actor's tail. Never speed up performance.
            cursor += max(90, math.ceil((length + .2) * FPS))
            t0, t1 = start/FPS, cursor/FPS
            panel=board["panels"][i-1]
            if panel["id"]!=label or panel["line"]!=line or panel["still"]!=shot["still"]:
                raise ValueError("Board does not match script: "+label)
            dp=dict(MOVES[panel["move"]])
            effect=panel["fx"]
            # EP03 cold open has a single sound bridge at the end of the
            # water tower cut. The click is 40 ms, shutter is 45+35+55 ms.
            # Respect the photographed ajar hinge and never re-trigger in S02.
            why=panel.get("why","").lower()
            match=(board["episode"]==3 and number==1 and label=="L020"
                   and effect in ("click","shutter") and board["panels"][18]["fx"] is None
                   and "water tower" in panel["still"].lower() and "shutter" in why
                   and any(k in why for k in ("snap","click")))
            if match:
                effects.extend([{"id":label,"name":"click","at":round(t1-.175,5)},
                                {"id":label,"name":"shutter","at":round(t1-.135,5)}])
            elif effect:
                delay={"phone_buzz":0.0, "shutter":t1-t0-.29, "click":.38}.get(effect,.55)
                effects.append({"id":label,"name":effect,"at":round(t0+delay,5)})
                if effect=="phone_buzz" and not panel["visible"]:
                    dp.update(shake=True,z=[1.007,1.007])
            beats.append({"beat":ident,"pic":label,"scene":number,"t0":t0,"t1":t1,
                          "wordless":not line,"dp":dp})
            if line:
                # Leave breaths intact. Let the question come later in its shot when the answer follows.
                delay=.1
                if i+1 in spoken:
                    delay+=min(.65,max(0,t1-t0-length-.35-len(line["en"])/300))
                length_sub=max(1.7,length+.18,len(line["en"].replace(" / "," "))/19)
                delay=min(delay,max(.1,t1-t0-length_sub-.055))
                memory=line["style"].lower().startswith("memory")
                voices.append({"id":label,"beat":ident,"s0":t0+delay,"s1":t0+delay+length,"memory":memory})
                subs.append({"id":label,"text":line["en"],"vo":memory,
                             "t0":t0+delay-.05,"t1":min(t1-.055, t0+delay+length_sub)})
            if cursor-start == 90 and i <= (13 if number==15 else 18):
                candidates.append((i, start, bool(line)))
        # Tease each turn with a complete line and a reaction. Keep the final reveal off the Short.
        if len(candidates) < 2:
            raise ValueError(f"Scene {number} needs two excerpts without cropped words")
        pair = min(((a,b) for a in candidates for b in candidates if a[0]<b[0]), key=lambda p:
                   (0 if number!=1 or p[0][0]==1 else 100)
                   + (6 if p[0][2]==p[1][2] else 0)
                   + (0 if p[1][0]==p[0][0]+1 else 3)
                   + abs(p[1][0]-(3 if number==1 else 12))*.24)
        for _,start,_ in pair:
            clips.append({"in_frame":start,"out_frame":start+90,"purpose":"build"})
    cut = EDIT/"trailer.json"
    if cut.exists():
        by_name = {b["pic"]: b for b in beats}
        requested = read(cut)["shot_ids"]
        if len(set(requested))!=30 or len(requested)!=30:
            raise ValueError("Trailer must contain 30 unique shots")
        clips = []
        for label in requested:
            b=by_name[label]
            start,end=round(b["t0"]*FPS),round(b["t1"]*FPS)
            if end-start!=90:
                raise ValueError("A trailer selection would cut through dialogue")
            clips.append({"in_frame":start,"out_frame":end,"purpose":"build"})
    clips[0]["purpose"]="hook"
    clips[-1]["purpose"]="cliffhanger"
    if {v["id"] for v in voices} != set(recordings):
        raise ValueError("Missing or orphaned original dialogue")
    return {"beats":beats,"voices":voices,"subs":subs,"clips":clips,"overlays":[],
            "effects":effects,"story_end":cursor/FPS,"t_end":(cursor+9*FPS)/FPS}


def overlays(timeline, spec):
    out = EDIT/"overlays"
    out.mkdir(exist_ok=True)
    index = {}
    def draw(label, kind, props):
        img, x, y = graphics.KIND[kind](props)
        if kind=="episode":
            # Use the empty wall for the locked EP02 shot, otherwise the reserved title strip.
            if spec["episode"]==2:
                x,y=1030,305
            else:
                img=img.resize((615,172))
                x,y=70,895
        if x < 0 or y < 0 or x+img.width > 1920 or y+img.height > 1080:
            raise ValueError(f"Overlay {label} leaves the frame")
        img.save(out/f"{label}.png")
        index[label] = {"x":int(x),"y":int(y),"w":img.width,"h":img.height}
    def add(kind, a,b, alpha=1., **props):
        draw(kind,kind,props)
        timeline["overlays"].append({"id":kind,"t0":a,"t1":b,"fin":.18,"fout":.22,"alpha":alpha})
    n = spec["episode"]
    end = timeline["t_end"]
    reveal = next(beat["t0"] for beat in timeline["beats"] if beat["scene"]==15)
    add("fiction",0,4.7,fa="این داستان تخیلی است", en="A work of fiction")
    add("watermark",4.8,end-9,.65)
    title_start=3.05 if n==2 and timeline["beats"][1]["wordless"] else .15
    add("episode",title_start,title_start+2.8,kicker_fa=("قسمت "+str(n)).translate(str.maketrans("0123456789","۰۱۲۳۴۵۶۷۸۹")),
        fa=spec["title_fa"],en=f"{n} · "+spec["title_en"])
    add("casefile",reveal-6,reveal-.1,fa=spec["case_fa"],en=spec["case_en"])
    add("card",end-8.6,end-.25,fa=spec["vote_fa"],en=spec["vote_en"],y=380)
    add("endscreen",end-8.6,end-.25)
    add("credit",end-5.8,end-.25)
    for sub in timeline["subs"]:
        draw("sub_"+sub["id"],"sub",sub)
    put(out/"index.json", index)


def sample(path):
    with wave.open(str(path)) as w:
        if (w.getframerate(),w.getnchannels(),w.getsampwidth()) != (SR,1,2):
            raise ValueError("Recording must be mono 48 kHz PCM16")
        return np.frombuffer(w.readframes(w.getnframes()),dtype="<i2").astype(np.float32)/32768


def mix(timeline, specs, recordings):
    directory = EDIT/"mix"
    directory.mkdir(exist_ok=True)
    with wave.open(str(directory/"premix.wav"),"wb") as w:
        w.setparams((2,2,SR,0,"NONE","not compressed"))
        for index,spec in enumerate(specs,1):
            beats = [b for b in timeline["beats"] if b["scene"]==index]
            start, end = beats[0]["t0"], beats[-1]["t1"]
            n = round((end-start)*FPS)*SPF
            audio = np.zeros((n,2),np.float32)
            def layer(seconds, wave_data, rms, pan=0., release=.03):
                pos = round(seconds*SR)
                signal = np.asarray(wave_data[:n-pos], dtype=np.float32)
                if not len(signal) or not np.isfinite(signal).all():
                    raise ValueError("Invalid source audio")
                level = np.sqrt(np.mean(signal**2))
                if level < 1e-8:
                    raise ValueError("Unexpected silence")
                gain = min(10**(rms/20)/level, .83/np.max(np.abs(signal)))
                mono = signal*gain*sfx.env(len(signal),.004,release)
                audio[pos:pos+len(signal),0] += mono*(1-pan)
                audio[pos:pos+len(signal),1] += mono*(1+pan)
            # Windowed overlapping chunks keep RAM stable across a full episode.
            for pos in range(0,n,10*SR):
                size = min(11*SR,n-pos)
                if size<SR: break
                bed = getattr(sfx,spec["bed"])(size)*sfx.env(size,.78,.85)
                layer(pos/SR,bed,-46,.12 if index%2 else -.12)
            for event in timeline["effects"]:
                if not start<=event["at"]<end:
                    continue
                cue=event["name"]
                if cue=="cup":
                    sound=sfx.metal_tap(1260.)
                elif cue=="shutter":
                    sound=np.concatenate((sfx.click(2200.,.045,620.),np.zeros(int(.035*SR)),sfx.click(3400.,.055,780.)))
                else:
                    sound=getattr(sfx,cue)()
                level={"phone_buzz":-28,"shutter":-27,"cup":-37,"rustle":-38}.get(cue,-33)
                layer(event["at"]-start,sound,level,-.08,release=.009)
            if spec["score"] == "pressure":
                layer(end-start-13,sfx.heartbeat(12.,74,103),-37,release=.55)
            elif spec["score"] == "dial":
                for j,pitch in enumerate((146.832,174.614,164.814,116.541)):
                    layer(end-start-11+j*1.35,sfx.pluck(pitch,2.7),-37,pan=.15*(-1)**j,release=.3)
            for voiced in timeline["voices"]:
                if start <= voiced["s0"] < end:
                    path = EDIT/recordings[voiced["id"]]["file"]
                    signal=sample(path)
                    if voiced.get("memory"):
                        # Short early reflection separates a remembered exchange from speech in the room.
                        tap=int(.042*SR)
                        signal[tap:]+=.16*signal[:-tap].copy()
                    layer(voiced["s0"]-start,signal,-25 if voiced.get("memory") else -23)
            if np.max(np.abs(audio)) > .999:
                audio = .99*np.tanh(audio/.99)
            w.writeframes((audio*32767).astype("<i2").tobytes())
        # Dedicated 9 s voting screen, separate from the last image and its sound.
        n=9*SR
        audio=np.zeros((n,2),np.float32)
        layer(.12,sfx.phone_buzz(),-34,release=.06)
        w.writeframes((audio*32767).astype("<i2").tobytes())


def main():
    play = read(EP/"production"/"screenplay.json")
    recordings = read(EDIT/"recordings.json")
    t = timeline(play, recordings)
    overlays(t,play["outline"])
    mix(t,play["outline"]["scenes"],recordings)
    put(EDIT/"timeline.json", t)
    print("Edit complete:",len(t["beats"]),"shots;",len(t["subs"]),"subtitles;",t["t_end"],"seconds")


if __name__ == "__main__":
    main()

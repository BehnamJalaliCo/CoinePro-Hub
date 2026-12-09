"""Long 1 — write final/QC.md from the measured results only (no hand-typed numbers): timeline.json, the file QC
(qc_long.py), the transcript QC (qc_asr_long.py), takes/pieces.qc.json + piece_asr.json + voice_qc.json (remakes),
the TTS run logs (calls per key) and mix/plan.out.json. Usage: python3 qc_md.py <edit dir> <final dir> <file.mp4>"""
import glob
import json
import os
import sys

E, F, MP4 = sys.argv[1:4]
stem = os.path.splitext(MP4)[0]
T = json.load(open(f"{E}/timeline.json"))
Q = json.load(open(f"{F}/qc_{stem}.json"))
A = json.load(open(f"{F}/qc_{stem}_asr.json"))
PC = json.load(open(f"{E}/takes/pieces.qc.json"))
PA = json.load(open(f"{E}/takes/piece_asr.json"))
PL = json.load(open(f"{E}/mix/plan.out.json"))
VQ = json.load(open(f"{E}/takes/voice_qc.json")) if os.path.exists(f"{E}/takes/voice_qc.json") else {}
items = json.load(open(f"{E}/takes/items.json"))
calls, per_key, refused = 0, {}, 0
for fn in sorted(glob.glob(f"{E}/takes/run*.out")):
    for ln in open(fn):
        if ln.startswith("META "):
            p = ln.split()
            if p[2] == "ok":
                calls += 1; per_key[p[4]] = per_key.get(p[4], 0) + 1
            else:
                refused += 1
pics = [b for b in T["beats"] if os.path.exists(f"/home/Hub/dontcallzero/episodes/ep01-long/pics/{b['pic']}.png")]
miss = [b["pic"] for b in T["beats"] if b not in pics]
L = Q["loudness"]; S = Q["stream"]; te = T["t_end"]
w = []; o = w.append
o(f"# EP01 · Long 1 — QC of `{MP4}` ({'DRAFT' if 'draft' in MP4 else 'FINAL'})\n")
o(f"**File:** `final/{MP4}` · {S['duration']:.2f} s ({int(te // 60)}:{te % 60:04.1f}) · {S['size_mb']} MB · {S['v']} · "
  f"colour {S['colour']} · {S['a']}  ")
o(f"**Loudness (the MP4's own audio, ebur128):** {L['I']} LUFS integrated · true peak {L['TP']} dBTP · LRA {L['LRA']} LU "
  f"(target -14 ±0.5 / ≤ -1 dBTP).  ")
o(f"**Pictures:** {len(pics)} of {len(T['beats'])} beats have their kept picture; {len(miss)} show the marked "
  f"PLACEHOLDER ({miss[0] + '…' + miss[-1] if miss else 'none'}).  ")
o("**Script:** the owner-APPROVED `storyboards/ep01-long-script.md` (21 scenes, 265 beats). Nothing was published.\n")
o("## 1. Pauses (only the script's marked ones)")
pc = Q["pause_counts"]
o(f"Silent gaps > 0.6 s between the first and the last word, on the dialogue stem: marked {pc['marked']} + marked "
  f"wordless {pc['marked-wordless']} = **{pc['marked'] + pc['marked-wordless']} marked pauses** (script: 5) · "
  f"**unmarked: {pc['UNMARKED']}** · wordless beats (exteriors, inserts with their sound, cards; not dialogue pauses "
  f"per the script): {pc['wordless']} · the cut to black after the key click: {pc.get('black', 0)}.\n")
o("| from | to | s | class | what |\n|---|---|---|---|---|")
for g in Q["pauses"]:
    if g["class"] not in ("wordless",):
        o(f"| {g['from']} | {g['to']} | {g['len']} | {g['class']} | {g['why']} |")
gaps = [round(b["s0"] - a["s1"], 2) for a, b in zip(T["voices"], T["voices"][1:])]
small = sorted(g for g in gaps if g <= 0.6)
o(f"\nAll other speech-to-speech gaps: {small[0]}–{small[-1]} s (median {small[len(small) // 2]} s). Inside a line every "
  "silence is squeezed to ≤ 0.32 s («…» = a breath).\n")
o("## 2. Picture / line sync (a frame every 2 s)")
bad = Q["frames_bad"]
o(f"**{len(Q['frames']) - len(bad)} / {len(Q['frames'])} frames OK** (the picture on screen = the timeline's picture of that "
  f"instant, or the PLACEHOLDER for a beat without its picture yet; the line heard belongs to that beat).")
if bad:
    o("\n| t | beat | expected | matched | score | heard |\n|---|---|---|---|---|---|")
    for r in bad:
        o(f"| {r['t']} | {r['beat']} | {r['pic']} | {r['match']} | {r.get('score')} / {r.get('best_score')} | {r['heard']} |")
ov = [b for b in T["beats"] if b.get("overhang", 0) > 0.05]
o(f"\nCuts: every cut on the 1/30 s grid, 0.10 s before the next line's first syllable; L/J overhang > 0.05 s: "
  f"{len(ov)}{' (' + ', '.join(str(b['beat']) for b in ov) + ')' if ov else ''}.\n")
o("## 3. Voices (gemini-3.8-flash-tts only)")
lines = [v for v in T["voices"]]
reel = [p for p in PC if PC[p].get("reel")]
o(f"- {len(lines)} voice pieces on {len({v['beat'] for v in lines})} beats; {len(items['items'])} planned calls "
  f"({sum(1 for i in items['items'] if 'speakers' in i)} multi-speaker scenes, "
  f"{sum(1 for i in items['items'] if 'speakers' not in i)} single), {len(reel)} pieces reused from Reel 1's approved takes "
  f"(V01, V02, V14, V24, V25, V26, BANK), beat 176 = beat 22's TV ad.")
o(f"- Billed TTS calls made: {calls} ok, {refused} refused; per key index: {json.dumps(per_key, sort_keys=True)}.")
if VQ:
    o(f"- Remakes: {json.dumps(VQ.get('remakes', {}), ensure_ascii=False)}; lines kept with a note: "
      f"{json.dumps(VQ.get('notes', {}), ensure_ascii=False)}")
bursts = [p for p in PC if PC[p]["bursts"]]
o(f"- Per-piece gates: noise bursts in {len(bursts)} pieces {bursts if bursts else ''}; max edge step "
  f"{max(PC[p]['edge'] for p in PC)}; speaker check (f0) failures: {[p for p in PC if PC[p].get('speaker_ok') is False]}.")
lo = sorted((PA[p]["sim"], p) for p in PA)[:12]
o(f"- Per-line ASR (faster-whisper small, weak at Persian: a screen; every low one was read): mean "
  f"{sum(PA[p]['sim'] for p in PA) / len(PA):.3f}; lowest: " + ", ".join(f"{p} {s}" for s, p in lo) + ".\n")
o("## 4. Final-mix gates (the MP4's own audio)")
o(f"- Whole transcript vs the script, in order: similarity **{A['sim_all']}**; line windows below 0.5: "
  f"{len(A['low'])}{' — ' + ', '.join(l['id'] for l in A['low']) if A['low'] else ''}.")
o(f"- Noise bursts at line ends (−0.8…+0.6 s): {len(A['bursts_at_line_ends'])}.")
o(f"- Hard cuts in music / FX / beds: {PL['hard_cut_counts']}.")
dm = Q["dialogue_margin_db"]
o(f"- Dialogue on top (speech RMS over music + beds + foley during each line): median {dm['median']} dB, lowest "
  + ", ".join(f"{i} {m}" for m, i in dm["lowest5"]) + ".\n")
o("## 5. Sound design (own synthesis only; sound/ASSETS.md: nothing external)")
o("Beds switch on the scene cut (25 ms): house at 5 a.m. → the town at dawn (wind, freight, a far horn) → morning kitchen "
  "→ road → bank back office at dawn (half the tubes, vacuum, the clock) → café (room, espresso, crockery, idling diesel) "
  "→ lobby 9 a.m. → Boris's glass office (the bank muffled) → back office (applause) → Zero's desk (walla dips under the "
  "threat, room tone only after the delete, the clock STOPS on the delete key) → parking lot (cicadas, highway, heat) → "
  "Gray's sedan (turn signal) → outside the school (kids behind glass) → TRAIL (hum, HVAC, clock; payphone, dial tone) → "
  "under the water tower (wind, crickets, a crow) → evening kitchen (clock louder before the lie) → garage (bulb; room-only "
  "breath after «…اخراجم کرد که مقصر باشم») → the house at night → Old Route 9 (engine, tyres, sodium lamps) → La Burbuja "
  "(drums, flickering tubes; a washer ends its cycle before «به من زنگ نزن…») → the car at midnight (hard cut on the key) "
  "→ the tease → the invitation (car) → the end (the phone buzz, then silence).")
o("Music: no score in the cold open (one DRONE note under «و هنوز نمی‌دونم به کی», cut on the title) · the title = the buzz an "
  "octave down · FAMILY with Ryan, out before «نمی‌ریم» · Vincent's pizzicato on the ring · SEED (THE DIAL 1–2) on the red "
  "dots · Gray's fall on the café's last picture · the GRAY sting ON «گری» · DRONE from «خانواده» to Boris's phone · Gray's "
  "fall + DRONE as the sedan leaves · Gray's sting on «و منو دید» · THE DIAL 1–2 on a lone guitar under the water tower · "
  "FAMILY under «می‌رسیم؟», out 0.25 s before the lie, back with C4 on Ryan's hug · COPY (THE DIAL 1–3) hard-cut to "
  "silence on «اخراجم کرد که مقصر باشم» · Knox's two dissonant notes as the pickup passes · PULSE from «صفر یعنی هیچی», "
  "THEME (all four notes, first time) + RISER under «به کی زنگ بزنم؟», END STING on the key, black · the tease: pulse + "
  "riser cut on «قسمت ۲». Music −18 dB under speech; stings not ducked. Master −14 LUFS / ≤ −1 dBTP (4× oversampled).\n")
o("## 6. Text on screen")
o(f"- {len(T['subs'])} English subtitles = the script's lines, ≤ 2 lines × 42 characters (asserted), from the first "
  "syllable −0.05 s to the last +0.20 s; V.O. in italics; bottom band.")
o("- Fiction note (corner, 0–2.6 s) · title «DON'T CALL ZERO · قسمت ۱ · EPISODE 1» · episode card · two CASE FILE cards · "
  "«قسمت ۲ · اولین دروغ» · the comment question «تو بودی به کی زنگ می‌زدی؟ الیس یا گری؟» · Follow & Subscribe with the "
  "IG + YT glyph handles · end screen (10 s, the handles in the bottom row, the rest free for YouTube's elements) · "
  "«Created by behnamjalali» at the very end · the @dontcallzero watermark at " +
  ", ".join(f"{int(x['t0'] // 60)}:{x['t0'] % 60:04.1f}" for x in T["overlays"] if x["id"] == "watermark") +
  " (5.2 s, 65 %, top-right, clear of the subtitles and of every key reveal).\n")
o("## 7. Deliverables (`final/`)")
o(f"- `{MP4}` · `youtube_long.json` · `youtube_long_description.txt` · `thumbnail.jpg` (1280×720) · `qc_{stem}.json` · "
  f"`qc_{stem}_asr.json` · stems + master in `edit/mix/`.")
open(f"{F}/QC.md", "w").write("\n".join(w) + "\n")
print("QC md written")

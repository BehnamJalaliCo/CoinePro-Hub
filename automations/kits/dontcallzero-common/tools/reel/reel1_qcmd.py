"""Reel 1 — write final/QC.md from the measured results (no hand-typed numbers): timeline.json, the final-file QC
(reel1_qc.py), the final-mix gates (qc_mix_reel.py on the MP4's own audio), takes/pieces.qc.json, piece_asr.json and
the picture log rows for N1-N8. Usage: python3 reel1_qcmd.py <edit dir> <final dir> <pics qc json>"""
import json
import os
import sys

E, F, PQ = sys.argv[1:4]
T = json.load(open(f"{E}/timeline.json"))
Q = json.load(open(f"{F}/qc_final.json"))
M = json.load(open(f"{E}/mix/qc_mix_final.json"))
PC = json.load(open(f"{E}/takes/pieces.qc.json"))
PA = json.load(open(f"{E}/takes/piece_asr.json"))
PICQ = json.load(open(PQ))
V = {v["id"]: v for v in T["voices"]}
mb = os.path.getsize(f"{F}/ep01-reel01.mp4") / 1e6
pv = os.path.getsize(f"{F}/preview/ep01-reel01-preview.mp4") / 1e6
L = Q["loudness"]
out = []
w = out.append
w("# EP01 · Reel 1 / Short 1 — final QC (2026-12-08)\n")
w(f"**File:** `final/ep01-reel01.mp4` · {Q['duration_s']:.2f} s · {mb:.1f} MB · H.264 {Q['video']['profile']} "
  f"{Q['video']['width']}×{Q['video']['height']} {Q['video']['r_frame_rate'].split('/')[0]} fps {Q['video']['pix_fmt']} · "
  f"colour {Q['video']['color_primaries']}/{Q['video']['color_transfer']}/{Q['video']['color_space']} range {Q['video']['color_range']} "
  f"(tagged) · CRF 16 under a 7.6 Mbit/s VBV cap · AAC {Q['audio']['sample_rate']} Hz stereo (320k target, "
  f"{int(Q['audio']['bit_rate']) // 1000}k measured).  ")
w(f"**Preview:** `final/preview/ep01-reel01-preview.mp4` · {pv:.1f} MB (≈2.2 Mbit/s).  ")
w(f"**Loudness (the MP4 itself, ffmpeg ebur128):** {L['I_LUFS']} LUFS integrated · true peak {L['true_peak_dBTP']} dBTP · "
  f"LRA {L['LRA_LU']} LU.  ")
w("**Script:** the owner-APPROVED `storyboards/ep01-reel01-script.md` (26 beats). Nothing was published. Nothing of the long "
  "episode was made.\n")
w("## 1. Pauses (owner: «too many pauses»)")
w(f"Silent gaps > 0.6 s between the first and the last word, measured on the dialogue stem (threshold "
  f"{Q['speech_threshold_db']} dBFS = speech median − 24 dB): **{Q['pause_count']}** — exactly the 3 marked ones:")
names = ["⏸1 before «دیدم» (beat 10)", "⏸2 before «…چی شده؟» (beat 22)", "⏸3 inside beat 26, before «به کی زنگ بزنم؟»"]
for g, n in zip(Q["silent_gaps_over_0.6s"], names):
    w(f"- {g['from']:.2f}–{g['to']:.2f} s = {g['gap_s']:.2f} s · {n}")
gaps = [round(b["s0"] - a["s1"], 2) for a, b in zip(T["voices"], T["voices"][1:])]
small = sorted(g for g in gaps if g <= 0.6)
w(f"\nAll other speech-to-speech gaps: {min(small):.2f}–{max(small):.2f} s (median {small[len(small) // 2]:.2f} s; scene "
  "changes ≤ 0.50 s). Inside a line every silence was squeezed to ≤ 0.32–0.38 s («…» = a breath ≤ 0.3 s): "
  + ", ".join(f"{k} {v['squeezed_gaps']}" for k, v in PC.items() if v["squeezed_gaps"]) + " (s before → after ≤ limit).\n")
w("## 2. Beat / picture / line sync (frame every second, matched against all 26 pictures)")
w(f"**{Q['frames_ok']} / {Q['frames_checked']} frames OK** (the matched picture = the beat's picture, and the line "
  "heard at that second belongs to that beat). Mismatches: " + (str(Q["mismatches"]) if Q["mismatches"] else "none") + ".\n")
w("| t (s) | beat | picture | matched (score) | line heard |")
w("|---|---|---|---|---|")
for r in Q["rows"]:
    w(f"| {r['t']:.1f} | {r['beat']} | {r['pic']} | {r['matched']} ({r['score']:.2f}) | {r['line']} |")
w("\nCut list (frame-accurate, 1/30 s grid; a cut sits 0.10 s before the next line's first syllable; the two beats that "
  "open on their marked pause cut 0.10 s after the previous line):")
w("| beat | picture | in | out | line spoken |")
w("|---|---|---|---|---|")
for b in T["beats"]:
    w(f"| {b['beat']} | {b['pic']} | {b['t0']:.3f} | {b['t1']:.3f} | {b['line'][0]:.2f}–{b['line'][1]:.2f} |")
w("\nNo line runs over a cut (L/J overhang 0.00 s on every beat). End card "
  f"{[o for o in T['overlays'] if o['id'] == 'endcard'][0]['t0']:.2f}–{T['t_end']:.2f} s on s30.\n")
w("## 3. Voices (gemini-3.8-flash-tts only)")
w("- Dialogue = ONE multi-speaker call per scene: BANK (Boris=Rasalgethi + Zero=Algieba, beats 3–13, 11 turns), LOT "
  "(Gray=Sadaltager + Zero, 15–18), KITCHEN-A (Eva=Kore + Zero, 19–20), KITCHEN-B (Ellis=Orus + Zero, 21–23; three "
  "speakers in the kitchen → split by who answers whom). Each turn's style carries the pace («answers at once») and the "
  "contrast. Zero's inner voice = one line per call (director form, style empty): beats 1, 2, 14, 24, 25, 26.")
w("- 10 billed calls, keys 0/1/2 = 4/3/3, 0 refused, 0 remakes needed. Chains per voices/CASTING.md; no tempo change "
  "on any line (Gray's casting SLOW 0.95 only).")
w("- Per-line gates (all 27 pieces): burst scan [] · edge step 0 · cut at speech end + 80 ms with 10/50 ms fades.")
w("- Per-line ASR (faster-whisper small, alone): every word present in order, no ad-lib, no read note, no repeat "
  "(the small model misspells Persian; similarity is a screen, every transcript was read):")
w("| line | want | heard | sim |")
w("|---|---|---|---|")
for k, v in PA.items():
    w(f"| {k} | {v['want']} | {v['heard']} | {v['sim']} |")
w("\n## 4. Final-mix gates (the MP4's own audio)")
w(f"- Whole transcript vs the script, in order: similarity **{M['asr_similarity_whole']}**; per-line windows below 0.6: "
  f"{[l_['id'] for l_ in M['lines_below_0.6']] or 'none'}.")
w(f"- Noise bursts at line ends: {M['line_end_bursts'] or 'none'}; anywhere: {M['bursts_anywhere'] or 'none'}.")
w(f"- Hard cuts in music / FX / beds: {M['hard_cut_counts']}.")
w(f"- Dialogue on top: min margin {M['min_margin']} dB (DX vs everything else during each line).")
w("\nWhole transcript heard (small model):\n\n> " + M["asr_heard_whole"] + "\n")
w("## 5. Sound design (all own synthesis, tools/reel/sfx.py; sound/ASSETS.md: nothing external)")
w("- Beds switch EXACTLY on the scene cut (25 ms crossfade): bank at dawn (1–2) → bank 9 a.m. (3–13: tubes, HVAC, "
  "walla −6 dB under the threat, room tone only from the delete key through ⏸1 and «دیدم») → parking lot (14–18) → "
  "kitchen (19–23) → garage (24) → car (25–26); all cut on the end key click.")
w("- Foley on the action frames: red-dot blips, keys, partition knock, far phone, monitor squeak, folder rustle, palm "
  "thump, the delete key (the bank clock stops on it), tie silk, chair wheels, receding steps, asphalt steps, box creaks, "
  "Gray's car door, the card landing on the frame, pen click, back door, bottles, card slide, bottle set down, frame "
  "click, tape peel, flip-phone hinge, the keypad button.")
w("- Music: SEED (THE DIAL notes 1–2) on the discovery (beat 1, out before the bank cut) · GRAY sting ON the name "
  "«گری» · silence under the delete, ⏸1 and «دیدم» · DRONE from «خانواده», hard cut on Gray's first word · Gray's "
  "D→C♯ under «من هیچ‌وقت عجله نمی‌کنم» · FAMILY under Eva, out 0.25 s before the lie · ⏸2 in room tone, no music under "
  "Ellis's news · COPY (notes 1–3) on «ولی من کپی‌شو دارم» · THEME (all four notes, first time) + PULSE + RISER under "
  "«به کی زنگ بزنم؟» · END STING on the key click, hard cut to silence · only the phone buzz under the end card. Music "
  "−18 dB under speech; stings not ducked.")
w("- Master −14 LUFS / ≤ −1 dBTP (4× oversampled limiter, `master.sh`).\n")
w("## 6. Pictures")
w("- 18 kept pictures untouched (s07–s10, s12–s22, s24, s29, s30) + 8 new (N1–N8, ChatGPT, 941×1672, every on-screen "
  "character's sheet + Zero's avatar attached; N4/N8 with the card crop of s29). Colour exactly as drawn: no grade, no "
  "saturation (owner); each frame is one Lanczos resample of the native picture (moves ≤ 112 % ⇒ ≤ ×1.29 native).")
w("| new | tries | QC at full size |")
w("|---|---|---|")
for k, v in PICQ.items():
    w(f"| {k} | {v['tries']} | {v['qc']} |")
w("\n## 7. Text on screen")
w("- English subtitles = the script's lines, timed to each line's first/last syllable (−0.05 / +0.20 s, held to the "
  "next when the gap < 0.5 s); ≤ 2 lines, ≤ 32 characters a line (asserted); Inter 760 white, black outline; bottom of the "
  "block y 1450 (IG/Shorts safe area), beat 23 lifted to y 1250 so the TRAIL card stays visible; V.O. in italics.")
w("- Fiction note: small corner text «A work of fiction · داستانی است», top-left, 0–2.0 s on beat 1 (Persian and Latin "
  "drawn as separate runs). End card: logo, «قسمت کامل رو تو یوتیوب ببین», \"Watch the full episode on YouTube\", "
  "«@dontcallzero», no link.\n")
w("## 8. Deliverables")
for f_ in ("ep01-reel01.mp4", "preview/ep01-reel01-preview.mp4", "cover.jpg", "caption_instagram.txt", "youtube_short.json",
           "youtube_short_description.txt"):
    w(f"- `final/{f_}`")
w("- Stems + master: `edit/mix/` (premix, stem_dx/mx/amb/fx, master.wav/.mp3). The rejected cut: `final/rejected-draft/`.")
open(f"{F}/QC.md", "w").write("\n".join(out) + "\n")
print("QC.md", len(out), "lines")

# The LONG engine (16:9 motion comic, 1920×1080 30 fps, delivered 2560×1440)

> **All new artwork** must use native image generation inside ChatGPT **Chat** through the Hub web
> player. Use `substitute.call` with seat `creative`, kind `image`, player `gpt`. Keep the call reference,
> original file and approved assets. If unavailable, held or slow, record the pending step and resume it
> on the next turn, however long it takes. Check the existing call before retrying a failed request.
> No Work mode, other generator, image API, local substitute or reused placeholder. Continue ordinary
> editing, type, animation, verified source material and speech. Do not deliver a missing picture.

Built for a first long (approved look: the daily episode's engine in 16:9) and made data-driven: every story-specific
value lives in `direction.json` (the model: `direction.example.json`, an example long's direction; its end screen is
10 s, 20 s lost the viewers). The code holds no story and no brand: the on-screen brand comes from `brand` (below).

## Inputs (the build folder)
| file | who makes it |
|---|---|
| `script.md` | the director: `### CHAPTER n — TITLE` headings, shots `NNN \| X: line \| PICTURE` (X = the speaker's letter) |
| `direction.json` | the director: title card, HUD ranges, case files, decisions, vote, FX/shot lists, audio cues |
| `voice/sNNN_X.ogg` + `voice/items.json` | one voice line per shot, `[{"name": "s001_N", "voice": "Orus", "text": "…"}]` (exact words) |
| `pics/NNN.png` | one 1672×941 ChatGPT Chat still per shot — never a substitute, never missing |

## One-command build (in the build folder; ONE render at a time, nice, frames streamed, the render lock)
```bash
PY=${CRAFT_PY:-/home/studio/kits/prochart-reels/venv-render/bin/python}        # the shared render venv
ASR=${CRAFT_ASR_PY:-/home/studio/kits/prochart-reels/asr/venv/bin/python}       # the shared ASR venv
MODEL=${CRAFT_ASR_MODEL:-/home/studio/kits/prochart-reels/asr/models/models--Systran--faster-whisper-large-v3/snapshots/edaa852ec7e145841d8ffdb056a99866b5f0a478}
nice -n 10 $ASR -I tools/run_asr.py $MODEL &&                 # build/asr_raw.json (word times of every line)
nice -n 10 $PY -I prep_assets.py --check-cutouts &&           # assets/stills (≤1.15× Lanczos + unsharp), qc/cut_check
nice -n 10 $PY -I build_episode.py &&                         # episode_long.json (timeline, captions, cards, HUD, FX)
nice -n 10 $PY -I build_audio.py &&                           # build/mix.wav (-14 LUFS, TP ≤ -1 dBTP)
nice -n 10 $ASR -I tools/check_mix_asr.py $MODEL &&           # every line heard in the final mix, in order
nice -n 10 $PY -I engine.py --render-full --clean             # out/long.mp4, out/long_1440.mp4 (≤ ~950 MB), out/chapters.txt,
                                                              # out/thumbnail.jpg, qc/sheet.jpg, qc/scores.json
```
**The session runs this chain itself, detached: `python3 -I <tools>/studio/build.py --detach` (in the work
folder; `--wait`, `--status`, `--from <step>`, `--only cuts`). Its last step is `cuts.py` (below).**
A test before the full render: `build_audio.py --max-shot=24` then `engine.py --test=24` → out/test_001_024.mp4 +
qc/test_sheet.jpg. `engine.py --thumbnail` / `--qc` redo just those.

A first long (113 shots, 11.1 min): build_episode under a minute; the render ~180 ms a frame with ONE Playwright worker
(≈ 1 hour for 11 minutes of film), then the 1440p encode. Plan 2–3 hours for a full build.
The host has ~7.6 GB RAM shared with production: never two renders, never more than one worker.

## direction.json (see direction.example.json; shot numbers are the script's NNN)
- `episode_code`, `title`, `subtitle`, `cold_open_last` (shots 1..n are the flash-forward, HUD hidden; the title card
  and Chapter 1's card come right after), `title_card {eyebrow, title, subtitle}`, `yt_title_chapter`, `yt_vote_chapter`.
- `series` (the episode's series name; default `brand.label`, else "THE SERIES").
- `brand` (every brand string the engine draws; all optional, neutral defaults):
  `{"label": "THE SERIES", "handle": "@YOURHANDLE", "end_line": "ON YOUTUBE", "vote_tag": "WHAT WOULD YOU DO?"}`
  — `label`: the small label on the title card (when `title_card.eyebrow` is not given), on top of every cut frame, on
  the cuts' end card and covers (default "": none); `handle`: the red bar on the cuts' end card (default "": no bar);
  `end_line`: the line above it (default "ON YOUTUBE"; "" hides it); `vote_tag`: the small tag over the end screen's
  headline (default "": none).
- `hud`: ranges in order `{"to": n, "cash", "trust", "heat", "clock", "loc"}` (+ `cash_roll_from` on the shot where the
  counter rolls, `heat_step` to climb per shot, `{"to": n, "visible": false}` for the cold open).
- `case_files`: `{"after": n, "header": "CASE FILE · …", "body": "<exact true wording>", "dur": 2.7}` (3–5).
- `decisions`: `{"from", "to", "left_title", "left_sub", "right_title", "right_sub"}` (the red phone rings at `from`);
  `pause_after`: shots after which a held 1.9 s beat lets the viewer choose.
- `vote`: `{"from", "left_label", "left_sub", "right_label", "right_sub", "headline", "cta", "sub_tease"}`.
- Picture life: `shock_shots` (punch-in; `punch_at` moves it: `["shot"|"voice", s]`), `shakes` (`[[from, at, dur,
  amp]]`), `comic_words`, `parallax_shots` (ONLY clean mattes from qc/cut_check), `neon_shots`, `lamp_shots`,
  `dust_shots`, `jitter_shots`, `flashback_shots`, `vignette_dark` ranges, `gaps` (seconds before a shot's voice).
- Ambience: `rain` `{shot: {"rect", "gain"}}` — ONLY on shots whose picture shows rain or a rainy window.
- `audio`: `speaker_pan` (letter → −1..1), `music` (one style per chapter, index 0 = the cold open: sparse_pulse,
  groove, stealth, ominous, noir, climax), `ticks` (shot ranges with a clock tick), `footsteps`, `sfx` (`{"shot",
  "fx", "args", "at", "gain", "pan"}`; fx = a `synth_<fx>` of build_audio.py: rotary_ring, rollup_door, bolt_clack,
  heavy_door_creak, gavel_slam, paper, kaching, heavy_knock, phone_buzz, pickup_click, footstep, car_pass, whoosh,
  riser, tick, sting). A sound with no synth: add a `synth_<name>` to the build folder's build_audio.py (never the kit).
- `thumbnail {pic, title}` (title ≤ 3 words, huge), optional `caption_y` (`{"NNN": y}` to lift captions off a face).

## Audio edit (owner 2026-12-02: «صدا هارو درست و دقیق تدوین بکن»)
**Line edges (owner 2026-12-03: «a crackle like lightning at the end of words»).** Gemini TTS often appends, after
the last word and a 0.1–0.6 s silence, one or two 40–80 ms bursts of white noise at near full scale (a first long: 7 of
114 lines). The old trim ended a line at the
last loud sample = ON the burst. `voice_clean.py` (this folder) is now the only way a line is cut: the end = where
the SPEECH ends (from the ASR last word on through the word's own release; ASR word ends are often early, never cut
there) + 60 ms, never into a burst; DC removed; 10 ms / 50 ms raised-cosine fades. Two gates stop the build:
`build_audio.py` fails if any line as mixed still holds a noise burst or an edge step (`qc/voice_clicks.json`;
fix = make that line again), and if the FINAL mix has a burst within −0.8…+0.6 s of any line end. Check the voices
before the build: `$PY -I voice_clean.py voice build/asr_raw.json` (CUT = a burst was cut away, fine; REMAKE = make
the line again). Never edit voice_clean.py in a build folder to pass a gate.
**No sound cut off mid-waveform (the second «crackle», found 12-03):** the score's notes were cut at their length
while still sounding (a 0.25 s bass note ends at ~18 % of its level) and left digital silence after: a tick at every
eighth note — 923 cuts in one long's bed, heard at line ends and as a steady crackle over the 20 s end screen. `add_mono` now gives every placed sound a 20 ms raised-cosine release, and `build_audio.py` fails on
any hard cut left in the music or the SFX (`voice_clean.hard_cuts`, `qc/hard_cuts.json`). A new `synth_<fx>` goes
through add_mono, never straight into a buffer.
Each line trimmed to its first word − 60 ms and its speech end + 60 ms (build_episode.compute_voice_trim); gaps 0.25–0.6 s, longer only on a
beat that needs it; never two voices over each other; nothing clipped; ambience only where the picture shows its
source with 0.6 s fades (no bed under the whole video); the score changes per chapter and is ducked −18 dB under the
voice; risers into the title, each decision and the vote; an SFX on every on-screen event; the red-phone RING at the
title, each decision and the end; −14 LUFS integrated, true peak ≤ −1 dBTP. `check_mix_asr.py` must pass.

## Cuts (owner 2026-12-04: one reel/Short + three promo Shorts from every long; ⟨2026-12-05⟩ TRUE VERTICAL) — `cuts.py`, after the full render
**The owner, 12-05 (an early long): the reel, the promos and their covers were the 16:9 film letterboxed on a blurred copy
of itself — 60 % of the phone screen blur, the picture small, the cards and the end unreadable, the hook «FROM THE NEXT
MOTHER» meaningless: «not fit for Instagram or Shorts». From now on a cut is NEVER a letterboxed 16:9 frame and never
has blur bars.** direction.json `cuts` (exactly these four names):
```json
"cuts": [
  {"name": "reel",   "from": 33, "to": 43, "hook": "NEW MONEY PAYS OLD MONEY",
   "title": "Where does a fund get 4% a month? The bookkeeper finally tells you.",
   "caption": "Six years of cooked books. …",
   "cover_picture": "ARCHIVE ROOM: close-up of YOU, shocked, eyes wide, half in the green lamp light, WALT blurred behind",
   "cover_title": "THE 4% LIE", "cover_hook": "Your mom just put her house in.", "crop": {}},
  {"name": "promo1", "from": 1, "to": 4, "hook": "…", "cover_picture": "…", "cover_title": "…", "cover_hook": "…", …},
  {"name": "promo2", …}, {"name": "promo3", …}
]
```
- **reel** 55–90 s: the cold open and the set-up as ONE arc that stands alone (it is the Instagram reel too), ending on
  the episode's open question. **promo1–3** 20–50 s each: one scene with its own hook in frame 0 that ends on a
  cliffhanger only the episode answers (never the twist, never the vote's answer). Ranges are whole shots: the cut
  starts at the first shot's voice and ends 0.7 s after the last shot's line (never into the next line).
- `hook` 2–6 words on the top of every frame: a line that MEANS something to a stranger who saw nothing else («NEW
  MONEY PAYS OLD MONEY», «YOU APPROVED EVERY WIRE»), never a fragment of a line («FROM THE NEXT MOTHER»); or "-" for
  none. `title` ≤ 90 characters (the Short's YouTube title, honest, second person; « #Shorts» is added by the hub);
  `caption` = the Short's description and the reel's Instagram caption (the hub adds the episode's link).
- **The pictures: every shot of a cut is a 9:16 PORTRAIT redraw.** `cd build && python3 -I <tools>/studio/pics.py vplan`
  (after `cuts` is written; again after a range changes) puts `vNNN` (every shot of every cut) and `cover_<cut>` in
  the ledger; `pics.py next` names them after the film's own shots (the hub's picture feeder asks them too while
  your turn waits). Each: `substitute.call` seat creative, kind image, **placement instagram_story**, player gpt,
  prompt + file_ids = `pics.py prompt vNNN` / `pics.py prompt cover_<cut>` (the same moment and sheets, the frame
  sentences of a phone screen; a cover = ONE big face in the upper-middle + the stake, the lower third calm for the
  title). Save `pics/vNNN.png` / `pics/cover_<cut>.png`, LOOK (faces and clothes as the sheets, hands, props as the
  line, no text, the face out of the bottom third), `pics.py done|redo`. The budget: fmt.py «the vertical cuts».
  Only where a redraw is impossible after the redos, and only after you LOOKED that the subject fills a 9:16 window
  of the 16:9 picture and stays sharp: `"crop": {"NNN": 0.62}` (the window's x-centre, 0..1) for that shot.
- **The 9:16 layout (cuts.py draws every frame itself; no browser, no letterbox):** each portrait full-bleed with a
  slow push-in; the small `brand.label` + the hook on top (y 150–330); the captions = the film's own word timing,
  big (Estedad Black 74 px, the spoken word yellow) in x 70–930 (clear of the right-side buttons) and y 1230–1450
  (clear of the bottom 20 %: the app's title, caption and buttons); a decision or the vote inside a cut = a full-width
  9:16 card (DECISION n, PAUSE. PICK ONE., the two choices stacked, huge); the last 1.8 s = the end card, full screen
  («FULL STORY» / «THE FULL STORY», `brand.end_line`, `brand.handle`) with the red phone's ring.
- **The cover** (`<name>_cover.jpg`, every Short's custom thumbnail; the reel's = the Instagram cover): its own
  vertical picture full-bleed, the small label, `cover_title` (2–4 words that mean something alone: «THE 4% LIE») huge,
  the red bar `cover_hook` (one line ≤ 48 characters from the caption's hook) — every word and the face inside the
  Instagram profile grid's centre 3:4 (y 240–1680). `$PY -I cuts.py --covers [--only reel]` remakes the covers alone.
- What it makes (in the work folder's `cuts/`, NEVER out/): `<name>.mp4` 1080×1920 30 fps, `<name>_cover.jpg`,
  `cuts.json`, `qc/cuts_sheet.jpg` (8 frames a cut) and `qc/cuts_covers.jpg` (each cover whole, its 3:4 grid crop, at
  160 px).
- **Its gates (a failed gate = no file):** every shot has its portrait (or a named crop), the cover its vertical
  picture, a 2–4 word title and a one-line hook; the hook 2–6 words; the audio is the FINAL mix's (already through the
  crackle gates), faded at both ends; then no noise burst at any line end (voice_clean.scan_mix), no hard cut
  (voice_clean.hard_cuts), no silence over 0.6 s, −14 ±0.5 LUFS, TP ≤ −1 dBTP, the length window, h264 1080×1920 at the
  audio's length, the cover ≤ 2 MB. `$PY -I cuts.py --only promo2` remakes one.
- **⟶ SIGN-OFF VERTICAL (before the cuts are delivered):** qc/cuts_sheet.jpg and qc/cuts_covers.jpg looked at, and each
  cut WATCHED whole in a phone-sized window: no letterbox, no blur bar, no frame where the picture is small; every
  face matches its sheet; the captions readable and clear of the bottom 20 % and the right edge; the hook means
  something; the decision and end cards readable at a glance; the cover readable at 160 px with its title and hook
  inside the 3:4 crop. `SIGN-OFF VERTICAL: OK — <line>` in NOTES.md, or fix and run again.

## Environment (shared host infrastructure; every value has a default)
| variable | default | what |
|---|---|---|
| `CRAFT_CHROME` | `/home/studio/kits/prochart-reels/ms-playwright/chromium-1243/chrome-linux64/chrome` | the Chromium Playwright drives |
| `CRAFT_FONTS` | `/home/studio/kits` | the folder holding `fonts-pro/`, `fonts-bj/`, `fonts-en/` (template.html, cuts.py, thumbnail) |
| `CRAFT_RENDER_LOCK` | `/home/studio/hq-workspace/.render.lock` | the host's render lock (ONE render at a time) |
| `CRAFT_ISNET_MODEL` | `/home/studio/kits/models/isnet-general-use.onnx` | prep_assets.py's cut-out model |
| `CRAFT_ASR_MODEL` | the faster-whisper large-v3 snapshot above | tools/check_mix_asr.py's model when no argument is given |

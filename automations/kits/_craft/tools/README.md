# Craft tools: a cartoon / motion-comic series, from script to film

> **All new artwork** must use native image generation inside ChatGPT **Chat** through the Hub web
> player. Use `substitute.call` with seat `creative`, kind `image`, player `gpt`. Keep the call reference,
> original file and approved assets. If unavailable, held or slow, record the pending step and resume it
> on the next turn, however long it takes. Check the existing call before retrying a failed request.
> No Work mode, other generator, image API, local substitute or reused placeholder. Continue ordinary
> editing, type, animation, verified source material and speech. Do not deliver a missing picture.

Neutral production tools for a story series told in still pictures with voices: a 16:9 long episode
(8–30 minutes, a picture every 4–6 s), its 9:16 cuts (one reel + three promo Shorts), and an older 9:16 Short
engine. No series name, channel or handle lives in the code: the on-screen brand comes from `direction.json`
(`brand`) or the vertical engine's `brand.json`.

## What is here
| path | what it does |
|---|---|
| `engine/` | the 16:9 LONG engine: `build_episode.py` (timeline, captions, cards, HUD, FX → `episode_long.json`), `build_audio.py` (voices, score, SFX, −14 LUFS mix + the crackle gates), `prep_assets.py` (stills, cut-out checks), `voice_clean.py` (clean line edges), `engine.py` (Playwright → ffmpeg BT.709 render, chapters, thumbnail, QC sheet), `template.html`, `cuts.py` (the 9:16 reel + 3 promos with covers), `tools/run_asr.py` (word times of every line), `tools/check_mix_asr.py` (every line heard in the final mix). Read `engine/ENGINE_README.md`; the model direction is `engine/direction.example.json`. |
| `engine_vertical/` | the 9:16 SHORT engine (one ~75 s vertical episode with a vote card); `episode.example.json`, `ENGINE_README.md`. |
| `studio/fmt.py` | every number of a long from ONE parameter (`format.json` `target_minutes`): shots, words, chapters, decisions, voice lines, picture calls, the vertical cuts' redraws. |
| `studio/pics.py` | the picture ledger of one long: `plan / next / prompt / sent / done / redo / skipped / player / status / lint / cast / vplan / qc`. Day caps, batch room, publish-day priority between sibling longs, the sheet gate (a sheet holding a prop), the characters gate, props / place / narrator-share lint, ChatGPT Chat only with resumable shots, the QC gate. |
| `studio/build.py` | the one-command build, detached: asr → prep → episode → audio → mixcheck → render → cuts, behind the picture QC gate. |
| `studio/voice_check.py` | every voice line heard as written (voice/items.json vs build/asr_raw.json). |
| `studio/test_tools.py` | tests of fmt.py and pics.py (`python3 -I studio/test_tools.py`). |
| `studio/format.example.json` | the length parameter and the caps (copy to `KIT/format.json`). |
| `studio/PROMPT_STYLE.example.txt` | the picture prompt's style block (copy to `KIT/PROMPT_STYLE.txt`; describe the main character; keep the frame sentences and the PROPS sentence word for word: pics.py swaps the frame sentences for the vertical cuts). |
| `voice_make.py` | voices through the hub's own Gemini TTS, with the director form for acted emotion (AUDIO PROFILE / THE SCENE / DIRECTOR'S NOTES / TRANSCRIPT; the hub's `style` is always ""). Runs inside the hub's api container (see its header). |
| `pic_qc.py` | the second eyes: every new picture of an open long reviewed by GPT-6.2 Sol (Extra High, read-only) with a defects checklist (hands, limbs, bodies, faces, text, unnamed props, glitches); the verdict bound to the file's sha256 in `build/pics_qc.json`; a failure is marked `pics.py redo NNN "QC: …"`. Run it on a timer (every 3 min). |

## The kit a new series needs
```
KIT/                          (a copy of studio/ as KIT/tools/, or set CRAFT_KIT=KIT)
  format.json                 from studio/format.example.json
  PROMPT_STYLE.txt            from studio/PROMPT_STYLE.example.txt
  tools/                      fmt.py pics.py build.py voice_check.py (studio/)
  engine/                     a copy of engine/ (copied into each long's build/)
  series/
    CAST.md                   | who | file id | look | voice | first long |  — the MAIN character's row FIRST
                              (its sheet is attached to every prompt); a row whose sheet still holds a prop says
                              «SHEET HOLDS …» and blocks its shots until remade
    characters/<NAME>/        sheet.png + card.md (pics.py cast writes both, the README row and the CAST.md row)
<workspace>/<work>/           one folder per long (default name pattern W-<digits>, see CRAFT_WORK_*)
  build/                      a copy of KIT/engine/* + engine/tools/*, and:
    script.md                 ## CAST / ## LOCATIONS blocks, ### CHAPTER n — TITLE, shots `NNN | X: line | PICTURE`
    direction.json            from engine/direction.example.json (title card, HUD, case files, decisions, vote,
                              FX lists, audio cues, thumbnail, cuts, brand)
    voice/                    sNNN_X.ogg + items.json (the exact words)
    pics/                     NNN.png (16:9), vNNN.png + cover_<cut>.png (9:16)
```

## The order of work
1. **Numbers**: `python3 -I KIT/tools/fmt.py --day <publish day>` (shots, words, chapters, decisions, calls).
2. **Script** in `build/script.md`, then `pics.py lint` until clean (looks without props, cast names in CAPITALS,
   a LOCATIONS place in every PICTURE line, the narrator ≤ 55 % of the lines).
3. **direction.json** (from `engine/direction.example.json`; `brand` for the on-screen label / handle).
4. **Sheets and cast**: one sheet per main character; `pics.py cast NAME --sheet x.png --id <file id> --look
   "face, hair, clothes" --voice <Voice> --first "Long NN" [--who "role"]`.
5. **Voices**: `voice_make.py` (or the hub's speech call) per line → `voice/`; then in build/:
   `$CRAFT_ASR_PY -I tools/run_asr.py $CRAFT_ASR_MODEL` → `python3 -I KIT/tools/voice_check.py` (remake every bad
   line) → `$CRAFT_PY -I voice_clean.py voice build/asr_raw.json` (REMAKE = make that line again).
6. **Pictures**: in build/, `pics.py plan --day <publish day>`; loop `pics.py next` → `pics.py prompt NNN` (the
   prompt + file ids) → ask → `pics.py sent NNN <ref>` → save `pics/NNN.png`, LOOK → `pics.py done NNN` or
   `pics.py redo NNN "why"`. `pic_qc.py` looks at each picture as it lands and marks failures redo. After
   `cuts` is in direction.json: `pics.py vplan` and the same loop for `vNNN` / `cover_<cut>`.
7. **Build**: in the work folder, `python3 -I KIT/tools/build.py --detach` (refused while the QC gate is closed:
   `pics.py qc --gate film|all`), then `--wait` (exit 3 = still running), `--status`, `--from <step>` after a fix,
   `--only cuts` for the cuts alone, `--stop`.
8. **Review**: `build/qc/sheet.jpg`, `qc/scores.json`, the film watched; `qc/cuts_sheet.jpg`, `qc/cuts_covers.jpg`,
   each cut watched in a phone-sized window (ENGINE_README «SIGN-OFF VERTICAL»).

## Environment variables and flags
| name | used by | default |
|---|---|---|
| `CRAFT_KIT` | fmt.py, pics.py | the folder above the tool's own folder |
| `CRAFT_EXTRA_CAST` | pics.py | none — more CAST.md files of the same story world, «:»-joined |
| `CRAFT_SERIES_DAY_CAP` | pics.py | format.json `series_day_cap`, else `chatgpt_seat_per_day − others_reserve` |
| `CRAFT_WORK_GLOB` | pics.py, pic_qc.py | `W-*` (the workspace's work folders) |
| `CRAFT_WORK_RE` | pics.py, pic_qc.py | `W-\d{3,9}` (pics.py), `W-\d{6,12}` (pic_qc.py) |
| format.json `characters_gate_from` | pics.py | unset = every ledger with a publish day needs its characters registered |
| format.json `series_day_cap` | fmt.py | unset |
| `CRAFT_PY` | build.py | `/home/studio/kits/prochart-reels/venv-render/bin/python` (shared render venv) |
| `CRAFT_ASR_PY` | build.py | `/home/studio/kits/prochart-reels/asr/venv/bin/python` (shared faster-whisper venv) |
| `CRAFT_ASR_MODEL` | build.py, check_mix_asr.py | the shared faster-whisper large-v3 snapshot under `/home/studio/kits/prochart-reels/asr/models/` |
| `CRAFT_CHROME` | engine.py (both) | the shared Playwright Chromium under `/home/studio/kits/prochart-reels/ms-playwright/` |
| `CRAFT_FONTS` | engine.py (both), cuts.py | `/home/studio/kits` (holds `fonts-pro/`, `fonts-bj/`, `fonts-en/`) |
| `CRAFT_RENDER_LOCK` | engine/engine.py | `/home/studio/hq-workspace/.render.lock` (one render a host) |
| `CRAFT_ISNET_MODEL` | prep_assets.py (both) | `/home/studio/kits/models/isnet-general-use.onnx` |
| `CRAFT_WORKSPACE` | pic_qc.py | `/home/studio/hq-workspace` |
| `CRAFT_PICS` | pic_qc.py | `studio/pics.py` beside pic_qc.py (must be readable by the studio user) |
| `CRAFT_STUDIO_USER` | pic_qc.py | `studio` (owner of the work folders; reached with `sudo -n -u`) |
| `PICQC_HOME` / `PICQC_OFF_KEY` / `PICQC_PG` | pic_qc.py | `/home/Hub/sites` (lock `pic-qc.lock`) / `pic_qc` (in `owner.settings.flows_off`) / `coinepro-hq-postgres-1` |
| `PICQC_STYLE_FILE` | pic_qc.py | none — a file describing the series' look for the checklist |
| `VOICE_BY` / `VOICE_SERIES_KIND` | voice_make.py | `series` / `an animated thriller series` |
| `direction.json` `brand` | engine/build_episode.py, cuts.py | `{"label": "", "handle": "", "end_line": "ON YOUTUBE", "vote_tag": ""}` |
| `engine_vertical/brand.json` | engine_vertical/build_episode.py | `{"label": "", "vote_headline": "WHAT WOULD YOU DO?"}` |

The venvs, Chromium, fonts, ISNet and faster-whisper model are shared host infrastructure (the render venv holds
numpy, Pillow, soundfile, onnxruntime, playwright; the ASR venv holds faster-whisper). Picture review runs through the Hub's read-only Codex helper at `/opt/hq-codex/bin/codex-text`.

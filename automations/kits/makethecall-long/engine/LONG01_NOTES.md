<!-- Hydrogen's own notes of the Long 01 build (2026-12-02), kept as the measured model; the engine is now driven by direction.json (ENGINE_README.md). -->
# MAKE THE CALL — LONG 01 («You Bought a $500 Storage Unit. There Was $2 Million Inside.»)

YouTube 16:9 motion-comic pipeline (`1920×1080`, `30 fps`, full runtime `695.58 s` = `11.59 min`) built on the reusable `episode_long.json` schema, 16:9 Canvas+DOM engine, and chapter-changing directed audio mix.

## Status (Phase 1 Complete — Waiting on 90 Stills)

- **Present stills (`23 / 113`):** `pics/001.png`–`003.png`, `005.png`–`024.png` (`1672×941`, pre-scaled to `2208×1242` Lanczos + light unsharp mask in `assets/stills/`, with verified clean 2.5D ISNet parallax on `002, 003, 012, 017`).
- **Missing stills (`90 / 113`):** `pics/004.png` and `pics/025.png`–`113.png` — waiting on tonight's image batch (**never substituted or faked**).
- **Phase 1 Test Render (verified):**
  - `out/test_001_024.mp4` (`1920×1080`, `30.0 fps`, H.264 High `yuv420p` CRF 16 `bt709/bt709/bt709`, AAC `193.2 kbps`, `134.783 s`, `220 MiB`, `-14.1 LUFS`, `-2.1 dBFS` true peak; shot `004` rendered as a black `TEST` card with caption only).
  - `qc/test_sheet.jpg` (`4×4`, `16` stills evenly spread across `out/test_001_024.mp4`).
  - `build/mix.wav` (full `11.59 min` mix verified at `-14.00 LUFS`, `-2.00 dBTP`).

## One-Command Re-Render

### Phase 1 (Test 001–024 only)
```bash
nice -n 10 /home/studio/kits/prochart-reels/venv-render/bin/python -I prep_assets.py --max-id=24 && \
nice -n 10 /home/studio/kits/prochart-reels/venv-render/bin/python -I build_episode.py && \
nice -n 10 /home/studio/kits/prochart-reels/venv-render/bin/python -I build_audio.py --max-shot=24 && \
nice -n 10 /home/studio/kits/prochart-reels/venv-render/bin/python -I engine.py --test-024 --clean
```

### Phase 2 (Once all 113 `pics/NNN.png` have arrived)
> Before running full render, inspect `qc/cut_check/all_green_sheet.jpg` for shots `025–113` and add any clean-matte IDs to `parallax_shots` in `build_episode.py` (and remove `TEST_ALLOW_MISSING` artifacts — `engine.py --render-full` strictly aborts if any pic is missing).

```bash
nice -n 10 /home/studio/kits/prochart-reels/venv-render/bin/python -I prep_assets.py --check-cutouts && \
nice -n 10 /home/studio/kits/prochart-reels/venv-render/bin/python -I build_episode.py && \
nice -n 10 /home/studio/kits/prochart-reels/venv-render/bin/python -I build_audio.py && \
nice -n 10 /home/studio/kits/prochart-reels/venv-render/bin/python -I engine.py --render-full --clean
```

> Render safety: `engine.py` runs **1 Playwright render worker**, streams JPEG frames directly to `ffmpeg` without holding frames in RAM, restarts Chromium between chunks to cap RSS, and acquires `flock /home/studio/hq-workspace/.render.lock`.

## Files & Schema (Reusable for Long 02+)

- `tools/run_asr.py` — Batched `faster-whisper-large-v3` (`en`, CPU `int8`) producing `build/asr_raw.json` from all `113` `voice/sNNN_X.ogg` lines (`0` missing lines).
- `build_episode.py` → `episode_long.json` — Aligns exact `voice/items.json` words onto ASR timestamps (`2–5` word caption chunks), builds `113` shots, Title Card at `17.71 s` (`YOU BOUGHT A $500 STORAGE UNIT`), `5` cream-paper Chapter Cards (`1.8 s`), `5` Story Bible Case File cards (`Rules vary by state` included), `3` Decision moments, `20 s` YouTube end-screen layout, HUD transitions, and directed FX.
- `prep_assets.py` — Scales `1672×941` stills to `2208×1242` (`1.15×` canvas, Lanczos + light unsharp mask) and runs ISNet green-screen matte checks + pyramid push-pull background inpainting for clean 2.5D parallax shots.
- `build_audio.py` — Builds `build/mix.wav` / `build/mix_test_024.wav`: narrator upfront, character voices panned by speaker, telephone EQ on phone calls (`067`, `081`), distinct dark suspense music arrangement per chapter ducked `-18 dB` under voice, **directed** rain ambience only on rain/window shots with `0.55 s` fades, layered procedural SFX, and 4× oversampled limiting (`-14 LUFS`, `≤ -1 dBTP`).
- `template.html` & `engine.py` — `1920×1080` `30 fps` Canvas+DOM renderer producing `out/test_001_024.mp4` + `qc/test_sheet.jpg` in Phase 1, and `out/long01.mp4`, `out/long01_1440.mp4` (Lanczos `2560×1440`), `out/thumbnail.jpg` (`1280×720`), `out/chapters.txt`, `qc/sheet.jpg` (`30` stills), and `qc/scores.json` in Phase 2.

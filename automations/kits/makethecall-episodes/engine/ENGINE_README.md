# MAKE THE CALL — S1E1 «The Wrong Number»

Vertical motion-comic episode (`1080×1920`, `30 fps`, `76.446 s`) built from `voice/` + `pics/` driven by a reusable `episode.json` timeline schema.

## One-Command Re-Render

```bash
/home/studio/kits/prochart-reels/venv-render/bin/python -I prep_assets.py && \
/home/studio/kits/prochart-reels/venv-render/bin/python -I build_episode.py && \
/home/studio/kits/prochart-reels/venv-render/bin/python -I build_audio.py && \
/home/studio/kits/prochart-reels/venv-render/bin/python -I engine.py --render --clean && \
/home/studio/kits/prochart-reels/venv-render/bin/python -I engine.py --encode && \
/home/studio/kits/prochart-reels/venv-render/bin/python -I engine.py --cover && \
/home/studio/kits/prochart-reels/venv-render/bin/python -I engine.py --qc
```

## Deliverables & Files

- `out/ep01.mp4` — Final vertical episode (`1080×1920`, `30.0 fps`, H.264 High `yuv420p` CRF 16, `bt709/bt709/bt709`, AAC LC `48 kHz` stereo `193.7 kbps`, `76.446 s`, `-14.2 LUFS`, `-1.4 dBTP`, `-29.63 dBFS` min 1-s RMS).
- `out/cover.jpg` — Reel cover (`1080×1920`) built from `pics/21.png` with darkened bottom gradient, `MAKE THE CALL`, `THE WRONG NUMBER`, yellow `PART 1`, and hook line.
- `qc/sheet.jpg` — 4×5 contact sheet (`20` stills evenly spread across `out/ep01.mp4`, timestamps in margins only).
- `qc/scores.json` — Measured video/audio QC metrics plus per-shot self-scores (`1–10`) and notes.
- `episode.json` — Reusable declarative episode timeline (`21` shots, `55` caption chunks, camera moves, living FX flags, HUD states, comic sound words, title card, case-file card, split vote card, cover config).
- `tools/run_asr.py` — Runs `faster-whisper-large-v3` (`language="en"`, CPU `int8`) on `voice/s*.ogg` to produce `build/asr_raw.json`.
- `build_episode.py` — Aligns exact `voice/items.json` words onto ASR timings and compiles `episode.json`.
- `prep_assets.py` — Scales `pics/NN.png` (`941×1672`) to `1242×2208` (`1.320×` native) using Lanczos + light unsharp mask (`assets/stills/`), ISNet green-screen checks (`qc/cut_check/`), and pyramid push-pull background plates + foreground PNGs for clean 2.5D parallax shots (`02`, `10`).
- `build_audio.py` — Builds `build/mix.wav` (`-14.20 LUFS`, `-2.20 dBTP` pre-AAC headroom): clean narrator vs. `310–3400 Hz` telephone-EQ caller, dark suspense music bed with ticking clock (`10`→`13`), risers, silence drops on KNOCK and `"Don't open the door"`, `-18 dB` voice ducking, layered procedural SFX, and 4× oversampled `alimiter`.
- `template.html` & `engine.py` — Data-driven Canvas + CSS renderer (`Anton`, `BebasNeue`, `Estedad`, `JetBrainsMono`, `Inter`), low-RAM 1-worker Playwright → `ffmpeg` BT.709 H.264 CRF 16 pipe, AAC 48 kHz stereo muxer, cover renderer, and QC runner.

## Production Notes

- **Wall time per stage (measured on this host):**
  - English ASR (`tools/run_asr.py`, 21 lines on CPU `int8`): `~5m 23s`
  - `build_episode`: `0.0s`
  - `prep_assets` (all 21 stills + 2.5D parallax on `02`, `10` + green sheet): `17.5s`
  - `build_audio` (voice EQ, music, SFX, 4× oversampled limit): `11.4s`
  - `render` (2,293 frames @ 1 low-RAM Playwright worker, ~180 ms/frame): `418.2s` (`~7m 0s`)
  - `encode` (`out/ep01.mp4`): `2.3s`
  - `cover` (`out/cover.jpg`): `2.5s`
  - `qc` (20-frame extraction, `ffprobe`, `ebur128`, `scores.json`): `33.2s`
- **Reusable for Episode 2:** Only new data (`pics/`, `voice/` + `items.json`, and a new `episode.json`) is needed; `prep_assets.py`, `build_audio.py`, `template.html`, and `engine.py` require no code changes.

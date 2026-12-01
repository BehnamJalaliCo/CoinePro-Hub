# Brief: MAKE THE CALL — S1E1 «The Wrong Number» — vertical motion-comic episode (PREMIUM)

You are the editor, motion designer, sound designer and compositor. I am the director. Build ONE finished
vertical episode in THIS folder. Never publish or upload anything. Do not ask questions; decide like the best
motion-comic editor on Instagram and finish. The bar: clearly ABOVE @saveo.house (a viral page whose episodes
get millions of views). Their look: rich detailed cartoon stills, a new picture every 2–3 s, constant slow
camera life, word-by-word captions, game HUD, comic sound words, paper «case file» cards, a vote at the end.
We beat them with MORE LIFE in every picture, better sound, cleaner typography, sharper images.

## Deliverables
- `out/ep01.mp4`: 1080×1920, 30 fps, H.264 High yuv420p CRF 16, BT.709 tags, AAC 48 kHz 192 kbps stereo,
  −14 LUFS (±0.5), true peak ≤ −1 dBTP, never silent. Length = the voice timeline (~72–80 s).
- `out/cover.jpg`: 1080×1920 reel cover (see «Cover»).
- `qc/sheet.jpg` (4×5 stills spread over the video, time labels in the margin only), `qc/scores.json`
  (duration, lufs, true peak, per-shot self score 1–10 + note), `README.md` (one re-render command, files,
  production notes: wall time per stage, what is reusable for episode 2 = only new data).
- Reusable: `episode.json` (shots: picture, voice line, start/end, camera move, fx, sfx, hud state, caption
  words) so episode 2 is a new episode.json + new pictures, not new code.

## Inputs
- `pics/01.png … 21.png`: ChatGPT stills, 941×1672 (9:16), one per shot, SAME numbering as the voice.
  THEY MAY STILL BE ARRIVING: build everything else first; then wait for all 21
  (`while [ $(ls pics/[0-2][0-9].png 2>/dev/null | wc -l) -lt 21 ]; do sleep 60; done`, at most 120 min).
  If a picture is missing at the end, stop and say which (no substitute picture, ever).
- `voice/sNN_N.ogg` (NARRATOR) and `voice/sNN_C.ogg` (THE CALLER, on the phone), one per shot NN;
  `voice/items.json` holds the exact words. Never trim or time-stretch a line.
- Word times: faster-whisper on CPU: `/home/studio/kits/prochart-reels/asr/venv/bin/python -I
  /home/studio/kits/prochart-reels/tools/asr_words.py <model dir> <wav> <txt> <json>`, model dir =
  `/home/studio/kits/prochart-reels/asr/models/models--Systran--faster-whisper-large-v3/snapshots/*`.
  Captions use items.json words; ASR only for timing.
- Reusable engine: `/home/studio/cartoon-test/engine.py` + `template.html` (chunked Playwright → ffmpeg,
  BT.709), `/home/studio/cartoon-test/build_audio.py` (procedural music/SFX/limiter). Python:
  `/home/studio/kits/prochart-reels/venv-render/bin/python -I`. Matting if needed:
  `/home/studio/kits/dotcoin-common/tools/cutout.py`. Fonts: find bold condensed + bold rounded Latin fonts
  on the system or under /home/studio/kits/*/fonts (no downloads).

## Timeline
Shot NN shows pics/NN.png while line NN plays. Gaps: 0.15–0.35 s between lines, 0.6 s before 06 (the
caller's first words), 1.2 s of KNOCK before 13, 0.8 s before 19. Start: 0.0–1.0 s phone RING on shot 01
before line 01 (cold open, no logo). Ending: after line 21 hold the vote card 2.5 s.

## Picture treatment (the quality bar)
- Fit: scale each still to cover 1080×1920 (≈1.15×), high-quality Lanczos + a light unsharp
  mask. Total scale never above 1.40× native. Every frame sharp: no soft upscale blur.
- Camera life on EVERY shot (never a frozen frame): slow push-in or pull-out (1.00→1.06 of the fit), slow
  drift pan, eased; hard punch-in (1.0→1.12 in 4 frames) on shock beats (06, 09, 13, 17, 18); 2–4 frame
  micro-shake on RING/KNOCK/BZZT. Cuts on the line starts.
- Living layers (code-drawn, subtle, per shot): rain streaks on window shots (01, 02, 10, 21), neon flicker
  (01, 12), dust motes in light (03, 08), vibrating phone jitter (02, 16), lamp flicker (15), a soft
  vignette + film grain (2–3 %) on all.
- 2.5D parallax ONLY where the subject matte is clean (ISNet cutout, check on green): foreground moves
  4–12 px against the background; if any edge or hole would show, skip parallax on that shot.
- Flashback 03: slight warm desaturation + gentle paper texture, a soft white flash in and out.

## HUD (top, game-like, our own design)
A slim dark glass panel at the top (safe from IG's top UI: start at y=150): CASH $0 → rolls up to $10,000 on
line 09 (ka-ching) · TRUST (the caller) bar · HEAT (police) bar rising from 08 on · the clock 2:13 AM, jumping
to 2:23 AM on shot 13. Small red tag under it: «APT 4B · NIGHT 1». Brand yellow #FFC400 for highlights, red
#E0262B for danger. Appears at shot 05 (after the hook), stays to 20.

## Text on screen
- Captions: 1–3 words at a time, word by word, bold rounded, white with a thin dark outline + soft shadow,
  the current word in brand yellow; centered at ~y=1320; the caller's words in italic with a small 📞 icon.
- Comic sound words (big, slanted, white with black outline, pop + shake): RRRING (02), KNOCK KNOCK (13),
  BZZT (16), KA-CHING (09).
- Title card over shot 02 after the ring: «THE WRONG NUMBER» + «PART 1» (yellow), heavy condensed, 1.6 s.
- Case-file card after line 11 (2.2 s, a cream paper card with a paper-clip, inside a thin dark frame):
  «CASE FILE · THE HOOK» / «A stranger pays you a little first… so you'll trust him with a lot.»
- Vote card (19–21): split screen, top = 19.png «OPEN THE DOOR», bottom = 20.png «CALL THE COPS», each with
  a big heavy label; on 21 the line «YOU MAKE THE CALL» + «Comment OPEN or COPS» + «Part 2 follows the winning
  vote». Keep everything inside the IG safe area (x 60–1020, y 150–1650).

## Sound (sound design is where we beat them)
- Narrator: clean, upfront. The caller: telephone EQ (band-pass 300–3400 Hz, light saturation, faint line
  hiss) + a tiny room echo.
- Music: a dark, modern suspense bed (pulsing low synth, ticking clock from 10 to 13, tension riser into 13
  and into the vote), drops to near-silence on the KNOCK and on «Don't open the door», ducked −18 dB under voice.
- SFX on every event: rotary-phone bell RING (our brand sound, also a short ring at the very end), handset
  pickup click, floorboard creak, paper/envelope, cash ka-ching, KNOCK KNOCK (heavy wooden door), rain ambience
  in the apartment, smartphone buzz, whooshes on cuts, a heartbeat under 14–15, a sting on «Hale?».
- −14 LUFS, true peak ≤ −1 dBTP, no clipping, never silent.

## Cover
`out/cover.jpg`: pics/21.png (or the strongest shot), darkened bottom gradient, top small «MAKE THE CALL»,
big «THE WRONG NUMBER», huge yellow «PART 1», and a hook line «A phone that isn't plugged in just rang.»

## Self-review (must)
Render the sheet, look at every still: no blurry frames, no cropped faces, no text over faces, HUD readable,
captions in sync. Fix (max 3 rounds), then final render. Honest self-scores.

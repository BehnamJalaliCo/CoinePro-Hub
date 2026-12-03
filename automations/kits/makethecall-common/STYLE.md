# STYLE — «سبک سیوو» and our bar

## The reference: IG @saveo.house (owner's pick, 12-01)
237K followers on 20 posts; a reel at 16.4M views; bio «You take the money. The comments decide what
happens». Their episode (brand/saveo_reference.mp4, 2:54, 720×1280) analysed:
- A motion comic, NOT limb animation: rich detailed cartoon stills, a new still every 2–3 s (~50–60 cuts in
  3 min, ~40 illustrations + ~10 cards); a new picture for each new pose.
- Characters: white round heads, simple faces (big round eyes, brows do the acting), white cartoon hands;
  detailed gritty clothes and rooms. Night palettes (teal shadows + warm orange lights), plus bright cream
  paper cards for rhythm.
- Second-person narration («You took two million dollars off an airport carousel. By mistake.»).
- Serial parts with a vote in the comments; the next part shows the last vote's % result.
- Game HUD: cash counter, «he trusts you» bar, police bar, clock, location tag.
- Word-by-word captions; big comic sound words (KA-CHUNK, BZZT); «CASE FILE» / «RULE 2» paper cards.

## Our bar (above them)
1. **Life in every frame:** slow camera push/pull/drift on every still, punch-ins on shock beats, micro-shake
   on sounds; living layers (rain, neon flicker, dust, lamp flicker, phone vibration); 2.5D parallax only
   when the matte is clean; film grain + vignette. Never a frozen frame.
2. **Sharper pictures:** ChatGPT stills 941×1672 (9:16) or 1672×941 (16:9) → ≤1.15× to fit, Lanczos + light
   unsharp; never above 1.4× native.
3. **Sound design:** narrator upfront; phone voices with telephone EQ; a dark modern suspense score ducked
   −18 dB; SFX on every event; the red-phone RING as the brand sound; −14 LUFS, TP ≤ −1 dBTP.
4. **Typography:** captions 1–3 words, bold rounded, white + thin dark outline, current word brand yellow;
   heavy condensed titles; everything inside the IG safe area (x 60–1020, y 150–1650 on 1080×1920).
5. **Consistency:** every picture is made with the main character sheet (and the cast sheets) attached;
   reject any picture with a wrong face, broken hands or readable/garbled text.
6. **Real cases:** «case file» cards with true, checkable facts (law, money, how scams work).

## Picture prompt rules (ChatGPT)
Always send the STYLE block + the place + the shot; attach brand/character_sheet_main.png (+ cast sheets).
**Props (owner 2026-12-03: Dex held a burger in 18 of his 21 Long 01 shots — «fine in one scene, not everywhere»):**
- A prop appears ONLY in a shot whose PICTURE line names it (and only in the named hand/place). A character's look
  (CAST block, CAST.md) is face, hair and clothes ONLY: never a habit or a prop in it («always eating», «holding a
  coffee», «carries keys»): every look line is pasted into every shot of that character, so a prop in it is a prop
  in every picture. A signature prop (the red phone, Kovac's clipboard) is named in the shots that need it.
- The PROPS sentence of PROMPT_STYLE.txt is in every picture prompt (hands empty unless the shot names an object;
  never copy an object from a sheet).
- **Character sheets are made with EMPTY HANDS** (turnaround + expressions; any signature prop only as a separate
  small object on the side, never in a hand). The cause in Long 01: the DEX sheet (`characters/c1.png`, file
  438a5f28…) has a half-eaten burger in all four turnaround poses + his look said «always eating something»; the
  RIOS sheet holds a coffee cup and the KOVAC sheet a clipboard + keys in the turnaround. Until those sheets are
  remade (characters/SHEETS.md), every prompt that attaches them carries the PROPS sentence.
- Names in PICTURE lines in CAPITALS (DEX, not Dex): the prompt builder attaches a sheet only for a named
  character; Long 01 shot 017 wrote «Dex grabbing your arm» and got an off-model Dex without his beanie.
- The editor checks props and continuity shot by shot (the CONTINUITY pass in README «Crew»): who is in the shot,
  wardrobe as the sheet, what each hand holds vs the PICTURE line, the place and its light vs the last shot.
«No text, no letters, no numbers, no logos, no watermark». Vertical 9:16 for reels/shorts, wide 16:9 for
YouTube long. Lighting: cinematic but always readable on a phone, a strong warm key light, never murky.

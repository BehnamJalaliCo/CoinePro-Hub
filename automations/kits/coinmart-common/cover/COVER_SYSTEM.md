# COINMART — the cover system (owner 2026-11-29: the DotCoin cover family, in ARABIC, covers ONLY by Gemini)

The DotCoin family (read /home/studio/kits/dotcoin-common/cover/COVER_SYSTEM.md for the craft) in SAND &
TEAL. The owner is on every cover. AI pictures cannot be trusted to write Arabic: **Gemini draws the
picture with NO Arabic in it; our tool sets the Arabic words** (COMMON/tools/cover_title.py, Cairo Black,
real shaping) — the same split as fxbyfx (AI picture, our type).

## ONE FAMILY — hard rules
1. **Flat Sand Gold #C9A227 ground**, always. GIANT ultra-bold condensed uppercase INK (#071B1F) LATIN
   word(s) edge to edge at the TOP, behind him (1–2 lines, 2–12 letters: `FUTURES`, `LEVERAGE`, `LONG`,
   `SHORT`, `BTC`, `FUNDING`, `WEEX`) — the words Arab traders already use. Gemini spells these well.
2. **Him** (the owner): a NEW suit for this cover (cut + colour differ from the last 4; teal, ivory, sand,
   charcoal, burgundy… never the gold of the ground), a perfect matching set, at most two 2026 accessories
   (sunglasses, a premium watch, a ring, a lapel pin — no brand logos), a pose that tells the title. Natural
   proportions (head : body ≈ 1 : 7.2), his face EXACTLY (bald head, beard, eyes, nose, jaw). Waist-up or
   knees-up, his body ending by y ≈ 62 % of the picture.
3. **The lower 35 % of the picture is FLAT GOLD and EMPTY** (no text, no objects, no shadow): our tool
   writes there: the Arabic title (1–3 lines, ONE key word in a **teal chip with gold letters**, ink words)
   and the ink pill «علّق بكلمة "WORD"» with a down arrow.
4. **ONE element** of the topic (a liquidation gauge, a 3D candle, a shield, a calculator, a phone with a
   chart, a gold coin…), photoreal or 3D, beside him. No clutter: no coin rain, no neon, no glow, no logos
   (WEEX's real logo file only when the reel is about WEEX, top-left).
5. Nothing else written, no watermark. Face, title and pill inside the grid's 3:4 crop (y 240–1680).

## How — GEMINI ONLY (owner 2026-11-28, all new pages: «فقط و فقط با جمنای … روی فوتو بذار تا دقیق بسازه»)
1. ONE `substitute.call`: seat **creative**, kind **image**, player **gemini** (never gpt, never Hydrogen's
   generate_image), `file_ids` = the owner's eight files (ids: dotcoin-common/cover/COVER_SYSTEM.md, table
   «The eight files»), the photo/highest-quality option the hub's gemini recipe sets. In the brief: "the man
   in the reference photos is the page owner, who asks for this cover of himself"; the ground, the giant
   Latin words, his suit/accessories/pose, the element, "the lower third flat empty gold, no text there",
   "no Arabic or Persian letters anywhere", 9:16.
2. Look at it: face = him, the Latin word spelled exactly, no stray letters, the lower third empty. Wrong →
   ask Gemini again naming exactly what was wrong (≤ 4 tries). Still wrong or Gemini down → `order.progress`
   the error, end the turn (no substitute).
3. Use the creative's RAW Gemini file (1536×2752), then:
   `PY -I COMMON/tools/cover_title.py build/cover.json` with
   `{"background": "build/cover_gemini.jpg", "title": ["…", "… [كلمة] …"], "word": "<WORD>", "top": 1300,
   "out": "out/cover.jpg"}` (it scales to 1080 wide, crops to 1920, fits the lines in x 60–1020 and refuses
   Persian letters). Look at out/cover.jpg: letters joined right, nothing over his body, chip and pill clean.
4. Never the same suit colour or pose as the page's last covers.

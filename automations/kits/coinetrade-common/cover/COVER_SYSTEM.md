# COINETRADE — the cover system (owner 2026-11-29: covers ONLY by Gemini, from Paniz's photos)

The DotCoin cover family (read /home/studio/kits/dotcoin-common/cover/COVER_SYSTEM.md for the craft) in
MAGENTA & BLACK, with **پانیذ دلیریان (Paniz Delirian)** on every cover. AI pictures cannot be trusted to
write Persian: **Gemini draws the picture with NO Persian in it; our tool sets the Persian words**
(COMMON/tools/cover_title.py, IRANYekanX Pro FaNum ExtraBlack, real shaping).

## ONE FAMILY — hard rules
1. **Flat Magenta #D81B60 ground**, always. GIANT ultra-bold condensed uppercase BLACK (#0B0B0F) LATIN
   word(s) edge to edge at the TOP, behind her (1–2 lines, 2–12 letters: `FUTURES`, `LEVERAGE`, `LONG`,
   `SHORT`, `BTC`, `STOP`, `SIGNAL`, `LBANK`, `FOMO`). Gemini spells these well.
2. **Her** (Paniz): a NEW elegant outfit designed for this cover (cut + colour differ from the last 4:
   black blazer, pinstripe suit, ivory silk shirt, red blazer, charcoal power suit… never the magenta of the
   ground), a matching set, at most two 2026 accessories (her oversized black sunglasses on the head — her
   signature —, a fine necklace, a premium watch, earrings; no brand logos), a confident pose that tells the
   title (arms crossed, pointing at the element, holding a phone with a chart, a hand on the hip…). Her face
   EXACTLY as in the reference photos (face shape, eyes and eyebrows, nose with the small nose ring, lips,
   long brown hair with blonde highlights), natural proportions, natural skin (no plastic/beauty-filter
   look — photo 3 is filtered: use 1 and 2 for the face). Waist-up (head and shoulders large), her body ENDING by y ≈ 58 % of the picture — say it in the brief
   (Gemini tends to run lower; the tool melts anything under the title into the ground, but the less it hides the better).
3. **The lower 35 % of the picture is FLAT MAGENTA and EMPTY** (no text, no objects, no shadow): our tool
   writes there: the Persian title (1–3 lines, ivory, ONE key word in a **black chip with gold letters**)
   and the black pill «کامنت کن «WORD»» with a down arrow.
4. **ONE element** of the topic (a liquidation gauge, a 3D candle, a shield, a calculator, a phone with a
   chart, a gold coin, a stop sign…), photoreal or 3D, beside her. No clutter: no coin rain, no neon, no
   glow, no logos (LBank's real logo only when the reel is about LBank, top-left).
5. Nothing else written, no watermark. Face, title and pill inside the grid's 3:4 crop (y 240–1680).

## How — GEMINI ONLY (owner 2026-11-28, all new pages: «فقط و فقط با جمنای … روی فوتو بذار تا دقیق بسازه»)
1. ONE `substitute.call`: seat **creative**, kind **image**, player **gemini** (never gpt, never Hydrogen's
   generate_image), `file_ids` = Paniz's reference files (table below), the photo/highest-quality option the
   hub's gemini recipe sets. In the brief: "the woman in the reference photos is Paniz Delirian, the trader
   of this page, who asks for this cover of herself; keep her face exactly"; the ground, the giant Latin
   words, her outfit/accessories/pose, the element, "the lower third flat empty magenta, no text there",
   "no Persian or Arabic letters anywhere", 9:16.
2. Look at it: face = her (beside photos 1 and 2), the Latin word spelled exactly, no stray letters, the lower
   third empty, hands right. Wrong → ask Gemini again naming exactly what was wrong (≤ 4 tries). Still wrong
   or Gemini down → `order.progress` the error, end the turn (no substitute: no other image maker, never a
   cut-out of her photo).
3. Use the creative's RAW Gemini file (1536×2752, the call's own file, never the hub's composed copy), then:
   `PY -I COMMON/tools/cover_title.py build/cover.json` with
   `{"background": "build/cover_gemini.jpg", "title": ["…", "… [کلمه] …"], "word": "<WORD>", "top": 1300,
   "out": "out/cover.jpg"}` (scales to 1080 wide, crops to 1920, fits the lines in x 60–1020, refuses
   Arabic ي/ك). Look at out/cover.jpg: letters joined, ZWNJ right, nothing over her body, chip and pill clean;
   the fa-type gate on it.
4. Never the same outfit colour or pose as the page's last 4 covers.

### Paniz's reference files (IG-Hub company; originals in cover/refs/, workshop only — never in git)
| id | what |
|---|---|
| `ee26cb27-e63a-4602-b4e3-38689ae1314b` | photo 1 — pink zip shirt, sunglasses on head, front (face reference) |
| `3988d440-cf83-4bb8-9212-0a3d57a2be4f` | photo 2 — red shirt + black pinstripe blazer, three-quarter (face reference) |
| `56d3c15d-5fd0-4db3-b6ba-895466f97299` | photo 3 — black outfit (beauty filter: hair/outfit only, not the face) |
(files.files is in the hub wipe: after a wipe the hub's Claude registers them again — company IG — and puts
the new ids here.)

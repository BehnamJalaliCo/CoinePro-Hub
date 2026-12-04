# Character sheets — the rule and the remake plan (2026-12-03)

## The rule
A sheet is the character's FACE, HAIR and CLOTHES, nothing else: a turnaround (front, 3/4, side, back) with
**EMPTY, relaxed hands** + 6 expressions (head and shoulders). A signature prop may stand as a small separate object
at the side of the sheet, never in a hand. The look line (CAST.md, a script's CAST block) holds no prop or habit.
Why: every picture call attaches the sheets of the characters it names, and ChatGPT copies what a sheet's hands hold
into every picture. Long 01: the DEX sheet `c1.png` (hub file `438a5f28-a1e6-4202-844c-d9c45a050ad7`) holds a
half-eaten burger in all four turnaround poses and his look said «always eating something» → a burger (or hot dog)
in 18 of his 21 shots, even as a child on a bike (shot 012) and at the bank counter (shot 050).

## The sheets (hub files, company IG) — ⟨2026-12-04⟩ all remade with empty hands (the daily long's SHEET GATE)
| who | file id now | was | in the hands |
|---|---|---|---|
| DEX | ff84f47e-5945-4c67-ab3d-5bc604eb2408 (v2, CR-2428, 12-04) | 438a5f28-a1e6-4202-844c-d9c45a050ad7 (`c1.png`: a burger, all 4 poses) | empty |
| AGENT RIOS | 106e4b72-6257-4541-9e7a-98f6bb3111c6 (v2, CR-2429, 12-04) | b19d3afa-1955-443b-8b46-d5a489325aa3 (`c4.png`: a coffee cup) | empty |
| MRS. KOVAC | 1aac0940-d422-47ea-9ed2-203d699fa694 (v2, CR-2430, 12-04) | 35ea19f4-ac08-42eb-b0a9-01ed8f2cce50 (`c2.png`: clipboard + keys) | empty |
| VICTOR LANE | c286d1a1-4671-4db2-8605-fa14a7c5eaf9 (`c3.png`) | — | clean (the ring is part of him) |
| YOU | 720d78c9-0ae9-43c1-aa7c-df657cb39b2e (`brand/character_sheet_main.png`) | — | — (the red phone is a separate hand study) |
The old ids are never attached again. THE SHEET GATE (makethecall-long tools/pics.py): a CAST.md row whose id cell says
«SHEET HOLDS …» / «sheet holds …» stops every prompt of a shot naming that character until its sheet is remade.

## The remake (one ChatGPT call per sheet; the long session that first needs the character does it, step 4)
`substitute.call`: seat **creative**, kind **image**, placement **banner**, player **gpt**, `file_ids` = the main sheet
`720d78c9-0ae9-43c1-aa7c-df657cb39b2e` first, then the OLD sheet of that character (for the face and clothes).
`pics.py sent sheet:<NAME> <CR-ref>` (it counts in the day's budget). Prompt (DEX; the same with the other look):

> KIT/PROMPT_STYLE.txt, then: «A clean CHARACTER SHEET of DEX on a plain light-grey background, exactly the same
> character, face, hair, beanie and clothes as the attached DEX sheet, drawn in the style of the first sheet: a
> turnaround (front, three-quarter, side, back), full body, standing relaxed, BOTH HANDS EMPTY and open at his sides
> — no food, no drink, no object in any hand or anywhere on the sheet; plus six head-and-shoulders expressions
> (neutral, grin, smirk, shocked, scared, angry). DEX: curly black hair under a red beanie, red-and-black flannel
> over a yellow tee, ripped jeans, white sneakers, a big gap-toothed grin. No text, no labels, no letters.»

LOOK at it: same face as the old sheet, nothing in the hands, no text. Good → register it as a company file the way
the old ones were (the long session: the creative's own file id is the new sheet's id; the hub way:
`COMMON/tools/hub_refs.py` inside coinepro-hq-api-1, stdin `[{"name": "dex_sheet_v2", "b64": …}]` → file id),
then replace the id in KIT/series/CAST.md (long) and KIT_EP/series/CAST.md and drop the «(sheet holds …)» note.
Never two DEX sheets in one call: the old id leaves CAST.md the moment the new one is in.

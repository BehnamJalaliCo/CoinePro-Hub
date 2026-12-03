# CHARACTERS

## YOU — the main character (every episode)
White smooth round head (no skin colour, no nose), big round eyes with small black pupils, thick black
eyebrows (a raised one = his smirk), messy dark-brown hair, dark olive bomber jacket (sleeve pocket with a
zip), black hoodie with drawstrings, dark jeans, white sneakers, white cartoon hands. Carries the RED rotary
phone (handset + coiled cord). Sheet: `brand/character_sheet_main.png` (turnaround, 6 expressions, 4 hands).
Avatar: `brand/avatar_centered_1024.png`. He is the viewer: never named, always «you».

## Long 01 cast (sheets in `characters/`, made 12-01 from the main sheet)
| who | look | voice (Gemini TTS) |
|---|---|---|
| DEX (best friend) | red beanie over curly black hair, red-black flannel over a yellow tee, ripped jeans, gap-toothed grin (food ONLY when a shot names it; his sheet c1 shows a burger: the PROPS sentence keeps it out) | Puck |
| MRS. KOVAC (storage manager) | grey bun, cat-eye glasses on a chain, mustard cardigan (clipboard/keys only when a shot names them; her sheet holds both) | Gacrux |
| VICTOR LANE (the money's owner) | tall, slicked silver hair, scar across one eyebrow, charcoal three-piece suit, gold signet ring; calm, polite, scary | Algenib |
| AGENT RIOS (federal agent) | dark low ponytail, navy windbreaker (no letters), badge on belt, tired sharp eyes (the coffee cup only when a shot names it; her sheet holds one) | Kore |
| TELLER (bank) | neat bob, behind glass | Leda |

## S1E1 cast
- The CALLER (unseen, phone voice): Algenib with telephone EQ.
- The old flea-market seller (grey bun, knitted shawl) and the man at the door (long wet trench coat,
  wide-brim hat, face in shadow).

## Voices
- NARRATOR: **Orus** (calm, deep, cinematic, second person). One fixed narrator = the brand voice. The narrator never
  plays a character (S1E2's caller in Orus + a phone filter did not sound like a crying man).
- Each character keeps ONE voice for life (Long 01 Part 2: Dex = Puck again). A new character's voice by its age and
  temper from Gemini's prebuilt voices (traits as Google gives them): excitable **Fenrir**, upbeat **Puck** /
  **Laomedeia**, lively **Sadachbia**, youthful **Leda**, bright **Zephyr** / **Autonoe**, firm **Kore** / **Alnilam**,
  gravelly **Algenib**, mature **Gacrux**, smooth **Algieba** / **Despina**, breathy **Enceladus**, soft **Achernar**,
  gentle **Vindemiatrix**, warm **Sulafat**, casual **Zubenelgenubi**, even **Schedar**, forward **Pulcherrima**.
  A child or a woman never gets a deep male voice, a villain never the brightest one. Write it into CAST.md.
- ⟨2026-12-03⟩ the page lock is off: until 12-03 the hub forced EVERY `speech.make` of the makethecalls flows to Orus
  (growth.connections instagram `config.voices.makethecalls = "Orus"`, routes/speech.py page_voice), so a cast voice
  asked by a session was silently replaced. That entry was removed; the narrator stays Orus by this kit's rule.

## Voice acting (owner 2026-12-03: lines must carry emotion — angry, scared, laughing, whispering, crying)
**The method that works (tested 12-03 through the hub's own Gemini TTS path, 34 takes, each ASR'd and measured for
pitch/energy/voicing):** the emotion goes in the FULL director form AROUND the line — never inside the line, never in
`style`:
```
# AUDIO PROFILE
<WHO, a few words>, a voice in an animated thriller series.
## THE SCENE
<the scene in one short sentence>
### DIRECTOR'S NOTES
Style: <how the line is played>. Say ONLY the words of the transcript, exactly as written; add no words and never read these notes.
#### TRANSCRIPT
<the exact line>
```
- `speech.make`: `text_fa` = this form (≤ 470 characters in all: a longer text is split at its lines and the notes
  would be read), `style` = "" ALWAYS, `voice` = the character's voice. `items.json` keeps only the bare line (the
  ASR check compares with it). Hub-side: COMMON/tools/voice_make.py, items with `who`, `scene`, `emotion`.
- Evidence (12-03, scratch takes): the full form — 10 takes, no note ever read aloud, 1 ad-lib («Oh my God» before a
  laughing line: the ASR check catches it → make it again); the colour is measurable: a whisper (voiced frames 194 →
  31 for the same line), crying (median pitch 202 → 340 Hz, energy spread 6.9 → 9.9 dB), icy menace (3.4 → 4.6 s,
  slower and quieter), «holding back tears» (3.8 → 5.6 s), a narrator «tense and low» (140 → 127 Hz, narrower range).
- What FAILED (never use): «Say this furious…: <line>» — the instruction read aloud in 4 of 4 takes; the short form
  (only ### DIRECTOR'S NOTES + #### TRANSCRIPT) read its notes aloud in 1 of 6 («Director's notes. Terrified…»);
  the tag «[whispering] <line>» was read aloud («Whispering. Someone is…»; «[angry]», «[crying]», «[laughing]» were
  not, but are unreliable); the hub's `style` (it becomes «Read the following Persian text aloud, in this manner: …»).
- The voice quota: 34 takes in ~15 minutes on 12-03 ended in «quota» for the last 2, and a call 10 minutes later went
  through: a per-minute limit, not the day's. Space the calls (one line at a time, as the steps say); a «quota»
  answer = wait a few minutes and ask again, never a substitute voice.
- Write each character line's emotion in NOTES.md before the voices (the director's performance note): a scene's
  need in plain words — «terrified, a breathy whisper», «laughing with disbelief, words bubbling through the
  laughter», «icy calm menace, almost gentle», «holding back tears, voice cracking», «shouting in panic, out of
  breath», «sarcastic, dry». The narrator gets notes too (tense and low on a threat, quicker on a chase, a beat of
  silence before a reveal) but stays the calm brand voice.
- LISTEN-check (the voice director signs): ASR = exactly the line; the emotion is there (a whisper has almost no
  voiced frames; a shout/laugh has a wider pitch range and louder peaks than the same voice's plain read); nothing
  of the notes spoken; voice_clean CUT/REMAKE. A flat take on an emotional line is made again (≤ 2 more tries, then
  rewrite the line so the words carry the feeling).

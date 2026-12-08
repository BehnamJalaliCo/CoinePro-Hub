# Don't Call Zero — SOUND BIBLE (sound department: voice director, sound designer, music supervisor)
v1 · 2026-12-08 · owner's orders 12-08: «speech much more natural, like a real film/TV drama» and «film-grade sound,
exactly like a movie or series». Read with the kit's STEP 0 canon (DECISIONS, STYLE_BIBLE, CAST, STORYBOARD_SPEC) and the
craft book `automations/kits/_craft/CARTOON_DRAMA_CRAFT.md` §3. Where this file is stricter or newer, it wins for this
series; anything that conflicts with an owner decision stops the work (README step 0).

Every shot block carries **MUSIC / AMBIENCE / FOLEY / MIX** (STORYBOARD_SPEC «SOUND»); reel 1's 30 blocks are filled
(`storyboards/ep01-reel01.md`). The demo of shots 01–12 is in `sound/demo/` (§11).

---------------------------------------------------------------------------------------------------------------------

## 1. The sound of the series in one paragraph
A quiet, dry, close world. The audience leans in. Rooms hum, the desert breathes, machines tick, and a phone buzzes.
Dialogue is always on top and never sounds read. Score is rare, low and original. It comes in late and goes out early,
and it never explains a feeling the actors already carry. The loudest moment of an episode is often a silence after a
sound: the clock stopping, a washer ending its cycle, the riser cut at the last frame. That is the Breaking Bad /
Better Call Saul DNA we take. Their music, themes and sounds are never copied (§9).

## 2. Music philosophy
- **Silence first.** A scene starts with NO score. Music has to earn its entry. Ask: does the picture plus the voice
  already carry it? If yes, no music.
- **Late in, early out.** A cue enters after the moment has started, on a look, a snap zoom or a word. It leaves
  before the scene ends, so the next scene starts clean. A scene change is a hard music cut with a 20 ms release,
  never a fade across two places.
- **Never under a tense beat that silence can carry.** Threats, lies, deletions and the first steel all play in
  room tone (STYLE_BIBLE «tension in silence»).
- **Never on a word.** A sting answers a word (+0.05 s after it). It never lands on top of one.
- **Low and narrow.** Cues live from 30 Hz to about 2.5 kHz, below the voice's presence band (2–5 kHz). That way they
  never mask a consonant, even on a phone speaker.
- **Few instruments, all ours:** bowed low strings (cello-like), a dry baritone/nylon guitar, a sub-bass pulse, a
  filtered riser, a glassy ping. No drum kit, no choir, no "epic trailer" hits, no needle-drops.
- **Per reel:** about 6–8 short cues, and about two-thirds of the running time without score. Reel 1 has 8 cues,
  ~32 s of score and ~58 s without.

### Cue types (the vocabulary used in the MUSIC field)
| cue | what it is | when | how it ends |
|---|---|---|---|
| **DRONE** | one sustained low bowed note (D), pp→mp, slow bow changes | dread that grows; consequence sinking in (reel 1: from «خانواده», shots 18–20) | hard cut on the scene change |
| **PULSE** | a soft sub heartbeat, 90–110 bpm, may accelerate | action, panic, a chase, a clock running out (28–29) | cut to silence, or into the riser |
| **STINGER** | a short accent after a reveal: low fall (Gray), glassy ping (small reveal), sub hit (cold-open end) | a name, an object, a face lands (12, 25, 05) | 1–3 s natural tail, never cut |
| **RISER** | filtered noise and strings rising over 3–6 s | into the title, a decision, the vote, the end card | hard cut to SILENCE on the last frame |
| **THEME** | Zero's theme «THE DIAL» (§3), partial or full | Zero's intelligence, his choice | its last note rings out, or it is cut by the riser |
| **FAMILY** | a warm two-note guitar figure (A3→F3), one more note when love hurts | home, Eva, Ryan, Maya | drops out before a lie and returns after it |
| **BRAND** | the flip-phone buzz (a sound, not music) | first sound of a reel, the title, the end | the buzz's own decay |

## 3. Zero's theme — «THE DIAL»
- **Four notes: D – F – E – B♭.** Up a minor third (the clever man), down a half step (the doubt), then down a
  tritone (the fall). Slow, rubato, each note held ~1 s. The rhythm is the cadence of a number being dialled: two
  notes, a hesitation, two notes.
- **It grows with him. The audience never hears it whole before he has earned it.**
  - Notes 1–2 («SEED», reel 1 shot 08): he finds the pattern. Low bowed synth over a sub.
  - Notes 1–3 («COPY», shot 24): he kept a copy. A low pulse-synth, cold.
  - All four, for the first time (shot 29): «به کی زنگ بزنم؟». Low strings over the pulse and the riser.
  - Meek-season colour: a solo nylon/baritone guitar, dry. Steel-season colour: low strings and a sub pulse.
    Late-season colour: the same four notes, slower, a half step lower (the cost).
- **GRAY's motif:** a low minor-second fall (D→C♯), «the slice that is missing». Bowed, no vibrato, with a sub thump.
  It is only ever a sting or a drone; Gray never gets a melody (he never hurries).
- **ELLIS, the law:** no theme at all. The law sounds like rooms (fluorescent hum, HVAC, a clock). Dramatic
  structure, not a motif, makes him dangerous.
- **FAMILY figure:** two notes A3→F3 on a warm guitar. It rises one note (C4) when love cuts ("you're my hero").
- All motifs are composed here and built procedurally (§9). None is derived from any existing theme.

## 4. Silence rules (the most important section)
1. **The cold open plays with NO score** (reel 1: 0–23 s). Only room tone, the phone buzz, breaths and one sub hit.
2. **"Silence" is never digital silence.** Room tone always holds (the craft's "no silence > 0.6 s in the first
   minute" counts room tone as sound). A true 0 only happens on purpose, at the end card's last frame.
3. **The pause before a key word** is 0.6–1.0 s of room tone, with nothing on top. Examples: «دیدم», Zero after
   «الیس», the lie «می‌رسیم».
4. **A sound that stops is an event.** Place it as an event: the clock stops on the deletion (15), a washer ends
   its cycle before the first steel (27), the riser is cut at 90.0.
5. **Threat = quieter.** Under a threat, the room dips (walla −6 dB) and the music is out. Never lift a whisper.
6. **After a sting, let the room breathe** for at least 1 s before the next line.

## 5. Dialogue — natural like a real drama (voice director)
### 5.1 Casting (owner 12-08)
**ZERO = Algieba** (audition `voices/auditions/r2-ZERO-3-Algieba.mp3`). **GRAY is recast:** the two auditions are in
`voices/auditions/R3_SHEET.md`, and the recommendation is **Sadaltager**. Everything else follows `voices/CASTING.md`.
Engine: gemini-3.8-flash-tts only. One model per scene and per video. Never a fallback model inside a scene.

### 5.2 How a scene is voiced — multi-speaker first (tested 12-08, §11)
- **Two-person dialogue = ONE multi-speaker call per scene (or per two-person slice).** Each speaker has their own
  prebuilt voice. The model hears the whole exchange, so each turn answers the last one's tone.
  - **Request shape (gemini-3.8-flash-tts, generateContent):** each turn is a separate text part, with
    `speechMetadata: {speaker, style}`. `speechConfig.multiSpeakerVoiceConfig.speakerVoiceConfigs` maps each name to
    a voice.
  - **Limits:** 3.8 REFUSES a system instruction, and refuses a part without a speaker. There are at most 2 speakers
    per call.
  - **Where the direction goes:** in each turn's short `style`. Put the scene plus the delivery in ≤ 25 words, for
    example: "police interview room; a big folksy cop at a natural brisk conversational pace, savouring, then
    teasing". The style is never read aloud: 0 of 6 multi takes read a note.
- **Pace is set by the style.** Take 1 with no pace words ran 27 s for 15 s of script: real dramatic pauses, but
  3.5 s gaps. Take 2 used "natural brisk conversational pace … he answers at once" and ran 17.4 s. Always write the
  pace into the style.
- **The partner's energy leaks.** In take 1, Zero rose to Boris's volume (−15.9 dB, 129 Hz). Take 2's style said
  "stays QUIET … never matches his volume", which brought him 5 dB under Boris. Always state the contrast.
- **Inline vocal tags (Google-documented; keep them in English inside the Persian line):** `<breath>`, `<exhales>`,
  `<sigh>`, `<short pause>`, `<long pause>`, `<chuckle>`, `<laugh>`, `<whispering>`, `<gasp>`, `<sob>`…
  - Use 1–2 per line at most. 0 of 16 takes read a tag aloud, and the breaths are real audible breaths.
  - `<long pause>` can render 3.5 s. Use it only where the line can lose time in the edit, or use `<short pause>`.
  - Listener reactions go in pipes inside the active turn (`|hmm|`). These are the docs' overlap tool and are not
    tested yet; ASR must check them.
- **V.O. (Zero's inner voice) = one line per call**, full craft-§3 director form, `style` empty. Dry and close, never
  with room reverb.
- **Three or more speakers:** split into two-speaker calls by who answers whom. Never make one character's lines in a
  scene across two different voices or models.
- **The hub path:** today the egress (`services/egress/src/hq_egress/voice_out.py`) sends only one prebuilt voice. The
  12-08 multi-speaker takes were a LAB call made from the worker (`tools/sound-demo/speak2.py`; the key only in the
  header, never printed). Production needs an egress `speakers` field: a small change, proposed to the owner (§12).

### 5.3 From take to track (the edit)
1. Decode with the WAV-header-double fix (`tools/voice-audition/decode.py`). Keep ONLY the `data` chunk; the C2PA
   chunk is never audio.
2. ASR every take (faster-whisper `small`, fa). Every word in order, no read note, no repeat. Otherwise remake. The
   whole scene is remade (one call), never one turn with the single-line engine.
3. Cut the take into turns at the quietest 10 ms frame between them (`measure.py`). Then cut each turn to its speech
   (first frame > −50 dBFS − 60 ms … last + 80 ms, inside a silent window), remove DC, and apply 10/50 ms
   raised-cosine fades (`pieces.py`). The crackle gates are: burst scan = [] and edge step = 0. Never cut into a
   tail burst (craft «zap»).
4. The character chain (CASTING §2), then the scene's space (ROOM in the interview room, a bigger room in the
   laundromat, none for V.O.).
5. Level per TAKE, not per line. The whole scene's speech is set to the dialogue target. A whisper stays a whisper.
6. Place each turn on the picture with the editor's gaps (0.25–0.6 s, longer only for a written beat). J/L cuts are
   named in the shot block.

### 5.4 Overlaps and interruptions (owner 12-08; a deliberate exception to the craft's "never two voices over each other")
- Only where the script or the take has a reaction: a chuckle under the other's breath, a backchannel `|hmm|`, an
  interruption written with «—». Never two full lines at once.
- Overlap ≤ 0.3 s on words, ≤ 0.6 s on breaths and laughs. Both turns must pass ASR on their own BEFORE they are
  overlapped.
- Reel 1 has one overlap: Boris's chuckle under Zero's breath (shots 09→10).

### 5.5 Acting notes that work (measured on 12-08's takes)
- "very quiet, low and still; cold menace" gives Zero 84 Hz with a narrow 66–96 Hz range at −21 dB: still and close.
  Keep it.
- "patient teacher … dry amusement" plus "never matches his volume" gives 110 Hz at −19.7 dB, 5 dB under Boris.
- Single-line generation drifts per line. The same Ellis read at 101 / 178 / 133 Hz across his three single calls,
  against 99 / 124 Hz inside the multi take. This is the main reason multi wins (§11).

## 6. Ambience — one bed per location (library plan)
Rules:
- A bed plays only while its place is on screen.
- It fades over 0.6 s, or hard-cuts with a hit (with a 20 ms release).
- It sits about −30 dB under dialogue and ducks −6 dB under speech.
- Stereo is wide (decorrelated) for beds, centre for dialogue.
- There is never one bed under a whole video.

| location | layers (all present in every scene there) | level notes | built from (now → later) |
|---|---|---|---|
| **INTERVIEW ROOM** (TRAIL, night) | fluorescent ballast hum (120 Hz + harmonics, gated hiss), HVAC air, a faint tick of the steel table settling | the hum swells 2 dB in pauses; it cuts with the sub hit | synthesised (demo) → keep synthesised |
| **AGUA LIMPIA dawn / DESERT** | wind with slow gusts, low freight rumble, a distant train horn chord, a hawk once per episode max | the horn always far (heavy space, ≤ −10 dB under V.O.) | synthesised; later: a CC0/Sonniss desert-wind recording |
| **BANK BACK OFFICE 6 a.m.** | half the tubes, HVAC, a far vacuum cleaner, the wall clock | the clock is the bank's score | synthesised |
| **BANK 9 a.m.** | all tubes, office walla (no words), far desk phones, a printer, the clock | walla −3/−6 dB under threats | synthesised walla; later: CC0 office room tone (no intelligible speech, ever) |
| **BANK PARKING LOT noon** | cicadas, distant highway, heat hiss, a car door far | — | Sonniss/CC0 cicadas; synthesised highway |
| **SUNDAY TABLE CAFÉ** | warm room tone, espresso hiss, soft crockery, door bell, diesel trucks idling outside the glass | pleasant on purpose; NO radio/music in the café, ever | synthesised + CC0 crockery |
| **ZERO'S KITCHEN** (dusk/night) | fridge hum, a pot simmering, the wall clock, faint crickets outside | the clock louder before a lie | synthesised + CC0 crickets |
| **ZERO'S GARAGE** | the bare bulb's buzz, crickets, distant highway | — | synthesised |
| **LAUNDROMAT** (24 h, old highway) | washer drums rumbling, flickering tubes, sodium street-lamp hum, distant highway, a dryer's tumble | a washer ENDS its cycle = an event | synthesised drums/tubes; CC0 washer buzzer |
| **ZERO'S CAR** (night) | interior hush (low, close), sodium hum outside, crickets, a truck passing far | the closest, driest space of the series | synthesised |
| **NIGHT EXTERIOR / DESERT NIGHT** | crickets, a far coyote at most once a season, wind, distant highway | — | CC0 crickets; synthesised wind |

## 7. Foley — the library plan
Every on-screen event that makes a sound gets one (craft). Names and seconds go in the FOLEY field.
| sound | the series' version | built from |
|---|---|---|
| **the flip-phone buzz** (BRAND) | a 172 Hz motor tone with a rattle on whatever it lies on (steel, wood, dashboard) and a plastic crinkle in the evidence bag; 2 pulses × 0.42 s; the TITLE version one octave down through a 3 s reverb | synthesised (`mix.py phone_buzz`), the series' own sonic logo |
| handcuffs | a chain tap on steel; ratchet clicks when cuffed | synthesised tap; later: Sonniss/CC0 cuff ratchet |
| paper / folders / cards | rustle, a page turn, a card on a table | synthesised; later: CC0 paper set |
| footsteps | carpet tiles (bank), asphalt (lot), linoleum (laundromat), gravel (desert) | Sonniss/CC0 per surface |
| car doors / keys / engine | door clunk, key in ignition, idle | Sonniss/CC0 |
| keyboard / monitor / USB | taps, a loud key click, a stand squeak, a plug click | synthesised |
| clocks / machines | wall clock tick-tock, washer buzzer, printer | synthesised |
| clothes | jacket rustle on a hug or rise | CC0 cloth |
| body | breaths, chuckles and sighs come FROM THE VOICE TAKES (inline tags), never pasted in | the TTS take |
Rule: no sound of violence in the first 7 s, and no graphic sounds anywhere (STYLE_BIBLE). Off-screen events are heard
through reactions.

## 8. Mix and loudness standard
- **Stems:** DX (dialogue), MX (music), AMB (beds), FX (foley + design). Every stem is kept per episode, so a cue can be
  muted or replaced without touching the voices.
- **Dialogue on top:** during speech the dialogue sits ≥ 15 dB over everything else. ≥ 10 dB is allowed only under
  a deliberate title or sting. The demo's minimum is 9.8 dB, under the title's brand sound and wind; every other line
  is 18–35 dB.
- **Ducking:**
  - music −18 dB under any speech (80 ms attack, 350 ms release);
  - beds −6 dB under speech;
  - story-critical foley (the buzz) is placed in the gaps, or −10 dB under the words.
- **Dialogue target:** speech frames at −20 dBFS RMS before the master, per take. The scene offsets are deliberate:
  the cold open −1.5 dB (intimate), Boris the loudest. Never level a whisper up.
- **Space:**
  - interview room = ROOM `aecho 0.8:0.5:18:0.12` on both voices;
  - laundromat = 30 ms;
  - V.O. dry and close (+1 dB @ 220 Hz);
  - phone lines = the PHONE preset.
- **Panning:** dialogue centre (±10 % for an off-axis line); foley at its picture side; beds wide.
- **Loudness (IG Reels, YouTube Shorts and long):**
  - **−14 LUFS integrated (±0.5)** and **true peak ≤ −1 dBTP**, measured with ffmpeg `ebur128=peak=true`;
  - LRA ≤ 12 LU (phone listening);
  - the limiter runs 4× oversampled (192 kHz) at −1.5 dB (`tools/sound-demo/master.sh`).
  - The demo measures −14.0 LUFS and −1.5 dBTP, LRA 11.5 LU.
- **Deliverables:** 48 kHz / 24-bit WAV master + stems. The video carries AAC 192k+ (IG audio stays 192k, as in the
  memory's video-quality rule). The preview is a 320k MP3.
- **Gates before any publish** (craft + this bible):
  1. ASR of the final mix hears every line in order;
  2. no noise burst within −0.8…+0.6 s of any line end (`voice_clean` burst mask);
  3. no hard cut in music/FX/beds (`voice_clean.hard_cuts`);
  4. the dialogue margins above;
  5. loudness and true peak;
  6. a mono fold-down listen and a phone-speaker listen (the owner's ear, or the editor's).
- **J/L habits:**
  - the next scene's ambience arrives 0.3–0.5 s BEFORE its picture (J), so the cut feels motivated;
  - a line may finish over the next shot's picture (L), named in the block;
  - music never crosses a location change.

## 9. LEGAL SOURCES ONLY (music supervisor) — checked 2026-12-08
Every asset that is not made here goes into `sound/ASSETS.md`: file, source URL, author, licence, date, where it is
used. No entry means it is not used.

| source | licence (as read 12-08) | verdict for us |
|---|---|---|
| **Our own synthesis/composition** (`tools/sound-demo/mix.py`: sines, seeded noise, filters, reverb, all code) | our own work; no third-party rights | ✅ **default for score, design and beds.** Not AI-generated music, so no AI-music label is needed for it |
| **Sonniss GDC Game Audio Bundles** (sonniss.com/gameaudiogdc) | royalty-free, commercial use incl. monetised YouTube, film/TV; **no attribution**; media production only; **no AI/ML training**; no resale as sound effects | ✅ for foley/ambience (download only the files we need; disk is tight) |
| **Freesound** (freesound.org) — **CC0** only | CC0: do anything; can't claim authorship | ✅ CC0 filter only |
| Freesound **CC BY** | credit required in every description | ⚠️ only if no CC0 equivalent exists; credit line in the YT description + IG caption |
| Freesound **CC BY-NC** / **Sampling+** | non-commercial / no ads | ❌ never (the channel is monetised) |
| **Pixabay** music & SFX | Pixabay Content License: free, no attribution, no standalone resale; the summary page says **nothing about YouTube Content ID** | ⚠️ SFX only after a check; **music ❌** (claim risk; our score is our own) |
| **YouTube Audio Library** | scoped to YouTube Studio; CC tracks need a credit; Google gives no answer on off-platform use | ❌ (every video also goes to Instagram) |
| **AI-generated music** (e.g. Google's music models through the owner's keys) | allowed by the platforms **with disclosure**: YouTube lists "AI generated music" among content that must be disclosed (Studio → "AI use" = Yes; a player label may show) | ⚠️ only with the YouTube AI disclosure + the IG AI label, and never "in the style of" a real composer or show |
| any copyrighted soundtrack, the Breaking Bad / Better Call Saul themes or cues, "sound-alikes" of them, chart songs, café/radio music in a scene | — | ❌ **never** (also unregistrable as a brand; STYLE_BIBLE «never copied») |

- **AI labels:** IG carries the AI label for the voices (STYLE_BIBLE). On YouTube, set "AI use" to Yes whenever the
  episode carries realistic AI voices or any AI music. Per Google's page, animated or non-realistic content may not
  need it, but the synthetic voices are realistic. That is an owner decision (§12).
- **Content ID:** never upload our own score to a Content-ID music distributor. That would make our own videos
  claimable.

## 10. Production order for an episode (sound)
1. Script locked → the sound department fills MUSIC / AMBIENCE / FOLEY / MIX in every block (SIGN-OFF SOUND).
2. Voices: two-speaker scenes as multi calls (scene by scene, a day ahead; 100 calls/day per project per model ×
   3 keys), V.O. lines single. ASR + crackle gates → turns → chains → level per take.
3. The rough cut on the picture grid: J/L overruns named, gaps 0.25–0.6 s, overlaps per §5.4.
4. Beds and foley per block → score per the MUSIC map → ducking → master (−14 / −1) → gates (§8) → the owner's ear.

## 11. The 12-08 demo — what was made, what it taught
- **File:** `sound/demo/ep01-r01-shots01-12.wav` (48 kHz/24-bit stereo, 42.6 s) + `.mp3` (320k). Comparisons are in
  `sound/demo/compare/`. The raw takes are in `sound/demo/takes/`. Gates are in `qc_mix.json`, timings in
  `mix-plan.out.json`.
- **Voices:** gemini-3.8-flash-tts only.
  - Cold open = multi-speaker take 2 (Ellis = Orus, Zero = Algieba).
  - Bank = multi-speaker take 2 (Boris = Rasalgethi, Zero = Algieba).
  - Zero's V.O. 06/07/08/12 = single calls.
  - All with CASTING chains; V.O. and Boris tempo ×1.06 to fit the grid; Zero's dialogue never sped up.
- **Calls:** 16 billed TTS calls on 12-08, spread over the 3 keys (6/5/5), 0 refused for quota. 2 more calls were
  refused for request shape while finding the 3.8 multi-speaker form; they returned HTTP 400 before any audio.
- **Everything else is synthesised** in `tools/sound-demo/mix.py`:
  - room tone, HVAC, wind, freight rumble, train horn, office hum, vacuum, walla;
  - the phone buzz, cuff tap, chair creak, sub hit, clock, keys, data ticks, knocks, monitor squeak, card whoosh,
    paper rustle;
  - cues M1 «SEED» and M2 «GRAY».
  - No sample and no library was used.
- **Gates:**
  - ASR hears all 9 script lines (13 pieces) in order (similarity 0.86 with the `small` model);
  - 0 noise bursts anywhere;
  - 0 hard cuts in music/FX/beds;
  - every piece's burst scan is [] and its edge step is 0;
  - dialogue margin ≥ 9.8 dB (18–35 dB except under the title);
  - −14.0 LUFS, −1.5 dBTP.
- **Single-line vs multi-speaker:** multi is more natural. The evidence:
  - character consistency (Ellis 99→124 Hz in one take vs 101/178/133 Hz over three single calls);
  - a reactive scene (Zero answers quieter and stiller: 84 Hz, −21 dB);
  - real breaths where tagged;
  - fewer calls (1 per scene instead of 1 per line).
  - The costs: pace must be directed, a bad word remakes the whole scene, it handles 2 speakers at most, and it needs
    an egress change for production.
- **TIMING FINDING (owner decision, §12):** at a natural drama pace with breaths and the written pauses, shots 01–12
  need ~41 s of voice against the 36.0 s grid (+15 %). That is even after tightening gaps and lifting V.O./Boris ×1.06.
  The demo runs to its natural length: the V.O. of 06 runs ~2.5 s into 07, and the bank scene starts ~3.9 s later than
  the grid.
- **Not heard by a human yet.** All of the above is measured. The owner's ear is the final gate.

## 12. Open decisions for the owner
1. **The grid vs natural pace:** (a) keep 30 × 3.0 s and tighten lines and pauses, which reads less natural; (b) let
   dialogue shots hold 3.0–4.5 s and keep the reel at 90 s by cutting 1–2 shots; (c) let the writers trim words. The
   sound department recommends (b) or (c).
2. **The egress multi-speaker field** (`speakers: {name: voice}`, per-turn `style`): needed before multi-speaker can
   run in the hub's production path.
3. **Gray's voice:** Sadaltager (recommended) or Alnilam, by ear (R3_SHEET.md).
4. **YouTube "AI use" = Yes** for episodes with realistic AI voices (recommended), or No as "animated content".
5. **Owner's own voice for Zero** (CASTING §6) still stands as an option. Zero = Algieba until then.

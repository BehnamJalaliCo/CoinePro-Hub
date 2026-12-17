# Don't Call Zero — decision log (every step, newest last)

- 12-08 Old projects (Make The Call, oneoxxo, bitcalls) purged; craft kept in kits/_craft.
- 12-08 Research: fast-growing animated pages (research/animated-growth-20261208 in memory new-cartoon-brand.md).
- 12-08 Owner: ONE IG page + ONE YouTube channel; Persian voice, burned-in English subtitles, IG captions fa+en.
- 12-08 Name: «dontcallzero» (Don't Call Zero). Email + IG @dontcallzero + YouTube @dontcallzero created by the owner.
  YouTube channel id UC0BNoFURWhgqemsPBBK2F2Q; dotcoin.me = Manager. No website ever.
- 12-08 Hero ZERO = the owner (cartoon), main image characters/ZERO/MAIN-zero-avatar.png; real photo never published.
- 12-08 Style: 2D semi-realistic graphic novel; gold-standard sheet = characters/MAX/sheet-v1-chatgpt.png.
- 12-08 Series: WESTERN crime drama (US Southwest, western names), Breaking Bad / Better Call Saul feel; Persian dub.
- 12-08 Cast: owner's 40-character list accepted (kit CAST.md); first wave = ZERO, MAX, EVA, RYAN, ELLIS, GRAY, VINCENT, SAM, KNOX.
- 12-08 Old MTC characters archived (backups/archive/mtc-characters-20261208.tgz) and removed.
- 12-08 Platform research (ChatGPT PDF + ours): world mix money&power 40 / betrayal 25 / mystery 20 / fictional cartel 10 /
  drugs 5 (subplot); guardrails in kit STYLE_BIBLE.md.
- 12-08 Kit dontcallzero-common: STYLE_BIBLE, SHEET_PROMPT, STORYBOARD_SPEC (shot blocks), CAST.
- 12-08 Character sheets for the first wave being generated via ChatGPT (in progress).
- 12-08 Owner: every kit/automation step FIRST reads this project's canon (README step 0) — nothing may break it.
- 12-08 Owner: the series stands AGAINST drugs and money laundering (award-worthy): crime never pays, every episode shows
  the cost, viewers learn the red flags (never a how-to).
- 12-08 First-wave sheets done (ZERO, EVA, RYAN, ELLIS, GRAY, VINCENT, SAM, KNOX v1; MAX v2 without the RV). Layout anchor from now = characters/MAX/layout-anchor-norv.png. Helper tools/sheetjob.py (egress slides task, limit 1, one job at a time).
- 12-08 YouTube banner published (brand/youtube-banner-src.jpg; checks brand/banner-check-*.png). Channel name now 'Don't Call Zero'.
- 12-08 Writers' room: pilot options A/B/C (storyboards/pilot-options.md, BB pilot STRUCTURE only), recommended A «The number nobody has» (fraud analyst Zero, cold open = phone ringing in an evidence bag, 19 days earlier, vote ELLIS/GRAY); reel 1 = 31 shot blocks, 89 s (storyboards/ep01-reel01.md; BORIS sheet needed); reels 2–4 outlined. Proposed names (owner OK pending): Mesa Roja, First Mesa Trust, Sandline Freight. Voices: voices/CASTING.md (40 cast; core Zero=Alnilam pending owner own-voice test, Max=Fenrir, Eva=Kore, Vincent=Puck, Ellis=Orus, Gray=Algieba, Sam=Algenib, Knox=Umbriel, Ryan=Sadachbia; Cruz/Arlo excluded), 15 auditions in voices/auditions/ (AUDITION_SHEET.md).
- 12-08 Round 2 (owner's orders): the series must feel EXACTLY like Breaking Bad / Better Call Saul in storytelling DNA and rhythm (slow-burn transformation, moral rot, dark humour, silence-built tension, cold opens, brutal consequences, Saul-style charm); every event, image, line, name and icon stays our own (kit STYLE_BIBLE «BB/BCS feel»).
- 12-08 Zero's voice target = Walter White's grip (calm teacher's cadence, low, controlled, menace = quieter, dry sarcasm, deliberate pauses, never shouting).
- 12-08 World names, writers' pick of 3 sets (storyboards/world-names.md; owner's word pending): city Agua Limpia (Mesa Roja = the mesa behind it); Zero's bank Cordero Savings & Trust (replaces First Mesa Trust); Gray's front Sunday Table Pies (Sandline Freight stays his trucking arm); Vincent Lucero's Night & Day Legal, "Arrested at midnight? I'm awake."; Zero's later front The Double Feature Drive-In; Knox's crew the Buzzards; Ellis's unit TRAIL. Web-checked: no real big brand of these names. Recorded in CAST.md + the five cards.
- 12-08 A CINEMATOGRAPHER (DP) joins the crew: every shot block carries a DP line (size, angle, lens look, move, start/end zoom % + focus, speed/easing, emotional WHY) — kit STORYBOARD_SPEC «DP», craft book §1 crew table.
- 12-08 Reel format: IG reel / YT Short = exactly 90.0 s = 30 shots × 3.0 s (a new high-quality picture every 3 s); the last ~4 s = end card «قسمت کامل رو تو یوتیوب ببین» / "Watch the full episode on YouTube — @dontcallzero", no link in the video.
- 12-08 YouTube long episode = 15–30 min at a picture every 3 s; the reel teases it. EP01 outline = 24:00, 480 pictures, 18 scenes (storyboards/ep01-long-outline.md); vote at its end: who did Zero call — A · ELLIS / B · GRAY.
- 12-08 Reel 1 rewritten as v2 (storyboards/ep01-reel01.md, 30 × 3.0 s, DP line in every block; v1 kept as ep01-reel01-v1.md); structuring red-flag card kept, money-mule red flag said in the laundromat scene.
- 12-08 Zero voice round 2: 8 auditions × the same 3 reel-1 lines, all on gemini-3.8-flash-tts, one line per call, 27 billed calls over the 3 keys; pick (owner's ear pending) = Alnilam "older, heavier" + S(−1) chest chain (R2 #8), lighter Alnilam (R2 #1) second, Charon backup (voices/auditions/R2_SHEET.md).
- 12-08 Owner: ZERO's voice = **Algieba** (audition r2-ZERO-3-Algieba); chain `highpass 70 · CHEST +2 · −2 dB @ 6.5k · lowpass 7k`.
- 12-08 GRAY recast (Algieba went to Zero): 2 auditions voices/auditions/r3-GRAY-{1-Alnilam,2-Sadaltager}; recommended **Sadaltager** (slowest, +7.6 dB cooler than Zero) — owner's ear pending; DEAN moves Sadaltager → Alnilam (freed by Zero). R3_SHEET.md.
- 12-08 Owner: speech like a real TV drama, not narration → two-person scenes = ONE gemini-3.8-flash-tts MULTI-SPEAKER call per scene (turn = part + speechMetadata {speaker, style}; pace + contrast written in each style); V.O. one line per call; inline vocal tags (<breath>, <short pause>…) allowed; measured more natural than single-line (steady voice per character, turns answer each other). Production needs an egress `speakers` field (lab call used 12-08).
- 12-08 Owner: overlaps/interruptions allowed where written (≤ 0.3 s on words, ≤ 0.6 s on breaths/laughs; both turns ASR-checked first) — this series' exception to the craft's «never two voices over each other».
- 12-08 Owner: film-grade sound → sound/SOUND_BIBLE.md (music philosophy, Zero's theme «THE DIAL» D–F–E–B♭, Gray's minor-second fall, silence rules, a bed per location, foley plan, mix −14 LUFS / −1 dBTP, legal sources only, AI-music disclosure); every shot block now carries MUSIC / AMBIENCE / FOLEY / MIX (STORYBOARD_SPEC «SOUND»), filled for reel 1's 30 shots; SIGN-OFF SOUND joins the approvals.
- 12-08 Sound sources: own synthesis by default (no licence needed); Sonniss GDC + Freesound CC0 for foley/ambience; never CC BY-NC, YouTube Audio Library, Pixabay music, copyrighted soundtracks or BB/BCS cues; every external file logged in sound/ASSETS.md first.
- 12-08 Demo: sound/demo/ep01-r01-shots01-12.wav/.mp3 (42.6 s, −14.0 LUFS, −1.5 dBTP, all gates green, not yet heard by the owner). Finding: a natural drama pace needs ~41 s of voice for shots 01–12 vs the 36 s grid — owner to decide how the grid absorbs it (SOUND_BIBLE §12).
- 12-08 Sound (lead decided, owner: «دقیقا عین فیلم»): multi-speaker TTS for dialogue (needs egress `speakers` field — to build);
  Gray = Sadaltager (Dean → Alnilam); natural pace wins over the 3.0 s grid: dialogue shots may hold 3–4.5 s and
  the reel trims 1–2 non-dialogue shots to stay ≈ 90 s; short overlaps allowed (≤0.3 s words, ≤0.6 s breaths);
  YouTube "AI use" = Yes on every episode. Score = our own synthesised cues; external sounds only Sonniss GDC / CC0.
- 12-08 EP01 reel 1 pictures DONE: 30/30 on ChatGPT (941×1672, true 9:16; prompt must say «9:16 TALL … NOT 2:3» or it returns ~1054×1492), 35 calls + BORIS sheet-v1 (new, empty hands); every picture QC-looked at full size (hands, faces vs sheets, props, text, continuity), 5 retries; episodes/ep01-reel01/{pics,prompts,PICS_LOG.md,contact-sheet.jpg}, tools/reelpics/. Native size < DP gate 1350×2400 → editor lifts ≤ 1.32×.
- 12-08 Owner: a LONG-RUNNING series — think 10 seasons × ~20 episodes (90+ at least), Zero working in many places over
  years like Breaking Bad's 5×10. Music, voices, characters and every name (city, bank, fronts) must be MEMORABLE and
  built to last; a series bible with season arcs is required.
- 12-08 Owner: the fiction disclaimer (STYLE_BIBLE, fa+en) goes in every IG reel caption and every YouTube description.
  The owner posts the IG reel himself; the hub posts the same video as the YouTube Short (Manager account, AI-use = Yes,
  not made for kids).
- 12-08 Series bible v1 (showrunner): SERIES_BIBLE.md (master /home/Hub/dontcallzero/, copy in this kit, README step 0) — 10 seasons × 20 (Zero Mistakes → The Lamb → Slow-Baked → Double Feature → San Ceniza → Clean Slate → TRAIL → Clean Water → Seizure → Don't Call Zero), end state planned (Zero calls Ellis himself, silent at sentencing, prison; his real name read once at 10.20; Ryan: «دیگه به من زنگ نزن، بابا… من زنگ می‌زنم»), S1 in 20 episodes, memorability/music/voice/production rules, canon register; NEW names + Zero's legal name + motifs = owner's word pending.
- 12-08 Owner (overrides the series-bible scope): NO full 10-season scripting now — seasons may change. Work order:
  1) EP01 reel → owner reviews everything (picture, voice, sound) → OK; 2) EP01 YouTube long, step by step WITH the
  lead (no automation); 3) only when one settled result exists → build the kit + automation from it.
  SERIES_BIBLE.md = a loose direction draft only, not canon for later seasons.
- 12-08 Owner review of reel 1 v2 (REJECTED): far too many pauses in the dialogue; lines not connected (each answers
  nobody); pictures don't match what is said; colour too saturated; the story is scrambled — reel 1 must be ORDERED and
  clear on its own, and must FIRST introduce Zero (who he is), then the other characters, then the conflict.
  Rules: every picture shows exactly what the line in it is about; dialogue is one continuous scene that reacts line by
  line; pauses only where the drama needs one; (owner later: colour is fine — leave the grade as it is). Existing 30 pictures are KEPT (may be
  reused). NOTHING of the YouTube long is made until the owner OKs the reel.
- 12-08 Owner: NO version numbers on anything not yet approved (no "v2/v3" in talk or file names). What we are making
  now is simply "Reel 1" (= "Short 1", the same video). Order: Reel/Short 1 → its caption → its cover → owner OK →
  then Long 1 on the same decisions. Drafts are named *-draft*, the approved one gets the plain name.
- 12-08 Owner APPROVED the Reel 1 / Short 1 script: /home/Hub/dontcallzero/storyboards/ep01-reel01-script.md
  (26 beats, 90 s, linear one-day story; 18 kept pictures + 8 new). The rejected board is ep01-reel01-rejected-draft.md.
  Owner: «همبستگی صدا و موزیک و همه چیز باید قوی و دقیق باشه» — voice, music, ambience, picture and cuts locked to
  each other, frame-accurate.
- 12-08 Reel 1 / Short 1 made from the APPROVED script (not published; nothing of the long made): 8 new pictures N1–N8
  (ChatGPT, sheets + avatar, N4/N8 cards = s29; 3 retries: N2 eye-line ×2, N4 ring hand/mug, N5 eye-line), 10 TTS calls
  (4 multi-speaker scenes + 6 V.O. lines, 3.8-flash, keys 4/3/3, 0 remakes), frame-accurate cut on the line boundaries
  (tools/reel/reel1_*.py): 90.8 s, exactly the 3 marked pauses (0.99 / 0.79 / 0.94 s), every other gap 0.16–0.50 s,
  91/91 per-second frames = the beat's picture, colour untouched, beds switch on the cut, stings on the words, −14.1 LUFS /
  −1.4 dBTP; episodes/ep01-reel01/final/ (QC.md, cover, caption, youtube_short.json; rejected cut in final/rejected-draft/).
- 12-08 Owner APPROVED Reel 1 / Short 1 («عالیییه»): final/ep01-reel01.mp4 is the REFERENCE standard (linear story,
  multi-speaker connected dialogue, only marked pauses, picture = line, sound locked to cuts, colour as drawn).
  Owner posts it on IG himself; the hub posts it as YouTube Short 1. Next: Long 1 on the same rules, «۱۰ برابر بهتر و
  پیوسته‌تر و با کیفیت‌تر» — script first (owner OK), then build.
- 12-08 ~21:05 Tehran: Short 1 PUBLIC on @dontcallzero (UC0BNoFURWhgqemsPBBK2F2Q): https://youtube.com/shorts/mjwFQ6QX-Fw (id mjwFQ6QX-Fw; not for kids, altered/AI = Yes, Film & Animation, 12 tags). 12-09 ~17:38 Tehran: owner phone-verified the channel (intermediate features Enabled), custom thumbnail = cover.jpg set (public sardefault SSIM 0.989). Description has per-line LRM/RLM marks (STYLE_BIBLE).
- 12-08 Owner APPROVED the Long 1 script («کاملا مورد تایید منه… یه کار خفن تحویل من بده»):
  /home/Hub/dontcallzero/storyboards/ep01-long-script.md (21 scenes, ≈15.5–17 min, 265 pictures). With it the lead's
  recommendations stand: 16:9 cinematic pictures — the reused reel pictures are REDRAWN wide from their originals (no
  vertical-on-blur); names Adela Prewitt, Paloma Street/school, La Burbuja, Old Route 9 are canon; the ending asks
  «تو بودی به کی زنگ می‌زدی؟ الیس یا گری؟» in comments (no reveal). New story facts in the script are canon.
- 12-08 Owner RULE: every picture of the series (and of the whole hub) is made ONLY with ChatGPT — never Gemini — so the
  look stays identical. If ChatGPT is limited, the picture waits.
- 12-08 Long 1 pictures, run 1 (not published): FELIX + ADELA sheets made (ChatGPT, 1 try each, characters/<NAME>/ with card.md
  + prompt.txt); 125/265 Long pictures kept = scenes 1–11 (episodes/ep01-long/pics/L001–L125, L = the script's beat number),
  all ChatGPT 1672×941 true 16:9, reel pictures redrawn wide from their originals, 11 targeted redos (ring hand ×6, framing
  ×2, stray figure ×2, prop ×1). Resumable runner kit tools/long/ (lp.py, shots.py = all 260 prompts written, run.py
  gen/qc/keep/redo/again/contact/stop); resume command + one row per beat in episodes/ep01-long/PICS_LOG.md.
- 12-08 Long 1 pictures, run 2 (not published): 141/265 kept = scenes 1–13 + L139–L141; bank exterior is ONE look = the reel's glass facade (L041 redrawn to it; shots.py BANK_EXT), L064 redrawn without the Boris-like clerk; stopped 22:50Z on the ChatGPT IMAGE QUOTA (reset 2026-12-09 16:57Z, no other engine) — resume line + queued redo 142 2 in episodes/ep01-long/PICS_LOG.md.
- 12-09 Owner (every LONG episode from now on): END SCREEN bottom row = our own monochrome IG glyph (rounded-square camera outline) + «@dontcallzero» and YT glyph (play-button rectangle) + «@dontcallzero», white/#F2C230 on dark, glyphs only ever point to our own accounts; at the very end a small light corner credit "Created by behnamjalali"; a SMALL IG+YT glyph «@dontcallzero» WATERMARK fades in ~every 4–5 min (never in the first 60 s, never over a key reveal/line, ~65 % opacity, 4–6 s, top corner, clear of the subtitles). Built in kit tools/long (overlays_long.py endscreen/credit/watermark, timeline.py placement).
- 12-09 Long 1 voices + sound + edit READY, pictures pending (not published): 239 voice pieces on 238 beats = 101 planned TTS calls (28 multi-speaker two-person runs + 73 single, gemini-3.8-flash-tts only) + 2 remakes (V189 too slow, K4 a held mouthful) = 103 billed calls, 0 refused, keys 0/1/2 = 34/35/34; Reel 1's approved V01 V02 V14 V24 V25 V26 + BANK reused, beat 176 = beat 22's TV ad; guests cast (voices/CASTING.md §7: ADELA Vindemiatrix, TELLER Autonoe, OLD LADY Aoede, BAKER Elio, INFORMANT Alnilam+PHONE); never `vibrato` in a chain (it turned Adela into noise; chain level gate now). Own-synthesis sound scene by scene (beds on the cuts, foley on the frames, THE DIAL growing SEED→guitar→COPY→THEME, Gray's fall/stings, FAMILY, Knox's two notes, silence where the drama is stronger), −14.1 LUFS / −1.3 dBTP. Edit = kit tools/long (timeline/mix_long/overlays_long/render_long/qc_long/qc_asr_long/deliverables, ONE command `tools/long/make_long.sh draft|final`; a missing picture = marked PLACEHOLDER). Draft final/ep01-long-draft.mp4 = 13:42.7 at natural pace (the script's 15:30 grid estimate is NOT reached without padding; owner's call: accept, or add the dinner scene the script offered): 411/411 frames = the beat's picture, exactly the 5 marked pauses, 0 unmarked. Deliverables: youtube_long.json + description (chapters, bidi marks, full fa+en disclaimer), thumbnail.jpg (L046).

- 12-13 Owner: long-episode pictures must come exclusively from ChatGPT **Chat** (چت). Shot reference and visual sign-off are required.
  Recipe 2026-12-13.1 verifies the Chat button is selected and takes the generated picture. This supersedes previous Work-mode practice.
- 12-13 Owner: have each follow-up long cut ready by 12:00 Tehran, with a matching 90-second reel the night before.
  The hub supplies the reel + IG caption to Behnam's Codex conversation and posts the exact video as a public YouTube Short.
  The evening default is 21:00 Tehran, based on the first Short. See DAILY.md for editorial inputs, timers and receipts.
- 12-13 Owner: lock all hub ChatGPT picture jobs to Chat, never Work, and use a high-precision setting without drawing
  from the weekly Codex allowance. Browser recipe 2026-12-13.2 selects 6 Pro in Chat for image, cover and slides.
  It requires both selections at submission and on slide continuations. GPT-6 Pro Chat has its own message allowance.

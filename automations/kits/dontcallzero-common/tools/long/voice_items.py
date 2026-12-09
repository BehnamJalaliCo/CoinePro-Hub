"""Long 1 — every TTS call of the APPROVED script (storyboards/ep01-long-script.md, beats.json), ONE model
(gemini-3.8-flash-tts) for the whole episode, same craft as Reel 1 (tools/reel/items_reel1.py):
- dialogue = ONE multi-speaker call per two-person run of a scene (<= 2 speakers, a 3-person scene is split by who
  answers whom; long scenes in chunks of <= 9 turns at a natural beat); each turn its own part + a short `style` with
  the PACE and the contrast with the partner (SOUND_BIBLE §5.2);
- Zero's inner voice = one line per call, full director form, through hq-egress;
- a guest/character speaking alone = the same director form (one call, its lines in one transcript);
- the marked pauses (5) are placed by the EDIT (timeline), never asked of the model.
REUSED approved Reel 1 takes (identical line, scene and context, bounded by other speakers/V.O. in the long):
  V01→46, V02→47, V14→114, V24→187, V25→256, V26→257 (inner-voice single lines) and BANK→95-105 (Boris+Zero).
  Beat 176 (the same TV ad at night) reuses beat 22's piece. Re-voiced for continuity: LOT/KITA/KITB (the long's
  scenes continue the same pair around them).
Voices: voices/CASTING.md (ZERO Algieba, EVA Kore, RYAN Sadachbia, GRAY Sadaltager, ELLIS Orus, MAX Fenrir, BORIS
Rasalgethi, VINCENT Puck, FELIX Iapetus; guests cast 12-09: ADELA Vindemiatrix, TELLER Autonoe, OLD LADY Aoede,
BAKER Elio, INFORMANT Alnilam).
Usage: python3 voice_items.py > items.json   (stderr: call count, lengths)"""
import json
import re
import sys
from pathlib import Path

E = Path("/home/Hub/dontcallzero/episodes/ep01-long")
BEATS = {b["g"]: b for b in json.loads((E / "beats.json").read_text())["beats"]}
KIND = "a Persian-dubbed crime drama"
NAT = "Intimate, close mic, a real actor; brief breath at dots"
VOICE = {"Zero": "Algieba", "Eva": "Kore", "Ryan": "Sadachbia", "Gray": "Sadaltager", "Ellis": "Orus", "Max": "Fenrir",
         "Boris": "Rasalgethi", "Vincent": "Puck", "Felix": "Iapetus", "Adela": "Vindemiatrix", "Teller": "Autonoe",
         "Lady": "Aoede", "Baker": "Elio", "Informant": "Alnilam"}
# chain key per speaker (tools/long/chains.sh); a beat may override (phone / TV)
CHAIN = {"Zero": "ZERO", "Eva": "EVA", "Ryan": "RYAN", "Gray": "GRAY", "Ellis": "ELLIS", "Max": "MAX", "Boris": "BORIS",
         "Vincent": "VINCENT", "Felix": "FELIX", "Adela": "ADELA", "Teller": "TELLER", "Lady": "LADY", "Baker": "BAKER",
         "Informant": "INFORMANT_PHONE"}
CHAIN_BEAT = {22: "VINCENT_TV", 23: "VINCENT_TV", 127: "BORIS_PHONE", 130: "BORIS_PHONE", 108: "BORIS", 109: "BORIS"}
REUSE = {46: "V01", 47: "V02", 114: "V14", 187: "V24", 256: "V25", 257: ["V26a", "V26b"],
         95: "B03", 96: "Z04", 97: "Z05", 98: "Z06", 99: "B07", 100: "B08", 101: "B09", 102: "Z10", 103: "B11",
         104: "Z12", 105: "B13"}
WHO = {"ZERO": "ZERO, 41, low calm baritone, dry", "EVA": "EVA, 38, his wife, clear measured alto",
       "RYAN": "RYAN, 16, his son, young tenor", "BORIS": "BORIS, 55, his loud mocking boss, big baritone",
       "VINCENT": "VINCENT, 48, a fast flashy TV lawyer, bright tenor", "TELLER": "a young bank teller, bright",
       }


def line(g):
    s = BEATS[g]["line"]
    a, b = s.find("«"), s.rfind("»")
    assert a >= 0 and b > a, (g, s)
    s = s[a + 1:b]
    s = re.sub(r"⏸\s*\([^)]*\)\s*", "", s)
    return s.strip()


def bare(t):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)).strip()


def form(who, scene, style, text):
    for nat, w in ((NAT, who), ("Real actor, close mic", who), ("Real actor, close mic", who.split(",")[0])):
        t = (f"# AUDIO PROFILE\n{w}, a voice in {KIND}.\n## THE SCENE\n{scene}\n### DIRECTOR'S NOTES\n"
             f"Style: {style}. {nat}. Say ONLY the transcript's words; never read these notes.\n#### TRANSCRIPT\n{text}")
        if len(t) <= 470:
            return t
    raise AssertionError((who, len(t), text))


def vo(g, scene, style, tagged=None):
    text = tagged or line(g)
    t = (f"# AUDIO PROFILE\n{WHO['ZERO']}, his inner voice in {KIND}.\n## THE SCENE\n{scene}\n### DIRECTOR'S NOTES\n"
         f"Style: {style}. {NAT}. Say ONLY the transcript's words; never read these notes.\n#### TRANSCRIPT\n{text}")
    assert len(t) <= 470, (g, len(t))
    return {"name": f"V{g:03d}", "voice": "Algieba", "who": ["ZERO_VO"], "beats": [g], "lines": [bare(line(g))],
            "text": t, "scene": BEATS[g]["scene"]}


def solo(name, spk, beats, scene, style, tagged=None):
    lines = [line(g) for g in beats]
    text = tagged or "\n".join(lines)
    return {"name": name, "voice": VOICE[spk], "who": [CHAIN_BEAT.get(g, CHAIN[spk]) for g in beats], "beats": beats,
            "lines": [bare(x) for x in lines], "text": form(WHO.get(spk.upper(), spk), scene, style, text),
            "scene": BEATS[beats[0]]["scene"]}


def multi(name, turns):
    """turns: (speaker, beat, style[, tagged text])"""
    spk = []
    for t in turns:
        if t[0] not in spk:
            spk.append(t[0])
    assert len(spk) <= 2, name
    if len(spk) == 1:
        raise ValueError(name)
    out = []
    for t in turns:
        s, g, st = t[0], t[1], t[2]
        tx = t[3] if len(t) > 3 else line(g)
        out.append((s, g, tx, st))
    return {"name": name, "speakers": {s: VOICE[s] for s in spk}, "beats": [g for _, g, _, _ in out],
            "who": [CHAIN_BEAT.get(g, CHAIN[s]) for s, g, _, _ in out], "lines": [bare(line(g)) for _, g, _, _ in out],
            "turns": [[s, tx, st] for s, _, tx, st in out], "scene": BEATS[out[0][1]]["scene"]}


ZQ = "stays quiet and low, never matches her volume"
NIGHT = "5 a.m., dark bedroom and hallway of his small house"
BANK6 = "6 a.m., alone in the empty back office of his bank"
items = [
    # ---------------------------------------------------------------- 1 cold open (5 a.m.)
    vo(2, NIGHT, "quiet, dry, matter-of-fact, the voice of a man who counts things; no drama"),
    vo(3, NIGHT, "quiet and even, a dry little irony on the last words"),
    vo(4, "He looks at his own face in the bathroom mirror at 5 a.m.", "flat and close, a statement of fact that hurts a little"),
    vo(5, "He looks at his old bank ID card with a younger face", "dry, tired irony; «صفر خطا» quoted as someone else's words"),
    solo("E006", "Eva", [6], "Dawn; she calls down the hallway from the kitchen to her husband.",
         "warm, slightly teasing, a wife calling from another room, natural pace, not shouting"),
    vo(7, "In the dark hallway, a dry half-smile that fades", "deadpan, a half-smile in the voice, quiet"),
    vo(8, "He slips an old flip phone into his inside pocket", "lower and slower, weight on «امشب، نصفه‌شب»; ominous but calm"),
    vo(9, "Dawn outside his small house; only the kitchen window lit", "very quiet, almost a whisper, an honest admission"),
    # ---------------------------------------------------------------- 2 title
    vo(10, "Dawn over a dry desert town under a rusty water tower", "dry, sardonic, a teacher's calm; a small pause at the dots"),
    # ---------------------------------------------------------------- 3 morning kitchen (Eva / Zero / Vincent TV / Ryan)
    multi("K1", [
        ("Eva", 13, "pre-dawn home kitchen, a sharp wife with her ledger; warm, hopeful, natural brisk pace"),
        ("Zero", 14, "answers at once, calm and low, hiding his hope; " + ZQ),
        ("Eva", 15, "comes right back, confident, pointing her pen, quicker"),
        ("Zero", 16, "dry, quiet realism, a small shrug in the voice"),
        ("Eva", 17, "practical, a little worried, frowning at a bill"),
        ("Zero", 18, "answers at once, precise and flat, a teacher spotting the error"),
        ("Eva", 19, "an affectionate crooked smile in the voice, teasing"),
        ("Zero", 20, "deadpan, dry, quiet"),
        ("Eva", 21, "warm and proud, slower on the motto, believing in him"),
    ]),
    multi("K2", [
        ("Vincent", 22, "a loud flashy TV lawyer commercial, very fast patter, grinning, selling hard"),
        ("Vincent", 23, "goes straight on, a theatrical stage whisper, then bright and salesy on the last words"),
        ("Eva", 24, "a tired eye-roll, dry and quick, switching the TV off; natural pace"),
    ]),
    multi("K3", [
        ("Zero", 25, "kitchen at dawn; deadpan, dry, quiet, sipping coffee"),
        ("Ryan", 26, "a sleepy teenager walking in, curious and cheerful, natural pace"),
    ]),
    multi("K4", [
        ("Eva", 27, "from across the kitchen, matter-of-fact, a little amused"),
        ("Ryan", 28, "chewing pie but answers at once, quick and delighted, a grin; no long pause"),  # remake 1: take 1 held 1.2 s
    ]),
    multi("K5", [
        ("Ryan", 29, "excited, mouth full, eyes shining, fast teen energy"),
        ("Zero", 30, "answers at once without looking up, calm, flat, fatherly; never matches his energy"),
        ("Ryan", 31, "mock protest, theatrical, quick, laughing"),
        ("Zero", 32, "a short fatherly look, dry and quiet"),
        ("Ryan", 33, "teasing his dad, playful, quick"),
        ("Zero", 34, "dry, quiet, a hidden smile; the line lands soft"),
        ("Ryan", 35, "laughing back from the door, cheerful, fast"),
    ]),
    multi("K6", [
        ("Eva", 36, "softer now, tender, about their little daughter's drawing"),
        ("Zero", 37, "one word, quiet, warm, a promise"),
        ("Eva", 38, "hopeful, gentle, a little pleading on the last word"),
    ]),
    # ---------------------------------------------------------------- 4 road + bank discovery (V01/V02 reused)
    vo(40, "Dawn, driving the same empty desert road past a dry water tower", "dry, even, a little pride in the routine"),
    vo(41, "Dawn, outside the sandstone bank with a golden lamb over the door", "dry, quiet irony on the meaning of the name"),
    vo(42, BANK6, "flat and precise, a hint of pride"),
    vo(43, BANK6, "even and methodical, listing things"),
    vo(44, BANK6, "calm and sure, a professional's quiet confidence; «بو می‌ده» dry"),
    vo(48, BANK6 + "; red dots join on his screen", "focused, low, precise, each phrase lands"),
    solo("Z049", "Zero", [49], "6 a.m., alone at his desk, leaning back with a dry little satisfaction",
         "muttered to himself, very quiet and dry, almost amused"),
    vo(50, BANK6 + "; he traces the money account by account", "focused, quiet momentum, a breath at the dots"),
    vo(51, BANK6, "dry, low, a quiet irony on the last words"),
    vo(52, BANK6 + "; the screen light turns gold on his face", "slower and lower, a weight on «کلِ شهر دوستش داره»"),
    # ---------------------------------------------------------------- 5 Sunday Table café (Gray, baker, old lady)
    multi("C1", [
        ("Gray", 56, "7 a.m. in his famous pie café, a powerful polite baker giving an order; soft, even, very slow, every consonant finished"),
        ("Gray", 57, "goes straight on, quiet, exacting, patient; never raises his voice"),
        ("Baker", 58, "a nervous young baker off-frame, quick and apologetic"),
        ("Gray", 59, "answers at once, soft and certain, slow, a calm smile"),
    ]),
    multi("C2", [
        ("Gray", 60, "handing a pie to an old lady, warm courtesy, soft, slow"),
        ("Lady", 61, "an old lady, warm, delighted, hand on her heart, a little breathless"),
        ("Gray", 62, "modest, soft, slow, a polite smile; cool underneath"),
    ]),
    # ---------------------------------------------------------------- 6 counter three: the widow Adela
    solo("T065", "Teller", [65], "9 a.m., a busy bank lobby; she calls him over to her counter.",
         "polite, quick, a little urgent, natural pace"),
    multi("A1", [
        ("Adela", 66, "a sweet old widow at a bank counter, eager and trusting, natural pace, proud of her plan"),
        ("Zero", 67, "answers at once, calm, gentle, precise; a teacher's quiet question"),
        ("Adela", 68, "innocent, chatty, trusting"),
        ("Zero", 69, "quiet, knowing, gentle"),
        ("Adela", 70, "surprised, a small gasp, slower"),
        ("Zero", 71, "patient and clear, a teacher counting three things on his fingers, kind"),
        ("Adela", 72, "confused, quick"),
        ("Zero", 73, "one word, quiet and firm, kind"),
    ]),
    multi("A2", [
        ("Adela", 75, "shaken, soft, her voice trembling a little; a widow's memory"),
        ("Zero", 76, "answers at once, warm, gentle, steady"),
        ("Adela", 77, "grateful, warm, motherly"),
        ("Zero", 78, "one word, quiet, plain"),
        ("Adela", 79, "puzzled, a little amused"),
        ("Zero", 80, "dry, quiet, a tiny bitter smile"),
        ("Adela", 81, "warm, sure, motherly"),
        ("Zero", 82, "dry irony, quiet, a hidden sting"),
    ]),
    # ---------------------------------------------------------------- 7 Boris's glass office
    multi("BF1", [
        ("Boris", 83, "his glass office, a loud boss patting a young analyst's shoulder, jovial, natural brisk pace"),
        ("Felix", 84, "a young nerdy analyst, a little awkward, quick, sincere"),
        ("Boris", 85, "a careless laugh in the voice, mocking, quick"),
    ]),
    # ---------------------------------------------------------------- 8 the promotion
    solo("B086", "Boris", [86, 87, 88], "Bank office; he announces a promotion to the staff.",
         "loud, jovial showman, brisk; suspense before the name"),
    multi("FZ1", [
        ("Felix", 90, "a young analyst, cheerful, smug without meaning to be, fast, nerdy"),
        ("Zero", 91, "answers at once, polite, quiet, dry; a hidden sting"),
        ("Felix", 92, "enthusiastic about his software, quick, naive"),
        ("Zero", 93, "quiet, calm, certain; a teacher's warning"),
    ]),
    vo(94, "His desk, looking at his family photo, deciding to show the boss", "quiet, a little hope, a breath at the dots"),
    # ---------------------------------------------------------------- 9 (BANK reused) + 107
    solo("B107", "Boris", [107], "His back office after he fired the man in front of everyone.",
         "loud, cold, final, across the office, for everyone to hear"),
    # ---------------------------------------------------------------- 10 after the firing
    solo("B108", "Boris", [108, 109], "His glass office; on the phone with the town's most powerful man.",
         "suddenly soft, polite, slow and careful, a little afraid; a short beat before «زیرو»"),
    multi("FZ2", [
        ("Felix", 111, "quiet, a little guilty, curious, slower"),
        ("Zero", 112, "answers at once, quiet, tired, dry; no anger"),
    ]),
    # ---------------------------------------------------------------- 11 parking lot (V14 reused)
    vo(115, "Noon, the bank parking lot, holding a cardboard box", "quiet, tired, a thought that stops"),
    vo(116, "Noon, the bank parking lot, holding a cardboard box", "quiet, helpless, flat"),
    multi("LOT", [
        ("Gray", 117, "a noon parking lot; a powerful, polite businessman, soft and even, slow, every consonant finished, cold courtesy"),
        ("Zero", 118, "answers at once, low, tight, a cornered man lying with a blank face"),
        ("Gray", 119, "comes right back, soft, pleased, polite; a quiet hook", "خوب است. <short pause> اگر چیزی یادتان آمد، خبرم کنید."),
        ("Gray", 120, "goes straight on, slower and softer, patience as a threat"),
        ("Zero", 121, "quiet, careful, a little afraid, trying to sound calm"),
        ("Gray", 122, "gentle, warm on the surface, slow; the son's name lands softly like a threat"),
    ]),
    vo(125, "Noon, the parking lot; a cream business card with no name on it", "quiet, dry, a chill in it"),
    # ---------------------------------------------------------------- 12 Gray's sedan, Boris on the phone
    multi("GB", [
        ("Gray", 126, "the back seat of a quiet expensive car, on the phone; soft, slow, precise, a calm question"),
        ("Boris", 127, "on the phone, nervous, eager to please, quick"),
        ("Gray", 128, "two words, very quiet, calculating"),
        ("Gray", 129, "goes straight on, slow, soft, certain"),
        ("Boris", 130, "panicking, fast, cut off mid-word"),
        ("Gray", 131, "cuts in at once, quiet and final, to his driver"),
    ]),
    # ---------------------------------------------------------------- 13 Ryan's school
    vo(132, "Parked outside his son's school, watching through the windshield", "low, tight, a father's cold fear"),
    vo(133, "Parked outside his son's school", "quiet, realising, slower at the dots"),
    solo("R134", "Ryan", [134], "Outside his school, happily taking a box of pies from a kind man; across the street.",
         "cheerful, bright, calling out, carefree teen"),
    vo(135, "Watching a man's hand on his son's shoulder", "very quiet, controlled, a shiver underneath"),
    vo(136, "Watching the man from his car", "quiet, cold respect, a teacher naming a pattern"),
    vo(137, "The man turns and looks straight at his car", "almost a whisper, three words, final"),
    # ---------------------------------------------------------------- 14 TRAIL
    multi("TR", [
        ("Ellis", 140, "a big cop at his desk answering the phone, brisk, casual, a little bored"),
        ("Informant", 141, "an anonymous caller on a payphone, hushed, low, disguised, quick"),
        ("Ellis", 142, "suddenly alert, slower, listening"),
        ("Informant", 143, "hushed, low, quick, then hangs up"),
        ("Ellis", 144, "quick, sharp, a cop's question"),
        ("Ellis", 146, "to himself, slow, surprised, thinking aloud"),
        ("Ellis", 147, "a cop's grin coming back, jokey, natural pace"),
    ]),
    # ---------------------------------------------------------------- 15 under the water tower
    vo(148, "Dusk, sitting alone in the dirt under a dry water tower", "quiet, tired, still"),
    vo(149, "Dusk, under the dry water tower", "quiet, lost, slower"),
    vo(150, "Dusk, under the dry water tower", "quiet, finishing the thought, flat"),
    vo(151, "Dusk, under the dry water tower, thinking of his house", "soft, a memory, a small ache"),
    vo(152, "Dusk, under the dry water tower, an open wallet in his hand", "flat, dry, a bitter fact"),
    vo(153, "Dusk, under the dry water tower", "quiet and slow, the last words heavy; shame turning to steel"),
    # ---------------------------------------------------------------- 16 evening kitchen
    multi("KE1", [
        ("Eva", 155, "home kitchen at dusk; a hopeful wife, quick and bright"),
        ("Zero", 156, "answers at once, flat, quiet, avoiding her eyes; " + ZQ),
        ("Eva", 157, "surprised, indignant, quick"),
        ("Zero", 158, "dry, quiet, bitter irony"),
        ("Eva", 159, "a tired wife at a natural pace, clipped and practical, the question softer, she wants a yes",
         "قسطِ خونه سه روز دیگه‌ست. <short pause> می‌رسیم؟"),
        ("Zero", 160, "answers instantly, warm, much too easy: a reassuring lie; quiet"),
    ]),
    multi("KE2", [
        ("Ryan", 161, "bursting in, excited, fast, proud"),
        ("Zero", 162, "quiet, careful, a beat late, hiding fear"),
        ("Ryan", 163, "teasing, cheerful, quick"),
        ("Zero", 164, "quiet, dry, double meaning"),
        ("Ryan", 165, "suddenly soft and sincere, warm, hugging his dad"),
    ]),
    solo("E166", "Eva", [166], "Evening kitchen; she sends her son to wake his little sister for dinner.",
         "practical, warm, quick, a mother's routine"),
    multi("KITB", [
        ("Ellis", 167, "barging in the kitchen back door; a big loud folksy cop, jokey and warm, natural brisk pace"),
        ("Zero", 168, "quiet, frozen, careful; two words, low", "…چی شده؟"),
        ("Ellis", 169, "answers at once, first joking, then slower and cold, eyes narrowed, the last words quiet and serious",
         "یه خبر رسیده: کوردرو پول‌شویی می‌کنه. <short pause> چیزی دیدی، اول به من زنگ بزن."),
    ]),
    multi("KE3", [
        ("Eva", 170, "defending her husband, quick, a little sharp"),
        ("Ellis", 171, "loud, jovial, laughing, back to joking"),
        ("Ellis", 172, "goes straight on, lower, a cop sharing news"),
        ("Ellis", 173, "walking to the fridge, confident, slower, a promise"),
    ]),
    multi("KE4", [
        ("Ellis", 174, "raising a beer, loud and proud, his motto"),
        ("Zero", 175, "quiet, dry, raising his glass; a private irony"),
    ]),
    multi("KE5", [
        ("Ellis", 177, "pointing at the TV, half-joking, then a cop's warning, slower"),
        ("Zero", 178, "quiet, flat, quick"),
        ("Ellis", 179, "warm, laughing, a brother-in-law's pat on the back"),
        ("Ellis", 180, "softer, noticing, concerned"),
        ("Zero", 181, "quiet, tired, two words"),
        ("Ellis", 182, "warm but firm, slow and clear, a cop's offer"),
    ]),
    multi("KE6", [
        ("Eva", 183, "quiet, after the guests, testing him, flat"),
        ("Zero", 184, "answers at once, too easy, a second lie, quiet"),
        ("Eva", 185, "a beat, quiet, choosing not to ask"),
    ]),
    vo(186, "Night kitchen, after the lie", "quiet, dry, sad understanding"),
    # ---------------------------------------------------------------- 17 garage (V24 reused)
    vo(188, "Night, his garage, an old laptop open on the workbench", "low, focused, certain"),
    # remake 1 (12-09): take 1 ran 6.8 s (0.23 s/letter, three long holds) — natural pace asked
    vo(189, "Night, his garage, reading the copied records", "low and focused at a natural pace, no long holds; a chill on «با رمزِ من»"),
    vo(190, "Night, his garage", "quiet, flat, certain"),
    vo(191, "Night, his garage, understanding", "low, slow, the realisation building"),
    vo(192, "Night, his garage, the truth lands", "very quiet, cold, final"),
    vo(193, "Night, his garage", "quiet, fear held down"),
    vo(194, "Night, his garage, a list of accounts on the screen", "quiet, the numbers becoming people"),
    vo(195, "Night, his garage, a young man's photo on the screen", "softer, a pang, a breath at the dots"),
    vo(196, "Night, his garage", "dry, quiet, a decision forming"),
    multi("RZ", [
        ("Ryan", 197, "his bedroom at night, homework on his bed, cheerful, a little proud"),
        ("Zero", 198, "answers at once, quiet but hard, a father's order; never loud"),
        ("Ryan", 199, "surprised, protesting, quick"),
        ("Zero", 200, "calmer, slower, a teacher's warning, careful"),
        ("Ryan", 201, "innocent, warm, teasing, sincere"),
        ("Zero", 202, "a beat, quiet, gentle, ending the talk"),
    ]),
    vo(203, "Night hallway, looking at his little daughter asleep", "soft, tender, sad"),
    vo(204, "Night hallway", "quiet, resolved, a weight on «مکسه»"),
    multi("EZ", [
        ("Eva", 205, "night, in the doorway between kitchen and garage, arms crossed; quiet, suspicious"),
        ("Zero", 206, "answers at once, quiet, a smooth lie"),
        ("Eva", 207, "sharper, noticing, quick"),
        ("Zero", 208, "dry, quiet, quick"),
        ("Eva", 209, "slower, quiet, a warning dressed as a reminder"),
        ("Zero", 210, "quiet, two words, not looking back"),
    ]),
    # ---------------------------------------------------------------- 18 Old Route 9
    vo(212, "Night, driving the old highway past pawn shops and sodium lamps", "dry, low, a dark city portrait"),
    vo(213, "Night, driving the old highway", "slow, dry, cynical, a teacher's thesis"),
    vo(214, "Night, driving the old highway", "quiet, bitter irony"),
    # ---------------------------------------------------------------- 19 La Burbuja laundromat (Max / Zero)
    multi("LB1", [
        ("Max", 216, "a 24-hour laundromat at night; a jumpy young man, suspicious, street slang, fast"),
        ("Zero", 217, "answers at once, calm, low, slow; a teacher; never matches his energy"),
        ("Max", 218, "defensive, aggressive, quick"),
        ("Zero", 219, "calm, precise, slow, a quiet trap"),
        ("Max", 220, "caught, mumbling, then defensive and quick"),
        ("Zero", 221, "quiet, cold, every word clear"),
        ("Max", 222, "panicky, loud, voice cracking"),
        ("Zero", 223, "calm, slow, precise; a teacher explaining"),
    ]),
    multi("LB2", [
        ("Max", 224, "scared, loud, fast"),
        ("Zero", 225, "quiet, slow, grave"),
        ("Zero", 226, "goes straight on, quiet, cold"),
        ("Max", 227, "bitter, ashamed, quick, voice cracking at the end"),
        ("Zero", 228, "softer, a beat, quiet empathy"),
        ("Max", 229, "suspicious again, quick"),
        ("Zero", 230, "quiet, plain"),
        ("Max", 231, "confused, quieter"),
        ("Zero", 232, "quiet, slow, honest, heavy"),
    ]),
    multi("LB3", [
        ("Max", 234, "scared, quieter, a kid asking for help"),
        ("Zero", 235, "calm, firm, clear, a teacher's rules"),
        ("Max", 236, "worried, quick"),
        ("Zero", 237, "calm, simple, firm"),
        ("Max", 238, "pleading, quick"),
        ("Zero", 239, "very quiet, slow, steel for the first time, a breath at the dots; menace = quieter"),
        ("Max", 240, "a nervous laugh, teasing, fast"),
        ("Zero", 241, "dry, quiet, deadpan"),
        ("Max", 242, "a sudden frightened whisper"),
    ]),
    # ---------------------------------------------------------------- 20 the car, midnight (V25/V26 reused)
    vo(244, "Midnight in his parked car; two business cards on the dashboard", "quiet, weighing, dry"),
    vo(245, "Midnight in his car, remembering the cop's words", "quiet, quoting, flat"),
    vo(246, "Midnight in his car, remembering the baker's words", "quiet, quoting, a chill"),
    vo(247, "Midnight, looking at the police card", "quiet, thinking it through"),
    vo(248, "Midnight, his eyes in the rear-view mirror", "low, bitter, the catch"),
    vo(249, "Midnight, remembering the young man with three hundred dollars", "quiet, heavy"),
    vo(250, "Midnight, looking at the baker's cream card", "quiet, tempted, slower"),
    vo(251, "Midnight, remembering his wife at the table", "soft, aching"),
    vo(252, "Midnight, jaw locked in the orange light", "quiet, cold, the price"),
    vo(253, "Midnight, remembering his son's hug", "soft, breaking a little, a breath at the dots"),
    vo(254, "Midnight, an open flip phone in his hand", "dry, low, the morning's insult coming back"),
    vo(255, "Midnight, his thumb above the keypad", "slower, pride replacing fear for the first time, a breath at the dots"),
    # ---------------------------------------------------------------- 21 next episode + invitation
    vo(258, "Somewhere else in the dark a phone rings and a hand reaches for it", "quiet, ominous, a storyteller's hook"),
    vo(259, "3 a.m., his wife in the garage lit by his laptop", "quiet, dry, regret"),
    solo("V260", "Vincent", [260], "His flashy law office; welcoming a new client with a big grin.",
         "fast, bright, charming, over-friendly, a showman"),
    vo(261, "Night, the dry water tower under the stars", "dry, quiet, cold, a dark promise"),
    vo(262, "Night, two cards and his flip phone on the dashboard",
       "quiet, direct, intimate, asking the viewer; a breath at the dots"),
    vo(263, "Night, the flip phone on the dashboard; he talks to the viewer",
       "dry, low, a hint of a smile; the motto slow and quiet"),
]
names = [it["name"] for it in items]
assert len(names) == len(set(names))
covered = {g for it in items for g in it["beats"]} | set(REUSE) | {176}
voiced = {g for g, b in BEATS.items() if b["spk"] not in ("—", "— (کارتِ پرونده)")}
missing = sorted(voiced - covered)
assert not missing, missing
if __name__ == "__main__":
    print(len(items), "calls:", sum(1 for i in items if "speakers" in i), "multi,",
          sum(1 for i in items if "speakers" not in i), "single;", len(voiced), "voiced beats", file=sys.stderr)
    print(json.dumps({"items": items, "reuse": REUSE, "reuse_piece": {"176": "K2-22"}}, ensure_ascii=False, indent=1))

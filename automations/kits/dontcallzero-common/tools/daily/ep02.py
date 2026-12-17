"""Editorial continuity of The First Lie, keyed to the approved 300-shot script.
Clothes follow story time. A sheet establishes likeness, never a costume mandate.
"""
SHIRT = "Creased olive button-front work shirt, buttoned cuffs. Dried tea spot on the near cuff. No jacket or zipper."
ROBE = "Cream soft wrap bathrobe tied over sleepwear. No outdoor coat, lapels or turtleneck."
JACKET = "Dark office jacket over the same creased work shirt. USB in wearer's RIGHT pocket."
HENLEY = "Plain henley, dark jacket over it."
MAX = "Faded olive bomber over maroon, work trousers."
ELLIS = "Light blue shirt, gray tie slightly loose."
ADELA = "Dark wool coat, plum scarf."
LOOKS = {
 1: dict(ZERO=SHIRT, EVA=ROBE),
 2: dict(ZERO=SHIRT, ELLIS=ELLIS),
 3: dict(ZERO=JACKET, ELLIS=ELLIS),
 4: dict(ZERO=JACKET, VINCENT="Pale coat over a soft black shirt. Gold pinky ring on right hand."),
 5: dict(ZERO="Same creased work shirt. Jacket off, first carried, then draped over chair from L086.", EVA="Soft house sweater."),
 6: dict(MAX=MAX, ZERO=HENLEY),
 7: dict(ADELA=ADELA, ELLIS=ELLIS+" Unbuttoned coat."),
 8: dict(MAX=MAX+" Zipped against the wind.", ZERO=HENLEY),
 9: dict(EVA="House sweater with sleeves rolled up.", ELLIS=ELLIS+" No coat."),
 10: dict(MAX=MAX, ZERO=HENLEY+" Jacket open."),
 11: dict(ELLIS=ELLIS+" Coat on.", ADELA=ADELA+" Scarf drawn close."),
 12: dict(ZERO="Plain henley only. Jacket on wall hook.", EVA="House sweater with cuffs rolled back."),
 13: dict(EVA="Wrap robe over her house sweater.", ZERO="Same plain henley only."),
 14: dict(MAX=MAX+" Open.", ZERO="Same rumpled henley only."),
 15: dict(EVA="Cream wrap robe, one belt end hanging loose.", ZERO="Voice only, remembered, never visible."),
}
# A hand in close-up, a person in a photograph and an actor in the room are different roles.
DETAIL = {
 6:"EVA", 10:"ZERO", 13:"EVA ZERO", 17:"ZERO", 18:"ZERO", 21:"ELLIS", 25:"ZERO",
 30:"ELLIS", 34:"ELLIS", 52:"ZERO", 57:"ELLIS", 71:"VINCENT", 78:"ZERO", 113:"MAX",
 119:"MAX", 122:"ADELA", 139:"ADELA", 157:"ZERO", 167:"EVA", 173:"EVA",
 176:"EVA", 255:"ZERO", 263:"ZERO", 268:"MAX", 270:"MAX", 285:"EVA", 292:"EVA", 300:"EVA",
}
PORTRAIT = {45:["GRAY"], 299:["MAX"], 300:["MAX"]}
# Frame-specific overrides clarify which instantaneous pose will tell the story.
LOCKS = {
 1:"The yellow strap suggests an unfinished zero. The closed black case has a battered lid.",
 4:"Her eyes land on the table. Show a soft robe belt at her waist. Zero is seen from behind in shirt fabric.",
 5:"One readable buttoned cuff with a tea stain is the clue. Eva looks at it. Other cuff may be occluded.",
 6:"One natural hand, back of Eva's index lightly touching the cup, her robe cuff. The cup is cold. No steam.",
 9:"Blind light runs across the same stained shirt cuff. The bright stripe is light, not jewelry.",
 13:"Eva holds one edge. Zero's fingertips slide the opposite edge. Two distinct hands.",
 17:"Hold a breath before contact. His fingertips must not touch the closed lid.",
 18:"His palm lands beside the phone. Keep a visible gap. Never show it opening here.",
 20:"Return to the first framing, same hinge, strap attachment, scratch and direction of light.",
 45:"Gray appears only as an illustrated board photo. No one in the room enters this insert.",
 52:"Right hand presses the USB inside his own RIGHT jacket pocket. Show fabric tension and the edge, no text.",
 54:"Elbow remains pinned over his RIGHT pocket. His calm face contradicts that gesture.",
 57:"Only Ellis's hand and the pen. One grain of sugar on the cuff, as in his introduction.",
 71:"Vincent's hand alone, gold ring on the RIGHT little finger. The card stays blank.",
 78:"Card corner meets the drive in his own RIGHT pocket. Keep the objects distinct, freeze before insertion.",
 79:"The cream card goes into his own LEFT pocket. His right hand releases it. USB stays on his right.",
 95:"Card comes from the LEFT pocket of the same unworn jacket draped over the chair.",
 222:"Jacket on a hook, unworn. A loop of the yellow phone strap protrudes. No person on screen.",
 263:"Zero's everyday phone. No yellow strap and no flip hinge.",
 298:"Exactly 47 anonymous account icons in aligned groups 10+10+10+10+7. No numerals. Keep rows readable.",
 299:"Max appears only in the illustrated preview. Preserve the same five rows of icons, sharp eyes in the inset.",
 300:"Eva's wrist and a tap. Same screen layout and inset portrait of Max. No text. Black cut happens in editing.",
}
# Dramatic turn, spatial reference, focal beat numbers within the scene.
BEATS = [
 ("Eva understands that he waited all night.", "Door right, blinds left. Cross the table only via a neutral overhead.", [2,6,10,15,18,20]),
 ("Ellis makes the callback official.", "Keep the cold office and warm kitchen on opposite eyelines.", [1,5,13,19]),
 ("Zero denies the copy and Ellis stops smiling.", "Stay on one side of the table. Cup and pocket carry the reversal.", [1,11,12,14,15,17]),
 ("The second secret cannot go into the same pocket.", "Keep Vincent behind the glass. Track real left and right on Zero.", [2,11,18,19]),
 ("Eva steadies the box that hides the card.", "Same table scratch. Chair and jacket stay on Zero's side.", [3,6,15,19]),
 ("Max admits his money is frozen.", "Anchor on the return tray and separate the two reflections.", [2,3,6,15,19]),
 ("Adela insists the receipt carry her own name.", "Keep steps, railing and wet ink on one axis.", [2,12,17,19]),
 ("Max lets the bus leave rather than let Zero evade him.", "Keep both men on the curb. The empty lane is the cost.", [2,7,16,17]),
 ("Eva refuses to give Ellis an alibi.", "Keep her kitchen warm and his landing green, eyelines opposed.", [2,7,13,16]),
 ("Max sets a condition for trusting Zero.", "Bench and window frame the first real agreement.", [3,10,15,18]),
 ("Adela asks for a call even without an answer.", "Return to the glass and the railing in colder dusk light.", [1,8,15,19]),
 ("The open laptop takes the place of a dinner guest.", "Hold the line of the table. Screen turned away from us.", [1,2,8,17]),
 ("The pause over a bill makes Eva ask about the laptop.", "Same kitchen, chair and envelope. Guard the dark hallway.", [2,8,14,16]),
 ("Max asks Zero to stay on the line.", "Contrast the cold steps with the warm hall. Everyday phones.", [1,3,14,18]),
 ("Eva chooses to keep her own evidence.", "Kitchen at 3 a.m. Only Eva present. The screen stays hidden until L298.", [1,10,15,18,19,20]),
]
# Localized practical sounds, each relative to a named shot. No score under the lie.
CUES = {
 1:"phone_buzz", 3:"phone_buzz", 6:"cup", 10:"phone_buzz", 13:"rustle", 17:"phone_buzz",
 20:"phone_buzz", 21:"click", 25:"click", 30:"rustle", 34:"thump", 44:"cup", 52:"rustle",
 57:"click", 60:"click", 69:"creak", 78:"rustle", 82:"rustle", 86:"creak", 96:"rustle",
 103:"metal_tap",110:"click",113:"metal_tap",119:"metal_tap",132:"rustle",139:"rustle",
 157:"rustle",162:"buzzer",173:"click",176:"rustle",215:"rustle",228:"cup",242:"rustle",
 247:"cup",255:"key_tap",263:"buzzer",270:"rustle",276:"rustle",277:"thump",281:"clock_tick",
 285:"rustle",289:"rustle",294:"creak",295:"click",300:"shutter",
}
# Same-location or object references, visual support only, never substitution.
MATCH = {4:2,5:2,6:4,7:4,8:2,9:5,10:1,11:4,12:2,13:5,14:2,15:7,16:7,
         17:1,18:1,19:4,20:1,23:1,24:2,25:1,52:41,54:41,57:44,62:41,78:52,
         79:78,83:62,85:79,86:83,95:86,99:81,142:106,183:106,222:106,299:298,300:299}

# Restricted moves. Preserve static evidence inserts, uncomfortable holds and the decisive denial.
# Each silent move has a destination. These are editing instructions, never extra image requests.
CAMERA = {
 2:("push","Weight of waiting on Zero's face"), 7:("push","Eva has felt how cold the tea is"),
 15:("push","Eva stops asking and understands"),19:("pull","Leave him alone beside the phone"),
 26:("push","A familiar voice in an empty office"),41:("push","Cross the threshold with Zero"),
 55:("push","Last trace of the smile vanishes"),60:("pull","Separation behind frosted glass"),
 62:("pull","Make him smaller beside the trucks"), 75:("push","A friendly offer becomes a debt"),
 86:("push","Set up the pocket at the edge of the chair"),99:("push","Eva notices the rocking box"),
 106:("pull","Measure distance before Max confides"),115:("push","Max admits the cost"),
 137:("push","A promise becomes personal"),156:("push","Max has chosen to stay"),
 164:("push","The question closes in"),183:("pull","Both men share the bench"),
 197:("push","A condition replaces a favor"),219:("pull","Leave Adela waiting"),
 221:("pull","A computer occupies a dinner place"),242:("push","The bill returns"),
 254:("push","Eva changes the question"),278:("pull","The stairwell dwarfs Max"),
 291:("push","She must decide to look"),295:("push","Screen glow reaches her eyes"),
}

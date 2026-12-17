"""Camera blocking for the signed daily boards. No generated artwork or dependencies.

The map is a set of coordinates, not a second style/identity reference. Coordinates
are thousandths of the actual frame, measured from its top left. The diagram uses
anonymous flat marks with no letters, faces, clothes or line art. Only ChatGPT Chat
makes production art. Changes to the board still go through the director's checks.
"""

import math
import re
import struct
import zlib

VERSION = "frame-plan-1"
LAUNDRY_WIDE_CUE = (
    "The bench runs lengthwise along the aisle, parallel to the washer fronts. "
    "Its seat faces the washer row across the aisle, and this end-of-row camera sees its short near end. "
    "Let Zero tip his lowered chin diagonally toward that seat in the gap between the figures. "
    "Max stands farther to the right of Zero's line of sight."
)
EP02_RETRY_CUES = {
    'L014': ('From standing Eva’s eye height look down enough to see the crown, shoulders and the broad top surface '
             'of the table. Seated Zero’s eyes rise to meet Eva just beside the lens. His raised bare right '
             'fingertips cast a separated shadow on the paper. Keep the whole envelope at midframe and the rust '
             'tea spot above his cuff button. At right keep the doorway open to the dark hallway.'),
    'L025': ('The open handset is edge-on, display turned away. See both ends of the diagonal tabletop scratch '
             'and air between it and the suspended hinge. One continuous yellow cord leaves the hinge to the right '
             'and curls outward across the far side of the table. It ends in one frayed tip far right. The cord '
             'stays on that side so the wood and air directly under the hinge remain clear.'),
    'L071': ('Camera on the yard side looks through the closed passenger pane. Vincent’s right sleeve, pinky ring '
             'and card are all inside the car and behind the blue pane. Put a faint yard-light reflection on '
             'the pane in front of the card corners. See the passenger-side frame outside the grip. Keep the '
             'card blank, its near edge lifted against the inner side of the glass.'),
    **dict.fromkeys(('L081', 'L082', 'L099', 'L100'),
                    'Use the same low, plain rectangular warm tan kraft receipt box throughout this action. '
                    'Its flat unlabelled face has only simple folded board seams. Keep the cream papers and '
                    'envelope from the signed action. No wooden slats, brass plate, hardware or card dividers.'),
    'L111': ('Only one long bench. Follow its single seat from the empty near end to the far slats directly under '
             'Zero’s hips. Both knees and soles extend screen left toward the window-side washers. He turns his upper '
             'chest and head back toward Max. Each empty open hand stays on its own knee. '
             'Max holds both raised coins together in one pinch. Separate their exposed rims above the same '
             'thumb and fingertip, with both coins clear of the washer and its slot.'),
    'L116': ('The window-side washers are across the aisle outside this reverse. Behind Zero’s shoulders use '
             'the solid-wall side and none of the front windows. Let any visible chrome catch different '
             'soft blue glints, with no second readable profile of Zero. The phone is just outside the picture '
             'and its glow lands on the upper jacket below his beard.'),
    'L119': ('All of these are the same silver nickel-colored coins already seen dropping in the chrome return tray. '
             'Use neutral bright silver rims under cold shop light. In Max’s cupped hand and on the lip they '
             'remain one silver set, with one flat coin left at the lip.'),
    'L195': ('Show Max from his left side, with only his near eye fully visible. He faces seated Zero offscreen right. His eyes angle slightly '
             'down toward Zero. His strap fist sits on the outside knee, clutching the doubled short strap near '
             'the buckle. The far knee hides his free hand. Frame the full hanging bag with clear air below and a '
             'generous margin on the left. Keep the bag base above the seat edge and the bench gap open on the right.'),
    'L278': ('From pavement behind Max, both same railings converge at the short landing directly beneath the '
             'apartment entrance from the scene master. Include the doorway at the top inside that frame '
             'and its warm light spilling onto the landing, while the near steps stay in blue street spill. '
             'He climbs toward that doorway, phone to his left ear, overnight bag brushing his right leg.'),
}
_ACTORS = {"Z":"Zero", "F":"Eva", "M":"Max", "E":"Ellis", "A":"Adela", "V":"Vincent"}
# One row per signed panel. Percentages for compact review against the board.
# Z32,21,18,r[,65] = Zero head centre x,y, height, look right, [body base].
# Zs12 = shoulder occlusion, no second face. Zb = distant back/silhouette.
# hand/cup/... followed by centre x,y,width,height. Only framed details.
# Depth order is background, cast, objects, hands, foreground shoulder.
# Positions describe the image plane, never anatomical left/right.
_EP2 = """
001 phone47,33,23,36 cord65,43,16,24 envelope23,19,29,25
002 Z34,23,10,r,55 table50,49,82,6 hall82,24,17,45
003 phone49,37,35,15 cord71,39,12,16
004 Zs11 F67,23,14,dl hand64,46,5,7 hand70,46,5,7 door68,32,28,61
005 Z32,23,17,r F68,26,17,dl cuff41,45,9,8 hand49,45,6,7
006 hand56,34,21,23 cup37,34,20,30
007 F59,30,44,l
008 Z41,30,43,ul
009 Z32,25,17,r F68,22,17,dl cuff42,40,9,7 hand49,40,6,7
010 hand65,36,23,22 phone34,36,30,15
011 F58,20,17,dl hand62,43,6,10 phone47,53,13,6
012 Z41,21,20,dr hand46,44,9,9 envelope54,48,23,12
013 hand30,26,21,16 hand70,44,21,16 envelope50,34,28,27
014 door84,23,15,32 Z43,24,20,ur hand48,36,9,7 envelope53,46,24,13 table50,73,100,54
015 F60,30,45,l
016 F60,23,24,l
017 hand36,25,26,22 phone57,45,26,16
018 hand35,34,20,34 phone61,36,18,33
019 Z32,28,11,dr F75,19,10,dl,60 hand42,46,6,5 hand69,39,4,6 phone50,46,8,4 hall80,31,20,57
020 cord58,37,29,40 phone30,17,32,34

021 hand28,34,26,22 keypad46,35,19,32 letter69,32,20,33
022 E42,20,19,r receiver36,41,9,20 hand35,43,7,9 letter57,43,14,16 hand52,38,7,8
023 phone45,37,31,17 cord69,41,16,12
024 Z38,23,13,r hand43,44,7,6 envelope54,45,14,8 hall79,26,23,49
025 hand36,38,25,23 phone51,30,19,34 hinge51,45,5,4 scratch51,51,25,8 cord74,43,22,10
026 E43,28,35,r receiver31,29,8,36 hand29,39,9,14
027 Z56,24,24,l phone47,25,5,22 hand45,32,7,10
028 cup40,30,19,31 crescent56,44,13,10 letter63,47,38,12
029 E43,22,19,dr receiver35,23,6,21 hand34,29,6,8 hand58,46,7,5
030 hand37,27,25,23 letter65,44,70,19
031 E34,22,21,dr receiver27,23,7,24 hand25,28,8,10 letter49,46,21,8 chair77,33,21,39
032 Z60,22,17,l phone54,23,5,17 hand53,28,6,8 envelope39,48,23,11
033 Z50,22,27,d phone40,22,6,25 hand38,30,8,11 envelope50,50,28,14
034 boot49,29,34,23 rail52,44,51,6
035 E37,16,8,r,62 receiver33,17,4,10 hand32,19,4,5 boot51,50,10,7 chair59,39,18,37
036 Z58,25,29,l phone68,25,7,27 hand69,33,8,11 hall52,33,44,62 chair45,51,39,9
037 E45,26,33,r receiver34,25,8,33 hand32,34,10,15 tie45,50,7,12
038 Z59,19,18,l phone66,20,5,17 hand67,25,6,8 hand47,51,8,6
039 E40,20,15,dr receiver34,20,5,17 hand34,25,5,7 hand55,36,6,7 chair64,45,19,26 letter72,33,12,10
040 Z51,17,12,dl phone45,33,6,10 hand45,35,5,7 cord45,42,5,5 envelope35,50,15,8 cup66,46,6,11 chair60,37,13,9

041 Zb56,14,8,-,63 hand66,24,5,9 glass76,32,30,64
042 E56,20,20,l hand45,40,8,8 hand52,36,8,9 cuff54,42,8,6
043 Z38,27,32,r hand59,32,10,23 glass79,31,40,62
044 Z30,19,11,dr E70,23,12,l cup48,46,6,10 hand37,35,5,6 chair34,44,15,22 hand61,37,6,6 cuff67,37,6,6
045 photo29,25,25,41
046 Zs10 E63,23,19,ul hand56,46,8,7 cup43,42,9,14
047 Z42,26,31,ur
048 E57,28,40,l
049 phone48,41,25,16 pen68,38,12,5 cup29,29,15,26
050 Z30,23,14,dr E70,22,14,dl phone66,46,11,5 hand66,42,6,6 cup44,43,7,12 cup54,43,7,12 hand56,39,6,6
051 E52,25,32,c tie52,55,9,17
052 hand36,24,21,22 drive49,34,8,11 pocket52,39,40,16
053 Z40,24,26,dr cup64,51,15,23
054 Z43,23,22,r pocket34,50,10,10
055 E54,28,37,dl
056 Zs11 E63,22,19,l cup46,43,12,19 cup61,43,12,19
057 hand34,29,23,20 pen53,34,32,7 cuff19,28,14,18 cup70,16,11,10 cup84,16,11,10
058 Z31,30,10,dr,57 E68,17,9,l,64 door76,31,24,60 hand74,34,5,5 table43,47,42,6
059 Z46,19,13,r E68,20,12,l door64,32,34,63 pocket40,46,8,9
060 E63,20,10,l Zb42,19,8,-,51 glass42,27,28,54 hand54,37,5,6 cup59,46,11,17 cup72,46,11,17

061 Z63,34,6,l,64 car53,46,27,19 trucks32,19,44,25 fence48,31,96,55
062 Z62,27,31,l lamp79,31,9,10
063 Z66,20,13,l V32,22,10,r car57,44,64,27
064 Z63,18,14,dl handle48,39,9,5 hand48,47,5,8
065 V43,25,32,r
066 Z58,25,26,ul mirror30,48,17,11
067 V43,27,35,r
068 Z58,25,34,l mirror28,43,17,11
069 wire49,31,14,22 fence21,31,34,62
070 Z56,17,15,ul pocket47,46,7,9 pocket65,46,7,9
071 glass56,31,76,53 hand35,39,23,21 card54,30,27,17
072 V46,21,24,r card49,42,13,9 hand40,43,9,9
073 Z58,17,15,dl pocket50,46,7,9 pocket67,46,7,9 card31,38,10,5
074 V42,21,22,dr card49,40,12,10 hand42,41,9,9 pocket53,46,11,6
075 V30,20,13,r Z70,21,14,l card50,40,12,7 hand39,40,7,6 hand58,40,7,6
076 Z58,22,23,dl card42,31,13,9 hand34,31,7,9
077 V22,17,9,l,64 Z67,19,9,l,64 card60,42,6,5 hand60,39,4,6 car69,38,51,25
078 hand32,22,20,21 card46,33,24,18 drive63,46,10,8 pocket61,51,34,14
079 Z47,17,16,l card57,41,8,8 pocket57,45,12,8 hand48,41,8,7
080 lamp53,44,30,12 glass60,25,77,50

081 F55,21,15,dl box51,44,21,11 hand39,43,6,7 hand63,43,6,7
082 box62,31,32,27 envelope32,28,25,24
083 Z35,20,13,dr jacket45,40,15,20 box68,45,19,13
084 F57,22,20,l hand59,43,7,8 envelope53,48,22,10
085 jacket54,34,38,40 hand40,32,14,15 pocket52,35,18,11
086 Z39,21,17,r jacket59,45,21,26 pocket57,37,11,6 hand50,36,7,8 chair60,46,25,22
087 Zs10 F60,22,21,dl hand57,42,8,8 envelope50,47,23,12
088 Z40,21,21,dr envelope55,44,18,14 hand43,43,9,9 hand66,43,8,9
089 Z31,21,14,dr F69,22,15,dl bill50,38,17,16 hand40,35,6,7 hand58,46,6,5 envelope49,52,22,7
090 bill45,25,90,50
091 Z50,23,30,d bill48,48,34,12
092 F54,23,24,l kettle86,39,19,26 hand86,23,8,9
093 Z32,26,12,r F70,19,11,r bill43,45,15,8 hand38,42,5,5 envelope44,48,18,7 kettle76,36,10,15 hand76,27,5,6
094 kettle51,33,31,31 stream59,14,4,28
095 Z38,21,17,dr card53,37,9,6 hand46,35,7,7 pocket54,42,13,7 jacket58,42,21,26 bill72,52,16,6
096 hand36,28,21,21 card55,34,22,13 envelope54,49,35,10
097 hand32,31,18,14 card46,34,16,8 box57,42,32,25
098 hand37,20,15,13 bill49,36,26,29 box53,36,34,32
099 hand35,23,13,12 hand71,43,12,9 bill46,36,20,25 box55,46,34,11
100 hand35,32,14,12 hand69,23,14,12 box54,46,33,12 bill46,36,19,24

101 drum51,34,34,56 cuff50,16,12,11
102 M63,19,16,dl slot46,34,2,10 coin47,34,4,6 hand53,34,8,6 tray43,47,15,5
103 coin54,31,11,19 tray48,44,42,13
104 M61,21,23,l slot43,32,7,13 hand49,32,9,10
105 M61,26,15,l hand47,43,7,9
106 Z26,18,9,dr,65 M72,19,9,l,65 hand19,41,4,7 hand33,41,4,7 slot82,30,4,7 bench49,36,7,9
107 M66,25,16,l hand52,38,7,8 coins51,35,5,5
108 Ms89 Z30,19,10,r,65 hand23,42,5,6 hand37,42,5,6 hand69,34,12,12 coins62,34,7,7 slot62,46,5,13
109 M64,21,21,l hand50,32,9,8 coins46,32,5,5 slot44,41,6,10 door20,30,18,46
110 latch47,41,19,11 door47,24,50,47
111 bench32,47,19,14 Z32,26,10,ur,58 M71,17,9,l,64 hand20,42,5,5 hand26,45,5,5 hand75,32,6,6 coin74,29,3,4 coin76,28,3,4 slot82,34,4,7
112 Z43,25,29,ur
113 hand34,31,20,17 coin49,34,9,15 coins65,25,17,20 tray50,36,61,35
114 Ms89 Z30,24,12,dr hand23,46,5,5 hand37,46,5,5 phone57,37,11,22 hand66,43,10,10
115 M57,19,21,l phone49,40,9,19 hand56,45,8,9
116 Z41,26,29,ur bench45,55,70,8 reflection82,35,10,12
117 Z28,30,11,ur,64 M69,16,10,dl,65 phone48,38,6,11 hand53,38,6,6
118 M59,22,24,l phone45,36,8,18 hand51,39,7,10
119 hand50,24,21,17 coin32,29,8,6 hand54,48,23,18 coins54,45,13,8 tray46,33,56,8
120 Z35,23,10,c,52 M63,23,10,c,52 hand60,40,5,5 coin49,48,11,6 tray49,53,52,8

121 A44,15,8,r,62 bag52,42,10,16 rail71,33,32,5
122 hand37,29,25,20 envelope56,34,32,27 rail47,52,68,6
123 A42,26,32,r
124 A32,20,13,dr E69,23,13,dl board50,38,16,14 hand41,39,6,6 hand60,39,6,6 rail51,48,80,5
125 E59,20,21,dl board50,41,20,12 pen51,29,5,13 hand55,32,8,7
126 A42,21,20,dr envelope42,41,17,15 hand35,42,7,9 sheet63,37,17,8
127 A43,20,19,r envelope40,41,16,16 receipt56,41,12,16 hand33,44,7,9 hand63,44,7,9
128 E55,19,21,dl board46,47,20,13 pen49,32,7,10 hand55,32,8,7
129 A43,18,19,dr note50,34,12,11 envelope49,44,19,14 hand37,43,8,9 hand57,32,7,8
130 A34,19,14,r E68,23,14,l note37,33,8,9 pocket37,39,10,6 hand42,35,6,7 pen60,34,4,11 hand63,39,6,6
131 A44,23,25,ur hand46,44,9,10 clip19,48,10,6
132 sheet51,28,30,18 board50,36,37,24 clip36,30,6,12 rail49,51,60,6
133 E58,22,18,l pen52,36,6,11 hand58,37,7,7 board45,44,23,10 rail55,50,73,4
134 A41,21,22,dr hand52,38,7,9 board68,45,17,11
135 A30,20,14,dr E70,23,14,dl hand41,37,7,7 hand61,36,7,8 board50,41,17,11 pen55,36,5,11
136 splash48,39,11,15 step44,29,71,9 rail81,22,9,42
137 E60,20,20,l receipt42,38,16,13 hand53,39,8,8 rail49,51,73,4
138 A32,21,15,dr E69,23,15,dl receipt49,40,16,9 hand39,40,6,7 hand58,42,6,6 hand58,30,6,6
139 hand35,35,21,21 receipt55,29,24,16 envelope59,41,29,16
140 A33,24,8,l,65 E69,13,8,l,55 bag25,46,9,14 receipt36,36,6,7 hand39,37,4,5 rail65,36,45,4

141 M68,21,11,r,63 map79,28,15,21 hand84,20,5,6 bag57,52,12,19 bench55,43,45,4
142 Z28,15,9,r,65 M68,26,9,l,64 ticket37,44,6,5 hand35,40,4,6 map79,30,14,19 hand76,36,5,5 bag58,54,10,15
143 M57,23,24,l map77,25,15,22 hand66,31,7,9
144 Ms89 Z34,18,15,r hand46,42,7,6 ticket54,42,10,6 bench68,48,29,5
145 hand36,41,11,9 M61,21,17,ul hand42,49,7,6 hand70,49,7,6 ticket50,41,17,8
146 M57,28,36,ul map79,33,12,21
147 shadow41,32,62,34 seam63,33,4,42
148 Z36,21,21,r hand49,43,8,8 ticket60,43,14,8
149 M65,22,14,r ticket34,39,12,7 hand23,39,10,8 hand60,38,7,8 strap60,40,10,11 bag60,52,16,15
150 Z29,16,10,r,65 M70,18,10,r,65 ticket45,34,8,5 hand38,34,5,6 bag61,44,12,17 strap63,31,4,16
151 M55,15,9,l,64 bag45,40,14,21 strap47,26,5,12 boot67,58,12,8
152 Z33,19,13,r M67,19,13,dl ticket49,44,10,6 hand41,44,6,7 strap74,35,5,19
153 Z29,15,9,r,65 M67,24,10,l,64 ticket39,43,7,5 hand36,40,5,6 strap73,39,5,15
154 bracket51,38,19,15 curb48,23,83,8
155 Z26,20,16,r M72,26,11,l jacket32,39,19,16 hand33,49,7,7 ticket38,53,8,5 bag55,41,15,16 hand60,32,6,6 bench63,51,41,5
156 M62,21,19,ul hand51,43,7,8 strap49,43,12,8 bag47,53,22,13
157 hand33,33,25,22 ticket54,35,27,17
158 Ms90 Z40,21,20,dr ticket49,48,10,6 hand43,47,8,8
159 M61,21,16,l bag61,44,23,15 hand54,37,7,7 hand68,37,7,7 bench38,51,29,5
160 Z34,23,11,r,62 M67,23,11,r,62 hand29,42,5,5 ticket31,40,5,4 bag66,42,16,13

161 F39,19,9,dr,64 bill51,45,18,9 hand41,44,6,6 box61,40,14,14
162 phone39,37,26,12 plate65,40,25,8 bread67,33,16,8
163 E62,16,8,l,64 phone59,16,3,8 hand58,19,4,5 tie63,27,4,13
164 F39,20,19,dr phone34,20,5,17 hand33,25,6,8 hand52,44,7,6 bill60,45,20,8
165 E60,25,22,dl phone68,25,6,20 hand69,31,7,8
166 F42,20,20,dr phone49,20,5,18 hand50,25,6,8 hand44,45,7,6 bill54,46,19,9
167 hand35,31,21,17 bill52,37,26,13 box74,28,17,25
168 F39,18,15,r phone45,18,5,14 hand46,22,5,7 hand52,43,7,6 bill55,45,16,8
169 F42,26,31,ur phone35,27,4,22
170 E60,21,17,l phone54,21,5,16 hand53,26,6,7 rail49,44,75,5
171 E59,22,21,dl phone51,22,6,20 hand50,28,7,8 hand68,42,8,7 rail68,48,41,5
172 E57,21,20,dl phone68,34,6,18 hand70,39,8,9
173 hand64,34,26,20 knob44,31,17,27
174 E60,17,13,l phone55,17,4,13 hand54,21,5,6 rail42,50,52,4
175 E56,24,28,l phone46,24,7,26 hand45,32,8,12
176 hand30,29,23,16 bread51,35,18,20 plate51,35,31,46
177 F43,18,18,dr phone37,19,5,17 hand36,24,6,8 bread52,27,9,9 hand57,31,7,7 plate59,48,20,6
178 F40,19,17,r phone36,19,3,14 bread57,38,10,6 hand50,39,6,6 plate58,47,18,6
179 E42,16,14,r phone37,16,4,14 hand36,20,5,7 hand50,45,6,7
180 F45,19,16,dr phone51,19,5,16 hand52,23,6,7 bill42,46,18,9 hand34,44,6,7 plate63,48,19,6 bread64,42,11,5

181 crack56,31,9,13 post56,46,8,16
182 M28,23,11,d,62 bag52,52,15,19 bench49,39,62,5
183 M25,23,10,d,62 Z75,23,10,l,62 bag50,52,13,18 bench50,39,62,5
184 M43,27,34,dr
185 Z57,21,18,l hand48,43,7,6 hand66,43,7,6
186 M42,27,33,dr
187 M38,26,32,ur
188 Ms12 Z61,24,24,l
189 Z55,28,37,dl
190 crack68,33,7,9 post68,45,7,15 glass51,20,78,40
191 M44,27,35,ur
192 hand43,34,19,16 sleeve55,38,33,17
193 M38,20,17,r hand49,46,7,8 strap59,47,10,9
194 M36,23,11,r,62 Z68,23,11,l,62 hand45,32,5,6 strap45,38,8,8 bag45,48,13,14
195 bench65,59,46,8 M49,23,16,dr hand38,45,7,6 strap35,48,7,6 bag30,52,15,12
196 Z57,21,21,l hand47,45,8,7
197 Ms12 Z62,23,20,l bench45,48,26,5
198 boot42,37,24,15 bag61,34,25,24 strap72,44,18,8 bench49,17,71,7
199 M40,23,16,d Z62,23,16,l bench47,48,55,5
200 M41,22,10,c,62 Z59,22,10,c,62 bag34,53,12,16 bench50,40,52,5

201 bench48,44,42,12 window47,19,21,20 reflection54,20,21,20
202 A68,14,9,l,64 hand71,20,4,5 hand61,37,5,5 groceries61,48,11,17 bag77,34,9,15
203 E30,15,9,r,64 A70,15,9,l,64 hand22,39,4,7 hand38,39,4,7 hand76,29,5,6 hand63,37,5,5 groceries63,49,11,17
204 Es11 A61,24,25,l
205 E45,24,27,r tie45,46,9,16
206 As91 E40,24,25,r
207 A52,17,14,l hand55,34,6,7 hand44,34,6,7 groceries54,48,14,18 bag67,31,11,17
208 E36,17,14,dr hand50,41,7,9 bench60,55,37,5 window74,18,12,13 reflection79,19,12,13
209 E39,26,31,ur window74,14,14,15 reflection79,15,14,15
210 E30,16,10,r,63 A72,16,10,l,63 hand78,35,5,6 groceries78,47,12,17 bench52,46,23,7
211 E45,28,37,r
212 hand61,23,10,9 groceries51,38,25,28 bench45,55,77,5
213 A54,27,34,ul
214 E42,19,17,dr book49,39,10,11 pencil49,34,3,11 hand45,36,7,7 pocket50,45,14,6
215 book46,32,36,36 pencil65,32,4,27
216 E41,18,18,r book51,45,20,10 pencil51,34,5,12 hand42,36,7,7 hand60,46,7,6
217 A59,17,14,l hand66,36,6,6 groceries66,50,15,20 book12,41,24,16
218 E41,18,19,dr book54,39,14,14 pencil48,31,5,12 hand44,36,8,8 post62,31,6,62
219 E34,15,8,c,64 A69,15,8,c,64 book39,29,8,9 hand35,30,4,5 hand61,37,5,5 groceries58,46,13,17 bench55,56,35,4
220 E31,14,9,r,63 A70,14,9,l,63 groceries59,39,12,15 hand59,29,5,5 bench50,53,35,5 book24,42,7,10 hand24,36,5,5

221 laptop43,26,28,20 plate30,47,17,17 plate70,35,18,19
222 cord48,27,16,19 pocket48,41,29,11
223 Z39,23,23,dr laptop63,42,22,22
224 Z34,20,18,ur drive52,46,6,5 hand43,44,8,7 laptop68,38,26,20
225 spoon50,38,24,6 plate24,41,24,7 plate76,41,24,7
226 Z28,26,11,r F69,17,12,dl dish53,44,19,11 hand42,40,5,6 hand64,39,5,6 laptop29,40,16,14
227 F60,19,17,l dish50,39,100,10 plate34,51,18,6 drive74,50,7,6
228 Z34,20,17,dr coaster51,45,13,5 hand42,45,8,6 dish65,41,29,15 laptop90,33,15,28 drive82,46,5,3
229 F63,18,14,dl coaster47,50,14,6 dish56,37,27,13 hand41,33,6,7 hand71,33,6,7
230 Z39,22,18,ur hand42,46,7,6 coaster51,48,13,6 dish66,37,28,13
231 F59,20,19,l dish50,44,100,11 table52,54,57,4
232 Z30,26,11,dr F69,16,10,l laptop44,39,10,14 dish66,32,15,9 hand57,31,4,5 hand75,31,4,5 chair58,49,14,15
233 Z44,20,10,d,62 table56,35,54,5 boot40,57,8,6 boot53,57,8,6
234 Z39,20,19,dr laptop57,45,26,10 hand48,37,7,7
235 hand44,43,16,10 drive45,42,8,5 laptop55,23,34,8 plate27,49,22,7
236 Z31,18,12,dr F71,16,11,l laptop45,39,18,5 hand35,39,5,5 drive24,41,4,6 pocket24,45,9,5 hand24,37,5,7 dish69,33,16,9 hand60,32,5,5 hand78,32,5,5
237 Z29,22,12,dr F70,16,11,dl dish52,44,17,9 spoon39,46,8,4 hand35,41,5,5 hand68,35,5,5 towel64,36,11,7 plate28,46,12,4 plate74,46,12,4
238 Zs11 F67,20,17,dl spoon50,40,23,5 hand37,39,9,8 hand60,42,8,7
239 F60,19,18,dl spoon46,39,16,5 plate49,46,23,6 hand57,37,7,7 hand37,44,6,6
240 Z33,22,10,r,63 F67,23,10,l,63 plate41,39,12,5 plate60,39,12,5 table50,44,45,5

241 laptop47,33,26,6 table50,39,58,5
242 F62,20,20,dl bill46,36,13,11 hand53,35,7,7 box54,47,19,10 envelope32,49,18,6
243 Z40,19,17,dr plate53,39,22,6 plate53,47,22,6 hand43,35,7,7
244 F59,19,16,l bill51,43,17,15 hand43,35,6,6
245 hand35,24,17,12 plate50,32,31,6 plate50,42,31,6
246 F60,26,31,dl
247 plate46,29,44,8 plate52,37,44,8
248 Z43,25,30,dr
249 F59,18,18,dl bill45,41,18,18 hand38,45,7,7
250 F56,27,34,l
251 Z43,18,18,r towel46,37,15,12 hand38,37,7,8 hand54,37,7,8
252 Fs89 bill48,32,22,12 envelope49,43,28,15 hand33,36,12,10 hand61,30,10,9
253 Z27,18,12,r F72,20,13,dl towel34,37,10,13 hand34,33,5,6 laptop47,44,19,5 envelope66,44,14,7
254 F62,20,17,l hand56,41,7,7 envelope49,45,20,9 laptop29,53,24,5
255 hand40,24,20,17 laptop54,38,64,10
256 Z38,19,17,r hand49,41,7,7 laptop59,47,28,6
257 Z42,17,13,l hand31,31,5,6 towel23,39,11,15 rail23,31,18,4 laptop68,48,21,5
258 hand67,24,13,13 phone61,41,13,18 envelope39,38,26,18
259 Z36,19,17,r hand52,30,7,8 switch57,30,8,13
260 laptop41,48,36,6 envelope54,28,22,14 phone73,28,11,12

261 M42,20,10,d,54 bag56,45,12,16 step50,55,72,5
262 boot39,40,18,14 bag58,33,22,27 hand54,16,11,9
263 hand41,33,25,19 phone54,31,12,31
264 Z39,21,19,r phone32,21,5,18 hand31,27,6,8 door80,29,20,57
265 M57,23,26,dr phone66,23,6,23 hand67,30,8,10
266 Z42,24,27,r phone32,24,7,25 hand31,32,8,10
267 M58,24,20,ul phone66,24,6,19 hand67,30,7,8 lamp44,9,7,7
268 hand43,29,17,14 envelope50,34,26,19 bag50,35,42,35
269 M60,17,15,ul phone65,17,5,15 hand66,22,5,6 hand50,41,7,6 envelope51,44,18,7 bag52,50,24,13
270 hand39,19,18,11 envelope52,38,35,23 bag52,49,52,17
271 M50,22,22,dl phone58,22,6,20 hand59,28,7,8 hand42,40,8,11
272 Z36,12,8,r,59 phone33,12,3,7 hand32,15,4,5 boot40,55,9,6
273 Z43,24,25,dr phone34,24,6,23 hand33,31,8,10
274 M57,20,16,u phone63,20,5,16 hand64,24,6,7 hand49,39,7,8 envelope52,43,17,11 bag53,46,26,18
275 Z41,17,14,r phone36,17,5,14 hand35,21,5,6 hand52,42,7,10
276 M58,17,15,dl phone64,17,5,15 hand65,22,5,6 hand48,36,7,7 envelope47,43,16,13 bag49,51,25,12
277 M54,18,12,ul,59 phone59,18,4,12 hand60,22,5,6 hand46,29,5,6 strap43,35,5,13 bag40,46,13,16 boot58,56,10,6
278 door57,17,25,33 step52,55,80,10 Mb56,20,8,-,62 phone53,19,4,9 hand52,22,4,5 bag65,42,11,16 strap62,31,4,14
279 Z43,21,21,r phone35,21,6,20 hand34,27,7,9
280 notch50,39,9,7 step50,42,72,7

281 clock49,32,27,48
282 F52,17,11,l table50,49,56,5
283 F60,25,28,l
284 envelope38,31,27,22 phone62,31,13,28
285 hand36,31,18,15 bill51,32,22,18 envelope55,39,28,21
286 F43,20,19,dr bill53,42,20,14 hand43,43,7,6
287 F44,22,25,r bill54,46,31,7
288 door51,30,34,59
289 F34,18,16,dr hand46,42,7,6 hand65,36,6,7 bill54,39,15,9 envelope57,46,20,12
290 F57,21,19,dl hand49,40,15,12 laptop49,47,32,6
291 F44,21,20,dr hand52,42,10,7 laptop53,48,31,6 chair76,41,11,18
292 hand38,40,20,12 laptop60,29,59,9
293 F54,25,27,c
294 F34,20,10,r,64 laptop74,41,18,5 envelope45,38,14,8 phone57,38,7,8 table62,48,65,4
295 F50,23,26,d laptop50,47,40,14
296 F37,21,17,r laptop61,35,8,24 hand42,43,7,7 phone47,45,7,10 envelope29,48,15,8
297 F56,23,23,l phone40,28,10,26 hand45,35,8,9
298 screen50,33,72,58 grid50,33,61,44
299 screen50,36,44,66 grid45,27,28,28 portrait64,27,7,15
300 screen50,36,44,66 grid45,27,28,28 portrait64,27,7,15 hand66,50,13,11
"""
_CUTS = {f"L{row[:3]}": row[4:].split() for row in _EP2.splitlines() if row}
_SET = set("chair door table hall rail glass fence bench window reflection step post".split())
_ROLES = {"hand":"hand", "portrait":"portrait", "grid":"grid"}
_DIRECTIONS = {"l":(-1,0), "r":(1,0), "u":(0,-1), "d":(0,1), "ul":(-1,-1),
               "ur":(1,-1), "dr":(1,1), "dl":(-1,1), "c":(0,0), "-":(0,0)}
# A still can identify who owns a hand even when the head is deliberately cropped.
# Cutting in a new face would violate the direction of those inserts.

def _box(role, label, x, y, w, h, **more):
    # Centre-based staging in percent -> top-left bounding rectangle in milliframe units.
    return dict(role=role, label=label, x=round(x*10-w*5), y=round(y*10-h*5),
                w=round(w*10), h=round(h*10), **more)


def _head(name,x,y,h,look,base=100,role="actor"):
    return _box(role,name,x,y,h*.42,h,look=look,base=round(base*10))


def _edge(name,x):
    return _box("shoulder",name,x,65,x*2 if x<50 else (100-x)*2,70)


def _authored(panel):
    boxes=[]
    for spec in _CUTS[panel["id"]]:
        if spec[0] in _ACTORS:
            name=_ACTORS[spec[0]]
            if spec[1]=="s":
                boxes.append(_edge(name,int(spec[2:])))
            else:
                rear=spec[1]=="b"
                x,y,h,look,*base=spec[2 if rear else 1:].split(",")
                boxes.append(_head(name,int(x),int(y),int(h),look,int(base[0]) if base else 100,
                                   "back" if rear else "actor"))
        else:
            label,values=re.fullmatch(r"([a-z]+)([0-9,]+)",spec).groups()
            role=_ROLES.get(label, "set" if label in _SET else "prop")
            name=panel["portrait"][0].title() if role=="portrait" else label
            boxes.append(_box(role,name,*map(int,values.split(","))))
    return boxes


_HAND = re.compile(r"\b(hand(?!set|le)\w*|finger\w*|wrist\w*|thumb\w*|palm\w*|knuckle\w*)\b")
_OBJECT = re.compile(r"\b(phone|handset|envelope|ticket|bill|pen|cup|mug|key|bag|laptop|"
                     r"card|drive|letter|box|book|map|coaster|dish|plate|coin|note|receipt)\b")
_NEGATIVE = re.compile(r"\b(off[- ]?(?:screen|camera)|outside|absent|behind|hidden|unseen|"
                       r"below the crop|below frame|without|empty|no|never)\b")


def _future_detail(text):
    """Keep actual contact, skipping cues about invisible or out-of-frame props."""
    for clause in re.split(r"[.;\n]",text):
        if _NEGATIVE.search(clause):
            continue
        obj=_OBJECT.search(clause)
        if obj:
            return obj[1],bool(_HAND.search(clause))
    return None,False


def _pair(text):
    """Match explicit adjacent pairs only, never infer a twin from a singular prop."""
    for phrase in re.split(r"[.;\n]",text.lower()):
        if _NEGATIVE.search(phrase):
            continue
        what=re.search(r"\b(?:two|both|pair of|the) (cups|mugs|plates|coins|books|envelopes|tickets)\b",phrase)
        if what and re.search(r"\b(?:side by side|next to (?:one another|each other)|adjacent|together)\b",phrase):
            return what[1][:-1]
    return None

def _dawn(board,panel,text):
    """Cold-open inserts. Require the exact participants, described state and axis."""
    if (board.get('episode')!=3 or board.get('scene')!=1 or panel.get('portrait')
            or 'wheel stop' not in board.get('axis','').lower()):
        return
    key=panel['id']
    cast=set(panel.get('visible',()))
    detail=set(panel.get('detail',()))
    def match(words,onscreen=(),limb=()):
        return cast==set(onscreen) and detail==set(limb) and all(w in text for w in words)
    def prop(label,*geom):
        return _box('prop',label,*geom)
    def plane(label,*geom):
        return _box('set',label,*geom)
    def hand(*geom):
        return _box('hand','hand',*geom)
    if (key=='L001' and match(('hinge','latch','spur','wedged','bight','concrete')) and
            ('flip' in text or 'handset' in text) and not re.search(r'\b(absent|without|unseen|hidden|offscreen)\b',text)):
        return [plane('concrete',50,72,100,56),prop('phone',56,31,32,26),
                prop('cord',29,35,22,14),plane('spur',33,40,6,8)]
    if key=='L002' and match(('disc','left','right','flip','wheel stop'),('MAX','ZERO')):
        return [_head('Max',29,24,9,'ur',58),_head('Zero',69,21,9,'dl',58),
                prop('disc',69,9,7,12),plane('concrete',50,57,51,6),prop('phone',50,53,6,2)]
    if key=='L006' and match(('touchscreen','palm','flip','ribs'),('ZERO',)):
        return [_head('Zero',60,16,15,'l'),prop('touchscreen',68,35,5,12),hand(70,36,6,9),
                hand(40,34,11,7),plane('concrete',45,52,61,8),prop('phone',41,46,12,4),prop('cord',32,47,6,2)]
    if key=='L008' and match(('braid','spur','chipped','latch')):
        return [plane('concrete',50,70,100,60),prop('shell',74,29,30,22),prop('cord',46,37,26,6),
                plane('spur',41,32,8,10)]
    if key=='L009' and match(('touchscreen','pocket','thumb'),('ZERO',)):
        return [_head('Zero',58,18,17,'l'),prop('phone',63,36,6,6),hand(68,35,8,9),plane('pocket',63,43,17,9)]
    if key=='L012' and match(('crouch','braid','lapel','disc'),('MAX','ZERO')):
        return [_head('Max',31,32,11,'dr',58),_head('Zero',69,21,10,'dl',58),prop('disc',69,8,6,10),
                hand(46,45,6,5),hand(70,33,5,6),plane('concrete',50,54,51,6),
                prop('phone',53,49,9,4),prop('cord',46,50,5,2)]
    if key=='L013' and match(('index','spur','yellow','notch'),limb=['MAX']):
        return [hand(30,34,23,14),prop('cord',48,38,17,6),plane('spur',50,27,6,10),
                prop('phone',72,30,31,22),plane('concrete',50,71,100,58)]
    if key=='L014' and match(('latch','index','slack','hinge','shoe'),limb=['MAX','ZERO']):
        return [hand(30,34,26,14),prop('phone',58,34,30,16),prop('cord',41,23,16,6),
                prop('shoe',85,36,18,12),plane('concrete',50,71,100,58)]
    if key=='L014' and match(('latch','index','slack','hinge'),limb=['MAX']):
        return [hand(32,34,26,14),prop('phone',61,34,32,16),prop('cord',39,23,16,6),
                plane('concrete',50,71,100,58)]
    if key=='L016' and match(('hinge','palm','shoe','thumb','jacket'),limb=['ZERO']):
        return [hand(66,36,23,13),prop('phone',48,31,31,14),prop('cord',29,40,9,21),
                prop('shoe',81,49,18,11),hand(73,15,12,10),plane('concrete',50,78,100,44)]
    if key=='L016' and match(('hinge','palm','clear','braid'),limb=['ZERO']):
        return [hand(69,37,26,15),prop('phone',49,29,33,15),prop('cord',29,39,9,23),
                plane('concrete',50,78,100,44)]
    if key=='L017' and match(('lid','lapel','thumb','hinge'),('ZERO',)) and ('ajar' in text or 'gap' in text):
        return [_head('Zero',54,19,25,'l'),prop('phone',47,40,13,7),prop('cord',38,41,5,4),
                hand(56,42,8,10),hand(66,37,7,10)]
    if key=='L019' and match(('thumb','flush','braid'),limb=['ZERO']):
        return [hand(65,24,24,17),prop('phone',50,35,42,18),prop('cord',26,44,10,20)]
    if key=='L020' and match(('water tower','tank','roof')):
        return [plane('roof',50,82,100,36),plane('tank',51,28,21,33),plane('legs',51,54,15,19)]


def kitchen_reverse(board,panel):
    """Only the shared opening look, before the papers reach the table."""
    if (board.get('episode')!=3 or board.get('scene')!=6 or panel.get('id')!='L101'
            or set(panel.get('visible',()))!={'EVA','ZERO'} or panel.get('detail') or panel.get('portrait')):
        return False
    axis=board.get('axis','').lower()
    still=panel.get('still','').lower()
    return ('eva stands left, eyes down-right' in axis and 'zero sits right, eyes up-left' in axis
            and 'wide reverse' in still and 'eva standing left and zero seated right' in still
            and 'eyes on each other above the shut laptop and face-down phone' in still
            and 'tabletop' in (panel.get('layout') or '').lower())


def _night_desk(board,panel,text):
    """Signed S07. Physical left/right here refers to camera space.
    In particular the card enters from the opposite edge to the crossword.
    The rear in the final shot belongs to the tablet, not the listener.
    """
    if (board.get('episode')!=3 or board.get('scene')!=7 or
            'Night & Day Legal' not in board.get('axis','')):
        return
    key=panel['id']
    cast=panel.get('visible',[])
    detail=panel.get('detail',[])
    if panel.get('portrait'):
        return
    desk=_box('set','oak',50,72,100,56,foreground=True)
    if not cast and len(detail)==1:
        # Ensure overlap on the prescribed side, with the prop still legible.
        for shot,owner,word,edge,x,y,w,h in (
            ('L125','ZERO','card','screen right',48,37,29,25),
            ('L129','VINCENT','crossword','from the left',56,39,33,24),
            ('L134','VINCENT','sealed envelope','from the left',58,38,34,23),
            ('L138','VINCENT','folio','enters left',56,34,31,34)):
            if key==shot and detail==[owner] and word in text and edge in text and 'right wrist' in text:
                side=1 if owner=='ZERO' else -1
                edge_x=x+side*(w/2+7)
                return [_box('prop',word,x,y,w,h),_box('hand','hand',edge_x,y-3,19,17)]
    if not cast and not detail:
        if key=='L123' and 'frosted glass' in text and 'sill' in text:
            return [_box('set','pane',44,25,72,50),_box('set','sill',44,52,74,4)]
        if key=='L127' and 'gold disc' in text and 'moon' in text:
            return [_box('set','backing',50,30,61,60),_box('prop','disc',50,29,26,46)]
    if set(cast)=={'VINCENT','ZERO'} and not detail and 'crossword' in text:
        if key=='L121' and 'disc' in text and 'vacant chair' in text:
            return [_head('Vincent',24,20,12,'r',44),_head('Zero',71,20,12,'l',44),
                    _box('set','chair',87,35,10,18),desk,
                    _box('prop','disc',54,14,9,16),_box('prop','crossword',57,50,12,6)]
        if key=='L132' and 'folio' in text:
            return [_head('Vincent',27,19,19,'r',44),_head('Zero',68,21,19,'l',44),
                    desk,_box('prop','crossword',50,51,14,7),_box('prop','folio',44,43,9,2)]
    if cast==['ZERO'] and not detail:
        if key=='L140' and 'matte back to camera' in text and 'sealed fee' in text:
            return [_head('Zero',73,19,16,'dl',44),desk,
                    _box('prop','tablet',35,36,19,22),_box('prop','fee',56,51,14,6)]
        if key=='L136' and 'pupils sit low and left' in text:
            return [_head('Zero',58,26,33,'dl')]
        if key=='L139' and 'arms folded' in text and 'down-left' in text:
            return [_head('Zero',64,16,19,'dl',44),desk]
    if cast==['VINCENT'] and not detail and key=='L122' and 'aimed high' in text:
        return [_head('Vincent',40,26,31,'ur')]


def _future(board,panel,text):
    """Only block subjects in this signed crop. Never populate a reverse with the
    absent caller, a character from a match image, or the owner of an isolated hand.
    Stable side assignment comes from the first shared shot, not dictionary order.
    """
    visible=list(dict.fromkeys(panel.get("visible",[])))
    detail=panel.get("detail",[])
    inset=panel.get("portrait",[])
    custom=_night_desk(board,panel,text) or _dawn(board,panel,text)
    if custom:
        return custom
    if kitchen_reverse(board,panel):
        # The far table edge cuts both torsos. Leave Eva's side free for the
        # later papers and keep Zero's everyday phone within reach on his right.
        return [_head('Eva',30,15,12,'dr',54),_head('Zero',70,31,12,'ul',54),
                _box('set','table',50,77,100,46,foreground=True),
                _box('prop','laptop',49,60,15,6),_box('prop','phone',62,60,6,3)]
    # The opening macro of the grounded flip phone has three anchors.
    # Preserve the actual insert instead of inventing a hand for "handset".
    if (not visible and not detail and not inset and ('wheel stop' in text or
            ('wheel stop' in board.get('axis','').lower() and 'concrete' in text and ('grain' in text or 'grit' in text)))
            and re.search(r'\b(flip|handset)\b',text) and 'hinge' in text
            and re.search(r'\b(braid|loop|cord|bight)\b',text)
            and not re.search(r'\b(no|absent|hidden|unseen|without|offscreen)\b',text)):
        reverse=bool(re.search(r'\b(braid|loop|cord) (?:trails |to the |extends |extending )?(?:screen[- ])?right\b',text))
        return [_box('set','concrete',50,72,100,56),_box('prop','phone',44 if reverse else 56,36,32,16),
                _box('prop','cord',68 if reverse else 32,40,16,8)]
    wide=bool(re.search(r"\b(wide|establishing|master|full[- ]length|full[- ]body)\b",text))
    close=bool(re.search(r"\b(close[- ]?up|tight|portrait)\b",text))
    shoulder=re.search(r"\b(over[- ]the[- ]shoulder|over\b[^.]{0,40}\bshoulder|ots)\b",text)
    order=[]
    for shot in board.get("panels", ()):
        people=shot.get("visible",[])
        if len(people)>1:
            order.extend(who for who in people if who not in order)
    order.extend(who for who in visible if who not in order)
    facing=re.search(r"\b(?:facing|looks?|gaze|turns?|eyes)\s+(?:towards?\s+|screen[- ])?(left|right)\b",text)
    direction=re.search(r"\b(?:eyes?|look\w*|gaze|chin)\s+(down|up)\b",text)
    tilt=direction[1][0] if direction else ""
    edge=next((v for v in visible if shoulder and v.lower() in shoulder[0]),None)
    if not edge and shoulder and len(visible)>1:
        edge=visible[0]
    # Resolve prior explicit staging before falling back to cast order.
    # In a two-shot a single signed screen side fixes both performers.
    positions={}
    for shot in [*board.get("panels",()),panel]:
        story=(shot.get("still","")+" "+(shot.get("layout") or "")).lower()
        for who in shot.get("visible",[]):
            place=re.search(r"\b"+re.escape(who.lower())+r"\b(?:\s+(?:at|on|stands|sits|the|screen))*[ -]+(left|right)\b",story)
            if place:
                positions[who]=place[1]=="left"
                if len(shot["visible"])==2:
                    partner=next(v for v in shot["visible"] if v!=who)
                    positions[partner]=not positions[who]
        if shot.get("id")==panel.get("id"):
            break
    boxes=[]
    for i,who in enumerate(sorted(visible,key=order.index)):
        left=positions.get(who,order.index(who)<len(order)/2 if len(visible)==1 else i<len(visible)/2)
        if len(visible)==1 and facing:
            left=facing[1]=="right"
        if who==edge:
            boxes.append(_edge(who.title(),10 if left else 90))
            continue
        x=50+(i-(len(visible)-1)/2)*min(35,76/len(visible))
        if len(visible)==1:
            x=(42 if left else 58) if facing or who in positions or len(order)>1 else 50
        elif len(visible)==2 and who in positions:
            x=32 if left else 68
        look=tilt+("r" if left else "l") if x!=50 else tilt or "c"
        rear=bool(re.search(r"\b(rear view|from behind|back to camera)\b",text))
        h=10 if wide else 32 if close and len(visible)==1 else min(20,36/len(visible))
        boxes.append(_head(who.title(),x,17 if wide else 25,h,"-" if rear else look,
                           65 if wide else 100,"back" if rear else "actor"))
    if inset:
        x=68 if visible else 50
        boxes.append(_box("prop","display",x,34,41,46))
        for i,who in enumerate(inset):
            boxes.append(_box("portrait",who.title(),x+32*((i+.5)/len(inset)-.5),31,
                              min(13,28/len(inset)),18))
    obj,contact=_future_detail(text)
    pair=_pair(text)
    if pair and not inset:
        obj=pair
        width=10 if visible else 17
        for direction in (-1,1):
            boxes.append(_box("prop",pair,50+direction*(width+3)/2,43 if visible else 33,width,width))
    elif obj and not inset and (contact or not visible):
        x=56 if detail and len(detail)==1 or len(visible)==1 else 50
        y=46 if visible else 34
        boxes.append(_box("prop",obj,x,y,15 if visible else 25,11 if visible else 20))
    if detail:
        hand=bool(_HAND.search(text))
        count=len(detail)
        for i in range(count):
            x=(35 if obj and count==1 else 50)+(i-(count-1)/2)*min(37,76/count)
            boxes.append(_box("hand" if hand else "prop","hand" if hand else "detail",
                              x,44 if visible or inset else 32,min(18,60/count),13 if visible else 21))
    elif visible and contact and not inset:
        boxes.append(_box("hand","hand",45 if len(visible)==1 else 40,43,9,9))
    # Do not infer stage business from an off-camera or explicitly absent object.
    # An unlabelled focus zone is useful even for a future, empty location cut.
    if not boxes:
        boxes.append(_box("set" if wide else "prop","focus",50,33,62 if wide else 32,37))
    return boxes


_ANGLE = {
    view:{"L"+num for num in nums.split()} for view,nums in (
    ("level","104"),
    ("low","003 010 017 023 031 034 053 097 100 121 122 134 136 140 147 156 158 163 182 186 201 205 212 225 233 235 262 267 272 277 278 280 281"),
    ("high","014 061 076 078 094 165 179 221 248 249 252 258 274 275 284 290 299"),
    ("overhead","001 013 018 020 021 052 082 113 176 215 268 285"))}


def _camera(text,boxes,shot):
    view=next((v for v,ids in _ANGLE.items() if shot in ids),None)
    if view:
        pass
    elif re.search(r"\b(overhead|straight down|top[- ]down|bird.s.eye|vertically down)\b",text[:75]):
        view="overhead"
    elif re.search(r"\b(low|floor level|ground level|looking up|from below|knee[- ]height|tile level)\b",text):
        view="low"
    elif re.search(r"\b(high|from above|looking down|above the table)\b",text[:65]):
        view="high"
    else:
        view="level"
    actors=[b for b in boxes if b["role"] in ("actor","back")]
    roles={b["role"] for b in boxes}
    if roles & {"portrait","grid"}:
        kind="screen"
    elif "shoulder" in roles:
        kind="over-shoulder"
    elif len(actors)==2:
        kind="two-shot"
    elif len(actors)>2 or any(b["base"]<800 or b["h"]<=120 for b in actors) or (actors and "wide" in text[:40]):
        kind="wide"
    elif actors:
        kind="close" if actors[0]["h"]>=240 else "medium"
    elif "hand" in roles:
        kind="detail"
    elif re.search(r"\b(wide|establishing|master)\b",text):
        kind="wide"
    else:
        kind="insert"
    horizon=None
    if view!="overhead" and kind in ("wide","two-shot","medium","over-shoulder"):
        horizon={"level":300,"low":530,"high":120}[view]
    return view,kind,horizon


def _arrows(boxes,mutual=False):
    gaze=[]
    for b in boxes:
        if b["role"]!="actor":
            continue
        dx,dy=_DIRECTIONS[b["look"]]
        if not (dx or dy):
            continue
        x=b["x"]+b["w"]//2
        y=b["y"]+b["h"]//2
        if mutual:
            # Use the actual line between head centres. A stock diagonal
            # can send the attention towards a prop or over the other face.
            other=next(a for a in boxes if a is not b and a['role']=='actor')
            vx=other['x']+other['w']//2-x
            vy=other['y']+other['h']//2-y
            gaze.append(dict(label=b['label'],x=x+round(vx*.075),y=y+round(vy*.075),
                             to_x=x+round(vx*.25),to_y=y+round(vy*.25)))
            continue
        # Start at the edge, never across a face. Express diagonal vectors in
        # image coordinates so the displayed arrow still points down in 16:9.
        x+=dx*(round(b["w"]*.4) if dy else b["w"]//2)
        y+=dy*(round(b["h"]*.26) if dx else b["h"]//2)
        gaze.append(dict(label=b["label"],x=x,y=y,
                         to_x=max(15,min(985,x+dx*63)),
                         to_y=max(20,min(705,y+dy*90))))
    return gaze


def _cue(boxes,gaze):
    parts=[]
    roles={b["role"] for b in boxes}
    for b in sorted(boxes,key=lambda box:box["x"]+box["w"]/2):
        if b["role"] in {"actor","back","shoulder","portrait"}:
            suffix={"back":" rear","shoulder":" edge only","portrait":" inset only"}.get(b["role"],"")
            parts.append(b["label"]+suffix)
    line="Camera map only. "
    if parts:
        line+=("Left to right: " if len(parts)>1 else "")+", ".join(parts)+". "
    keys=[]
    if gaze:
        keys.append("arrow = gaze")
    if "hand" in roles:
        keys.append("teal = hand")
    if "prop" in roles:
        keys.append("gold = object area")
    if keys:
        line+=(", ".join(keys)).capitalize()+". "
    return line+"Borrow positions only. Never copy shapes, colors or arrows. Continue natural foreground below."


def plan(board,panel):
    """JSON data only. Call after validating the signed board in shot_layout."""
    shot=panel["id"]
    text=(panel.get("still","")+" "+(panel.get("layout") or "")).lower().strip()
    if board.get("episode")==2:
        if shot not in _CUTS or board["scene"]!=(int(shot[1:])-1)//20+1:
            raise ValueError(f"{shot}: missing EP02 map or mismatched scene")
        boxes=_authored(panel)
        if shot=='L077':
            for box in boxes:
                if box['label']=='car':
                    box['role']='set'
    else:
        boxes=_future(board,panel,text)
    view,kind,horizon=_camera(text,boxes,shot if board.get("episode")==2 else None)
    mutual=kitchen_reverse(board,panel)
    doorway_exchange=(board.get('episode')==3 and board.get('scene')==1 and shot=='L002'
                      and [b['label'] for b in boxes]==['Max','Zero','disc','concrete','phone'])
    gaze=_arrows(boxes,mutual or doorway_exchange)
    result=dict(version=VERSION,shot=shot,kind=kind,view=view,horizon=horizon,
                safe_y=833,boxes=boxes,gaze=gaze,cue=_cue(boxes,gaze))
    if mutual:
        result['cue']+=' Shut laptop, then face-down phone at right.'
    if doorway_exchange:
        result['cue']+=' The two eyelines meet below the disc.'
    if (board.get('episode')==3 and board.get('scene')==1 and shot=='L001'
            and [v['label'] for v in boxes]==['concrete','phone','cord','spur']):
        result['pivot']='right-hinge'
        result['cue']+=' Only the lower right tip touches the stop. Cord returns into the notch opening left.'
    if board.get('episode')==2:
        if shot in EP02_RETRY_CUES:
            result['cue']+=' '+EP02_RETRY_CUES[shot]
        if shot=='L025':
            result['hinge_crossing']=True
        if shot=='L014':
            next(b for b in boxes if b['label']=='table')['foreground']=True
            result['horizon']=None
        if shot in ('L119','L235'):
            result['in_palm']='coins' if shot=='L119' else 'drive'
        if shot in ('L078','L079'):
            result['near_seam']='pocket'
            result['cue']+=(' One card corner contacts the exposed drive edge above the near seam.' if shot=='L078'
                            else ' The near pocket seam covers the lower half of the card.')
        if shot=='L102':
            result['occlusion']=['slot','coin']
            result['slot_plane']=560
            result['cue']+=' The black lip covers the left half of the coin.'
        if shot=='L106':
            bench=next(box for box in boxes if box['label']=='bench')
            arrow=next(item for item in gaze if item['label']=='Zero')
            target_x=bench['x']+bench['w']//2
            target_y=bench['y']+bench['h']//2
            arrow['to_x']=arrow['x']+round((target_x-arrow['x'])*0.45)
            arrow['to_y']=arrow['y']+round((target_y-arrow['y'])*0.45)
            result['cue']+=' Zero looks toward the bench between the figures.'
        if shot=='L228':
            result['occlusion']=['dish','coaster']
            result['cue']+=' Dish over coaster. Drive in port at right.'
        if shot=='L060':
            result['cue']+=' Cups together at right.'
        if shot=='L120':
            result['cue']+=' Both face the washers.'
        if shot=='L219':
            result['cue']+=' Both turn curbward.'
        if shot=='L110':
            result['cue']+=' Latch seated at sill.'
    # Depth lines are distinct from the pitch angle and from a camera roll.
    # A low lens can also look obliquely down the same fence or table.
    if re.search(r"\boblique(?:ly)?\b",panel.get("still",""),re.I):
        plane=next((x for x in ('glass','fence','letter','envelope','table','door') if re.search(r'\b'+x+r'\b',text)),'surface')
        if view=='level':
            result['view']='oblique'
        if board.get('episode')==2 and shot=='L190':
            plane='glass'
            result.update(depth='pane-right-end',cue=result['cue']+' Sill recedes from near right to far left. Jamb vertical. Crack above right post.')
        else:
            result.update(depth=plane,cue=result['cue']+' Oblique receding edges.')
    return result

_W,_H=640,360
_BG=bytes.fromhex("132234")
_PLANE=bytes.fromhex("24394a")
_SET_INK=bytes.fromhex("506978")
_BODY=bytes.fromhex("385d76")
_HEAD=bytes.fromhex("f7ead1")
_PALM=bytes.fromhex("58dac9")
_PROP=bytes.fromhex("edb85e")


class _Page:
    """Small deterministic scanline primitives for the non-art layout card."""
    def __init__(self):
        self.rows=[bytearray(_BG*_W) for _ in range(_H)]

    def span(self,y,left,right,ink):
        a,b=max(0,round(left)),min(_W,round(right))
        if b>a and 0<=y<_H:
            self.rows[y][3*a:3*b]=ink*(b-a)

    def rect(self,x,y,w,h,ink):
        for row in range(max(0,y),min(y+h,_H)):
            self.span(row,x,x+w,ink)

    def oval(self,x,y,w,h,ink):
        for row in range(y,y+h):
            extent=w*.5*math.sqrt(max(0,1-((row+.5-y)*2/h-1)**2))
            self.span(row,x+w*.5-extent,x+w*.5+extent,ink)

    def line(self,x,y,x2,y2,ink,r=1):
        steps=max(1,abs(x2-x),abs(y2-y))
        for i in range(steps+1):
            self.rect(round(x+(x2-x)*i/steps)-r,round(y+(y2-y)*i/steps)-r,2*r+1,2*r+1,ink)

    def arrow(self,a):
        x,y,u,v=(round(a[k]*scale/1000) for k,scale in
                 (("x",_W),("y",_H),("to_x",_W),("to_y",_H)))
        angle=math.atan2(v-y,u-x)
        for ink,r in ((_BG,3),(_HEAD,1)):
            self.line(x,y,u,v,ink,r)
            for s in (-.57,.57):
                self.line(u,v,u-round(11*math.cos(angle+s)),v-round(11*math.sin(angle+s)),ink,r)

    def marker(self,b):
        x,y,w,h=(round(b[k]*scale/1000) for k,scale in
                 (("x",_W),("y",_H),("w",_W),("h",_H)))
        role,label=b["role"],b["label"]
        if role=="actor" or role=="back":
            centre=x+w/2
            start=y+round(h*.88)
            end=round(b["base"]*_H/1000)
            for row in range(start,end):
                fraction=(row-start)/max(1,end-start)
                width=w*(.5+.91*min(1,(row-start)/max(1,h*.43))-.32*fraction)
                self.span(row,centre-width,centre+width,_BODY)
            self.oval(x-2,y-2,w+4,h+4,_BG)
            self.oval(x,y,w,h,_HEAD if role=="actor" else _SET_INK)
        elif role=="shoulder":
            for row in range(y,y+h):
                span=w*min(1,.15+2.3*(row-y)/h)
                left=0 if x==0 else _W-span
                self.span(row,left,left+span,_SET_INK)
        elif role=="set" and b.get('foreground'):
            # The near tabletop runs out of frame without a bottom border.
            self.rect(x,y,w,h,_PLANE)
            self.rect(x,y,w,3,_SET_INK)
        elif role=="set":
            self.rect(x,y,w,h,_SET_INK)
            if w>10 and h>10:
                self.rect(x+3,y+3,w-6,h-6,_PLANE)
        elif role in {"hand","portrait"}:
            self.oval(x-2,y-2,w+4,h+4,_BG)
            self.oval(x,y,w,h,_PALM if role=="hand" else _HEAD)
        elif role=="grid" or label=="trucks":
            # 47 anonymous slots in this signed reveal. The forty truck roofs
            # are grouped as two blocks of five across four staggered rows.
            for i in range(47 if role=="grid" else 40):
                row,col=divmod(i,10)
                px=x+round((col+.5)*w/10)
                py=y+round((row+.5)*h/(5 if role=="grid" else 4))
                if role=="grid":
                    diam=max(4,w//18)
                    self.oval(px-diam//2,py-diam//2,diam,diam,_PROP)
                else:
                    self.rect(px-w//35+(5 if col>=5 else -5)+row*2,py-h//15,w//15,h//7,_PROP)
        elif label=="latch" and w>40 and h>16:
            # Schematic overlap at the door seam. One contact, no floating bracket.
            self.rect(x+w//2-2,y-h*2,4,3*h,_BG)
            self.rect(x+w//2,y,w//2,h,_PROP)
            self.rect(x+w//2,y+5,w//3,h-10,_BG)
            self.rect(x,y+h//3,3*w//4,h//3,_PROP)
        elif label=="clock":
            self.oval(x,y,w,h,_PROP)
            self.oval(x+5,y+5,w-10,h-10,_BG)
            self.line(x+w//2,y+h//2,x+w//2,y+14,_PROP,2)
            self.line(x+w//2,y+h//2,x+w//2+w//4,y+h//2,_PROP,2)
        else:
            oval=label in {"coaster","coin","knob","drum","plate","cord","crescent","splash"}
            shape=self.oval if oval else self.rect
            shape(x-2,y-2,w+4,h+4,_BG)
            shape(x,y,w,h,_PROP)
            if label in {"screen","display","cord","drum","pocket","tray","strap","box"}:
                shape(x+4,y+4,w-8,h-8,_PLANE)

    def encode(self):
        def chunk(name,data):
            return struct.pack(">I",len(data))+name+data+struct.pack(">I",zlib.crc32(name+data))
        raw=b"".join(b"\0"+row for row in self.rows)
        header=struct.pack(">IIBBBBB",_W,_H,8,2,0,0,0)
        return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",header)
                +chunk(b"IDAT",zlib.compress(raw,3))+chunk(b"IEND",b""))


def png(data):
    """Geometry-only attachment. The protected area stays unmarked to avoid bars."""
    page=_Page()
    if data.get('pivot')=='right-hinge':
        # A horizontal rectangle implies a flat phone and a freestanding
        # square implies a pebble. Draw the contact and the undercut instead.
        plane,phone,cord,spur=data['boxes']
        def bounds(b):
            return (round(b['x']*_W/1000),round(b['y']*_H/1000),
                    round((b['x']+b['w'])*_W/1000),round((b['y']+b['h'])*_H/1000))
        page.marker(plane)
        l,t,r,base=bounds(phone)
        height=(base-t)//2
        for x in range(l,r+1):
            fall=(base-t-height)*(x-l)//(r-l)
            page.rect(x,t+fall,1,height+1,_PROP)
        a,b,_,bottom=bounds(cord)
        left,top,right,tip=bounds(spur)
        mid=(top+tip)//2
        path=[(l,b),(a+22,b+4),(a+5,b+11),(a,b+22),
              (a+5,bottom-5),(a+22,bottom),(right-6,mid+4)]
        for start,end in zip(path,path[1:]):
            page.line(*start,*end,_PROP,3)
        # The upper lip belongs to the same slab. Its anchored right edge
        # occludes the end of the return strand. Leave air below the latch.
        page.rect(right-9,top,9,tip-top+1,_SET_INK)
        page.rect(left,top,right-left,mid-top,_SET_INK)
        return page.encode()
    if data["horizon"] is not None:
        page.rect(0,round(data["horizon"]*_H/1000),_W,2,_PLANE)
    if data.get('hinge_crossing'):
        scratch=next(b for b in data['boxes'] if b['label']=='scratch')
        x,y,w,h=(round(scratch[k]*scale/1000) for k,scale in
                 (("x",_W),("y",_H),("w",_W),("h",_H)))
        page.line(x,y+h,x+w,y,_SET_INK,3)
    depth=data.get('depth')
    if depth=='pane-right-end':
        # Wide right post at x=.68. Backrest and sill share the same vanishing
        # point. Do not draw the crossing light reflections as two extra objects.
        for x in range(437):
            top=75+round(.115*x)
            page.rect(x,0,1,top,_PLANE)
            page.rect(x,top,1,6,_SET_INK)
            page.rect(x,top+9,1,20+round(.09*x),_PLANE)
        for x in (24,72,130,206,302,435):
            page.line(x,0,x,75+round(.115*x),_SET_INK,1)
        page.line(0,39,435,60,_SET_INK,1)
    elif depth:
        page.line(42,172,600,92,_SET_INK,2)
        page.line(42,257,600,117,_SET_INK,2)
    order={"set":0,"back":1,"actor":2,"prop":3,"grid":4,"portrait":5,"hand":6,"shoulder":7}
    masks=data.get("occlusion",[])
    if masks==['slot','coin'] and data.get('slot_plane'):
        # Front plane touching the standing figure at the trouser fold.
        # A visible value change separates the slit from the flat cabinet.
        page.rect(0,0,round(_W*data['slot_plane']/1000),_H,_SET_INK)
    def depth_order(b):
        if b['label']==data.get('near_seam') or (masks and b['label']==masks[0]):
            return 3.5,0
        z=6.5 if b['label']==data.get('in_palm') else order[b["role"]]
        return z,-b['w']*b['h']
    for b in sorted(data["boxes"],key=depth_order):
        if data.get('hinge_crossing') and b['label']=='scratch':
            continue
        if depth and b['role']=='set' and b['label'] in ('glass','fence'):
            continue
        if b['role']=='hand' and data.get('slot_plane') and masks==['slot','coin']:
            # The normal two-pixel outline is a false air gap at this contact.
            page.oval(*(round(b[k]*scale/1000) for k,scale in
                        (("x",_W),("y",_H),("w",_W),("h",_H))),_PALM)
            continue
        if masks and b['label']==masks[0]:
            x,y,w,h=(round(b[k]*scale/1000) for k,scale in
                     (("x",_W),("y",_H),("w",_W),("h",_H)))
            if masks==['dish','coaster']:
                # The raised left corner occludes the right arc of the coaster.
                # Preserve the contact edge against an object of the same colour.
                for i in range(w):
                    rise=round((w-1-i)*h*.15/w)
                    page.rect(x+i,y,1,h-rise+2,_BG)
                    page.rect(x+i,y,1,h-rise,_PROP)
                continue
            if masks==['slot','coin']:
                if data.get('slot_plane'):
                    # The coin is already in the slot. The dark near lip
                    # covers half its face instead of an open bracket.
                    page.rect(x,y,w,h,_BG)
                    continue
                page.rect(x,y,w,h,_PROP)
                page.rect(x+2,y+2,w-2,h-4,_BG)
                continue
        if b["label"]==data.get("near_seam"):
            x,y,w,h=(round(b[k]*scale/1000) for k,scale in
                     (("x",_W),("y",_H),("w",_W),("h",_H)))
            page.rect(x,y,w,h,_SET_INK)
            page.rect(x,y+3,w,h-3,_PLANE)
            continue
        page.marker(b)
    for a in data["gaze"]:
        page.arrow(a)
    return page.encode()


def render(plan_dict, output_path):
    """Write exactly one map file. Caller owns the directory and archival policy."""
    raw=png(plan_dict)
    with open(output_path,"wb") as stream:
        stream.write(raw)

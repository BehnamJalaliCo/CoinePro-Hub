#!/usr/bin/env bash
# pieces/<id>.wav -> chained/<id>.wav : each character's voices/CASTING.md chain + the scene's space (ROOM in the
# interview room, a bigger 30 ms room in the laundromat, none for V.O.), limiter 0.89, 0.12 s pad.
# TEMPO_VO / TEMPO_BORIS / TEMPO_OTHER: a modest, pitch-safe lift (the 12-08 demo used x1.06 for the inner voice and
# Boris); Zero's dialogue is NEVER sped up.
# Usage: chains.sh <takes dir> [pieces.json]
set -euo pipefail
cd "$1"; mkdir -p chained
TVO=${TEMPO_VO:-1.0}; TBO=${TEMPO_BORIS:-1.0}; TOT=${TEMPO_OTHER:-1.0}   # Ellis, Eva, Ryan, Max
S1="asetrate=48000*0.943874,aresample=48000,atempo=1.059463"            # S(-1): one semitone bigger body
P2="rubberband=pitch=1.122462:formant=preserved:pitchq=quality"           # P(+2): two semitones up, same throat
ZC="highpass=f=70,equalizer=f=140:t=q:w=1:g=2,equalizer=f=6500:t=q:w=1:g=-2,lowpass=f=7000"  # ZERO = Algieba
ROOM="aecho=0.8:0.5:18:0.12"
LAUND="aecho=0.8:0.45:30:0.14"
LIM="alimiter=limit=0.89:level=disabled"
declare -A C=(
 [ELLIS]="$S1,atempo=$TOT,equalizer=f=140:t=q:w=1:g=3,$ROOM,$LIM"
 [ZERO_room]="$ZC,$ROOM,$LIM"
 [ZERO_laundromat]="$ZC,$LAUND,$LIM"
 [ZERO]="$ZC,$LIM"
 [ZERO_VO]="atempo=$TVO,$ZC,equalizer=f=220:t=q:w=1:g=1,$LIM"
 [BORIS]="$S1,atempo=$TBO,equalizer=f=140:t=q:w=1:g=2,$LIM"
 [EVA]="atempo=$TOT,highpass=f=80,$LIM"
 [RYAN]="$P2,atempo=$TOT,highpass=f=110,lowpass=f=6000,volume=-2dB,$LIM"
 [MAX]="atempo=$TOT,highpass=f=90,$LAUND,$LIM"
)
python3 - "${2:-pieces.json}" <<'PY' > tmp_map.txt
import json, sys
for p in json.load(open(sys.argv[1])):
    k = p["who"] + ("_" + p["scene"] if p["who"] == "ZERO" and p.get("scene") else "")
    print(p["id"], k)
PY
while read -r id k; do
  ffmpeg -nostdin -v error -y -i "pieces/$id.wav" -af "${C[$k]},apad=pad_dur=0.12" -ar 48000 -ac 1 -sample_fmt s16 "chained/$id.wav"
done < tmp_map.txt
rm -f tmp_map.txt
echo "chained $(ls chained | wc -l) pieces (TEMPO_VO=$TVO TEMPO_BORIS=$TBO TEMPO_OTHER=$TOT)"

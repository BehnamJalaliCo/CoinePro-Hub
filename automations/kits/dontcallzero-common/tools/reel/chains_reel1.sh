#!/usr/bin/env bash
# Reel 1: pieces/<id>.wav -> chained/<id>.wav, each character's voices/CASTING.md chain; spaces by scene (bank / lot /
# kitchen = dry: the scene's bed carries the room; V.O. dry and close +1 dB @ 220 Hz), limiter 0.89, 0.12 s pad.
# TEMPO_VO: an optional pitch-safe lift of the inner voice only (default 1.0); Zero's dialogue is never sped up.
# Usage: chains_reel1.sh <takes dir> [pieces.json]
set -euo pipefail
cd "$1"; mkdir -p chained
TVO=${TEMPO_VO:-1.0}
S1="asetrate=48000*0.943874,aresample=48000,atempo=1.059463"            # S(-1)
ZC="highpass=f=70,equalizer=f=140:t=q:w=1:g=2,equalizer=f=6500:t=q:w=1:g=-2,lowpass=f=7000"  # ZERO = Algieba (owner)
GRAY="atempo=0.95,highpass=f=90,equalizer=f=220:t=q:w=1:g=-1.5,equalizer=f=3500:t=q:w=1.2:g=2"  # GRAY = Sadaltager
LIM="alimiter=limit=0.89:level=disabled"
declare -A C=(
 [ZERO]="$ZC,$LIM"
 [ZERO_VO]="atempo=$TVO,$ZC,equalizer=f=220:t=q:w=1:g=1,$LIM"
 [BORIS]="$S1,equalizer=f=140:t=q:w=1:g=2,$LIM"
 [GRAY]="$GRAY,$LIM"
 [EVA]="highpass=f=80,$LIM"
 [ELLIS]="$S1,equalizer=f=140:t=q:w=1:g=3,$LIM"
)
python3 -c "
import json,sys
for p in json.load(open(sys.argv[1])): print(p['id'], p['who'])" "${2:-pieces.json}" > tmp_map.txt
while read -r id k; do
  ffmpeg -nostdin -v error -y -i "pieces/$id.wav" -af "${C[$k]},apad=pad_dur=0.12" -ar 48000 -ac 1 -sample_fmt s16 "chained/$id.wav"
done < tmp_map.txt
rm -f tmp_map.txt
echo "chained $(ls chained | wc -l) pieces (TEMPO_VO=$TVO)"

#!/usr/bin/env bash
# Long 1: pieces/<id>.wav -> chained/<id>.wav, each character's voices/CASTING.md chain (Reel 1's chains for the
# reel cast, tools/reel/chains_reel1.sh) + the guests cast 12-09; PHONE preset on phone lines, a small TV speaker on
# Vincent's ad; scene space comes from the beds (dry voices); V.O. dry and close (+1 dB @ 220 Hz); limiter 0.89;
# 0.12 s pad. Never a tempo change on Zero. Only pieces newer than their chained file are redone.
# Usage: chains.sh <takes dir>
set -euo pipefail
cd "$1"; mkdir -p chained
S1="asetrate=48000*0.943874,aresample=48000,atempo=1.059463"            # S(-1)
P() { echo "rubberband=pitch=$1:formant=preserved:pitchq=quality"; }   # P(n): r = 2^(n/12)
ZC="highpass=f=70,equalizer=f=140:t=q:w=1:g=2,equalizer=f=6500:t=q:w=1:g=-2,lowpass=f=7000"  # ZERO = Algieba (owner)
GRAY="atempo=0.95,highpass=f=90,equalizer=f=220:t=q:w=1:g=-1.5,equalizer=f=3500:t=q:w=1.2:g=2"  # GRAY = Sadaltager
PHONE="highpass=f=300,lowpass=f=3400,acompressor=threshold=0.2:ratio=4,asoftclip=type=tanh:threshold=0.8,aecho=0.6:0.3:12:0.08,volume=4dB"
TV="highpass=f=180,lowpass=f=6000,equalizer=f=2500:t=q:w=1:g=2,aecho=0.6:0.3:15:0.15"
LIM="alimiter=limit=0.89:level=disabled"
# (12-09 QC: ffmpeg `vibrato` after rubberband turned Adela's / the old lady's lines into full-scale noise — no vibrato
#  in any chain; age = P(n) / SLOW only. Every chained piece is level-checked below.)
declare -A C=(
 [ZERO]="$ZC,$LIM"
 [ZERO_VO]="$ZC,equalizer=f=220:t=q:w=1:g=1,$LIM"
 [EVA]="highpass=f=80,$LIM"
 [RYAN]="$(P 1.122462),highpass=f=110,$LIM"
 [GRAY]="$GRAY,$LIM"
 [SAM]="$S1,atempo=0.98,lowpass=f=7000,$LIM"
 [KNOX]="$(P 0.917004),asoftclip=type=atan:threshold=0.5:param=1.5,equalizer=f=900:t=q:w=1:g=2,$LIM"
 [ELLIS]="$S1,equalizer=f=140:t=q:w=1:g=3,$LIM"
 [MAX]="highpass=f=90,$LIM"
 [BORIS]="$S1,equalizer=f=140:t=q:w=1:g=2,$LIM"
 [BORIS_PHONE]="$S1,equalizer=f=140:t=q:w=1:g=2,$PHONE,$LIM"
 [VINCENT]="equalizer=f=1200:t=q:w=1.2:g=3,$LIM"
 [VINCENT_TV]="equalizer=f=1200:t=q:w=1.2:g=3,$TV,$LIM"
 [FELIX]="$(P 1.059463),highpass=f=130,treble=g=3:f=6000,equalizer=f=1200:t=q:w=1.2:g=2,$LIM"
 [ADELA]="$(P 0.943874),highpass=f=90,lowpass=f=7500,$LIM"
 [TELLER]="highpass=f=100,$LIM"
 [LADY]="$(P 0.917004),atempo=0.97,lowpass=f=7000,$LIM"
 [BAKER]="$(P 1.059463),highpass=f=120,$LIM"
 [INFORMANT_PHONE]="highpass=f=90,$PHONE,$LIM"
)
python3 -c "
import json,sys
for p in json.load(open('pieces.json')): print(p['id'], p['who'])" > tmp_map.txt
n=0
while read -r id k; do
  if [ ! -s "chained/$id.wav" ] || [ "pieces/$id.wav" -nt "chained/$id.wav" ]; then
    ffmpeg -nostdin -v error -y -i "pieces/$id.wav" -af "${C[$k]},apad=pad_dur=0.12" -ar 48000 -ac 1 -sample_fmt s16 "chained/$id.wav"
    n=$((n+1))
  fi
done < tmp_map.txt
rm -f tmp_map.txt
echo "chained $n new, $(ls chained | wc -l) total"
# gate: a chained piece keeps the piece's level within ±6 dB (phone/TV ±25 dB), never silence: a broken filter shows
python3 - <<'PY'
import json, subprocess
bad = []
for p in json.load(open("pieces.json")):
    def mv(f):
        o = subprocess.run(["ffmpeg", "-v", "info", "-i", f, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
        return float(o.split("mean_volume:")[1].split()[0])
    a, b = mv(f"pieces/{p['id']}.wav"), mv(f"chained/{p['id']}.wav")
    lim = 25 if p["who"].endswith(("_PHONE", "_TV")) else 6     # a phone / TV band loses level on purpose (the mix re-levels it)
    if abs(a - b) > lim or b < -50:
        bad.append((p["id"], p["who"], a, b))
print("chain level gate:", "OK" if not bad else bad)
PY

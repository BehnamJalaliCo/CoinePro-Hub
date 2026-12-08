#!/usr/bin/env bash
# premix -> the delivery master: -14 LUFS integrated (IG/YouTube), true peak <= -1 dBTP (limiter run at 4x = 192 kHz,
# i.e. an oversampled true-peak limit), 48 kHz s24 WAV + 320k MP3; prints the measured result.
set -euo pipefail
IN=$1; OUT=$2   # OUT without extension
m=$(ffmpeg -hide_banner -nostats -i "$IN" -af ebur128=peak=true -f null - 2>&1 | grep -A20 Summary)
I=$(echo "$m" | awk '/I:/{print $2; exit}')
G=$(python3 -c "print(round(-14.0-($I),2))")
ffmpeg -v error -y -i "$IN" -af "volume=${G}dB,aresample=192000,alimiter=limit=0.84:attack=1:release=60:level=disabled,aresample=48000" -c:a pcm_s24le "$OUT.tmp.wav"
# second pass: trim the tiny loudness loss of the limiter
I2=$(ffmpeg -hide_banner -nostats -i "$OUT.tmp.wav" -af ebur128 -f null - 2>&1 | grep -A6 Summary | awk '/I:/{print $2; exit}')
G2=$(python3 -c "print(round(-14.0-($I2),2))")
ffmpeg -v error -y -i "$IN" -af "volume=$(python3 -c "print($G+$G2)")dB,aresample=192000,alimiter=limit=0.84:attack=1:release=60:level=disabled,aresample=48000" -c:a pcm_s24le "$OUT.wav"
rm -f "$OUT.tmp.wav"
ffmpeg -v error -y -i "$OUT.wav" -c:a libmp3lame -b:a 320k "$OUT.mp3"
for f in "$OUT.wav" "$OUT.mp3"; do
  echo "== $f"; ffmpeg -hide_banner -nostats -i "$f" -af ebur128=peak=true -f null - 2>&1 | grep -A12 Summary | grep -E "I:|LRA:|Peak:"
done

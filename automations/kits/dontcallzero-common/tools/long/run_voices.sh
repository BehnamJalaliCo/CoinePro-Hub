#!/usr/bin/env bash
# Long 1 voices, after the TTS run (speak_long.py output in <takes>/run*.out):
#   decode (one WAV header) -> w48 (ffmpeg 48 kHz) -> split + cut + per-piece ASR (stt image) -> chains (host ffmpeg)
# Usage: run_voices.sh <takes dir> [take names...]   (names = re-split only these takes)
set -euo pipefail
T=$1; shift || true
K=$(cd "$(dirname "$0")" && pwd)
cd "$T"
python3 "$K/../reel/decode.py" run*.out > /dev/null
mkdir -p w48
for f in raw/*.wav; do n=$(basename "$f" .wav)
  [ -s "w48/$n.wav" ] && [ "w48/$n.wav" -nt "$f" ] || ffmpeg -nostdin -v error -y -i "$f" -af aresample=48000:resampler=soxr -ac 1 -sample_fmt s16 "w48/$n.wav"
done
docker run --rm --network none --user "$(id -u):$(id -g)" -e HOME=/tmp -e THREADS="${THREADS:-4}" --cpus "${CPUS:-4}" \
  -v "$PWD":/w -w /w -v "$K":/t:ro -v /home/Hub/CoinePro-Hub/automations/kits/_craft/tools/engine:/vc:ro \
  -v /home/Hub/dontcallzero/episodes/ep01-reel01/edit/takes:/reel:ro -v coinepro-hq_stt-models:/models:ro \
  --entrypoint python coinepro-hq/stt:0.1.0 /t/split_cut.py "$@"
bash "$K/chains.sh" "$PWD"

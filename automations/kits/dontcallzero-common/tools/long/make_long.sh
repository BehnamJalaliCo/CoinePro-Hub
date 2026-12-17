#!/usr/bin/env bash
# Long 1 — ONE command from the voices to a checked MP4. Renders whatever pictures exist in pics/; a missing beat
# gets a clearly marked PLACEHOLDER («PICTURE PENDING · Lnnn»), so the same command makes the draft now and the
# final once all 265 pictures are kept.
#   make_long.sh draft    -> final/ep01-long-draft.mp4  (x264 preset medium)
#   make_long.sh final    -> final/ep01-long.mp4        (x264 preset slow)
# Steps: timeline (stdlib) -> overlays (api image) -> mix (api image) -> master -14 LUFS / -1 dBTP (host ffmpeg)
#        -> render 1920x1080 (api image) -> QC: frames/pauses/loudness (api image) + transcript/bursts (stt image)
#        -> final/QC*.json + chapters (youtube_long.json / description, thumbnail: deliverables.py).
# The voices (TTS + split + chains) are made before, once: speak_long.py + run_voices.sh (see README_LONG in DECISIONS).
#   FROM=render make_long.sh draft  -> start at a later step (timeline|overlays|mix|master|render|qc|deliverables)
set -euo pipefail
MODE=${1:-draft}
STEPS=(timeline overlays mix master render qc deliverables); FROM=${FROM:-timeline}; GO=0
run() { [ "$1" = "$FROM" ] && GO=1; [ $GO = 1 ]; }
K=$(cd "$(dirname "$0")" && pwd)
EP=/home/Hub/dontcallzero/episodes/ep01-long
ED=$EP/edit; FD=$EP/final; mkdir -p "$FD" "$ED/mix"
if [ "$MODE" = final ]; then OUT=$FD/ep01-long.mp4; PRESET=slow; else OUT=$FD/ep01-long-draft.mp4; PRESET=medium; fi
API=(docker run --rm --network none --user "$(id -u):$(id -g)" -e HOME=/tmp --cpus "${CPUS:-5}" --memory 6g
     -v "$K/../..:/k:ro" -v "$ED":/e -v "$EP/pics":/pics:ro -v "$FD":/f
     -v /home/Hub/CoinePro-Hub/design/fonts/pro/fanum:/hub/design/fonts/pro/fanum:ro
     -v /home/Hub/CoinePro-Hub/automations/kits/_craft/tools/engine:/vc:ro -v /home/Hub/dontcallzero/brand:/brand:ro
     --entrypoint python coinepro-hq/api:0.1.0)
STT=(docker run --rm --network none --user "$(id -u):$(id -g)" -e HOME=/tmp --cpus 4 -v "$K/../..:/k:ro" -v "$ED":/e -v "$FD":/f
     -v /home/Hub/CoinePro-Hub/automations/kits/_craft/tools/engine:/vc:ro -v coinepro-hq_stt-models:/models:ro
     --entrypoint python coinepro-hq/stt:0.1.0)
run timeline && echo "== $(date -u +%H:%M:%S) timeline" && python3 "$K/timeline.py" "$ED"
run overlays && echo "== $(date -u +%H:%M:%S) overlays" && "${API[@]}" /k/tools/long/overlays_long.py /e
run mix && echo "== $(date -u +%H:%M:%S) mix" && "${API[@]}" /k/tools/long/mix_long.py /e
run master && echo "== $(date -u +%H:%M:%S) master" && bash "$K/../reel/master.sh" "$ED/mix/premix.wav" "$ED/mix/master"
if run render; then
    echo "== $(date -u +%H:%M:%S) render ($PRESET)"
    TEMP_OUT="${OUT%.mp4}.rendering.mp4"
    "${API[@]}" /k/tools/long/render_long.py /e /pics "/f/$(basename "$TEMP_OUT")" /e/mix/master.wav --preset "$PRESET"
    mv -T -- "$TEMP_OUT" "$OUT"
fi
Q=$FD/qc_$(basename "$OUT" .mp4)
run qc && echo "== $(date -u +%H:%M:%S) qc" && "${API[@]}" /k/tools/long/qc_long.py /e /pics "/f/$(basename "$OUT")" "/f/$(basename "$Q").json" \
  && ffmpeg -nostdin -v error -y -i "$OUT" -ac 1 -ar 16000 -c:a pcm_s16le "$ED/mix/qc_a16.wav" \
  && ffmpeg -nostdin -v error -y -i "$OUT" -ac 1 -ar 48000 -c:a pcm_s16le "$ED/mix/qc_a48.wav" \
  && "${STT[@]}" /k/tools/long/qc_asr_long.py /e /e/mix/qc_a16.wav /e/mix/qc_a48.wav "/f/$(basename "$Q")_asr.json"
run deliverables && echo "== $(date -u +%H:%M:%S) deliverables" && "${API[@]}" /k/tools/long/deliverables.py /e /pics /f
python3 "$K/qc_md.py" "$ED" "$FD" "$(basename "$OUT")"
echo "== $(date -u +%H:%M:%S) done: $OUT"

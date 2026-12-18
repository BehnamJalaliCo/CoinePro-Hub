#!/usr/bin/env bash
# Use the same signed-in Studio manager and profile locks as the other Hub uploaders.
set -euo pipefail

tool=$(cd "$(dirname "$0")" && pwd)
stage=$1
video=$2
final=$3
release=$4
sha=$5
kind=${6:-short}
evening_end=${DCZ_LONG_EVENING_END:-0}
asap_until=${DCZ_ASAP_UNTIL:-0}
if [[ "$evening_end" != 0 ]]; then
    [[ "$kind" == long && "$video" == /home/Hub/dontcallzero/episodes/ep02-long/final/ep02-long.mp4 ]] || exit 2
fi
profile=/var/lib/docker/volumes/coinepro-hq_hq-substitute-web/_data/youtube-web
case "$stage" in
    look|upload_public|verify_public) ;;
    *) exit 2 ;;
esac
test -s "$video"
case "$kind" in
    short) out=$final/studio ;;
    long) out=$final/studio-long ;;
    *) exit 2 ;;
esac
test -s "$final/youtube_${kind}.json"
STUDIO_METADATA=$(cat "$final/youtube_${kind}.json")
export STUDIO_METADATA
# 10001 is the existing Studio browser user. The Hub group retains access to its receipts.
test -d "$out" || sudo -n install -d -m 2770 -o 10001 -g Hub "$out"
exec 7>/home/Hub/sites/dotcoin-youtube.lock 8>/home/Hub/sites/bjtech-youtube.lock \
     9>/home/Hub/sites/yt-comments.lock 6>/home/Hub/sites/yt-growth.lock
for lock in 7 8 9 6; do
    flock -w 120 "$lock" || exit 75
done
until_ts=$(sudo -n cat "$profile/.hq-open-until" 2>/dev/null || true)
if [[ "$until_ts" =~ ^[0-9]+$ ]] && (( until_ts > $(date +%s) )); then
    exit 75
fi
if docker exec coinepro-hq-browser-web-1 sh -c 'ps -eo args | grep -q "[u]ser-data-dir=/profiles/youtube-web"'; then
    exit 75
fi
cd "$tool/../../../../.."
timeout 2000 infra/compose/hq.sh --profile web-login run --rm --no-deps -T --name hq-dcz-nightly-studio \
    -e "STAGE=$stage" -e "UPLOAD_START_EPOCH=$release" -e "REEL_SHA256=$sha" \
    -v "$tool/studio.py:/x/dcz.py:ro" -v "$video:/x/video.mp4:ro" \
    -e "DCZ_MEDIA=$kind" -e "DCZ_LONG_EVENING_END=$evening_end" -e "DCZ_ASAP_UNTIL=$asap_until" -e STUDIO_METADATA -v "$out:/out" \
    --entrypoint sh browser-web-login -c \
    'Xvfb :99 -screen 0 1280x900x24 -nolisten tcp >/dev/null 2>&1 & sleep 1; DISPLAY=:99 HOME=/tmp python3 /x/dcz.py'

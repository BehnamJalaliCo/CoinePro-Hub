#!/usr/bin/env bash
# run_new_pics.sh T N1 N2 ... — one ChatGPT job per new picture (try T), one at a time; sheetjob.py waits for hub gpt
# calls first (gate: none queued/running, player not held). Output: episodes/ep01-reel01/tries/NX-tT.png
set -uo pipefail
T=$1; shift
E=/home/Hub/dontcallzero/episodes/ep01-reel01
K=/home/Hub/CoinePro-Hub/automations/kits/dontcallzero-common/tools
python3 "$K/reel/pics_new.py" "$@" >/dev/null
mkdir -p "$E/tries"
for N in "$@"; do
  mapfile -t REFS < "$E/prompts/$N.refs"
  echo "== $N try $T $(date -u +%H:%M:%S)"
  ( cd "$K" && timeout 1500 python3 sheetjob.py "$E/prompts/$N.txt" "$E/tries/$N-t$T.png" "${REFS[@]}" ) || echo "!! $N failed rc=$?"
done
echo "== done $(date -u +%H:%M:%S)"

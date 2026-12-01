#!/bin/bash
# fetch_loop.sh <queued.txt> <pics dir>: waits for each ChatGPT call, fetches the made picture (max 4 h)
Q=$1; D=$2; mkdir -p $D; end=$(( $(date +%s) + ${FETCH_MAX_S:-14400} ))
while [ $(date +%s) -lt $end ]; do
  left=0
  while read -r _ n cr call _; do
    [ -s $D/$n.png ] || [ -e $D/$n.failed ] && continue
    st=$(docker exec coinepro-hq-postgres-1 psql -U postgres -d hq -Atc "SELECT state||'|'||coalesce(state_reason,'') FROM substitutes.calls WHERE id='$call'")
    case "$st" in
      done*) docker exec -i -e REFS=$cr coinepro-hq-api-1 python - < /home/Hub/bin/creative_fetch_20261128.py 2>/dev/null | grep '^B64' | head -1 | awk '{print $4}' | base64 -d > $D/$n.png
             echo "$(date -u +%T) $n $cr done $(stat -c %s $D/$n.png)";;
      failed*|cancel*|skipped*) echo "$st" > $D/$n.failed; echo "$(date -u +%T) $n $cr $st";;
      *) left=$((left+1));;
    esac
  done < $Q
  [ $left -eq 0 ] && break
  sleep 45
done
echo "END $(ls $D/*.png 2>/dev/null | wc -l) pics, $(ls $D/*.failed 2>/dev/null | wc -l) failed"

#!/bin/bash
# sync_pics.sh <src dir> <studio dst dir>: copies new pictures to the workshop until 21 are there (max 4 h)
S=$1; T=$2; end=$(( $(date +%s) + 14400 ))
while [ $(date +%s) -lt $end ]; do
  for f in $S/[0-2][0-9].png; do [ -s "$f" ] || continue; n=$(basename $f)
    sudo -n -u studio test -s $T/$n || { cat $f | sudo -n -u studio bash -c "cat > $T/$n.part && mv $T/$n.part $T/$n"; echo "$(date -u +%T) synced $n"; }
  done
  [ $(sudo -n -u studio bash -c "ls $T/[0-2][0-9].png 2>/dev/null | wc -l") -ge 21 ] && break
  sleep 30
done; echo END

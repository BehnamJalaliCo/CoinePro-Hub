#!/bin/bash
# waits for the 4 cast sheets, registers them as refs, queues the 113 long01 shots, then fetches the pictures
L=/home/Hub/makethecall/long01; B=/home/Hub/makethecall/bin; S=/tmp/claude-1000/-home-Hub/86af7e7c-8d1f-4355-844e-111ff70bfac4/scratchpad
for i in $(seq 1 120); do grep -q '^END' $L/sheets/fetch.log && break; sleep 30; done
cat $L/sheets/fetch.log
for c in c1 c2 c3 c4; do [ -s $L/sheets/$c.png ] || { echo "missing sheet $c"; exit 2; }; done
python3 - > $S/cast_refs.json <<'PY'
import base64, json
L="/home/Hub/makethecall/long01/sheets/"
print(json.dumps([{"name": f"cast_{n}.png", "b64": base64.b64encode(open(L+f"{c}.png","rb").read()).decode()}
                  for c, n in (("c1","dex"),("c2","kovac"),("c3","victor"),("c4","rios"))]))
PY
OUT=$(docker exec -i -e SCRIPT="$(cat $B/hub_refs.py)" coinepro-hq-api-1 python -c "import os; exec(compile(os.environ['SCRIPT'],'hub_refs','exec'))" < $S/cast_refs.json 2>&1 | grep OUT | cut -c5-)
echo "cast refs $OUT"
python3 - "$OUT" > $L/refs.json <<'PY'
import json, sys
c = json.loads(sys.argv[1]); you = json.loads(open("/home/Hub/makethecall/bin/refs_ids.txt").read()[4:])
print(json.dumps({"YOU": you["character_sheet.png"], "DEX": c["cast_dex.png"], "KOVAC": c["cast_kovac.png"],
                  "LANE": c["cast_victor.png"], "RIOS": c["cast_rios.png"]}))
PY
python3 $B/long_job.py $L/script.md $L/refs.json > $S/long01_job.json
docker exec -i -e SCRIPT="$(cat $B/queue_gpt.py)" coinepro-hq-api-1 python -c "import os; exec(compile(os.environ['SCRIPT'],'queue_gpt','exec'))" < $S/long01_job.json 2>&1 | grep -E "SHOT|rror" > $L/pics/queued.txt
echo "queued $(grep -c SHOT $L/pics/queued.txt) shots at $(date -u +%T)"
FETCH_MAX_S=43200 nohup $B/fetch_loop.sh $L/pics/queued.txt $L/pics > $L/pics/fetch.log 2>&1 &

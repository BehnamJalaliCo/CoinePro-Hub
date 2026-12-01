# PIPELINE — how an episode is made (as run on 2026-12-01)

1. **Story** (Claude): the script as shot lines `NN | VOICE: line | PICTURE` (see long/long01/script.md) or
   an episode prompts file (season1/ep01/prompts.md: STYLE block, the place, the shots).
2. **References** (once per character): `tools/hub_refs.py` registers sheets as IG company files (stdin JSON
   [{name,b64}] → file ids). The main sheet's id is in `/home/Hub/makethecall/bin/refs_ids.txt`; long01's cast
   ids in `/home/Hub/makethecall/long01/refs.json`.
3. **Pictures** (ChatGPT through the hub's `gpt` player): `tools/long_job.py <script> <refs.json>` builds the
   job (STYLE + cast sheets attached per shot + the place carried over from the last named location), then
   `tools/queue_gpt.py` (run inside coinepro-hq-api-1 with SCRIPT env) queues one creative per shot
   (placement `banner` = 16:9, `instagram_story` = 9:16). `tools/fetch_loop.sh <queued.txt> <dir>` fetches each
   picture when its call is done (`NN.png`, or `NN.failed`). Measured: ~2 min a picture, one lane.
4. **Voices**: `tools/voice_make.py` (inside the api container, items via ITEMS env) → one ogg per line,
   narrator Orus + the cast voices (CHARACTERS.md). Free-tier keys: ~100 lines/day in all.
5. **Assembly** (Hydrogen): a brief like season1/ep01/brief.md in a workshop folder
   (`/home/studio/mtc-<ep>/` with pics/ and voice/), then
   `sudo -u studio bash -lc 'AGY_ALLOW_HIGH=1 /home/studio/bin/agy-build --detach --model gemini-4-hydrogen-high
   --timeout 10800 <dir> <dir>/brief.md'`; follow with `agy-build --wait <dir>`. The brief demands an
   episode.json so the next episode is data, not code.
6. **Review** (Claude): the contact sheet + spot frames; no blur, no cropped faces, captions in sync, HUD
   readable, sound levels. Then the owner sees the video.
7. **Publish**: IG reel (by hand until IG-Hub is connected), YT short + long via a separate browser profile
   for the channel (makethecall.tv@gmail.com). Times: New York prime — reels/shorts ~12:15 pm or 7:30 pm ET,
   longs Thu–Sun ~2 pm ET. Flow hours are stored in Tehran time (+8:30 ET in US winter, +7:30 in US summer).

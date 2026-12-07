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
   narrator Orus + the cast voices (CHARACTERS.md). Five billed keys in turn (OpenBao hq/voice/google, -more, -pool): no daily cap reached (113 lines on 12-02).
5. **Assembly** — ⟨2026-12-04⟩ the daily long: the kit's own chain, run by the session (`makethecall-long/tools/build.py
   --detach`: ASR, stills, timeline, audio + crackle gates, mix check, render, then the 9:16 cuts with covers); no
   Hydrogen. Before (S1E1, Long 01): Hydrogen: a brief like season1/ep01/brief.md in a workshop folder
   (`/home/studio/mtc-<ep>/` with pics/ and voice/), then
   `sudo -u studio bash -lc 'AGY_ALLOW_HIGH=1 /home/studio/bin/agy-build --detach --model gemini-4-hydrogen-high
   --timeout 10800 <dir> <dir>/brief.md'`; follow with `agy-build --wait <dir>`. The brief demands an
   episode.json so the next episode is data, not code. ⟨2026-12-06⟩ Hydrogen cannot = `agy-build --wait` / build/.agy/log.txt ends `AGY_STATUS=QUOTA` («every Google account's Hydrogen quota is used up …»), or `AGY_STATUS=ERROR` with a Google login refusal in the log («Eligibility check failed», «Verify your account», «not currently available in your location», sign in / 401) or exit 127, or the same work fails twice → the session's Claude builds
   the same thing itself at once (same brief, tools, outputs and review), never waiting for Hydrogen.
6. **Review** (Claude): the contact sheet + spot frames; no blur, no cropped faces, captions in sync, HUD
   readable, sound levels. Then the owner sees the video.
7. **Publish** — ⟨2026-12-04⟩ the long at 21:00 New York; its reel + 3 promos as YouTube Shorts the next New York day
   (08:30 promo1, 12:30 the reel, 16:30 promo2, 19:30 promo3 ET), each with its cover and the episode in its
   description (Related video: refused to the Editor account, 12-04); the reel's file + cover + caption in /home/Hub/makethecall/reels/<day>/ for the owner's Instagram post.
   Before: IG reel (by hand until IG-Hub is connected), YT short + long via a separate browser profile
   for the channel (makethecall.tv@gmail.com). Times (owner 2026-12-02): EVERYTHING at **21:00 New York** — Shorts/reels daily,
   long videos too (1–4 a week) = 05:30 Tehran in US winter, 04:30 from US DST (2027-03-14). Flow hours are stored in Tehran time (+8:30 ET in US winter, +7:30 in US summer).

# yt-shorts — Shorts cut from each long video (owner 2026-11-30)

**2026-12-14** Keep the source motion and complete sentences. The cutter budgets 20–40 s including
the available breathing room, rejecting overlaps. Fades stay outside the selected words. Verify the first and last
words by ear, since fine positions inside a subtitle cue are approximate.

> **All new artwork** must use native image generation inside ChatGPT **Chat** through the Hub web
> player. Use `substitute.call` with seat `creative`, kind `image`, player `gpt`. Keep the call reference,
> original file and approved assets. If unavailable, held or slow, record the pending step and resume it
> on the next turn, however long it takes. Check the existing call before retrying a failed request.
> No Work mode, other generator, image API, local substitute or reused placeholder. Continue ordinary
> editing, type, animation, verified source material and speech. Do not deliver a missing picture.

The owner: follower growth through YouTube Shorts is «خیلی خیلی مهم»; «همه رو بساز». Each day's long video
(bjtech_long, dotcoin_long) gives 3–4 Shorts. Nobody improvises them: this kit cuts, the hub uploads.

- **Who chooses the moments:** the long video's own session (`out/shorts.json`, kits bjtech-longform §13b and
  dotcoin-longform §11b). Without it, `cut.py` chooses from the timed subtitles (whole sentences, a hook first,
  no intro promise, no outro, nothing dated, different chapters).
- **What a Short is:** 1080×1920 H.264 CRF 17, 30 fps, BT.709; the 16:9 picture WHOLE in the channel's frame on
  a blurred copy of itself (never a centre crop of the long video's own text); round logo + handle; the moment's
  title; a progress bar; big Persian captions (1–3 words, the spoken word lit; word times from the cues the
  long video's kit aligned to the voice); a hook card in frame 0 for 1.5 s; cut on whole sentences so the loop
  lands on the hook; −14 LUFS, true peak −1.5 dBTP; never silent (silence over 2 s fails it).
- **Typography:** every picture with text (frame, hook card, each caption state) passes the fa-type gate before
  it is used: the font that drew every glyph (a system font fails), boxes, the number rules; Latin runs are
  isolated left-to-right (their trailing mark stays outside), figures by fatype.normalize.
- **Cover:** the moment's picture in the Short's frame with its hook card (no captions), JPEG ≤ 2 MB.
- **Themes:** `bjtech` (Estedad + Geist, ink + the spectrum, cyan lit word) and `dotcoin` (IRANYekanX FaNum,
  black + mustard #F3C242, mustard pill with a black ring). Add a channel = a theme here + a row in
  automations/sites/youtube/long_shorts.py CHANNELS.

Run (as studio): `/home/studio/kits/prochart-reels/venv-render/bin/python -I cut.py SPEC.json` (the spec in
cut.py's docstring). The hub's `automations/sites/youtube/long_shorts.py` (timer yt-long-shorts) does it for
every long video and uploads the Shorts at the channel's fixed hours. Sync: `automations/kits/sync.sh yt-shorts`.

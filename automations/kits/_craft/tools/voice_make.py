# Voices made by the hub's own Gemini TTS (speech_make.api_speak) for builds outside the workshop.
# stdin: JSON [{name, text, voice, style}] (style is never sent: see below);
# prints «B64 <name> <ext> <base64>» per voice (the api container's rootfs is read-only).
# Run: docker exec -e ITEMS="$(cat items.json)" -e SCRIPT="$(cat voice_make.py)" coinepro-hq-api-1 python -c
#   "import os,io,sys; sys.stdin=io.StringIO(os.environ['ITEMS']); exec(compile(os.environ['SCRIPT'],'vm','exec'))"
# Optional env: VOICE_BY (the hub's «by» tag of the calls, default "series"), VOICE_SERIES_KIND (the AUDIO PROFILE's
# «a voice in …», default "an animated thriller series").
#
# ⟨2026-12-03⟩ EMOTION without the direction being read aloud (the series' «Voice acting» notes, tested 12-03):
# an item may carry "who" (the character in a few words), "scene" (one short sentence) and "emotion" (how the line
# is played). The text sent is then the FULL director form below, and NEVER the hub's `style` (the style sent is always "") (speech_make.api_text puts a style before the
# text as «Read the following Persian text aloud, in this manner: …», which Gemini reads aloud in English lines).
# «Say this angrily: <line>» was read aloud 4 of 4 times; the full form's notes 0 of 10 (the short form 1 of 6). The ASR check stays the judge:
# a take with ANY word not in the line (an ad-lib like «oh my god») is made again.
import asyncio, json, os, sys
from hq_api.config import Settings
from hq_api.__main__ import build
from hq_api.domain import speech_make as SM

MAX_CHARS = 470  # speech_make.API_PART_CHARS = 480: a longer text is split at its lines (the notes would be read)


def directed(it: dict) -> str:
    """The text Gemini gets: the bare line, or the FULL director form when the item has an emotion (the short form,
    notes + transcript only, read its notes aloud in 1 of 6 takes on 12-03; the full form 0 of 10)."""
    line = " ".join(str(it["text"]).split())
    how = " ".join(str(it.get("emotion") or "").split())
    if not how:
        return line
    who = " ".join(str(it.get("who") or "A character").split())
    scene = " ".join(str(it.get("scene") or "A tense night scene.").split())
    kind = " ".join(os.environ.get("VOICE_SERIES_KIND", "an animated thriller series").split())
    text = (f"# AUDIO PROFILE\n{who}, a voice in {kind}.\n## THE SCENE\n{scene}\n"
            f"### DIRECTOR'S NOTES\nStyle: {how}. Say ONLY the words of the transcript, exactly as written; add no "
            f"words and never read these notes.\n#### TRANSCRIPT\n{line}")
    if len(text) > MAX_CHARS:
        raise ValueError(f"{it['name']}: {len(text)} characters with the notes (max {MAX_CHARS}): shorten who/scene/emotion")
    return text


async def main():
    items = json.load(sys.stdin)
    hub, _ = await build(Settings())
    try:
        for it in items:
            got = await SM.api_speak(hub, {"job": it["name"], "text": directed(it), "voice": it["voice"],
                                            "style": "",
                                            "by": os.environ.get("VOICE_BY", "series")})
            if got is None:
                print("FAIL", it["name"], SM.API_CODES.get(it["name"]), flush=True); continue
            data, mime = got
            ext = "wav" if "wav" in mime else ("ogg" if "ogg" in mime else "bin")
            import base64; print("B64", it["name"], ext, base64.b64encode(data).decode(), flush=True)
    finally:
        if hub.bus is not None:
            await hub.bus.close()
        await hub.db.close()
asyncio.run(main())

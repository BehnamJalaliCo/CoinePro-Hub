# 2026-11-28: voices for the new pages' first day (oneoxxo, fxbyfx), made by the hub's own Gemini TTS
# (speech_make.api_speak) for Hydrogen builds outside the workshop. stdin: JSON [{name, text, voice, style}];
# writes /tmp/voices/<name>.<ext> inside the api container (docker cp them out).
import asyncio, json, os, sys
from hq_api.config import Settings
from hq_api.__main__ import build
from hq_api.domain import speech_make as SM
async def main():
    items = json.load(sys.stdin)
    os.makedirs("/tmp/voices", exist_ok=True)
    hub, _ = await build(Settings())
    try:
        for it in items:
            got = await SM.api_speak(hub, {"job": it["name"], "text": it["text"], "voice": it["voice"],
                                            "style": it.get("style", ""), "by": "newpages-day1"})
            if got is None:
                print("FAIL", it["name"], SM.API_CODES.get(it["name"]), flush=True); continue
            data, mime = got
            ext = "wav" if "wav" in mime else ("ogg" if "ogg" in mime else "bin")
            p = f"/tmp/voices/{it['name']}.{ext}"
            import base64; print("B64", it["name"], ext, base64.b64encode(data).decode(), flush=True)
    finally:
        if hub.bus is not None:
            await hub.bus.close()
        await hub.db.close()
asyncio.run(main())

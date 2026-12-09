# Runs inside coinepro-hq-worker-1. ONE model for the whole set (no fallback); keys rotated (only a key's index is
# printed, never a key). Single-voice items go through hq-egress (`gemini-tts` speak, the production path).
# MULTI-SPEAKER items (`speakers`: {name: voice}) — the egress has no multi-speaker field yet — are a LAB call made
# here, straight to generativelanguage.googleapis.com with multiSpeakerVoiceConfig (key in the header only).
# Prints «B64 <name> <mime> <b64>» and «META …».
# Long 1 (12-09): the items come from a FILE (ITEMS_FILE, the {"items": [...]} of tools/long/voice_items.py; a
# 100-call list is too big for an env var); SKIP = names already made; a per-key count is printed at the end.
import asyncio, json, os
import httpx
from hq_api.config import Settings
from hq_api.__main__ import build
from hq_api.voice import remote
MODEL = os.environ.get("MODEL", "gemini-3.8-flash-tts")
ONLY = set(filter(None, os.environ.get("ONLY", "").split(",")))
PACE = float(os.environ.get("PACE", "7"))
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
async def direct(key, it):
    # 3.8 multi-speaker: every text part = ONE turn with speechMetadata.speaker
    # (3.8 refuses a systemInstruction) and the direction goes in that turn's short `style`
    body = {"contents": [{"parts": [{"text": t, "speechMetadata": {"speaker": s, "style": st}} for s, t, st in it["turns"]]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"multiSpeakerVoiceConfig": {
                "speakerVoiceConfigs": [{"speaker": s, "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": v}}}
                                        for s, v in it["speakers"].items()]}}}}
    async with httpx.AsyncClient(timeout=120) as c:
        r = await c.post(URL, json=body, headers={"x-goog-api-key": key})
    if r.status_code != 200:
        code = "quota" if r.status_code == 429 else f"http_{r.status_code}"
        try:
            e = r.json().get("error", {}); msg = (e.get("status", "") + " " + e.get("message", ""))[:200]
        except Exception:
            msg = ""
        if r.status_code == 429 and "minute" in msg.lower():
            code = "rate_limited"
        return {"outcome": "error", "code": code, "msg": msg.replace(key, "***")}
    d = r.json()
    for p in d["candidates"][0]["content"]["parts"]:
        if "inlineData" in p:
            return {"outcome": "ok", "data": {"mime": p["inlineData"].get("mimeType", ""), "audio_b64": p["inlineData"]["data"],
                                              "usage": d.get("usageMetadata")}}
    return {"outcome": "error", "code": "no_audio"}
async def main():
    raw = json.load(open(os.environ["ITEMS_FILE"])) if os.environ.get("ITEMS_FILE") else json.loads(os.environ["ITEMS"])
    raw = raw["items"] if isinstance(raw, dict) else raw
    skip = set(filter(None, os.environ.get("SKIP", "").split(",")))
    items = [it for it in raw if (not ONLY or it["name"] in ONLY) and it["name"] not in skip]
    per_key = {}
    hub, _ = await build(Settings())
    try:
        keys = await remote.keys_of(hub, "google")
        spent = set(); start = int(os.environ.get("START", "0"))
        for i, it in enumerate(items):
            done = False
            for j in range(len(keys)):
                kn = (start + i + j) % len(keys)
                if kn in spent:
                    continue
                if "speakers" in it:
                    out = await direct(keys[kn], it)
                else:
                    out = await remote.egress().call(hub, {"channel": "gemini-tts", "op": "speak", "model": MODEL,
                                                          "key": keys[kn], "voice": it["voice"], "text": it["text"]})
                code = out.get("code")
                per_key[kn] = per_key.get(kn, 0) + 1
                if out.get("outcome") == "ok":
                    d = out.get("data") or {}
                    print("META", it["name"], "ok", MODEL, kn, json.dumps(d.get("usage")), flush=True)
                    print("B64", it["name"], d.get("mime", "").replace(" ", ""), d.get("audio_b64", ""), flush=True)
                    done = True
                    break
                print("META", it["name"], code, MODEL, kn, out.get("msg", ""), flush=True)
                if code == "quota":
                    spent.add(kn)
                elif code == "rate_limited":
                    await asyncio.sleep(61)
                else:
                    break
            if not done and len(spent) == len(keys):
                print("STOP all keys spent on", MODEL, flush=True)
                break
            await asyncio.sleep(PACE)
        print("KEYS", len(keys), "calls per key index", json.dumps(per_key), flush=True)
        del keys
    finally:
        if hub.bus is not None: await hub.bus.close()
        await hub.db.close()
asyncio.run(main())

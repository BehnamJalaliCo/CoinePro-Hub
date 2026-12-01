# 2026-12-01 Make The Call: register brand reference pictures as IG company files (for ChatGPT image calls).
# stdin: JSON [{"name":..., "b64":...}] ; prints {name: file_id}
import asyncio, base64, json, sys
from hq_api.config import Settings
from hq_api.__main__ import build
from hq_api.domain import files as FI
async def main():
    items = json.loads(sys.stdin.read()); hub, _ = await build(Settings()); out = {}
    try:
        async with hub.db.tx(await hub.companies.ids()) as tx:
            co = await tx.scalar("SELECT id FROM core.companies WHERE code = 'IG'")
            for it in items:
                data = base64.b64decode(it["b64"]); key, sha = await hub.storage.put(data)
                fid = await FI.insert(tx, company_id=co, name=f"makethecall_{it['name']}", mime="image/png",
                                      size=len(data), sha256=sha, storage_key=key, kind="image", by_kind="service",
                                      by_code="hub", meta={"project": "makethecall", "use": "character reference"})
                out[it["name"]] = str(fid)
        print("OUT " + json.dumps(out))
    finally:
        if hub.bus is not None: await hub.bus.close()
        await hub.db.close()
asyncio.run(main())

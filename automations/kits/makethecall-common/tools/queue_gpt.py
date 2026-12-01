# 2026-12-01 Make The Call: queue ChatGPT image creatives (refs = character sheet + avatar).
# stdin: JSON {"refs":[ids], "shots":[{"n":"01","prompt":...}]}; prints one line per shot.
import asyncio, json, sys
from uuid import UUID
from hq_api.config import Settings
from hq_api.__main__ import build
from hq_api.domain import flow_defs as FD, substitutes as SU
async def main():
    job = json.loads(sys.stdin.read()); hub, _ = await build(Settings())
    try:
        for s in job["shots"]:
            async with hub.db.tx(await hub.companies.ids()) as tx:
                co = await tx.scalar("SELECT id FROM core.companies WHERE code = 'IG'")
                row = await SU.create_creative(tx, hub, FD.HUB, company_id=co, kind="image",
                        brief_md=job.get("brief","Make The Call")+f" {s['n']}", prompt_md=s["prompt"],
                        placement=job.get("placement","instagram_story"), overlay=None, duration_s=None, player="gpt",
                        reference_files=[UUID(r) for r in (s.get("refs") or job["refs"])])
                print("SHOT", s["n"], row["ref"], str(row["call_id"]), row["state"], flush=True)
    finally:
        if hub.bus is not None: await hub.bus.close()
        await hub.db.close()
asyncio.run(main())

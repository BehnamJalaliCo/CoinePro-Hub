"""Instagram @dontcallzero: each episode's verified 90-second reel, once, at its evening release.

The owner, 2026-12-18: «پیج دنت کال زیرو هم وصل کردم میتونی کیتشو و اتوماسیونشو بنویسی». The page is on the
SECOND IG-Hub (box ighub-2, the second Meta app); the hub publishes to it through its usual path: an IG-Hub
`publish` job (session_publish._send) whose command, hq_publish.py on the first IG-Hub box, reaches the second
one for this account (keys/dontcallzero.{key,url}). Nothing here talks to Instagram itself.

- WHAT: the same bytes as the YouTube Short (final/<ep>-reel-90s.mp4, pinned by reel-receipt.json) and its
  bilingual caption (final/instagram-caption.txt) with Instagram's own hashtags instead of #Shorts.
- WHEN: release_pass, from the episode's reel_tehran (21:00 Tehran the night before the long's noon); IG-Hub
  holds it to that minute. The hub's night rule (00:00-08:00 Tehran) moves a late one to the morning.
- ONCE: final/instagram.json records the hub job; a second pass only reports it. A failed send is retried by
  the next pass (the publication key is fixed, so IG-Hub never makes two).
- OFF: the owner's switch, owner.settings.flows_off += 'dontcallzero_instagram'.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime
from pathlib import Path

API = "coinepro-hq-api-1"
ACCOUNT = "dontcallzero"
COMPANY = "IG"
SWITCH = "dontcallzero_instagram"
TAGS = "#dontcallzero #animation #انیمیشن #reels"

# Runs in the api (python -c): the reel (copied into the container) -> one IG-Hub publish job
SEND = r"""
import asyncio, json, os, sys
from datetime import datetime
job = json.loads(sys.stdin.read())
async def main():
    from hq_api.__main__ import build
    from hq_api.config import Settings
    from hq_api import audit
    from hq_api.domain import files as F, flows as FL, gate, session_publish as SPB
    hub, _ = await build(Settings())
    out = {"ok": True}
    try:
        async with hub.db.tx(await hub.companies.ids()) as tx:
            await tx.exec("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))", k="dcz-ig:" + job["key"])
            off = await tx.scalar("SELECT flows_off FROM owner.settings WHERE id = 1") or []
            if job["switch"] in off:
                print(json.dumps({"ok": False, "why": "off"})); return
            co = await tx.first("SELECT id, code FROM core.companies WHERE code = :c", c=job["company"])
            lock = await gate.holding_lock(tx) or await gate.automation_lock(tx, co["id"])
            if lock is not None:
                print(json.dumps({"ok": False, "why": "held: " + str(lock)})); return
            had = await tx.first(
                "SELECT j.id, j.state FROM infra.server_jobs j WHERE j.kind = 'publish' AND j.args ->> 'kind' = 'reel'"
                " AND j.args -> 'session' ->> 'output' = :o AND j.args ->> 'account' = :a"
                " AND j.state NOT IN ('failed', 'cancelled') ORDER BY j.created_at LIMIT 1",
                o=job["key"], a=job["account"])
            if had is not None:
                print(json.dumps({"ok": True, "job": str(had["id"]), "was": had["state"]})); return
            route = await SPB._route(tx, co["id"])
            if not route["ready"] or job["account"] not in route["accounts"]:
                print(json.dumps({"ok": False, "why": "route_not_ready"})); return
            data = open(job["path"], "rb").read()
            key, sha = await hub.storage.put(data)
            if sha != job["sha256"]:
                raise SystemExit("the reel changed on its way into the hub")
            fid = await F.insert(tx, company_id=co["id"], name=job["name"], mime="video/mp4", size=len(data),
                                 sha256=sha, storage_key=key, kind="video", by_kind="service",
                                 by_code=FL.FLOW.code, width=1080, height=1920, duration_s=90.0,
                                 meta={"dontcallzero": job["key"]})
            f = {"id": fid, "name": job["name"], "mime": "video/mp4", "size": len(data)}
            cover = None
            if job.get("cover_path"):
                pic = open(job["cover_path"], "rb").read()
                ckey, csha = await hub.storage.put(pic)
                if csha != job["cover_sha256"]:
                    raise SystemExit("the cover changed on its way into the hub")
                cid = await F.insert(tx, company_id=co["id"], name=job["cover_name"], mime="image/jpeg",
                                     size=len(pic), sha256=csha, storage_key=ckey, kind="image",
                                     by_kind="service", by_code=FL.FLOW.code, width=1080, height=1920,
                                     meta={"dontcallzero": job["key"], "cover_of": str(fid)})
                cover = {"id": cid, "name": job["cover_name"], "mime": "image/jpeg", "size": len(pic)}
            d = {"ref": job["key"], "company": co["code"], "company_id": co["id"], "title": job["title"][:200],
                 "work_ref": None}
            j = await SPB._send(tx, FL.FLOW, d, f, cover, hub=hub, what="reel", account=job["account"],
                                caption=job["caption"], route=route, order=None,
                                scheduled_at=datetime.fromisoformat(job["at"]),
                                publication={"topic_fa": job["title"][:300]})
            out["job"] = str(j["id"])
            out["publication"] = await tx.scalar("SELECT ref FROM media.publications WHERE chain[1] = :j", j=j["id"])
            await audit.record(tx, FL.FLOW, company_id=co["id"], action="flow.publish", action_class="A3",
                               target_kind="publication", target_ref=str(out["publication"] or j["id"]),
                               summary=(f"DontCallZero {job['key']}: the verified 90 s reel to @{job['account']} at "
                                        f"{job['at']} (owner 2026-12-18; the same bytes as the YouTube Short)")[:500])
    finally:
        if hub.bus is not None:
            await hub.bus.close()
        await hub.db.close()
    print(json.dumps(out, ensure_ascii=False, default=str))
asyncio.run(main())
"""


def caption_of(text: str) -> str:
    """The Short's caption for Instagram: its own hashtags instead of #Shorts (2,200 characters at most)."""
    out = text.replace("#dontcallzero #Shorts", TAGS).replace("#Shorts", "").strip()
    return out[:2200]


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def publish(episode: Path, reel: Path, receipt: dict, at: datetime, *, dry: bool = False) -> dict:
    """One IG-Hub publish job for the episode's reel (once: final/instagram.json)."""
    final = episode / "final"
    record = final / "instagram.json"
    if record.is_file():
        done = json.loads(record.read_text())
        if done.get("sha256") == receipt["sha256"] and done.get("job"):
            return done
    if sha(reel) != receipt["sha256"]:
        raise ValueError(f"{episode.name}: the reel changed since its review")
    caption = caption_of((final / "instagram-caption.txt").read_text(encoding="utf-8"))
    key = f"DCZ-{episode.name[2:4]}-reel"
    title = f"Don't Call Zero {episode.name[2:4]}: the 90 s reel"
    job = {"key": key, "account": ACCOUNT, "company": COMPANY, "switch": SWITCH, "caption": caption,
           "title": title, "at": at.isoformat(), "name": f"DontCallZero-{episode.name[2:4]}-Reel-90s.mp4",
           "sha256": receipt["sha256"], "path": f"/tmp/{key}.mp4"}
    # ⟨2026-12-18⟩ owner: the reel goes out with its own cover, in the Episode 1 reel cover's design
    # (final/reel-cover.jpg + reel-cover.json, tools/reel/episode_cover.py); the same cover is the Short's thumbnail.
    cover = final / "reel-cover.jpg"
    meta = json.loads((final / "reel-cover.json").read_text()) if (final / "reel-cover.json").is_file() else {}
    if cover.is_file():
        if meta.get("sha256") != sha(cover):
            raise ValueError(f"{episode.name}: the reel cover changed since it was made")
        job.update(cover_path=f"/tmp/{key}-cover.jpg", cover_sha256=meta["sha256"],
                   cover_name=f"DontCallZero-{episode.name[2:4]}-Reel-Cover.jpg")
    if dry:
        return {"dry": True, **{k: v for k, v in job.items() if k != "caption"}, "caption_chars": len(caption)}
    subprocess.run(["docker", "cp", str(reel), f"{API}:{job['path']}"], check=True, timeout=600)
    if job.get("cover_path"):
        subprocess.run(["docker", "cp", str(cover), f"{API}:{job['cover_path']}"], check=True, timeout=120)
    try:
        run = subprocess.run(["docker", "exec", "-i", API, "python", "-c", SEND], input=json.dumps(job),
                             capture_output=True, text=True, timeout=600)
    finally:
        subprocess.run(["docker", "exec", "-u", "0", API, "rm", "-f", job["path"], job.get("cover_path") or job["path"]],
                       timeout=60)
    lines = [ln for ln in run.stdout.splitlines() if ln.startswith("{")]
    out = json.loads(lines[-1]) if lines else {"ok": False, "why": (run.stderr or "no answer")[-300:]}
    if out.get("ok") and out.get("job"):
        record.write_text(json.dumps({"sha256": receipt["sha256"], "job": out["job"],
                                      "publication": out.get("publication"), "at": job["at"],
                                      "account": ACCOUNT}, indent=1) + "\n")
    return out

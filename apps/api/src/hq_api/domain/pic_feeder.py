"""⟨2026-12-05⟩ THE PICTURE FEEDER: the ChatGPT picture seat never sits idle while a long's session waits.

The owner (2026-12-04/05): the ChatGPT creative seat must never sit idle. The pull-ahead (flow_pull) places the next
long early, but every picture call is still placed by the long's own Claude session on workshop 1, and those turns
sit QUEUED for hours behind the workshop's few Claude slots (infra.server_jobs `queued`): nobody asks a picture, the
seat idles. While a Make The Call long's session is not running, the feeder places that long's NEXT picture calls
itself, exactly as the session would, so its pictures are ready when its turn comes.

Two halves, because the hub's containers never see the workshop's folders (the studio user's
/home/studio/hq-workspace/<ref>, the long's ledger build/pics.json):
  - the host pass (automations/sites/makethecall/pic_feeder.py, a timer, user Hub; the ledger through
    `sudo -u studio`) runs the long's own kit tool: `pics.py next` (its caps: DAY_CAP, BATCH, CHANNEL_CAP, the
    nearer days first), `pics.py prompt NNN` (THE prompt + file_ids, the sheet and characters gates) and, for
    each call placed here, `pics.py sent NNN CR-xxxx` at once, so the session finds it in its ledger;
  - `place` (this module, run inside the api container by that pass) checks every gate again in ONE
    transaction and places the calls as the session's own `substitute.call` does (routes/substitutes.py): the
    data guard, the reference pictures of the long's own company, `create_creative` as the long's holder (an
    agent: the call's caller, the creative's asker) for the long's root work (the same `work_id`), seat
    creative, kind image, placement banner (a cut's vNNN / cover_<cut>: instagram_story, 9:16), player gpt.
    A finished call wakes the session as its own would
    (`creative_done:<ref>`, agents.queue_run keeps ONE queued run per work, and a turn still queued or running
    takes no second one), its picture reaches the turn's in/ as its own do.

The session keeps the LOOK: it saves pics/NNN.png, looks at it and marks done or redo itself; the feeder never
marks done, never asks a redo (the fix is the session's), never asks a shot whose prompt warns or stops.

Only when: the owner's switch is on (`pic_feeder` not in owner.settings.flows_off), nothing is locked, ChatGPT
can take a picture now, its queue is short (fewer than LOW waiting or running: the other pages' pictures still
go between), the seat's Tehran day is RESERVE short of its cap; only Make The Call longs (flow makethecall_long)
`in_progress`, whose session has no turn running now and was not stopped by the owner, whose pictures the
session itself has started (the host pass reads that in the ledger); the nearer publish day first. Pictures only,
ChatGPT only; nothing is published.
"""

from __future__ import annotations

import logging
import re
from datetime import UTC, datetime
from typing import Any

from hq_api import audit
from hq_api.db import Tx
from hq_api.domain import flow_pull as FP
from hq_api.domain import flows as FL
from hq_api.domain import gate
from hq_api.domain import substitutes as S
from hq_api.errors import ApiError
from hq_api.principal import Principal

log = logging.getLogger("hq_api.pic_feeder")

OFF_KEY = "pic_feeder"  # in owner.settings.flows_off: the feeder places nothing
KEY = FL.MTC_LONG
PLAYER, SEAT, KIND, PLACEMENT = FP.PLAYER, FP.SEAT, "image", "banner"
LOW = (
    FP.LOW
)  # the seat's calls waiting or running: the feeder tops the queue up to this, never more
RESERVE = FP.RESERVE  # the seat's Tehran day kept for the other pages
ACTOR = Principal(kind="service", code="pic_feeder", role="service")
# a film shot (NNN, 16:9 banner); ⟨2026-12-05⟩ a vertical cut's portrait redraw (vNNN) or a cut's cover
# (cover_<cut>): 9:16, placement instagram_story (kit pics.py vplan; the owner: no cut is a letterboxed 16:9)
SHOT = re.compile(r"^(?:v?\d{3}|cover_(?:reel|promo[1-3]))$")
TALL = "instagram_story"


def placement_of(shot: str) -> str:
    return PLACEMENT if shot[:1].isdigit() else TALL


# the open longs the feeder may feed, the nearer publish day first: in progress, a holder, no turn of its
# session running now (a queued one is the very wait the feeder fills), not stopped by the owner
LONGS_SQL = """SELECT w.id, w.ref, w.company_id, w.assignee_id, w.run_meta -> 'flow' ->> 'day' AS day
  FROM work.work w
 WHERE w.parent_id IS NULL AND w.run_meta -> 'flow' ->> 'key' = :k AND w.status = 'in_progress'
   AND w.assignee_id IS NOT NULL
   AND NOT EXISTS (SELECT 1 FROM infra.server_jobs j
                    WHERE j.work_ref = w.ref AND j.kind = 'claude' AND j.state = 'running')
   AND NOT EXISTS (SELECT 1 FROM work.workspaces ws WHERE ws.work_id = w.id AND ws.state = 'stopped')
 ORDER BY w.run_meta -> 'flow' ->> 'day', w.created_at"""
HOLDER_SQL = """SELECT e.id, e.code, e.kind, e.status, e.company_id, c.code AS company
  FROM core.employees e JOIN core.companies c ON c.id = e.company_id
 WHERE e.id = :id AND e.status = 'active'"""
OWN_IMAGES_SQL = """SELECT count(*) FROM files.files WHERE id = ANY(CAST(:ids AS uuid[]))
    AND company_id = :co AND kind = 'image'"""


def held(seat: FP.Seat) -> str | None:
    """Why the seat takes nothing from the feeder now (None: it does)."""
    if not seat.ready:
        return "seat_not_ready"
    if seat.waiting >= LOW:
        return "seat_busy"
    if seat.today >= seat.cap - RESERVE:
        return "seat_day_full"
    return None


def room(seat: FP.Seat) -> int:
    """How many calls the feeder may place now: the queue topped up to LOW, inside the day's share."""
    if held(seat) is not None:
        return 0
    return max(0, min(LOW - seat.waiting, seat.cap - RESERVE - seat.today))


async def why_not(tx: Tx, now: datetime) -> tuple[str | None, int]:
    """(why nothing is placed now, or None; the room)."""
    if OFF_KEY in await FL.off_keys(tx):
        return "off", 0
    if await gate.automation_lock(tx) is not None:
        return "locked", 0
    seat = await FP.seat_now(tx, now)
    why = held(seat)
    return why, (0 if why else room(seat))


async def longs(tx: Tx) -> list[dict[str, Any]]:
    """The longs the feeder may feed now, the nearer publish day first."""
    return [dict(r) for r in await tx.all(LONGS_SQL, k=KEY)]


async def due(hub: Any, now: datetime | None = None) -> dict[str, Any]:
    """What the host pass asks first: why not (then nothing else), or the room and the longs (ref, day)."""
    now = now or datetime.now(UTC)
    async with hub.db.tx(await hub.companies.ids()) as tx:
        why, n = await why_not(tx, now)
        if why is not None:
            return {"why": why}
        rows = await longs(tx)
    if not rows:
        return {"why": "no_long"}
    return {"room": n, "longs": [{"ref": r["ref"], "day": r["day"]} for r in rows]}


def holder(emp: dict[str, Any]) -> Principal:
    """The long's holder as the session's own call names it (domain/direct.principal, without a run)."""
    return Principal(
        kind="agent", code=str(emp["code"]), role=str(emp["kind"]), company=str(emp["company"]),
        company_id=emp["company_id"], employee_id=emp["id"], status=str(emp["status"] or "active"),
    )  # fmt: skip


class _Refused(Exception):
    """A call the seat refused: its savepoint is rolled back, nothing of it is left (no failed creative)."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def _ask(shot: dict[str, Any]) -> S.CallIn | str:
    """The session's own call, validated as the route validates it; or why it is not one."""
    n = str(shot.get("shot") or "")
    if not SHOT.match(n):
        return "bad_shot"
    try:
        return S.CallIn(
            seat=SEAT, kind=KIND, placement=placement_of(n), player=PLAYER,
            input_md=str(shot.get("prompt") or ""), file_ids=list(shot.get("file_ids") or []),
        )  # fmt: skip
    except ValueError:  # (pydantic's ValidationError is one)
        return "invalid"


async def _place_one(
    tx: Tx, hub: Any, w: dict[str, Any], who: Principal, body: S.CallIn, shot: str
) -> dict[str, Any]:
    reason = await S.guard(tx, hub, SEAT, body.input_md)
    if reason is not None:
        return {"shot": shot, "skipped": "guard"}
    refs = list(dict.fromkeys(body.file_ids))
    if refs and await tx.scalar(
        OWN_IMAGES_SQL, ids=[str(f) for f in refs], co=w["company_id"]
    ) != len(refs):
        return {"shot": shot, "skipped": "file_ids"}
    try:
        async with tx.conn.begin_nested():
            row = await S.create_creative(
                tx, hub, who, company_id=w["company_id"], kind=KIND, brief_md=body.input_md[:4000],
                prompt_md=body.input_md, placement=body.placement or PLACEMENT, overlay=None, duration_s=None,
                player=PLAYER,
                work_id=w["id"], reference_files=refs or None, images=1,
            )  # fmt: skip
            if row["state"] == "failed":
                call = await tx.one(
                    "SELECT state_reason FROM substitutes.calls WHERE id = :id", id=row["call_id"]
                )
                raise _Refused(S.reason_key(call["state_reason"]) or "failed")
            await audit.record(
                tx, ACTOR, company_id=w["company_id"], action="substitute.call", action_class="A0",
                target_kind="substitute", target_ref=PLAYER,
                summary=f"creative {row['ref']} queued for {w['ref']} shot {shot} as {who.code} (picture feeder)",
            )  # fmt: skip
    except _Refused as exc:
        return {"shot": shot, "refused": exc.reason}
    return {"shot": shot, "creative": str(row["ref"])}


async def _feed(
    tx: Tx, hub: Any, w: dict[str, Any], ask: dict[str, Any], n: int,
    placed: list[dict[str, str]], skipped: list[dict[str, str]],
) -> int:  # fmt: skip
    """One work's asks placed, at most n; the room left (0 after a seat refusal: nothing more this pass)."""
    emp = await tx.first(HOLDER_SQL, id=w["assignee_id"])
    if emp is None:
        skipped.append({"ref": w["ref"], "shot": "", "why": "no_holder"})
        return n
    who = holder(dict(emp))
    for shot in list(ask.get("shots") or []):
        if n <= 0:
            break
        body = _ask(shot if isinstance(shot, dict) else {})
        sn = str((shot or {}).get("shot") or "") if isinstance(shot, dict) else ""
        if isinstance(body, str):
            skipped.append({"ref": w["ref"], "shot": sn, "why": body})
            continue
        try:
            got = await _place_one(tx, hub, w, who, body, sn)
        except ApiError as exc:  # (create_creative's own refusal of a shape)
            skipped.append({"ref": w["ref"], "shot": sn, "why": exc.code})
            continue
        if "creative" in got:
            placed.append({"ref": w["ref"], "shot": sn, "creative": got["creative"]})
            n -= 1
        elif "refused" in got:  # the seat itself said no (its cap, a lock): nothing more this pass
            skipped.append({"ref": w["ref"], "shot": sn, "why": got["refused"]})
            n = 0
        else:
            skipped.append({"ref": w["ref"], "shot": sn, "why": got["skipped"]})
    return n


async def place(
    hub: Any, asks: list[dict[str, Any]], now: datetime | None = None
) -> dict[str, Any]:
    """The host pass's asks [{ref, shots: [{shot, prompt, file_ids}]}] (each long's shots in its own order) placed
    as the session's own calls, at most the room, the nearer publish day first; every gate checked again here,
    in one transaction. Returns {why} or {placed: [{ref, shot, creative}], skipped: [{ref, shot, why}]}: the host
    pass records each placed call in the long's ledger at once (`pics.py sent NNN CR-xxxx`)."""
    now = now or datetime.now(UTC)
    placed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    by_ref = {str(a.get("ref")): a for a in asks if isinstance(a, dict)}
    async with hub.db.tx(await hub.companies.ids()) as tx:
        why, n = await why_not(tx, now)
        if why is not None:
            return {"why": why, "placed": [], "skipped": []}
        for w in await longs(tx):
            ask = by_ref.get(str(w["ref"]))
            if ask is not None and n > 0:
                n = await _feed(tx, hub, w, ask, n, placed, skipped)
    if placed:
        log.info("the picture feeder placed calls", extra={"placed": len(placed),
                                                            "works": sorted({p["ref"] for p in placed})})  # fmt: skip
    return {"placed": placed, "skipped": skipped}


# ⟨2026-12-05⟩ an owner's order for ONE long (Long 02's vertical cuts after it went out, its work closed): its asks
# placed now whatever the work's status and the queue's length (the seat's day share and its cap still hold)
WORK_SQL = """SELECT w.id, w.ref, w.company_id, w.assignee_id, w.run_meta -> 'flow' ->> 'day' AS day
  FROM work.work w WHERE w.ref = :r AND w.parent_id IS NULL AND w.run_meta -> 'flow' ->> 'key' = :k
   AND w.assignee_id IS NOT NULL"""
ORDER_MAX = 30


async def place_for(
    hub: Any, ref: str, shots: list[dict[str, Any]], now: datetime | None = None
) -> dict[str, Any]:
    """The owner's order: ONE long's asks placed now as its session's own calls (at most ORDER_MAX)."""
    now = now or datetime.now(UTC)
    placed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    async with hub.db.tx(await hub.companies.ids()) as tx:
        if await gate.automation_lock(tx) is not None:
            return {"why": "locked", "placed": [], "skipped": []}
        seat = await FP.seat_now(tx, now)
        if not seat.ready:
            return {"why": "seat_not_ready", "placed": [], "skipped": []}
        n = min(ORDER_MAX, seat.cap - RESERVE - seat.today)
        if n <= 0:
            return {"why": "seat_day_full", "placed": [], "skipped": []}
        w = await tx.first(WORK_SQL, r=ref, k=KEY)
        if w is None:
            return {"why": "no_long", "placed": [], "skipped": []}
        await _feed(tx, hub, dict(w), {"shots": shots}, n, placed, skipped)
    return {"placed": placed, "skipped": skipped}

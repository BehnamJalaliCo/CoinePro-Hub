"""⟨2026-12-04⟩ THE PULL-AHEAD: the ChatGPT picture seat never sits idle.

The owner (2026-12-04): the ChatGPT creative seat (pictures only, 700 a Tehran day) must never sit idle, not
even one second: it makes Make The Call's pictures (the daily long, its reel and Shorts) all the time. Measured
12-03/04: 267 calls a day, the seat idle ~70 % of the day, because a long's pictures come in one burst
(~D−2 noon → D−1) and nothing else asks for pictures between two bursts.

With the same clock (flows.clock, every minute), never a second scheduler: when the seat's queue is short
(LOW: ~15 minutes of work left) and no Make The Call long is still preparing (its story, script and voices:
it will soon ask its pictures itself), the NEXT day of a PULL flow whose order is not placed yet is placed now,
at most DAYS days before its own order time (`trigger_of`). Its publish time stays exactly its own (slot_of:
21:00 New York); only the making moves earlier, so its pictures feed the idle seat. Nothing else changes: the
same order, brief (plus one line: «pulled ahead»), kit and gates; the kit's pics.py keeps its caps; the
workshop takes turns by publish time, so a pulled day never delays a nearer one.

Never when: the owner's switch is off (`pull_ahead` in owner.settings.flows_off), ChatGPT cannot take a
picture now (signed out, limited, its recipe failing), the seat's Tehran day is within RESERVE of its cap (the
other pages' share), no Claude account has room, OPEN_MAX long days are open already. Publishing is never
touched (the night rule is the publish path's), building at night is fine.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from hq_api.db import Tx
from hq_api.domain import flows as FL

log = logging.getLogger("hq_api.flow_pull")

OFF_KEY = "pull_ahead"  # in owner.settings.flows_off: no day is pulled ahead
KEYS = (FL.MTC_LONG,)  # the flows whose days are pulled ahead (each feeds the ChatGPT picture seat)
PLAYER, SEAT = "gpt", "creative"
DAYS = 3  # a day is placed at most this many days before its own order time
LOW = 6  # the seat's calls waiting or running under this (~15 minutes of work): it is about to idle
# a long that asked fewer pictures than PREP_PICTURES is still preparing (story, script, voices), unless it is
# older than PREP_MAX (stuck: it never blocks the seat for good)
PREP_PICTURES = 10
PREP_MAX = timedelta(hours=6)
OPEN_MAX = 4  # open long days at once, pulled or not (two overlap every day; the Claude room)
RESERVE = 100  # the seat's Tehran day left for the other pages

QUEUE_SQL = """SELECT count(*) FROM substitutes.calls
    WHERE player = :p AND seat = :s AND state IN ('queued', 'running')"""
# the same count as substitutes.seat_call's day cap
TODAY_SQL = """SELECT count(*) FROM substitutes.calls
    WHERE player = :p AND seat = :s AND day = :d AND kind = 'call' AND task = 'image'
      AND state IN ('queued', 'running', 'done')"""
OPEN_SQL = """SELECT w.ref, w.created_at, w.run_meta -> 'flow' ->> 'day' AS day,
       (SELECT count(*) FROM substitutes.creatives c WHERE c.work_id = w.id AND c.player = :p) AS pictures
  FROM work.work w
 WHERE w.parent_id IS NULL AND w.run_meta -> 'flow' ->> 'key' = ANY(:keys) AND w.status = ANY(:open)"""


@dataclass(frozen=True)
class Seat:
    """What the pull-ahead reads of the seat and the longs, at one moment."""

    ready: bool  # ChatGPT can take a picture now
    waiting: int  # its calls queued or running
    today: int  # its calls of the Tehran day (the cap's count)
    cap: int  # the seat's per_day
    claude: bool  # a Claude account has room
    # (created_at, pictures asked) of each open long day
    open_longs: tuple[tuple[datetime, int], ...]


def held(seat: Seat, now: datetime) -> str | None:
    """Why no day is pulled ahead now (None: pull one)."""
    if not seat.ready:
        return "seat_not_ready"
    if seat.waiting >= LOW:
        return "seat_busy"
    if seat.today >= seat.cap - RESERVE:
        return "seat_day_full"
    if not seat.claude:
        return "no_claude_room"
    if len(seat.open_longs) >= OPEN_MAX:
        return "open_max"
    if any(n < PREP_PICTURES and now - at < PREP_MAX for at, n in seat.open_longs):
        return "a_long_preparing"
    return None


async def seat_now(tx: Tx, now: datetime) -> Seat:
    from hq_api.domain import substitutes as SU
    from hq_api.domain import work as W

    found = await SU.holder(tx, SEAT, PLAYER, "image")
    ready, cap = False, 0
    if found is not None:
        p, s = found
        ready = s["player"] == PLAYER and SU._skip_reason(p, s, now) is None
        cap = int(s["per_day"] or 0)
    waiting = int(await tx.scalar(QUEUE_SQL, p=PLAYER, s=SEAT) or 0)
    today = int(await tx.scalar(TODAY_SQL, p=PLAYER, s=SEAT, d=SU.owner_day(now)) or 0)
    rows = await tx.all(OPEN_SQL, p=PLAYER, keys=list(KEYS), open=list(W.OPEN))
    return Seat(
        ready=ready, waiting=waiting, today=today, cap=cap, claude=await FL.claude_room(tx),
        open_longs=tuple((r["created_at"], int(r["pictures"] or 0)) for r in rows),
    )  # fmt: skip


async def next_day(tx: Tx, flow: FL.Flow, now: datetime) -> date | None:
    """The flow's first day whose order time has not come yet, has no order, is one of its days and is at most
    DAYS days ahead of its own order time; None when there is none."""
    if flow.state == "off" or not flow.ref:
        return None
    today = now.astimezone(ZoneInfo(FL.TEHRAN)).date()
    co = await tx.scalar("SELECT id FROM core.companies WHERE code = :c", c=flow.company)
    for ahead in range(1, FL.build_offset(flow) + DAYS + 1):
        day = today + timedelta(days=ahead)
        trigger = FL.trigger_of(flow, day)
        if trigger <= now:  # (its own order time has come: the clock's day, not a pulled one)
            continue
        if trigger - now > timedelta(days=DAYS):
            break
        if FL.held_why(flow, day) is not None:
            continue
        if await tx.scalar(FL.DAY_SQL, k=flow.key, d=day.isoformat()):
            continue
        at, _ = await FL.slot_of(tx, flow, day, co)
        if await FL.day_made(tx, flow, day, at):
            continue
        return day
    return None


async def due(tx: Tx, now: datetime) -> tuple[FL.Flow, date] | str:
    """The (flow, day) to pull ahead now, or why none."""
    if OFF_KEY in await FL.off_keys(tx):
        return "off"
    why = held(await seat_now(tx, now), now)
    if why is not None:
        return why
    for key in KEYS:
        flow = await FL.flow_by_key(tx, key)
        if flow is None:
            continue
        day = await next_day(tx, flow, now)
        if day is not None:
            return flow, day
    return "no_day"


async def pull(hub: Any, now: datetime | None = None) -> list[str]:
    """ONE day pulled ahead when the seat is about to idle (the clock's pass): the order made, or none."""
    from fastapi import BackgroundTasks

    from hq_api.context import Ctx
    from hq_api.errors import ApiError

    now = now or datetime.now(UTC)
    async with hub.db.tx(await hub.companies.ids()) as tx:
        got = await due(tx, now)
    if isinstance(got, str):
        return []
    flow, day = got
    request = FL.clock_request(flow.key, day)
    later = BackgroundTasks()
    try:
        out = await FL.start(Ctx(hub=hub, who=FL.CLOCK_WHO, request=request), request, later, flow.key, day,
                             pulled=True)  # fmt: skip
    except ApiError as exc:  # (n8n's or the clock's call of the same day is being placed right now)
        log.warning("the pull-ahead left a day", extra={"flow": flow.key, "code": exc.code})
        return []
    await later()
    if not out.get("order"):
        return []
    log.info(
        "a day pulled ahead for the idle picture seat",
        extra={"flow": flow.key, "day": day.isoformat(), "order": out["order"]},
    )
    return [str(out["order"])]

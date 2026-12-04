"""⟨2026-12-04⟩ The pull-ahead (domain/flow_pull.py): the owner's ChatGPT picture seat never sits idle. When its
queue is short and no long is still preparing, the next long day not yet placed is placed early (at most DAYS days
before its own order time), its publish time its own; the off switch, the seat's day cap, the open longs and the
preparing long hold it. And the web lane takes the next job in the same pass (substitutes.web_lane)."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from hq_api.domain import flow_pull as FP
from hq_api.domain import flows as FL
from hq_api.domain import substitutes as S
from hq_api.hub import Hub

from .test_p21_secretary import no_model  # noqa: F401 - the fixture
from .test_p39_flows import a_flow, all_off, fk, seed, tomorrow

NOW = datetime(2026, 12, 4, 12, 0, tzinfo=UTC)
IDLE = FP.Seat(ready=True, waiting=0, today=100, cap=700, claude=True, open_longs=())


def test_the_seat_holds_a_pull_for_each_reason_in_turn() -> None:
    assert FP.held(IDLE, NOW) is None
    assert FP.held(replace(IDLE, ready=False), NOW) == "seat_not_ready"
    assert FP.held(replace(IDLE, waiting=FP.LOW), NOW) == "seat_busy"
    assert FP.held(replace(IDLE, waiting=FP.LOW - 1), NOW) is None  # (short: about to idle)
    # the other pages' share of the day is never taken
    assert FP.held(replace(IDLE, today=700 - FP.RESERVE), NOW) == "seat_day_full"
    assert FP.held(replace(IDLE, today=700 - FP.RESERVE - 1), NOW) is None
    assert FP.held(replace(IDLE, cap=0, today=0), NOW) == "seat_day_full"
    assert FP.held(replace(IDLE, claude=False), NOW) == "no_claude_room"
    many = tuple((NOW - timedelta(days=1), 300) for _ in range(FP.OPEN_MAX))
    assert FP.held(replace(IDLE, open_longs=many), NOW) == "open_max"
    # a long still writing its story will ask its pictures itself soon: no second one yet
    fresh = ((NOW - timedelta(minutes=30), FP.PREP_PICTURES - 1),)
    assert FP.held(replace(IDLE, open_longs=fresh), NOW) == "a_long_preparing"
    # ... unless it is in its pictures already, or stuck longer than PREP_MAX
    assert FP.held(replace(IDLE, open_longs=((NOW, FP.PREP_PICTURES),)), NOW) is None
    stuck = ((NOW - FP.PREP_MAX - timedelta(minutes=1), 0),)
    assert FP.held(replace(IDLE, open_longs=stuck), NOW) is None


def test_the_pulled_brief_keeps_its_hour_and_says_why() -> None:
    assert "ساعت انتشار همان است" in FL.PULLED_FA and "ChatGPT" in FL.PULLED_FA


async def test_the_web_lane_runs_the_next_job_in_the_same_pass(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ran = [1, 1, 1, 0]
    calls: list[int] = []

    async def jobs(hub: Any, egress: Any, now: Any = None) -> dict[str, Any]:
        calls.append(1)
        return {"ran": ran[len(calls) - 1], "wiped": 0, "expired": 0}

    monkeypatch.setattr(S, "web_jobs", jobs)
    t = iter([0.0, 10.0, 20.0, 30.0, 40.0])
    out = await S.web_lane(None, None, clock=lambda: next(t))
    assert out["ran"] == 3 and out["passes"] == 4  # (the fourth found nothing: the lane rests)
    # never past WEB_CONTINUE_S: the next minute's tick takes over
    calls.clear()
    ran[:] = [1, 1, 1, 1]
    t = iter([0.0, 100.0, S.WEB_CONTINUE_S + 1, 999.0])
    out = await S.web_lane(None, None, clock=lambda: next(t))
    assert out["ran"] == 2 and out["passes"] == 2


async def test_the_next_long_day_is_pulled_ahead_with_its_own_hour(
    hub: Hub,
    su: Any,
    new_company: Callable[..., Any],
    no_model: list[Any],  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    co = await new_company()
    key = fk()
    flow = a_flow(co["code"], key, kind="video", hours=("05:30",) * 4, trigger_at="06:00", same_day=False,
                  lead_days=1)  # fmt: skip
    await seed(su, monkeypatch, flow)
    monkeypatch.setattr(FP, "KEYS", (key,))
    seat = {"s": IDLE}
    real = FP.seat_now

    async def seat_now(tx: Any, now: datetime) -> FP.Seat:
        got = await real(tx, now)  # (the open longs are the DB's own)
        return replace(seat["s"], open_longs=got.open_longs)

    monkeypatch.setattr(FP, "seat_now", seat_now)
    d0 = tomorrow()
    now = FL.trigger_of(flow, d0) + timedelta(
        minutes=1
    )  # (d0 is the clock's own day: never pulled)

    async def days() -> list[str]:
        rows = await su.fetch(
            "SELECT run_meta -> 'flow' AS f FROM work.work WHERE parent_id IS NULL"
            " AND run_meta -> 'flow' ->> 'key' = $1 ORDER BY created_at", key)  # fmt: skip
        return [json.loads(r["f"])["day"] for r in rows]

    try:
        seat["s"] = replace(IDLE, waiting=FP.LOW)
        assert await FP.pull(hub, now) == []  # the seat is busy
        seat["s"] = IDLE
        orders = await FP.pull(hub, now)
        assert len(orders) == 1 and await days() == [(d0 + timedelta(days=1)).isoformat()]
        w = await su.fetchrow(
            "SELECT brief, run_meta -> 'flow' AS f FROM work.work WHERE run_meta -> 'flow' ->> 'order' = $1",
            orders[0])  # fmt: skip
        meta = json.loads(w["f"])
        assert meta.get("pulled") and FL.PULLED_FA.strip() in w["brief"]
        async with hub.db.tx(await hub.companies.ids()) as tx:
            at, _ = await FL.slot_of(tx, FL.FLOWS[key], d0 + timedelta(days=1), co["id"])
        assert meta["publish_at"] == at.isoformat()  # its own 05:30, never earlier
        # the long just placed is still preparing: no second one
        assert await FP.pull(hub, now) == []
        monkeypatch.setattr(FP, "PREP_PICTURES", 0)
        assert len(await FP.pull(hub, now)) == 1 and len(await FP.pull(hub, now)) == 1
        assert await days() == [(d0 + timedelta(days=n)).isoformat() for n in (1, 2, 3)]
        # at most DAYS days before its own order time: d0+4's is more than that away
        assert await FP.pull(hub, now) == []
        async with hub.db.tx(await hub.companies.ids()) as tx:
            assert await FP.next_day(tx, FL.FLOWS[key], now) is None
            assert await FP.due(tx, now) == "no_day"
        # the clock's own days still come by the clock, each once
        assert await FL.clock(hub, now) != []
        got = await days()
        assert d0.isoformat() in got and len(set(got)) == len(got)
        # the owner's switch
        later = now + timedelta(days=1)
        await su.execute(
            "UPDATE owner.settings SET flows_off = array_append(coalesce(flows_off, '{}'), $1) WHERE id = 1",
            FP.OFF_KEY)  # fmt: skip
        async with hub.db.tx(await hub.companies.ids()) as tx:
            assert await FP.due(tx, later) == "off"
        await su.execute(
            "UPDATE owner.settings SET flows_off = array_remove(flows_off, $1) WHERE id = 1",
            FP.OFF_KEY,
        )
        monkeypatch.setattr(FP, "OPEN_MAX", 4)
        async with hub.db.tx(await hub.companies.ids()) as tx:
            assert await FP.due(tx, later) == "open_max"
    finally:
        await su.execute(
            "UPDATE owner.settings SET flows_off = array_remove(flows_off, $1) WHERE id = 1",
            FP.OFF_KEY,
        )
        await all_off(su, key)

"""⟨2026-12-05⟩ The picture feeder (domain/pic_feeder.py): while a Make The Call long's session waits for its turn, the
hub places that long's next picture calls itself, exactly as the session's own substitute.call does (its holder, its
work, seat creative, kind image, placement banner, player gpt, the prompt and file_ids as given), at most the room
(the ChatGPT queue topped up to LOW, the seat's day RESERVE short of its cap), the nearer publish day first; never
while the owner's switch is off, while the long's session has a turn running, or for a shot the seat refuses (its
savepoint is rolled back: no failed creative is left). A finished call wakes the session as its own would, and two
finished calls keep ONE queued run of the long (no flood of the session's queue)."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest

from hq_api.domain import flow_pull as FP
from hq_api.domain import pic_feeder as PF
from hq_api.domain import substitutes as S
from hq_api.hub import Hub

from .test_p12a_advisor import _end_test_runs  # noqa: F401 - an autouse fixture here too
from .test_p12a_substitutes import FakeEgress, bench, per_day, png
from .test_p21_secretary import no_model  # noqa: F401 - the fixture
from .test_p39_flows import fk
from .test_w7_sessions import refuse_queued
from .test_w23_substitutes import _end_run, _session, _settle

NOW = datetime(2026, 12, 5, 6, 0, tzinfo=UTC)
READY = FP.Seat(ready=True, waiting=0, today=100, cap=700, claude=True, open_longs=())


def test_a_cuts_pictures_are_tall_and_the_films_are_wide() -> None:
    assert [PF.placement_of(n) for n in ("001", "v033", "cover_promo2")] == [
        "banner",
        "instagram_story",
        "instagram_story",
    ]
    assert [
        bool(PF.SHOT.match(n)) for n in ("001", "v033", "cover_reel", "cover_x", "v33", "x001")
    ] == [
        True,
        True,
        True,
        False,
        False,
        False,
    ]


def test_the_seat_gives_the_feeder_room_only_up_to_low_and_inside_the_days_share() -> None:
    assert PF.held(READY) is None and PF.room(READY) == PF.LOW
    assert (
        PF.held(replace(READY, ready=False)) == "seat_not_ready"
        and PF.room(replace(READY, ready=False)) == 0
    )
    assert PF.held(replace(READY, waiting=PF.LOW)) == "seat_busy"
    assert PF.room(replace(READY, waiting=PF.LOW - 2)) == 2  # (topped up to LOW, never more)
    assert PF.held(replace(READY, today=700 - PF.RESERVE)) == "seat_day_full"
    assert (
        PF.room(replace(READY, today=700 - PF.RESERVE - 1)) == 1
    )  # (the other pages' share is kept)
    # a Claude account's room is not the feeder's business (the pictures are ChatGPT's)
    assert PF.held(replace(READY, claude=False)) is None


def shot(n: str, text: str, ids: list[str] | None = None) -> dict[str, Any]:
    return {
        "shot": n,
        "prompt": f"Premium 2D cartoon illustration. SHOT: {text}",
        "file_ids": ids or [],
    }


async def test_the_feeder_places_a_waiting_longs_next_pictures_as_its_session_would(
    client: httpx.AsyncClient,
    hub: Hub,
    owner: dict[str, str],
    su: Any,
    no_model: list[Any],  # noqa: F811
    new_company: Callable[..., Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    company = await new_company()
    s = await _session(client, owner, su, company["code"])
    key = fk()
    monkeypatch.setattr(PF, "KEY", key)
    monkeypatch.setattr(PF, "RESERVE", 0)  # (the test's seat cap is small)
    await refuse_queued(su, s["root"])
    await su.execute(
        """UPDATE work.work SET status = 'in_progress',
               run_meta = coalesce(run_meta, '{}'::jsonb) || jsonb_build_object('flow', $2::jsonb)
           WHERE ref = $1""",
        s["root"], json.dumps({"key": key, "day": "2026-12-07"}),
    )  # fmt: skip
    tag = fk()

    async def placed(ref: str) -> Any:
        return await su.fetchrow(
            """SELECT r.work_id, r.requested_by_kind, r.requested_by_code, r.placement, r.player, r.kind, r.state,
                      r.prompt_md, c.caller_kind, c.caller_code, c.purpose_kind, c.purpose_ref, c.seat, c.task,
                      c.file_ids
                 FROM substitutes.creatives r JOIN substitutes.calls c ON c.id = r.call_id WHERE r.ref = $1""",
            ref,
        )  # fmt: skip

    try:
        async with bench(su, hub, web=("gpt",)):
            await per_day(su, "gpt", "creative", 20)
            foreign = "00000000-0000-4000-8000-000000000001"
            asks = [{"ref": s["root"], "shots": [
                shot("001", f"YOU at the door {tag}"), shot("bad", "x"), shot("002", "a foreign sheet", [foreign]),
                shot("003", f"MAYA laughs {tag}"),
            ]}, {"ref": "W-999999999", "shots": [shot("001", "not an open long")]}]  # fmt: skip
            out = await PF.place(hub, asks)
            assert [(p["ref"], p["shot"]) for p in out["placed"]] == [
                (s["root"], "001"),
                (s["root"], "003"),
            ]
            assert {(x["shot"], x["why"]) for x in out["skipped"]} == {
                ("bad", "bad_shot"),
                ("002", "file_ids"),
            }
            for p in out["placed"]:
                row = await placed(p["creative"])
                # the session's own call: its holder asks for its own root work, the same seat and shape
                assert row["work_id"] == s["root_id"] and row["state"] == "queued"
                assert (row["requested_by_kind"], row["requested_by_code"]) == (
                    "agent",
                    s["holder"],
                )
                assert (row["caller_kind"], row["caller_code"]) == ("agent", s["holder"])
                assert (row["purpose_kind"], row["purpose_ref"]) == ("creative", p["creative"])
                assert (row["seat"], row["task"], row["kind"], row["placement"], row["player"]) == (
                    "creative", "image", "image", "banner", "gpt")  # fmt: skip
                assert tag in row["prompt_md"]
                audit = await su.fetchval(
                    """SELECT count(*) FROM audit.entries WHERE actor_code = 'pic_feeder'
                         AND action = 'substitute.call' AND summary LIKE $1""",
                    f"%{p['creative']}%",
                )
                assert audit == 1
            # the queue is topped up to LOW, never more: two wait, so one more goes
            monkeypatch.setattr(PF, "LOW", 3)
            more = await PF.place(
                hub, [{"ref": s["root"], "shots": [shot("004", "a"), shot("005", "b")]}]
            )
            assert [p["shot"] for p in more["placed"]] == ["004"]
            assert await PF.place(hub, [{"ref": s["root"], "shots": [shot("005", "b")]}]) == {
                "why": "seat_busy", "placed": [], "skipped": []}  # fmt: skip
            assert await PF.due(hub) == {"why": "seat_busy"}
            # the session wakes when a picture comes back, as for its own call; two ends keep ONE queued run
            for _ in range(2):
                await su.execute(
                    "UPDATE substitutes.players SET web_last_job_at = NULL WHERE player = 'gpt'"
                )
                await S.web_jobs(hub, FakeEgress({"ok": True, "file": {"name": "c.png", "mime": "image/png",
                                                                       "b64": png(1672, 941)}}))  # fmt: skip
            woke = await su.fetch(
                """SELECT reason, state FROM agents.runs WHERE work_id = $1 AND reason LIKE 'creative_done:%'""",
                s["root_id"],
            )
            assert len(woke) == 1 and woke[0]["state"] == "queued"
            await refuse_queued(su, s["root"])
            await _settle(su)
            monkeypatch.setattr(PF, "LOW", FP.LOW)
            assert await PF.due(hub) == {
                "room": FP.LOW,
                "longs": [{"ref": s["root"], "day": "2026-12-07"}],
            }
            # ⟨2026-12-05⟩ a vertical cut's portrait redraw and a cut's cover: 9:16 (instagram_story), never a banner
            tall = await PF.place(
                hub,
                [
                    {
                        "ref": s["root"],
                        "shots": [shot("v034", "a"), shot("cover_reel", "b"), shot("cover_x", "c")],
                    }
                ],
            )
            assert [p["shot"] for p in tall["placed"]] == ["v034", "cover_reel"]
            assert tall["skipped"] == [{"ref": s["root"], "shot": "cover_x", "why": "bad_shot"}]
            for p in tall["placed"]:
                row = await placed(p["creative"])
                assert (row["placement"], row["work_id"]) == ("instagram_story", s["root_id"])
            await _settle(su)
            await _settle(su)
            # the owner's switch
            await su.execute(
                "UPDATE owner.settings SET flows_off = array_append(coalesce(flows_off, '{}'), $1) WHERE id = 1",
                PF.OFF_KEY,
            )
            try:
                assert (await PF.place(hub, [{"ref": s["root"], "shots": [shot("006", "c")]}]))[
                    "why"
                ] == "off"
            finally:
                await su.execute(
                    "UPDATE owner.settings SET flows_off = array_remove(flows_off, $1) WHERE id = 1",
                    PF.OFF_KEY,
                )
            # a turn of the long's session is running: it asks its own pictures now
            server = await su.fetchval(
                """INSERT INTO infra.servers (company_id, origin, name, state)
                   VALUES ($1, 'attached', $2, 'online') RETURNING id""",
                s["company_id"], f"pf-{tag}",
            )  # fmt: skip
            job = await su.fetchval(
                """INSERT INTO infra.server_jobs (company_id, server_id, kind, actor_kind, actor_code, args,
                       args_sha256, state, work_ref)
                   VALUES ($1, $2, 'claude', 'agent', $3, '{}', repeat('a', 64), 'running', $4) RETURNING id""",
                s["company_id"], server, s["holder"], s["root"],
            )  # fmt: skip
            try:
                got = await PF.place(hub, [{"ref": s["root"], "shots": [shot("006", "c")]}])
                assert got == {"placed": [], "skipped": []}
                assert await PF.due(hub) == {"why": "no_long"}
            finally:
                await su.execute(
                    "UPDATE infra.server_jobs SET state = 'done', finished_at = now() WHERE id = $1",
                    job,
                )
            # the seat itself refuses (its day cap): nothing of the call is left, and nothing more this pass
            await per_day(su, "gpt", "creative", 0)
            real = FP.seat_now

            async def ready(tx: Any, now: datetime) -> FP.Seat:
                return replace(await real(tx, now), ready=True, waiting=0, today=0, cap=10_000)

            monkeypatch.setattr(FP, "seat_now", ready)
            refused = f"refused {tag}"
            got = await PF.place(
                hub, [{"ref": s["root"], "shots": [shot("007", refused), shot("008", "d")]}]
            )
            assert got == {
                "placed": [],
                "skipped": [{"ref": s["root"], "shot": "007", "why": "per_day"}],
            }
            left = await su.fetchval(
                "SELECT count(*) FROM substitutes.creatives WHERE prompt_md LIKE $1", f"%{refused}%"
            )
            assert left == 0
            # the owner's order for ONE long, its work closed (Long 02's vertical cuts): placed all the same
            await per_day(su, "gpt", "creative", 10)
            await su.execute("UPDATE work.work SET status = 'cancelled' WHERE ref = $1", s["root"])
            gone = await PF.place(hub, [{"ref": s["root"], "shots": [shot("v035", "x")]}])
            assert gone["placed"] == []
            ordered = await PF.place_for(hub, s["root"], [shot("v035", "x"), shot("v036", "y")])
            assert [p["shot"] for p in ordered["placed"]] == ["v035", "v036"]
            assert (await PF.place_for(hub, "W-999999999", [shot("v035", "x")]))["why"] == "no_long"
    finally:
        await _settle(su)
        await refuse_queued(su, s["root"])
        await _end_run(su, s)

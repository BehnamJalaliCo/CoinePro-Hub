"""⟨2026-12-05⟩ ChatGPT's OWN daily image limit (12-04 ~23:00Z): its answer said so, the recipe timed out
(`recipe_failed: 7:wait`), the hub held ChatGPT a generic 6 h and the calls queued before the hold failed
one by one until the real reset (14:08Z 12-05). Egress now answers `quota` with the reset time the page
said: the hub holds the player `limited` until then (a little after; 6 h when it said none), the call goes
back to its queue (not failed, its attempt kept), and no queued call of the player is sent before the hold
ends, nor ended `not_claimed` by the reaper while it waits."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx

from hq_api.domain import advisor as A
from hq_api.domain import substitutes as S
from hq_api.hub import Hub

from .conftest import idem
from .test_p12a_advisor import _end_test_runs  # noqa: F401 - an autouse fixture here too
from .test_p12a_substitutes import FakeEgress, bench, per_day, png

NOW = datetime(2026, 12, 5, 13, 21, tzinfo=UTC)


def test_the_hold_ends_a_little_after_the_reset_the_page_said() -> None:
    said = (NOW + timedelta(minutes=46)).isoformat()
    assert S.quota_until(said, NOW) == NOW + timedelta(minutes=46) + S.QUOTA_GRACE
    # in another zone: the same instant
    assert (
        S.quota_until("2026-12-05T17:37:00+03:30", NOW)
        == datetime(2026, 12, 5, 14, 7, tzinfo=UTC) + S.QUOTA_GRACE
    )
    # a reset a minute away still holds QUOTA_MIN
    assert S.quota_until((NOW + timedelta(minutes=1)).isoformat(), NOW) == NOW + S.QUOTA_MIN
    # no time, an unreadable one, one without a zone, one past or too far: QUOTA_HOLD
    for bad in (None, "", "tomorrow", "2026-12-05T14:07:00", (NOW - timedelta(hours=1)).isoformat(),
                (NOW + timedelta(days=3)).isoformat(), 42):  # fmt: skip
        assert S.quota_until(bad, NOW) == NOW + S.QUOTA_HOLD, bad
    assert timedelta(hours=6) == S.QUOTA_HOLD


async def _creative(
    client: httpx.AsyncClient, owner: dict[str, str], co: str, brief: str
) -> dict[str, Any]:
    r = await client.post(
        "/api/v1/creatives", headers={**owner, **idem()},
        json={"company": co, "kind": "image", "brief_md": brief, "placement": "telegram_post"},
    )  # fmt: skip
    assert r.status_code == 201 and r.json()["state"] == "queued", r.text
    return dict(r.json())


async def _gpt(su: Any) -> Any:
    return await su.fetchrow(
        "SELECT web_error_until, web_last_failure FROM substitutes.players WHERE player = 'gpt'"
    )


async def _calls(su: Any, refs: list[str]) -> list[Any]:
    return list(
        await su.fetch(
            """SELECT purpose_ref, state, state_reason, attempt, queued_at, finished_at
               FROM substitutes.calls WHERE purpose_ref = ANY($1::text[]) ORDER BY created_at""",
            refs,
        )
    )


async def test_a_usage_limit_holds_chatgpt_until_its_reset_and_its_calls_wait_in_the_queue(
    client: httpx.AsyncClient,
    hub: Hub,
    owner: dict[str, str],
    su: Any,
    new_company: Callable[..., Any],
) -> None:
    co = (await new_company())["code"]
    ok = {"ok": True, "file": {"name": "image.png", "mime": "image/png", "b64": png()},
          "recipe_version": "2026-12-05.1"}  # fmt: skip
    async with bench(su, hub, web=("gpt",)):
        await per_day(su, "gpt", "creative", 5)
        first = await _creative(client, owner, co, "صحنه‌ی اول")
        second = await _creative(client, owner, co, "صحنه‌ی دوم")
        refs = [first["ref"], second["ref"]]
        before = datetime.now(UTC)
        reset = before + timedelta(minutes=46)
        limit = FakeEgress(
            {"ok": False, "error": "quota", "step": "7:wait", "recipe_version": "2026-12-05.1",
             "detail": "the site's usage limit: The image generation limit blocked the request. "
                       "The limit resets in about 46 minutes.",
             "retry_at": reset.isoformat()}
        )  # fmt: skip
        out = await S.web_jobs(hub, limit)
        assert out["ran"] == 1 and len(limit.calls) == 1
        p = await _gpt(su)
        assert p["web_last_failure"] == "limited"
        assert reset + S.QUOTA_GRACE - timedelta(seconds=5) <= p["web_error_until"]
        assert p["web_error_until"] <= datetime.now(UTC) + timedelta(minutes=46) + S.QUOTA_GRACE
        until = p["web_error_until"]
        # the call is not failed: back in its queue, its attempt kept, its clock from the hold's end
        asked, waiting = await _calls(su, refs)
        assert (asked["state"], asked["attempt"], asked["finished_at"]) == ("queued", 1, None)
        assert asked["state_reason"].startswith("quota: the site's usage limit, waits until")
        assert asked["queued_at"] == until and waiting["queued_at"] == until
        got = (await client.get(f"/api/v1/creatives/{first['ref']}", headers=owner)).json()
        assert got["state"] == "queued", got
        # while the hold lasts no call is sent against the limit
        await su.execute(
            "UPDATE substitutes.players SET web_last_job_at = NULL WHERE player = 'gpt'"
        )
        idle = FakeEgress()
        assert (await S.web_jobs(hub, idle))["ran"] == 0 and idle.calls == []
        # ... a new call is refused as `limited` (the player is held), never queued to fail
        holding = await hub.companies.holding()
        async with hub.db.tx(await hub.companies.ids()) as tx:
            new = await S.seat_call(tx, hub, A.SERVICE, seat="creative", input_md="x",
                                    company_id=holding.id, task="image")  # fmt: skip
        assert (new["state"], new["state_reason"]) == ("skipped", "limited")
        # ... and the reaper does not end the waiting calls `not_claimed` (their clock starts at the end)
        async with hub.db.tx(await hub.companies.ids()) as tx:
            await S.expire_stale(tx, hub, until - timedelta(minutes=1))
        assert [c["state"] for c in await _calls(su, refs)] == ["queued", "queued"]
        # the hold ends: the oldest call runs first and is made
        await su.execute(
            """UPDATE substitutes.players SET web_error_until = now() - interval '1 second',
                   web_last_job_at = NULL WHERE player = 'gpt'"""
        )
        made = FakeEgress(ok)
        assert (await S.web_jobs(hub, made))["ran"] == 1
        assert made.calls[0]["task"] == "image" and "reload" not in made.calls[0]
        asked, waiting = await _calls(su, refs)
        assert asked["state"] == "done" and waiting["state"] == "queued"
        got = (await client.get(f"/api/v1/creatives/{first['ref']}", headers=owner)).json()
        assert got["state"] == "review", got
        # a limit that names no time holds the player QUOTA_HOLD
        await su.execute(
            "UPDATE substitutes.players SET web_last_job_at = NULL WHERE player = 'gpt'"
        )
        t0 = datetime.now(UTC)
        await S.web_jobs(hub, FakeEgress({"ok": False, "error": "quota", "step": "7:wait",
                                          "detail": "You've hit your limit.", "retry_at": None}))  # fmt: skip
        p = await _gpt(su)
        assert p["web_last_failure"] == "limited"
        assert t0 + S.QUOTA_HOLD - timedelta(seconds=5) <= p["web_error_until"]
        assert p["web_error_until"] <= datetime.now(UTC) + S.QUOTA_HOLD
        [_, waiting] = await _calls(su, refs)
        assert (waiting["state"], waiting["attempt"]) == ("queued", 1)

"""⟨2026-12-09⟩ THE SAME-FAMILY GATE (domain/families.py; the growth scout's 12-09 11:30Z brief #2).

No family twice on one page within 48 h; the same coin or concept never on both dot.coin.me and
zarib100x within 72 h; every reel order lists the page's (and its sister's) recent reels with their
families; the last gate holds a clash and wakes its session, then lets it go (volume never drops).
"""

from __future__ import annotations

import dataclasses
import json
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import httpx
import pytest

from hq_api.domain import families as FM
from hq_api.domain import flows as FL
from hq_api.hub import Hub

from .conftest import idem
from .test_p21_secretary import no_model  # noqa: F401 - the fixture
from .test_w26_flows import a_flow

PUB = """INSERT INTO media.publications (company_id, account, kind, state, title_fa, topic_fa,
             published_at, scheduled_at, chain, source)
         VALUES ($1, $2, 'reel', $3, $4, $4, $5, $5, ARRAY[gen_random_uuid()], $6)"""


def test_a_topic_files_family_and_about_lines_are_read_as_slugs() -> None:
    lines = ["کلاهبرداری: انرون", "سبک: سرد", "Family: Fraud Story", "about: Enron، Tether; BTC"]
    assert FM.of_topic(lines) == ("fraud-story", ["enron", "usdt", "btc"])
    assert FM.of_topic(["family: x"]) == ("", [])  # line 1 is always the topic
    assert FM.of_topic(["t", "خانواده: pdf"]) == ("docs-chore", [])
    assert FM.gated("bitmart", {}) and not FM.gated("theprochart", {})
    assert not FM.gated("bitmart", {"kind": "video"}) and not FM.gated("", {})


async def test_a_family_twice_in_48h_and_a_sisters_coin_in_72h_clash(
    hub: Hub, new_company: Callable[..., Any], su: Any
) -> None:
    pc = await new_company()
    page, sister = "dot.coin.me", "zarib100x"
    at = datetime.now(UTC) + timedelta(days=30 + uuid.uuid4().int % 300)  # (clear of real rows)
    for account, state, topic, ago_h, src in (
        (page, "published", "استیبل‌کوین چیست", 30, {"work": "W-1", "family": "stablecoins"}),
        (page, "published", "صرافی یا کیف پول", 60, {"work": "W-2", "family": "exchange-custody"}),
        (page, "cancelled", "کیف پول سرد", 5, {"work": "W-3", "family": "wallet-keys"}),
        (page, "published", "کمپین ویکس", 10, {"work": "W-4", "family": "exchange-campaign"}),
        (sister, "scheduled", "معرفی آوه", -50, {"work": "W-5", "family": "defi",
                                                 "about": ["aave"]}),
        (sister, "published", "سولانا", 80, {"work": "W-6", "family": "layer1-layer2",
                                             "about": ["sol"]}),
    ):  # fmt: skip
        await su.execute(PUB, pc["id"], account, state, topic, at - timedelta(hours=ago_h),
                         json.dumps(src))  # fmt: skip
    async with hub.db.tx(await hub.companies.ids()) as tx:
        got = await FM.clash(tx, page, "W-9", at, "stablecoins", ["usdt"])
        assert got is not None and got["why"] == "family" and got["work"] == "W-1"
        # 60 h ago, cancelled: no clash
        assert await FM.clash(tx, page, "W-9", at, "exchange-custody", []) is None
        assert await FM.clash(tx, page, "W-9", at, "wallet-keys", []) is None
        # ⟨2026-12-09⟩ a campaign 10 h after the pair's other campaign: the one-offer rule holds it
        got = await FM.clash(tx, page, "W-9", at, "exchange-campaign", [])
        assert got is not None and got["why"] == "offer" and got["work"] == "W-4"
        # the sister's coin 50 h AFTER this reel: clash; 80 h before: none
        got = await FM.clash(tx, page, "W-9", at, "coin-token-basics", ["aave"])
        assert got is not None and got["why"] == "sister" and got["what"] == "aave"
        assert await FM.clash(tx, page, "W-9", at, "coin-token-basics", ["sol"]) is None
        # ⟨2026-12-09⟩ a viral sequel keeps part 1's family: never held for it
        assert await FM.clash(tx, page, "W-9", at, "stablecoins", [], "پارت ۲: سه کیف دیگر") is None
        # its own earlier send is no clash
        assert await FM.clash(tx, page, "W-1", at, "stablecoins", []) is None
        text = await FM.brief(tx, page, at)
        assert "family: <یکی از این‌ها>" in text and "docs-chore" in text
        assert "«استیبل‌کوین چیست» (stablecoins" in text and "صرافی یا کیف پول" not in text
        assert "@zarib100x" in text and "«معرفی آوه» (defi، aave)" in text and "سولانا" not in text
        assert await FM.brief(tx, "theprochart", at) == ""


async def test_the_last_gate_holds_a_family_clash_then_lets_it_go(
    client: httpx.AsyncClient,
    hub: Hub,
    owner: dict[str, str],
    new_company: Callable[..., Any],
    su: Any,
    no_model: list[Any],  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from hq_api.domain import session_publish as SPB

    pc = await new_company()
    fk = f"t{uuid.uuid4().hex[:8]}"
    page = f"fm.{fk}"
    monkeypatch.setattr(
        FL, "FLOWS", {fk: dataclasses.replace(a_flow(pc["code"], fk), account=page)}
    )
    day = datetime.now(ZoneInfo(FL.TEHRAN)).date() + timedelta(days=4)
    r = await client.post(
        f"/api/v1/flows/{fk}/run", headers={**owner, **idem()}, json={"day": day.isoformat()}
    )
    assert r.status_code == 201, r.text
    order, work_ref = r.json()["order"], r.json()["work"]
    at = datetime.fromisoformat(r.json()["publish_at"])
    wid = await su.fetchval("SELECT id FROM work.work WHERE ref = $1", work_ref)
    text = await su.fetchval("SELECT text FROM owner.orders WHERE ref = $1", order)
    assert "قاعده‌ی خانواده" in text and "family: <یکی از این‌ها>" in text
    await su.execute(PUB, pc["id"], page, "published", "انرون", at - timedelta(hours=20),
                     json.dumps({"work": "W-1", "family": "fraud-story"}))  # fmt: skip
    said = {"topic": "پانزی\nfamily: fraud-story\nabout: ponzi"}
    sent: list[Any] = []

    async def package(tx: Any, w: Any, need_cover: bool = True) -> dict[str, Any]:
        return {"d": {"ref": "O-1"}, "reel": {"id": "f1"}, "story": None, "cover": {"id": "c"},
                "caption_d": None, "comment_d": None, "topic_d": {"ref": "O-1"}}  # fmt: skip

    async def route(tx: Any, co: Any) -> dict[str, Any]:
        return {"ready": True, "accounts": [page]}

    async def text_of(tx: Any, hub: Any, d: Any, names: Any) -> str:
        return said["topic"]

    async def send(*a: Any, **k: Any) -> dict[str, Any]:
        sent.append(k["publication"])
        return {"id": uuid.uuid4()}

    async def nothing(*a: Any, **k: Any) -> None:
        return None

    monkeypatch.setattr(FL, "package", package)
    monkeypatch.setattr(SPB, "_route", route)
    monkeypatch.setattr(SPB, "_text_of", text_of)
    monkeypatch.setattr(SPB, "_send", send)
    monkeypatch.setattr(SPB, "lock_publication", nothing)
    monkeypatch.setattr(SPB, "last_of", nothing)

    async def woken() -> int:
        n = await su.fetchval(
            "SELECT count(*) FROM agents.runs WHERE work_id = $1 AND reason LIKE 'family:%'", wid
        )
        await su.execute(
            "UPDATE agents.runs SET state = 'failed', finished_at = now() WHERE work_id = $1"
            " AND state IN ('queued', 'claimed', 'running')",
            wid,
        )
        return int(n)

    await woken()
    assert await FL.after_delivered(hub, wid) == "family"
    assert sent == [] and await woken() == 1
    steps = await su.fetchval("SELECT steps::text FROM owner.order_reports WHERE ref = $1", order)
    assert "fraud-story" in steps and "انرون" in steps
    # the same package again (the keeper's pass): still held, no second wake
    assert await FL.after_delivered(hub, wid) == "family"
    assert await woken() == 1
    # a new topic of the same family: woken again; then a third one goes out (volume never drops)
    said["topic"] = "مدوف\nfamily: fraud-story"
    assert await FL.after_delivered(hub, wid) == "family"
    assert await woken() == 2
    said["topic"] = "لاستیگ\nfamily: fraud-story"
    assert await FL.after_delivered(hub, wid) == "scheduled"
    assert sent and sent[0]["family"] == "fraud-story"


async def test_a_free_family_an_untagged_reel_and_a_breaking_one_are_never_held(
    hub: Hub, new_company: Callable[..., Any], su: Any
) -> None:
    pc = await new_company()
    page = f"fm2.{uuid.uuid4().hex[:8]}"
    at = datetime.now(UTC) + timedelta(days=2)
    await su.execute(PUB, pc["id"], page, "published", "پانزی", at - timedelta(hours=3),
                     json.dumps({"work": "W-1", "family": "fraud-story"}))  # fmt: skip
    w = {"id": uuid.uuid4(), "ref": "W-x", "company_id": pc["id"]}
    meta: dict[str, Any] = {"account": page, "publish_at": at.isoformat()}
    async with hub.db.tx(await hub.companies.ids()) as tx:
        assert await FL._family_gate(tx, w, dict(meta), ["t"], at) is None  # untagged
        assert await FL._family_gate(tx, w, dict(meta, family="money-fact"), ["t"], at) is None
        held = dict(meta, family="fraud-story", family_hold={"topic": "t", "why": "family"})
        assert await FL._family_gate(tx, w, dict(held), ["t"], at) == "family"  # (no new wake)
        # near its hour, or a breaking-news day: never held
        near = at - timedelta(minutes=5)
        assert await FL._family_gate(tx, w, dict(held), ["t"], at, near) is None
        assert await FL._family_gate(tx, w, dict(held, event=True), ["t"], at) is None


def test_concept_hints_read_an_untagged_pages_topic() -> None:
    assert FM.concepts("ریاضی جبران ضرر") == {"drawdown"}
    assert FM.concepts("FXbyFX فرمول: جبران افت سرمایه (Drawdown)") == {"drawdown"}
    assert FM.concepts("باندهای بولینگر") == {"bollinger"} and FM.concepts(
        "", "bollinger-bands"
    ) == {"bollinger"}
    assert FM.concepts("سقف‌ها و کف‌های بالاتر") == {"higher-highs"}
    assert FM.concepts("pipeline and atrium") == set()  # (a Latin hint is a whole word)
    assert FM.is_offer("", "دات‌کوین کمپین: ال‌بنک ۱۸ آذر · هدیه‌ال‌بنک") and FM.is_offer(
        "", "کمپین: اوربیت"
    )
    assert FM.is_offer("exchange-campaign") and not FM.is_offer("", "کمپینی که شکست خورد")


async def test_fxbyfx_reads_theprochart_one_way_and_the_pair_keeps_one_offer_a_week(
    hub: Hub, new_company: Callable[..., Any], su: Any
) -> None:
    pc = await new_company()
    at = datetime.now(UTC) + timedelta(days=400 + uuid.uuid4().int % 300)  # (clear of real rows)
    for account, topic, ago_h, src in (
        ("theprochart", "ریاضی جبران ضرر", -7, {"work": "W-1"}),
        ("theprochart", "باندهای بولینگر", 80, {"work": "W-2"}),
        ("zarib100x", "کمپین: اوربیت ۱۷ آذر", 32, {"work": "W-3"}),
        ("dot.coin.me", "دات‌کوین کمپین: ویکس ۱۶ آذر", 200, {"work": "W-4"}),
    ):
        await su.execute(PUB, pc["id"], account, "published", topic, at - timedelta(hours=ago_h),
                         json.dumps(src))  # fmt: skip
    async with hub.db.tx(await hub.companies.ids()) as tx:
        # fxbyfx: theprochart's drawdown reel 7 h AFTER it is a clash, even untagged on both sides
        got = await FM.clash(
            tx, "fxbyfx", "W-9", at, "", [], "FXbyFX فرمول: جبران افت سرمایه (Drawdown)"
        )
        assert got is not None and got["why"] == "read" and got["what"] == "drawdown"
        got = await FM.clash(tx, "fxbyfx", "W-9", at, "drawdown-maths", [], "فرمول: پیپ")
        assert got is not None and got["why"] == "read"
        # 80 h before: out of the 72 h; another concept: none
        assert (
            await FM.clash(tx, "fxbyfx", "W-9", at, "indicators", ["bollinger"], "بولینگر") is None
        )
        assert await FM.clash(tx, "fxbyfx", "W-9", at, "trading-costs", ["spread"], "اسپرد") is None
        # theprochart never reads back and stays outside the rule
        assert await FM.brief(tx, "theprochart", at) == ""
        text = await FM.brief(tx, "fxbyfx", at)
        assert "@theprochart" in text and "«ریاضی جبران ضرر»" in text and "بولینگر" not in text
        # the pair: dot.coin.me's campaign 32 h after zarib's is held; 200 h after dot.coin.me's own: free
        got = await FM.clash(tx, "dot.coin.me", "W-9", at, "", [], "دات‌کوین کمپین: ال‌بنک ۱۸ آذر")
        assert got is not None and got["why"] == "offer" and got["account"] == "zarib100x"
        assert "@zarib100x" in FM.hold_text("دات‌کوین کمپین: ال‌بنک", got)
        later = at + timedelta(hours=7 * 24 - 31)
        assert await FM.clash(tx, "dot.coin.me", "W-9", later, "exchange-campaign", []) is None
        # a non-campaign reel is not held by it
        assert await FM.clash(tx, "dot.coin.me", "W-9", at, "wallet-keys", ["seed-phrase"]) is None
        text = await FM.brief(tx, "dot.coin.me", at)
        assert "قاعده‌ی یک پیشنهاد" in text and "کمپین: اوربیت" in text and "ویکس ۱۶ آذر" in text

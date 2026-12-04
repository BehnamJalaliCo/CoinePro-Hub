"""⟨2026-12-02⟩ Make The Call's long stories (flow makethecall_long, owner: 4 a week at 21:00 New York): the order
is placed `lead_days` earlier than a next-day flow's, so the long's pictures spread over two Tehran days of the
shared ChatGPT seat; its brief is its kit's, never the daily Short's."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from hq_api.domain import flow_defs as FD
from hq_api.domain import flows as FL

from .test_p39_flows import a_flow

T = ZoneInfo("Asia/Tehran")
MTC = dict(account="makethecalls", kind="video", channel="youtube", hours=("05:30",),
           kit="/home/studio/kits/makethecall-long", trigger_at="06:00", same_day=False)  # fmt: skip


def test_lead_days_place_the_order_that_many_days_earlier() -> None:
    day = date(2026, 12, 6)  # a Sunday in Tehran: 05:30 = Saturday 21:00 New York
    nxt = a_flow("IG", "makethecall_ep", **{**MTC, "trigger_at": "17:30"})
    long_ = a_flow("IG", FL.MTC_LONG, **MTC, lead_days=1)
    assert FL.build_offset(nxt) == 1 and FL.build_offset(long_) == 2
    assert FL.trigger_of(nxt, day) == datetime(2026, 12, 5, 17, 30, tzinfo=T).astimezone(UTC)
    assert FL.trigger_of(long_, day) == datetime(2026, 12, 4, 6, 0, tzinfo=T).astimezone(UTC)
    # 47.5 hours before its 05:30: two Tehran days of pictures
    assert datetime(2026, 12, 6, 5, 30, tzinfo=T) - FL.trigger_of(long_, day) == timedelta(
        hours=47, minutes=30
    )
    same = a_flow("XX", "same_day_flow", lead_days=0)
    assert (
        FL.build_offset(same) == 0
        and FL.build_offset(a_flow("XX", "k", lead_days=99)) == FL.LEAD_DAYS_MAX
    )  # (same-day + the cap)


def test_the_schedule_keeps_lead_days_and_a_row_reads_it_back() -> None:
    long_ = a_flow("IG", FL.MTC_LONG, **MTC, lead_days=1, days=(1, 2, 4, 6))
    sch = FD.schedule_of(long_)
    assert sch["lead_days"] == 1 and sch["days"] == [1, 2, 4, 6] and sch["hours"] == ["05:30"]
    assert "lead_days" not in FD.schedule_of(a_flow("XX", "plain"))
    row = {
        "key": FL.MTC_LONG,
        "company": "IG",
        "account": "makethecalls",
        "title_fa": "t",
        "kit": MTC["kit"],
        "schedule": {**sch, "start": "2026-12-06"},
        "story": False,
        "budget_tokens": 10_000_000,
        "n8n": "",
        "usd_cap": 150,
        "cycle": [],
        "model": "claude-opus-5-5",
        "model_from": None,
        "pair": "",
        "story_word": "",
        "recipe": "",
        "effort": "high",
        "note_fa": "",
        "ref": "AF-9999",
        "state": "on",
        "paused_until": None,
        "skips": [],
        "channel": "youtube",
        "version": 1,
        "kind": "video",
    }
    assert FL.from_row(row).lead_days == 1 and FL.build_offset(FL.from_row(row)) == 2


def test_the_long_stories_brief_is_its_kits_never_the_shorts() -> None:
    long_ = a_flow("IG", FL.MTC_LONG, **MTC, lead_days=1, title_fa="داستان بلند میک د کال")
    at = datetime(2026, 12, 6, 5, 30, tzinfo=T).astimezone(UTC)
    text = FL.brief_of(
        long_, date(2026, 12, 6), at, done=["The Wrong Number · Part 1 — the phone rings"]
    )
    assert "/home/studio/kits/makethecall-long/README.md" in text and "بند تحویل کیت" in text
    # ⟨2026-12-04⟩ daily, ~8 min: the length is the kit's one parameter, never a number in the brief
    assert "format.json" in text and "fmt.py" in text and "۱۰ تا ۱۳ دقیقه" not in text
    assert "pics.py" in text and "۲ دقیقه" in text and "(gpt)" in text and "CREW" in text
    assert "tools/build.py" in text and "نه با هیدروژن" in text and "cuts/" in text
    assert "۰۳:۳۰" in text and FL.NEVER_SILENT_FA in text
    assert "The Wrong Number" in text  # (the channel's topics: never twice)
    assert "شورت" not in text.split("\n")[0]
    short = a_flow(
        "IG", "makethecall_ep", **{**MTC, "kit": "/home/studio/kits/makethecall-episodes"}
    )
    s_text = FL.brief_of(short, date(2026, 12, 6), at)
    assert "بند ۹ کیت" in s_text and "makethecall-long" not in s_text

"""⟨2026-12-05⟩ A site's own usage limit read from what its page says (hq_egress.quota): ChatGPT's
answers of 12-04/12-05 when its daily image limit was reached (each wording from a failure screenshot),
its interface notices, and the texts that must never count as one."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from hq_egress import quota as Q

NOW = datetime(2026, 12, 5, 6, 35, tzinfo=UTC)
RESET = datetime(2026, 12, 5, 14, 7, tzinfo=UTC)

# (what ChatGPT said, when it said the limit ends; None: it named no time)
SEEN = [
    ("The image generator reached its usage limit. No illustration was created. The limit resets on "
     "December 5 at 14:07 UTC.", RESET),
    ("I could not create the illustration because the image generation limit was reached. It resets on "
     "December 5 at about 14:08 UTC.", RESET + timedelta(minutes=1)),
    ("I could not create the courtroom illustration because image generation reached its daily usage "
     "limit. The limit resets at approximately 14:08 UTC on December 5.", RESET + timedelta(minutes=1)),
    ("The image generation limit blocked the request. No image was created. The limit resets at 14:07 UTC "
     "on December 5.", RESET),
    ("I could not create the illustration because the image generation limit was reached. The limit is "
     "due to reset at 14:07 UTC.", RESET),
    ("The image generator reached its usage limit before it could create the illustration. The limit "
     "resets at 14:08 UTC on December 5.", RESET + timedelta(minutes=1)),
    # 12-06 (the new GPT-6.2 page): «will be available again at»
    ("I could not create the pawnshop illustration. Image generation reached its usage limit and will be "
     "available again at about 14:31 UTC on December 5.", RESET + timedelta(minutes=24)),
    # 12-06 13:02Z failure screenshot (the reset a day on: December 6)
    ("The image generation limit blocked the request. It resets at 14:08 UTC on December 6. "
     "No image was created.", RESET + timedelta(days=1, minutes=1)),
    ("The image generation limit blocked the jury-room illustration. The limit resets in about 46 "
     "minutes.", NOW + timedelta(minutes=46)),
    ("I could not create the illustration because the image generation limit was reached. The service "
     "reported that the limit would reset in about 15 minutes.", NOW + timedelta(minutes=15)),
    ("I could not generate the illustration. The image generation limit has been reached and resets in "
     "about 26 minutes.", NOW + timedelta(minutes=26)),
    ("I could not create the stairwell illustration because the image generation limit was reached. The "
     "limit resets in about 7 hours.", NOW + timedelta(hours=7)),
    ("I could not create the illustration. The image generation limit has been reached and resets in "
     "about 7 hours and 33 minutes.", NOW + timedelta(hours=7, minutes=33)),
    # ChatGPT's own interface notices
    ("You've hit the Plus plan limit for image generation requests. You can create more images when the "
     "limit resets in 22 hours and 47 minutes.", NOW + timedelta(hours=22, minutes=47)),
    ("You’ve reached our limit of messages per hour. Please try again later.", None),
    ("You've hit your limit for image generations. Please try again after 5:42 PM.",
     datetime(2026, 12, 5, 17, 42, tzinfo=UTC)),
    ("Image generation limit reached. Try again tomorrow.", datetime(2026, 12, 6, tzinfo=UTC)),
    ("You have reached the daily limit for image creation. Try again tomorrow at 9:30 AM.",
     datetime(2026, 12, 6, 9, 30, tzinfo=UTC)),
    ("به محدودیت روزانه‌ی ساخت تصویر رسیده‌اید. لطفاً بعداً دوباره امتحان کنید.", None),
    # 12-07 03:07Z (Persian page): «سهمیه», not «محدودیت»
    ("سهمیهٔ شما برای ساخت تصاویر تمام شده است. فعلاً سهمیهٔ ساخت تصویرتان تمام شده است.", None),
    ("فعلاً سهمیهٔ ساخت تصویرتان تمام شده است. برای ادامه، دوره آزمایشی رایگان Business را شروع کنید یا "
     "تا در 16:37 برای سهمیهٔ بیشتر صبر کنید.", NOW.replace(hour=16, minute=37, second=0, microsecond=0)
     + (timedelta(days=1) if NOW.replace(hour=16, minute=37) <= NOW else timedelta(0))),
]  # fmt: skip


@pytest.mark.parametrize(("said", "at"), SEEN)
def test_chatgpts_usage_limit_is_seen_with_its_reset_time(said: str, at: datetime | None) -> None:
    assert Q.hit(said)
    assert Q.reset_at(said, NOW) == at


@pytest.mark.parametrize(
    "text",
    [
        "",
        "Here is your illustration of the jury room at dawn.",
        "Bitcoin's supply has a hard limit of 21 million coins; it was reached in no block yet.",
        "The character limit for an Instagram caption is 2,200.",
        "Keep faces away from the frame edges; the time limit of the shot is 5 seconds.",
        "Daily trading limits on the exchange: see the table below.",
        "سقف عرضه‌ی بیت‌کوین ۲۱ میلیون است.",
        # a long answer that mentions a limit in passing is not a notice
        "The image generation limit was reached by many users in 2025. " + "More text. " * 200,
    ],
)
def test_normal_text_is_never_a_usage_limit(text: str) -> None:
    assert not Q.hit(text)


@pytest.mark.parametrize(
    "answer",
    [
        "برای این ریلز سه کپشن آماده کردم. در سناریو، بازیگر به سقف استفاده رسیده و تصویر محو می‌شود.",
        "Draft caption: when you have reached the daily usage limit, make a plan for tomorrow.",
        "The hero finds the image generation limit was reached and edits the caption.",
    ],
)
def test_chat_text_answer_does_not_hold_the_shared_image_queue(answer: str) -> None:
    assert Q.hit(answer)
    assert not Q.chat_text_limit_notice(answer)


@pytest.mark.parametrize(
    "notice",
    [
        "You’ve reached our limit of messages per hour. Please try again later.",
        "You've hit the Plus plan limit for image generation requests. Try again in 22 hours.",
        "Message limit reached. Try again later.",
        "به محدودیت روزانه‌ی ساخت تصویر رسیده‌اید. لطفاً بعداً دوباره امتحان کنید.",
        "فعلاً سهمیهٔ ساخت تصویرتان تمام شده است. برای سهمیهٔ بیشتر تا ساعت 16:37 صبر کنید.",
        "سهمیهٔ شما برای ساخت تصاویر تمام شده است.",
    ],
)
def test_chat_text_still_recognizes_provider_notices(notice: str) -> None:
    assert Q.chat_text_limit_notice(notice)


def test_a_reset_time_past_or_too_far_is_not_believed() -> None:
    assert Q.reset_at("The limit resets at 05:00 UTC on December 5.", NOW) is None  # already past
    assert Q.reset_at("The limit resets on December 9 at 10:00 UTC.", NOW) is None  # > 48 h
    assert Q.reset_at("The limit resets soon.", NOW) is None
    # «after 5:42 AM» said at 06:35: tomorrow's 05:42
    assert Q.reset_at("Try again after 5:42 AM.", NOW) == datetime(2026, 12, 6, 5, 42, tzinfo=UTC)
    # a zone offset is honoured
    got = Q.reset_at("The limit resets at 17:30 GMT+3:30.", NOW)
    assert got == datetime(2026, 12, 5, 14, 0, tzinfo=UTC)

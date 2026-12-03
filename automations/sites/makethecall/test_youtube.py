#!/usr/bin/env python3
"""youtube.py's and votes.py's own rules (stdlib unittest, nothing leaves the host):
    python3 -I automations/sites/makethecall/test_youtube.py"""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"mtc_{name}", Path(__file__).with_name(f"{name}.py"))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


M, V = _load("youtube"), _load("votes")


class Uploader(unittest.TestCase):
    def test_title_ends_in_shorts_once_and_loses_angle_brackets(self) -> None:
        self.assertEqual(M.make_title("It Just Rang. #Shorts\n"), "It Just Rang. #Shorts")
        self.assertEqual(M.make_title("It <Just> Rang."), "It Just Rang. #Shorts")

    def test_vote_txt_is_two_distinct_words(self) -> None:
        self.assertEqual(M.parse_vote("A: open\nB: COPS\n"), {"A": "OPEN", "B": "COPS"})
        self.assertIsNone(M.parse_vote("A: OPEN\n"))
        self.assertIsNone(M.parse_vote("A: OPEN\nB: open"))
        self.assertIsNone(M.parse_vote("A: open the door\nB: COPS"))

    def test_the_story_key_is_topic_line_one_up_to_the_dash(self) -> None:
        self.assertEqual(M.story_of("The Wrong Number · Part 2 — the caller knows your name"),
                         "The Wrong Number · Part 2")
        self.assertEqual(M.story_of("The Wrong Number · Part 3"), "The Wrong Number · Part 3")

    def test_a_short_goes_whole_only_when_youtube_takes_it_as_it_is(self) -> None:
        ok = {"format": {"duration": "76.4"}, "streams": [
            {"codec_type": "video", "codec_name": "h264", "pix_fmt": "yuv420p", "width": 1080, "height": 1920}]}
        self.assertTrue(M.whole_short(ok, 88_000_000))
        self.assertFalse(M.whole_short(ok, M.UPLOAD_CAP + 1))  # over 90 MB: the upload copy

    def test_an_upload_is_tried_again_only_before_its_file_went_in(self) -> None:
        first = M.attach_step()
        self.assertEqual(first, 2)  # goto, wait, attach (youtube-mtc.yaml)
        self.assertTrue(M.may_retry({"ok": False, "error": "recipe_failed", "step": "1:wait"}, first))
        self.assertFalse(M.may_retry({"ok": False, "error": "recipe_failed", "step": "5:fill"}, first))
        self.assertFalse(M.may_retry({"ok": False, "error": "off", "detail": "no answer from egress in time"}, first))
        self.assertTrue(M.may_retry({"ok": False, "error": "expired"}, first))

    def test_the_hub_is_told_only_for_a_queued_work_of_the_flow(self) -> None:
        self.assertIn("'youtube', 'published'", M.MARK_SQL)
        self.assertIn("->> 'youtube' = 'queued'", M.MARK_SQL)
        self.assertIn(r"LIKE 'makethecall\_%'", M.MARK_SQL)


class LongStories(unittest.TestCase):
    """⟨2026-12-02⟩ the long stories (flow makethecall_long) and the growth steps."""

    def test_chapters_follow_youtubes_own_rule(self) -> None:
        ok = "0:00 Cold Open\n0:20 Chapter 1: The Gamble\n10:58 Vote: DEAL or WIRE?\n"
        self.assertEqual([t for t, _ in M.parse_chapters(ok)], [0, 20, 658])
        # (Long 01's engine put a 3 s «Title» chapter before Chapter 1: YouTube then shows no chapters at all)
        self.assertEqual(M.parse_chapters("0:00 Cold Open\n0:17 Title\n0:20 Chapter 1\n10:58 Vote\n"), [])
        self.assertEqual(M.parse_chapters("0:05 Late start\n1:00 B\n2:00 C"), [])  # (not at 0:00)
        self.assertEqual(M.parse_chapters("0:00 A\n0:05 B\n2:00 C"), [])  # (a chapter under 10 s)
        self.assertEqual(M.parse_chapters("0:00 A\n1:00 B"), [])  # (fewer than three)
        self.assertEqual(M.parse_chapters("0:00 A\n1:00 B\n1:02:03 C")[-1][0], 3723)

    def test_the_description_gets_the_chapters_after_its_hook_when_it_has_none(self) -> None:
        chapters = "0:00 Cold Open\n0:20 Chapter 1\n5:00 Chapter 2\n"
        got = M.long_description("Hook line.\n\nYou make the call.", M.parse_chapters(chapters), chapters)
        self.assertEqual(got, "Hook line.\n\n0:00 Cold Open\n0:20 Chapter 1\n5:00 Chapter 2\n\nYou make the call.")
        has = "Hook.\n\n0:00 A\n1:00 B\n2:00 C\n\nEnd."
        self.assertEqual(M.long_description(has, M.parse_chapters(chapters), chapters), has)

    def test_tags_are_clean_unique_and_under_youtubes_limit(self) -> None:
        self.assertEqual(M.clean_tags("make the call, #storytime,Make The Call,\nfound <money>"),
                         "make the call,storytime,found money")
        self.assertLessEqual(len(M.clean_tags(",".join(f"tag number {i}" for i in range(80)))), 480)

    def test_a_late_long_waits_for_the_next_21_new_york(self) -> None:
        from datetime import datetime, timedelta, timezone
        at = datetime(2026, 12, 6, 2, 0, tzinfo=timezone.utc)  # 05:30 Tehran = 21:00 New York
        self.assertEqual(M.hold_until(at, at + timedelta(minutes=80)), at)  # (within the grace: now)
        self.assertEqual(M.hold_until(at, at + timedelta(hours=3)), at + timedelta(days=1))
        self.assertEqual(M.hold_until(at, at + timedelta(days=1, hours=2)), at + timedelta(days=2))

    def test_the_long_upload_is_retried_only_before_its_file_went_in(self) -> None:
        self.assertEqual(M.attach_step("upload_long"), 2)
        self.assertEqual(M.attach_step("upload"), 2)

    def test_the_series_playlists_and_the_pinned_question(self) -> None:
        self.assertEqual(M.series_name({"kind": "long", "story": "LONG 02 «X»"}), M.LONG_PLAYLIST)
        self.assertEqual(M.series_name({"kind": "short", "story": "The Wrong Number · Part 3"}),
                         "The Wrong Number — every part")
        self.assertEqual(M.series_name({"kind": "short", "story": "Dex's \"Deal\" · Part 1"}), "Dexs Deal — every part")
        self.assertEqual(M.pin_text({"vote": {"A": "OPEN", "B": "COPS"}}), "You make the call: OPEN or COPS? Comment one word 👇")
        self.assertEqual(M.pin_text({"pin": "DEAL or WIRE?", "vote": {"A": "DEAL", "B": "WIRE"}}), "DEAL or WIRE?")

    def test_growth_pins_first_then_points_each_short_at_the_newest_long_then_the_playlists(self) -> None:
        from datetime import timedelta
        t = lambda h: M.Y.iso(M.Y.now() - timedelta(hours=h))
        state = {"uploads": {
            "a": {"status": "done", "video_id": "LONGAAAAAAA", "kind": "long", "story": "LONG 02 «A»",
                  "vote": {"A": "X", "B": "Y"}, "pin": "X or Y?", "title": "Long A", "at": t(30)},
            "b": {"status": "done", "video_id": "SHORTBBBBBB", "story": "S · Part 1", "vote": {"A": "P", "B": "Q"},
                  "title": "Short B", "at": t(20)},
            "c": {"status": "done", "video_id": "SHORTCCCCCC", "story": "S · Part 2", "vote": {"A": "P", "B": "Q"},
                  "title": "Short C", "at": M.Y.iso()},  # (just up: not before PROCESS_WAIT)
            "d": {"status": "check", "video_id": "LONGDDDDDDD", "kind": "long", "at": t(1)}},
            "growth": {"LONGAAAAAAA": {"pin": "done"}}, "playlists": {}}
        M.HAND_MADE = ()
        jobs = [(w, u["video_id"]) for w, u in M.growth_jobs(state)]
        # (the pinned-comment step is OFF since 2026-12-03: it posted under a stranger's video)
        self.assertEqual(jobs, [("related", "SHORTBBBBBB"),
                                ("playlist", "LONGAAAAAAA"), ("playlist", "SHORTBBBBBB")])
        rel = next(u for w, u in M.growth_jobs(state) if w == "related")
        self.assertEqual(rel["long"]["video_id"], "LONGAAAAAAA")


class Thumbnail(unittest.TestCase):
    def test_a_missing_cover_is_tried_3_times_then_every_6_hours_up_to_8(self) -> None:
        from datetime import timedelta
        t = lambda h: M.Y.iso(M.Y.now() - timedelta(hours=h))
        up = {"status": "done", "video_id": "SHORTBBBBBB", "thumb_set": "no"}
        self.assertTrue(M.thumb_due({**up, "thumb_tries": 2, "thumb_tried_at": t(0)}))
        self.assertFalse(M.thumb_due({**up, "thumb_tries": 3, "thumb_tried_at": t(1)}))
        self.assertTrue(M.thumb_due({**up, "thumb_tries": 3, "thumb_tried_at": t(7)}))
        self.assertFalse(M.thumb_due({**up, "thumb_tries": M.THUMB_MAX, "thumb_tried_at": t(30)}))
        self.assertFalse(M.thumb_due({**up, "thumb_set": "yes", "thumb_tries": 1}))

    def test_studios_verify_words_are_not_a_set_thumbnail(self) -> None:
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            cover = Path(d) / "cover.jpg"
            cover.write_bytes(b"\xff\xd8\xff" + b"0" * 100)
            calls = {"ok": True, "text_md": "Thumbnail To upload custom thumbnails, verify your phone number"}
            saved = (M.Y.call, M.Y.spool_put, M.Y.spool_drop, M.save_state)
            M.Y.call, M.Y.spool_put, M.Y.spool_drop = (lambda job: calls), (lambda *a: None), (lambda *a: None)
            M.save_state = lambda s: None
            try:
                up = {"status": "done", "video_id": "SHORTBBBBBB", "work": "W-1", "cover": str(cover)}
                M.set_thumbnail({}, up)
                self.assertEqual((up["thumb_set"], up["thumb_tries"]), ("no", 1))
                calls = {"ok": True, "text_md": "Thumbnail Upload file Auto-generated"}
                M.set_thumbnail({}, up)
                self.assertEqual((up["thumb_set"], up["thumb_tries"]), ("yes", 2))
            finally:
                M.Y.call, M.Y.spool_put, M.Y.spool_drop, M.save_state = saved


class Votes(unittest.TestCase):
    def test_the_first_word_votes(self) -> None:
        cases = {"OPEN!": "a", "🔥 cops": "b", "open the door": "a", "Cops.": "b", "“Open”": "a",
                 "A": "a", "b!!": "b", "B: cops for sure": "b",
                 "A great story": None, "I say OPEN": None, "2 open": None, "": None}
        for text, want in cases.items():
            self.assertEqual(V.vote_of(text, "OPEN", "COPS"), want, text)

    def test_a_long_storys_votes_go_to_the_long_kit(self) -> None:
        self.assertEqual(V.LONG_VOTES.parts[-3:], ("makethecall-long", "series", "votes.json"))
        self.assertNotEqual(V.LONG_VOTES, V.VOTES)

    def test_one_vote_per_author_and_never_the_channel_itself(self) -> None:
        got = V.count([{"author_channel": "x", "text": "open"}, {"author_channel": "x", "text": "cops"},
                       {"author_channel": "y", "text": "COPS"}, {"author_channel": "", "author": "z", "text": "open"},
                       {"author_channel": V.OWN_CHANNEL, "text": "open"}], "OPEN", "COPS")
        self.assertEqual(got, {"a": 2, "b": 1})


if __name__ == "__main__":
    sys.exit(unittest.main())

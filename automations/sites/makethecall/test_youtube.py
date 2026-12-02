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


class Votes(unittest.TestCase):
    def test_the_first_word_votes(self) -> None:
        cases = {"OPEN!": "a", "🔥 cops": "b", "open the door": "a", "Cops.": "b", "“Open”": "a",
                 "A": "a", "b!!": "b", "B: cops for sure": "b",
                 "A great story": None, "I say OPEN": None, "2 open": None, "": None}
        for text, want in cases.items():
            self.assertEqual(V.vote_of(text, "OPEN", "COPS"), want, text)

    def test_one_vote_per_author_and_never_the_channel_itself(self) -> None:
        got = V.count([{"author_channel": "x", "text": "open"}, {"author_channel": "x", "text": "cops"},
                       {"author_channel": "y", "text": "COPS"}, {"author_channel": "", "author": "z", "text": "open"},
                       {"author_channel": V.OWN_CHANNEL, "text": "open"}], "OPEN", "COPS")
        self.assertEqual(got, {"a": 2, "b": 1})


if __name__ == "__main__":
    sys.exit(unittest.main())

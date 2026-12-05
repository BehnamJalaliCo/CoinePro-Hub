#!/usr/bin/env python3
"""pic_feeder.py's own rules (stdlib unittest, nothing leaves the host):
    python3 -I automations/sites/makethecall/test_pic_feeder.py"""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

_spec = importlib.util.spec_from_file_location("mtc_pic_feeder", Path(__file__).with_name("pic_feeder.py"))
assert _spec is not None and _spec.loader is not None
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)


class Feeder(unittest.TestCase):
    def test_next_names_only_the_shots_of_an_ask_line(self) -> None:
        self.assertEqual(F.next_shots("ASK 004 005 011\n"), ["004", "005", "011"])
        self.assertEqual(F.next_shots("NONE now: 20 calls are still waiting: look at what came back first\n"), [])
        self.assertEqual(F.next_shots(""), [])
        # ⟨2026-12-05⟩ the vertical cuts' pictures go too (9:16: the hub gives them placement instagram_story)
        self.assertEqual(F.next_shots("ASK 176 v033 cover_reel cover_x\n"), ["176", "v033", "cover_reel"])

    def test_only_a_never_asked_shot_or_one_the_hubs_day_cap_refused(self) -> None:
        d = {"shots": {"001": {"state": "todo"}, "002": {"state": "redo", "why": "hands"},
                       "003": {"state": "skipped", "why": "per_day"}, "004": {"state": "skipped", "why": "limited"},
                       "005": {"state": "asked"}, "006": {"state": "done"}}}
        self.assertEqual([n for n in sorted(d["shots"]) if F.askable(d, n)], ["001", "003"])

    def test_the_session_must_have_started_its_pictures_itself(self) -> None:
        self.assertFalse(F.started({"calls": []}))
        self.assertFalse(F.started({"calls": [{"shot": "sheet:MAYA", "ref": "CR-0001"}]}))
        self.assertTrue(F.started({"calls": [{"shot": "sheet:MAYA"}, {"shot": "001", "ref": "CR-0002"}]}))
        self.assertFalse(F.started({"calls": [{"shot": "v033", "ref": "CR-0003"}]}))


if __name__ == "__main__":
    unittest.main()

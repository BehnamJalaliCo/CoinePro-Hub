"""Offline regression checks for the two long-video channels. No uploads or state files."""
from datetime import datetime
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import long_shorts as shorts  # noqa: E402


class Production(unittest.TestCase):
    def setUp(self):
        for obj, attr in ((shorts, "save"), (shorts.Y, "log")):
            self.enterContext(patch.object(obj, attr))
        self.enterContext(patch.object(shorts, "upload_one", side_effect=AssertionError("upload")))
        self.enterContext(patch.object(shorts, "long_video", return_value={"id": "test"}))
        self.enterContext(patch.object(shorts.Y, "now", return_value=datetime.fromisoformat("2026-12-14T00:01:00+03:30")))
        self.feed = self.enterContext(patch.object(shorts.Y, "public_feed", return_value=[]))
        self.v = {"channel": "bjtech", "status": "cut", "ref": "W-123456", "shorts": [
            {"n": n, "status": "ready"} for n in range(1, 5)]}
        self.state = {"videos": {self.v["ref"]: self.v}}

    def test_require_the_long_video_in_the_public_feed(self):
        for feed in (None, [], [{"id": "other"}]):
            self.feed.return_value = feed
            shorts.upload_pass(self.state, False)
            self.assertNotIn("public_at", self.v)
            self.assertFalse(any("slot" in s for s in self.v["shorts"]))

    def test_public_time_comes_from_feed_and_replays_keep_slots(self):
        self.feed.return_value = [{"id": "test", "published": "2026-12-13T21:40:00Z"}]
        shorts.upload_pass(self.state, False)
        self.assertEqual(self.v["public_at"], "2026-12-13T21:40:00+00:00")
        slots = [s["slot"] for s in self.v["shorts"]]
        self.assertEqual(len(set(slots)), 4)
        self.assertFalse(any(shorts.Y.quiet_now(shorts.Y.parse(t)) for t in slots))
        shorts.upload_pass(self.state, False)
        self.assertEqual(slots, [s["slot"] for s in self.v["shorts"]])

    def test_dotcoin_keeps_the_hour_after_upload_free(self):
        self.v["channel"] = "dotcoin"
        pub = shorts.Y.parse("2026-12-13T15:26:09Z")
        with patch.object(shorts.Y, "now", return_value=pub):
            shorts.plan(self.state, "dotcoin", self.v, pub)
        for sh in self.v["shorts"]:
            self.assertGreaterEqual(shorts.Y.parse(sh["slot"]), pub + shorts.AFTER_LONG)

    def test_cut_defers_on_low_disk(self):
        with patch.object(shorts.shutil, "disk_usage", return_value=SimpleNamespace(free=0)):
            self.assertTrue(shorts.cut_capacity())

    def test_cut_checks_local_pressure_instead_of_global_load(self):
        cfg = {"memory.current": str(8 * 1024**3), "memory.max": str(9 * 1024**3),
               "memory.stat": f"inactive_file {3 * 1024**3}", "memory.pressure": "full avg10=0.00"}
        with patch.object(shorts.shutil, "disk_usage", return_value=SimpleNamespace(free=8 * 1024**3)), \
                patch.object(shorts.os, "getloadavg", return_value=(32, 25, 18)), \
                patch.object(Path, "read_text", lambda p: cfg[p.name]):
            self.assertEqual(shorts.cut_capacity(), "")
            cfg["memory.pressure"] = "full avg10=25.0"
            self.assertTrue(shorts.cut_capacity())
            cfg["memory.pressure"] = "full avg10=0.00"
            cfg["memory.stat"] = "inactive_file 0"
            self.assertTrue(shorts.cut_capacity())


if __name__ == "__main__":
    unittest.main()

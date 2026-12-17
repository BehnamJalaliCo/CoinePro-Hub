"""Read-only checks against all 300 episode-two panels. No rendering."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import location_boards as loc


def boards():
    here = Path(__file__).parent
    for candidate in (here / "ep2.json", here.parent / "ep2.json"):
        if candidate.is_file():
            return json.loads(candidate.read_text(encoding="utf-8"))
    live = Path("/home/Hub/dontcallzero/episodes/ep02-long/production/director")
    if not (live / "S15.json").is_file():
        raise unittest.SkipTest("The optional episode-two boards are absent")
    return [json.loads((live / f"S{n:02}.json").read_text(encoding="utf-8"))
            for n in range(1, 16)]


# Independent cut list from production/director/S02, S03, S09, S14 and S15.
SIDES = {
    "trail-office": {21, 22, 26, 28, 29, 30, 31, 34, 35, 37, 39},
    "home-kitchen": {23, 24, 25, 27, 32, 33, 36, 38, 40,
                     161, 162, 164, 166, 167, 168, 169, 173, 176, 177, 178, 180},
    "trail-corridor": {41, 43},
    "trail-landing": {163, 165, 170, 171, 172, 174, 175, 179},
    "home-hall": {263, 264, 266, 272, 273, 275, 279, 288},
    "apartment-steps": {261, 262, 265, 267, 268, 269, 270, 271, 274, 276, 277, 278, 280},
}
EXPECTED = {n: key for key, group in SIDES.items() for n in group}


class SingleSide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not loc.CATALOG.is_file():
            alternate = Path(__file__).parent.parent / "location_boards.json"
            target = patch.object(loc, "CATALOG", alternate)
            target.start()
            cls.addClassCleanup(target.stop)
            loc._load.cache_clear()
            cls.addClassCleanup(loc._load.cache_clear)
        cls.data = boards()
        cls.by_id = {int(p["id"][1:]): (b, p) for b in cls.data for p in b["panels"]}

    def test_exact_cut_list_and_no_mutation(self):
        before = copy.deepcopy(self.data)
        self.assertEqual(len(EXPECTED), 63)
        self.assertEqual(set(self.by_id), set(range(1, 301)))
        for n, (b, p) in self.by_id.items():
            with self.subTest(n=n):
                cue = loc.side_cue(b, p)
                self.assertEqual(bool(cue), n in EXPECTED)
                self.assertEqual(loc.setting(b, p) != b["set"], n in EXPECTED)
                self.assertEqual(loc.blocking(b, p) != b["axis"],
                                 n in EXPECTED or 61 <= n <= 80 or 201 <= n <= 220)
                if n in EXPECTED:
                    self.assertEqual(loc.resolve(b, p), EXPECTED[n])
                    self.assertNotIn("\n", cue)
                    self.assertLessEqual(len(cue), 140)
                    self.assertLessEqual(len(loc.shot_note(b, p)), 200)
        self.assertEqual(before, self.data)

    def test_never_mix_the_two_locations_or_lights(self):
        forbidden = {
            "trail-office": r"kitchen|hall|blinds|amber|warm|olive|zero",
            "home-kitchen": r"office|stair|green|rail|landing|tie|ellis|cold",
            "trail-corridor": r"board|table|cup|pocket|interview|ellis",
            "trail-landing": r"table|stove|kitchen|warm|cloud|eva\b",
            "apartment-steps": r"hall|bedroom|warm|amber|henley|zero",
            "home-hall": r"stairs|steps|concrete|landing|cold|bag|jacket|bulb|max\b",
        }
        for n, key in EXPECTED.items():
            b, p = self.by_id[n]
            with self.subTest(n=n):
                fields = [f(b, p).lower() for f in (loc.setting, loc.blocking, loc.side_cue, loc.shot_note)]
                self.assertNotRegex(" ".join(fields), forbidden[key])
                self.assertNotIn("intercut", fields[0])

    def test_night_transition_and_empty_hall(self):
        for n in (261, 262, 265):
            b, p = self.by_id[n]
            for f in (loc.setting, loc.side_cue):
                self.assertIn("street spill", f(b, p))
                self.assertIn("still off", f(b, p))
            self.assertIn("still dark", loc.shot_note(b, p))
        self.assertIn("switched on", loc.setting(*self.by_id[267]))
        for n in SIDES["apartment-steps"] - {261, 262, 265}:
            self.assertIn("cold", loc.side_cue(*self.by_id[n]).lower())
        self.assertIn("street spill", loc.setting(*self.by_id[278]))
        self.assertIn("worn chip", loc.side_cue(*self.by_id[280]))
        self.assertIn("sound only", loc.blocking(*self.by_id[288]))
        self.assertIn("empty hallway", loc.setting(*self.by_id[288]))
        self.assertIn("hidden until L298", loc.blocking(*self.by_id[297]))
        self.assertIn("blue collar open", loc.setting(*self.by_id[37]))
        for n in (21, 28, 30, 34):
            self.assertNotIn("collar", loc.setting(*self.by_id[n]))
        self.assertIn("crossbar", loc.shot_note(*self.by_id[34]))
        self.assertIn("tile", loc.shot_note(*self.by_id[35]))

    def test_revisions_unknowns_and_future_episodes_preserve_originals(self):
        for n in EXPECTED:
            b, p = self.by_id[n]
            for board, panel in (
                (dict(b, axis="fresh direction"), p), (dict(b, set=b["set"] + " changed"), p),
                (dict(b, scene=None), p), (dict(b, episode=3), p),
                (b, dict(p, still=p["still"] + " new shot")), (b, dict(p, id=None)),
                (b, dict(p, visible=["OTHER"])), (b, dict(p, detail=["OTHER"])),
                (b, dict(p, portrait=["OTHER"])), (b, None), (b, {}),
            ):
                with self.subTest(n=n):
                    self.assertEqual(loc.setting(board, panel), board["set"])
                    self.assertEqual(loc.blocking(board, panel), board["axis"])
                    self.assertEqual(loc.side_cue(board, panel), "")
        for board in (None, {}, {"scene": []}):
            self.assertEqual(loc.setting(board, {}), "")
            self.assertEqual(loc.side_cue(board, {}), "")


if __name__ == "__main__":
    unittest.main()

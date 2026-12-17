"""Read-only, offline checks for the set library. No renderer or provider calls."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import location_boards as loc


def episode_boards():
    fixture = Path(__file__).with_name("ep2.json")
    if fixture.is_file():
        return json.loads(fixture.read_text())
    folder = Path("/home/Hub/dontcallzero/episodes/ep02-long/production/director")
    if not (folder/"S15.json").is_file():
        raise unittest.SkipTest("The optional 15-scene director fixture is absent")
    return [json.loads((folder/f"S{n:02}.json").read_text()) for n in range(1,16)]


class SetLibrary(unittest.TestCase):
    def test_complete_source_index(self):
        cards, index, hashes = loc._load()
        self.assertEqual(len(cards), 56)
        self.assertEqual(sum(len(x["coverage"]) for x in cards.values()),178)
        self.assertEqual(set(index), {f"L{n:03}" for n in range(1,301)})
        self.assertEqual(set(index),set(hashes))
        self.assertEqual(set(index.values()),set(loc._EP2))
        self.assertEqual(set(cards),set(loc._ALIASES))
        for key, card in cards.items():
            with self.subTest(key=key):
                self.assertEqual(card["id"],key)
                self.assertIn(card["status"],{"canon","on_board","proposed"})
                self.assertEqual(bool(card["episode2"]),card["status"]=="on_board")
                self.assertTrue(card["sources"] and card["canon"] and card["title_fa"])
                self.assertTrue(all(source.startswith(("episodes/","SERIES_BIBLE.md#")) and ".." not in source for source in card["sources"]))
                self.assertGreaterEqual(len(card["coverage"]),3)
                for frame in card["coverage"]:
                    self.assertTrue(frame["frame"] and frame["angle"] and frame["focus"])
                self.assertIn(card["title"],loc.scene_note({"location_id":key}))
                self.assertLessEqual(len(loc.scene_note({"location_id":key})),640)

    def test_future_specific_sets_and_intercuts(self):
        for label,target in [("TRAIL interview room","trail-interview"), ("Zero’s garage","home-garage"),
                             ("Cordero back office","bank-desk"),("Gray's black sedan","gray-sedan"),
                             ("Vincent at Night & Day Legal","night-day"),
                             ("Adrian’s company","adrian-office"),("Double Feature Drive-in","drive-in"),
                             ("TRAIL stairwell","trail-landing"),("TRAIL steps","trail-steps")]:
            b={"episode":3,"set":label}
            self.assertEqual(loc.resolve(b,{}),target)
            self.assertTrue(loc.shot_note(b,{}))
            self.assertEqual(loc.blocking(b,{}),"")
        for label in ["Generic kitchen","Unnamed office","Other house",
                      "Zero’s kitchen and Gray’s house","Intercut between Ellis’s desk and a kitchen",
                      "TRAIL corridor, intercut with distant street"]:
            self.assertEqual(loc.resolve({"episode":4,"set":label},{}),"")
        self.assertEqual(loc.scene_note({"set":"Agua Limpia","location_id":"../../unsafe"}),"")
        self.assertEqual(loc.scene_note({"location_id":[]}),"")

    def test_bad_catalogue(self):
        good=json.loads(loc.CATALOG.read_bytes())
        with tempfile.TemporaryDirectory() as d:
            file=Path(d)/'locations.json'
            good["locations"][0]["episode2"].append("L003")
            file.write_text(json.dumps(good))
            loc._load.cache_clear()
            try:
                with patch.object(loc,"CATALOG",file),self.assertRaises(ValueError):
                    loc._load()
            finally:
                loc._load.cache_clear()

    def test_episode_two_one_set_per_panel(self):
        data=episode_boards()
        before=copy.deepcopy(data)
        mapping={}
        changed=[]
        for b in data:
            for p in b["panels"]:
                key=loc.resolve(b,p)
                self.assertTrue(key,p["id"])
                mapping[p["id"]]=key
                cue=loc.shot_note(b,p)
                self.assertTrue(cue and len(cue)<=200)
                if loc.blocking(b,p)!=b["axis"]:
                    changed.append(p["id"])
                self.assertEqual(loc.resolve(b,dict(p,still=p["still"]+" added")), "")
                self.assertEqual(loc.resolve(dict(b,scene=b["scene"]+1),p), "")
                if b["scene"] in [2,9,14] and (p["visible"] or p["detail"]):
                    role=(p["visible"]+p["detail"])[0]
                    choices={2:{"ELLIS":"trail-office","ZERO":"home-kitchen"},
                             9:{"ELLIS":"trail-landing","EVA":"home-kitchen"},
                             14:{"MAX":"apartment-steps","ZERO":"home-hall"}}
                    self.assertEqual(key,choices[b["scene"]][role])
        for pid,key in {"L023":"home-kitchen","L028":"trail-office","L041":"trail-corridor",
                        "L043":"trail-corridor","L044":"trail-interview","L162":"home-kitchen",
                        "L280":"apartment-steps","L288":"home-hall","L298":"home-kitchen"}.items():
            self.assertEqual(mapping[pid],key)
        self.assertEqual(len(mapping),300)
        self.assertEqual(changed,[f"L{n:03}" for n in [*range(21,41),41,43,*range(61,81),*range(161,181),*range(201,221),*range(261,281),288]])
        self.assertEqual(before,data)

    def test_unknown_gives_no_cue(self):
        for board,panel in [(None,None),({},{}),({"episode":2,"scene":2,"set":"TRAIL office"},{"id":"L021","still":"changed"}),
                            ({"episode":1,"set":"Zero’s kitchen"},{}),({"episode":2},{"id":[]}),({"episode":2},{"id":"L023","still":[]})]:
            self.assertEqual(loc.shot_note(board,panel),"")


if __name__ == "__main__":
    unittest.main()

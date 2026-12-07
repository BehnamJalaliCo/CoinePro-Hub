#!/usr/bin/env python3
"""The studio tools' own tests (stdlib unittest, nothing leaves the host):
    python3 -I <tools>/studio/test_tools.py
The 27-minute long of format.example.json: fmt.py's numbers per publish day, pics.py's publish-day priority, its
characters folder (`pics.py cast`, the prompt's gate) and the main sheet from CAST.md's first row."""
from __future__ import annotations

import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
FORMAT = TOOLS / "format.example.json"
sys.path.insert(0, str(TOOLS))
import fmt  # noqa: E402

CFG = fmt.load(FORMAT)
HERO = "00000000-0000-4000-8000-000000000001"  # (fake sheet ids)
SAM = "00000000-0000-4000-8000-000000000002"
ENV = {k: v for k, v in os.environ.items() if not k.startswith("CRAFT_")}
SCRIPT = """## CAST
- YOU: young man, olive jacket
- SAM: red beanie over curly black hair, flannel
## LOCATIONS
- GARAGE: a garage at night
### CHAPTER 1 — THE DOOR
001 | N: You have one hour. | YOU and SAM in the GARAGE at night
002 | S: Then we run. | SAM grins in the GARAGE
"""


def png() -> bytes:
    def chunk(t: bytes, d: bytes) -> bytes:
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"\x00\xff\x00\x00")) + chunk(b"IEND", b""))


class Fmt(unittest.TestCase):
    def test_each_publish_day_keeps_its_length_and_beat(self) -> None:
        n = fmt.for_day("2026-12-08", CFG)
        self.assertEqual((n["target_minutes"], n["shots"][1], n["every_s"], n["calls_per_long"]), (27.0, 405, 4.0, 527))
        self.assertEqual(n["duration_s"], (1560.0, 1770.0))
        self.assertEqual(fmt.for_day("2026-12-07", CFG)["shots"], (160, 210))
        self.assertEqual(fmt.for_day("2026-12-06", CFG)["shots"], (92, 120))
        self.assertTrue(fmt.for_day("2026-12-05", CFG).get("legacy"))

    def test_the_story_numbers_of_a_long_film(self) -> None:
        n = fmt.numbers(27, CFG, every=4)
        self.assertEqual((n["chapters"], n["decisions"], n["case_files"]), ((6, 9), (4, 6), (4, 6)))
        self.assertEqual(n["loops"], (9, 13))  # (an open loop or a cliffhanger every 2-3 minutes)
        self.assertEqual(fmt.numbers(8, CFG)["decisions"], (2, 2))
        self.assertEqual(fmt.numbers(cfg=CFG)["channel_day"], 600)
        self.assertEqual(fmt.numbers(cfg={**CFG, "series_day_cap": 250})["channel_day"], 250)


class Pics(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.kit = self.tmp / "kits" / "series-long"
        (self.kit / "tools").mkdir(parents=True)
        for f in ("fmt.py", "pics.py"):
            shutil.copy(TOOLS / f, self.kit / "tools" / f)
        shutil.copy(FORMAT, self.kit / "format.json")
        (self.kit / "PROMPT_STYLE.txt").write_text("STYLE.")
        (self.kit / "series").mkdir()
        (self.kit / "series" / "CAST.md").write_text(
            "| who | file id | look | voice | first long |\n|---|---|---|---|---|\n"
            f"| YOU (the main character) | {HERO} | olive jacket | Orus | Long 01 |\n"
            f"| SAM (best friend) | {SAM} | red beanie | Puck | Long 01 |\n")
        self.ws = self.tmp / "ws"

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp)

    def work(self, ref: str) -> Path:
        b = self.ws / ref / "build"
        b.mkdir(parents=True)
        (b / "script.md").write_text(SCRIPT)
        return b

    def pics(self, cwd: Path, *a: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-I", str(self.kit / "tools" / "pics.py"), *a], cwd=cwd,
                              capture_output=True, text=True, check=False, env=ENV)

    def test_a_later_publish_day_leaves_the_channels_calls_to_the_nearer_long(self) -> None:
        near, late = self.work("W-000001"), self.work("W-000002")
        (near / "build").mkdir()
        (near / "build" / "pics.json").write_text(json.dumps({"player": "gpt", "day": "2026-12-07", "calls": [], "shots": {
            f"{i:03d}": {"state": "todo", "tries": 0, "why": ""} for i in range(1, 591)}}))
        self.assertEqual(self.pics(late, "plan", "--day", "2026-12-08").returncode, 0)
        got = self.pics(late, "next").stdout
        self.assertEqual(got.strip(), "ASK 001 002")  # (600 - 590 kept = 10 of room: both shots)
        led = json.loads((late / "build" / "pics.json").read_text())
        led["shots"].update({f"{i:03d}": {"state": "todo", "tries": 0, "why": ""} for i in range(3, 40)})
        (late / "build" / "pics.json").write_text(json.dumps(led))
        self.assertEqual(len(self.pics(late, "next").stdout.split()) - 1, 10)
        self.assertIn("publish day 2026-12-08", self.pics(late, "status").stdout)

    def test_cast_registers_a_character_and_the_prompt_gate_needs_it(self) -> None:
        b = self.work("W-000003")
        self.pics(b, "plan", "--day", "2026-12-08")
        stop = self.pics(b, "prompt", "002")
        self.assertNotEqual(stop.returncode, 0)
        self.assertIn("characters folder", stop.stderr)
        (b / "sam.png").write_bytes(png())
        bad = self.pics(b, "cast", "SAM", "--sheet", "sam.png", "--id", SAM, "--look", "red beanie, holding a burger",
                        "--voice", "Puck", "--first", "Long 01")
        self.assertIn("no prop", bad.stderr)
        ok = self.pics(b, "cast", "SAM", "--sheet", "sam.png", "--id", SAM, "--look", "red beanie, flannel",
                       "--voice", "Puck", "--first", "Long 01", "--who", "best friend")
        self.assertEqual(ok.returncode, 0, ok.stderr)
        d = self.kit / "series" / "characters" / "SAM"
        self.assertEqual((d / "sheet.png").read_bytes(), png())
        self.assertIn(SAM, (d / "card.md").read_text())
        self.assertIn("| SAM (best friend) | SAM |", (self.kit / "series" / "characters" / "README.md").read_text())
        cast = (self.kit / "series" / "CAST.md").read_text()
        self.assertEqual(cast.count("| SAM"), 1)
        self.assertIn("characters/SAM", cast)
        got = json.loads(self.pics(b, "prompt", "002").stdout)
        self.assertEqual(got["file_ids"][:2], [HERO, SAM])  # (the main sheet = CAST.md's first row, then the named)

    def test_an_older_ledger_only_warns_about_the_folder(self) -> None:
        b = self.work("W-000004")
        self.pics(b, "plan")  # (no publish day: the folder gate only warns)
        got = self.pics(b, "prompt", "002")
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertTrue(any("register it" in w for w in json.loads(got.stdout)["warnings"]))


if __name__ == "__main__":
    sys.exit(unittest.main())

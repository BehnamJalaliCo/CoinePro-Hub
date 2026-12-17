"""Offline regression tests. No Incus, network, or live kits are used."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock

import cover_history as h

BASE = Path(__file__).resolve().parent
KITS = BASE if (BASE / "bitmart-common").is_dir() else BASE.parents[3] / "automations" / "kits"
RUN = subprocess.run
# Pillow is installed in studio. For the offline fixture, model the validity
# check with a marker. cover_history.plan(family) does a real read-only decode.
DECODER = """
    class Image:
        DecompressionBombError = Exception
        size = (1080, 1920)
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def load(self): pass
        def open(f, formats):
            if formats != ["JPEG"] or not f.read().startswith(b"\\xff\\xd8fixture"):
                raise OSError
            return Image()
"""


class TestHistory(unittest.TestCase):
    def setUp(self):
        tree = tempfile.TemporaryDirectory(dir=BASE)
        self.addCleanup(tree.cleanup)
        self.root = Path(tree.name)
        for host in h.HOSTS:
            (self.home(host) / "hq-workspace").mkdir(parents=True)
        mock = patch.object(h.subprocess, "run", self.run_local)
        mock.start()
        self.addCleanup(mock.stop)

    def home(self, host):
        return self.root / host / "home/studio"

    def cache(self, host, family):
        return self.home(host) / ".cache/studio-covers" / family / "recent-v1.json"

    def run_local(self, cmd, **kwargs):
        self.assertEqual(cmd[:2], ["/usr/bin/incus", "exec"])
        self.assertIn(cmd[2], h.HOSTS)
        self.assertEqual(cmd[3:12], ["--", "/usr/sbin/runuser", "-u", "studio",
                                     "--", h.PYTHON, "-I", "-B", "-c"])
        code = cmd[12].replace('os.open("/", DIR)', f'os.open({str(self.root / cmd[2])!r}, DIR)')
        self.assertNotIn('os.open("/", DIR)', code)
        code = code.replace("from PIL import Image", DECODER)
        code = code.replace("not os.getuid() or ", "")  # CI may run as root.
        return RUN([sys.executable, "-I", "-B", "-c", code, *cmd[13:]], **kwargs)

    def make(self, host, family, work, stamp, body):
        path = self.home(host) / f"hq-workspace/W-{work:06}/qc" / h.FAMILIES[family]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"\xff\xd8fixture" + body)
        os.utime(path, ns=(stamp, stamp))
        return path

    def reader(self, host, family):
        with patch.dict(sys.modules, {"numpy": MagicMock(), "PIL": MagicMock()}):
            mod = runpy.run_path(str(KITS / (family+"-common") / "tools/cover_sheet.py"))
        row = mod["row"]
        row.__globals__.update(STUDIO=self.home(host),
                               SAMPLES=self.root / "no-samples")
        return row

    def test_select_latest_distinct_and_refresh(self):
        for i in range(1, 7):
            self.make(h.HOSTS[i % 4], "bitmart", i, i, bytes([i]))
        self.make("hub", "bitmart", 6, 8, bytes([5]))  # newest version duplicates #5
        self.make("hub", "bitmart", 9, 9, b"bad").write_bytes(b"\xff\xd8bad")
        self.make("hub", "zaribsad", 10, 10, b"other")
        cache = self.cache("workshop-4", "bitmart")
        rows = h.plan("bitmart")
        self.assertEqual([x["mtime_ns"] for x in rows], [2, 3, 4, 8])
        self.assertFalse(cache.exists())
        self.assertEqual(h.sync("workshop-4", "bitmart"), 4)
        self.assertEqual(cache.stat().st_mode & 0o777, 0o600)
        self.assertEqual(list(self.root.rglob(cache.name)), [cache])
        self.make("tradeyar", "bitmart", 1, 11, b"revision")
        h.sync("workshop-4", "bitmart")
        self.assertEqual([x["mtime_ns"] for x in json.loads(cache.read_bytes())["covers"]], [3, 4, 8, 11])

    def test_readers(self):
        for family in h.FAMILIES:
            first = self.make("hub", family, 1, 1, b"first")
            self.make("hub", family, 2, 2, b"duplicate of new")
            self.make("hub", family, 3, 3, b"current ref")
            self.assertEqual(h.sync("tradeyar", family), 3)
            new = self.make("tradeyar", family, 3, 4, b"duplicate of new")
            row = self.reader("tradeyar", family)
            self.assertEqual([f.read() for f in row(new, 4)], [first.read_bytes()])
            newer = self.make("tradeyar", family, 4, 5, b"local")
            self.assertEqual([f.read() for f in row(new, 4)], [first.read_bytes(), newer.read_bytes()])
            cache = self.cache("tradeyar", family)
            doc = json.loads(cache.read_bytes())
            doc["covers"][0]["jpeg"] = "AAAA"
            cache.write_text(json.dumps(doc))
            with self.assertRaises(ValueError):
                row(new, 4)
            with patch.object(sys, "argv", ["tool", "--family", str(new.parent)]):
                self.assertEqual(row(new, 4), sorted(new.parent.glob("*.jpg")))

    def test_reject_unsafe_paths_and_corruption(self):
        for host, fam in (("x", "bitmart"), ("hub", "../bitmart")):
            with self.assertRaises(ValueError):
                h.sync(host, fam)
        path = self.make("hub", "bitmart", 1, 1, b"ref")
        original = path.read_bytes()
        (self.home("hub")/"hq-workspace/W-000002").symlink_to(path.parent.parent)
        link = self.make("hub", "bitmart", 3, 3, b"temp")
        link.unlink()
        link.symlink_to(path)
        self.assertEqual([r["ref"] for r in h.plan("bitmart")], ["W-000001"])
        cache = self.cache("hub", "bitmart")
        cache.parent.mkdir(parents=True)
        cache.symlink_to(path)
        with self.assertRaises(RuntimeError):
            h.sync("hub", "bitmart")
        self.assertTrue(cache.is_symlink())
        self.assertEqual(path.read_bytes(), original)
        with self.assertRaises(RuntimeError):
            h._call("tradeyar", "bitmart", "put", "0"*64, data=b'{}')
        self.assertFalse(self.cache("tradeyar", "bitmart").exists())

    def test_cache_ancestor_cannot_be_a_link(self):
        target = self.root / "no-copy"
        target.mkdir()
        (self.home("hub") / ".cache").symlink_to(target)
        with self.assertRaises(RuntimeError):
            h.sync("hub", "zaribsad")
        self.assertEqual(list(target.iterdir()), [])

    def test_local_without_manifest_and_empty_refresh(self):
        first = self.make("hub", "zaribsad", 1, 1, b"local")
        row = self.reader("hub", "zaribsad")
        new = self.root / "input.jpg"
        new.write_bytes(b"input")
        self.assertEqual([f.read() for f in row(new, 4)], [first.read_bytes()])
        self.assertEqual(h.sync("workshop-4", "zaribsad"), 1)
        first.unlink()  # simulated removal in the isolated fixture only
        self.assertEqual(h.sync("workshop-4", "zaribsad"), 0)
        self.assertEqual(self.reader("workshop-4", "zaribsad")(new, 4), [])


if __name__ == "__main__":
    unittest.main()

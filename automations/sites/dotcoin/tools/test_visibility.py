#!/usr/bin/env python3
"""The site's search visibility (2026-12-02): topic pages, related lessons, the video sitemap, the
IndexNow ping after a deploy and the «Request indexing» backlog of pages Google has not indexed.

    python3 -I automations/sites/dotcoin/tools/test_visibility.py

The build runs on a throwaway copy of the site (its private/ fonts are needed: skipped without
them); no hub, no network, no deploy.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent  # automations/sites/dotcoin
KITS = HERE.parent.parent / "kits"


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@unittest.skipUnless((HERE / "private" / "fonts").is_dir(), "private/ (fonts) is not here")
class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="dotcoin-vis-"))
        site = cls.tmp / "automations" / "sites" / "dotcoin"
        for d in ("content", "templates", "static", "private"):
            shutil.copytree(HERE / d, site / d)
        shutil.copy2(HERE / "build.py", site / "build.py")
        bank = cls.tmp / "automations" / "kits" / "dotcoin-reels" / "bank"
        bank.mkdir(parents=True)
        shutil.copy2(KITS / "dotcoin-reels" / "bank" / "ideas.json", bank / "ideas.json")
        media = cls.tmp / "media"
        media.mkdir()
        slug = sorted(p.stem for p in (site / "content" / "articles").glob("*.md"))[0]
        (media / f"{slug}.mp4").write_bytes(b"\0")
        (media / f"{slug}.jpg").write_bytes(b"\0")
        (media / f"{slug}.json").write_text(json.dumps({"upload": "2026-11-27T17:00:00+00:00", "duration": "PT1M6S"}))
        cls.slug = slug
        r = subprocess.run([sys.executable, "-I", str(site / "build.py")], capture_output=True, text=True,
                           env=dict(os.environ, DOTCOIN_MEDIA=str(media)), timeout=300)
        assert r.returncode == 0, r.stderr[-2000:]
        cls.dist = site / "dist"
        cls.build = load("dotcoin_build_t", site / "build.py")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_topic_pages_exist_only_with_an_intro_and_enough_lessons(self):
        arts = self.build.load_articles()
        topics = self.build.find_topics(arts)
        for p, lessons in topics.items():
            self.assertGreaterEqual(len(lessons), self.build.TOPIC_MIN)
            page = (self.dist / "topics" / p / "index.html").read_text("utf-8")
            self.assertEqual(page.count("<h1"), 1)
            self.assertIn(f'<link rel="canonical" href="https://dotcoin.me/topics/{p}/">', page)
            for a in lessons:
                self.assertIn(f'href="{a["url"]}"', page)
        for d in (self.dist / "topics").iterdir() if (self.dist / "topics").is_dir() else []:
            self.assertIn(d.name, topics)

    def test_a_lesson_links_to_its_topic_and_its_breadcrumb_goes_through_it(self):
        arts = self.build.load_articles()
        topics = self.build.find_topics(arts)
        a = next(a for a in arts if a["pillar"] in topics)
        page = (self.dist / "learn" / a["slug"] / "index.html").read_text("utf-8")
        self.assertIn(f'<a class="chip" href="/topics/{a["pillar"]}/">', page)
        ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S).group(1))
        crumbs = next(n for n in ld["@graph"] if n["@type"] == "BreadcrumbList")["itemListElement"]
        self.assertEqual([c["item"] for c in crumbs][2], f"https://dotcoin.me/topics/{a['pillar']}/")

    def test_related_lessons_prefer_links_and_the_same_pillar_never_itself(self):
        arts = self.build.load_articles()
        for a in arts:
            rel = self.build.related_of(a, arts)
            self.assertEqual(len(rel), min(3, len(arts) - 1))
            self.assertNotIn(a["slug"], [b["slug"] for b in rel])
            linked = [b for b in arts if b["slug"] != a["slug"] and b["slug"] in a["links_out"]]
            if linked:
                self.assertTrue(any(b["slug"] in a["links_out"] or a["slug"] in b["links_out"] for b in rel), a["slug"])

    def test_the_sitemap_is_valid_and_carries_the_lessons_video(self):
        import xml.etree.ElementTree as ET
        root = ET.parse(self.dist / "sitemap.xml").getroot()
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9", "v": "http://www.google.com/schemas/sitemap-video/1.1"}
        url = next(u for u in root.findall("s:url", ns) if u.find("s:loc", ns).text.endswith(f"/learn/{self.slug}/"))
        v = url.find("v:video", ns)
        self.assertIsNotNone(v)
        self.assertEqual(v.find("v:content_loc", ns).text, f"https://dotcoin.me/media/{self.slug}.mp4")
        self.assertEqual(v.find("v:duration", ns).text, "66")
        for u in root.findall("s:url", ns):
            self.assertRegex(u.find("s:lastmod", ns).text, r"^\d{4}-\d{2}-\d{2}$")

    def test_iso_seconds(self):
        self.assertEqual(self.build.iso_seconds("PT9M33S"), 573)
        self.assertEqual(self.build.iso_seconds("PT1H"), 3600)
        self.assertEqual(self.build.iso_seconds("9:33"), 0)
        self.assertEqual(self.build.iso_seconds(None), 0)


class Ping(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="dotcoin-ping-"))
        os.environ.update(DOTCOIN_CONTENT_WT=str(self.tmp), DOTCOIN_SYNC_HOME=str(self.tmp), DOTCOIN_MEDIA=str(self.tmp))
        self.sync = load("dotcoin_sync_t", HERE / "sync.py")
        self.sync.log = lambda m: None
        self.dist = self.tmp / "dist"
        self.sent: list[list[str]] = []
        self.sync.indexnow = lambda paths: (self.sent.append(list(paths)), "200")[1]
        self.sync.SITE = self.tmp

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def page(self, path: str, main: str, rel: str = "", v: str = "aaaaaaaaaa"):
        f = self.dist / path.lstrip("/") / "index.html"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(f'<html><link href="/a.css?v={v}"><main id="main">{main}<section class="sec sec-rel">{rel}</section>'
                     f'<nav class="pns">{rel}</nav></main><footer>{rel}</footer></html>', "utf-8")

    def sitemap(self, *paths: str):
        (self.dist / "sitemap.xml").write_text("".join(f"<url><loc>https://dotcoin.me{p}</loc></url>" for p in paths))

    def test_only_pages_whose_own_content_changed_are_sent(self):
        self.page("/learn/a/", "A")
        self.page("/learn/b/", "B")
        self.sitemap("/learn/a/", "/learn/b/")
        state: dict = {}
        self.sync.ping_changed(state)
        self.assertEqual(self.sent, [["/learn/a/", "/learn/b/"]])  # the first deploy: all of them
        self.page("/learn/a/", "A", rel="new related cards", v="bbbbbbbbbb")  # related, nav, footer, asset token
        self.page("/learn/b/", "B2")
        self.sync.ping_changed(state)
        self.assertEqual(self.sent[-1], ["/learn/b/"])
        self.sync.ping_changed(state)
        self.assertEqual(len(self.sent), 2)  # nothing changed: nothing sent

    def test_a_refused_ping_is_sent_again_after_the_next_deploy(self):
        self.page("/learn/a/", "A")
        self.sitemap("/learn/a/")
        self.sync.indexnow = lambda paths: (self.sent.append(list(paths)), "429")[1]
        state: dict = {}
        self.sync.ping_changed(state)
        self.sync.indexnow = lambda paths: (self.sent.append(list(paths)), "202")[1]
        self.sync.ping_changed(state)
        self.assertEqual(self.sent, [["/learn/a/"], ["/learn/a/"]])


class Backlog(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="dotcoin-backlog-"))
        self.seo = load("dotcoin_seo_t", HERE / "seo.py")
        self.seo.SITE = self.tmp
        (self.tmp / "dist").mkdir()
        locs = ["/", "/learn/", "/topics/basics/", "/learn/a/", "/learn/b/", "/learn/c/"]
        (self.tmp / "dist" / "sitemap.xml").write_text("".join(f"<loc>https://dotcoin.me{p}</loc>" for p in locs))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_home_and_topics_first_indexed_pages_never(self):
        u = "https://dotcoin.me"
        state = {"inspected": {u + "/": {"indexed": False}, u + "/learn/": {"indexed": True},
                               u + "/learn/a/": {"indexed": False}, u + "/learn/b/": {"indexed": False},
                               u + "/learn/c/": {"indexed": True}},
                 "requests": {"2026-11-30": [{"url": u + "/learn/a/", "result": "requested"}]}}
        self.assertEqual(self.seo.unindexed_backlog(state), ["/", "/topics/basics/", "/learn/b/", "/learn/a/"])

    def test_a_url_is_asked_again_only_after_the_rerequest_window(self):
        today = self.seo.now_utc().date()
        u = "https://dotcoin.me/learn/a/"
        asked: list[str] = []
        self.seo.gsc = lambda task, url, t: (asked.append(url), {"ok": True, "text_md": "URL was added to a priority crawl queue"})[1]
        recent = (today - self.seo.timedelta(days=3)).isoformat()
        old = (today - self.seo.timedelta(days=self.seo.REREQUEST_DAYS + 1)).isoformat()
        state = {"requests": {recent: [{"url": u, "result": "requested"}]}}
        self.seo.request_indexing(["/learn/a/"], state)
        self.assertEqual(asked, [])
        state = {"requests": {old: [{"url": u, "result": "requested"}]}}
        self.seo.request_indexing(["/learn/a/"], state)
        self.assertEqual(asked, [u])


if __name__ == "__main__":
    unittest.main(verbosity=2)

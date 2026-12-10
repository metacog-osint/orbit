"""Subscribable feeds (orbit-2.77): the build writes Atom and JSON Feed files under site/feeds/ with the kit's
builder, from the same items as data/feed.geojson, and the home page links them."""

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

import test_notable as tn  # noqa: E402  (its fixtures: a recorded Luch 5X orbit change)
from tic_doctrine import feeds  # noqa: E402


class Feeds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        store, events = tn.load()
        tn.notable.enrich(events, store, tn.roles(), tn.name_index())
        snap = {"generated_at": tn.AT, "method_version": tn.feed.METHOD, "lanes": {"maneuver": {"status": "ok"}},
                "maneuvers": {"read_at": tn.AT, "attribution": tn.maneuver.ATTRIBUTION, "window_days": 30,
                              "watched": 1, "events": events}, "launches": [], "upcoming": [], "reentries": []}
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(ROOT / "doctrine", tmp / "doctrine")
            shutil.copytree(ROOT / "site_src", tmp / "site_src", ignore=shutil.ignore_patterns("cesium"))
            (tmp / "data").mkdir()
            cls.files = tn.cli.build_site(tmp, snap)
            out = tmp / "site" / "feeds"
            cls.problems = feeds.check_dir(out)
            cls.index = json.loads((out / "index.json").read_text(encoding="utf-8"))
            cls.changes = (out / "changes.xml").read_text(encoding="utf-8")
            cls.items = json.loads((tmp / "site" / "data" / "feed.geojson").read_text(encoding="utf-8"))["features"]
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_every_file_is_valid_and_listed(self):
        self.assertEqual(self.problems, [])
        self.assertIn("feeds/index.json", self.files)
        paths = {f["path"] for f in self.index["feeds"]}
        for p in ("feeds/feed.xml", "feeds/feed.json", "feeds/changes.xml", "feeds/changes.json"):
            self.assertIn(p, paths)
        for kind in tn.cli.FEED_KINDS:      # written even with no item of that kind
            self.assertIn(f"feeds/kind/{kind}.xml", paths)

    def test_the_main_feed_has_every_item_and_changes_has_the_orbit_change(self):
        n = {f["path"]: f["entries"] for f in self.index["feeds"]}
        self.assertEqual(n["feeds/feed.xml"], len(self.items))
        maneuvers = [f for f in self.items if f["properties"]["id"].startswith("orbit:maneuver:")]
        self.assertTrue(maneuvers)
        self.assertEqual(n["feeds/changes.xml"], len(maneuvers))
        self.assertIn("https://orbit.theintelligence.company/feeds/changes.xml", self.changes)

    def test_the_home_page_links_the_feeds(self):
        page = (ROOT / "site_src" / "index.html").read_text(encoding="utf-8")
        self.assertIn('type="application/atom+xml" title="Orbit: new items and level changes" href="feeds/feed.xml"',
                      page)
        self.assertIn('<p class="subscribe">Subscribe:', page)
        for href in ("feeds/feed.xml", "feeds/feed.json", "feeds/changes.xml", "feeds/kind/launch.xml"):
            self.assertIn(f'href="{href}"', page)


if __name__ == "__main__":
    unittest.main()

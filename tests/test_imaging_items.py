"""Imaging feed items (orbit-2.58): one off-map item per place of the imaging lane's file, from the real Kennedy
Space Center catalogue answers read 27 Nov 2026 (tests/fixtures/imaging). Offline."""
import os
import sys
import unittest
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "doctrine", "kit", "python"))
sys.path.append(os.path.join(ROOT, "tests"))
from orbit import feed, imaging  # noqa: E402
from tic_doctrine import contract, registers  # noqa: E402
from test_imaging import FIX, KSC, NOW, _getter  # noqa: E402

GEN = "2026-11-28T06:00:00Z"
BAD_WORDS = ("likely", "probab", "will image", "will be imaged", "target", "tasked", "spy", "surveil")


def lint_errors(f):
    regs = registers.ids(Path(ROOT) / "doctrine")
    return [m for _, sev, m in contract.check(f, regs) if sev == "error"]


def lane_doc():
    cal = imaging.parse_calendar((FIX / "cycles_tail.json").read_bytes())
    doc, _ = imaging.read([KSC], _getter(), cal, NOW, pause=lambda s: None)
    return doc


class Items(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = lane_doc()
        cls.items = feed.imaging_features(cls.doc, GEN)
        cls.p = cls.items[0]["properties"]

    def test_one_off_map_item_per_place(self):
        self.assertEqual(len(self.items), 1)
        self.assertIsNone(self.items[0]["geometry"])
        self.assertEqual(self.p["id"], "orbit:imaging:kennedy")
        self.assertEqual((self.p["kind"], self.p["tier"]), ("observation", "routine"))
        self.assertEqual(self.p["method_version"], "orbit-2.58")

    def test_states_the_newest_scene_of_each_catalogue(self):
        s = self.p["summary"]
        self.assertIn("Landsat 9 2026-11-18 15:55 UTC (scene cloud estimate 97.4%)", s)
        self.assertIn("Sentinel-2C 2026-11-25 16:05 UTC (scene cloud estimate 100%)", s)
        self.assertIn("Sentinel-1D 2026-11-24 23:20 UTC (IW, ascending)", s)
        self.assertEqual(self.p["event_start"], "2026-11-25T16:05:11Z")          # the newest of the three
        self.assertEqual(self.p["data_as_of"], "2026-11-27T18:00:00Z")           # the lane's read

    def test_due_days_from_the_build_day_on(self):
        self.assertIn("2026-12-04 Landsat 9 path 16", self.p["summary"])
        self.assertEqual(self.p["measures"]["landsat_next_due"], "2026-12-04")
        later = feed.imaging_features(self.doc, "2026-12-05T01:00:00Z")
        self.assertEqual(later, [])                                              # read more than 72 h before

    def test_past_due_days_are_dropped(self):
        doc = dict(self.doc, read_at="2026-12-05T18:00:00Z")
        f = feed.imaging_features(doc, "2026-12-06T06:00:00Z")[0]["properties"]
        self.assertNotIn("2026-12-04", f["summary"])
        self.assertNotIn("2026-12-05 Landsat", f["summary"])
        self.assertEqual(f["measures"]["landsat_next_due"], "2026-12-12")
        self.assertTrue(f["title"].endswith("Landsat next due 2026-12-12"))

    def test_data_as_of_never_after_published_at(self):
        doc = dict(self.doc, read_at="2026-11-28T07:00:00Z")                      # read after the snapshot time
        f = feed.imaging_features(doc, GEN)[0]["properties"]
        self.assertEqual(f["published_at"], GEN)
        self.assertEqual(f["data_as_of"], GEN)
        self.assertEqual(lint_errors(feed.imaging_features(doc, GEN)[0]), [])

    def test_never_claims(self):
        text = (self.p["title"] + " " + self.p["summary"]).lower()
        self.assertIn("say nothing about imaging outside these catalogues", text)
        self.assertIn("not a promise of a scene", text)
        self.assertIn("sentinel planned dates are not given", text)
        for bad in BAD_WORDS:
            self.assertNotIn(bad, text)

    def test_sources_and_credit(self):
        ids = [s["id"] for s in self.p["sources"]]
        self.assertEqual(ids, ["usgs-landsatlook-stac", "cdse-stac"])
        self.assertIn("Copernicus Sentinel data 2026", self.p["sources"][1]["licence"])

    def test_lint(self):
        self.assertEqual(lint_errors(self.items[0]), [])

    def test_none_listed(self):
        doc = lane_doc()
        doc["places"][0]["sentinel1"]["last_acquired"] = None
        f = feed.imaging_features(doc, GEN)[0]["properties"]
        self.assertIn("Sentinel-1: none listed", f["summary"])

    def test_unknown_due_says_why(self):
        doc = lane_doc()
        doc["places"][0]["landsat"]["next"] = {"status": "unknown", "why": "a scene read does not match the calendar"}
        f = feed.imaging_features(doc, GEN)[0]["properties"]
        self.assertIn("Landsat next due: unknown (a scene read does not match the calendar)", f["summary"])
        self.assertIsNone(f["measures"]["landsat_next_due"])


class Feed(unittest.TestCase):
    def test_build_feed_adds_items_and_credit(self):
        snap = {"generated_at": GEN, "lanes": {"imaging": {"status": "ok", "fetched_at": "2026-11-27T18:00:00Z"}}}
        doc = feed.build_feed(snap, lane_doc())
        ids = [f["properties"]["id"] for f in doc["features"]]
        self.assertIn("orbit:imaging:kennedy", ids)
        self.assertIn("Copernicus Sentinel data 2026", doc["attribution"])
        self.assertIn("Legal Notice on the use of Copernicus Sentinel Data", doc["licence"])
        self.assertEqual(doc["health"]["usgs-landsatlook-stac"]["state"], "up")
        self.assertEqual(doc["health"]["cdse-stac"]["lane"], "imaging")

    def test_no_lane_file_no_items(self):
        doc = feed.build_feed({"generated_at": GEN})
        self.assertFalse(any(f["properties"]["id"].startswith("orbit:imaging:") for f in doc["features"]))
        self.assertNotIn("Copernicus", doc["attribution"])


if __name__ == "__main__":
    unittest.main()

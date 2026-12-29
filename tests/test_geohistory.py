"""The element-set history of each object near GEO (orbit/geohistory.py): nothing dropped or invented, one file per last two digits
and year, the same numbers as the GEO page, and the object page that draws them."""
import gzip
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from orbit import geo_region, geohistory as H, maneuver  # noqa: E402


def row(norad, epoch, n=1.00271234, ma=154.0441, **kw):
    r = dict(norad=norad, epoch=epoch, n=n, e=0.00070698, i=0.0512, raan=80.2401, argp=201.3702, M=ma, bstar=0.0, ndot=0.0, nddot=0.0,
             elset=999, rev=1) | kw
    return [r[c] for c in geo_region.COLS]


class History(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.rel, self.site = Path(self.tmp.name) / "rel", Path(self.tmp.name) / "site"
        self.rel.mkdir()

    def month(self, month, *rows):
        with gzip.open(self.rel / f"geo-elements-{month}.json.gz", "wt", encoding="utf-8") as f:
            json.dump({"schema": "orbit-geo-elements/1", "cols": geo_region.COLS, "rows": list(rows)}, f)

    def read(self, rel):
        return json.loads((self.site / H.FOLDER / rel).read_text(encoding="utf-8"))

    def test_one_file_per_last_two_digits_and_year(self):
        self.month("2026-11", row(28241, "2026-11-30T23:59:59.900000"), row(41, "2026-11-02T00:00:00"))
        self.month("2026-12", row(28241, "2026-12-02T01:00:00"), row(28241, "2026-12-01T01:00:00"), row(400, "2026-12-01T00:00:00"))
        self.month("2027-01", row(28241, "2027-01-01T00:00:00"))
        ix = H.write(self.rel, self.site)
        files = sorted(p.relative_to(self.site / H.FOLDER).as_posix() for p in (self.site / H.FOLDER).rglob("*.json"))
        self.assertEqual(files, ["2026/00.json", "2026/41.json", "2027/41.json", "index.json"])
        doc = self.read("2026/41.json")
        self.assertEqual((doc["schema"], doc["year"], doc["cols"], sorted(doc["objects"])), (H.SCHEMA, 2026, H.COLS, ["28241", "41"]))
        self.assertEqual([r[0] for r in doc["objects"]["28241"]], ["2026-11-30T23:59:59", "2026-12-01T01:00:00", "2026-12-02T01:00:00"])
        self.assertEqual(ix["objects"], {"41": {"2026": 1}, "400": {"2026": 1}, "28241": {"2026": 3, "2027": 1}})
        self.assertEqual((ix["sets"], ix["years"], ix["first_epoch"], ix["newest_epoch"]),
                         (6, ["2026", "2027"], "2026-11-02T00:00:00Z", "2027-01-01T00:00:00Z"))
        self.assertEqual(self.read("index.json"), ix)

    def test_longitude_and_drift_are_the_one_formula_on_the_unrounded_set(self):
        epoch = "2026-12-01T01:00:00.987654"
        self.month("2026-12", row(5, epoch))
        H.write(self.rel, self.site)
        got = dict(zip(H.COLS, self.read("2026/05.json")["objects"]["5"][0]))
        want = maneuver.geo_position([epoch, 1.00271234, 0.00070698, 0.0512, 80.2401, 201.3702, 154.0441])
        self.assertEqual((got["lon"], got["drift_deg_day"]), (want["lon"], want["drift_deg_day"]))
        self.assertEqual((got["epoch"], got["n"], got["e"], got["M"]), ("2026-12-01T01:00:00", 1.00271234, 0.000707, 154.0441))

    def test_a_repeated_epoch_keeps_the_last_and_a_missing_number_leaves_the_set_out(self):
        self.month("2026-12", row(5, "2026-12-01T00:00:00", ma=1.0), row(5, "2026-12-01T00:00:00", ma=2.0),
                   row(5, "2026-12-02T00:00:00", ma=None))
        self.assertEqual(H.write(self.rel, self.site)["objects"], {"5": {"2026": 1}})
        self.assertEqual(self.read("2026/05.json")["objects"]["5"][0][6], 2.0)

    def test_the_same_months_give_the_same_bytes(self):
        self.month("2026-12", row(5, "2026-12-01T00:00:00"), row(105, "2026-12-01T00:00:00"))
        H.write(self.rel, self.site)
        first = (self.site / H.FOLDER / "2026/05.json").read_bytes()
        self.month("2027-01", row(5, "2027-01-01T00:00:00"))
        H.write(self.rel, self.site)
        self.assertEqual((self.site / H.FOLDER / "2026/05.json").read_bytes(), first)

    def test_an_unreadable_month_leaves_no_files(self):
        self.month("2026-11", row(5, "2026-11-01T00:00:00"))
        H.write(self.rel, self.site)
        (self.rel / "geo-elements-2026-12.json.gz").write_bytes(b"cut short")
        with self.assertRaises(OSError):
            H.write(self.rel, self.site)
        self.assertFalse((self.site / H.FOLDER).exists())
        sys.path.insert(0, str(ROOT / "tools"))
        import geo_page
        self.assertIsNone(geo_page.add_history(str(self.rel), str(self.site)))   # a warning, and the deploy goes on


class Page(unittest.TestCase):
    def test_the_object_page_reads_these_files(self):
        html = (ROOT / "site_src" / "object.html").read_text(encoding="utf-8")
        js = (ROOT / "site_src" / "objhist.js").read_text(encoding="utf-8")
        self.assertIn('<section class="card" id="obj-hist-card" hidden>', html)
        self.assertLess(html.index('src="object.js"'), html.index('src="objhist.js"'))   # object.js listens before it speaks
        self.assertIn('"data/history/geo/index.json"', js)
        for col in ("epoch", "n", "e", "i", "lon", "drift_deg_day"):
            self.assertIn(col, H.COLS)
            self.assertIn(f"r[c.{col}]", js)
        self.assertNotIn("innerHTML", js)


if __name__ == "__main__":
    unittest.main()

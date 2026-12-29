"""Neighbours of a new object (orbit/neighbours.py, ideas#1015) and sun-synchronous node times (orbit/sso.py,
ideas#1016). Offline: a 41-row cut of CelesTrak's active group read 10 Dec 2026 and the paths lane's sets for two
launches of that day's run."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from orbit import neighbours as nb, sso  # noqa: E402

ACTIVE = json.loads((ROOT / "tests" / "fixtures" / "celestrak_active_cut_20261210.json").read_text(encoding="utf-8"))
SETS = json.loads((ROOT / "tests" / "fixtures" / "celestrak_last30_cut_20261210.json").read_text(encoding="utf-8"))


def by_name(prefix):
    return [e for e in nb.active_index(ACTIVE) if e["name"].startswith(prefix)][0]


class Geometry(unittest.TestCase):
    def test_secular_rates_match_sgp4(self):
        # sgp4 2.27 (WGS-72) Satrec.nodedot, mdot, argpdot for the same set, in degrees a day
        s = nb.secular(14.30, 0.0001, 98.57)
        self.assertAlmostEqual(s["nodedot"], 0.984338, places=5)
        self.assertAlmostEqual(s["mdot"], 5147.9983, places=3)
        self.assertAlmostEqual(s["argpdot"], -2.93824, places=4)
        s = nb.secular(15.5, 0.0005, 53.0)
        self.assertAlmostEqual(s["nodedot"], -4.805676, places=5)

    def test_node_local_times_of_known_missions(self):
        # Sentinel-2 flies a 10:30 descending node, NOAA-20 a 13:30 ascending node, Landsat 9 10:00 +- 15 min.
        for name, key, want, tol in (("SENTINEL-2C", "ltdn", 10.5, 0.05), ("NOAA 20", "ltan", 13.5, 0.1),
                                     ("LANDSAT 9", "ltdn", 10.0, 0.25)):
            e = by_name(name)
            lt = nb.node_local_time(e["raan"], nb.parse_epoch(e["epoch"]))
            self.assertAlmostEqual(lt[key], want, delta=tol, msg=name)
            self.assertTrue(nb.is_sun_sync(e), name)
        self.assertFalse(nb.is_sun_sync(by_name("YAOGAN-43 01A")))  # 35 degrees

    def test_families_from_names(self):
        for name, fam in (("YAOGAN-43 03A", "YAOGAN-43"), ("STARLINK-1234", "STARLINK"), ("SENTINEL-2A", "SENTINEL-2"),
                          ("ZIYUAN 3-02 (ZY 3-02)", "ZIYUAN 3"), ("HULIANWANG DIGUI-241", "HULIANWANG DIGUI"),
                          ("JILIN-1 GAOFEN 03D19", "JILIN-1 GAOFEN"), ("YAOGAN-49 01 OBJECT B", "YAOGAN-49"),
                          ("NOAA 20 (JPSS-1)", "NOAA"), ("2026-257A", "")):
            self.assertEqual(nb.family(name), fam, name)


class Neighbours(unittest.TestCase):
    def setUp(self):
        self.doc = nb.public(SETS, ACTIVE)

    def test_a_new_object_in_a_plane_of_earlier_unnamed_objects(self):
        r = self.doc["objects"]["101522"]  # 2026-270A, 535 km, 11:00 descending node
        self.assertTrue(r["sso"])
        self.assertAlmostEqual(r["ltdn"], 11.0, delta=0.02)
        fams = {g["family"]: g["count"] for g in r["groups"]}
        self.assertEqual(fams.get("unnamed, launch 2026-168"), 9)
        self.assertFalse(any(x["name"].startswith("2026-270") for x in r["list"]))  # its own launch left out
        for x in r["list"]:
            self.assertLessEqual(abs(x["dh_km"]), nb.TOL_H)
            self.assertLessEqual(abs(x["dnode"]) * 4, nb.TOL_LT)
            self.assertLessEqual(abs(x["phase"]), 180)
        self.assertGreaterEqual(r["in_plane"], r["neighbours"])

    def test_a_replacement_finds_its_family(self):
        # Leave-launch-out: Sentinel-2C against the others finds Sentinel-2A and 2B in its plane and at its height.
        e = by_name("SENTINEL-2C")
        r = nb.neighbours(e, nb.active_index(ACTIVE), exclude_launch=e["cospar"][:8])
        self.assertEqual(r["groups"][0]["family"], "SENTINEL-2")

    def test_alone_in_its_plane(self):
        r = self.doc["objects"]["101577"]  # 2026-276A, 53.5 degrees: nothing of the cut in its plane
        self.assertEqual((r["in_plane"], r["neighbours"], r["groups"]), (0, 0, []))

    def test_without_files_it_says_so(self):
        self.assertEqual(nb.public(None, ACTIVE)["objects"], {})
        self.assertIn("note", nb.public(SETS, None))


class SunSync(unittest.TestCase):
    def test_rows_and_family_median(self):
        doc = sso.build(ACTIVE, None, {})
        rows = {r[1]: dict(zip(doc["fields"], r)) for r in doc["rows"]}
        s2 = rows["SENTINEL-2C"]
        self.assertEqual((s2["family"], s2["family_n"], s2["trend_basis"]), ("SENTINEL-2", 3, "set"))
        self.assertIsNotNone(s2["family_median_h_km"])
        self.assertLess(abs(s2["drift_min_yr"]), 5)
        self.assertNotIn("YAOGAN-43 01A", rows)

    def test_trend_from_daily_sets_after_a_week(self):
        hist = None
        doc = json.loads(json.dumps(ACTIVE))
        i_n = doc["fields"].index("n")
        i_ep = doc["fields"].index("epoch")
        i_raan = doc["fields"].index("raan")
        base_raan = [r for r in doc["rows"] if r[1] == "SENTINEL-2C"][0][i_raan]
        for day in range(8):  # a satellite losing height: mean motion up a little each day
            for r in doc["rows"]:
                r[i_ep] = f"2026-12-{10 + day:02d}T00:00:00.000"
                if r[1] == "SENTINEL-2C":
                    r[i_n] = 14.30815 + day * 0.0001
                    r[i_raan] = (base_raan + nb.SUN_RATE * day) % 360  # a node that keeps pace with the Sun
            doc["read_at"] = f"2026-12-{10 + day:02d}T00:05:00Z"
            hist = sso.update_history(hist, doc)
            if day == 5:
                row = [x for x in sso.build(doc, hist, {})["rows"] if x[1] == "SENTINEL-2C"][0]
                self.assertEqual(row[sso.FIELDS.index("trend_basis")], "set")
        row = dict(zip(sso.FIELDS, [x for x in sso.build(doc, hist, {})["rows"] if x[1] == "SENTINEL-2C"][0]))
        self.assertEqual((row["trend_basis"], row["trend_sets"], row["trend_days"]), ("daily", 8, 7.0))
        self.assertLess(row["trend_m_day"], -20)
        self.assertTrue(row["status"].startswith("node time held within 1 min over 7 days"), row["status"])
        self.assertIn("losing", row["status"])  # 0.0001 rev/day a day near 786 km is about 33 m a day
        self.assertLessEqual(max(len(v) for v in hist["objects"].values()), sso.HISTORY_KEEP)

    def test_status_names_a_drift_and_its_direction(self):
        """orbit-2.81: a node gaining 0.1 deg a day on the Sun reads as drifting later; the words stay about the orbit."""
        pts = [[f"2026-12-{10 + d:02d}T00:00:00", 14.30815, (100.0 + (nb.SUN_RATE + 0.1) * d) % 360] for d in range(8)]
        st = sso.status(pts, 0.0001, 98.6)
        self.assertTrue(st.startswith("node time drifting 146 min a year later (measured over 7 days)"), st)
        self.assertIn("height held", st)
        self.assertIsNone(sso.status(pts[:6], 0.0001, 98.6))   # fewer than 7 daily sets: no status
        for word in ("operational", "dead", "abandoned", "working"):
            self.assertNotIn(word, st)

    def test_design_life_needs_its_source(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "design-life.yml"
            p.write_text("- norad: 60989\n  name: SENTINEL-2C\n  years: 7.25\n  source: ESA\n"
                         "  url: https://example.org/s2\n  read: 2026-12-10\n  says: nominal lifetime\n", encoding="utf-8")
            self.assertEqual(sso.load_design_life(p)["60989"]["years"], 7.25)
            p.write_text("- norad: 60989\n  name: SENTINEL-2C\n  years: 7.25\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                sso.load_design_life(p)
        self.assertIsInstance(sso.load_design_life(), dict)  # the reviewed file reads


if __name__ == "__main__":
    unittest.main()

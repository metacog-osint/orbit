"""orbit/examples.py: the Sources page's worked examples, on made-up element sets and a made-up listed change."""
import math
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from orbit import examples, maneuver  # noqa: E402

FIELDS = ["norad", "name", "cospar", "group", "cc", "type", "launch", "cls", "con", "epoch", "n", "e", "i", "raan",
          "argp", "ma", "bstar", "ndot"]


def row(norad, name, epoch, n, e, i, raan):
    return [norad, name, "", "", "", "P", "", "", None, epoch, n, e, i, raan, 0.0, 0.0, 0.0, 0.0]


SATS = {"read_at": "2026-12-10T00:01:16Z", "fields": FIELDS, "rows": [
    row(49260, "LANDSAT 9", "2026-12-09T10:36:07.171", 14.57108684, 0.0001079, 98.21, 51.3112),
    row(2866, "OLD ONE", "2026-12-09T08:14:55", 1.09425291, 0.001, 3.0, 10.0),        # 2,400 km below: not the belt
    row(43446, "DRIFTER", "2026-12-09T05:25:24", 1.02123167, 0.0002, 0.1, 80.0),
    row(1, "STALE", "2026-11-01T00:00:00", 1.0300, 0.0002, 0.1, 80.0),                  # set too old
]}
EVENT = {"norad": 55841, "name": "LUCH (OLYMP) 2", "gcat_name": "Luch-5Kh No. 3", "regime": "GEO",
         "from": "2026-11-30T13:18:33Z", "to": "2026-12-09T16:10:37Z", "dv_ms": 13.508, "dv_sma_ms": 13.428,
         "da_km": -371.83, "dominant": "in-track", "di_deg": 0.0016,
         "elements": {"epoch": "2026-12-10T16:07:22Z", "n": 1.00270863, "e": 7.78e-05, "i": 0.0126, "raan": 194.78}}
SNAP = {"generated_at": "2026-12-10T23:30:24Z", "maneuvers": {"events": [EVENT]}}


class NodeTime(unittest.TestCase):
    def test_landsat_9_descending_node_near_ten(self):
        n = examples.node_time(SATS)
        self.assertEqual(n["norad"], 49260)
        t = datetime(2026, 12, 9, 10, 36, 7, 171000, tzinfo=timezone.utc)
        self.assertAlmostEqual(n["gmst"], round(maneuver._gmst_deg(t), 3), places=3)
        self.assertAlmostEqual(n["node_lon"], round(maneuver._wrap180(51.3112 - maneuver._gmst_deg(t)), 3), places=3)
        self.assertAlmostEqual(n["lmt_h"], (n["ut_h"] + n["node_lon"] / 15) % 24, places=3)
        self.assertLess(abs(n["descending_h"] - 10.0), 0.25)         # USGS: 10:00 +- 15 min
        self.assertEqual(n["lmt"], "22:12")

    def test_another_polar_orbit_without_landsat_and_none_without_sets(self):
        sats = dict(SATS, rows=[row(9, "SSO", "2026-12-09T00:00:00", 15.0, 0.001, 97.5, 100.0)])
        self.assertEqual(examples.node_time(sats)["norad"], 9)
        self.assertIsNone(examples.node_time(None))


class Manoeuvre(unittest.TestCase):
    def test_v_da_over_2a_close_to_the_listed_size(self):
        m = examples.manoeuvre(SNAP)
        a = examples.a_km(EVENT["elements"]["n"]) + 371.83 / 2
        self.assertAlmostEqual(m["a_km"], round(a, 1), places=1)
        self.assertAlmostEqual(m["dv_sma_ms"], round(math.sqrt(examples.MU / a) * 1000 * 371.83 / (2 * a), 2), places=2)
        self.assertLess(abs(m["dv_sma_ms"] - m["listed_dv_sma_ms"]), 0.2)
        self.assertIsNone(examples.manoeuvre({}))


class Drift(unittest.TestCase):
    def test_drifting_belt_object_from_the_sets(self):
        d = examples.drift(SNAP, SATS)     # the listed change has stopped drifting (0.01 deg a day)
        self.assertEqual((d["norad"], d["direction"]), (43446, "east"))
        self.assertAlmostEqual(d["drift_deg_day"], 6.665, places=3)
        self.assertAlmostEqual(d["from_n_deg_day"], (1.02123167 - maneuver.SIDEREAL_REV_DAY) * 360, places=4)
        self.assertAlmostEqual(d["from_n_deg_day"] + d["turn_deg_day"], d["drift_deg_day"], delta=0.0006)
        self.assertAlmostEqual(examples.GEO_A, 42164.2, delta=0.5)
        self.assertLess(d["dh_km"], 0)

    def test_listed_change_first_when_it_drifts(self):
        ev = dict(EVENT, elements=dict(EVENT["elements"], n=1.0100))
        d = examples.drift({"generated_at": SNAP["generated_at"], "maneuvers": {"events": [ev]}}, SATS)
        self.assertEqual((d["norad"], d["from"]), (55841, "a listed orbit change"))

    def test_build_keeps_read_times(self):
        doc = examples.build(SNAP, SATS)
        self.assertEqual((doc["schema"], doc["sats_read_at"]), ("orbit-examples/1", "2026-12-10T00:01:16Z"))
        self.assertIsNone(examples.build({}, None)["drift"])


if __name__ == "__main__":
    unittest.main()

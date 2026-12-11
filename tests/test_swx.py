"""The space weather reader (orbit/swx.py): Noisefloor's contract nf-swx/1, storm windows and the storm mark.

Fixtures: `nf_swx_*` are the contract as Noisefloor's own writer builds it from NOAA's files of 11 Dec 2026;
`noaa_dgd_2024Q*.txt` are NOAA SWPC's archived Daily Geomagnetic Data for April to December 2024 (US Government
work). The back test on stored Space-Track sets runs only where the case file is present (never committed)."""
import json
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from orbit import swx  # noqa: E402

FIX = ROOT / "tests" / "fixtures"
NOW = datetime(2026, 12, 11, 2, 0, tzinfo=timezone.utc)


def load(name):
    return json.loads((FIX / name).read_text(encoding="utf-8"))


def kp_2024():
    return [r for q in ("Q2", "Q3", "Q4")
            for r in swx.kp_from_dgd((FIX / f"noaa_dgd_2024{q}.txt").read_text(encoding="utf-8"))]


class Scale(unittest.TestCase):
    def test_g_level_follows_noaa_table(self):
        got = [swx.g_level(k) for k in (0, 4.33, 4.67, 5.33, 5.67, 6.67, 7.67, 8.67, 9.0)]
        self.assertEqual(got, [0, 0, 1, 1, 2, 3, 4, 4, 5])  # a 9- is G4, as NOAA's table says
        self.assertIsNone(swx.g_level(None))
        self.assertIsNone(swx.g_level(12))


class Reader(unittest.TestCase):
    def setUp(self):
        self.doc = load("nf_swx_current_20261211.json")

    def test_reads_the_contract(self):
        r = swx.read_current(self.doc, NOW)
        self.assertEqual(r["contract"], "nf-swx/1")
        self.assertTrue(r["current"])
        self.assertEqual(r["g"]["now"], 0)
        self.assertEqual(len(r["kp_3h"]), 57)
        self.assertEqual(r["kp_3h"][-1], {"t": "2026-12-11T00:00:00Z", "kp": 1.67, "status": "estimated"})
        self.assertTrue(all(x["status"] == "forecast" for x in r["kp_forecast"]))
        self.assertEqual(r["ap"]["2026-12-09"], {"ap": 7.0, "status": "observed"})
        self.assertNotIn("2026-12-12", r["ap"])  # NOAA's forecast days are not history
        self.assertEqual(sorted(r["f107"])[-1], "2026-12-10")
        self.assertTrue(all(60 < v < 400 for v in r["f107"].values()))
        self.assertEqual(r["particles"]["electrons_2mev"]["value"], 590.0)
        self.assertEqual(r["particles"]["electrons_alert_pfu"], 1000)
        self.assertEqual(r["particles"]["protons_10mev"]["satellite"], "GOES-18")
        self.assertIn("NOAA", r["spacecraft_line"])

    def test_an_old_file_is_no_current_reading(self):
        late = swx.read_current(self.doc, NOW + timedelta(hours=4))
        self.assertFalse(late["current"])
        self.assertEqual(len(late["kp_3h"]), 57)  # past values stay facts
        stale = json.loads(json.dumps(self.doc))
        for f in stale["sources"][0]["feeds"]:
            if f["name"] == "kp":
                f["stale"] = True
        self.assertFalse(swx.read_current(stale, NOW)["current"])

    def test_missing_keys_and_wrong_contract(self):
        r = swx.read_current({"contract": "nf-swx/1"}, NOW)
        self.assertFalse(r["current"])
        self.assertEqual((r["kp_3h"], r["ap"], r["particles"]["electrons_2mev"]), ([], {}, None))
        with self.assertRaises(ValueError):
            swx.read_current({"contract": "other/1"}, NOW)
        with self.assertRaises(ValueError):
            swx.read_current([], NOW)

    def test_history_keeps_observed_and_never_stores_forecasts(self):
        r = swx.read_current(self.doc, NOW)
        store = swx.merge_history({}, r)
        self.assertEqual(len(store["kp_3h"]), 57)
        self.assertNotIn(r["kp_forecast"][-1]["t"], store["kp_3h"])
        t = r["kp_3h"][0]["t"]
        again = {"kp_3h": [{"t": t, "kp": 9.0, "status": "estimated"}], "ap": {"2026-12-09": {"ap": 99, "status": "estimated"}}}
        swx.merge_history(store, again)
        self.assertEqual(store["kp_3h"][t], [r["kp_3h"][0]["kp"], "observed"])
        self.assertEqual(store["ap"]["2026-12-09"]["ap"], 7.0)

    def test_day_file_and_missing_days(self):
        day = swx.read_day(load("nf_swx_day_20261210.json"))
        self.assertEqual(len(day["kp_3h"]), 8)
        self.assertEqual(list(day["f107"]), ["2026-12-10"])
        store = swx.merge_history({}, day)
        need = swx.missing_days(store, load("nf_swx_index_20261211.json"), NOW)
        self.assertEqual(len(need), swx.DAY_READS)
        self.assertNotIn("2026-12-10", need)  # held in full
        self.assertNotIn("2026-12-11", need)  # today comes from current.json
        self.assertEqual(need, sorted(need, reverse=True))


class Storms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kp = kp_2024()
        cls.windows = swx.storm_windows(cls.kp)

    def test_the_storms_of_2024(self):
        by = {w["from"][:10]: w for w in self.windows if w["g"] >= 4}
        self.assertEqual(sorted(by), ["2024-05-10", "2024-06-28", "2024-08-11", "2024-09-17", "2024-10-10"])
        may = by["2024-05-10"]
        self.assertEqual((may["g"], may["kp_max"], may["from"], may["to"]),
                         (5, 9.0, "2024-05-10T15:00:00Z", "2024-05-12T06:00:00Z"))
        self.assertEqual((by["2024-10-10"]["g"], by["2024-10-10"]["kp_max"]), (4, 8.67))

    def test_forecast_values_never_make_a_window(self):
        rows = [{"t": "2026-12-12T00:00:00Z", "kp": 8.0, "status": "forecast"}]
        self.assertEqual(swx.storm_windows(rows), [])

    def test_mark_is_for_low_orbit_inside_the_drag_span(self):
        ev = lambda a, b, reg="LEO": {"from": a, "to": b, "regime": reg}  # noqa: E731
        inside = ev("2024-05-10T22:07:41Z", "2024-05-11T13:27:21Z")
        tail = ev("2024-05-12T20:00:00Z", "2024-05-13T02:00:00Z")      # within 24 h of the window's end
        after = ev("2024-05-14T12:00:00Z", "2024-05-14T20:00:00Z")
        geo = ev("2024-05-10T22:00:00Z", "2024-05-11T13:00:00Z", "GEO")
        g1 = ev("2024-06-15T12:00:00Z", "2024-06-15T15:00:00Z")        # a G1 window: below MARK_G
        evs = [inside, tail, after, geo, g1]
        self.assertEqual(swx.mark_events(evs, self.kp), 2)
        self.assertEqual(inside["storm"]["g"], 5)
        self.assertEqual(tail["storm"]["from"], "2024-05-10T15:00:00Z")
        self.assertNotIn("storm", after)
        self.assertTrue(after["storm_checked"])
        self.assertNotIn("storm", geo)
        self.assertNotIn("storm_checked", geo)
        self.assertNotIn("storm", g1)

    def test_no_kp_for_the_span_is_not_no_storm(self):
        e = {"from": "2026-11-01T00:00:00Z", "to": "2026-11-01T09:00:00Z", "regime": "LEO"}
        swx.mark_events([e], self.kp)
        self.assertFalse(e["storm_checked"])
        self.assertNotIn("storm", e)

    def test_at_a_time(self):
        got = swx.at(self.kp, "2024-05-11T01:30:00Z")
        self.assertEqual((got["t"], got["kp"], got["g"]), ("2024-05-11T00:00:00Z", 9.0, 5))
        self.assertIsNone(swx.at(self.kp, "2026-01-01T00:00:00Z"))


class BackTest(unittest.TestCase):
    """Pins docs/validation/storm-mark.md where the stored case is present."""

    def test_storms_of_2024(self):
        import importlib.util  # tools/ is not on the path: tools/orbit.py would hide the orbit package
        spec = importlib.util.spec_from_file_location("storm_test", ROOT / "tools" / "storm_test.py")
        storm_test = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(storm_test)
        res = storm_test.run()
        if res is None:
            self.skipTest("case_storms_2024.json.gz not here (never committed)")
        self.assertEqual(res["windows_by_g"], {1: 19, 2: 6, 3: 6, 4: 4, 5: 1})
        g = res["grid"]["g3_t24"]
        self.assertEqual((g["passive"]["listed"], g["passive"]["marked"]), (8, 5))
        self.assertEqual((g["flown"]["listed"], g["flown"]["marked"]), (44, 4))
        self.assertEqual(g["share_of_time"], 0.091)
        self.assertEqual(res["drag_ratio_by_g"][5]["min"] >= 1.5, True)
        hst = next(o for o in res["objects"] if o["norad"] == 20580)
        self.assertEqual([e["storm"]["g"] for e in hst["events"]], [3, 4, 4])


if __name__ == "__main__":
    unittest.main()

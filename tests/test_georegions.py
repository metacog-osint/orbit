"""Offline checks for the GEO belt by region (orbit/georegions.py, orbit-2.111). Standard library only."""
import json
import sys
import unittest
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "tests")]
from orbit import beltmoves as B, brief, georegions as R  # noqa: E402
from test_belt_moves import NOW, rows  # noqa: E402

OWNERS = {"PRC": "China", "AB": "Arab Satellite Communications Organization", "US": "United States"}


def made(sats, roles=None, inactive=(), countries=None, now=NOW):
    """The file from {norad: element sets}: the list of moves is worked out by its own rule, as the page's build does."""
    objs = [{"norad": n, "name": f"SAT {n}", "owner": "PRC", "active": n not in inactive, **s[-1]} for n, s in sats.items()]
    roles = roles or {}
    moves = B.build(objs, sats, roles, {}, {int(k) for k in roles}, now)
    return R.build(objs, sats, moves, roles, countries or {}, OWNERS, now, "2026-12-28T03:16Z", "2026-12-28")


def change(doc, region, period):
    return {k: [x["norad"] for x in v] for k, v in doc["regions"][region]["change"][period].items() if v}


def spread():
    """One satellite of each kind, for the tests here and the contract test."""
    return made({1: rows([0] * 40, start=45.0),                       # holds over the Middle East, Europe and Africa
                 2: rows([0] * 20 + [100] * 12, start=65.5),          # leaves 65.5 E for the west: into the Middle East, then on
                 3: rows([0] * 10 + [200] * 25, start=68.0),          # passes the Middle East from east to west
                 4: rows([40] * 30, start=100.0, last=NOW - timedelta(days=5)),   # drifting, no set for five days
                 5: rows([0] * 40, start=46.0)},                      # not on the active list
                roles={"1": "inspection"}, inactive={5}, countries={1: "US"})


class Now(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = spread()

    def test_counts_agree_with_the_satellites(self):
        d = self.doc
        for key, r in d["regions"].items():
            n, w, e = r["now"], *r["longitude"]
            here = [s for s in d["satellites"].values() if key in s["regions"] and s["state"] != "last_seen"]
            self.assertEqual(n["count"], len(here))
            self.assertEqual(n["count"], n["holding"] + n["drifting"])
            self.assertEqual(sorted(i for c in n["by_country"] for i in c["satellites"]), sorted(s["norad"] for s in here))
            self.assertTrue(all(c["count"] == len(c["satellites"]) for c in n["by_country"] + n["by_role"]))
            for s in here:
                self.assertTrue(any(w <= s["lon"] + turn <= e for turn in (-360, 0, 360)))

    def test_regions_are_the_brief_files(self):
        self.assertEqual({k: r["longitude"] for k, r in self.doc["regions"].items()}, {k: r["longitude"] for k, r in brief.REGIONS.items()})
        for lon in (-179.0, -30.0, 10.0, 60.0, 175.0):
            self.assertEqual(brief.over(lon), [x["region"] for x in brief._regions(lon=lon)])
        self.assertEqual(brief.over(-175.0), ["indo-pacific"])            # its arc runs past 180
        self.assertEqual({k: p["days"] for k, p in self.doc["periods"].items()}, brief.PERIODS)

    def test_who_is_counted(self):
        me = self.doc["regions"]["middle-east"]["now"]
        self.assertEqual([(c["country"], c["name"], c["satellites"]) for c in me["by_country"] if 1 in c["satellites"]], [("US", "United States", [1])])
        self.assertEqual(me["by_role"], [{"role": "inspection", "count": 1, "satellites": [1]}])
        self.assertEqual(me["not_active"], {"holding": 1, "drifting": 0})  # counted, never named
        self.assertNotIn("5", self.doc["satellites"])
        far = self.doc["regions"]["indo-pacific"]["now"]
        self.assertEqual((far["last_seen"], far["count"]), ([4], 0))       # it was drifting, so its place now is unknown

    def test_names(self):
        self.assertEqual(R.owner_name("I-ARAB", OWNERS), OWNERS["AB"])
        self.assertEqual((R.owner_name("GB", {}), R.owner_name("I-NEW", {}), R.owner_name("?", {})), ("United Kingdom", "I-NEW", "Owner not given"))
        self.assertEqual((R.arc([60, 190]), R.arc([-30, 60])), ("60°E to 170°W", "30°W to 60°E"))

    def test_words(self):
        d = self.doc
        self.assertIn("does not say what the satellite covers", d["reading"]["over"])
        said = json.dumps([d["regions"], d["limits"]], ensure_ascii=False).lower()
        for word in ("covers", "serves", "coverage", "footprint", "[["):
            self.assertNotIn(word, said)
        self.assertRegex(d["regions"]["middle-east"]["text"], r"^On 28 Dec 2026, \d+ active or listed satellites were above longitudes 25°E to 65°E: ")
        self.assertIn("no active or listed satellite was above", d["regions"]["americas"]["text"])


class Change(unittest.TestCase):
    def test_moves(self):
        d = spread()
        got = change(d, "middle-east", "30d")
        self.assertEqual((got["came_in"], got["passed_through"]), ([2], [3]))
        self.assertEqual(change(d, "indo-pacific", "30d")["left"], [2, 3])
        x = d["regions"]["middle-east"]["change"]["30d"]["came_in"][0]
        self.assertTrue(x["between"][0] < x["between"][1] and x["from"]["lon"] > 65 > x["to"]["lon"] and x["moved_deg"] < -10)
        self.assertRegex(x["text"], r"^SAT 2 \(China\) came in over longitudes 25°E to 65°E between .+ 2026 and .+ 2026\. It was raised ")
        self.assertFalse(x["may_be_earlier"] or x["late"] or x["stale"])

    def test_only_the_list_of_moves_gives_an_arrival(self):
        """A satellite that creeps over an edge, with no step the list can see, changes the count and is no arrival."""
        d = made({1: rows([5] * 60, start=62.0)})                         # 0.06 degree a day west, over 60 E in the period
        self.assertEqual(d["satellites"]["1"]["regions"], ["europe-russia", "middle-east"])
        self.assertEqual(d["satellites"]["1"]["state"], "holding")
        self.assertTrue(all(not change(d, k, p) for k in brief.REGIONS for p in brief.PERIODS))

    def test_a_short_way_over_an_edge_is_not_a_crossing(self):
        d = made({1: rows([0] * 30 + [25] * 3, start=60.3)})              # listed, and 0.6 degree further west so far
        self.assertIn("europe-russia", d["satellites"]["1"]["regions"])
        self.assertEqual(change(d, "europe-russia", "7d"), {"moved_within": [1]})
        self.assertEqual(change(d, "indo-pacific", "7d"), {})

    def test_holding_on_an_edge_after_a_move(self):
        s = rows([0] * 10 + [100] * 10 + [0] * 10, start=73.0)            # stopped 13 degrees west, then rocks over the edge
        edge = B.lon(B.as_sets(s, NOW)[-1])
        for k, r in enumerate(s):
            r["M"] = (r["M"] + 60.0 - edge + (-0.02 if k == 29 else 0.02 if k >= 20 else 0.0)) % 360.0
        d = made({1: s})
        self.assertEqual(change(d, "indo-pacific", "1d"), {})
        self.assertEqual(change(d, "europe-russia", "30d")["came_in"], [1])

    def test_a_crossing_that_may_be_older_than_the_period(self):
        near = rows([0] * 20 + [100] * 7, start=66.0)
        d = made({1: near[:24] + near[26:]})                              # crossed 60 E in a gap that began before the last day
        x = d["regions"]["europe-russia"]["change"]["1d"]["came_in"][0]
        self.assertTrue(x["may_be_earlier"] and not x["late"])
        self.assertIn("this may have happened before it", x["text"])

    def test_a_move_confirmed_inside_the_period(self):
        """It crossed before the last day, and the second set that confirms the step came in the last day."""
        s = rows([0] * 20 + [300] * 3, start=62.0, gap_h=20)
        d = made({1: s})
        x = d["regions"]["europe-russia"]["change"]["1d"]["came_in"][0]
        self.assertTrue(x["late"])
        self.assertLess(x["between"][1], d["periods"]["1d"]["from"])

    def test_the_way_round(self):
        s = B.as_sets(rows([700] * 45, start=0.0), NOW)                   # nine degrees a day west for 44 days: more than one turn
        self.assertLess(R.travel(s)[-1], -360)
        self.assertTrue(R._sure(s))
        self.assertFalse(R._sure([s[0], s[-1]]))
        d = made({1: [r for k, r in enumerate(rows([700] * 45, start=0.0)) if k in (0, 1, 2, 3, 4, 5, 40, 41, 42, 43, 44)]}, roles={"1": "inspection"})
        self.assertIn(None, [x["moved_deg"] for r in d["regions"].values() for v in r["change"]["30d"].values() for x in v])

    def test_what_stops_the_file(self):
        self.assertIn("list of moves", R.build([], {}, {"error": "x"}, {}, {}, {}, NOW)["error"])
        self.assertIn("active", made({1: rows([0] * 10)}, inactive={1})["error"])


if __name__ == "__main__":
    unittest.main()

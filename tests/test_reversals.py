"""A listed plane change that nearly cancels the listed one before it (orbit/maneuver.py, reversals), and the sentence
that says so in the lead, the feed and the brief."""
import json
import math
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))

from orbit import feed, lead, maneuver  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "luch2_sets_20261229.json"
T0 = datetime(2026, 11, 1, tzinfo=timezone.utc)
A, B = (0.0, 0.0008), (0.0, 0.0002)      # two orbit planes, as the x and y of the orbit normal, about 1.8 m/s apart


def sets(planes, n=1.0027379093):
    """Two sets a day, each in the plane `planes(day)` gives, with a little scatter that repeats."""
    out = []
    for k in range(len(planes)):
        x, y = planes[k]
        x, y = x + 4e-6 * math.sin(k * 1.7), y + 4e-6 * math.cos(k * 2.3)
        i, node = math.degrees(math.asin(math.hypot(x, y))), math.degrees(math.atan2(x, -y)) % 360
        t = T0 + timedelta(hours=12 * k)
        out.append([maneuver._iso(t), n(k) if callable(n) else n, 0.0001, i, node, 0.0,
                    (maneuver._gmst_deg(t) + 10 - node) % 360, ""])
    return out


def changes(s, days=120):
    return maneuver.detect({"sets": s}, maneuver._dt(s[-1][0]), days)["events"]


class Rule(unittest.TestCase):
    def test_there_and_back_is_marked_on_the_newer_change_only(self):
        old, new = changes(sets([A] * 20 + [B] * 12 + [A] * 12))
        self.assertNotIn("reverses", old)
        self.assertEqual((new["reverses"]["from"], new["reverses"]["to"]), (old["from"], old["to"]))
        self.assertLess(new["reverses"]["left_ms"], 0.1)

    def test_two_changes_the_same_way_are_not(self):
        ev = changes(sets([A] * 20 + [(0.0, 0.0005)] * 12 + [B] * 12))
        self.assertEqual(len(ev), 2)
        self.assertFalse([e for e in ev if e.get("reverses")])

    def test_equal_and_opposite_inclination_changes_in_other_directions_are_not(self):
        """Inclination falls and then rises by the same amount, but the node ends on the other side: near zero
        inclination the inclination alone would call this a return, and the orbit normal does not."""
        ev = changes(sets([A] * 20 + [B] * 12 + [(0.0, -0.0008)] * 12))
        self.assertEqual(len(ev), 2)
        self.assertLess(ev[0]["di_deg"], 0)
        self.assertAlmostEqual(ev[0]["di_deg"], -ev[1]["di_deg"], places=2)
        self.assertFalse([e for e in ev if e.get("reverses")])

    def test_a_quarter_left_is_the_limit(self):
        for back, marked in (((0.0, 0.00070), True), ((0.0, 0.00066), False)):   # leaves 0.20 and 0.30 of the smaller
            ev = changes(sets([A] * 20 + [B] * 12 + [back] * 12))
            self.assertEqual(len(ev), 2)
            self.assertEqual(bool(ev[1].get("reverses")), marked, back)

    def test_more_than_fifteen_days_apart_is_not(self):
        for held, marked in ((28, True), (34, False)):
            ev = changes(sets([A] * 20 + [B] * held + [A] * 12))
            self.assertEqual(len(ev), 2)
            self.assertEqual(bool(ev[1].get("reverses")), marked, held)

    def test_the_older_change_must_still_be_listed(self):
        s = sets([A] * 20 + [B] * 24 + [A] * 12)
        self.assertEqual(len(changes(s, 30)), 2)
        ev = changes(s, 10)
        self.assertEqual(len(ev), 1)
        self.assertNotIn("reverses", ev[0])

    def test_a_drift_that_starts_and_stops_is_not(self):
        n = 1.0027379093
        ev = changes(sets([A] * 44, lambda k: n + 0.003 if 20 <= k < 32 else n))
        self.assertEqual([e["dominant"] for e in ev], ["in-track", "in-track"])
        self.assertFalse([e for e in ev if e.get("reverses")])

    def test_only_the_change_just_before_is_compared(self):
        ev = changes(sets([A] * 20 + [B] * 8 + [A] * 8 + [B] * 8))
        self.assertEqual(len(ev), 3)
        self.assertEqual(ev[2]["reverses"]["from"], ev[1]["from"])

    def test_luch_olymp_2_december_2026(self):
        """Both changes stay listed at their sizes, and the one of 26 to 28 December names the one before it."""
        ev = maneuver.detect({"sets": json.loads(FIX.read_text(encoding="utf-8"))["sets"]},
                             datetime(2026, 12, 29, 16, tzinfo=timezone.utc))["events"]
        old, new = [e for e in ev if e["dominant"] == "cross-track" and e["from"] > "2026-12-19"]
        self.assertEqual((old["from"][:10], new["from"][:10], new["to"][:10]), ("2026-12-20", "2026-12-26", "2026-12-28"))
        self.assertTrue(1.8 < old["dv_ms"] < 2.1 and 1.8 < new["dv_ms"] < 2.1)
        self.assertEqual(new["reverses"]["from"], old["from"])
        self.assertLess(new["reverses"]["left_ms"], 0.3)
        self.assertNotIn("reverses", old)


class Sentence(unittest.TestCase):
    E = {"norad": 55841, "name": "LUCH (OLYMP) 2", "object_id": "2023-031A", "country": "CIS", "cc": "RU", "state": "RU",
         "regime": "GEO", "from": "2026-12-26T13:32:04Z", "to": "2026-12-28T21:37:38Z", "dv_ms": 2.008, "da_km": -0.79,
         "di_deg": 0.0339, "dominant": "cross-track",
         "reverses": {"from": "2026-12-20T12:09:11Z", "to": "2026-12-23T15:24:36Z", "left_ms": 0.2}}
    AT = "2026-12-29T18:00:00Z"

    def line(self, **over):
        doc = lead.build({"generated_at": self.AT, "maneuvers": {"read_at": self.AT, "events": [{**self.E, **over}]}})
        x = next(x for x in doc["lines"] if x["kind"] in ("orbit_change", "notable"))
        return "".join(p if isinstance(p, str) else p.get("s") or "[" + str(next(iter(p.values()))) + "]" for p in x["parts"])

    def test_the_lead(self):
        want = ", which nearly reverses the change listed for [2026-12-20] to [2026-12-23]."
        self.assertTrue(self.line().endswith(want), self.line())
        self.assertTrue(self.line(notable={"role": "Reconnaissance", "kind": "x"}).endswith(want))
        self.assertNotIn("reverses", self.line(reverses=None))
        day = {"from": "2026-12-20T05:27:49Z", "to": "2026-12-20T21:12:58Z"}
        self.assertTrue(self.line(reverses=day).endswith("listed for [2026-12-20]."))

    def test_the_feed(self):
        text = lambda e: feed._maneuver_item(e, self.AT, self.AT, maneuver.ATTRIBUTION)["properties"]["summary"]
        self.assertIn(" UTC. This nearly reverses the change listed for 2026-12-20 to 2026-12-23 (UTC). ", text(self.E))
        self.assertNotIn("reverses", text({**self.E, "reverses": None}))

    def test_the_pages_say_the_same(self):
        for name in ("app.js", "object.js"):
            self.assertIn("This nearly reverses the change listed for ", (ROOT / "site_src" / name).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

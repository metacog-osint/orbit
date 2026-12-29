"""Offline checks for moves across the whole belt (orbit/beltmoves.py, orbit-2.108). Standard library only."""
import json
import math
import re
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from orbit import beltmoves as B, brief, feed, maneuver as M  # noqa: E402

NOW = datetime(2026, 12, 28, 12, tzinfo=timezone.utc)
A0 = M._a(M.SIDEREAL_REV_DAY)


def rows(heights, start=60.0, last=None, e=0.0002, now=NOW, gap_h=24.0):
    """One set a day of a satellite at the given heights (km from the belt), oldest first, its longitude carried by its own drift."""
    out, lon = [], start
    first = (last or now - timedelta(hours=6)) - timedelta(hours=gap_h * (len(heights) - 1))
    for k, h in enumerate(heights):
        t = first + timedelta(hours=gap_h * k)
        n = math.sqrt(M.MU / (A0 + h) ** 3) * 86400 / (2 * math.pi)
        r = {"epoch": t.strftime("%Y-%m-%dT%H:%M:%S.000000"), "n": n, "e": e, "i": 0.05, "raan": 80.0, "argp": 10.0}
        r["M"] = (lon + M._gmst_deg(t.replace(microsecond=0)) - 90.0) % 360.0
        out.append(r)
        lon += M.geo_drift(n, e, 0.05) * gap_h / 24.0
    return out


def one(heights, role=None, said=None, follow=False, **kw):
    return B.entry({"norad": 1, "name": "TEST 1", "owner": "PRC"}, B.as_sets(rows(heights, **kw), NOW), NOW, role, said, follow)


class Rule(unittest.TestCase):
    def test_a_step_that_lasts_is_listed_once(self):
        e = one([0] * 20 + [40] * 6)
        self.assertEqual((e["group"], len(e["steps"]), e["new"]), ("moving", 1, True))
        self.assertAlmostEqual(e["steps"][0]["dv_ms"], 40 * B.MS_PER_KM, places=1)
        self.assertIn("It was raised [[", e["text"])
        self.assertIn("and is drifting west", e["text"])
        self.assertNotIn("in all", e["text"])

    def test_what_is_not_listed(self):
        self.assertIsNone(one([0] * 20 + [6] * 6))                       # under 8 km
        self.assertIsNone(one([0] * 20 + [300] + [0] * 6))               # one set off the orbit
        self.assertIsNone(one([0] * 25 + [40]))                          # a step at either of the two newest sets waits
        self.assertIsNone(one([0] * 24 + [40] * 2))
        self.assertIsNone(one([0.12 * k for k in range(100)]))           # a slow swing has no step
        self.assertIsNone(one([0, 0, 40, 40, 40]))                       # too few sets
        self.assertIsNone(one([0] * 10 + [40] * 40))                     # older than 30 days

    def test_two_sets_must_support_a_step(self):
        """orbit-2.109: a step waits for two more sets, and a satellite back where it was held is not listed, so two sets in a row off
        the orbit are never listed, before or after the sets go back."""
        e = one([0] * 24 + [40] * 3)
        self.assertEqual((len(e["steps"]), e["confirmed_at"]), (1, e["newest"]["t"]))
        for after in range(8):
            good, high = rows([0] * (22 + after)), rows([300] * 22)
            for k in (20, 21):                                           # the height is wrong and the longitude has not moved
                good[k]["n"] = high[k]["n"]
            self.assertIsNone(B.entry({"norad": 1, "name": "T", "owner": "US"}, B.as_sets(good, NOW), NOW), after)
        self.assertEqual(B.build([], {}, {}, {}, set(), NOW)["rule"]["confirm_sets"], 2)

    def test_a_satellite_that_came_back_is_not_listed(self):
        trip = [0] * 12 + [40, 40, 40, -40, -40, -40]                    # out 1.5 degrees west and back over six days
        self.assertIsNotNone(one(trip))
        self.assertIsNone(one(trip + [0] * 5))
        self.assertIsNotNone(one([0] * 12 + [40] * 6 + [0] * 5))         # stopped 3 degrees away
        self.assertIsNotNone(one([300] * 15 + [250] * 5))                # drifting before and after: nothing to come back to

    def test_a_long_gap_allows_for_natural_drift(self):
        self.assertIsNone(one([0] * 10 + [9] * 4, gap_h=240))            # 9 km over 10 days: under 8 + 1.4
        self.assertIsNotNone(one([0] * 10 + [12] * 3, gap_h=240))

    def test_a_drifting_satellite_that_stops(self):
        """The case the first rule missed: sparse sets that reach back to an earlier stop."""
        e = one([0] * 4 + [130, 190, 190] + [0.5] * 5)
        self.assertEqual(e["group"], "arrived")
        self.assertRegex(e["text"], r"^It left 60\.0°E after \[\[.+?\]\] and was holding near .+ It has held that place since\.$")
        self.assertIn("rests on two readings", one([0] * 8 + [130] * 9 + [0.5] * 2)["text"])

    def test_leaving_needs_the_zone_or_a_statement(self):
        up = [0] * 15 + [150, 300, 300, 300]
        self.assertEqual(one(up)["group"], "leaving")
        self.assertEqual(one(up, role="inspection")["group"], "moving")   # a fast move along the belt looks the same
        low = [0] * 15 + [60] * 4
        self.assertEqual(one(low)["group"], "moving")
        e = one(low, said={"retired": True, "says": "x"})
        self.assertEqual(e["group"], "leaving")
        self.assertIn("Its whole orbit is still inside the protected zone.", e["text"])

    def test_height_and_unseen(self):
        e = one([300] * 15 + [250] * 5)
        self.assertEqual((e["group"], "It remains above the protected zone." in e["text"]), ("height", True))
        e = one([300] * 10 + [350] * 5 + [300] * 5)
        self.assertIsNone(e)                                              # back where it was: nothing lasts
        e = one([0] * 15 + [40] * 5, last=NOW - timedelta(days=5))
        self.assertEqual((e["group"], e["newest"]["age_h"]), ("unseen", 120.0))
        self.assertRegex(e["text"], r"raised .+ It was drifting west when last seen on ")

    def test_the_id_stays_while_the_window_moves(self):
        s = B.as_sets(rows([0] * 10 + [30] * 20 + [60] * 20), NOW)
        o = {"norad": 1, "name": "T", "owner": "US"}
        ids = {B.entry(o, [x for x in s if x[0] <= M._iso(NOW - timedelta(days=d))], NOW - timedelta(days=d))["id"] for d in (0, 5, 10, 15)}
        self.assertEqual(len(ids), 1)

    def test_followed_objects_show_without_a_step(self):
        e = one([40] * 40, role="inspection", follow=True)
        self.assertEqual((e["id"], e["role_only"], e["new"]), (None, True, False))
        self.assertIn("for the whole period", e["text"])
        self.assertIsNone(one([40] * 40, role="inspection"))

    def test_a_jump_in_tilt_is_noted_and_not_listed(self):
        r = rows([0] * 40)
        for x in r[25:]:
            x["i"] = 1.5
        o = {"norad": 1, "name": "T", "owner": "IND"}
        self.assertIsNone(B.entry(o, B.as_sets(r, NOW), NOW))
        r = rows([0] * 15 + [400] * 10)
        for x in r[20:]:
            x["i"] = 1.5
        e = B.entry(o, B.as_sets(r, NOW), NOW)
        self.assertEqual((e["tilt"]["deg_from"], e["tilt"]["deg_to"], len(e["steps"])), (0.05, 1.5, 1))
        self.assertIsNone(one([0] * 20 + [40] * 6)["tilt"])

    def test_plain_dates(self):
        self.assertEqual(B.plain("up [[2026-12-21T14:52:00Z|2026-12-22T03:14:00Z]], seen [[2026-12-22T03:14:00Z]]."),
                         "up between 21 Dec and 22 Dec, seen 22 Dec.")
        self.assertEqual(B.plain("up [[2026-12-22T01:00:00Z|2026-12-22T03:14:00Z]]."), "up on 22 Dec.")


class Readers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        objs = [{"norad": k, "name": f"SAT {k}", "owner": "PRC"} for k in (1, 2, 3)]
        els = {1: rows([0] * 20 + [40] * 6), 2: rows([0] * 20 + [40] * 6), 3: rows([40] * 40)}
        said = {"1": {"retired": True, "publisher": "The operator", "date": "2026-11-05", "read": "2026-12-28", "says": "It is retired.",
                      "url": "https://example.org/", "language": "English"}}
        cls.doc = B.build(objs, els, {"3": "inspection"}, said, {3}, NOW)

    def test_file(self):
        d = self.doc
        self.assertEqual((d["schema"], len(d["satellites"]), d["too_few_sets"]), (B.SCHEMA, 3, 0))
        self.assertEqual(sum(g["count"] for g in d["groups"]), 3)
        self.assertEqual([e["group"] for e in d["satellites"]], ["leaving", "moving", "moving"])
        self.assertIn("USSPACECOM", d["attribution"])
        self.assertLess(max(len(e["track"]) for e in d["satellites"]), B.TRACK_MAX + 1)

    def test_feed_tells_each_satellite_once(self):
        base = {"generated_at": "2026-12-28T12:00:00Z", "attribution": "x", "licence": "x",
                "features": [{"type": "Feature", "geometry": None, "properties": {"id": "orbit:maneuver:2:2026-12-20", "measures": {}}}]}
        out = feed.merge_belt_moves(json.loads(json.dumps(base)), self.doc, {1: "CN"})
        ids = [f["properties"]["id"] for f in out["features"] if f["properties"]["id"].startswith(feed.BELT_PREFIX)]
        self.assertEqual(len(ids), 1)                                    # 2 has a listed change; 3 has no step
        p = next(f["properties"] for f in out["features"] if f["properties"]["id"] == ids[0])
        self.assertEqual((p["countries"], p["tier"], p["prominence"]), (["CN"], "routine", "standard"))
        self.assertIn("The operator said on 2026-11-05", p["summary"])
        self.assertNotIn("[[", p["summary"])
        self.assertIn("not a confirmed manoeuvre", p["summary"])
        again = feed.merge_belt_moves(json.loads(json.dumps(out)), self.doc, {1: "CN"})
        self.assertEqual(len(again["features"]), len(out["features"]))
        self.assertEqual(len(feed.merge_belt_moves(json.loads(json.dumps(base)), {"error": "x"})["features"]), 1)

    def test_brief_rows(self):
        snap = {"generated_at": "2026-12-28T12:00:00Z", "lanes": {}}
        doc = brief.build(snap, None, "7d", owners={1: "CN"}, moves=self.doc)
        got = [r for r in doc["rows"] if r["kind"] == "geo-move"]
        self.assertEqual(len(got), 2)
        self.assertEqual({r["status"] for r in got}, {"new"})
        self.assertFalse(any("[[" in r["text"] for r in got))
        self.assertIn("geo-belt", doc["sources"])
        old = brief.build({**snap, "generated_at": "2027-01-20T12:00:00Z"}, None, "7d", owners={1: "CN"}, moves=self.doc)
        self.assertFalse([r for r in old["rows"] if r["kind"] == "geo-move"])   # moved before the period
        self.assertNotIn("geo-belt", brief.build(snap, None, "7d")["sources"])

    def test_statements_are_complete(self):
        d = json.loads((ROOT / "site_src" / "geo_statements.json").read_text(encoding="utf-8"))
        for k, s in d["objects"].items():
            self.assertTrue(k.isdigit())
            for f in ("publisher", "date", "read", "says", "language"):
                self.assertTrue(s[f], (k, f))
            self.assertRegex(s["url"], r"^https://")
            self.assertTrue(re.match(r"\d{4}-\d\d-\d\d$", s["date"]) and s["date"] <= s["read"])


class Page(unittest.TestCase):
    def test_the_page_draws_the_file_and_keeps_the_watched_list(self):
        html = (ROOT / "site_src" / "changes.html").read_text(encoding="utf-8")
        js = (ROOT / "site_src" / "changes.js").read_text(encoding="utf-8")
        for x in ('id="belt-body"', 'id="moves"', 'id="maneuvers"', 'id="maneuver-body"', '<script src="changes.js"></script>',
                  "It is not a confirmed manoeuvre"):
            self.assertIn(x, html)
        self.assertLess(html.index('id="moves"'), html.index('id="maneuvers"'))
        self.assertNotRegex(html, r"<script>|style=")
        self.assertNotIn(".style.", js)                                   # the CSP blocks inline styles
        self.assertNotIn("innerHTML", js)
        self.assertIn('get("data/geo/belt-moves.json")', js)
        e = B.build([{"norad": 1, "name": "S", "owner": "US"}], {1: rows([0] * 20 + [40] * 6)}, {}, {}, set(), NOW)["satellites"][0]
        for key in re.findall(r"\be\.(\w+)", js):
            if key not in ("cc", "regime", "gcat_name"):                  # cc is added by tools/geo_page.py; the others are the snapshot's
                self.assertTrue(key in e or key in ("className", "appendChild", "textContent", "setAttribute"), key)

if __name__ == "__main__":
    unittest.main()

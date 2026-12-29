"""What the lead and the relocation items say about old data (orbit-2.86), on Orbit's public files of 23 Dec 2026
18:55 UTC: the lead then opened "the last 24 hours" with Luch (Olymp) 2's change of 22 to 30 Nov, and USA 271's item
read "moving west" from a set of 26 Nov."""
import copy
import json
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))

from tic_doctrine import contract, registers  # noqa: E402

from orbit import archive, feed, lead, maneuver, notable  # noqa: E402

DOC = json.loads((ROOT / "tests" / "fixtures" / "orbit_public_20261223.json").read_text(encoding="utf-8"))
NOW = datetime(2026, 12, 23, 18, 55, 58, tzinfo=timezone.utc)


def said(doc, kind):
    return [notable.text(x["parts"]) for x in doc["lines"] if x["kind"] == kind]


class Lead23December(unittest.TestCase):
    def setUp(self):
        d = copy.deepcopy(DOC)
        self.snap, self.arc = d["snapshot"], d["archive"]

    def test_the_published_lead_was_wrong(self):
        self.assertIn("23.46°E", said(self.snap["lead"], "notable")[0])

    def test_a_change_listed_before_under_another_start_is_not_new(self):
        doc = lead.build(self.snap, self.arc)
        self.assertEqual([x["kind"] for x in doc["lines"] if x["kind"] in ("notable", "orbit_change")], [])
        self.assertTrue(doc["nothing_new"])

    def test_a_late_listing_says_when_it_was_measured_and_names_the_newest_change(self):
        for day in self.arc["days"].values():        # as if the archive had never listed the older change
            day["maneuver"]["listed"] = {k: v for k, v in day["maneuver"]["listed"].items() if k == "55841:2026-11-30"}
        s, = said(lead.build(self.snap, self.arc), "notable")
        self.assertTrue(s.startswith("Notable: first listed in the last 24 hours, measured to 2026-11-30: Luch"), s)
        self.assertIn("(its newest listed change: it was drifting west at 4.73° a day and ", s)
        self.assertIn("9.97°E by the element set of 2026-12-09 16:10 UTC", s)

    def test_new_changes_of_one_object_newest_first(self):
        for day in self.arc["days"].values():
            day["maneuver"]["listed"] = {}
        lines = said(lead.build(self.snap, self.arc), "notable")
        self.assertEqual(len(lines), 2)
        self.assertIn("9.97°E", lines[0])
        self.assertIn("23.46°E", lines[1])
        self.assertNotIn("newest listed change", lines[1])       # it has the line above

    def test_new_is_24_hours_from_the_listing_not_the_day(self):
        ev = next(e for e in self.snap["maneuvers"]["events"] if e["to"].startswith("2026-12-09"))
        self.snap["maneuvers"]["events"] = [ev]
        row = {"from": ev["from"], "to": ev["to"], "dominant": ev["dominant"]}
        for hours, n in ((23, 1), (25, 0)):
            at = (NOW - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
            arc = {"days": {at[:10]: {"maneuver": {"listed": {"55841:2026-11-30": {**row, "listed_at": at}}}}}}
            self.assertEqual(len(lead.notable_changes(self.snap, arc, NOW)), n, hours)

    def test_the_archive_keeps_the_time_of_the_days_first_listing(self):
        doc = archive.record(None, self.snap)
        later = {**self.snap, "generated_at": "2026-12-23T23:55:00Z"}
        doc = archive.record(doc, later)
        rows = doc["days"]["2026-12-23"]["maneuver"]["listed"]
        self.assertEqual({r["listed_at"] for r in rows.values()}, {"2026-12-23T18:55:58Z"})


class WholeChanges(unittest.TestCase):
    """Step 10: a change of several pairs keeps its start, size and id as its first pairs age past the window."""
    @staticmethod
    def sets():
        """A quiet daily record at GEO, then two raises half a day apart on 1 and 2 March."""
        t0, out, n = datetime(2026, 1, 20, tzinfo=timezone.utc), [], maneuver.SIDEREAL_REV_DAY
        for k in range(70):
            t = t0 + timedelta(days=k)
            if t.month == 3 and t.day in (1, 2):
                n -= 0.004
            out.append([maneuver._iso(t), n + 1e-7 * (k % 3), 0.0002 + 1e-7 * (k % 2), 0.05 + 1e-5 * (k % 2), 80.0,
                        10.0, 20.0, ""])
        return out

    def listed(self, now):
        sets = [s for s in self.sets() if s[0] < maneuver._iso(now)]
        return maneuver.detect({"sets": sets}, now)["events"]

    def test_same_change_every_day_until_its_end_leaves_the_window(self):
        first, = self.listed(datetime(2026, 3, 10, tzinfo=timezone.utc))
        self.assertEqual((first["from"][:10], first["to"][:10], first["pairs"]), ("2026-02-28", "2026-03-02", 2))
        for now in (datetime(2026, 3, 30, 12, tzinfo=timezone.utc),       # the first pair ended 30 days ago
                    datetime(2026, 3, 31, 12, tzinfo=timezone.utc)):
            e, = self.listed(now)
            self.assertEqual((e["from"], e["to"], e["pairs"]), (first["from"], first["to"], 2))
        self.assertEqual(self.listed(datetime(2026, 4, 2, tzinfo=timezone.utc)), [])


class StaleRelocation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = {f["properties"]["measures"]["stale"]: f for f in
                     feed.relocation_features(DOC["movers"], "2026-12-23T18:55:58Z")}

    def test_title_gives_the_date_and_no_present_tense(self):
        p = self.items[True]["properties"]
        self.assertEqual(p["id"], "orbit:relocation:41745:2026-08-31")
        self.assertEqual(p["title"], "GEO relocation: USA 271 (inspection, US): last measured moving west at 8.86 deg/day "
                                     "on 2026-11-26, after leaving 97.94 E; no newer public set")
        self.assertEqual((p["measures"]["newest_set_at"], p["measures"]["newest_set_age_h"]),
                         ("2026-11-26T11:15:10Z", 655.7))

    def test_lint(self):
        regs = registers.ids(ROOT / "doctrine")
        for f in self.items.values():
            self.assertEqual([m for _, sev, m in contract.check(f, regs) if sev == "error"], [])


class Corrections(unittest.TestCase):
    """orbit-2.88: the log of listed changes that left the list before their 30 days were up."""
    def setUp(self):
        d = copy.deepcopy(DOC)
        self.snap, self.arc = d["snapshot"], d["archive"]

    def test_withdrawn_and_re_dated_changes_of_december(self):
        c = archive.corrections(self.arc, self.snap)
        got = {x["id"]: x for x in c["items"]}
        off = got["orbit:maneuver:55841:2026-12-20"]              # four sets off the orbit, 20 to 22 Dec
        self.assertEqual((off["outcome"], off["dv_ms"], off["first_listed"], off["last_listed"]),
                         ("withdrawn", 1.941, "2026-12-22", "2026-12-23"))
        self.assertEqual(got["orbit:maneuver:55841:2026-11-21"]["outcome"], "re-dated")
        self.assertEqual(got["orbit:maneuver:55841:2026-10-15"]["listed_as"], "orbit:maneuver:55841:2026-11-22")
        self.assertEqual((c["withdrawn"], c["re_dated"]), (len(c["items"]) - 2, 2))
        self.assertEqual(c["items"][0]["id"], off["id"])           # newest first

    def test_a_change_that_aged_out_is_not_a_correction(self):
        row = {"norad": 1, "from": "2026-11-01T00:00:00Z", "to": "2026-11-02T06:00:00Z", "dominant": "in-track"}
        for last, n in (("2026-12-02", 0), ("2026-12-01", 0), ("2026-11-28", 1)):
            arc = {"days": {last: {"maneuver": {"listed": {"1:2026-11-01": row}}}}}
            self.assertEqual(archive.corrections(arc, self.snap)["withdrawn"], n, last)

    def test_a_change_listed_again_leaves_the_log(self):
        self.snap["maneuvers"]["events"].append({"norad": 55841, "from": "2026-12-20T12:09:11Z",
                                                 "to": "2026-12-20T21:12:58Z", "dominant": "cross-track"})
        self.assertNotIn("orbit:maneuver:55841:2026-12-20", [x["id"] for x in archive.corrections(self.arc, self.snap)["items"]])

    def test_nothing_is_said_when_the_changes_were_never_read(self):
        c = archive.corrections(self.arc, {**self.snap, "maneuvers": {}})
        self.assertEqual((c["read_at"], c["items"]), (None, []))

    def test_the_last_listing_time_moves_with_each_run(self):
        doc = archive.record(archive.record(None, self.snap), {**self.snap, "generated_at": "2026-12-23T23:55:00Z"})
        gone = {**self.snap, "generated_at": "2026-12-24T06:55:00Z", "maneuvers": {**self.snap["maneuvers"], "events": []}}
        rows = archive.corrections(archive.record(doc, gone), gone)["items"]
        self.assertEqual({r["last_listed"] for r in rows}, {"2026-12-23T23:55:00Z"})
        self.assertEqual({r["first_listed"] for r in rows}, {"2026-12-23T18:55:58Z"})


if __name__ == "__main__":
    unittest.main()

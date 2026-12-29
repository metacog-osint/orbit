"""Manoeuvres NOAA announces (orbit/planned.py, orbit-2.105). The pages here are short made-up ones in the wording and with the slips of
NOAA's notices. No network: every lane test gives its own reader, and one checks that nothing else is asked."""
import importlib.util
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from orbit import feed, planned as P  # noqa: E402

AT = "2026-12-28T18:00:00Z"


def head(title: str, issued="2026-12-15T22:37:00Z") -> dict:
    return {"id": "MSG_" + issued[:10].replace("-", "") + "_" + issued[11:16].replace(":", ""), "title": title, "issued": issued}


def notice(start: str, end: str, details: str) -> bytes:
    return (f"<html><nav>2026</nav><p>Topic: x</p><p>Date/Time Issued: see above</p><p>Date/Time of Initial Impact: {start}</p>"
            f"<p>Date/Time of Expected End: {end}</p><p>Length of Outage: 6 hours</p><p>Details/Specifics: {details}</p></html>").encode()


def page(*heads: dict) -> bytes:
    return "".join(f'<a href="../data/messages/2026/12/{h["id"]}.html">{h["title"]}\n - Issued</a>' for h in heads).encode()


def read(title, start, end, details, issued="2026-12-15T22:37:00Z"):
    return P.parse(notice(start, end, details), head(title, issued))


class Filter(unittest.TestCase):
    def test_orbit_manoeuvres_only(self):
        for title, want in (("Administrative: Metop-B In-Plane Maneuver Scheduled", True), ("NOAA-21 Drag Make-Up Maneuver (DMU) 010", True),
                            ("EUMETSAT SGA1 Out-of-Plane Manoeuvre", True), ("SOLAR-1 Planned Outage / SK#4", True),
                            ("GOES-18 North-South Station-Keeping", True), ("NOAA-20 VIIRS Lunar Calibration Roll Maneuver", False),
                            ("GOES-19 Yaw Flip Maneuver", False), ("GOES-18 PAR FD Outage", False), ("Himawari-9 Weekly Schedule", False)):
            self.assertEqual(P.announces(title), want, title)

    def test_the_list(self):
        a, b = head("One"), head("Two", "2026-12-16T01:02:00Z")
        got = P.listing(page(a, b))
        self.assertEqual([h["id"] for h in got], [b["id"], a["id"]])
        self.assertEqual((got[0]["issued"], got[0]["title"]), ("2026-12-16T01:02:00Z", "Two - Issued"))
        self.assertEqual(P.url(a["id"]), "https://www.ospo.noaa.gov/data/messages/2026/12/MSG_20261215_2237.html")
        with self.assertRaises(ValueError):
            P.listing(b"<html>Service unavailable</html>")


class Times(unittest.TestCase):
    def test_window_only(self):
        r = read("Metop-B In-Plane Maneuver", "Dec 16, 2026 (JDAY 350) 08:57 UTC", "Dec 16, 2026 (JDAY 350) 14:43 UTC",
                 "The mirror is parked before the burn at 12:18 UTC on Dec 16, 2026.")
        self.assertEqual((r["satellite"], r["norad"], r["kind"], r["burns"]), ("Metop-B", 38771, "In-plane burn", []))
        self.assertEqual(r["window"], {"from": "2026-12-16T08:57:00Z", "to": "2026-12-16T14:43:00Z"})
        self.assertFalse(r["after_the_fact"] or r["contradicts_itself"])

    def test_a_thrust_time_and_a_change_of_the_axis(self):
        r = read("Jason-3 maneuver", "December 20, 2026 23:1836Z", "TBD",
                 "A Jason-3 maneuver is scheduled for today, 20 December at 23:18 Z . There will be an expected increase of +8 m in the semi-major axis.",
                 "2026-12-20T19:05:00Z")
        self.assertEqual((r["burns"], r["window"]), ([{"from": "2026-12-20T23:18:00Z", "to": None}], {"from": "2026-12-20T23:18:36Z", "to": None}))
        self.assertEqual(r["size"], {"sma_m": 8.0})

    def test_a_date_without_a_year_on_the_other_side_of_new_year(self):
        r = read("Jason-3 maneuver", "January 1, 2027 23:1836Z", "TBD", "A Jason-3 maneuver is scheduled for today, 1 January at 23:18 Z .",
                 "2026-12-31T19:05:00Z")
        self.assertEqual((r["burns"], r["after_the_fact"]), ([{"from": "2027-01-01T23:18:00Z", "to": None}], False))
        r = read("Jason-3 maneuver", "TBD", "TBD", "A Jason-3 maneuver is scheduled for 2 January at 23:18 Z .", "2026-12-31T19:05:00Z")
        self.assertEqual(r["days"], ["2027-01-02"])
        r = read("Jason-3 maneuver", "TBD", "TBD", "A Jason-3 maneuver is scheduled for 31 December at 23:18 Z .", "2027-01-01T01:05:00Z")
        self.assertEqual((r["days"], r["after_the_fact"]), (["2026-12-31"], True))

    def test_two_thrusts(self):
        r = read("Jason-3 maneuvers", "June 23, 2026 22:02:47", "TBD",
                 "The 1st thrust is scheduled for 23-June-2026 starting at 22:02:47 Z with an expected decrease of around 150 m in the semi-major axis. "
                 "The 2nd thrust is scheduled for 24-June-2026 starting at 00:50:35 Z with an expected decrease of around 150 m in the semi-major axis.",
                 "2026-06-18T15:14:00Z")
        self.assertEqual([b["from"] for b in r["burns"]], ["2026-06-23T22:02:47Z", "2026-06-24T00:50:35Z"])
        self.assertEqual((r["days"], r["size"]), (["2026-06-23", "2026-06-24"], {"sma_m": -300.0}))

    def test_the_operators_forms(self):
        r = read("NOAA-21 (IAM) 002", "April 15th, 2026 16:14:09Z", "April 15th, 2026 16:51:42Z",
                 "April 15th, 2026 at 16:34:23Z NOAA-21 will perform a 91.57 second propulsive burn", "2026-04-13T20:15:00Z")
        self.assertEqual(r["burns"], [{"from": "2026-04-15T16:34:23Z", "to": "2026-04-15T16:35:54Z"}])
        r = read("GCOM-W1 DMU Maneuver", "February 11th, 2026 07:13:24 z (JDAY 042)", "February 11th, 2026 07:13:36 z (JDAY 042)",
                 "Burn Magnitude: + 0.068 m/s Burn Duration: 12s (2026/2/11 07:13:24 - 07:13:36 (UTC))", "2026-02-10T15:01:00Z")
        self.assertEqual((r["burns"][0]["to"], r["size"], r["kind"]), ("2026-02-11T07:13:36Z", {"dv_ms": 0.068}, "Drag make-up"))
        r = read("EUMETSAT SG-A1 In-Plane Maneuver", "August 26th, 2026 08:03:51z", "August 26th, 2026 08:31 : :23z",
                 "Maneuver main burn: Start time (UTC): 26-Aug 2026 08:11:31.139 End time (UTC): 26-Aug 1016 08:21:23.347 Duration (s): 592.208 "
                 "Delta-V radial (m/s): +0.0000 Delta-V along-track (m/s): +3.0 Delta-V cross-track (m/s): -4.0", "2026-08-24T15:37:00Z")
        self.assertEqual((r["burns"], r["size"]), ([{"from": "2026-08-26T08:11:31Z", "to": "2026-08-26T08:21:23Z"}], {"dv_ms": 5.0}))
        r = read("Unplanned Metop-B Collision Avoidance In-Plane Maneuver", "May 6, 2026 (JDAY 126) 17:12 UTC", "May 6, 2026 (JDAY 127) 00:15 UTC",
                 "was performed May 6, 2026, beginning at 20:26:49, UTC with the maneuver ending at 20:26:56 UTC.", "2026-05-07T18:30:00Z")
        self.assertEqual((r["kind"], r["burns"][0]["to"], r["window"]["to"], r["after_the_fact"]), ("Collision avoidance", "2026-05-06T20:26:56Z", None, True))

    def test_a_contradiction_leaves_the_day(self):
        r = read("Metop-C In-Plane Maneuver", "February 18, 2026 2006Z J/DAY 49", "February 18, 2026 2554Z J/DAY 49",
                 "the mirror is parked before the burn at 11:25:46 UTC", "2026-02-17T22:43:00Z")
        self.assertEqual((r["contradicts_itself"], r["window"], r["burns"], r["days"]), (True, None, [], ["2026-02-18"]))

    def test_a_slip_in_the_month_is_dropped(self):
        r = read("Jason-3 maneuver", "June 05, 2026 08:25:25Z", "TBD", "A Jason-3 maneuver is scheduled for 05-July-2026 starting at 08:25:25 Z .",
                 "2026-07-04T17:10:00Z")
        self.assertEqual((r["window"], r["days"]), (None, ["2026-07-05"]))

    def test_times_that_do_not_read(self):
        r = read("NOAA-20 (IAM) 006", "November 18, 2026 17:22:00Z", "November 18, 2026 19:415:37Z", "see below", "2026-11-16T20:28:00Z")
        self.assertEqual(r["window"], {"from": "2026-11-18T17:22:00Z", "to": None})
        r = read("Metop-C Out-Of-Plane maneuver", "September 02, 2026 JDAY 245", "TBD", "x", "2026-09-01T21:49:00Z")
        self.assertEqual((r["window"], r["days"], r["after_the_fact"]), (None, ["2026-09-02"], False))   # a year is not a time
        r = read("Metop-B In-Plane Maneuver", "", "TBD", "A Metop-B In-Plane Maneuver will be performed Dec 16, 2026.")
        self.assertEqual(r["days"], ["2026-12-16"])

    def test_a_series(self):
        r = read("Jason-3 Maneuver", "Tuesday, 24 November 2026 Thursday, 26 November 2026 Sunday, 20 December 2026 (backup maneuver)",
                 "Thursday, 17 December 2026", "exact times TBD", "2026-11-25T12:39:00Z")
        self.assertEqual((r["days"], r["window"], r["after_the_fact"]), (["2026-11-24", "2026-11-26", "2026-12-20"], None, False))

    def test_not_a_notice(self):
        with self.assertRaises(ValueError):
            P.parse(b"<html>Moved</html>", head("Metop-B In-Plane Maneuver"))


class Lane(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("orbit_cli_planned", ROOT / "tools" / "orbit.py")
        cls.cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.cli)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.asked, self.heads = [], [head("Metop-B In-Plane Maneuver"), head("GOES-18 Outage", "2026-12-14T10:00:00Z")]
        self.body = notice("Dec 16, 2026 08:57 UTC", "Dec 16, 2026 14:43 UTC", "x")

    def get(self, url, timeout=0):
        self.asked.append(url.rsplit("/", 1)[1])
        return page(*self.heads) if "MSG_" not in url else self.body

    def run_lane(self, now=datetime(2026, 12, 28, 18, tzinfo=timezone.utc)):
        clock = mock.Mock(wraps=datetime)
        clock.now.return_value = now
        with mock.patch.object(self.cli, "datetime", clock), mock.patch.object(self.cli, "PLANNED_PAUSE", 0), \
                mock.patch.object(self.cli.fetch, "now_utc", lambda: now.strftime("%Y-%m-%dT%H:%M:%SZ")), \
                mock.patch("urllib.request.urlopen", side_effect=AssertionError("network")):
            return self.cli._lane_planned(Path(self.tmp.name) / "raw", {}, self.get)

    def test_first_reading_then_only_what_is_new(self):
        out, recs, _ = self.run_lane()
        self.assertEqual(self.asked, ["messages.html", "2026-12-include.html", "2026-11-include.html", "MSG_20261215_2237.html"])
        self.assertEqual((len(out["planned"]["announced"]), recs[0]["source_id"]), (1, "noaa-ospo-messages"))
        self.assertEqual(out["planned"]["since"], "2026-12-14T10:00:00Z")
        self.asked.clear()
        self.assertIsNone(self.run_lane(datetime(2026, 12, 28, 20, tzinfo=timezone.utc))[0])     # under 3 hours later
        self.assertEqual(self.asked, [])
        self.heads.insert(0, head("Metop-B In-Plane Maneuver: Correction", "2026-12-15T23:00:00Z"))
        out, _, _ = self.run_lane(datetime(2026, 12, 29, 1, tzinfo=timezone.utc))
        self.assertEqual(self.asked, ["messages.html", "MSG_20261215_2300.html"])
        rows = {r["id"]: r for r in out["planned"]["announced"]}
        self.assertEqual(rows["MSG_20261215_2237"]["replaced_by"], "MSG_20261215_2300")
        self.assertNotIn("replaced_by", rows["MSG_20261215_2300"])
        self.assertNotIn("parser", rows["MSG_20261215_2300"])

    def test_a_notice_that_does_not_read_is_named_and_tried_again(self):
        good, self.body = self.body, b"<html>Moved</html>"
        out, _, _ = self.run_lane()
        self.assertEqual((out["planned"]["announced"], [u["id"] for u in out["planned"]["unread"]]), ([], ["MSG_20261215_2237"]))
        self.body = good
        out, _, _ = self.run_lane(datetime(2026, 12, 29, 1, tzinfo=timezone.utc))
        self.assertEqual((len(out["planned"]["announced"]), out["planned"]["unread"]), (1, []))

    def test_a_failed_list_writes_nothing(self):
        self.heads = []
        with self.assertRaises(ValueError):
            self.run_lane()
        self.assertFalse((Path(self.tmp.name) / self.cli.PLANNED).exists())

    def test_the_pages_are_not_stored(self):
        self.run_lane()
        for p in Path(self.tmp.name).rglob("*"):
            if p.is_file():
                self.assertNotIn("Length of Outage", p.read_text(encoding="utf-8"), p)

    def test_the_source_has_a_health_entry(self):
        snap = {"generated_at": AT, "planned": {"read_at": AT}, "lanes": {"planned": {"status": "ok", "fetched_at": AT}}}
        self.assertEqual(feed.source_health(snap)["noaa-ospo-messages"]["data_as_of"], AT)

    def test_an_older_parser_s_rows_are_read_again(self):
        self.run_lane()
        store = json.loads((Path(self.tmp.name) / self.cli.PLANNED).read_text(encoding="utf-8"))
        with mock.patch.object(P, "PARSER", P.PARSER + 1):
            self.assertEqual([h["id"] for h in P.wanted(store, [])], ["MSG_20261215_2237"])
        self.assertEqual(P.wanted(store, []), [])


if __name__ == "__main__":
    unittest.main()

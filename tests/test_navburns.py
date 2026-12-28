"""Navigation satellites' manoeuvres as CODE lists them (orbit/navburns.py, orbit-2.101). The file here is made up in the layout
of CODE's satellite problem file; CODE's own file is not stored. The satellites are rows of IGS's real metadata."""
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

from orbit import feed, navburns as B  # noqa: E402

HEAD = ("SATELLITE PROBLEMS: MANEUVERS OR BAD OBSERVATION INTERVALS                      \n" + "-" * 80 + "\n\n"
        "SATELLITE  PROBLEM    ACTION           FROM                  TO                 \n"
        "  ***         *         *       YYYY MM DD HH MM SS  YYYY MM DD HH MM SS        \n\n")
KEY = ("\nPROBLEM DESCRIPTION    PROBLEM          ACTION DESCRIPTION          ACTION      \n"
       "SATELLITE MANEUVER        0             SET UP SAT. WITH SVN=SVN+50    0        \n"
       "SATELLITE MANEUVER        0             SATELLITE CHANGE ALLOWED       5        \n"
       "SATELLITE MODELING        4             SPLIT UP ARCS IN ADDNEQ2       0        \n")


def line(number, problem, action, start, end=""):
    return f"{number:>5}{problem:>10}{action:>10}       {start}  {end:<19}        \n"


def crx(*rows):
    return (HEAD + "".join(line(*r) for r in rows) + KEY).encode("ascii")


ROWS = [(108, 3, 2, "2026 09 25 00 00 00", "2026 09 26 23 59 59"), (108, 0, 0, "2026 09 25 12 00 00"),
        (439, 0, 0, "2026 02 26 01 00 15"), (407, 0, 0, "2026 07 20 17 27 19"), (6, 0, 0, "2026 12 03 18 15 39"),
        ("+17", 4, 0, "2026 01 01 00 00 00"), (13, 0, 5, "2026 05 01 00 00 00"), (503, 0, 0, "2026 12 21 21 17 25")]
META = {"release": "1", "last_modified": "Fri, 11 Dec 2026 14:40:00 GMT",
        "satellites": {"C221": {"norad": 44337, "name": "BEIDOU 3 IGSO-2", "cospar": "2019-035A", "block": "BDS-3I"},
                       "G067": {"norad": 39741, "name": "NAVSTAR 70", "cospar": "2014-026A", "block": "GPS-IIF"},
                       "G036": {"norad": 23027, "name": "NAVSTAR 36", "cospar": "1994-016A", "block": "GPS-IIA"}},
        "prn": [["C39", "C221", "2019-06-25T00:00:00Z", "2026-04-16T00:00:00Z"], ["C07", "C221", "2026-04-16T00:00:00Z", None],
                ["G06", "G036", "1994-03-10T00:00:00Z", "2014-02-21T00:00:00Z"], ["G06", "G067", "2014-05-17T00:00:00Z", None]]}
AT = "2026-12-28T16:00:00Z"


def store(*rows, year=2026, at=AT, into=None):
    s = into or {"files": {str(year): {"etag": '"a"', "last_modified": "Sun, 27 Dec 2026 10:34:23 GMT"}}, "rows": {}}
    B.merge(s, year, B.parse(crx(*rows)), at)
    return {**s, "checked_at": at}


class Reading(unittest.TestCase):
    def test_only_manoeuvres_are_taken(self):
        self.assertEqual([(r["prn"], r["at"]) for r in B.parse(crx(*ROWS))],
                         [("C39", "2026-02-26T01:00:15Z"), ("C07", "2026-07-20T17:27:19Z"), ("R08", "2026-09-25T12:00:00Z"),
                          ("G06", "2026-12-03T18:15:39Z"), ("J03", "2026-12-21T21:17:25Z")])

    def test_another_page_is_refused(self):
        for body in (b"<html>moved</html>", crx(*ROWS).replace(b"SATELLITE MANEUVER ", b"SATELLITE SOMETHING"), b""):
            with self.assertRaises(ValueError):
                B.parse(body)

    def test_an_unknown_satellite_number_is_refused(self):
        with self.assertRaises(ValueError):
            B.parse(crx((708, 0, 0, "2026 09 25 12 00 00")))

    def test_a_year_with_no_manoeuvre_yet_is_a_reading(self):
        self.assertEqual(B.parse(crx()), [])

    def test_last_years_file_is_read_in_january_only(self):
        self.assertEqual(B.years(datetime(2027, 1, 31, tzinfo=timezone.utc)), [2027, 2026])
        self.assertEqual(B.years(datetime(2027, 2, 1, tzinfo=timezone.utc)), [2027])


class Keeping(unittest.TestCase):
    def test_a_row_that_leaves_the_file_is_kept_and_marked(self):
        s = store(*ROWS)
        s = store(*[r for r in ROWS if r[0] != 108], (108, 0, 0, "2026 09 25 11 40 02"), at="2026-12-29T00:55:00Z", into=s)
        d = B.public(s, META)
        self.assertEqual([(r["at"], r["withdrawn_at"]) for r in d["withdrawn"]], [("2026-09-25T12:00:00Z", "2026-12-29T00:55:00Z")])
        self.assertIn("2026-09-25T11:40:02Z", [r["at"] for r in d["maneuvers"]])
        s = store(*ROWS, at="2026-12-30T00:55:00Z", into=s)                  # and it can come back
        self.assertIn("2026-09-25T12:00:00Z", [r["at"] for r in B.public(s, META)["maneuvers"]])
        self.assertEqual(s["rows"]["R08|2026-09-25T12:00:00Z"]["first_read"], AT)

    def test_a_short_reading_is_refused(self):
        s = store(*[(n, 0, 0, "2026 03 04 17 04 02") for n in range(1, 11)])
        with self.assertRaises(ValueError):
            store((1, 0, 0, "2026 03 04 17 04 02"), into=s)
        self.assertFalse([r for r in s["rows"].values() if r.get("withdrawn_at")])

    def test_one_early_row_may_be_withdrawn(self):
        s = store((1, 0, 0, "2027 01 04 17 04 02"), year=2027)
        self.assertEqual(len(B.public(store(year=2027, into=s), META)["withdrawn"]), 1)

    def test_a_row_of_another_year_is_left_to_its_own_file(self):
        self.assertEqual(store((6, 0, 0, "2026 12 03 18 15 39"), year=2027)["rows"], {})


class Joining(unittest.TestCase):
    def test_the_holder_is_the_one_at_the_manoeuvres_time(self):
        d = {r["prn"]: r for r in B.public(store(*ROWS), META)["maneuvers"]}
        self.assertEqual((d["C39"]["norad"], d["C07"]["norad"]), (44337, 44337))   # one satellite, two numbers
        self.assertEqual(d["G06"]["name"], "NAVSTAR 70")
        self.assertEqual(B.holder(META, "C07", "2026-04-15T23:59:59Z"), {})
        self.assertEqual(B.holder(META, "C39", "2026-04-16T00:00:00Z"), {})        # the end of a span is the next one's start

    def test_without_metadata_the_list_still_stands(self):
        d = B.public(store(*ROWS), None)
        self.assertEqual((len(d["maneuvers"]), {r["norad"] for r in d["maneuvers"]}), (5, {None}))

    def test_rounded_times_are_marked(self):
        for at, want in (("12:00:00", True), ("01:00:15", True), ("01:15:06", True), ("23:59:50", True), ("01:00:16", False),
                         ("17:27:19", False), ("04:15:59", False)):
            self.assertEqual(B.approximate(f"2026-09-25T{at}Z"), want, at)

    def test_counts_and_credit(self):
        d = B.public(store(*ROWS), META)
        self.assertEqual(d["counts"], {"2026": {"GPS": 1, "GLONASS": 1, "BeiDou": 2, "QZSS": 1}})
        self.assertEqual([r["at"] for r in d["maneuvers"]], sorted((r["at"] for r in d["maneuvers"]), reverse=True))
        self.assertIn("University of Bern", d["attribution"])


class Lane(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("orbit_cli_navburns", ROOT / "tools" / "orbit.py")
        cls.cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.cli)

    def run_lane(self, tmp, answer, asked=None, now=datetime(2026, 12, 28, 16, tzinfo=timezone.utc)):
        def get(url, etag, modified, timeout=0):
            (asked if asked is not None else []).append((url[-12:], etag))
            return answer, {"etag": '"a"', "last_modified": "Sun, 27 Dec 2026 10:34:23 GMT"}
        stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        clock = mock.Mock(wraps=datetime)
        clock.now.return_value = now
        with mock.patch.object(self.cli, "NAVBURNS_GET", get), mock.patch.object(self.cli, "datetime", clock), \
                mock.patch.object(self.cli.fetch, "now_utc", lambda: stamp):
            return self.cli._lane_navburns(Path(tmp) / "raw", {}, None)

    def test_once_a_day_and_the_file_is_never_stored(self):
        with tempfile.TemporaryDirectory() as tmp:
            asked = []
            (Path(tmp) / self.cli.NAVHEALTH).mkdir(parents=True)
            (Path(tmp) / self.cli.NAVHEALTH / "satellites.json").write_text(json.dumps(META))
            out, recs, _ = self.run_lane(tmp, crx(*ROWS), asked)
            self.assertEqual((len(out["navburns"]["maneuvers"]), recs[0]["source_id"]), (5, "code-aiub-crx"))
            self.assertEqual(out["navburns"]["maneuvers"][1]["norad"], 39741)
            out, recs, note = self.run_lane(tmp, crx(*ROWS), asked, datetime(2026, 12, 28, 23, tzinfo=timezone.utc))
            self.assertEqual((out, recs), (None, []))
            self.assertIn("read today", note)
            self.assertEqual(asked, [("SAT_2026.CRX", None)])
            for p in Path(tmp).rglob("*"):
                if p.is_file():
                    self.assertNotIn("SATELLITE PROBLEMS", p.read_text(), p)

    def test_an_unchanged_file_keeps_the_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.run_lane(tmp, crx(*ROWS))
            asked = []
            out, recs, _ = self.run_lane(tmp, None, asked, datetime(2026, 12, 29, 1, tzinfo=timezone.utc))
            self.assertEqual((asked, recs), ([("SAT_2026.CRX", '"a"')], []))
            self.assertEqual((out["navburns"]["read_at"], len(out["navburns"]["maneuvers"])), ("2026-12-29T01:00:00Z", 5))

    def test_new_year(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.run_lane(tmp, crx(*ROWS))
            asked = []
            out, _, _ = self.run_lane(tmp, None, asked, datetime(2026, 12, 31, 1, tzinfo=timezone.utc))
            with self.assertRaises(RuntimeError):      # "not changed" for a file never read
                self.run_lane(tmp, None, asked, datetime(2027, 1, 1, 1, tzinfo=timezone.utc))

    def test_a_given_reader_is_used_and_the_network_is_not(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(self.cli, "NAVBURNS_GET", side_effect=AssertionError("network")):
            out, _, _ = self.cli._lane_navburns(Path(tmp) / "raw", {}, lambda url, timeout=0: crx())
            self.assertEqual(out, {"navburns": {}})

    def test_a_refused_file_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                self.run_lane(tmp, b"<html>")
            self.assertFalse((Path(tmp) / self.cli.NAVBURNS).exists())

    def test_the_source_has_a_health_entry(self):
        snap = {"generated_at": AT, "navburns": B.public(store(*ROWS), META), "lanes": {"navburns": {"status": "ok", "fetched_at": AT}}}
        self.assertEqual(feed.source_health(snap)["code-aiub-crx"]["data_as_of"], "2026-12-27T10:34:23Z")


if __name__ == "__main__":
    unittest.main()

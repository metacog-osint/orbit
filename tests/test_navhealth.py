"""Navigation satellites' health flags (orbit/navhealth.py, orbit-2.96), on real records of IGS's merged broadcast files of
9, 10, 14, 15 and 16 Dec 2026, cut to a few satellites, and real rows of IGS's satellite metadata."""
import functools
import gzip
import importlib.util
import io
import json
import re
import shutil
import sys
import subprocess
import tempfile
import unittest
import urllib.error
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))

from orbit import feed, navhealth as N  # noqa: E402
from tic_doctrine import contract, registers  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "navhealth"
FILES = {"2026-12-09": "343", "2026-12-10": "344", "2026-12-14": "348", "2026-12-15": "349", "2026-12-16": "350"}
BODY = {day: (FIX / f"brdc_2026{doy}.rnx.gz").read_bytes() for day, doy in FILES.items()}
SNX = (FIX / "igs_satellite_metadata_rows.snx").read_bytes()
STAMP = {"etag": '"a"', "last_modified": "Fri, 11 Dec 2026 14:40:00 GMT"}


def setUpModule():
    for name, value in (("MIN_SATELLITES", 5), ("MIN_META_ROWS", 5)):   # the fixtures hold a few satellites
        p = mock.patch.object(N, name, value)
        p.start()
        unittest.addModuleCleanup(p.stop)


def meta():
    return {**N.parse_metadata(SNX), **STAMP}


@functools.lru_cache(maxsize=None)
def _record(day):
    return json.dumps(N.day_record(BODY[day], meta(), day, "2026-12-17T00:56:00Z"))


def record(day):
    return json.loads(_record(day))


def records(*days):
    return {d: record(d) for d in days or FILES}


def row(doc, prn):
    return next(r for r in doc["satellites"] if r["prn"] == prn)


class Metadata(unittest.TestCase):
    def test_a_number_that_changed_hands(self):
        """IGS: R13 and R30 swapped satellites on 10 Dec 2026 at 01:20 UTC (NAGU 071 and 074)."""
        before, after = N.holders(meta(), "2026-12-09"), N.holders(meta(), "2026-12-10")
        self.assertEqual((before["R30"]["svn"], after["R30"]["svn"]), ("R811", "R721"))
        self.assertEqual((after["R30"]["norad"], after["R30"]["name"]), (32393, "COSMOS 2434"))
        self.assertEqual(after["R30"]["since"], "2026-12-10T01:20:00Z")

    def test_a_six_digit_catalog_number(self):
        self.assertEqual(meta()["satellites"]["I012"]["norad"], 101228)

    def test_a_short_file_is_refused(self):
        with mock.patch.object(N, "MIN_META_ROWS", 200), self.assertRaises(ValueError):
            N.parse_metadata(SNX)

    def test_open_end(self):
        self.assertIsNone(N._sinex_time("0000:000:00000"))
        self.assertEqual(N._sinex_time("2026:344:04800"), "2026-12-10T01:20:00Z")


class Bits(unittest.TestCase):
    def test_galileo_reads_only_what_the_message_carries(self):
        self.assertEqual(N.flags("E", 16, 258), ["E5a"])             # F/NAV: E5a out of service
        self.assertEqual(N.flags("E", 130, 517), ["E1", "E5b"])      # I/NAV: both out of service
        self.assertEqual(N.flags("E", 16, 517), [])                  # not I/NAV's bits
        self.assertEqual(N.flags("E", 0, 517), [])

    def test_galileo_status_values(self):
        for status, flagged in ((0, False), (1, True), (2, False), (3, True)):   # OK, out of service, extended operations, in test
            self.assertEqual(bool(N.flags("E", status << 4, 258)), flagged, status)
        self.assertEqual(N.flags("E", 0b1000, 258), [])              # validity bit alone: working without guarantee

    def test_the_others(self):
        self.assertEqual([N.flags("I", c) for c in (0, 1, 2, 3)], [[], ["S"], ["L5"], ["S", "L5"]])
        for system in "GRC":
            self.assertEqual((N.flags(system, 0), N.flags(system, 1)), ([], ["satellite"]))
        self.assertEqual(N.flags("G", 63), ["satellite"])


class Day(unittest.TestCase):
    def test_glonass(self):
        d = record("2026-12-16")
        r = row(d, "R17")
        self.assertEqual((r["norad"], r["messages"], r["flagged"], r["share"]), (41330, 31, 30, 0.968))
        self.assertEqual((r["first_flagged"], r["last_flagged"], r["flagged_at_end"]),
                         ("2026-12-16T09:15:00Z", "2026-12-16T23:45:00Z", True))
        self.assertEqual((row(d, "R26")["messages"], row(d, "R26")["share"]), (48, 1.0))

    def test_only_the_days_own_messages(self):
        """The file starts at 23:45 the day before and ends at 00:00 the day after: 49 GLONASS and 25 BeiDou records."""
        d = record("2026-12-15")
        self.assertEqual((row(d, "R02")["messages"], row(d, "C01")["messages"]), (48, 24))

    def test_beidou_flagged_for_three_hours(self):
        r = row(record("2026-12-15"), "C01")
        self.assertEqual((r["flagged"], r["messages"], r["first_flagged"], r["last_flagged"], r["flagged_at_end"], r["codes"]),
                         (3, 24, "2026-12-15T01:00:00Z", "2026-12-15T03:00:00Z", False, {"0": 21, "1": 3}))

    def test_galileo(self):
        d = record("2026-12-14")
        r = row(d, "E18")
        self.assertEqual((r["signals"], set(r["codes"])), (["E1", "E5a", "E5b"], {"16", "24", "130", "195"}))
        self.assertEqual(r["flagged"], r["messages"])
        self.assertEqual(row(d, "E11")["flagged"], 0)
        self.assertLess(r["messages"], sum(r["codes"].values()))     # F/NAV and I/NAV messages of one time are one

    def test_qzss_is_raw(self):
        r = row(record("2026-12-14"), "J08")
        self.assertIsNone(r["flagged"])
        self.assertIsNone(r["share"])
        self.assertEqual(set(r["codes"]), {"16", "55"})
        q = next(s for s in record("2026-12-14")["systems"] if s["system"] == "QZSS")
        self.assertEqual((q["in_file"], q["flagged_all_day"], q["not_flagged"]), (1, None, None))

    def test_too_few_messages(self):
        c56, i06 = row(record("2026-12-16"), "C56"), row(record("2026-12-10"), "I06")
        self.assertEqual((c56["messages"], c56["flagged"], c56["share"]), (1, 1, None))
        self.assertEqual((i06["messages"], i06["signals"], i06["share"]), (1, ["S"], None))

    def test_counts_add_up(self):
        for d in records().values():
            for s in d["systems"]:
                if s["system"] != "QZSS":
                    self.assertEqual(s["flagged_all_day"] + s["flagged_part_of_day"] + s["not_flagged"] + s["too_few_messages"],
                                     s["in_file"], (d["day"], s["system"]))

    def test_sbas_is_left_out_and_absent_satellites_are_named(self):
        self.assertIn(b"\nS23 ", gzip.decompress(BODY["2026-12-14"]))
        d = record("2026-12-14")
        self.assertFalse([r for r in d["satellites"] if r["prn"][0] == "S"])
        self.assertIn("I12", [a["prn"] for a in d["not_in_file"]])

    def test_a_file_that_is_not_whole(self):
        with mock.patch.object(N, "MIN_SATELLITES", 90), self.assertRaises(N.NotReady):
            N.parse_day(BODY["2026-12-14"], "2026-12-14")
        head, _, rest = gzip.decompress(BODY["2026-12-14"]).decode().partition("END OF HEADER")
        early = [r for r in re.split(r"\n(?=[A-Z])", rest) if not re.match(r"[A-Z]\d\d 2026 12 (14 2|15)", r)]
        with self.assertRaisesRegex(N.NotReady, "to 2026-12-14T19:"):
            N.parse_day(gzip.compress((head + "END OF HEADER" + "\n".join(early)).encode()), "2026-12-14")

    def test_another_format_stops(self):
        with self.assertRaises(ValueError):
            N.parse_day(gzip.compress(b"     4.02           NAVIGATION DATA     M: MIXED\n"), "2026-12-14")


class Changes(unittest.TestCase):
    def test_flagged_and_returned(self):
        days = records("2026-12-14", "2026-12-15", "2026-12-16")
        got = {(c["day"], c["prn"], c["change"]): c for d in days for c in N.day_changes(days, d)}
        self.assertEqual(set(got), {("2026-12-15", "C01", "flagged"), ("2026-12-16", "C01", "returned"), ("2026-12-16", "R17", "flagged")})
        self.assertEqual(got["2026-12-16", "C01", "returned"]["was_flagged"], {"days": 1, "since": "2026-12-15", "at_least": False})
        # R17 sent nothing the stations logged on the 15th: it is held against the 14th
        self.assertEqual(got["2026-12-16", "R17", "flagged"]["against"], "2026-12-14")

    def test_reassigned(self):
        days = records("2026-12-09", "2026-12-10")
        (c,) = [c for c in N.day_changes(days, "2026-12-10") if c["prn"] == "R30"]
        self.assertEqual((c["change"], c["was_norad"], c["norad"]), ("reassigned", row(days["2026-12-09"], "R30")["norad"], 32393))

    def test_a_gap_of_more_than_three_days_compares_nothing(self):
        days = records("2026-12-10", "2026-12-14")
        self.assertEqual(N.day_changes(days, "2026-12-14"), [])

    def test_runs(self):
        days = records("2026-12-14", "2026-12-15", "2026-12-16")
        self.assertEqual(N.run_of_days(days, "2026-12-16", "R26"), {"days": 3, "since": "2026-12-14", "at_least": True})
        self.assertEqual(N.run_of_days(days, "2026-12-16", "R17"), {"days": 1, "since": "2026-12-16", "at_least": True})
        self.assertEqual(N.run_of_days(days, "2026-12-15", "C01"), {"days": 1, "since": "2026-12-15", "at_least": False})

    def test_too_few_messages_change_nothing(self):
        days = records("2026-12-15", "2026-12-16")
        self.assertFalse([c for c in N.day_changes(days, "2026-12-16") if c["prn"] == "C56"])


class Wanted(unittest.TestCase):
    def at(self, *a):
        return datetime(2026, 12, *a, tzinfo=timezone.utc)

    def test_a_day_is_asked_for_from_18_utc_the_day_after(self):
        self.assertEqual(N.wanted({}, self.at(24, 17, 59))[0], "2026-12-22")
        self.assertEqual(N.wanted({}, self.at(24, 18, 55))[0], "2026-12-23")

    def test_two_a_run_newest_first_and_no_older_than_two_weeks(self):
        self.assertEqual(N.wanted({"2026-12-23"}, self.at(24, 18, 55)), ["2026-12-22", "2026-12-21"])
        held = {f"2026-12-{d:02d}" for d in range(10, 24)}
        self.assertEqual(N.wanted(held, self.at(24, 18, 55)), [])

    def test_every_missing_day_gets_a_turn(self):
        asked, seen = {}, []
        for run in range(13):                                   # no file ever arrives: 14 missing days
            days = N.wanted(set(), self.at(24, 18, 55), asked)
            self.assertEqual((len(days), days[0]), (N.FILES_PER_RUN, "2026-12-23"))
            asked.update({d: f"{run:02d}" for d in days})
            seen += days[1:]
        self.assertEqual(seen, [f"2026-12-{d:02d}" for d in range(22, 9, -1)])
        self.assertEqual(N.wanted(set(), self.at(24, 18, 55), asked), ["2026-12-23", "2026-12-22"])   # round again


def snap(at="2026-12-17T00:55:00Z", days=("2026-12-14", "2026-12-15", "2026-12-16")):
    return {"generated_at": at, "lanes": {"navhealth": {"status": "ok", "fetched_at": at, "from_previous": False}},
            "navhealth": N.public(records(*days))}


class FeedItems(unittest.TestCase):
    def test_items(self):
        got = {f["properties"]["id"]: f["properties"] for f in feed.navhealth_features(snap(), "2026-12-17T00:55:00Z")}
        self.assertEqual(set(got), {"orbit:navhealth:c01:flagged:2026-12-15", "orbit:navhealth:c01:returned:2026-12-16",
                                    "orbit:navhealth:r17:flagged:2026-12-16"})
        p = got["orbit:navhealth:r17:flagged:2026-12-16"]
        self.assertEqual((p["countries"], p["place_basis"], p["link"]), (["RU"], "named", feed.SITE + "/object?n=41330"))
        self.assertIn("30 of its 31 broadcast messages on 16 Dec 2026, between 09:15 and 23:45 UTC, and in none on 14 Dec 2026", p["summary"])
        for q in got.values():
            self.assertIn("does not measure interference", q["summary"])
        self.assertEqual({feed.prominence(q) for i, q in got.items() if ":flagged:" in i}, {"standard"})
        self.assertEqual(feed.prominence(got["orbit:navhealth:c01:returned:2026-12-16"]), "background")

    def test_the_contract(self):
        """The item type passes the feed's linter, with the file read after the run began."""
        regs = registers.ids(ROOT / "doctrine")
        for days in (("2026-12-14", "2026-12-15", "2026-12-16"), ("2026-12-09", "2026-12-10")):
            items = feed.navhealth_features(snap(days=days), "2026-12-17T00:55:00Z")
            self.assertTrue(items)
            for f in items:
                feed.order({"features": [f]})
                self.assertEqual([m for _, sev, m in contract.check(f, regs) if sev == "error"], [], f["properties"]["id"])
                self.assertLessEqual(f["properties"]["data_as_of"], "2026-12-17T00:55:00Z")

    def test_an_item_with_no_country(self):
        """Galileo's operator is the European Union, which has no country code: no countries and no place_basis."""
        s = snap()
        s["navhealth"]["changes"] = [{**c, "system": "Galileo", "prn": "E11", "norad": None} for c in s["navhealth"]["changes"]][:1]
        (f,) = feed.navhealth_features(s, "2026-12-17T00:55:00Z")
        self.assertEqual(f["properties"]["countries"], [])
        self.assertNotIn("place_basis", f["properties"])
        self.assertEqual(f["properties"]["link"], N.PAGE)
        self.assertEqual([m for _, sev, m in contract.check(f, registers.ids(ROOT / "doctrine")) if sev == "error"], [])

    def test_many_at_once_make_one_item(self):
        s = snap()
        c = next(c for c in s["navhealth"]["changes"] if c["prn"] == "R17")
        s["navhealth"]["changes"] = [{**c, "prn": f"R{k:02d}"} for k in range(1, 9)]
        (f,) = feed.navhealth_features(s, "2026-12-17T00:55:00Z")
        self.assertEqual(f["properties"]["id"], "orbit:navhealth:glonass:flagged:2026-12-16")
        self.assertTrue(f["properties"]["title"].startswith("8 GLONASS satellites newly flagged"))
        self.assertEqual(len(f["properties"]["measures"]["satellites"]), 8)

    def test_an_old_reading_leaves_the_feed(self):
        self.assertEqual(feed.navhealth_features(snap(), "2026-12-21T02:00:00Z"), [])
        self.assertEqual(feed.navhealth_features({}, "2026-12-21T02:00:00Z"), [])


class BehindLine(unittest.TestCase):
    """The Constellations card says when the newest day is more than 3 days old."""

    def test_the_card_has_the_line(self):
        self.assertIn('id="nh-late"', (ROOT / "site_src" / "constellations.html").read_text(encoding="utf-8"))

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_words_from_the_fourth_day(self):
        js = (ROOT / "site_src" / "constellations.js").read_text(encoding="utf-8")
        fn = re.search(r"function lateWords\(.*?\n  }\n", js, re.S)[0]
        out = subprocess.run(["node", "-e", fn + 'console.log(JSON.stringify([lateWords("2026-12-22", '
                              'Date.parse("2026-12-25T23:00:00Z")), lateWords("2026-12-22", Date.parse("2026-12-26T01:00:00Z"))]))'],
                             capture_output=True, text=True, check=True).stdout
        near, late = json.loads(out)
        self.assertEqual(near, "")
        self.assertIn("4 days old", late)


class Lane(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("orbit_cli_n", ROOT / "tools" / "orbit.py")
        cls.cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.cli)

    def run_lane(self, tmp, getter, days, asked_meta):
        def nav_meta(url, etag, modified):
            asked_meta.append((etag, modified))
            return (None if etag else SNX), STAMP
        with mock.patch.object(N, "wanted", lambda held, now, asked=None: [d for d in days if d not in held]), \
                mock.patch.object(self.cli, "NAV_META", nav_meta):
            return self.cli._lane_navhealth(Path(tmp) / "raw", {}, getter)

    def getter(self, url, timeout=0):
        day = next(d for d, n in FILES.items() if f"/2026/{n}/BRDC00IGS_R_2026{n}0000_01D_MN.rnx.gz" in url)
        return BODY[day]

    def test_days_are_kept_and_not_read_twice(self):
        with tempfile.TemporaryDirectory() as tmp:
            asked = []
            out, recs, _ = self.run_lane(tmp, self.getter, ["2026-12-16", "2026-12-15"], asked)
            self.assertEqual((out["navhealth"]["day"], out["navhealth"]["days_held"]), ("2026-12-16", 2))
            self.assertEqual(asked, [(None, None)])                         # the metadata once, not once a day read
            self.assertEqual(len(recs), 3)
            out, recs, note = self.run_lane(tmp, self.getter, ["2026-12-16", "2026-12-15"], asked)
            self.assertIsNone(out)
            self.assertIn("every ended day is held", note)
            kept = sorted(p.name for p in (Path(tmp) / self.cli.NAVHEALTH / "days").glob("*.json"))
            self.assertEqual(kept, ["2026-12-15.json", "2026-12-16.json"])

    def test_metadata_is_asked_for_once_a_day_and_only_if_changed(self):
        with tempfile.TemporaryDirectory() as tmp:
            asked = []
            self.run_lane(tmp, self.getter, ["2026-12-14"], asked)
            self.run_lane(tmp, self.getter, ["2026-12-15"], asked)
            self.assertEqual(len(asked), 1)
            path = Path(tmp) / self.cli.NAVHEALTH / "satellites.json"
            path.write_text(json.dumps({**json.loads(path.read_text()), "checked_at": "2026-12-01T00:00:00Z"}))
            out, _, _ = self.run_lane(tmp, self.getter, ["2026-12-16"], asked)
            self.assertEqual(asked[1], ('"a"', STAMP["last_modified"]))
            self.assertEqual(row(json.loads((Path(tmp) / self.cli.NAVHEALTH / "days" / "2026-12-16.json").read_text(encoding="utf-8")),
                                 "R17")["norad"], 41330)

    def test_a_late_file_is_not_a_failure(self):
        def getter(url, timeout=0):
            raise N.NotReady("not on the server yet")
        with tempfile.TemporaryDirectory() as tmp:
            out, recs, note = self.run_lane(tmp, getter, ["2026-12-16"], [])
            self.assertIsNone(out)
            self.assertEqual(note, "2026-12-16: not on the server yet")

    def test_the_day_files_are_published(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "data" / self.cli.NAVHEALTH / "days").mkdir(parents=True)
            (root / "data" / self.cli.NAVHEALTH / "days" / "2026-12-16.json").write_text(json.dumps(record("2026-12-16")), encoding="utf-8")
            shutil.copytree(ROOT / "doctrine", root / "doctrine")
            s = {**snap(), "lanes": {}}
            self.cli.build_site(root, s)
            self.assertEqual(json.loads((root / "site/data/navhealth/2026-12-16.json").read_text())["day"], "2026-12-16")
            self.assertEqual(json.loads((root / "site/data/navhealth.json").read_text())["schema"], N.SCHEMA)


class Reading(unittest.TestCase):
    def test_not_modified(self):
        err = urllib.error.HTTPError(N.META_URL, 304, "Not Modified", {}, io.BytesIO())
        with mock.patch("urllib.request.urlopen", side_effect=err) as opened:
            body, stamp = N.get_if_changed(N.META_URL, '"a"', "Fri, 11 Dec 2026 14:40:00 GMT")
        self.assertIsNone(body)
        self.assertEqual(stamp["etag"], '"a"')
        self.assertEqual(opened.call_args[0][0].headers["If-none-match"], '"a"')

    def test_no_such_file(self):
        import ftplib
        ftp = mock.MagicMock()
        ftp.__enter__.return_value = ftp
        ftp.retrbinary.side_effect = ftplib.error_perm("550 File not found")
        with mock.patch("ftplib.FTP", return_value=ftp), self.assertRaises(N.NotReady):
            N.ftp_get("ftp://gssc.esa.int/gnss/x")
        ftp.retrbinary.side_effect = ftplib.error_perm("530 Login incorrect")
        with mock.patch("ftplib.FTP", return_value=ftp), self.assertRaises(ftplib.error_perm):
            N.ftp_get("ftp://gssc.esa.int/gnss/x")


class Public(unittest.TestCase):
    def test_file(self):
        pub = json.loads(json.dumps(snap()["navhealth"]))
        self.assertEqual((pub["schema"], pub["day"], pub["first_day"]), (N.SCHEMA, "2026-12-16", "2026-12-14"))
        self.assertIn("does not measure interference", pub["note"])
        self.assertEqual([r["prn"] for r in pub["flagged"]], ["R26", "R17", "R02"])
        self.assertEqual([r["prn"] for r in pub["few"]], ["C56"])
        self.assertEqual(N.public({}), {})

    def test_page(self):
        html = re.sub(r"\s+", " ", (ROOT / "site_src" / "constellations.html").read_text(encoding="utf-8"))
        js = (ROOT / "site_src" / "constellations.js").read_text(encoding="utf-8")
        self.assertIn('id="navigation-health"', html)
        self.assertIn("does not measure interference", html)
        self.assertIn('fetch("data/navhealth.json"', js)
        self.assertEqual(set(re.findall(r'\$\("(nh-[a-z]+)"\)', js)) - set(re.findall(r'id="(nh-[a-z]+)"', html)), set())


if __name__ == "__main__":
    unittest.main()

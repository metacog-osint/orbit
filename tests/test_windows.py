"""One meaning of "the last N days" for what GCAT dates (gcat.first_day, orbit-2.93), and which end states came down."""
import copy
import json
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from orbit import brief, celestrak, constellations, feed, gcat, lead, spacetrack, tip  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2026, 12, 24)
DAYS = [TODAY - timedelta(days=k) for k in range(40)]


def vague(d):
    return f"{d.year} {d:%b} {d.day:2d}"


def obj(k, d, status="R", kind="P"):
    return {"jcat": f"S{k:05d}", "norad": str(k), "name": f"Starlink {k}", "plname": "", "type": kind, "state": "US", "owner": "SPX",
            "status": status, "ldate": vague(d), "ddate": vague(d), "launch_tag": f"2026-{k:03d}", "parent": "-", "piece": "",
            "op_orbit": "LEO/I", "cat": "satcat"}


OBJS = [obj(k, d) for k, d in enumerate(DAYS, 1)]
ROWS = [{"LaunchCode": "OS", "Launch_Date": vague(d), "Launch_Tag": f"2026-{k:03d}", "Launch_Site": "X", "Agency": "SPX"}
        for k, d in enumerate(DAYS, 1)]


class Windows(unittest.TestCase):
    """One launch, one reentry and one breakup on each of 40 dates: every "last 30 days" holds 30, every "last 7" 7."""

    def test_lists_hold_the_baselines_dates(self):
        base = gcat.baseline(ROWS, OBJS, {}, TODAY)
        self.assertEqual(base["recent"], ["2026-11-25", "2026-12-24"])
        launches, down = gcat.recent_launches(ROWS, OBJS, {}, TODAY), gcat.recent_reentries(OBJS, TODAY)
        self.assertEqual((len(launches), len(down)), (30, 30))
        self.assertEqual(base["launches_all"][0]["recent"], len(launches))
        self.assertEqual(base["reentries_all"][0]["recent"], len(down))
        self.assertEqual(min(x["date"] for x in launches), base["recent"][0])
        self.assertEqual(min(x["reentry_date"] for x in down), base["recent"][0])
        self.assertEqual(len(gcat.recent_breakups([{**o, "status": "E"} for o in OBJS], TODAY)), 30)

    def test_seven_days_are_seven_dates(self):
        self.assertEqual(gcat.first_day(TODAY, feed.LAUNCH_DAYS), date(2026, 12, 18))
        self.assertEqual(len(gcat.recent_reentries(OBJS, TODAY, days=7)), 7)
        self.assertEqual(constellations._dated(OBJS, "ddate", TODAY, 7), 7)
        self.assertEqual(constellations._dated(OBJS, "ddate", TODAY, 30), 30)
        rows = [{"name": "A", "norad": "1", "jcat": "S1", "breakup_date": str(d)} for d in DAYS]
        text = "".join(p for p in lead.breakups({"breakups": rows}, brief.dt("2026-12-24T00:56:59Z"))["parts"] if isinstance(p, str))
        self.assertIn("7 breakups in the last 7 days", text)

    def test_feed_and_brief_count_the_same_launches(self):
        inputs = json.loads((ROOT / "tests" / "fixtures" / "feed_inputs_20261223.json").read_text(encoding="utf-8"))
        snap = copy.deepcopy(inputs["snapshot"])
        snap["generated_at"] = "2026-12-24T00:56:59Z"        # an hour into the day, as the live file that listed 31
        site = {"X": {"name": "Site", "country": "US", "lat": 0.0, "lon": 0.0}}
        snap.update(launches=gcat.recent_launches(ROWS, OBJS, site, TODAY), reentries=gcat.recent_reentries(OBJS, TODAY),
                    breakups=[], baseline=gcat.baseline(ROWS, OBJS, {}, TODAY))
        ids = [f["properties"]["id"] for f in feed.build_feed(snap)["features"]]
        self.assertEqual(len([i for i in ids if i.startswith("orbit:launch:")]), 7)
        for period, n in (("7d", 7), ("30d", 30)):
            doc = brief.build(snap, None, period)
            self.assertEqual(len([r for r in doc["rows"] if r["kind"] == "launch"]), n)
            self.assertEqual(next(r for r in doc["rows"] if r["id"] == "orbit:brief:reentries:starlink")["numbers"]["objects"], n)

    def test_tip_check_keeps_the_same_dates(self):
        ms = [[k, f"{d}T00:10:00Z", f"{d}T00:05:00Z", 1, k] for k, d in enumerate(DAYS, 1)]
        got = tip.check(ms, gcat.recent_reentries(OBJS, TODAY), brief.dt("2026-12-24T00:56:59Z"))
        self.assertEqual((len(got["objects"]), got["gcat_not_yet"]), (30, 0))


class EndStates(unittest.TestCase):
    def test_what_counts_as_come_down(self):
        """GCAT's phases page: reentered, deorbited or landed, also attached to or inside a parent that did."""
        for s in ("R", "D", "L", "LF", "AR", "AR IN", "AL", "AL IN", "R?", "D?", "L?"):
            self.assertEqual(len(gcat.recent_reentries([obj(1, TODAY, s)], TODAY)), 1, s)
            self.assertIn(s, gcat.GONE)
        for s in ("O", "OX", "AO", "AO IN", "S", "AS", "E", "C", "DK", "GRP", "TFR", "ATT", "DSO", "DSA", "N", "ERR", "-"):
            self.assertEqual(gcat.recent_reentries([obj(1, TODAY, s)], TODAY), [], s)


class OwnNumbers(unittest.TestCase):
    def test_a_piece_never_carries_the_satellites_number(self):
        piece = {**obj(20253, TODAY, "R", "C"), "jcat": "A04737", "cat": "auxcat"}
        self.assertIsNone(gcat.recent_reentries([piece], TODAY)[0]["norad"])
        self.assertEqual(gcat.recent_reentries([{**obj(1, TODAY), "norad": "00900"}], TODAY)[0]["norad"], "900")
        up = [{**obj(20253, TODAY, "O"), "parent": "-"}, {**piece, "status": "AO"}, {**obj(3, TODAY, "O"), "cat": "tmpcat", "norad": None}]
        h = gcat.hygiene(up)
        self.assertEqual((h["in_orbit"], h["unnumbered_in_orbit"]), (3, 2))


class EmptyReplies(unittest.TestCase):
    """A source that answers with nothing has failed; it has not said "none"."""

    def test_empty_replies_are_refused(self):
        with self.assertRaisesRegex(ValueError, "empty reading"):
            tip.parse([], brief.dt("2026-12-24T00:56:59Z"))
        with self.assertRaisesRegex(ValueError, "empty reading"):
            celestrak.parse(b"[]", [])
        client = spacetrack.Client("a", "b", sleep=lambda s: None)
        for body, ok in ((b"", False), (b" \n", False), (b"[]", True)):
            client._open = lambda url, data=None, b=body: b
            if ok:
                self.assertEqual(client.query_path("u"), [])   # no rows is an answer
            else:
                with self.assertRaisesRegex(RuntimeError, "empty reply"):
                    client.query_path("u")


if __name__ == "__main__":
    unittest.main()

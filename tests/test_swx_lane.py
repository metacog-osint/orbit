"""The `swx` lane and what the pages get from it (orbit-2.82): one read of Noisefloor's space weather file a run,
the stored Kp history, the storm mark on low-orbit changes, the launch-time reading, and what the feed carries of
them (orbit-2.84). Offline: Noisefloor's files are the fixtures of tests/test_swx.py."""
import copy
import json
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import test_orbit as base  # noqa: E402  (its stand-in for Space-Track drives the manoeuvre lane here too)
from orbit import feed, notable, swx  # noqa: E402

cli = base.cli  # tools/orbit.py, as tests/test_orbit.py loads it

FIX = ROOT / "tests" / "fixtures"
NOW = datetime(2026, 12, 11, 2, 30, tzinfo=timezone.utc)


def load(name):
    return json.loads((FIX / name).read_text(encoding="utf-8"))


def day_doc(day):
    """Noisefloor's day file for another UTC day: the fixture's shape with that day's own interval starts."""
    doc = load("nf_swx_day_20261210.json")
    doc["day"] = day
    doc["complete"] = True
    for r in doc["kp"]:
        r["start"] = day + r["start"][10:]
    return doc


class Lane(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copytree(ROOT / "doctrine", self.tmp / "doctrine")
        self.calls, self.down, self.current = [], False, load("nf_swx_current_20261211.json")
        self.now = [NOW]

        def getter(url, timeout=60):
            self.calls.append(url)
            if self.down or not url.startswith(swx.BASE):
                raise OSError("offline")
            if url == swx.CURRENT_URL:
                return json.dumps(self.current).encode()
            if url == swx.INDEX_URL:
                return (FIX / "nf_swx_index_20261211.json").read_bytes()
            if url == swx.HISTORY_URL:
                return (FIX / "nf_swx_history_20261216.json").read_bytes()
            return json.dumps(day_doc(url.rsplit("/", 1)[1][:10])).encode()

        self.getter = getter
        self.patches = [mock.patch.object(cli, "ST_NOW", lambda: self.now[0]),
                        mock.patch.object(cli.fetch, "now_utc", lambda: self.now[0].strftime("%Y-%m-%dT%H:%M:%SZ")),
                        mock.patch.object(cli.spacetrack, "credentials", return_value=None)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_lane(self):
        self.calls.clear()
        return cli.collect(self.tmp, getter=self.getter, header=lambda u: None, only=["swx"])

    def swx_calls(self):
        return [u for u in self.calls if u.startswith(swx.BASE)]

    def history(self):
        return json.loads((self.tmp / "data" / cli.SWX_HISTORY).read_text(encoding="utf-8"))

    def test_one_read_of_the_file_and_the_block_the_pages_draw(self):
        snap = self.run_lane()
        self.assertEqual(snap["lanes"]["swx"]["status"], "ok")
        b = snap["swx"]
        self.assertEqual((b["contract"], b["current"], b["generated"]), ("nf-swx/1", True, "2026-12-11T01:53:23Z"))
        self.assertEqual(b["valid_for_s"], 10800)
        self.assertEqual(b["kp_3h"][-1], {"t": "2026-12-11T00:00:00Z", "kp": 1.67, "status": "estimated"})
        self.assertTrue(all(r["status"] == "forecast" for r in b["kp_forecast"]))
        self.assertEqual(b["ap"]["2026-12-09"], {"ap": 7.0, "status": "observed"})
        self.assertEqual(b["particles"]["electrons_alert_pfu"], 1000)
        self.assertTrue(all(w["gfz"] for w in b["windows"]))  # NOAA's week in the fixture is quiet: none at G1 or above
        self.assertEqual([(w["from"], w["g"]) for w in b["windows"]], [
            ("2026-11-07T18:00:00Z", 1), ("2026-11-19T00:00:00Z", 1), ("2026-11-28T18:00:00Z", 1)])
        self.assertEqual(b["mark"]["min_g"], 3)
        self.assertIn("NOAA", b["credit"])
        self.assertEqual(self.swx_calls().count(swx.CURRENT_URL), 1)
        self.assertEqual(snap["lanes"]["swx"]["fetches"][0]["url"], swx.CURRENT_URL)

    def test_history_fill_is_capped_and_asked_once_a_day(self):
        self.run_lane()
        calls = self.swx_calls()
        days = [u for u in calls if "/days/" in u]
        self.assertEqual(calls.count(swx.INDEX_URL), 1)
        self.assertLessEqual(len(days), swx.DAY_READS)
        self.assertFalse(any("noaa.gov" in u for u in self.calls))  # Orbit asks NOAA nothing
        self.assertEqual(self.history()["index_read"], "2026-12-11")
        self.assertEqual(calls.count(swx.HISTORY_URL), 1)  # GFZ's Kp for the days before Noisefloor's files
        self.assertEqual(self.history()["history_read"], "2026-12-11")
        self.now[0] = NOW + timedelta(hours=1)
        self.run_lane()
        self.assertEqual(self.swx_calls(), [swx.CURRENT_URL])  # same UTC day: the index is not asked again

    def test_history_is_kept_and_observed_values_win(self):
        self.run_lane()
        first = self.history()
        t = "2026-12-04T00:00:00Z"
        self.assertEqual(first["kp_3h"][t][1], "observed")
        for r in self.current["indices"]["kp_3h"]:
            if r["start"] == t:
                r["kp"], r["kind"] = 8.0, "estimated"
        self.current["indices"]["kp_3h"] = self.current["indices"]["kp_3h"][:9]  # a shorter file drops nothing held
        self.now[0] = NOW + timedelta(hours=1)
        self.run_lane()
        again = self.history()
        self.assertEqual(again["kp_3h"][t], first["kp_3h"][t])
        self.assertGreaterEqual(len(again["kp_3h"]), len(first["kp_3h"]))

    def test_a_failed_read_keeps_the_last_block_and_an_old_file_is_not_current(self):
        good = self.run_lane()["swx"]
        self.down = True
        self.now[0] = NOW + timedelta(hours=6)
        snap = self.run_lane()
        self.assertEqual(snap["lanes"]["swx"]["status"], "failed")
        self.assertTrue(snap["lanes"]["swx"]["from_previous"])
        self.assertEqual(snap["swx"]["generated"], good["generated"])  # the page reads its age and says "no current reading"
        self.down = False
        snap = self.run_lane()  # Noisefloor's file itself is now six hours old
        self.assertEqual(snap["lanes"]["swx"]["status"], "ok")
        self.assertFalse(snap["swx"]["current"])
        start = snap["swx"]["kp_3h"][0]["t"]  # the 35-day window moved on six hours; past values inside it stay
        self.assertEqual([r for r in snap["swx"]["kp_3h"]], [r for r in good["kp_3h"] if r["t"] >= start])

    def test_a_file_that_is_not_the_contract_fails_the_lane(self):
        self.current = {"contract": "something-else/1"}
        snap = self.run_lane()
        self.assertEqual(snap["lanes"]["swx"]["status"], "failed")
        self.assertEqual(snap["swx"], {})

    def test_launch_time_reading(self):
        rows = swx.kp_rows(self.current["indices"]["kp_3h"])
        got = swx.launch_readings([{"launch_tag": "2026-200", "time": "2026-12-10T22:15:00Z"},
                                   {"launch_tag": "2026-199", "time": None, "date": "2026-12-09"},
                                   {"launch_tag": "2026-150", "time": "2026-10-01T00:00:00Z"}], rows)
        self.assertEqual(list(got), ["2026-200"])  # no time, or no Kp held for it: no reading, never a zero
        self.assertEqual(got["2026-200"]["t"], "2026-12-10T21:00:00Z")
        self.assertEqual(got["2026-200"]["g"], 0)


class Tolerant(unittest.TestCase):
    """A file without the hourly flux, and the daily rows' kinds, read without error."""

    def test_daily_ap_and_no_flux_series(self):
        doc = load("nf_swx_current_20261211.json")
        doc["indices"]["ap"]["daily"] = [{"day": "2026-12-07", "ap": 4}, {"day": "2026-12-12", "ap": 9, "kind": "forecast"}]
        r = swx.read_current(doc, NOW)
        self.assertEqual(r["ap"]["2026-12-07"], {"ap": 4.0, "status": "estimated"})
        self.assertNotIn("2026-12-12", r["ap"])
        self.assertEqual(r["particles"]["electrons_2mev"]["series"], [])
        self.assertEqual(r["particles"]["protons_10mev"]["series"], [])
        day = load("nf_swx_day_20261210.json")
        day["ap"] = 6
        self.assertEqual(swx.read_day(day)["ap"], {"2026-12-10": {"ap": 6.0, "status": "estimated", "partial": True}})


def storm_rows():
    """A week of Kp with a G4 storm on 9 December 2026 (synthetic values, to drive the mark)."""
    rows, t = [], datetime(2026, 12, 4, tzinfo=timezone.utc)
    while t < datetime(2026, 12, 11, 3, tzinfo=timezone.utc):
        storm = datetime(2026, 12, 9, 6, tzinfo=timezone.utc) <= t < datetime(2026, 12, 9, 18, tzinfo=timezone.utc)
        rows.append({"t": t.strftime("%Y-%m-%dT%H:%M:%SZ"), "kp": 8.0 if storm else 2.0, "status": "observed"})
        t += timedelta(hours=3)
    return rows


class InTheFeed(unittest.TestCase):
    """orbit-2.84: the storm mark and the launch reading are in the feed's summaries and measures, and change nothing
    else there. notable.json carries neither."""

    def test_the_mark_adds_a_sentence_and_measures_and_nothing_else(self):
        lane = base.ManeuverLane("test_held_lane_stays_off_the_snapshot")
        lane.setUp()
        try:
            snap = lane.run_lane()
            events = snap["maneuvers"]["events"]
            self.assertTrue(events)
            for e in events:  # place the synthetic changes in low orbit, inside the storm
                e["regime"] = "LEO"
                e["from"], e["to"] = "2026-12-09T08:00:00Z", "2026-12-09T20:00:00Z"
            snap["launches"] = [{"launch_tag": "2026-200", "time": "2026-12-09T07:00:00Z", "date": "2026-12-09"}]
            plain = copy.deepcopy(snap)
            store = swx.merge_history({}, {"kp_3h": storm_rows(), "ap": {}, "f107": {}})
            data = lane.tmp / "data"
            (data / "state").mkdir(parents=True, exist_ok=True)
            (data / cli.SWX_HISTORY).write_text(json.dumps(store), encoding="utf-8")
            snap["swx"] = {"contract": "nf-swx/1"}
            cli._space_environment(data, snap)
            self.assertTrue(all(e["storm"]["g"] == 4 and e["storm_checked"] for e in events))
            self.assertEqual(snap["swx"]["mark"]["marked"], len(events))
            self.assertEqual(snap["swx"]["launches"]["2026-200"]["g"], 4)

            def note(s):
                return json.dumps(notable.public(s, cli._roles(ROOT), feed.SITE), sort_keys=True)
            self.assertEqual(note(snap), note(plain))
            a, b = feed.build_feed(snap), feed.build_feed(plain)
            self.assertEqual(len(a["features"]), len(b["features"]))
            seen = 0
            for fa, fb in zip(a["features"], b["features"]):
                pa, pb = fa["properties"], fb["properties"]
                self.assertEqual({k for k in pa if pa[k] != pb[k]} - {"summary", "measures"}, set())
                if pa["id"].startswith("orbit:maneuver:"):
                    seen += 1
                    self.assertTrue(pa["measures"]["storm_checked"])
                    self.assertEqual(pa["measures"]["storm"], {
                        "g_level": 4, "kp_max": 8.0, "from": "2026-12-09T06:00:00Z", "to": "2026-12-09T18:00:00Z",
                        "estimated": False, "kp_source": "noaa-swpc"})
                    self.assertIn("during a G3 or stronger geomagnetic storm", pa["summary"])
                    self.assertIn("not given as the cause", pa["summary"])
                    self.assertNotIn("storm", pb["summary"])
                    self.assertEqual([s["id"] for s in pa["sources"]], [s["id"] for s in pb["sources"]])
            self.assertEqual(seen, len(events))
            self.assertIn("Planetary Kp index: NOAA", a["attribution"])
            self.assertNotIn("Kp", b["attribution"])
            self.assertNotIn("GFZ", a["attribution"])
        finally:
            lane.tearDown()

    def test_words_for_each_case(self):
        self.assertEqual(feed._storm({"regime": "GEO"}), ("", {}))
        self.assertEqual(feed._storm({"storm_checked": True}), ("", {"storm_checked": True}))
        text, m = feed._storm({"storm_checked": False})
        self.assertIn("was not checked", text)
        self.assertEqual(m, {"storm_checked": False})
        text, m = feed._storm({"storm_checked": True, "storm": {
            "g": 3, "kp_max": 7.0, "from": "2026-11-20T00:00:00Z", "to": "2026-11-20T06:00:00Z", "estimated": True, "gfz": True}})
        self.assertIn("GFZ Helmholtz Centre for Geosciences", text)
        self.assertEqual((m["storm"]["kp_source"], m["storm"]["estimated"]), ("gfz-kp", True))
        at = {"t": "2026-12-09T06:00:00Z", "kp": 2.33, "status": "observed", "g": 0}
        text, m = feed._launch_kp(at)
        self.assertIn("was 2.33, below NOAA's first storm level, G1", text)
        self.assertEqual(m, {"kp_at_launch": 2.33, "g_level_at_launch": 0, "kp_source": "noaa-swpc"})
        self.assertEqual(feed._launch_kp({**at, "status": "nowcast", "source": "gfz"})[1]["kp_source"], "gfz-kp")
        self.assertEqual(feed._launch_kp({**at, "status": "estimated"}), ("", {}))  # the observed value follows
        self.assertEqual(feed._launch_kp(None), ("", {}))

    def test_no_history_marks_nothing_and_says_not_checked(self):
        events = [{"regime": "LEO", "from": "2026-12-09T08:00:00Z", "to": "2026-12-09T20:00:00Z"},
                  {"regime": "GEO", "from": "2026-12-09T08:00:00Z", "to": "2026-12-09T20:00:00Z"}]
        snap = {"maneuvers": {"events": events}, "swx": {}}
        with tempfile.TemporaryDirectory() as d:
            cli._space_environment(Path(d), snap)
        self.assertEqual(events[0], {**events[0], "storm_checked": False})
        self.assertNotIn("storm", events[0])
        self.assertNotIn("storm_checked", events[1])  # drag does not reach GEO: never marked, never "checked"
        self.assertEqual(snap["swx"], {})


class Pages(unittest.TestCase):
    def read(self, name):
        return (ROOT / "site_src" / name).read_text(encoding="utf-8")

    def test_panels_script_and_credit(self):
        for page, mount in (("reentries.html", 'id="swx-reentry"'), ("geo.html", 'id="swx-geo"')):
            html = self.read(page)
            self.assertIn(mount, html)
            self.assertIn('src="swx.js"', html)
        for page in ("reentries.html", "changes.html", "launches.html", "geo.html", "sources.html"):
            html = " ".join(self.read(page).split())
            self.assertIn("Space weather: read from", html)
            self.assertIn("NOAA Space Weather Prediction Center's", html)
            if page != "geo.html":  # the pages a Kp value can reach carry GFZ's credit too
                self.assertIn("GFZ Helmholtz Centre for Geosciences", html)
                self.assertIn("https://creativecommons.org/licenses/by/4.0/", html)
        for page in ("reentries.html", "changes.html", "launches.html"):  # swx.js loads before app.js hands it the snapshot
            html = self.read(page)
            self.assertLess(html.index('src="swx.js"'), html.index('src="app.js"'))

    def test_the_shared_line_is_at_the_top_of_the_reentries_and_geo_pages(self):
        self.assertTrue(self.read("tic-swx.js").startswith("/*! tic-swx.js v1.0 "))
        self.assertTrue(self.read("tic-swx.css").startswith("/*! tic-swx.css v1.0 "))
        for page, first_card in (("reentries.html", 'id="reentries"'), ("geo.html", 'id="globe"')):
            html = self.read(page)
            self.assertIn('<link rel="stylesheet" href="tic-swx.css">', html)
            self.assertLess(html.index('src="tic-time.js"'), html.index('src="tic-swx.js"'))
            self.assertLess(html.index("<p data-tic-swx hidden></p>"), html.index(first_card))
        self.assertNotIn("storm level\" : \"below G1", self.read("swx.js"))     # the levels are stated once

    def test_the_browser_may_read_noisefloor_and_nothing_else_new(self):
        csp = self.read("_headers")
        self.assertIn("connect-src 'self' https://cop.theintelligence.company https://noisefloor.theintelligence.company ", csp)
        js = self.read("swx.js")
        self.assertIn("https://noisefloor.theintelligence.company/data/swx/current.json", js)
        self.assertNotIn("noaa.gov", js)
        self.assertNotIn(' style="', js)
        self.assertNotIn("innerHTML", js)

    def test_wording(self):
        changes, sources, geo = (" ".join(self.read(p).split()) for p in ("changes.html", "sources.html", "geo.html"))
        app, js = self.read("app.js"), self.read("swx.js")
        self.assertIn('"During a G" + e.storm.g + " storm', app)
        self.assertIn("not given as the cause", app)
        self.assertIn("Storm span not checked", app)
        self.assertIn("the G5 of May 2024, drew the fewest listings", changes)
        self.assertIn("how long a storm lasted mattered more than its G level", changes)
        self.assertIn("The strongest storm drew the fewest listings", sources)
        self.assertIn("A storm's length mattered more than its G level", sources)
        self.assertIn("Orbit attributes no effect to any satellite", geo)
        self.assertIn("No current reading", js)
        for text in (app, js, changes, sources, geo):  # the reading is never given as a cause
            for bad in ("caused by the storm", "because of the storm", "due to the storm", "explains the change"):
                self.assertNotIn(bad, text)


if __name__ == "__main__":
    unittest.main()

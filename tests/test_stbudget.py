"""Which run asks Space-Track, the GEO pull log, the request count and the health of every source (orbit-2.91). Offline.
Run with: python -m unittest tests.test_stbudget"""
from __future__ import annotations

import gzip
import io
import contextlib
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import test_geo_region as TG  # noqa: E402  (its offline release)
from orbit import debrismap, feed, geo_region, spacetrack as st, stbudget, stcat  # noqa: E402

cli = TG.cli


def at(h, m=0, day=23):
    return datetime(2026, 12, day, h, m, tzinfo=timezone.utc)


class Turn(unittest.TestCase):
    def test_the_geo_slots(self):
        for t, held in ((at(1, 59), False), (at(2, 0), True), (at(3, 16), True), (at(3, 44), True), (at(3, 45), False),
                        (at(13, 59), False), (at(14, 0), True), (at(15, 44), True), (at(15, 45), False), (at(0, 55), False)):
            self.assertEqual(st.geo_slot(t) is not None, held, t)

    def test_a_query_just_before_a_slot_is_an_hour_old_when_the_pull_starts(self):
        self.assertGreaterEqual(st.SLOT_BEFORE_MIN, 60 + 10)   # the hour, and up to ten minutes from deciding to asking

    def test_the_dispatched_hours_are_outside_the_slots(self):
        for h in (0, 6, 12, 18):
            self.assertIsNone(st.watch_turn("workflow_dispatch", None, at(h, 57)))

    def test_a_push_or_the_fallback_asks_only_when_a_reading_was_missed(self):
        for ev in ("push", "schedule"):
            self.assertIn("was not missed", st.watch_turn(ev, "2026-12-23T12:57:00Z", at(16, 9)))
            self.assertIsNone(st.watch_turn(ev, "2026-12-23T06:57:00Z", at(16, 9)))   # 12:55 made no reading
        self.assertIsNone(st.watch_turn("workflow_dispatch", "2026-12-23T12:57:00Z", at(18, 57)))
        self.assertIn("under an hour", st.watch_turn("workflow_dispatch", "2026-12-23T18:30:00Z", at(18, 57)))
        self.assertIn("GEO pull's slot", st.watch_turn("schedule", None, at(14, 18)))


class Marks(unittest.TestCase):
    """shared_gp_busy reads the step that says whether a run asks."""

    def busy(self, now, shared, steps, status="completed", conclusion="success", started="2026-12-23T14:50:00Z"):
        url = shared[0]

        def get(u):
            if u == url:
                return {"workflow_runs": [{"id": 9, "status": status, "conclusion": conclusion, "run_started_at": started,
                                           "jobs_url": "jobs"}]}
            return {"jobs": [{"steps": steps}]}
        return st.shared_gp_busy(now, get, (shared,))

    @staticmethod
    def step(name, conclusion, done="2026-12-23T14:55:00Z", status="completed"):
        return {"name": name, "conclusion": conclusion, "completed_at": done, "status": status}

    def test_a_finished_update_run_that_did_not_ask_holds_nobody(self):
        steps = [self.step(st.UPDATE_MARK, "skipped"), self.step(st.UPDATE_STEP, "success")]
        self.assertIsNone(self.busy(at(15, 16), st.UPDATE, steps))
        steps[0] = self.step(st.UPDATE_MARK, "success")
        self.assertIn("under an hour ago", self.busy(at(15, 16), st.UPDATE, steps))

    def test_a_run_without_the_mark_counts_as_a_query(self):
        self.assertIn("under an hour ago", self.busy(at(15, 16), st.UPDATE, [self.step(st.UPDATE_STEP, "success")]))

    def test_a_cancelled_run_is_not_cleared_by_its_mark(self):
        steps = [self.step(st.GEO_STEP, "success"), self.step(st.GEO_MARK, "skipped")]
        self.assertIn("under an hour", self.busy(at(15, 16), st.GEO, steps, conclusion="cancelled"))
        self.assertIsNone(self.busy(at(15, 16), st.GEO, steps))

    def test_a_running_update(self):
        pending = [self.step(st.UPDATE_MARK, None, None, "queued")]
        self.assertIsNone(self.busy(at(15, 16), st.UPDATE, pending, "in_progress", None), "in a slot it will stand aside")
        self.assertIn("in_progress", self.busy(at(17, 30), st.UPDATE, pending, "in_progress", None))
        self.assertIsNone(self.busy(at(17, 30), st.UPDATE, [self.step(st.UPDATE_MARK, "skipped")], "in_progress", None))
        self.assertIn("in_progress", self.busy(at(15, 16), st.UPDATE, [self.step(st.UPDATE_MARK, "success")], "in_progress", None))

    def test_a_running_geo_pull_always_holds(self):
        self.assertIn("in_progress", self.busy(at(15, 16), st.GEO, [self.step(st.GEO_MARK, "skipped")], "in_progress", None))

    def test_the_workflows_carry_the_marks_in_place(self):
        upd = (ROOT / ".github/workflows/update.yml").read_text(encoding="utf-8")
        geo = (ROOT / ".github/workflows/geo.yml").read_text(encoding="utf-8")
        self.assertLess(upd.index("orbit.py spacetrack-turn"), upd.index(f'- name: "{st.UPDATE_MARK}"\n'))
        self.assertLess(upd.index(f'- name: "{st.UPDATE_MARK}"\n'), upd.index(f"- name: {st.UPDATE_STEP}\n"))
        self.assertLess(upd.index("tools/restore_state.py"), upd.index("orbit.py spacetrack-turn"))
        self.assertLess(geo.index(f"- name: {st.GEO_STEP}\n"), geo.index(f'- name: "{st.GEO_MARK}"\n'))
        self.assertIn("always() && steps.geo.outputs.asked == 'yes'", geo)
        self.assertIn("ORBIT_GP_TURN: ${{ steps.turn.outputs.ask }}", upd)

    def test_the_debris_query_stands_aside_in_a_slot(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIn("GEO pull's slot", debrismap.blocked(Path(tmp), at(2, 47), busy=lambda t: None))
            self.assertIsNone(debrismap.blocked(Path(tmp), at(17, 30), busy=lambda t: None))


class TurnStep(unittest.TestCase):
    def test_it_writes_the_answer_and_the_reason(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            cli._st_write(Path(tmp), "meta.json", {"last_gp_at": "2026-12-23T12:57:00Z"})
            for event, now, ask in (("push", at(16, 9), "no"), ("workflow_dispatch", at(18, 57), "yes")):
                out.write_text("")
                with mock.patch.dict(os.environ, {"GITHUB_OUTPUT": str(out), "GITHUB_EVENT_NAME": event}), \
                        mock.patch.object(cli, "ST_NOW", lambda: now), mock.patch.object(cli, "ST_SHARED", lambda t: None), \
                        contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(cli.spacetrack_turn(Path(tmp)), 0)
                self.assertTrue(out.read_text().startswith(f"ask={ask}\nwhy="), out.read_text())

    def test_a_collection_told_no_asks_nothing_and_counts_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "data"
            with mock.patch.dict(os.environ, {"ORBIT_GP_TURN": "no", "ORBIT_GP_WHY": "a reading was not missed", "ORBIT_WATCH": "5"}), \
                    mock.patch.object(cli.spacetrack, "credentials", return_value=("u", "p")), \
                    mock.patch.object(cli, "ST_CLIENT", side_effect=AssertionError("asked")):
                self.assertEqual(cli._lane_maneuver(data / "raw", {}, None), (None, [], "a reading was not missed"))
            log = cli._st_read(data, "requests.json", {})
            (jobs,) = log["days"].values()
            self.assertEqual(jobs["watch-list"], {"runs": 0, "requests": 0, "declined": {"fallback-not-needed": 1}})

    def test_reentry_messages_are_read_at_most_once_an_hour(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(cli.spacetrack, "credentials", return_value=("u", "p")), \
                mock.patch.object(cli, "ST_NOW", lambda: at(16, 30)), \
                mock.patch.object(cli, "ST_CLIENT", side_effect=AssertionError("asked")):
            raw = Path(tmp) / "data" / "raw"
            self.assertIsNone(cli._lane_decay(raw, {"decay": {"read_at": "2026-12-23T16:00:00Z"}}, None)[0])
            with self.assertRaises(AssertionError):
                cli._lane_decay(raw, {"decay": {"read_at": "2026-12-23T15:20:00Z"}}, None)


class PullLog(unittest.TestCase):
    """geo-log on the offline release: rows are added, never replaced, and a log that will not download is left alone."""
    OCT, NOV, NOW = TG.ReleaseGuard.OCT, TG.ReleaseGuard.NOV, TG.ReleaseGuard.NOW
    setUp, tearDown, archive = TG.ReleaseGuard.setUp, TG.ReleaseGuard.tearDown, TG.ReleaseGuard.archive

    def once(self, busy=None):
        out = Path(tempfile.mkdtemp(dir=self.tmp))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), mock.patch.object(cli, "ST_SHARED", lambda now, shared=None: busy), \
                mock.patch.dict(os.environ, {"GITHUB_EVENT_NAME": "workflow_dispatch"}):
            rc = cli.geo_pull("2026-11-26", out, True, getter=lambda url, timeout=60: b"[]")
            self.assertEqual(cli.geo_log(out), 0)
        self.log = buf.getvalue()
        return rc

    def rows(self):
        return json.loads(self.rel.path("2026.geo-pulls.json").read_text(encoding="utf-8"))["rows"]

    def test_a_skip_and_a_pull(self):
        self.once("Orbit's update run's GP query (run 7) was under an hour ago on the shared account")
        self.assertIn("::warning::GEO region skipped", self.log)
        self.once()
        a, b = self.rows()
        self.assertEqual((a["outcome"], a["requests"], b["outcome"]), ("skipped", 0, "landed"))
        self.assertIn("update run", a["reason"])
        self.assertIn("geo-log", self.archived)

    def test_a_failed_pull_is_logged(self):
        self.rel.fail = {self.NOV}
        self.assertEqual(self.once(), 1)
        self.assertEqual(self.rows()[-1]["outcome"], "failed")

    def test_a_log_that_does_not_download_is_left_alone(self):
        self.once()
        before = self.rel.path("2026.geo-pulls.json").read_bytes()
        self.rel.fail = {"2026.geo-pulls.json"}
        self.once("busy")
        self.assertIn("::warning::GEO pull log not written", self.log)
        self.assertEqual(self.rel.path("2026.geo-pulls.json").read_bytes(), before)


class Status(unittest.TestCase):
    ROWS = [{"at": "2026-12-23T03:16:00Z", "outcome": "landed", "reason": None, "requests": 3},
            {"at": "2026-12-23T10:10:00Z", "outcome": "not-needed", "reason": "no pull was missed", "requests": 0},
            {"at": "2026-12-23T15:16:00Z", "outcome": "skipped", "reason": "x was under an hour ago on the shared account", "requests": 0}]

    def test_a_missed_pull_shows_with_the_age(self):
        s = stbudget.pull_status(self.ROWS, "2026-12-23T03:16Z", at(18, 57))
        self.assertEqual((s["state"], s["missed"], s["last_missed"]["at"]), ("late", 1, "2026-12-23T15:16:00Z"))
        self.assertEqual(s["age_h"], 15.7)
        h = stbudget.geo_health(s, at(18, 57))
        self.assertIn("15.7 h old", h["detail"])
        self.assertIn("made no pull", h["detail"])

    def test_a_pull_on_time(self):
        s = stbudget.pull_status(self.ROWS, "2026-12-23T15:17Z", at(18, 57))
        self.assertEqual((s["state"], s["missed"], s["last_missed"]), ("up", 0, None))
        self.assertEqual(stbudget.pull_status([], None, at(1))["state"], "never")

    def test_the_count_adds_the_three_workflows(self):
        log = stbudget.record({}, at(12, 57), "watch-list", 3)
        stbudget.record(log, at(16, 9), "watch-list", declined="under 6.5 hours old, so a reading was not missed")
        b = stbudget.budget(log, self.ROWS, {"requests_by_day": {"2026-12-23": 4}}, {"requests_by_day": {"2026-12-23": 3}}, at(20))
        day = b["days"]["2026-12-23"]
        self.assertEqual(day["requests"], 13)
        self.assertEqual(day["jobs"]["geo-region"], {"runs": 1, "requests": 3, "declined": {"retry-not-needed": 1, "shared-account": 1}})
        self.assertEqual(stbudget.budget(log, [], None, None, at(20, day=31), days=3)["days"], {})


class Health(unittest.TestCase):
    NOW = "2026-12-23T18:55:00Z"

    def test_every_lane_source_has_an_entry_and_a_data_time(self):
        ok = {"status": "ok", "fetched_at": self.NOW}
        lanes = {lane: dict(ok) for lane in set(feed.SOURCE_LANES.values())}
        lanes["catalog"]["last_modified"] = {"satcat": "Tue, 22 Dec 2026 00:11:48 GMT"}
        read = {"read_at": self.NOW}
        h = feed.source_health({"generated_at": self.NOW, "lanes": lanes, "maneuvers": read, "payload_sets": read, "sats": read,
                                "imaging": read, "intelsat_pm": read, "decay": read, "counterspace": {"updated": "2026-02-17"},
                                "rpo": {"updated": "2026-02-17"}, "swx": {"generated": "2026-12-23T16:51:09Z"},
                                "nspoc": {"latest": {"published": "2026-12-17T15:25:14.000+00:00"}},
                                "navhealth": {"day": "2026-12-22", "metadata": {"last_modified": "Fri, 11 Dec 2026 14:40:00 GMT"}},
                                "navburns": {"source": {"last_modified": "Sun, 27 Dec 2026 10:34:23 GMT"}}, "planned": read})
        self.assertEqual(set(h), set(feed.SOURCE_LANES))
        self.assertEqual([k for k, v in h.items() if not v["data_as_of"]], [])
        self.assertEqual(h["gcat-mcdowell"]["data_as_of"], "2026-12-22T00:11:48Z")
        self.assertEqual(h["swf-rpo"]["data_as_of"], "2026-02-17T00:00:00Z")

    def test_every_lane_source_is_covered(self):
        named = {s for lane, ids in cli.LANE_SOURCE.items() for s in ids}
        self.assertEqual(named - set(feed.SOURCE_LANES), set())

    def test_an_old_reading_is_late_but_still_read(self):
        rec = {"status": "unchanged", "fetched_at": "2026-12-23T04:00:00Z", "checked_at": self.NOW, "note": "stood aside"}
        e = feed.source_health({"generated_at": self.NOW, "lanes": {"maneuver": rec}})["space-track"]
        self.assertEqual((e["state"], e["read_at"], e["last_ok"], e["checked_at"]),
                         ("late", "2026-12-23T04:00:00Z", self.NOW, self.NOW))
        self.assertIn("stood aside", e["detail"])

    def test_the_catalog_runs_sources(self):
        src = {"celestrak-satcat": {"read_at": "2026-12-23T17:34:19Z", "file_mtime": "2026-12-23 06:39:24 UTC"},
               "wikidata": {"read_at": "2026-12-10T17:35:08Z"},
               "wmo-oscar-space": {"read_at": "2026-12-19T17:34:58Z", "hold": {"at": "x", "code": 403, "url": "u", "until": None}}}
        h = stbudget.catalog_health({"satcat_read_at": "2026-12-23T17:30:36Z", "decay_read_at": "2026-12-20T17:30:36Z"}, src, None, at(18, 55))
        self.assertEqual({k: v["state"] for k, v in h.items()},
                         {"space-track-satcat": "up", "space-track-decay": "late", "celestrak-satcat": "up", "wikidata": "late",
                          "wmo-oscar-space": "failing"})
        self.assertEqual(h["celestrak-satcat"]["data_as_of"], "2026-12-23T06:39:24Z")
        self.assertIn("403", h["wmo-oscar-space"]["last_error"])

    def test_the_step_adds_them_and_the_feed_still_lints(self):
        from tic_doctrine import contract
        with tempfile.TemporaryDirectory() as tmp:
            site, geo, state = (Path(tmp) / n for n in ("site", "geo", "state"))
            for p in (site / "data", geo, state):
                p.mkdir(parents=True)
            (site / "data" / "feed.geojson").write_text(json.dumps({"health": {}, "features": []}))
            (geo / "2026-12-23.geo-region.json").write_text(json.dumps({"fetched_utc": "2026-12-23T03:16Z"}))
            (geo / "2026.geo-pulls.json").write_text(json.dumps({"rows": Status.ROWS}))
            (state / stcat.STATE_ASSET).write_text(json.dumps({"satcat_read_at": "2026-12-23T17:30:36Z"}))
            with mock.patch.object(cli, "ROOT", Path(tmp)), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(cli.source_health_step(site, geo, state), 0)
            h = json.loads((site / "data" / "feed.geojson").read_text())["health"]
            self.assertIn("space-track-geo", h)
            self.assertEqual(contract.check_health(h, strict=True), [])
            self.assertTrue((site / "data" / "spacetrack-requests.json").exists())


if __name__ == "__main__":
    unittest.main()

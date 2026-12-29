"""Reentry predictions in the feed (orbit-2.85): items orbit:reentry-forecast:<norad> from Space-Track's TIP messages.

The fixture is Space-Track's real TIP reply of 17 Nov 2026 (USSPACECOM, 18th Space Defense Squadron; basic SSA data
redistributed under USSPACECOM's blanket approval with this citation)."""
import json
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))

from tic_doctrine import contract, history, registers  # noqa: E402

from orbit import feed, tip  # noqa: E402

NOW = datetime(2026, 11, 17, 3, 30, tzinfo=timezone.utc)
ROWS = json.loads((ROOT / "tests" / "fixtures" / "spacetrack_tip_20261117.json").read_text(encoding="utf-8"))
OBJECTS = {"S53892": ["S53892", "53892", "2022-114", "P", "Starlink 5046", "2022 Sep 19", "", "", "O", "SPX", "US", ""]}


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def snap(now=NOW, read=None, lane=None, **extra):
    doc = {"attribution": tip.ATTRIBUTION, "read_at": iso(read or now), **tip.parse(ROWS, read or now, OBJECTS)}
    return {"generated_at": iso(now), "lanes": {"decay": lane or {"status": "ok", "fetched_at": iso(read or now)}},
            "decay": doc, "tip_error": tip.errors(tip.compact(ROWS)), **extra}


def forecasts(s):
    return {f["properties"]["measures"]["norad"]: f["properties"] for f in feed.build_feed(s)["features"]
            if f["properties"]["id"].startswith("orbit:reentry-forecast:")}


def one(**kw):
    """A snapshot with a single made-up prediction."""
    o = {"norad": 99999, "msg_epoch": "2026-11-17T02:00:00Z", "decay_epoch": "2026-11-17T12:00:00Z",
         "window_min": 120, "passed": False, "high_interest": False, "messages": 1, "next_report_h": 6, **kw}
    s = snap()
    s["decay"]["objects"] = [o]
    return s


class Items(unittest.TestCase):
    def test_the_items_are_the_cards_open_windows(self):
        s = snap()
        got = forecasts(s)
        self.assertEqual(set(got), {o["norad"] for o in s["decay"]["objects"] if not o["passed"]})
        for o in s["decay"]["objects"]:
            if not o["passed"]:
                m = got[o["norad"]]["measures"]
                self.assertEqual((m["predicted_at"], m["window_min"], m["message_at"]),
                                 (o["decay_epoch"], o["window_min"], o["msg_epoch"]))

    def test_shape(self):
        p = forecasts(snap())[53892]
        self.assertEqual(p["id"], "orbit:reentry-forecast:53892")
        self.assertEqual(p["subject_id"], p["id"])
        self.assertEqual((p["event_start"], p["event_end"]), ("2026-11-17T07:59:00Z", "2026-11-17T09:59:00Z"))
        self.assertEqual(p["valid_until"], "2026-11-17T09:59:00Z")
        self.assertEqual(p["data_as_of"], p["measures"]["message_at"])
        self.assertEqual((p["measures"]["payload"], p["measures"]["object_type"], p["countries"], p["place_basis"]),
                         (True, "payload", ["US"], "named"))
        self.assertEqual(p["title"], "Predicted reentry: Starlink 5046 (payload, US), 2026-11-17 08:59 UTC ± 60 min "
                                     "(USSPACECOM)")
        self.assertIn(tip.ATTRIBUTION, p["summary"])

    def test_never_presented_as_observed_and_no_probability(self):
        for p in forecasts(snap()).values():
            self.assertTrue(p["title"].startswith("Predicted reentry: "))
            self.assertIn("a prediction, not an observed reentry", p["summary"])
            self.assertEqual((p["measures"]["record_type"], p["measures"]["observed"]), ("prediction", False))
            self.assertEqual((p["kind"], p["tier"]), ("observation", "routine"))
            self.assertNotIn("probability", p)

    def test_an_object_gcat_does_not_list_is_not_called_a_payload_or_not(self):
        p = forecasts(one())[99999]
        self.assertIsNone(p["measures"]["payload"])
        self.assertIn("NORAD 99999 (type not listed)", p["title"])
        self.assertEqual(p["countries"], [])
        self.assertFalse(forecasts(one(type="R2", name="x"))[99999]["measures"]["payload"])

    def test_no_window_given(self):
        p = forecasts(one(window_min=None))[99999]
        self.assertEqual(p["event_start"], p["event_end"])
        self.assertIn("gives no window", p["summary"])
        self.assertNotIn("±", p["title"])

    def test_contract(self):
        doc = feed.build_feed(snap())
        regs = registers.ids(ROOT / "doctrine")
        for f in doc["features"]:
            errs = [m for _, sev, m in contract.check(f, regs, rev="2.2") if sev == "error"]
            self.assertEqual(errs, [], f["properties"]["id"])
        self.assertIn("TIP messages", doc["attribution"])
        self.assertIn("blanket approval", doc["licence"])


class Leaving(unittest.TestCase):
    def test_a_window_that_closed_since_the_reading_is_out(self):
        self.assertIn(53892, forecasts(snap(now=datetime(2026, 11, 17, 9, 0, tzinfo=timezone.utc), read=NOW)))
        self.assertNotIn(53892, forecasts(snap(now=datetime(2026, 11, 17, 10, 0, tzinfo=timezone.utc), read=NOW)))

    def test_a_confirmed_reentry_is_out(self):
        self.assertIn(99999, forecasts(one()))
        after = one(msg_epoch="2026-11-17T03:30:00Z", decay_epoch="2026-11-17T03:29:30Z", window_min=1)
        self.assertEqual(forecasts(after), {}, "TIP's message after the reentry")
        checked = one()
        checked["tip_check"] = {"objects": [{"norad": 99999, "after": {"decay_epoch": "2026-11-17T01:00:00Z"}}]}
        self.assertEqual(forecasts(checked), {})
        dated = one()
        dated["reentries"] = [{"norad": "99999", "type": "payload", "state": "US", "name": "x",
                               "reentry_date": "2026-11-17"}]
        self.assertEqual(forecasts(dated), {})

    def test_a_reading_a_day_old_gives_none(self):
        late = one(decay_epoch="2026-11-19T12:00:00Z")
        self.assertEqual(forecasts(late)[99999]["valid_until"], iso(NOW + timedelta(hours=24)))
        late["generated_at"] = iso(NOW + timedelta(hours=24))
        self.assertEqual(forecasts(late), {})
        self.assertEqual(forecasts({"generated_at": iso(NOW), "decay": {}}), {})


class Record(unittest.TestCase):
    def test_the_row_is_the_one_for_the_time_left(self):
        row = {"from_h": 6, "to_h": 12, "predictions": 45, "inside": 35, "median_miss_min": 48, "p90_miss_min": 165}
        s = one()                                                          # issued 10 hours before
        s["tip_error"] = {"bins": [{"from_h": 2, "to_h": 6, "predictions": 47, "inside": 1, "median_miss_min": 1}, row]}
        p = forecasts(s)[99999]
        self.assertEqual(p["measures"]["tip_record"]["predictions"], 45)
        self.assertIn("issued 6 to 12 hours before the reentry: 35 of 45 had the reentry inside their window, and the "
                      "median miss was 48 min.", p["summary"])
        row["predictions"] = 9
        p = forecasts(s)[99999]
        self.assertNotIn("tip_record", p["measures"])
        self.assertNotIn("Orbit's count", p["summary"])


class Health(unittest.TestCase):
    def test_its_own_lane(self):
        s = snap(lane={"status": "failed", "error": "OSError: down", "failed_at": iso(NOW), "fetched_at": iso(NOW),
                       "from_previous": True})
        s["lanes"]["maneuver"] = {"status": "ok", "fetched_at": iso(NOW)}
        doc = feed.build_feed(s)
        self.assertEqual(history.lanes_ok(doc["health"]), {"space-track"})
        item = next(f for f in doc["features"] if "reentry-forecast" in f["properties"]["id"])
        self.assertEqual(history.lane(item), "space-track-tip")
        self.assertEqual(doc["health"]["space-track-tip"]["state"], "failing")
        self.assertIsNotNone(doc["health"]["space-track-tip"]["data_as_of"])
        self.assertIsNone(doc["health"]["space-track"]["data_as_of"])


if __name__ == "__main__":
    unittest.main()

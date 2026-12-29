"""Intelsat's post-manoeuvre sets (orbit/intelsat.py, orbit-2.76): the [PM] mark is read from the name, epochs are
kept to the second, sets accrue across reads, and the lane keeps them privately and publishes counts only."""
import importlib.util
import json
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from orbit import intelsat  # noqa: E402


def row(name, norad, epoch, n=1.0027):
    return {"OBJECT_NAME": name, "OBJECT_ID": "2001-039A", "EPOCH": epoch, "MEAN_MOTION": n, "ECCENTRICITY": 0.0007,
            "INCLINATION": 6.55, "NORAD_CAT_ID": norad, "DATA_SOURCE": "Intelsat-11P"}


FILE = [row("INTELSAT 902", 26900, "2026-12-07T00:00:00.000000"),
        row("INTELSAT 902 [PM]", 26900, "2026-12-14T12:08:00.000038"),
        row("INTELSAT 904 [PM]", 27380, "2026-12-08T20:39:59.999990"),
        row("GALAXY 16 (G-16)", 29236, "2026-12-07T00:00:00.000000")]


def body(rows):
    return json.dumps(rows).encode("utf-8")


class Parse(unittest.TestCase):
    def test_pm_mark_and_epochs(self):
        doc = intelsat.parse(body(FILE))
        self.assertEqual((doc["sets_in_file"], doc["satellites_in_file"]), (4, 3))
        self.assertEqual([(s["norad"], s["name"], s["epoch"]) for s in doc["pm"]],
                         [(26900, "INTELSAT 902", "2026-12-14T12:08:00Z"), (27380, "INTELSAT 904", "2026-12-08T20:40:00Z")])

    def test_empty_file_fails(self):
        for bad in (b"[]", b"{}"):
            with self.assertRaises(ValueError):
                intelsat.parse(bad)


class Merge(unittest.TestCase):
    def test_sets_accrue_and_keep_their_first_sighting(self):
        a = intelsat.merge(None, intelsat.parse(body(FILE)), "2026-12-10T03:31:00Z")
        later = [row("INTELSAT 902", 26900, "2026-12-15T00:00:00.000000"),
                 row("INTELSAT 904 [PM]", 27380, "2026-12-08T20:40:00.000004"),
                 row("GALAXY 16 (G-16) [PM]", 29236, "2026-12-20T06:00:00.000000")]
        b = intelsat.merge(a, intelsat.parse(body(later)), "2026-12-10T09:41:00Z")
        self.assertEqual(b["reads"], 2)
        self.assertEqual(b["first_read"], "2026-12-10T03:31:00Z")
        self.assertEqual(len(b["sets"]), 3, "902's [PM] set left the file and is kept; 904's is the same set")
        s904 = b["sets"]["27380|2026-12-08T20:40:00Z"]
        self.assertEqual((s904["first_seen"], s904["last_seen"]), ("2026-12-10T03:31:00Z", "2026-12-10T09:41:00Z"))
        summ = intelsat.summary(b, intelsat.parse(body(later)), "2026-12-10T09:41:00Z")
        self.assertEqual((summ["pm_in_file"], summ["pm_epoch_ahead"], summ["pm_kept"], summ["pm_satellites_kept"]),
                         (2, 1, 3, 3))
        self.assertNotIn("sets", summ)


def _tool():
    spec = importlib.util.spec_from_file_location("orbit_tool", ROOT / "tools" / "orbit.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


class Lane(unittest.TestCase):
    def test_lane_keeps_sets_privately_and_publishes_counts(self):
        tool = _tool()
        calls = []

        def getter(url, timeout=120):
            calls.append(url)
            return body(FILE)
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / "data" / "raw"
            res, recs, note = tool._lane_pmsets(raw, {}, getter)
            self.assertEqual(calls, [intelsat.URL])
            self.assertEqual(res["intelsat_pm"]["pm_kept"], 2)
            self.assertNotIn("sets", res["intelsat_pm"])
            kept = json.loads((Path(tmp) / "data" / tool.PMSETS).read_text(encoding="utf-8"))
            self.assertEqual(kept["format"], intelsat.FORMAT)
            self.assertEqual(len(kept["sets"]), 2)
            self.assertIn("state", tool.PMSETS.parts)

    def test_repeat_download_403_keeps_what_was_kept(self):
        tool = _tool()

        def refused(url, timeout=120):
            raise urllib.error.HTTPError(url, 403, "Forbidden", {}, None)
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / "data" / "raw"
            res, recs, note = tool._lane_pmsets(raw, {"intelsat_pm": {"pm_kept": 2}}, refused)
            self.assertIsNone(res)
            self.assertIn("403", note)
            with self.assertRaises(urllib.error.HTTPError):
                tool._lane_pmsets(raw, {}, refused)

    def test_a_celestrak_stop_stands_the_lane_down(self):
        tool = _tool()
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "data"
            stop = data / tool.SATS_STOP
            stop.parent.mkdir(parents=True)
            stop.write_text(json.dumps({"code": 403, "at": "2026-12-10T00:00:00Z", "url": "x"}), encoding="utf-8")
            with self.assertRaises(Exception):
                tool._lane_pmsets(data / "raw", {}, lambda url, timeout=120: self.fail("no request while stopped"))


if __name__ == "__main__":
    unittest.main()

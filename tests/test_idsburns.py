"""Low-orbit manoeuvre records of the International DORIS Service (orbit/idsburns.py) and the score made with them
(tools/leo_burn_score.py), orbit-2.105. The lines here are made up in the files' layout. No network."""
import json
import math
import random
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import leo_burn_score as L  # noqa: E402
from orbit import idsburns as I, maneuver  # noqa: E402

UTC = timezone.utc


def burn(at: str, seconds: float, radial=0.0, along=0.0, cross=0.0) -> str:
    return " ".join([at, f"{seconds:.13e}", f"{radial:.13e}", f"{along:.13e}", f"{cross:.13e}"] + ["00.0000000000000e+00"] * 6)


def line(sat: str, *burns: str, order="006") -> str:
    return f"{sat} 2026 354 23 19 2026 354 23 19     {order} {len(burns)} " + " ".join(burns)


class Clock(unittest.TestCase):
    def test_tai_is_37_seconds_ahead(self):
        """A burn recorded at 23:19:13.6 TAI was announced for 23:18:36 UTC."""
        m = I.parse(line("JASO3", burn("2026 354 23 19 13.632", 0, along=0.00373), order="007").encode(), "JASO3")[0]
        self.assertEqual(m["burns"][0]["at"], datetime(2026, 12, 20, 23, 18, 36, 632000, UTC))

    def test_leap_seconds(self):
        for tai, utc in ((datetime(2017, 1, 1, 0, 0, 37), datetime(2017, 1, 1)), (datetime(2017, 1, 1, 0, 0, 35), datetime(2016, 12, 31, 23, 59, 59)),
                         (datetime(2016, 2, 22, 9, 30, 26), datetime(2016, 2, 22, 9, 29, 50)), (datetime(2014, 6, 1, 0, 0, 35), datetime(2014, 6, 1)),
                         (datetime(2026, 1, 1, 0, 0, 10), datetime(2025, 12, 31, 23, 59, 33))):
            self.assertEqual(I.tai_to_utc(tai), utc.replace(tzinfo=UTC), tai)
        with self.assertRaises(ValueError):
            I.tai_to_utc(datetime(1998, 1, 1))

    def test_the_day_of_year_and_the_span(self):
        m = I.parse(line("SEN3A", burn("2026 001 00 00 10.000", 20, along=0.01)).encode(), "SEN3A")[0]
        self.assertEqual((m["from"], m["to"]), (datetime(2025, 12, 31, 23, 59, 23, tzinfo=UTC), datetime(2025, 12, 31, 23, 59, 43, tzinfo=UTC)))


class Reading(unittest.TestCase):
    def test_refusals(self):
        good = line("SEN3A", burn("2026 350 08 30 37.000", 2.5, along=0.004))
        for bad in (good.replace("SEN3A", "SEN3B"), good.replace(" 006 ", " 005 "), good + " 1.0", good.replace(" 006 1 ", " 006 2 "), "",
                    "<html><body>Not found</body></html>"):
            with self.assertRaises(ValueError, msg=bad[:40]):
                I.parse(bad.encode(), "SEN3A")

    def test_a_pair_half_an_orbit_apart_cancels(self):
        rev = 12.876                       # revolutions a day: one and a half orbits take 10,065 s
        a = datetime(2026, 12, 1, tzinfo=UTC)
        pair = lambda gap, second: {"burns": [{"at": a, "seconds": 500, "radial": 0, "along": 0, "cross": 1.68},
                                              {"at": a + timedelta(seconds=gap), "seconds": 500, "radial": 0, "along": 0, "cross": second}]}
        half = 86400 / rev / 2
        self.assertAlmostEqual(I.total_ms(pair(3 * half, 1.68)), 3.36)
        self.assertLess(I.net_ms(pair(3 * half, 1.68), rev)["net"], 1e-9)
        self.assertAlmostEqual(I.net_ms(pair(3 * half, -1.68), rev)["net"], 3.36)      # opposite signs add up instead
        self.assertAlmostEqual(I.net_ms(pair(2 * half, 1.68), rev)["net"], 3.36)       # a whole orbit apart
        self.assertAlmostEqual(I.net_ms(pair(half / 2, 1.68), rev)["net"], 1.68 * math.sqrt(2))

    def test_along_track_parts_keep_their_sign(self):
        a = datetime(2026, 12, 1, tzinfo=UTC)
        m = {"burns": [{"at": a, "seconds": 5, "radial": 0, "along": x, "cross": 0} for x in (0.01, -0.004)]}
        self.assertAlmostEqual(I.net_ms(m, 14)["along"], 0.006)
        self.assertAlmostEqual(I.total_ms(m), 0.014)


class Score(unittest.TestCase):
    START = datetime(2026, 11, 20, 14, tzinfo=UTC)

    def sets(self, step_ms: float, on_day: int, days=30) -> list:
        """One set a day of a quiet orbit with a little scatter, raised by a burn of step_ms between two sets."""
        out, a, rnd = [], 7180.0, random.Random(7)
        for d in range(days):
            if d == on_day:
                a += 2 * a * step_ms / (math.sqrt(maneuver.MU / a) * 1000)
            n = math.sqrt(maneuver.MU / (a + rnd.gauss(0, 0.0003)) ** 3) * 86400 / (2 * math.pi)
            t = self.START + timedelta(days=d)
            out.append([L._iso(t), n, 0.0001 + rnd.gauss(0, 1e-7), 98.6 + rnd.gauss(0, 1e-5), (10 + 0.98 * d) % 360, 90.0, 270.0, ""])
        return out

    def run_score(self, step_ms, record_day=14, **kw):
        at = self.START + timedelta(days=record_day - 0.5)
        records = {41335: [{"from": at, "to": at, "burns": [{"at": at, "seconds": 0, "radial": 0, "along": step_ms, "cross": 0}]}]}
        return L.score(records, {41335: self.sets(step_ms, 14, **kw)}, datetime(2026, 12, 28, tzinfo=UTC))

    def test_a_small_burn_is_visible_and_not_listed(self):
        d = self.run_score(0.010)
        self.assertEqual((d["all"]["testable"], d["all"]["found"], d["all"]["visible"]), (1, 0, 1))
        self.assertEqual(d["rows"][0]["size"], "10 to 20 mm/s")
        self.assertNotIn("found_share", d["all"])                 # one manoeuvre gives no rate
        self.assertAlmostEqual(d["rows"][0]["pairs"][0]["ms"], 0.010, delta=0.001)

    def test_a_larger_burn_is_listed(self):
        d = self.run_score(0.080)
        self.assertEqual((d["all"]["found"], d["unmatched"]), (1, []))

    def test_a_change_with_no_record_near_is_unmatched(self):
        d = self.run_score(0.080, record_day=5)
        self.assertEqual((d["all"]["found"], len(d["unmatched"]), d["marked_pairs_unmatched"]), (0, 1, 1))

    def test_not_testable_without_sets_around_it(self):
        t = [self.START + timedelta(days=d) for d in range(12)]
        m = lambda day: {"from": self.START + timedelta(days=day), "to": self.START + timedelta(days=day)}
        self.assertIsNone(L.why_not(t, m(5.5)))
        self.assertIn("after it", L.why_not(t, m(10.5)))
        self.assertIn("before it", L.why_not(t, m(20)))
        self.assertIn("needed", L.why_not(t[:5], m(2)))

    def test_the_published_result_is_the_files_own(self):
        d = json.loads((ROOT / "docs" / "validation" / "leo-maneuvers.json").read_text(encoding="utf-8"))
        text = (ROOT / "docs" / "validation" / "leo-maneuvers.md").read_text(encoding="utf-8")
        self.assertEqual((d["schema"], len(d["rows"]), d["all"]["found"], d["all"]["visible"], len(d["unmatched"])),
                         (L.SCHEMA, d["manoeuvres"], 0, 17, 0))
        self.assertEqual(max(r["net_ms"] for r in d["rows"]), 0.0139)
        for r in d["rows"]:
            self.assertIn(f"{r['net_ms'] * 1000:.1f}", text)

    def test_the_tool_reads_files_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            sets = Path(tmp)
            (sets / "a.json").write_text(json.dumps({"fields": ["norad", "epoch", "n", "e", "i", "raan", "argp", "ma"], "rows": [
                [41335, "2026-12-01T00:00:00.123", 14.2, 0.0001, 98.6, 1, 2, 3], [5, "2026-12-01T00:00:00", 14.2, 0.0001, 98.6, 1, 2, 3]]}))
            held = L.read_sets(sets, {41335})
        self.assertEqual((list(held), held[41335][0][:2]), ([41335], ["2026-12-01T00:00:00Z", 14.2]))


if __name__ == "__main__":
    unittest.main()

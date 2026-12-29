"""The change detector against CODE's manoeuvre list (tools/nav_burn_score.py, orbit-2.104): the rule on made-up sets, and the
published result against its own rows and the validation document."""
import gzip
import json
import math
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import nav_burn_score as S  # noqa: E402
from orbit import maneuver  # noqa: E402

START = datetime(2026, 11, 1, 6, tzinfo=timezone.utc)
UNTIL = START + timedelta(days=40)
BURN = 20.3           # days after START
META = {"satellites": {"G067": {"norad": 39741, "name": "NAVSTAR 70"}, "E210": {"norad": 41550, "name": "GALILEO 13"}},
        "prn": [["G06", "G067", "2014-05-17T00:00:00Z", None], ["E01", "E210", "2016-05-24T00:00:00Z", "2026-01-01T00:00:00Z"]]}


def at(days):
    return maneuver._iso(START + timedelta(days=days))


def sets(n=2.0056, i=55.0, days=range(40), burn=BURN):
    """One set a day with a little noise; the mean motion steps at `burn`."""
    out = {}
    for d in days:
        step = 0.0002 if burn is not None and d > burn else 0.0
        out[at(d)] = [at(d), n + step + 1e-8 * math.sin(3 * d), 0.005 + 1e-7 * math.sin(5 * d), i + 1e-5 * math.sin(2 * d),
                      (100 - 0.04 * d) % 360, 50.0, 10.0, ""]
    return out


def row(days, norad=39741, prn="G06"):
    return {"norad": norad, "prn": prn, "name": "NAVSTAR 70", "at": at(days), "approximate": False}


class Rule(unittest.TestCase):
    def run_one(self, listed, held=None):
        return S.score(listed, META, {39741: held or sets()}, UNTIL)["medium"]

    def test_found(self):
        b = self.run_one([row(BURN)])
        self.assertEqual((b["satellites"], b["systems"], b["first_set"], b["testable"], b["found"], b["missed"], b["unmatched_count"]),
                         (1, {"GPS": 1}, at(0), 1, 1, 0, 0))
        self.assertIsNone(b["found_share"])                      # one manoeuvre gives no rate
        self.assertLess(b["maneuvers"][0]["near_share"], 0.1)

    def test_a_manoeuvre_two_days_off_is_missed_and_the_change_is_unmatched(self):
        b = self.run_one([row(BURN + 2.5)])
        self.assertEqual((b["found"], b["missed"], b["found_72h"], b["unmatched_count"], b["unmatched_satellites"]), (0, 1, 1, 1, 1))
        self.assertEqual((b["unmatched"][0]["prn"], b["unmatched"][0]["from"]), ("G06", at(20)))

    def test_no_sets_after_it_is_not_tested(self):
        b = self.run_one([row(BURN)], sets(days=[*range(21), *range(28, 40)]))
        self.assertEqual((len(b["maneuvers"]), b["testable"], b["found"], b["missed"]), (1, 0, 0, 0))
        self.assertIn("5 days after", b["maneuvers"][0]["why_not"])

    def test_why_not(self):
        some = lambda days: [v for _, v in sorted(sets(days=days).items())]  # noqa: E731
        self.assertIsNone(S.why_not(some(range(12)), at(5.5)))
        self.assertIn("11 needed", S.why_not(some(range(10)), at(5.5)))
        self.assertIn("before", S.why_not(some(range(10, 30)), at(9.5)))
        self.assertIn("1 sets in", S.why_not(some(range(12)), at(10.5)))

    def test_groups(self):
        g = lambda n, i: S.group(list(sets(n, i, range(2)).values()))  # noqa: E731
        self.assertEqual([g(2.0056, 55), g(1.0027, 55), g(1.0027, 3), g(15.5, 51)], ["medium", "inclined-synchronous", None, None])

    def test_only_a_satellite_with_a_number_at_the_time_counts(self):
        out = S.score([], META, {41550: sets(1.7047, 56), 5: sets()}, UNTIL)
        self.assertEqual([b["satellites"] for b in out.values()], [0, 0])

    def test_reading_joins_both_files_and_counts_an_epoch_once(self):
        with tempfile.TemporaryDirectory() as d:
            a = {"cols": ["norad", "epoch", "n", "e", "i", "raan", "argp", "ma"], "rows": [[39741, at(0), 2, 0, 55, 1, 2, 3], [7, at(0), 2, 0, 55, 1, 2, 3]]}
            b = {"fields": ["norad", "epoch", "n", "e", "i", "raan", "argp", "M"], "rows": [[39741, at(0)[:-1] + ".000000", 2, 0, 55, 1, 2, 3], [39741, at(1), 2, 0, 55, 1, 2, 3]]}
            (Path(d) / "a.json").write_text(json.dumps(a), encoding="utf-8")
            (Path(d) / "b.json.gz").write_bytes(gzip.compress(json.dumps(b).encode()))
            held = S.read_sets([Path(d)], {39741})
        self.assertEqual({k: sorted(v) for k, v in held.items()}, {39741: [at(0), at(1)]})


class Published(unittest.TestCase):
    doc = json.loads((ROOT / "site_src" / "nav-maneuver-score.json").read_text(encoding="utf-8"))

    def test_counts_come_from_the_rows(self):
        self.assertEqual(self.doc["schema"], S.SCHEMA)
        for g, b in self.doc["groups"].items():
            with self.subTest(g):
                test = [m for m in b["maneuvers"] if m["testable"]]
                self.assertEqual((b["testable"], b["found"], b["missed"], b["found_72h"]),
                                 (len(test), sum(m["found"] for m in test), sum(not m["found"] for m in test), sum(m["found_72h"] for m in test)))
                self.assertEqual((b["unmatched_count"], b["unmatched_satellites"]), (len(b["unmatched"]), len({u["norad"] for u in b["unmatched"]})))
                self.assertEqual(b["satellites"], sum(b["systems"].values()))
                self.assertEqual(b["found_share"] is None, b["testable"] < S.RATE_FROM)

    def test_the_document_and_the_method_give_the_same_counts(self):
        text = (ROOT / "docs" / "validation" / "navigation-maneuvers.md").read_text(encoding="utf-8")
        m, s = self.doc["groups"]["medium"], self.doc["groups"]["inclined-synchronous"]
        for line in (f"| Testable | {m['testable']} | {s['testable']} |", f"| Found within 12 hours | {m['found']} | {s['found']} |",
                     f"| Found within 72 hours | {m['found_72h']} | {s['found_72h']} |", f"| Satellite-days | {m['satellite_days']:,} | {s['satellite_days']:,} |",
                     f"| Manoeuvres CODE lists in the period | {len(m['maneuvers'])} | {len(s['maneuvers'])} |",
                     f"| Unmatched changes | {m['unmatched_count']} on {m['unmatched_satellites']} satellites | {s['unmatched_count']} on {s['unmatched_satellites']} satellites |"):
            self.assertIn(line, text)
        method = " ".join((ROOT / "doctrine" / "method.md").read_text(encoding="utf-8").split())
        self.assertIn(f"{m['unmatched_count']} unmatched changes on {m['unmatched_satellites']} of {m['satellites']} satellites", method)
        self.assertIn(f"{s['unmatched_count']} unmatched changes on {s['unmatched_satellites']} of {s['satellites']} satellites", method)

    def test_it_carries_the_credit_and_the_limits(self):
        for word in ("CODE", "USSPACECOM", "CelesTrak", "IGS", "Not for operational use"):
            self.assertIn(word, self.doc["attribution"])
        self.assertEqual(self.doc["limits"], S.LIMITS)


if __name__ == "__main__":
    unittest.main()

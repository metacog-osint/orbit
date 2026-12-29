"""Offline tests for orbit/case_history.py: the gp_history pull of GEO callout cases (no network)."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from orbit import case_history as H  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def case(cid, ids, start, end, scope="history"):
    return {"id": cid, "scope": scope, "pull": {"ids": ids, "start": start, "end": end}, "expect": []}


class FakeClient:
    def __init__(self):
        self.calls, self.log = [], []

    def login(self):
        self.log.append("login")

    def logout(self):
        self.log.append("logout")

    def query(self, cls, ids, extra=""):
        self.calls.append((cls, list(ids), extra))
        return [{"NORAD_CAT_ID": str(i), "EPOCH": "2020-01-02T00:00:00"} for i in ids]


class CaseHistoryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        self.cases = [case("A1", None, None, None, scope="held"),
                      case("B5", [44625, 26824], "2020-01-01", "2020-04-30"),
                      case("B6", [46113, 28358], "2021-03-01", "2021-04-30")]
        self.cases[0]["pull"] = None

    def tearDown(self):
        self.tmp.cleanup()

    def test_epoch_range_covers_the_end_day(self):
        self.assertEqual(H.epoch_extra("2020-01-01", "2020-04-30"), "/EPOCH/2020-01-01--2020-05-01")

    def test_pulls_each_missing_case_once_and_stores_it(self):
        c = FakeClient()
        done = H.pull(self.cases, self.dir, c, wait=lambda: 0, say=lambda *_: None)
        self.assertEqual(done, {"B5": 2, "B6": 2})
        self.assertEqual(c.calls[0], ("gp_history", [44625, 26824], "/EPOCH/2020-01-01--2020-05-01"))
        self.assertEqual(c.log, ["login", "logout"])
        stored = json.load(open(os.path.join(self.dir, "B5_2020-01-01_2020-04-30.json"), encoding="utf-8"))
        self.assertEqual(len(stored), 2)
        again = FakeClient()
        self.assertEqual(H.pull(self.cases, self.dir, again, wait=lambda: 0, say=lambda *_: None), {})
        self.assertEqual(again.calls, [])
        self.assertEqual(again.log, [])

    def test_only_limits_the_cases_and_refuses_unknown_ids(self):
        c = FakeClient()
        H.pull(self.cases, self.dir, c, only=["B6"], wait=lambda: 0, say=lambda *_: None)
        self.assertEqual([x[1] for x in c.calls], [[46113, 28358]])
        with self.assertRaises(ValueError):
            H.missing(self.cases, self.dir, only=["A1"])

    def test_more_than_four_requests_refused_before_login(self):
        many = [case(f"B{k}", [k], "2020-01-01", "2020-01-31") for k in range(5)]
        c = FakeClient()
        with self.assertRaises(ValueError):
            H.pull(many, self.dir, c, wait=lambda: 0, say=lambda *_: None)
        self.assertEqual(c.log, [])

    def test_logout_after_a_failed_query(self):
        class Failing(FakeClient):
            def query(self, cls, ids, extra=""):
                raise RuntimeError("Space-Track gp_history: error")
        c = Failing()
        with self.assertRaises(RuntimeError):
            H.pull(self.cases, self.dir, c, wait=lambda: 0, say=lambda *_: None)
        self.assertEqual(c.log, ["login", "logout"])
        self.assertEqual(os.listdir(self.dir), [])

    def test_the_c5_cases_fit_one_run(self):
        spec = json.load(open(os.path.join(ROOT, "docs", "validation", "geo-callouts-cases.json"), encoding="utf-8"))
        c5 = sorted({c["id"] for c in spec["cases"] if c["scope"] == "history"
                     for e in c["expect"] if e["rule"] == "C5"})
        self.assertEqual(c5, ["B10", "B5", "B6", "B9"])
        self.assertLessEqual(len(c5), H.MAX_REQUESTS)


if __name__ == "__main__":
    unittest.main()

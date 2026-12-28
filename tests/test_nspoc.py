"""The UK National Space Operations Centre's monthly figures (orbit/nspoc.py, orbit-2.102), on GOV.UK's own reply for the
reports on October and November 2026 and the search that listed them (read 28 Dec 2026)."""
import importlib.util
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))

from orbit import gcat, nspoc as N  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "nspoc"
NOV = (FIX / "report_2026-11.json").read_bytes()
OCT = (FIX / "report_2026-10.json").read_bytes()
SEARCH = (FIX / "search.json").read_bytes()


def changed(body, old, new):
    doc = json.loads(body)
    assert old in doc["details"]["body"], old
    doc["details"]["body"] = doc["details"]["body"].replace(old, new)
    return json.dumps(doc).encode("utf-8")


class Parse(unittest.TestCase):
    def test_november(self):
        r = N.parse(NOV)
        self.assertEqual(r["month"], "2026-11")
        self.assertEqual((r["satellites"], r["rocket_bodies"], r["debris"]), (61, 5, None))
        self.assertEqual(r["series"]["reentries"]["2026-11"], 66)
        self.assertEqual(r["series"]["reentries"]["2025-12"], 52)
        self.assertEqual(r["series"]["collision_risks_uk"]["2026-11"], 1179)
        self.assertEqual(r["series"]["tracked_objects"]["2026-11"], 35648)
        self.assertEqual((r["net_added"], r["breakups"]), (130, 0))
        self.assertEqual(len(r["series"]["reentries"]), 12)

    def test_october(self):
        r = N.parse(OCT)
        self.assertEqual((r["satellites"], r["rocket_bodies"], r["debris"]), (46, 7, 3))
        # The report's sentence says 59 objects; its caption and its parts say 56.
        self.assertEqual((r["stated_reentries"], r["series"]["reentries"]["2026-10"]), (59, 56))
        self.assertEqual(r["series"]["collision_risks_uk"]["2025-11"], 2472)
        self.assertEqual(r["net_added"], 201)

    def test_counted_breakups_and_the_older_no_new_wording(self):
        one = changed(NOV, "There were no new fragmentation (break-up) incidents in November.",
                      "Two fragmentation incidents took place in November involving payloads.")
        self.assertEqual(N.parse(one)["breakups"], 2)
        old = changed(NOV, "There were no new fragmentation", "There have been no new fragmentation")
        self.assertEqual(N.parse(old)["breakups"], 0)

    def test_a_comma_where_the_colon_stands(self):
        self.assertEqual(N.parse(changed(NOV, "September: 35,285", "September, 35,285"))
                         ["series"]["tracked_objects"]["2026-09"], 35285)

    def test_changed_wording_fails(self):
        for old, new in (("objects that re-entered", "objects which re-entered"),
                         ("UK-licensed satellites", "UK satellites"),
                         ("net addition of", "net reduction of"),
                         ("There were no new fragmentation", "We saw no fragmentation"),
                         ("Re-entry analysis", "Re-entries"),
                         ("October: 56, November: 66", "October: 56, November: 67"),
                         ("January: 50, ", ""),
                         ("January: 50, February: 66", "February: 66, January: 50")):
            with self.subTest(old=old), self.assertRaises(N.ParseError):
                N.parse(changed(NOV, old, new))


class Search(unittest.TestCase):
    def test_newest(self):
        top = N.newest(SEARCH, date(2026, 12, 28))
        self.assertEqual((top["month"], top["path"]),
                         ("2026-11", "/government/news/how-we-protected-the-uk-and-space-in-november-2026"))

    def test_stale_or_renamed_fails(self):
        with self.assertRaises(N.ParseError):
            N.newest(SEARCH, date(2027, 3, 1))
        with self.assertRaises(N.ParseError):
            N.newest(b'{"results": [{"title": "Monthly space report", "link": "/government/news/x"}]}', date(2026, 12, 28))


class Merge(unittest.TestCase):
    def test_a_changed_past_month_is_kept_as_a_revision(self):
        store = N.merge({}, N.parse(OCT), "2026-12-01T00:00:00Z")
        self.assertEqual(store["revisions"], [])
        store = N.merge(store, N.parse(NOV), "2026-12-18T00:00:00Z")
        rev = next(r for r in store["revisions"] if r["month"] == "2026-10" and r["count"] == "tracked_objects")
        self.assertEqual((rev["was"], rev["now"]), (35463, 35518))
        self.assertTrue(rev["report_was"].endswith("october-2026"))
        self.assertEqual(len(store["months"]), 13)
        self.assertEqual(store["months"]["2026-10"]["detail"]["rocket_bodies"], 7)
        again = N.merge(store, N.parse(NOV), "2026-12-19T00:00:00Z")
        self.assertEqual(again["revisions"], store["revisions"])


class Lane(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("orbit_tool_nspoc", ROOT / "tools" / "orbit.py")
        self.tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.tool)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raw = Path(tmp.name) / "raw"
        self.asked = []
        newest = N.newest
        self.tool.nspoc.newest = lambda body, today: newest(body, date(2026, 12, 28))
        self.addCleanup(setattr, self.tool.nspoc, "newest", newest)

    def getter(self, report=NOV):
        def get(url, timeout):
            self.asked.append(url)
            return SEARCH if "search.json" in url else report
        return get

    def test_one_search_a_day(self):
        result, recs, _ = self.tool._lane_nspoc(self.raw, {}, self.getter())
        self.assertEqual(len(self.asked), 2)
        self.assertEqual(result["nspoc"]["latest"]["month"], "2026-11")
        result, recs, _ = self.tool._lane_nspoc(self.raw, result, self.getter())
        self.assertIsNone(result)
        self.assertEqual(len(self.asked), 2)

    def test_a_failure_stands_for_the_day_without_another_request(self):
        bad = changed(NOV, "net addition of", "net change of")
        with self.assertRaises(N.ParseError):
            self.tool._lane_nspoc(self.raw, {}, self.getter(bad))
        with self.assertRaisesRegex(RuntimeError, "next request tomorrow"):
            self.tool._lane_nspoc(self.raw, {}, self.getter(bad))
        self.assertEqual(len(self.asked), 2)


class OwnCount(unittest.TestCase):
    def test_reentry_months(self):
        def obj(status, ddate, norad="1", type_="P"):
            return {"status": status, "ddate": ddate, "norad": norad, "type": type_}
        out = gcat.reentry_months([obj("R", "2026 Nov  3"), obj("D", "2026 Nov 30", type_="R"),
                                   obj("R?", "2026 Nov  9", type_="D"), obj("AR", "2026 Nov  9"),
                                   obj("R", "2026 Nov  9", norad=None), obj("E", "2026 Nov  9"),
                                   obj("R", "2026 Dec 31")], date(2026, 12, 28))
        self.assertEqual(out["2026-11"], {"total": 3, "payloads": 1, "rocket_stages": 1, "other": 1})
        self.assertEqual(out["2026-12"]["total"], 0)
        self.assertEqual((len(out), min(out)), (14, "2025-11"))


if __name__ == "__main__":
    unittest.main()

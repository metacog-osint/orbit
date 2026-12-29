"""The brief files (orbit/brief.py): what a period of 1, 7 or 30 days holds, on rows of Orbit's public files of 23 Dec 2026."""
import copy
import json
import re
import unittest
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from orbit import archive, brief, feed  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "fixtures"
INPUTS = json.loads((FIX / "feed_inputs_20261223.json").read_text(encoding="utf-8"))
PUBLIC = json.loads((FIX / "orbit_public_20261223.json").read_text(encoding="utf-8"))
AT = "2026-12-23T18:55:58Z"


def payload(name, country, n=1):
    return {"jcat": f"S{n:05d}", "norad": str(n), "name": name, "state": country, "country": country}


def launch(tag, day, names, country, site="CN", vehicle="CZ-6A", outcome="success", n=1, **kw):
    pls = [payload(x, country, n + i) for i, x in enumerate(names)]
    return {"launch_tag": tag, "date": day, "time": f"{day}T06:00:00Z", "vehicle": vehicle, "mission": "M", "kind": "orbital",
            "outcome": outcome, "site": {"name": "Site", "country": site}, "site_code": "X", "payloads_cataloged": len(pls),
            "payloads": pls, "payload_states": [country] if pls else [], **kw}


def back(name, day, country="US", kind="payload", n=900):
    return {"jcat": f"S{n:05d}", "norad": str(n), "name": name, "type": kind, "state": country, "country": country,
            "reentry_date": day, "reentry_time": f"{day}T03:00:00Z", "reentry_uncertain": False}


def snap(**kw):
    s = copy.deepcopy(INPUTS["snapshot"])
    s["generated_at"] = AT
    s["maneuvers"] = copy.deepcopy(PUBLIC["snapshot"]["maneuvers"])
    s["launches"] = [launch("2026-300", "2026-12-23", ["A 1", "A 2"], "CN", n=10),
                     launch("2026-299", "2026-12-18", ["B 1"], "RU", site="RU", vehicle="Soyuz-2-1B", n=20),
                     launch("2026-290", "2026-12-01", ["C 1"], "US", site="US", n=30),
                     launch("2026-298", "2026-12-17", [], "US", site="NZ", n=40)]
    s["reentries"] = [back("Starlink 1", "2026-12-20", n=901), back("Starlink 2", "2026-12-19", n=902),
                      back("Yaogan 9", "2026-12-21", "CN", n=903), back("CZ-2C Stage 2", "2026-12-21", "CN", "rocket stage", 904),
                      back("Old 1", "2026-12-02", "JP", n=905)]
    s["breakups"] = []
    s.update(kw)
    return s


def rows(doc, kind=None):
    return [r for r in doc["rows"] if kind in (None, r["kind"])]


def fleet(key, name, working, change):
    counts = dict.fromkeys(brief.constellations.COUNTS, 0)
    return {"key": key, "name": name, "state": "US", "country": "US", **counts, "in_orbit": working, "working": working,
            "operational": working, "change": {"1d": None, "7d": change, "30d": None}}


class Constellations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        same = {"since": "2026-12-16", **dict.fromkeys(brief.constellations.COUNTS, 0)}
        block = {"read_at": AT, "gcat_updated": "2026 Dec 23 0000:00", "constellations": [
            fleet("starlink", "Starlink", 100, {**same, "working": 24, "raising": 24}), fleet("iridium", "Iridium", 80, same)]}
        arc = {"days": {"2026-12-16": {"constellations": {"counts": {}}}}}
        cls.doc = brief.build(snap(constellations=block), arc, "7d")
        cls.short = brief.build(snap(constellations=block), arc, "30d")

    def test_a_changed_count_is_new_and_an_unchanged_one_stands(self):
        a, b = rows(self.doc, "constellation")
        self.assertEqual((a["id"], a["status"]), ("orbit:brief:constellation:starlink", "new"))
        self.assertIn("Since 16 Dec 2026: working +24, raising +24, retiring no change.", a["text"])
        self.assertEqual((b["status"], b["numbers"]["working"]), ("standing", 80))
        self.assertIn("GCAT", a["credit"])
        self.assertTrue(a["as_of"])

    def test_no_count_from_far_enough_back_is_a_gap_with_the_date(self):
        r = rows(self.short, "constellation")[0]
        self.assertEqual(r["status"], "standing")
        self.assertNotIn("Since", r["text"])
        self.assertTrue(any("30-day change is complete from 15 Jan 2027" in g for g in self.short["gaps"]))


class Periods(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = {k: brief.build(snap(), None, k, movers=PUBLIC["movers"]) for k in ("1d", "7d", "30d")}

    def test_periods_and_header(self):
        for k, d in (("1d", 1), ("7d", 7), ("30d", 30)):
            doc = self.docs[k]
            self.assertEqual(doc["schema"], "orbit-brief/1")
            self.assertEqual(doc["period"]["days"], d)
            self.assertEqual(doc["period"]["to"], AT)
            self.assertEqual(doc["period"]["from"], {"1d": "2026-12-22T18:55:58Z", "7d": "2026-12-17T00:00:00Z",
                                                     "30d": "2026-11-24T00:00:00Z"}[k])   # 7 and 30 UTC dates, today the last
            self.assertIn("UTC dates", doc["period"]["rule"])
            self.assertEqual(doc["counts"], {k2: len(rows(doc, k2)) for k2 in doc["counts"]})

    def test_every_row_is_ready_to_cite(self):
        for doc in self.docs.values():
            ids = [r["id"] for r in doc["rows"]]
            self.assertEqual(len(ids), len(set(ids)))
            for r in doc["rows"]:
                self.assertRegex(r["text"], r"^[A-Z0-9].*\.$", r["id"])
                self.assertNotRegex(r["text"], r"None|nan|\{|  ", r["id"])
                self.assertIn(r["status"], ("new", "standing"))
                self.assertTrue(r["link"].startswith(feed.SITE + "/"), r["id"])
                self.assertIn(r["source"], doc["sources"])
                self.assertEqual(r["credit"], doc["sources"][r["source"]]["credit"])
                self.assertIsInstance(r["numbers"], dict)
                self.assertTrue(r["numbers"], r["id"])
                self.assertTrue(r["as_of"], r["id"])
                for g in r["regions"]:
                    self.assertIn(g["region"], brief.REGIONS)
                    self.assertTrue(g["by"], r["id"])

    def test_only_what_the_period_holds(self):
        tags = lambda k: {r["numbers"]["launch_tag"] for r in rows(self.docs[k], "launch")}  # noqa: E731
        self.assertEqual(tags("1d"), {"2026-300"})
        self.assertEqual(tags("7d"), {"2026-300", "2026-299", "2026-298"})
        self.assertEqual(tags("30d"), {"2026-300", "2026-299", "2026-298", "2026-290"})
        self.assertNotIn("orbit:brief:reentry:905", [r["id"] for r in self.docs["7d"]["rows"]])
        self.assertIn("orbit:brief:reentry:905", [r["id"] for r in self.docs["30d"]["rows"]])

    def test_launch_row(self):
        r = next(r for r in self.docs["7d"]["rows"] if r["id"] == "orbit:launch:2026-299")
        self.assertEqual(r["numbers"]["payloads"], 1)
        self.assertEqual(r["numbers"]["payloads_by_owner"], {"RU": 1})
        self.assertEqual((r["countries"], r["status"]), (["RU"], "new"))
        self.assertIn("Soyuz-2-1B", r["text"])
        self.assertIn("Russia", r["text"])
        self.assertIn("B 1", r["text"])
        none = next(r for r in self.docs["7d"]["rows"] if r["id"] == "orbit:launch:2026-298")
        self.assertIn("no payload", none["text"])                      # GCAT has not cataloged any: never "0 launched"

    def test_big_constellations_are_one_row(self):
        got = {r["id"]: r for r in rows(self.docs["7d"], "reentry")}
        self.assertEqual(got["orbit:brief:reentries:starlink"]["numbers"]["objects"], 2)
        self.assertIn("orbit:brief:reentry:903", got)
        self.assertEqual(got["orbit:brief:reentries:other"]["numbers"]["by_type"], {"rocket stage": 1})
        self.assertNotIn("orbit:brief:reentry:901", got)

    def test_predictions_are_quoted_and_never_observed(self):
        got = rows(self.docs["7d"], "reentry-forecast")
        self.assertTrue(got)
        for r in got:
            self.assertIn("USSPACECOM", r["text"])
            self.assertIs(r["numbers"]["observed"], False)

    def test_new_or_standing(self):
        r = {r["id"]: r for r in self.docs["7d"]["rows"]}
        self.assertEqual(r["orbit:maneuver:55841:2026-11-30"]["status"], "standing")
        self.assertEqual({r["id"]: r for r in self.docs["30d"]["rows"]}["orbit:maneuver:55841:2026-11-30"]["status"], "new")

    def test_an_old_set_is_never_said_in_the_present(self):
        r = next(r for r in self.docs["7d"]["rows"] if r["id"].startswith("orbit:relocation:41745"))
        self.assertIn("last measured", r["text"])
        self.assertNotIn(" is drifting", r["text"])
        self.assertTrue(r["numbers"]["stale"])
        self.assertEqual({g["by"].split(" ")[0] for g in r["regions"]}, {"owner"})     # no place from an old position

    def test_ids_match_the_feeds(self):
        s = snap(launches=copy.deepcopy(INPUTS["snapshot"]["launches"]))
        items = {f["properties"]["id"] for f in feed.merge_relocations(feed.build_feed(s), PUBLIC["movers"])["features"]}
        mine = {r["id"] for r in brief.build(s, None, "7d", movers=PUBLIC["movers"])["rows"]
                if r["id"].split(":")[1] in ("maneuver", "launch", "relocation", "reentry-forecast") and r["numbers"].get("payloads") != 0}
        self.assertTrue(any(i.startswith("orbit:launch:") for i in mine))
        self.assertLessEqual(mine, items)


class LateNews(unittest.TestCase):
    """GCAT lists launches and reentries a day or more late: the archive keeps when Orbit first saw each."""
    def arc(self, *runs):
        doc = None
        for at, s in runs:
            s = copy.deepcopy(s)
            s["generated_at"] = at
            s["lanes"]["catalog"] = {"status": "ok", "fetched_at": at}
            doc = archive.record(doc, s)
        return doc

    def test_first_seen_makes_a_late_launch_new(self):
        before = snap(launches=[launch("2026-290", "2026-12-01", ["C 1"], "US", n=30)], reentries=[])
        late = snap(launches=[*before["launches"], launch("2026-297", "2026-12-20", ["D 1"], "IN", site="IN", n=50)],
                    reentries=[back("Resurs 1", "2026-12-19", "RU", n=950)])
        arc = self.arc(("2026-12-22T06:00:00Z", before), ("2026-12-23T18:00:00Z", late))
        got = {r["id"]: r for r in brief.build(late, arc, "1d")["rows"]}
        self.assertTrue(got["orbit:launch:2026-297"]["late"])
        self.assertEqual(got["orbit:launch:2026-297"]["status"], "new")
        self.assertTrue(got["orbit:brief:reentry:950"]["late"])
        self.assertNotIn("orbit:launch:2026-290", got)                  # seen by the first reading, which dates nothing

    def test_the_first_reading_dates_nothing(self):
        arc = self.arc(("2026-12-23T18:00:00Z", snap()))
        self.assertEqual(archive.first_seen(arc), {"launch": {}, "reentry": {}, "breakup": {}})

    def test_a_launch_is_seen_when_its_payloads_are(self):
        a = snap(launches=[launch("2026-298", "2026-12-17", [], "US", n=40)])
        b = snap(launches=[launch("2026-298", "2026-12-17", ["E 1"], "US", n=40)])
        arc = self.arc(("2026-12-20T06:00:00Z", a), ("2026-12-21T06:00:00Z", a), ("2026-12-23T18:00:00Z", b))
        self.assertEqual(archive.first_seen(arc)["launch"], {"2026-298": "2026-12-23T18:00:00Z"})


class Corrections(unittest.TestCase):
    def test_only_a_withdrawn_change_is_retracted(self):
        item = {"norad": 55841, "name": "Luch-5Kh No. 3", "country": "RU", "from": "2026-12-20T12:09:11Z", "dv_ms": 1.941,
                "last_listed": "2026-12-23T12:00:00Z"}
        s = snap(corrections={"items": [{**item, "id": "orbit:maneuver:55841:2026-12-20", "outcome": "withdrawn"},
                                        {**item, "id": "orbit:maneuver:55841:2026-11-22", "outcome": "re-dated"}]})
        got = rows(brief.build(s, None, "7d"), "correction")
        self.assertEqual([r["id"] for r in got], ["orbit:brief:correction:55841:2026-12-20"])
        self.assertIn("withdrawn", got[0]["text"])


class RegionsAndGaps(unittest.TestCase):
    def test_the_soviet_union_is_not_russia(self):
        base = copy.deepcopy(INPUTS["snapshot"]["baseline"])
        one = {**base["reentries_by_owner"][0], "key": "SU", "state": "SU", "country": "RU", "recent": 9, "position": "above"}
        got = [r["text"] for r in rows(brief.build(snap(baseline={**base, "reentries_by_owner": [one]}), None, "7d"), "count")
               if "reentries of" in r["text"]]
        self.assertEqual(len(got), 1)
        self.assertIn("the Soviet Union", got[0])

    def test_every_country_has_one_region(self):
        have = {c["cc"] for c in json.loads((ROOT / "doctrine/kit/geo/countries.json").read_text(encoding="utf-8"))["countries"]}
        lists = [set(r["countries"]) for r in brief.REGIONS.values()]
        self.assertEqual(sum(len(x) for x in lists), len(set().union(*lists)))     # in one region only
        self.assertEqual(have - set().union(*lists), {"AQ", "TF", "HM", "GS"})     # Antarctica and southern islands

    def test_the_rule_is_on_each_row(self):
        doc = brief.build(snap(), None, "7d", movers=PUBLIC["movers"])
        r = next(r for r in doc["rows"] if r["id"] == "orbit:launch:2026-298")
        self.assertEqual(r["regions"], [{"region": "indo-pacific", "by": "launch site"}])
        r = next(r for r in doc["rows"] if r["id"] == "orbit:maneuver:55841:2026-11-30")
        self.assertIn({"region": "europe-russia", "by": "owner"}, r["regions"])
        self.assertTrue([g for g in r["regions"] if g["by"].startswith("longitude")])
        for key, reg in doc["regions"].items():
            self.assertEqual(reg["rows"], [r["id"] for r in doc["rows"] if key in {g["region"] for g in r["regions"]}])

    def test_the_three_largest_are_always_counted(self):
        """Rows shaped as GCAT's baseline gives them: launches by country carry no owner state."""
        row = lambda key, cc, **kw: {"key": key, "country": cc, "recent": 5, "prior_median": 4.0, "prior_min": 1, "prior_max": 9,  # noqa: E731
                                     "prior_windows": 24, "position": "within", **kw}
        three = [("US", "US"), ("CN", "CN"), ("RU", "RU"), ("IN", "IN")]
        owned = [row(k, c, state=k) for k, c in [*three, ("SU", "RU")]]
        base = {"recent": ["2026-11-23", "2026-12-22"], "launches_all": [row("all", None)], "reentries_all": [row("all", None)],
                "launches_by_country": [row(k, c) for k, c in three], "payloads_by_owner": owned, "reentries_by_owner": owned,
                "breakups_all": [row("all", None)]}
        got = [r["id"].split(":", 3)[3] for r in rows(brief.build(snap(baseline=base), None, "7d"), "count")]
        self.assertEqual(sorted(got), sorted(["launches_all:all", "reentries_all:all", "breakups_all:all"] + [
            f"{s}:{c}" for s in ("launches_by_country", "payloads_by_owner", "reentries_by_owner") for c in ("us", "cn", "ru")]))

    def test_missing_data_is_said(self):
        s = snap()
        s["lanes"]["maneuver"] = {"status": "failed", "error": "HTTP 500", "failed_at": AT, "fetched_at": "2026-12-22T00:00:00Z",
                                  "from_previous": True}
        doc = brief.build(s, None, "7d")
        gaps = " ".join(doc["gaps"])
        self.assertIn("GEO moves", gaps)                                # no tracker given
        self.assertIn("Space-Track", gaps)
        self.assertRegex(gaps, r"2026-298")                             # a launch with no payload cataloged
        self.assertFalse(re.search(r"nothing happened|quiet", gaps))

    def test_as_of_an_earlier_day_uses_what_was_listed_then(self):
        arc = {"schema": archive.SCHEMA, "days": {"2026-12-18": {"maneuver": {"listed": {"55841:2026-10-15": {
            "norad": 55841, "name": "Luch-5Kh No. 3", "regime": "GEO", "from": "2026-10-15T15:56:16Z",
            "to": "2026-11-30T13:18:33Z", "dv_ms": 16.261, "dominant": "in-track", "country": "RU",
            "notable": "started drifting"}}}}}}
        doc = brief.build(snap(), arc, "7d", as_of="2026-12-18T13:00:00Z")
        ids = [r["id"] for r in doc["rows"]]
        self.assertIn("orbit:maneuver:55841:2026-10-15", ids)
        self.assertNotIn("orbit:maneuver:55841:2026-11-30", ids)
        self.assertNotIn("orbit:launch:2026-300", ids)
        self.assertEqual(rows(doc, "reentry-forecast"), [])
        self.assertIn("today's copy of the catalog", " ".join(doc["gaps"]))


if __name__ == "__main__":
    unittest.main()

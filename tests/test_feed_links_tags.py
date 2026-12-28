"""Every feed item links to its own page, carries tags for its kind and names its countries (orbit-2.87), on rows of
Orbit's public files of 23 Dec 2026 18:55 UTC."""
import copy
import json
import re
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))

from tic_doctrine import contract, registers  # noqa: E402

import test_belt_moves  # noqa: E402
from orbit import beltmoves, constellations, feed, gcat  # noqa: E402

FIX = ROOT / "tests" / "fixtures"
INPUTS = json.loads((FIX / "feed_inputs_20261223.json").read_text(encoding="utf-8"))
PUBLIC = json.loads((FIX / "orbit_public_20261223.json").read_text(encoding="utf-8"))
S = feed.SITE


def inputs():
    snap = copy.deepcopy(INPUTS["snapshot"])
    snap["maneuvers"] = copy.deepcopy(PUBLIC["snapshot"]["maneuvers"])
    snap["breakups"] = [{"jcat": "S99001", "norad": 99001, "name": "TEST 1", "type": "payload", "state": "US", "country": "US",
                         "status": "E", "breakup_date": "2026-12-20"},
                        {"jcat": "S99002", "norad": None, "name": "TEST 2", "type": "debris", "state": "US", "country": "US",
                         "status": "C", "breakup_date": "2026-12-20"}]
    snap["lanes"]["catalog"]["fetched_at"] = "2026-12-22T00:56:00Z"
    rows = gcat.parse_tsv((FIX / "constellation_rows_20261223.tsv").read_bytes())
    snap["constellations"] = constellations.read(gcat.objects({"satcat": rows}), date(2026, 12, 22), "2026-12-22T00:56:00Z", None)
    change = {"day": "2026-12-21", "against": "2026-12-20", "system": "BeiDou", "prn": "C01", "norad": 44231, "name": "BEIDOU 3 G1",
              "messages": 24}
    snap["navhealth"] = {"day": "2026-12-21", "read_at": "2026-12-22T21:00:00Z", "changes": [
        {**change, "change": "flagged", "flagged": 3, "first_flagged": "2026-12-21T01:00:00Z", "last_flagged": "2026-12-21T03:00:00Z",
         "flagged_at_end": False, "signals": ["satellite"]}]}
    obj = lambda j: {"name": f"OBJ {j}", "jcat": j}  # noqa: E731
    group = {"launch_date": "2026-03-15", "by_type": {"debris": 1}, "states": ["CN"], "countries": ["CN"], "parents": []}
    snap["catalog_changes"] = {
        "previous_reading_at": "2026-12-21T00:56:03Z",
        "late_groups": [{**group, "launch_tag": "2026-051", "count": 1, "objects": [obj("S70001")]},
                        {**group, "launch_tag": "2026-052", "count": 2, "objects": [obj("S70002"), obj("S70003")]}],
        "owner_changes": [{"name": "X", "jcat": "S70004", "country": "US", "fields": {"owner": ["A", "B"]}}]}
    return snap, copy.deepcopy(INPUTS["imaging"])


class LinksTagsCountries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        doc = feed.build_feed(*inputs())
        cls.doc = feed.merge_relocations(doc, PUBLIC["movers"], {41838: "CN"})
        sets = test_belt_moves.rows([0] * 20 + [40] * 6)
        feed.merge_belt_moves(cls.doc, beltmoves.build([{"norad": 7, "name": "SAT 7", "owner": "PRC"}], {7: sets}, {}, {}, set(),
                                                       test_belt_moves.NOW))
        cls.p = {f["properties"]["id"]: f["properties"] for f in cls.doc["features"]}

    def kinds(self):
        out = {}
        for p in self.p.values():
            k = p["id"].split(":")[1]
            if k == "baseline":
                k += "-reentry" if p["id"].split(":")[2].startswith("reentries") else "-launch"
            out.setdefault(k, []).append(p)
        return out

    def test_every_kind_is_here(self):
        self.assertEqual(set(self.kinds()) | {"baseline-reentry"}, set(feed.TAGS))

    def test_every_item_links_and_keeps_its_visual(self):
        for i, p in self.p.items():
            self.assertTrue(p["link"].startswith(S + "/"), i)
            self.assertTrue(p["visual"]["url"].startswith(S + "/"), i)

    def test_one_object_links_to_its_page(self):
        link = lambda i: self.p[i]["link"]  # noqa: E731
        self.assertEqual(link("orbit:maneuver:55841:2026-11-30"), f"{S}/object?n=55841")
        self.assertEqual(link("orbit:relocation:41745:2026-08-31"), f"{S}/object?n=41745")
        self.assertEqual(link("orbit:reentry-forecast:55661"), f"{S}/object?n=55661")
        self.assertEqual(link("orbit:breakup:S99001"), f"{S}/object?n=99001")
        self.assertEqual(link("orbit:breakup:S99002"), f"{S}/object?j=S99002")
        self.assertEqual(link("orbit:late-object:2026-051:2026-12-22"), f"{S}/object?j=S70001")
        self.assertEqual(link("orbit:owner-change:2026-12-22"), f"{S}/object?j=S70004")
        one = next(x for x in INPUTS["snapshot"]["launches"] if x["payloads_cataloged"] == 1)
        self.assertRegex(link(f"orbit:launch:{one['launch_tag'].lower()}"), re.escape(S) + r"/object\?[nj]=")

    def test_several_objects_link_to_the_card(self):
        many = next(x for x in INPUTS["snapshot"]["launches"] if x["payloads_cataloged"] > 1)
        self.assertEqual(self.p[f"orbit:launch:{many['launch_tag']}"]["link"], f"{S}/launches#launch-{many['launch_tag']}")
        self.assertEqual(self.p["orbit:late-object:2026-052:2026-12-22"]["link"], f"{S}/catalog#catalog")
        self.assertEqual(self.p["orbit:reentries:2026-12-23"]["link"], f"{S}/reentries#reentries")
        self.assertEqual(self.p["orbit:imaging:sohae"]["link"], f"{S}/imaging")

    def test_a_card_a_link_names_is_on_its_page(self):
        for url in {p["link"] for p in self.p.values()} | {p["visual"]["url"] for p in self.p.values()}:
            page, _, frag = url[len(S) + 1:].partition("#")
            if frag and not frag.startswith("launch-"):
                self.assertIn(f'id="{frag}"', (ROOT / "site_src" / f"{page}.html").read_text(encoding="utf-8"), url)

    def test_tags_are_the_kinds_own_and_match_the_function_map(self):
        rules = {r["match"]["event_type"]: r["ncf"] for r in
                 json.loads((ROOT / "doctrine" / "ncf_map.json").read_text(encoding="utf-8"))["rules"]}
        self.assertEqual(rules, {k: list(v[3]) for k, v in feed.TAGS.items()})
        for k, rows in self.kinds().items():
            for p in rows:
                self.assertEqual((tuple(p["pmesii_pt"]), tuple(p["ascope"]), tuple(p["ie_aspect"]), tuple(p.get("ncf", ()))),
                                 feed.TAGS[k], p["id"])
        self.assertNotIn("military", self.p["orbit:reentries:2026-12-23"]["pmesii_pt"])

    def test_countries_where_the_owner_is_known(self):
        self.assertEqual(self.p["orbit:relocation:41745:2026-08-31"]["countries"], ["US"])     # by its owner code
        self.assertEqual(self.p["orbit:imaging:kourou"]["countries"], ["FR"])
        self.assertEqual(feed.owner_country("PRC"), "CN")
        self.assertIsNone(feed.owner_country("CIS"))              # the Soviet Union or Russia: not one state
        self.assertIsNone(feed.owner_country("CHBZ"))             # a joint owner
        self.assertIsNone(feed.owner_country(None))
        mv = copy.deepcopy(PUBLIC["movers"])
        mv["movers"][0]["owner"] = "CIS"
        got = feed.merge_relocations({"generated_at": "2026-12-23T18:55:58Z", "features": [], "attribution": "", "licence": ""},
                                     mv, {41745: "RU"})
        self.assertEqual(got["features"][0]["properties"]["countries"], ["RU"])                # GCAT's owner, when held

    def test_lint(self):
        regs = registers.ids(ROOT / "doctrine")
        for f in self.doc["features"]:
            self.assertEqual([m for _, sev, m in contract.check(f, regs) if sev == "error"], [], f["properties"]["id"])


if __name__ == "__main__":
    unittest.main()

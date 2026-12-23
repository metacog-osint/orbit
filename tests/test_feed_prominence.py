"""The feed's items are labelled lead, standard or background and ordered by it (orbit-2.89), with no item left out, on rows
of Orbit's public files of 23 Dec 2026 18:55 UTC."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_feed_links_tags as base  # noqa: E402  (its inputs, and the paths to orbit and the kit)
from orbit import feed  # noqa: E402

ORDER = ["lead", "standard", "background"]


def ids(doc, which=None):
    return [f["properties"]["id"] for f in doc["features"] if which in (None, f["properties"]["prominence"])]


def forecast(name, kind="payload", **measures):
    return feed.prominence({"id": "orbit:reentry-forecast:1", "tier": "routine", "measures": {
        "object_type": kind, "constellation": feed.constellation(name, kind), "high_interest": False, **measures}})


class Prominence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.built = feed.build_feed(*base.inputs())
        cls.before = set(ids(cls.built))
        cls.doc = feed.merge_relocations(copy.deepcopy(cls.built), base.PUBLIC["movers"], {41838: "CN"})
        cls.of = {f["properties"]["id"]: f["properties"]["prominence"] for f in cls.doc["features"]}

    def test_ordered_and_counted_before_and_after_the_relocations_join(self):
        for doc in (self.built, self.doc):
            got = [ORDER.index(f["properties"]["prominence"]) for f in doc["features"]]
            self.assertEqual(got, sorted(got))
            self.assertEqual(doc["prominence"], {k: len(ids(doc, k)) for k in ORDER})
            self.assertEqual(sum(doc["prominence"].values()), len(doc["features"]))

    def test_no_item_is_left_out_or_doubled(self):
        after = ids(self.doc)
        self.assertEqual(len(after), len(set(after)))
        self.assertEqual(self.before, {i for i in after if not i.startswith(feed.RELOCATION_PREFIX)})
        self.assertTrue(any(i.startswith("orbit:imaging:") for i in after))
        again = feed.merge_relocations(copy.deepcopy(self.doc), base.PUBLIC["movers"], {41838: "CN"})
        self.assertEqual(ids(again), after)                       # merging twice changes nothing

    def test_what_leads(self):
        self.assertEqual(self.of["orbit:maneuver:55841:2026-11-30"], "lead")          # a listed-role satellite's change
        self.assertEqual(self.of["orbit:breakup:S99001"], "lead")
        for f in self.doc["features"]:
            if f["properties"]["tier"] == "anomaly":
                self.assertEqual(f["properties"]["prominence"], "lead")
        self.assertEqual(self.of["orbit:relocation:41745:2026-08-31"], "standard")    # its newest set is weeks old
        fresh = copy.deepcopy(base.PUBLIC["movers"])
        fresh["movers"] = [{**m, "stale": False} for m in fresh["movers"]]
        doc = feed.merge_relocations(copy.deepcopy(self.built), fresh)
        self.assertIn("orbit:relocation:41745:2026-08-31", ids(doc, "lead"))

    def test_a_change_with_no_listed_role_is_standard(self):
        snap, imaging = base.inputs()
        for e in snap["maneuvers"]["events"]:
            e.pop("notable", None)
        doc = feed.build_feed(snap, imaging)
        self.assertTrue([i for i in ids(doc, "standard") if i.startswith("orbit:maneuver:")])
        self.assertFalse([i for i in ids(doc, "lead") if i.startswith("orbit:maneuver:")])

    def test_what_goes_to_the_background(self):
        for i, k in self.of.items():
            if i.startswith("orbit:imaging:"):
                self.assertEqual(k, "background", i)
        self.assertEqual(self.of["orbit:reentry-forecast:55661"], "background")       # a Starlink payload
        self.assertEqual(self.of["orbit:reentry-forecast:101679"], "standard")        # an Electron stage
        self.assertEqual(set(i.split(":")[1] for i in ids(self.doc, "background")), {"imaging", "reentry-forecast"})

    def test_predictions_by_constellation_in_gcats_names(self):
        for name in ("Starlink 5475", "OneWeb SL0012", "Kuiper-00535", "Qianfan Xingzuo 01-01", "WHDW 01-01",
                     "Xingwang Digui 01-01", "HULIANWANG DIGUI-01", "Iridium Next SV106"):
            self.assertEqual(forecast(name), "background", name)
        for name in ("Hulianwang Gaogui 01", "Kosmos 2433", "NAVSTAR 43", "USA 270", "", None):
            self.assertEqual(forecast(name), "standard", name)
        self.assertEqual(forecast("Starlink 5475", high_interest=True), "lead")       # USSPACECOM's flag comes first
        self.assertEqual(forecast("OneWeb Dispenser", kind="component"), "standard")  # payloads only
        self.assertEqual(forecast("Starlink 5475", kind=None), "standard")            # a type GCAT doesn't give

    def test_lint(self):
        regs = base.registers.ids(base.ROOT / "doctrine")
        for f in self.doc["features"]:
            self.assertEqual([m for _, sev, m in base.contract.check(f, regs) if sev == "error"], [], f["properties"]["id"])
        head = {k: v for k, v in self.doc.items() if k != "features"}
        self.assertEqual([m for _, sev, m in base.contract.check_header(head) if sev == "error"], [])


if __name__ == "__main__":
    unittest.main()

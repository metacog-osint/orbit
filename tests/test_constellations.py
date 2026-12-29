"""Communications constellations by GCAT's status letter (orbit/constellations.py, orbit-2.92), on real GCAT rows of 23 Dec 2026."""
import copy
import json
import re
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))

from orbit import archive, constellations as C, feed, gcat  # noqa: E402

ROWS = (ROOT / "tests" / "fixtures" / "constellation_rows_20261223.tsv").read_bytes()
OBJS = gcat.objects({"satcat": gcat.parse_tsv(ROWS)})
BY = {o["jcat"]: o for o in OBJS}
STAMP = gcat.updated_stamp(ROWS)


def read(at="2026-12-24T00:20:00Z", objs=OBJS):
    return C.read(objs, date.fromisoformat(at[:10]), at, STAMP)


def snap(at, objs=OBJS, status="ok"):
    return {"generated_at": at, "lanes": {"catalog": {"status": status, "fetched_at": at, "from_previous": False}},
            "constellations": read(at, objs)}


class Letters(unittest.TestCase):
    def test_the_whole_type_is_kept(self):
        self.assertEqual((BY["S44057"]["type"], BY["S44057"]["sattype"]), ("P", "P      O  M"))
        self.assertEqual(BY["A11590"]["sattype"], "PX-D      M")

    def test_byte_8(self):
        for jcat, letter in (("S44057", "O"), ("S44747", "M"), ("S45131", "S"), ("S57170", "M"), ("S25162", "G"),
                             ("S57288", None), ("S59274", None)):
            self.assertEqual(C.status_letter(BY[jcat]["sattype"]), letter, jcat)
        self.assertEqual(C.status_letter("P"), None)              # trailing blanks are lost when the table is read
        self.assertEqual(C.status_letter("R2     *"), None)       # the stage that failed at launch, not a status
        self.assertEqual(C.status_letter(None), None)

    def test_every_letter_in_the_rows_is_defined_and_grouped(self):
        seen = {o["sattype"].ljust(12)[7] for o in OBJS if C.member(o)} - {" "}
        self.assertEqual(seen, set("OADTSLRFMG"))
        self.assertEqual(set(C.GROUP_OF), set(C.LETTERS))


class Members(unittest.TestCase):
    def test_names(self):
        for jcat, key in (("S43216", "starlink"), ("S56725", "oneweb"), ("S67238", "guowang"), ("S57288", "guowang"),
                          ("S69472", "qianfan"), ("S57170", "rassvet"), ("S41917", "iridium"), ("S25162", "globalstar"),
                          ("S63724", "kuiper")):
            self.assertEqual(C.member(BY[jcat]), key, jcat)

    def test_left_out(self):
        # an ISS module and a dispenser named Rassvet, a Starlink simulator, two mass models named Iridium MFS, and
        # test satellites of other owners
        for jcat in ("A07725", "A11787", "A11590", "S24925", "S100709", "S52716", "S52717", "S59274", "S65974", "S04382"):
            self.assertIsNone(C.member(BY[jcat]), jcat)


class Counts(unittest.TestCase):
    def test_groups_add_up(self):
        for c in read()["constellations"]:
            self.assertEqual(sum(c[g] for g in C.GROUPS) + c["unstated"], c["in_orbit"], c["key"])
            self.assertEqual(sum(c["by_letter"].values()) + c["unstated"], c["in_orbit"], c["key"])
            self.assertEqual(c["working"], c["in_orbit"] - c["failed"] - c["graveyard"], c["key"])

    def test_only_what_is_in_orbit(self):
        ir = next(c for c in read()["constellations"] if c["key"] == "iridium")
        # Iridium 33 (C, collided), 74 and 79 (D) and those reentered (R) are in the rows and not in the count
        self.assertEqual((ir["in_orbit"], ir["by_letter"]), (7, {"O": 2, "D": 2, "R": 1, "M": 2}))
        self.assertEqual({c["key"]: c["country"] for c in read()["constellations"]},
                         {"starlink": "US", "oneweb": "GB", "kuiper": "US", "guowang": "CN", "qianfan": "CN",
                          "rassvet": "RU", "iridium": "US", "globalstar": "US"})

    def test_a_changed_column_counts_nothing(self):
        objs = [{**o, "sattype": o["sattype"][:7]} for o in OBJS]
        b = read(objs=objs)
        self.assertEqual(b["constellations"], [])
        self.assertIn("nothing counted", b["note"])
        self.assertIsNone(C.day_counts(b))
        self.assertIsNone(C.item(b))


class Archive(unittest.TestCase):
    def fewer(self, n):
        """The rows with n of the operational OneWeb satellites marked as lowering."""
        objs, left = copy.deepcopy(OBJS), n
        for o in objs:
            if left and C.member(o) == "oneweb" and C.status_letter(o["sattype"]) == "O":
                o["sattype"], left = o["sattype"].replace("O", "R", 1), left - 1
        return objs

    def test_a_day_without_a_reading_has_no_count(self):
        doc = archive.record(None, snap("2026-12-20T00:55:00Z"))
        doc = archive.record(doc, snap("2026-12-21T00:55:00Z", status="unchanged"))
        failed = snap("2026-12-22T00:55:00Z", status="failed")
        failed["lanes"]["catalog"]["from_previous"] = True
        doc = archive.record(doc, failed)
        self.assertIn("constellations", doc["days"]["2026-12-20"])
        for d in ("2026-12-21", "2026-12-22"):
            self.assertNotIn("constellations", doc["days"][d])

    def test_changes(self):
        doc = archive.record(None, snap("2026-12-15T00:55:00Z"))
        doc = archive.record(doc, snap("2026-12-22T00:55:00Z", self.fewer(1)))
        now = snap("2026-12-24T00:55:00Z", self.fewer(2))
        doc = archive.record(doc, now)
        C.add_changes(now["constellations"], doc)
        ow = next(c for c in now["constellations"]["constellations"] if c["key"] == "oneweb")
        # no count on the 23rd: the day before stands in and is named; the 7-day change reaches back 9 days, its limit
        self.assertEqual({k: ow["change"]["1d"][k] for k in ("since", "operational", "retiring", "in_orbit")},
                         {"since": "2026-12-22", "operational": -1, "retiring": 1, "in_orbit": 0})
        self.assertEqual({k: ow["change"]["7d"][k] for k in ("since", "operational")},
                         {"since": "2026-12-15", "operational": -2})
        self.assertIsNone(ow["change"]["30d"])        # nothing that old is held: no change, not a zero

    def test_public_file(self):
        now = snap("2026-12-24T00:55:00Z")
        doc = archive.record(None, now)
        C.add_changes(now["constellations"], doc)
        pub = json.loads(json.dumps(C.public(now, doc)))
        self.assertEqual(pub["schema"], C.SCHEMA)
        self.assertEqual(pub["gcat_updated"], "2026 Dec 23 2239:37")
        self.assertEqual(list(pub["days"]), ["2026-12-24"])
        self.assertIn("not an operator's statement of service", pub["note"])
        self.assertEqual(set(pub["constellations"][0]["change"]), {"1d", "7d", "30d"})
        self.assertEqual(C.public({}, None)["constellations"], [])


class FeedItem(unittest.TestCase):
    def test_one_item(self):
        s = snap("2026-12-24T00:55:00Z")
        C.add_changes(s["constellations"], archive.record(None, s))
        (f,) = feed.constellation_features(s, "2026-12-24T01:00:00Z")
        p = f["properties"]
        self.assertIsNone(f["geometry"])
        self.assertEqual(p["countries"], ["CN", "GB", "RU", "US"])
        self.assertEqual(p["link"], "https://orbit.theintelligence.company/constellations")
        self.assertIn("not an operator's statement of service", p["summary"])
        self.assertEqual(feed.prominence(p), "standard")
        self.assertEqual(feed.constellation_features(s, "2026-12-27T02:00:00Z"), [])     # read over 72 h ago
        self.assertEqual(feed.constellation_features({}, "2026-12-24T01:00:00Z"), [])


    def test_a_copy_read_after_the_run_began(self):
        """A run stamps itself, then downloads GCAT: the item is dated by the run, or the feed's linter stops the deploy."""
        from tic_doctrine import contract, registers
        s = snap("2026-12-24T00:47:30Z")
        (f,) = feed.constellation_features(s, "2026-12-24T00:47:00Z")
        p = f["properties"]
        for k in ("data_as_of", "event_start", "last_change_at"):
            self.assertEqual(p[k], "2026-12-24T00:47:00Z", k)
        regs = registers.ids(ROOT / "doctrine")
        self.assertEqual([m for _, sev, m in contract.check(f, regs) if sev == "error"], [])


class Lane(unittest.TestCase):
    def test_counts_are_read_once_when_an_older_snapshot_has_none(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("orbit_cli_c", ROOT / "tools" / "orbit.py")
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        empty = ROWS.split(b"\n")[0] + b"\n"
        asked = []

        def getter(url, timeout=0):
            asked.append(url)
            return ROWS if url.endswith("/satcat.tsv") else empty
        stamps = {n: "same" for n in gcat.URLS}
        prev = {"lanes": {"catalog": {"status": "ok", "last_modified": stamps}}, "launches": [{"launch_tag": "2026-290"}],
                "catalog_changes": {"added": 3}}
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / "raw"
            cli._write_index(Path(tmp), {"read_at": "2026-12-23T00:55:00Z", "gcat_updated": {}, "objects": {}})
            before = (Path(tmp) / cli.INDEX).read_bytes()
            out, recs, _ = cli._lane_catalog(raw, prev, getter, header=lambda u: "same")
            self.assertEqual(len(asked), 4)
            self.assertEqual((out["launches"], out["catalog_changes"]), (prev["launches"], prev["catalog_changes"]))
            self.assertTrue(out["constellations"]["constellations"])
            self.assertEqual((Path(tmp) / cli.INDEX).read_bytes(), before)       # the next diff still has its base
            out, recs, _ = cli._lane_catalog(raw, {**prev, "constellations": out["constellations"],
                                                "reentry_months": out["reentry_months"]}, getter,
                                             header=lambda u: "same")
            self.assertIsNone(out)
            self.assertEqual(len(asked), 4)


class Page(unittest.TestCase):
    def test_page(self):
        html = (ROOT / "site_src" / "constellations.html").read_text(encoding="utf-8")
        js = (ROOT / "site_src" / "constellations.js").read_text(encoding="utf-8")
        self.assertIn("one analyst", html)
        self.assertIn("not an operator's statement", re.sub(r"\s+", " ", html))
        self.assertNotRegex(html, r"<script>|style=")
        self.assertIn('fetch("data/constellations.json"', js)


if __name__ == "__main__":
    unittest.main()

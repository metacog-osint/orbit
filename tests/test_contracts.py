"""Contract tests: the fields other programs read keep their names and types (doctrine/datasets.json, `held`).

Each file is written here by the code that publishes it, from the fixtures, and every held field must be met with a value of its
type at least once. A renamed or dropped field fails; so does one that is only ever null here. The same check runs on the real
files at every site update (tools/orbit.py data-index), as a warning."""
import gzip
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import test_catshards as tc  # noqa: E402
import test_debrismap as td  # noqa: E402
import test_geo_region as tg  # noqa: E402
import test_georegions as tr  # noqa: E402
import test_notable as tn  # noqa: E402
import test_orbit as to  # noqa: E402
import test_satmap as ts  # noqa: E402
from orbit import catshards, celestrak, dataindex as D, debrismap, geo_region, geohistory, objpage, satmap  # noqa: E402

DEFS = {d["id"]: d for d in D.load()["datasets"]}


def read(p: Path):
    raw = p.read_bytes()
    return json.loads(gzip.decompress(raw) if p.suffix == ".gz" else raw)


class Contracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """The site as collect and build write it, plus the files of the GEO pull, the catalog run and the object pages."""
        cls.docs = {}
        run = to.EndToEnd()
        run.setUp()
        try:
            run.run_collect()
            (run.tmp / "data" / to.cli.SATS).write_text(json.dumps(satmap.parse(ts.FIX.read_bytes(), ts.INDEX, "2026-11-13T18:00:00Z")),
                                                        encoding="utf-8")
            to.cli.build_site(run.tmp)
            site = run.tmp / "site"
            rd = debrismap.parse([td.gp(30000), td.gp(25400, "ROCKET BODY", "CIS")], "2026-11-13T17:40:00Z")
            (site / "data" / "sats-rd.json").write_text(json.dumps(rd), encoding="utf-8")
            objpage.unpack(tc.ASSETS[catshards.SHARDS_ASSET], site / "data")
            cls.uncovered = D.build_errors(site)
            cls.index, cls.warned = D.write(site, None)
            for d in DEFS.values():
                if d.get("path"):
                    found = [p for p in D.site_files(site) if D.pattern(d["path"]).match(p) and p.endswith("json")]
                    cls.docs[d["id"]] = [read(site / p[1:]) for p in found]
        finally:
            run.tearDown()
        # CelesTrak's reply in the fixtures is of launches a few days after GCAT's
        cls.docs["snapshot"].append({**cls.docs["snapshot"][0], "payload_sets": celestrak.parse(to.body("celestrak_last30.json"),
                                                                                                to.PayloadSets.LAUNCHES)})
        store, events = tn.load()                       # a listed change of an object with a role: notable.json has a row
        tn.notable.enrich(events, store, tn.roles(), tn.name_index())
        cls.docs["notable"] = [tn.notable.public({"generated_at": tn.AT, "maneuvers": {
            "read_at": tn.AT, "attribution": tn.maneuver.ATTRIBUTION, "window_days": 30, "events": events}}, tn.roles(), to.feed.SITE)]
        cls.docs["sats-rd-release"] = [rd]
        cls.docs["geo-regions"] = [tr.spread()]
        with tempfile.TemporaryDirectory() as out:      # two days of the GEO region: the second has an event
            geo_region.pull("2026-11-14", out, [tg.rec(1), tg.rec(2)], active={1, 2}, fetched="2026-11-14T03:20Z")
            geo_region.pull("2026-11-15", out, [tg.rec(1), tg.rec(2, n=0.985), tg.rec(3)], active={1, 2, 3}, fetched="2026-11-15T03:20Z")
            cls.docs["geo-region"] = [read(p) for p in sorted(Path(out).glob("*.geo-region.json"))]
            cls.docs["geo-elements"] = [read(p) for p in sorted(Path(out).glob("geo-elements-*.json.gz"))]
            geohistory.write(Path(out), Path(out) / "site")
            made = Path(out) / "site" / geohistory.FOLDER
            cls.docs["geo-history"] = [read(p) for p in sorted(made.glob("2026/*.json"))]
            cls.docs["geo-history-index"] = [read(made / "index.json")]

    def test_held_fields_keep_their_names_and_types(self):
        for i, d in DEFS.items():
            if not d.get("held"):
                continue
            with self.subTest(i):
                docs, seen = self.docs.get(i), set()
                self.assertTrue(docs, "no file written here")
                for doc in docs:
                    self.assertEqual(D.held_problems(d, doc, seen), [])
                self.assertEqual(sorted(set(d["held"]) - seen), [], "never met: the fixtures hold no value for these")

    def test_a_dropped_or_renamed_field_is_caught(self):
        doc = json.loads(json.dumps(self.docs["snapshot"][0]))
        doc["launches"][0]["liftoff"] = doc["launches"][0].pop("time")
        self.assertIn("snapshot: launches[].time: missing", D.held_problems(DEFS["snapshot"], doc))
        doc = json.loads(json.dumps(self.docs["sats"][0]))
        doc["fields"][doc["fields"].index("raan")] = "node"
        self.assertEqual(D.held_problems(DEFS["sats"], doc), ["sats: rows[].raan: missing"])

    def test_every_top_level_field_is_described(self):
        for i, docs in self.docs.items():
            if docs:
                with self.subTest(i):
                    self.assertEqual([x for doc in docs for x in D.undescribed(DEFS[i], doc)], [])

    def test_the_built_site_is_covered_and_indexed(self):
        self.assertEqual(self.uncovered, [])
        self.assertEqual((self.index["uncatalogued"], self.warned), ([], []))
        got = {d["id"]: d for d in self.index["datasets"]}
        self.assertEqual(got["snapshot"]["newest"]["data_time"], "2026-11-13T18:00:00Z")
        self.assertEqual(got["brief"]["files"], 3)
        self.assertIn("launches[].payloads[].jcat", got["snapshot"]["stable_fields"])


if __name__ == "__main__":
    unittest.main()

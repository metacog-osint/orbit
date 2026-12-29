"""The data index (orbit/dataindex.py, doctrine/datasets.json): every published file has an entry, and the entries are well formed."""
import json
import re
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from orbit import dataindex as D, objpage, retention, stbudget, stcat  # noqa: E402

DEFS = D.load()
NOW = datetime(2026, 12, 24, 6, 55, tzinfo=timezone.utc)
AT = "2026-12-24T03:16:49Z"
# One file of each kind on each release series, as GitHub listed them on 24 Dec 2026.
RELEASES = {
    "geo-2026": [["2026-12-22.geo-region.json", 9, AT], ["2026-12-24.geo-region.json", 10, AT], ["2026.geo-pulls.json", 5, AT],
                 ["geo-elements-2026-11.json.gz", 7, AT], ["geo-elements-2026-12.json.gz", 8, AT]],
    "catalog": [[n, 1, AT] for n in ("catalog-names.json.gz", "catalog-rules.json", "catalog-search.json.gz", "catalog-shards.tar.gz",
                                     "catalog-sources.json", "catalog.json.gz", "sats-rd.json.gz", "spacetrack-catalog.json",
                                     "spacetrack-decay.json.gz")],
    "archive-2026-12": [["archive-2026-12-24.json.gz", 1, AT]],
    "catalog-changes-2026-12": [["catalog-changes-2026-12-24T00-30-46Z.jsonl.gz", 1, AT]],
    "sats-rd-archive-2026-12": [["sats-rd-2026-12-22.json.gz", 1, AT]],
    "sats-archive-2026-12": [["sats-2026-12-28.json.gz", 1, AT]],
    "catalog-archive-2026-11": [["catalog-2026-11-30.json.gz", 1, AT]],
    "ledger": [["launch-ledger.json", 1, AT]],
}


def by_id(doc):
    return {d["id"]: d for d in doc["datasets"]}


class Register(unittest.TestCase):
    def test_entries_are_complete(self):
        ids = [d["id"] for d in DEFS["datasets"]]
        self.assertEqual(len(ids), len(set(ids)))
        known = {s["id"] for s in json.loads((ROOT / "doctrine" / "sources.json").read_text(encoding="utf-8"))["sources"]}
        for d in DEFS["datasets"]:
            with self.subTest(d["id"]):
                self.assertTrue(d["meaning"].endswith(".") and d["cannot_see"].endswith("."))
                self.assertIn(d["licence"], DEFS["licences"])
                self.assertIn(d["credit"], DEFS["credits"])
                self.assertLessEqual(set(d["sources"]), known)
                self.assertTrue((ROOT / d["doc"]).exists(), d["doc"])
                names = [f["name"] for f in d["fields"]]
                self.assertTrue(names)
                self.assertEqual(len(names), len(set(names)))
                self.assertNotEqual("release" in d, "path" in d)

    def test_the_index_matches_its_schema(self):
        doc = D.build(DEFS, RELEASES, {"/data/feed.geojson": 1}, NOW)
        self.assertEqual(D.schema_errors(doc, D.load(D.SCHEMA_FILE)), [])
        doc["datasets"][0]["extra"] = 1
        del doc["home"]
        self.assertEqual(len(D.schema_errors(doc, D.load(D.SCHEMA_FILE))), 2)

    def test_the_site_links_the_index(self):
        self.assertIn('href="data/index.json"', (ROOT / "site_src" / "sources.html").read_text(encoding="utf-8"))


class Coverage(unittest.TestCase):
    """A file that is published and has no entry fails here, or in tools/orbit.py check on the pull request's own build."""

    def test_every_release_series_has_an_entry(self):
        self.assertEqual(D.uncatalogued(DEFS, RELEASES, {}), [])
        doc = by_id(D.build(DEFS, RELEASES, {}, NOW))
        self.assertEqual([i for i, d in doc.items() if d["kind"] == "release" and not d["files"]], [])
        self.assertEqual(D.uncatalogued(DEFS, {"catalog": [["new.json", 1, AT]], "new-2026": [["a.json", 1, AT]]}, {}),
                         ["catalog/new.json", "new-2026/a.json"])

    def test_names_the_code_gives_release_files(self):
        named = {d["release"].split("-{")[0] for d in DEFS["datasets"] if d.get("release")}
        self.assertLessEqual(set(retention.NOTES), named)
        files = {d["file"] for d in DEFS["datasets"] if d.get("release")}
        self.assertLessEqual({objpage.ASSET, stcat.STATE_ASSET, stcat.SOURCES_STATE_ASSET}, files)
        self.assertRegex(stbudget.pulls_name("2027-01-01"), D.pattern("{year}.geo-pulls.json"))

    def test_files_written_after_the_build(self):
        """The GEO page's files, read from its source, and those of the steps between it and the deploy."""
        src = (ROOT / "tools" / "geo_page.py").read_text(encoding="utf-8")
        names = re.findall(r'os\.path\.join\(out_dir, "([^"]+)"\)', src)
        self.assertGreaterEqual(set(names), {"globe.json", "movers.json"})
        self.assertIn('name = f"tracks-{days}d.json"', src)
        site = {f"/data/geo/{n}": 1 for n in names + ["tracks-90d.json", "callouts.json"]}
        site |= {"/data/history/geo/index.json": 1, "/data/history/geo/2026/00.json": 1, "/data/history/geo/2026/41.json": 1}
        site |= {f"/data/catalog/{n}.json": 1 for n in ("index", "search", "rules", "n25", "jA4")}
        site |= {"/data/spacetrack-requests.json": 1, "/data/sats-rd.json": 1, "/data/index.json": 1, "/data/index.schema.json": 1,
                 "/feeds/index.json": 1, "/feeds/changes.xml": 1, "/feeds/kind/launch.json": 1}
        self.assertEqual(D.uncatalogued(DEFS, {}, site), [])
        self.assertEqual(by_id(D.build(DEFS, {}, site, NOW))["catalog-shards-site"]["files"], 2)  # the shards only
        self.assertEqual(by_id(D.build(DEFS, {}, site, NOW))["geo-history"]["files"], 2)          # and not their index

    def test_check_names_a_built_file_with_no_entry(self):
        with tempfile.TemporaryDirectory() as d:
            for rel in ("data/feed.geojson", "data/new.json", "data/geo/new.json", "feeds/feed.xml", "new.json"):
                p = Path(d) / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("{}", encoding="utf-8")
            self.assertEqual([e.split(":")[0] for e in D.build_errors(d)], ["/data/new.json", "/new.json"])


class Measured(unittest.TestCase):
    def test_newest_days_and_gaps(self):
        doc = by_id(D.build(DEFS, RELEASES, {}, NOW))
        g = doc["geo-region"]
        self.assertEqual((g["files"], g["first_day"], g["last_day"], g["missing"]), (2, "2026-12-22", "2026-12-24", ["2026-12-23"]))
        self.assertEqual(g["newest"]["url"], "https://github.com/metacog-osint/orbit/releases/download/geo-2026/2026-12-24.geo-region.json")
        self.assertEqual((g["newest"]["bytes"], g["newest"]["published"]), (10, AT))
        self.assertTrue(doc["geo-elements"]["newest"]["url"].endswith("2026-12.json.gz"))

    def test_an_unread_release_list_is_not_an_empty_one(self):
        doc = D.build(DEFS, None, {}, NOW)
        self.assertEqual(doc["releases"], {"state": "not read", "read_at": None})
        self.assertIsNone(by_id(doc)["geo-region"]["files"])
        self.assertEqual(D.schema_errors(doc, D.load(D.SCHEMA_FILE)), [])

    def test_listing(self):
        line = json.dumps({"tag": "ledger", "assets": [["launch-ledger.json", 1, AT]]})
        ok = lambda *a: SimpleNamespace(returncode=0, stdout=line + "\n", stderr="")  # noqa: E731
        self.assertEqual(D.listing(gh=ok), {"ledger": [["launch-ledger.json", 1, AT]]})
        for bad in (SimpleNamespace(returncode=1, stdout="", stderr="HTTP 502"), SimpleNamespace(returncode=0, stdout="", stderr="")):
            with self.assertRaises(RuntimeError):
                D.listing(gh=lambda *a, b=bad: b)


class Paths(unittest.TestCase):
    DOC = {"a": [{"b": 1}, {"b": None}], "m": {"x": ["z", "t"], "y": ["w", "u"]}, "fields": ["n", "s"], "rows": [[1, "k"]], "none": None}

    def test_types_and_missing(self):
        h = lambda p, t: D.held_problems({"id": "x", "held": {p: t}}, self.DOC)  # noqa: E731
        self.assertEqual(h("a[].b", "integer?") + h("m{}[1]", "string") + h("rows[].n", "integer") + h("rows[].s", "string"), [])
        self.assertEqual(h("a[].b", "integer"), ["x: a[].b: NoneType, not integer"])
        self.assertEqual(h("a[].c", "integer"), ["x: a[].c: missing"])
        self.assertEqual(h("m{}[2]", "string"), ["x: m{}[2]: missing"])
        self.assertEqual(h("rows[].gone", "string"), ["x: rows[].gone: missing"])
        self.assertEqual(h("none", "object?") + h("none.k", "string"), [])      # a null block holds nothing to check


if __name__ == "__main__":
    unittest.main()

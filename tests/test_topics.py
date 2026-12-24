"""The topic files (orbit/topics.py), the sitemap, and the by-topic index of the method."""
import json
import re
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import test_orbit as to  # noqa: E402
from orbit import dataindex, topics  # noqa: E402

SNAP = json.loads((ROOT / "tests" / "fixtures" / "feed_inputs_20261223.json").read_text(encoding="utf-8"))["snapshot"]


class Topics(unittest.TestCase):
    def test_blocks_are_the_snapshots_own(self):
        docs = topics.build(SNAP)
        self.assertEqual(set(docs), set(topics.TOPICS))
        for t, (blocks, lanes) in topics.TOPICS.items():
            for b in blocks:
                self.assertEqual(docs[t].get(b), SNAP.get(b))
                self.assertEqual(b in docs[t], b in SNAP)       # an absent block is absent, not empty
            self.assertLessEqual(set(docs[t]["lanes"]), set(lanes))
            self.assertEqual(docs[t]["generated_at"], SNAP["generated_at"])

    def test_each_topic_has_its_entry_in_the_index(self):
        paths = {d.get("path") for d in dataindex.load()["datasets"]}
        self.assertLessEqual({f"/data/topics/{t}.json" for t in topics.TOPICS}, paths)


class Sitemap(unittest.TestCase):
    def test_every_page_once(self):
        ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
        got = [e.text for e in ElementTree.fromstring(to.cli.sitemap(ROOT / "site_src").encode()).iter(ns + "loc")]
        self.assertEqual(got[0], "https://orbit.theintelligence.company/")
        self.assertEqual(len(got), len(set(got)))
        pages = {p.stem for p in (ROOT / "site_src").glob("*.html")} - {"404", "object", "index"}
        self.assertEqual({u.rsplit("/", 1)[1] for u in got[1:]}, pages)


class MethodIndex(unittest.TestCase):
    def test_every_section_is_listed_and_every_link_lands(self):
        text = (ROOT / "doctrine" / "method.md").read_text(encoding="utf-8")
        part = text[text.index("## By topic"):text.index("\n## Lanes\n")]
        heads = [h for h in re.findall(r"^## (.+)$", text, re.M) if h != "By topic"]
        slugs = [re.sub(r"\s", "-", re.sub(r"[^\w\- ]", "", h.lower())) for h in heads]
        links = re.findall(r"\]\(#([^)]+)\)", part)
        self.assertEqual(sorted(links), sorted(slugs), "list the section under a topic in \"By topic\"")


if __name__ == "__main__":
    unittest.main()

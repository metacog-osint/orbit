"""The snapshot that pull request checks build from holds every lane the collector reads.

tests.yml builds the site from the committed site/data/snapshot.json. When that file lacks a lane, no pull request checks the
pages and feed items made from it. To renew the file, save https://orbit.theintelligence.company/data/snapshot.json over it.
"""
from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "site" / "data" / "snapshot.json"


def collector():
    spec = importlib.util.spec_from_file_location("orbit_cli_ci_snapshot", ROOT / "tools" / "orbit.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class CiSnapshot(unittest.TestCase):
    def setUp(self):
        self.snap = json.loads(SNAPSHOT.read_text(encoding="utf-8"))

    def test_it_holds_every_lane_the_collector_defines(self):
        missing = sorted(set(collector().LANES) - set(self.snap["lanes"]))
        self.assertEqual(missing, [], f"{SNAPSHOT.name} lacks these lanes, so the checks do not build them")

    def test_the_workflow_builds_from_it(self):
        text = (ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
        self.assertIn("cp site/data/snapshot.json data/snapshot.json", text)


if __name__ == "__main__":
    unittest.main()

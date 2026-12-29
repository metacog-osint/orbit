"""Callout scores (tools/geo_callouts.py, orbit-2.114): firing apart from silence, and the recent count beside the limit."""
import ast
import hashlib
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load():
    """RULES, SCORED and rules_out alone: the module itself needs numpy and sgp4, which the offline tests do not install."""
    tree = ast.parse((ROOT / "tools" / "geo_callouts.py").read_text(encoding="utf-8"))
    names = {"RULES", "SCORED", "rules_out"}
    keep = [n for n in tree.body if getattr(n, "name", None) in names
            or isinstance(n, ast.Assign) and names & {getattr(t, "id", None) for t in n.targets}]
    env = {"DEFAULT_ON_WEEKLY": 10.0}
    exec(compile(ast.Module(keep, []), "geo_callouts", "exec"), env)
    return env


class Scores(unittest.TestCase):
    def setUp(self):
        self.env = load()
        self.doc = (ROOT / "docs" / "validation" / "geo-callouts.md").read_text(encoding="utf-8")

    def test_cases_match_the_scored_expectations(self):
        """SCORED is counted again from the table of every expectation."""
        count = {}
        for line in self.doc[self.doc.index("**Every expectation:**"):].splitlines():
            p = [x.strip().strip("*") for x in line.split("|")]
            if len(p) > 8 and p[5] in ("fire", "silent"):
                c = count.setdefault((p[2], p[5]), [0, 0])
                c[0] += p[6] == "hit"
                c[1] += 1
        for r, (fire, silent, _) in self.env["SCORED"].items():
            self.assertEqual(tuple(count[(r, "fire")]), fire, r)
            self.assertEqual(tuple(count[(r, "silent")]) if (r, "silent") in count else None, silent, r)

    def test_published_rules_separate_firing_from_silence(self):
        calls = [{"rule": "C8", "day": "2026-12-17"}] * 11 + [{"rule": "C8", "day": "2026-12-01"}]
        rules = {r["id"]: r for r in self.env["rules_out"](calls, "2026-12-15")}
        self.assertEqual((rules["C1"]["fired"], rules["C1"]["silent"]), ({"hits": 6, "cases": 8}, {"hits": 4, "cases": 4}))
        self.assertEqual((rules["C6"]["fired"], rules["C6"]["silent"]), ({"hits": 3, "cases": 3}, {"hits": 1, "cases": 1}))
        self.assertIn("0.0 km matches from identical element sets", rules["C1"]["score"])
        self.assertEqual((rules["C8"]["new_per_week_recent"], rules["C8"]["limit_per_week"]), (5.5, 10.0))
        self.assertEqual([r for r, x in rules.items() if x["default_on"]], ["C3", "C4", "C5", "C6", "C7"])
        self.assertIn("r.new_per_week_recent", (ROOT / "site_src" / "geo" / "globe.js").read_text(encoding="utf-8"))

    def test_the_frozen_text_and_its_proof(self):
        frozen, results = self.doc.split("## Results (v1", 1)
        self.assertEqual(hashlib.sha256(frozen.encode()).hexdigest(), "ceb2a74dd93928c473ae0f903f6b0014144b14e5a2919092ee98a9ab98d1324d")
        for run in ("124726898154", "124727163961", "124727730485", "1b6d8fd3b85edf1e3d88b42a51e5dbbef04bf349"):
            self.assertIn(run, results)
        self.assertFalse(re.search(r"10 of 12 \|", results))


if __name__ == "__main__":
    unittest.main()

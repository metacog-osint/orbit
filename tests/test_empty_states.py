"""The page's empty lists and zeros: "nothing found" is kept apart from "not read" (the kit's docs/empty-results.md)."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "site_src" / "app.js").read_text(encoding="utf-8")
KIT_JS = ROOT / "doctrine" / "kit" / "js" / "tic-doctrine.js"
NOW = "2026-12-30T22:00:00Z"


def entry(state="fresh", last_ok="2026-12-30T18:55:00Z"):
    return {"state": state, "checked_at": "2026-12-30T18:55:00Z", "last_ok": last_ok}


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class EmptyStates(unittest.TestCase):
    def payload_reentries(self, health):
        """The page's own helpers under node, for a count of zero payload reentries."""
        state = APP[APP.index("  var SOURCE = {"):APP.index("  function emptySentence")]
        zero = re.search(r"  function unreadZero.*\n", APP).group(0)
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy(KIT_JS, Path(tmp) / "kit.mjs")
            (Path(tmp) / "run.mjs").write_text(
                'import * as kit from "./kit.mjs";\n'
                f"const health = {json.dumps(health)};\n" + state + zero +
                f"Date.now = () => Date.parse({json.dumps(NOW)});\n"
                'const r = emptyState(["gcat-mcdowell"], "payload reentries in the last 7 days");\n'
                "console.log(JSON.stringify([r.state, r.sentence, unreadZero(0, r)]));\n", encoding="utf-8")
            out = subprocess.run(["node", str(Path(tmp) / "run.mjs")], capture_output=True, text=True, check=True,
                                 encoding="utf-8")
        return json.loads(out.stdout)

    def test_a_zero_from_a_source_that_was_read_is_nothing_found(self):
        state, sentence, dash = self.payload_reentries({"gcat-mcdowell": entry()})
        self.assertEqual((state, dash), ("nothing_found", False))
        self.assertIn("A check of GCAT (last read 30 Dec 2026, 18:55 UTC)", sentence)

    def test_a_zero_with_its_source_down_is_not_shown_as_zero(self):
        state, sentence, dash = self.payload_reentries(
            {"gcat-mcdowell": entry("failing", "2026-12-20T06:00:00Z")})
        self.assertEqual((state, dash), ("not_read", True))
        self.assertIn("An empty list here does not mean that nothing happened.", sentence)

    def test_every_source_the_page_names_is_a_health_lane(self):
        from sys import path
        path.insert(0, str(ROOT))
        from orbit import feed
        block = APP[APP.index("  var SOURCE = {"):APP.index("  function emptyState")]
        named = re.findall(r'"([a-z0-9-]+)": "', block)
        self.assertEqual(len(named), 3)
        self.assertEqual(set(named) - set(feed.SOURCE_LANES), set())


if __name__ == "__main__":
    unittest.main()

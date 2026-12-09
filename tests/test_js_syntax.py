"""Every script of Orbit's own in site_src parses (node --check), so a page never ships a script that fails to load.
Skipped where node is not installed; GitHub's runners have it."""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site_src"


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class Syntax(unittest.TestCase):
    def test_every_script_parses(self):
        scripts = [p for p in SITE.rglob("*.js") if "vendor" not in p.relative_to(SITE).parts]
        self.assertGreater(len(scripts), 10)
        with tempfile.TemporaryDirectory() as tmp:
            for p in scripts:
                text = p.read_text(encoding="utf-8")
                module = re.search(r"^\s*(import|export)\s", text, re.M) is not None
                copy = Path(tmp) / (p.stem + (".mjs" if module else ".cjs"))
                copy.write_text(text, encoding="utf-8")
                run = subprocess.run(["node", "--check", str(copy)], capture_output=True, text=True)
                self.assertEqual(run.returncode, 0, f"{p.relative_to(SITE)}: {run.stderr.strip()[-400:]}")


if __name__ == "__main__":
    unittest.main()

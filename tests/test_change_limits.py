"""The pages say how weak a listed change is in each orbit, with the figures of the validation documents (orbit-2.118)."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def flat(path: str) -> str:
    text = (ROOT / path).read_text(encoding="utf-8")
    return re.sub(r"\s+", " ", re.sub(r'" \+\s+"', "", text))


class ChangeLimits(unittest.TestCase):
    def setUp(self):
        self.doc = (ROOT / "docs" / "validation" / "maneuver-calibration.md").read_text(encoding="utf-8")

    def rate(self, orbit: str, group: str) -> str:
        (cells,) = re.findall(rf"^\| {orbit} \| {group} \|(.+)\|$", self.doc, re.M)
        return cells.split("|")[3].strip()

    def test_medium_orbit_pair_is_on_the_three_pages(self):
        sat, junk = self.rate("Medium", "Satellites in the active list"), self.rate("Medium", "Rocket bodies and debris")
        self.assertEqual((sat, junk), ("0.24", "0.21"))
        for page in ("site_src/changes.html", "site_src/constellations.html", "site_src/object.js"):
            text = flat(page)
            self.assertIn("weak evidence of a manoeuvre", text, page)
            self.assertIn(sat, text, page)
            self.assertIn(junk, text, page)

    def test_changes_page_gives_the_other_two_orbits(self):
        text = flat("site_src/changes.html")
        for group in ("Satellites in the active list", "Rocket bodies and debris"):
            self.assertIn(self.rate("Synchronous", group), text)
        low = (ROOT / "docs" / "validation" / "leo-maneuvers.md").read_text(encoding="utf-8")
        self.assertIn("| Manoeuvres recorded, all testable | 20 |", low)
        self.assertIn("| Listed by Orbit | 0 |", low)
        self.assertIn("none of 20 smaller manoeuvres", text)

    def test_an_object_page_says_it_for_medium_orbit_only(self):
        js = flat("site_src/object.js")
        self.assertIn('if (mv.some(function (e) { return e.regime === "MEO"; })) sm.appendChild(el("p", "small",', js)


if __name__ == "__main__":
    unittest.main()

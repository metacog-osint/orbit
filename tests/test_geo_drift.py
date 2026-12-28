"""GEO drift counts the slow turn of perigee and node (method.md, orbit-2.98): one formula everywhere."""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import geo_belt  # noqa: E402
from orbit import maneuver as M, namepos, notable  # noqa: E402

N0 = M.SIDEREAL_REV_DAY


class Turn(unittest.TestCase):
    def test_size_by_inclination(self):
        # Medians measured on August to December 2026 sets: 0.0077 under 1 deg, 0.0053 to 0.0058 from 1 to 15 deg.
        self.assertAlmostEqual(M.geo_turn(N0, 0.0003, 0.05), 0.0070, places=4)
        self.assertAlmostEqual(M.geo_turn(N0, 0.0003, 10.0), 0.0064, places=4)
        self.assertAlmostEqual(M.geo_turn(N0, 0.0003, 55.0), -0.0045, places=4)

    def test_drift_is_mean_motion_plus_turn(self):
        self.assertAlmostEqual(M.geo_drift(N0, 0.0003, 0.05), M.geo_turn(N0, 0.0003, 0.05), places=9)
        s = ["2026-12-01T00:00:00Z", N0 - 1.0 / 360, 0.0003, 0.05, 80.0, 10.0, 200.0, ""]
        self.assertEqual(M.geo_position(s)["drift_deg_day"], -0.993)

    def test_height_comes_from_the_mean_motion(self):
        self.assertAlmostEqual(M.geo_height(N0), 0.0, places=9)
        g = {"lon_before": 10.0, "lon_after": 9.0, "drift_before": 0.0, "drift_after": -0.993,
             "height_before_km": 0.6, "height_after_km": 77.9}
        d = notable.describe({"from": "a", "to": "b", "geo": g})
        self.assertEqual((d["alt_km_before"], d["alt_km_after"]), (0.6, 77.9))
        old = {k: v for k, v in g.items() if not k.startswith("height")}       # stored before orbit-2.98
        self.assertEqual(notable.describe({"from": "a", "to": "b", "geo": old})["alt_km_after"], notable.alt_km(-0.993))


class OneFormula(unittest.TestCase):
    CASES = [(N0, 0.0003, 0.05), (0.9959, 0.0002, 3.0), (1.0027, 0.02, 14.0), (1.01, 0.004, 55.0)]

    def test_python_callers(self):
        for c in self.CASES:
            self.assertEqual(geo_belt.drift(*c), M.geo_drift(*c))
            self.assertEqual(namepos.drift_of(*c), M.geo_drift(*c))

    def globe(self):
        return (ROOT / "site_src" / "geo" / "globe.js").read_text(encoding="utf-8")

    def test_globe_constants(self):
        js = self.globe()
        for name, value in (("DRIFT_J2", M.J2), ("DRIFT_MU", M.MU), ("DRIFT_LUNISOLAR", M.LUNISOLAR_DEG_DAY), ("RE", M.RE)):
            self.assertEqual(float(re.search(rf"\b{name} = ([\d.]+)", js)[1]), value)

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_globe_result(self):
        js = self.globe()
        head = re.search(r"  const RE = 6378\.137.*?\n  \};\n", js, re.S)[0]
        calls = ",".join(f"driftOf({n!r},{e!r},{i!r})" for n, e, i in self.CASES)
        got = subprocess.run(["node", "-e", f"{head}\nconsole.log([{calls}].join(' '))"], capture_output=True, text=True,
                             check=True, timeout=60).stdout.split()
        for c, g in zip(self.CASES, got, strict=True):
            self.assertAlmostEqual(float(g), M.geo_drift(*c), places=6)


if __name__ == "__main__":
    unittest.main()

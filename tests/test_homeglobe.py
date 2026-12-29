"""The globe on the home page (orbit-2.116): its data files (orbit/globedata.py), the engine that places the satellites
(site_src/homeglobe/engine.js, run in node), and the page around it. Offline, on a cut of the site's own files."""
from __future__ import annotations

import copy
import json
import math
import re
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from orbit import globedata

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "site_src"
GLOBE = SRC / "homeglobe"
CUT = json.loads((ROOT / "tests" / "fixtures" / "homeglobe.json").read_text(encoding="utf-8"))
NOW = datetime(2026, 12, 29, 17, 47, 2, tzinfo=timezone.utc)
CSP = ("default-src 'self'; script-src 'self' 'wasm-unsafe-eval' 'sha256-ih9U/+BpromD4xdiilNEXbhji1ryNtFtw/MhwHwvUqc=' "
       "https://static.cloudflareinsights.com; "
       "style-src 'self' 'sha256-BVJq0J0CcoIBO7ikkmisQ5kYoOnqxRUC37ihQ3YWZQQ=' 'sha256-gM2CWYHXIHTu7Ts6ncwv0GMWZ9LXGrz2qqqjyuDojl8='; "
       "img-src 'self' data: blob: https://tiles.openfreemap.org https://*.virtualearth.net https://*.cesium.com; "
       "connect-src 'self' https://cop.theintelligence.company https://noisefloor.theintelligence.company "
       "https://blackout.theintelligence.company https://tiles.openfreemap.org https://api.cesium.com https://assets.ion.cesium.com "
       "https://*.virtualearth.net https://cloudflareinsights.com; worker-src 'self' blob:; font-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")


def cut():
    return copy.deepcopy(CUT)


def build(**changes):
    c = cut()
    c["snapshot"].update(changes)
    return globedata.build(c["snapshot"], c["sats"], c["belt"])


def by_kind(news, kind):
    return [n for n in news["names"] if n["kind"] == kind]


RUN = r"""
import fs from "node:fs";
import { unpack, satrec, compute, carry, longitude, RE } from "./homeglobe/engine.js";
const job = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const rows = unpack(job.packed), exact = unpack(job.exact), recs = rows.map(satrec), exactRecs = exact.map(satrec);
const far = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]) * RE;
const at = (pass, i) => { const p = [...pass.pos.slice(i * 3, i * 3 + 3)]; return p[0] || p[1] || p[2] ? p : null; };
const out = { lon: {}, series: [], rounding: [], gone: null };
for (const n of job.seen) {
  const i = rows.findIndex((r) => r.norad === n.norad), t = Date.parse(n.t);
  out.lon[n.norad] = longitude(at(compute([recs[i]], t), 0), t);
}
const free = rows.map((r) => satrec({ ...r, until: null })), t0 = Date.parse(job.at);
const pass = compute(free, t0);
for (const s of [-150, 150]) {
  const truth = compute(free, t0 + s * 1000);
  rows.forEach((r, i) => { const a = carry(pass, i, s), b = at(truth, i); if (a && b) out.series.push(far(a, b)); });
}
const same = compute(exactRecs.map((r) => (r && delete r.until, r)), t0);
rows.forEach((r, i) => { const a = at(pass, i), b = at(same, i); if (a && b) out.rounding.push(far(a, b)); });
const k = rows.findIndex((r) => r.until);
out.gone = [!!at(compute([recs[k]], rows[k].until - 3600000), 0), !!at(compute([recs[k]], rows[k].until + 60000), 0)];
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class Engine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        packed, _ = build()
        rows = [r for r in globedata.newest_sets(globedata.sat_rows(CUT["sats"]), CUT["snapshot"]["payload_sets"])
                if r["norad"] in set(packed["data"][0])]
        zero = globedata.when(packed["epoch0"])
        exact = {**packed, "data": [[r["norad"] for r in rows], *[[r.get(k) for r in rows] for k in ("name", "cc", "con", "launch")],
                                    [(globedata.when(r["epoch"]) - zero) / timedelta(milliseconds=10) for r in rows],
                                    *[[r[k] for r in rows] for k in ("n", "e", "i", "raan", "argp", "ma")],
                                    [r["bstar"] if globedata.drag(r) else 0 for r in rows]]}
        epoch = {r["norad"]: globedata.when(r["epoch"]) for r in rows}
        # The belt list gives a mean longitude. A satellite swings about it by twice its eccentricity each day, so the
        # comparison takes orbits within 80 km of a circle, and sets close in time, because a drift adds up over days.
        cls.belt = {s["norad"]: s["newest"] for s in CUT["belt"]["satellites"]
                    if s["norad"] in epoch and s["newest"]["high"] - s["newest"]["low"] <= 80
                    and abs(globedata.when(s["newest"]["t"]) - epoch[s["norad"]]) < timedelta(days=2)}
        job = {"packed": packed, "exact": exact, "at": "2026-12-29T18:00:00Z",
               "seen": [{"norad": k, "t": v["t"]} for k, v in cls.belt.items()]}
        with tempfile.TemporaryDirectory() as tmp:      # a folder of modules, whatever node takes a .js file for
            tmp = Path(tmp)
            (tmp / "homeglobe").mkdir()
            shutil.copy(GLOBE / "engine.js", tmp / "homeglobe")
            shutil.copytree(SRC / "vendor" / "satellite.js", tmp / "vendor" / "satellite.js")
            (tmp / "package.json").write_text('{"type":"module"}', encoding="utf-8")
            (tmp / "run.js").write_text(RUN, encoding="utf-8")
            (tmp / "job.json").write_text(json.dumps(job), encoding="utf-8")
            run = subprocess.run(["node", "run.js", "job.json"], cwd=tmp, capture_output=True, text=True, timeout=60)
        if run.returncode:
            raise AssertionError(run.stderr[-800:])
        cls.out = json.loads(run.stdout)

    def test_longitudes_match_the_belt_list(self):
        """The frame, the turn of Earth and the signs: each satellite is over the longitude the belt list gives for it."""
        self.assertGreater(len(self.belt), 10)
        for norad, at in self.belt.items():
            off = abs((self.out["lon"][str(norad)] - at["lon"] + 180) % 360 - 180)
            self.assertLess(off, 0.2, (norad, at, self.out["lon"][str(norad)]))

    def test_the_series_between_passes_stays_within_a_kilometre(self):
        self.assertGreater(len(self.out["series"]), 100)
        self.assertLess(max(self.out["series"]), 1.0)
        app = (GLOBE / "app.js").read_text(encoding="utf-8")
        self.assertIn(": 150000);", app)                # the half-width of a pass at real speed, in milliseconds

    def test_rounding_stays_well_under_a_kilometre(self):
        self.assertGreater(len(self.out["rounding"]), 50)
        self.assertLess(max(self.out["rounding"]), 0.5)

    def test_nothing_is_drawn_past_a_predicted_reentry(self):
        self.assertEqual(self.out["gone"], [True, False])


class Satellites(unittest.TestCase):
    def test_columns_line_up_and_reentered_objects_are_out(self):
        sats, _ = build()
        self.assertEqual(sats["cols"], globedata.COLS)
        self.assertEqual({len(c) for c in sats["data"]}, {sats["count"]})
        gone = {o["norad"] for o in CUT["snapshot"]["decay"]["objects"] if o["passed"]}
        self.assertTrue(gone & {r[0] for r in CUT["sats"]["rows"]})
        self.assertFalse(gone & set(sats["data"][0]))
        self.assertTrue(all(int(k) in sats["data"][0] for k in sats["until"]))
        self.assertEqual(json.loads(globedata.dump(sats)), sats)

    def test_a_new_payload_takes_its_newer_set(self):
        sats, _ = build()
        new = CUT["snapshot"]["payload_sets"]["by_launch"]
        p = next(p for p in new.values() if len(p) == 1)[0]
        i = sats["data"][0].index(int(p["norad"]))
        t = globedata.when(sats["epoch0"]) + timedelta(milliseconds=10 * sats["data"][5][i])
        self.assertLess(abs(t - globedata.when(p["elements"]["epoch"])), timedelta(milliseconds=10))
        self.assertEqual(sats["data"][12][i], 0)

    def test_drag_rule(self):
        """BSTAR is kept, but not for a Starlink satellite that holds its height."""
        row = {"con": "starlink", "n": 15.3, "bstar": 0.000123456789}
        self.assertGreater(globedata.mean_height(15.3), 450)
        self.assertEqual(globedata.drag(row), 0)
        self.assertEqual(globedata.drag({**row, "n": 15.6}), 0.00012346)
        self.assertEqual(globedata.drag({**row, "con": None}), 0.00012346)


class News(unittest.TestCase):
    def test_names_follow_the_belt_list_and_the_lead(self):
        _, news = build()
        listed = {s["norad"] for s in CUT["belt"]["satellites"] if s["new"]}
        in_lead = set(globedata.named(globedata.lead_lines(CUT["snapshot"])["orbit_change"]))
        self.assertTrue(listed and in_lead - listed)
        self.assertEqual({n["norad"] for n in by_kind(news, "belt")}, listed | in_lead)
        self.assertEqual([n["label"] for n in by_kind(news, "mark")], ["Space Station (ISS)", "Tiangong"])
        self.assertEqual(len({n["norad"] for n in news["names"]}), len(news["names"]))
        for n in news["names"]:
            self.assertNotIn("[[", n["text"])
            for iso in re.findall(r"\{([^}]+)\}", n["text"]):
                globedata.when(iso)
        for n in by_kind(news, "reentry"):
            self.assertIn("rough", n["text"])
            self.assertGreater(globedata.when(n["at"]), NOW)
        self.assertEqual(json.loads(globedata.dump(news)), news)

    def test_a_reentry_that_has_passed_is_not_named(self):
        soonest = min(globedata.when(n["at"]) for n in by_kind(build()[1], "reentry"))
        later = (soonest + timedelta(minutes=1)).isoformat()
        sats, news = build(generated_at=later)
        self.assertEqual(len(by_kind(news, "reentry")), len(by_kind(build()[1], "reentry")) - 1)
        self.assertEqual(sats["count"], build()[0]["count"] - 1)

    def test_missing_parts_leave_only_their_own_names_out(self):
        c = cut()
        _, news = globedata.build(c["snapshot"], c["sats"], None)          # before the belt list exists
        self.assertEqual([n["norad"] for n in by_kind(news, "belt")], globedata.named(globedata.lead_lines(c["snapshot"])["orbit_change"]))
        self.assertIsNone(news["belt_at"])
        for lead in (None, {}, {"lines": []}, {"at": None, "lines": [{"kind": "orbit_change", "parts": []}]}):
            _, news = build(lead=lead)
            self.assertEqual(by_kind(news, "reentry"), [])
            self.assertTrue(by_kind(news, "belt"))
        for belt in ({"error": "not built"}, {"at_utc": "2026-12-29T17:00:00Z", "satellites": []}):
            globedata.build(c["snapshot"], c["sats"], belt)
        old = {**c["belt"], "at_utc": "2026-12-20T00:00:00Z"}
        self.assertIsNone(globedata.build(c["snapshot"], c["sats"], old)[1]["belt_at"])
        sats, news = globedata.build({}, None)
        self.assertEqual((sats, news["names"], news["launch"]), (None, [], None))
        sats, news = globedata.build(c["snapshot"], {**c["sats"], "rows": []})
        self.assertEqual((sats["count"], news["names"]), (0, []))

    def test_labels(self):
        for name, want in (("FENGYUN 4A", "Fengyun 4A"), ("TJS-24", "TJS-24"), ("LUCH (OLYMP) 2", "Luch (Olymp) 2"),
                           ("GSAT 8", "GSAT 8"), ("USA 340", "USA 340"), ("Starlink 1255", "Starlink 1255")):
            self.assertEqual(globedata.label(name), want)

    def test_files_are_written_from_the_built_site(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "data"
            (data / "geo").mkdir(parents=True)
            (data / "snapshot.json").write_text(json.dumps(CUT["snapshot"]), encoding="utf-8")
            self.assertEqual(globedata.write(tmp), [globedata.NEWS])         # no active list yet
            (data / "sats.json").write_text(json.dumps(CUT["sats"]), encoding="utf-8")
            self.assertEqual(globedata.write(tmp), [globedata.SATS, globedata.NEWS])
            before = json.loads((data / "globe-news.json").read_text(encoding="utf-8"))
            (data / "geo" / "belt-moves.json").write_text(json.dumps(CUT["belt"]), encoding="utf-8")
            globedata.write(tmp)
            after = json.loads((data / "globe-news.json").read_text(encoding="utf-8"))
        self.assertGreater(len(by_kind(after, "belt")), len(by_kind(before, "belt")))


class Launch(unittest.TestCase):
    def rows(self):
        c = cut()
        return globedata.newest_sets(globedata.sat_rows(c["sats"]), c["snapshot"]["payload_sets"])

    def new(self, rows, view):
        return next(r for r in rows if r["norad"] == view["norad"])

    def test_the_view_and_its_family(self):
        view = build()[1]["launch"]
        self.assertEqual(view["name"], "Cosmos 2626")
        self.assertEqual(len(view["family_norads"]), 6)
        self.assertIn("EKS", view["family"])
        self.assertEqual(view["gap"], ["EKS 4", "EKS 3"])
        text = by_kind(build()[1], "launch")[0]["text"]
        self.assertIn("widest gap", text)
        self.assertEqual([n["label"] for n in by_kind(build()[1], "family")], [f"EKS {k}" for k in range(1, 7)])

    def test_an_old_launch_hides_the_view(self):
        for days, shown in ((13, True), (17, False)):
            at = (datetime(2026, 12, 26, tzinfo=timezone.utc) + timedelta(days=days)).isoformat()
            self.assertEqual(build(generated_at=at)[1]["launch"] is not None, shown, days)
        self.assertEqual(by_kind(build(generated_at="2027-02-01T00:00:00Z")[1], "family"), [])

    def test_no_payload_sets_or_no_launch_list_hides_it(self):
        self.assertIsNone(build(payload_sets=None)[1]["launch"])
        self.assertIsNone(build(launches=[])[1]["launch"])

    def test_the_gap_is_said_only_when_it_is_the_widest(self):
        rows, view = self.rows(), build()[1]["launch"]
        new, fam = self.new(rows, view), [r for r in rows if r["norad"] in view["family_norads"]]
        self.assertIsNotNone(globedata.widest_gap(new, fam))
        self.assertIsNone(globedata.widest_gap({**new, "raan": (new["raan"] + 90) % 360}, fam))
        even = [{**fam[0], "raan": 90.0 * k} for k in range(4)]           # four gaps of the same width: none is the widest
        self.assertIsNone(globedata.widest_gap(new, even))

    def test_family_size_and_name(self):
        rows, view = self.rows(), build()[1]["launch"]
        new = self.new(rows, view)
        members = set(view["family_norads"])
        few = [r for r in rows if r["norad"] not in members or r["norad"] in sorted(members)[:2]]
        wider = globedata.find_family(new, few)          # too few in the series: every satellite of that owner in that kind of orbit
        self.assertGreater(len({globedata.series(r["name"]) for r in wider}), 1)
        self.assertIsNone(globedata.family_name([r["name"] for r in wider]))
        self.assertEqual(globedata.find_family(new, [new]), [])
        self.assertIsNone(globedata.family_name(["COSMOS 1", "COSMOS 2"]))

    def test_planes_turn_at_the_rate_the_bulge_gives(self):
        """A 98.2-degree orbit at about 700 km is sun-synchronous: its node moves 360 degrees a year."""
        row = {"n": 14.57, "e": 0.001, "i": 98.2, "raan": 10.0, "epoch": "2026-01-01T00:00:00"}
        moved = globedata.node_at(row, datetime(2026, 1, 11, tzinfo=timezone.utc)) - 10
        self.assertAlmostEqual(moved, 9.86, delta=0.15)


class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (SRC / "index.html").read_text(encoding="utf-8")
        cls.css = (GLOBE / "homeglobe.css").read_text(encoding="utf-8")
        cls.code = {p.name: p.read_text(encoding="utf-8") for p in GLOBE.glob("*.js")}

    def test_credits_on_the_page_and_in_the_register(self):
        page = " ".join(self.html.split())
        reg = {s["id"]: s for s in json.loads((ROOT / "doctrine" / "sources.json").read_text(encoding="utf-8"))["sources"]}
        for credit, source in (
                ("Blue Marble Next Generation, Reto Stöckli, NASA Earth Observatory (NASA Goddard Space Flight Center)", "nasa-blue-marble"),
                ("NASA Earth Observatory images by Joshua Stevens, using Suomi NPP VIIRS data from Miguel Román, NASA GSFC", "nasa-black-marble")):
            self.assertIn(credit, page)
            self.assertIn(credit, reg[source]["licence"])
            self.assertEqual(reg[source]["use"], "ingest")
        self.assertIn("Yale Bright Star Catalogue, 5th edition (Hoffleit and Warren, 1991)", page)
        self.assertIn("Hoffleit and Warren, 1991", reg["yale-bsc5"]["name"])
        self.assertIn("NASA does not endorse this page", page)

    def test_the_page_says_what_the_globe_is(self):
        dock = self.html[self.html.index('id="hg-dock"'):self.html.index('id="hg-card"')]
        for words in ("Dots are drawn far larger than satellites", "the spin moves only the view", "This is not a tracking product", 'id="hg-age"'):
            self.assertIn(words, dock)
        self.assertIn('href="#lead">The last 24 hours</a>', self.html)
        self.assertIn('id="hg-list"', self.html)

    def test_policy_is_unchanged_and_nothing_is_inline(self):
        head = (SRC / "_headers").read_text(encoding="utf-8")
        self.assertEqual(re.search(r"Content-Security-Policy: (.+)", head)[1].strip(), CSP)
        self.assertNotRegex(self.html, r"\sstyle=|<style|<script>|\son[a-z]+=")
        for name, text in self.code.items():
            self.assertNotRegex(text, r"setAttribute\(\s*[\"']style|innerHTML|\beval\(|new Function|https?://", name)

    def test_the_page_keeps_upright_swipes(self):
        self.assertIn(".hg-scene, .hg-scene * { touch-action: pan-y;", self.css)
        self.assertIn(".hg-full .hg-scene, .hg-full .hg-scene * { touch-action: none; }", self.css)
        self.assertIn("if (!full && !e.ctrlKey) return;", self.code["app.js"])
        self.assertIn('"pointercancel"', self.code["app.js"])

    def test_every_id_the_code_reads_is_on_the_page(self):
        ids = set(re.findall(r'id="([^"]+)"', self.html))
        for name, text in self.code.items():
            for want in re.findall(r'(?:\$|press)\("([a-z-]+)"', text):
                self.assertIn(want, ids, name)

    def test_map_links_name_every_setting_the_map_reads(self):
        keys = set(re.findall(r'q\.(?:get|has)\("([a-z]+)"\)|list\("([a-z]+)"', (SRC / "satmap.js").read_text(encoding="utf-8")))
        listed = set(re.findall(r'"([a-z]+)"', re.search(r"MAP_KEYS = \[(.+?)\]", self.code["start.js"], re.S)[1]))
        self.assertEqual({a or b for a, b in keys}, listed)

    def test_owner_colours(self):
        for name, colour in (("us", "#3987e5"), ("cn", "#d95926"), ("ru", "#199e70"), ("other", "#a7adb5")):
            self.assertIn(f"--hg-{name}: {colour};", self.css)

    def test_no_date_or_launch_is_written_into_the_code(self):
        texts = {**self.code, "homeglobe.css": self.css, "globedata.py": (ROOT / "orbit" / "globedata.py").read_text(encoding="utf-8")}
        number = str(CUT["snapshot"]["payload_sets"]["by_launch"][next(k for k, v in CUT["snapshot"]["payload_sets"]["by_launch"].items()
                                                                        if len(v) == 1)][0]["norad"])
        for name, text in texts.items():
            self.assertNotRegex(text, r"20(2[4-9]|3\d)|2626|" + number, name)

    def test_files_are_there(self):
        for f in ("tex/day-2k.webp", "tex/day-4k.webp", "tex/night-2k.webp", "tex/night-4k.webp"):
            self.assertEqual((GLOBE / f).read_bytes()[8:12], b"WEBP")
        self.assertTrue((SRC / "vendor" / "three" / "build" / "three.module.min.js").is_file())
        stars = json.loads((GLOBE / "stars.json").read_text(encoding="utf-8"))
        self.assertEqual(len({len(c) for c in stars["data"]}), 1)
        self.assertLess(max(stars["data"][2]), 6.6)
        self.assertTrue(all(math.isfinite(x) for c in stars["data"] for x in c))


if __name__ == "__main__":
    unittest.main()

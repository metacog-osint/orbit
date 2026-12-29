"""Offline checks for the GEO page (geo.html, tools/geo_page.py; step 4 of doctrine/geo-move-plan.md). No sgp4 or
numpy here: the update run's tests run before tools/requirements-callouts.txt is installed."""
from __future__ import annotations

import base64
import gzip
import hashlib
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import geo_page as G  # noqa: E402


def objs(*norads):
    return [[k, f"OBJ {k}", "2020-001A", "PAYLOAD", "US", "2020-01-01", "LARGE", "zone", 1, "2026-11-18T00:00:00",
             1.0027, 0.0001, 0.05, 80.0, 10.0, 200.0, 0.0] for k in norads]


class RpoPairs(unittest.TestCase):
    def snap(self, rows):
        return {"rpo": {"sheet": "https://example.invalid/sheet", "report": "https://example.invalid/report",
                        "updated": "2026-02-17", "rows": rows}}

    def row(self, chaser, target, text="Jan 25, 2020", start="2020-01-25"):
        return {"tab": "commercial", "date_text": text, "when": {"start": start, "ongoing": False},
                "chaser": "C", "target": "T", "mission_type": "Servicing", "country": "USA",
                "gcat": {"chaser": [{"norad": str(c)} for c in chaser], "target": [{"norad": str(t)} for t in target]}}

    def test_both_ends_near_geo_only(self):
        rows = [self.row([1], [2]), self.row([1], [99]), self.row([98], [97]), self.row([3], [4, 2], start="2022-01-01")]
        out = G.rpo_pairs(self.snap(rows), objs(1, 2, 3, 4))
        got = [(p["chaser"][0], p["target"][0]) for p in out["pairs"]]
        self.assertEqual(got, [(3, 4), (3, 2), (1, 2)])           # newest first; a two-target row gives two pairs
        self.assertEqual(out["one_end_only"], 1)                 # 1 -> 99: counted, not drawn; 98 -> 97: neither
        self.assertIn("CC BY-NC 4.0", out["source"])

    def test_no_snapshot(self):
        out = G.rpo_pairs(None, objs(1))
        self.assertEqual(out["pairs"], [])


class Files(unittest.TestCase):
    def test_events_and_elements(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            for day, evs in (("2026-10-01", [{"day": "2026-10-01", "norad": 5, "kind": "new"}]),
                             ("2026-11-17", [{"day": "2026-11-17", "norad": 6, "kind": "returned"}]),
                             ("2026-11-18", [])):
                (p / f"{day}.geo-region.json").write_text(json.dumps({"day": day, "events": evs}), encoding="utf-8")
            reg = G.region_events(d, "2026-11-18")
            self.assertEqual([e["norad"] for e in reg["events"]], [6])     # 1 Oct is outside the 30 days
            self.assertEqual(reg["from"], "2026-10-20")
            self.assertNotIn("unread", reg)
            (p / "2026-11-16.geo-region.json").write_text('{"day": "2026-11-16", "ev', encoding="utf-8")  # cut short
            reg = G.region_events(d, "2026-11-18")
            self.assertEqual([e["norad"] for e in reg["events"]], [6])
            self.assertEqual(reg["unread"], ["2026-11-16.geo-region.json"])   # named, not skipped silently
            (p / "2026-11-16.geo-region.json").unlink()
            cols = ["norad", "epoch", "n", "e", "i", "raan", "argp", "M", "bstar", "ndot", "nddot", "elset", "rev"]
            rows = [[7, "2026-11-02T00:00:00", 1.0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1],
                    [7, "2026-11-01T00:00:00", 1.0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1],
                    [7, "2026-11-01T00:00:00", 1.1, 0, 0, 0, 0, 0, 0, 0, 0, 2, 1]]       # a re-issued set: the last wins
            with gzip.open(p / "geo-elements-2026-11.json.gz", "wt", encoding="utf-8") as f:
                json.dump({"cols": cols, "rows": rows}, f)
            from datetime import datetime
            el = G.read_elsets(d, datetime(2026, 11, 18))
            self.assertEqual([r["epoch"] for r in el[7]], ["2026-11-01T00:00:00", "2026-11-02T00:00:00"])
            self.assertEqual(el[7][0]["n"], 1.1)

    def test_encode_round_trip(self):
        samples = [(179.99, 0.1, 5.0), (-179.98, 0.12, 6.0), (-179.5, 0.0, -3.0)]
        start, back = G.decode(G.encode(3, samples))
        self.assertEqual(start, 3)
        for a, b in zip(samples, back):
            self.assertAlmostEqual(a[0], b[0], places=2)


class Page(unittest.TestCase):
    def test_import_map_hash_in_csp(self):
        html = (ROOT / "site_src" / "geo.html").read_text(encoding="utf-8")
        body = re.search(r'<script type="importmap">(.*?)</script>', html, re.S).group(1)
        digest = "'sha256-" + base64.b64encode(hashlib.sha256(body.encode("utf-8")).digest()).decode() + "'"
        headers = (ROOT / "site_src" / "_headers").read_text(encoding="utf-8")
        script = re.search(r"script-src ([^;]+)", headers).group(1)
        self.assertIn(digest, script)                       # edit the import map, update the hash
        self.assertNotIn("cdn.", html)                      # three.js and satellite.js are self-hosted

    def test_two_set_list_drawn_apart(self):
        # method orbit-2.38: belt.two_set has its own heading inside the changes section, never merged into its tables
        js = (ROOT / "site_src" / "geo" / "globe.js").read_text(encoding="utf-8")
        self.assertIn("twoSet(left(b.two_set)", js)
        self.assertIn("Seen between two sets", js)
        html = (ROOT / "site_src" / "geo.html").read_text(encoding="utf-8")
        self.assertIn("a second rule that needs only two sets", html)

    def test_globe_point_colours_are_the_dark_owner_tokens(self):
        # method orbit-2.46: every colour mode uses at most the three owner hues and the grey, at their dark values
        # (the globe is a dark canvas in both themes); that set passes the validator with all pairs on #0b0e12
        js = (ROOT / "site_src" / "geo" / "globe.js").read_text(encoding="utf-8")
        css = (ROOT / "site_src" / "style.css").read_text(encoding="utf-8")
        dark = css[css.index("prefers-color-scheme: dark"):]
        token = {k: re.search(r"--g-%s:\s*(#[0-9a-f]{6})" % k, dark).group(1) for k in ("us", "cn", "ru", "other")}
        hue = re.search(r'const HUE = \["(#\w+)", "(#\w+)", "(#\w+)"\], OTHER = "(#\w+)"', js)
        self.assertIsNotNone(hue)
        self.assertEqual(hue.groups(), (token["us"], token["cn"], token["ru"], token["other"]))
        self.assertIn('const SPACE = "#0b0e12"', js)
        self.assertIn("OWNER_HUE = { US: HUE[0], PRC: HUE[1], CIS: HUE[2] }", js)
        mode = js[js.index("function colorOf(o)"):js.index("const shown =")]
        self.assertNotIn("PAL", mode)                       # the five line colours never colour points
        self.assertNotIn("ownerColor", js)                  # colour follows the owner, never its rank by count

    def test_tables_open_in_a_window(self):
        """orbit-2.73: every table the GEO page draws carries tic-fold's window; each mover's account folds under its
        name, a link into it opens it, and its chart is drawn when it opens; the globe's option blocks start closed."""
        js = (ROOT / "site_src" / "geo" / "globe.js").read_text(encoding="utf-8")
        self.assertIn("""return '<div class="tw"><table data-tic-fold><thead><tr>'""", js)
        self.assertNotIn('"<table>"', js)
        self.assertIn("""'<details class="mv-fold"><summary>'""", js)
        self.assertIn('closest("#geo-movers details:not([open])")', js)
        self.assertIn('addEventListener("toggle", () => { if (d.open) drawMoverCharts(); })', js)
        html = (ROOT / "site_src" / "geo.html").read_text(encoding="utf-8")
        self.assertIn('<script src="tic-fold.js" defer></script>', html)
        self.assertEqual(html.count('<details class="globe-filters">'), 2)

    def test_belt_board_shows_the_list_of_moves(self):
        """orbit-2.109: the board draws the Orbit changes page's file and links each satellite to its row there; the finer rule
        stands folded under it without the satellites that list already has. The rows link back to the globe."""
        js = (ROOT / "site_src" / "geo" / "globe.js").read_text(encoding="utf-8")
        self.assertIn('fetch("data/geo/belt-moves.json"', js)
        self.assertIn("""'<a href="changes.html#sat-' + id + '">'""", js)
        self.assertEqual(js.count("+ moveCell("), 2)                     # the drifting table and the listed satellites on the move
        for part in ("left(b.changes)", "left(kept)", "left(b.two_set)", "left(b.not_judged)"):
            self.assertIn(part, js)
        self.assertIn(".filter((e) => !e.role_only)", js)
        changes = (ROOT / "site_src" / "changes.js").read_text(encoding="utf-8")
        self.assertIn('d.id = "sat-" + e.norad', changes)
        self.assertIn('"geo.html#g=" + encodeURIComponent("s:" + e.norad)', changes)
        self.assertIn('href="geo.html#belt-changes"', (ROOT / "site_src" / "changes.html").read_text(encoding="utf-8"))

    def test_belt_board_and_set_gaps_fold(self):
        """orbit-2.75: the Belt board's four parts fold under their own headings with their counts; the first opens on
        a wide screen and starts closed on a phone, as the no-recent-set table does; the caveat's first sentence stays
        in sight with the rest folded under it; the sets that came back fold, closed. Old anchors stay on headings."""
        html = (ROOT / "site_src" / "geo.html").read_text(encoding="utf-8")
        belt = html[html.index('<section class="card" id="belt"'):html.index('<section class="card" id="movers"')]
        for part in ("belt-close", "belt-changes", "belt-drift", "belt-names"):
            self.assertIn(f'<summary><h3 id="{part}">', belt, part)
            self.assertIn(f'<span class="bb-n" id="{part}-n"></span></h3></summary>', belt, part)
        self.assertEqual(belt.count('<details class="bb-fold"'), 4)
        self.assertEqual(belt.count("data-open-wide"), 1)
        self.assertNotIn("<details class=\"bb-fold\" open", belt)
        js = (ROOT / "site_src" / "geo" / "globe.js").read_text(encoding="utf-8")
        self.assertIn('if (matchMedia("(max-width: 34rem)").matches) return;', js)
        self.assertIn("nameTable(g);" + chr(10) + "    openWide();", js)
        self.assertIn("""'<details class="bb-fold sg-why"><summary class="small"><strong>No public set is not the same as no movement.</strong></summary>""", js)
        self.assertIn("""'<details class="bb-fold" data-open-wide><summary><h3>Newest public set '""", js)
        self.assertIn("""'<details class="bb-fold"><summary><h3>A public set again after '""", js)
        page_nav = (ROOT / "site_src" / "page-nav.js").read_text(encoding="utf-8")
        self.assertIn('t.closest("details:not([open])")', page_nav)   # a link into a fold opens it

    def test_one_region_card(self):
        """orbit-2.112: the card draws the region file's own terms, has a link that opens one region, and prints the file's account of a
        longitude and its limits. Its script builds nodes, so no HTML string and no inline style."""
        sys.path.insert(0, str(ROOT))
        from orbit import georegions as R
        site = ROOT / "site_src"
        js = (site / "geo" / "regions.js").read_text(encoding="utf-8")
        html = (site / "geo.html").read_text(encoding="utf-8")
        card = html[html.index('<section class="card" id="over-region"'):html.index('<section class="card" id="movers"')]
        self.assertLess(html.index('<section class="card" id="belt"'), html.index('id="over-region"'))
        self.assertEqual(html.count('id="over-region"'), 1)
        self.assertIn('<script src="geo/regions.js" defer></script>', html)
        self.assertIn('<a href="#over-region">', html)
        self.assertIn('fetch("data/geo/regions.json"', js)
        self.assertEqual(tuple(re.findall(r'\["(\w+)", "[A-Z][^"]+"\]', js[js.index("KINDS = "):js.index("function $")])), R.CHANGES)
        for term in (*R.CHANGES, "over", "counted", "holding", "drifting"):
            self.assertIn(term, R.READING)
        for part in ("d.reading.over", "doc.reading[k[0]]", "d.limits.forEach", "d.credits.map", "x.late", "x.stale", "x.moved_deg === null",
                     "n.last_seen", "n.not_active", "n.by_role", "d.error"):
            self.assertIn(part, js)
        for period in ("1d", "7d", "30d"):
            self.assertIn(f'data-period="{period}"', card)
        for word in ("innerHTML", "style=", ".style", "http"):
            self.assertNotIn(word, js)
        self.assertNotRegex(card + js, r"(?i)\b(cover(s|age|ing)?|serv(es|ing))\b")       # the file's own text says what a longitude does not mean
        for used in set(re.findall(r'\$\("(or-[a-z-]+)"\)', js)):                       # every id is in the page or made by the script
            self.assertTrue(f'id="{used}"' in card or f'.id = "{used}"' in js, used)
        for page in ("sources.html", "brief.html"):
            self.assertIn('href="geo.html#over-region"', (site / page).read_text(encoding="utf-8"), page)

    def test_vendored_three_and_no_inline_styles(self):
        three = ROOT / "site_src" / "vendor" / "three"
        for f in ("build/three.module.min.js", "build/three.core.min.js", "examples/jsm/controls/OrbitControls.js", "LICENSE"):
            self.assertTrue((three / f).exists(), f)
        js = (ROOT / "site_src" / "geo" / "globe.js").read_text(encoding="utf-8")
        self.assertNotIn(' style="', js)                    # the CSP blocks style attributes: data-css instead
        for path in re.findall(r'fetch\("([^"]+)', js):
            self.assertFalse(path.startswith("/"), path)    # relative, like the rest of Orbit's site


if __name__ == "__main__":
    unittest.main()

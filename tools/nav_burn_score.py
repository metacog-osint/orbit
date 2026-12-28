#!/usr/bin/env python3
"""Orbit's change detector against the navigation satellite manoeuvres CODE lists (doctrine/method.md, "The detector against
CODE's list"; docs/validation/navigation-maneuvers.md).

    python tools/nav_burn_score.py --list nav-maneuvers.json --metadata satellites.json --sets DIR [--sets DIR ...] --until DAY --out FILE

--sets takes folders holding daily copies of the satellite map's file (sats.json, schema orbit-sats/1) and element files of the
GEO region (geo-elements-YYYY-MM.json.gz, schema orbit-geo-elements/1). It reads files only and asks no server for anything.

The rule was written down before the first run. maneuver.detect() runs unchanged on every set held. A manoeuvre is testable
with MIN_SETS sets held, one within NEAR_DAYS before it and two within NEAR_DAYS after it. It is found when a listed change
comes within TOLERANCE_H hours of it. A listed change with no manoeuvre that near is unmatched.
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from orbit import maneuver, navburns  # noqa: E402

SCHEMA = "orbit-nav-score/1"
MIN_SETS = maneuver.MIN_PAIRS + 1
NEAR_DAYS = 5
TOLERANCE_H = 12
WIDE_H = 72
MIN_INCLINATION = 10.0      # synchronous satellites under this are left out: CODE's list has none of them
RATE_FROM = 10              # testable manoeuvres in a group before a rate is given
GROUPS = {"medium": "Medium orbit", "inclined-synchronous": "Inclined synchronous orbit"}
NOTE = ("Orbit's change detector, run on public element sets of navigation satellites and compared with the manoeuvres CODE lists for them. "
        "A manoeuvre is testable when enough element sets lie around it. It is found when a listed change comes within 12 hours of it.")
LIMITS = [
    "No rate is given for a kind of orbit until 10 manoeuvres can be tested in it.",
    "An unmatched change may still be a real manoeuvre. CODE does not say its list is complete.",
    "The list has no manoeuvre by a Galileo or a geostationary satellite, so the test says nothing about finding theirs.",
    "A manoeuvre with fewer than two element sets in the five days after it is not tested.",
    "The medium-orbit sets are one reading a day of the public list. A satellite read more often could give another result.",
]
CREDIT = (navburns.CITATION + ". " + maneuver.ATTRIBUTION + " Medium-orbit sets, and some of the others, were read through CelesTrak (celestrak.org).")


def _t(s: str) -> datetime:
    return maneuver._dt(s)


def read_sets(folders: list[Path], keep: set[int] | None = None) -> dict[int, dict[str, list]]:
    """{catalog number: {epoch: set}} from the files in the folders, of the satellites in `keep` (all without it).
    A repeated epoch counts once."""
    out: dict[int, dict[str, list]] = {}
    for p in sorted(q for f in folders for q in Path(f).iterdir() if q.name.endswith((".json", ".json.gz"))):
        raw = p.read_bytes()
        doc = json.loads(gzip.decompress(raw) if p.name.endswith(".gz") else raw)
        cols = doc.get("cols") or doc["fields"]
        k = [cols.index(c) for c in ("norad", "epoch", "n", "e", "i", "raan", "argp")] + [cols.index("M" if "M" in cols else "ma")]
        for r in doc["rows"]:
            if keep is not None and int(r[k[0]]) not in keep:
                continue
            epoch = maneuver._iso(_t(r[k[1]]))
            out.setdefault(int(r[k[0]]), {})[epoch] = [epoch, *(float(r[j]) for j in k[2:]), ""]
    return out


def group(sets: list) -> str | None:
    """Which group a satellite is scored in, from its newest set."""
    n, i = sets[-1][1], sets[-1][3]
    if 1.1 < n < 3:
        return "medium"
    return "inclined-synchronous" if 0.9 <= n <= 1.1 and i >= MIN_INCLINATION else None


def holders(meta: dict, norad: int) -> list[tuple]:
    """[(prn, from, to)] of the broadcast numbers a satellite held in a system CODE lists manoeuvres for."""
    svn = {s for s, w in meta["satellites"].items() if w.get("norad") == norad}
    return [(p, a or "", b) for p, s, a, b in meta["prn"] if s in svn and p[0] in "GRECJ"]


def why_not(sets: list, at: str) -> str | None:
    """Why a manoeuvre can't be tested, or None when it can."""
    t = [_t(s[0]) for s in sets]
    if len(sets) < MIN_SETS:
        return f"{len(sets)} sets held, {MIN_SETS} needed"
    near, m = timedelta(days=NEAR_DAYS), _t(at)
    if not any(m - near <= x <= m for x in t):
        return f"no set in the {NEAR_DAYS} days before it"
    after = sum(m < x <= m + near for x in t)
    return None if after >= 2 else f"{after} sets in the {NEAR_DAYS} days after it, 2 needed"


def near_share(events: list[dict], start: datetime, end: datetime) -> float:
    """Share of the scored period within TOLERANCE_H of any listed change: the chance that a random time would be 'found'."""
    tol, total, last = timedelta(hours=TOLERANCE_H), timedelta(0), start
    for a, b in sorted((_t(e["from"]) - tol, _t(e["to"]) + tol) for e in events):
        a, b = max(a, last), min(b, end)
        if b > a:
            total, last = total + (b - a), b
    return round(total / (end - start), 3) if end > start else 0.0


def score(listed: list[dict], meta: dict, held: dict[int, dict[str, list]], until: datetime) -> dict:
    by_sat: dict[int, list[dict]] = {}
    for r in listed:
        by_sat.setdefault(r["norad"], []).append(r)
    out = {g: {"name": name, "satellites": 0, "systems": {}, "first_set": None, "sets": 0, "satellite_days": 0.0, "maneuvers": [], "unmatched": []}
           for g, name in GROUPS.items()}
    for norad, epochs in sorted(held.items()):
        sets = [epochs[k] for k in sorted(epochs) if _t(k) <= until]
        spans = holders(meta, norad)
        g = group(sets) if sets and spans else None
        if not g:
            continue
        start, end = _t(sets[0][0]), _t(sets[-1][0])
        on_air = lambda e: any(a <= e["to"] and (b is None or e["from"] < b) for _, a, b in spans)
        if not on_air({"from": sets[0][0], "to": sets[-1][0]}):
            continue
        found = maneuver.detect({"sets": sets}, until, (until - start).days + 1)
        events = [e for e in found["events"] if on_air(e)]
        mine = [r for r in by_sat.get(norad, []) if start - timedelta(days=NEAR_DAYS) <= _t(r["at"]) <= until]
        truth = [{"at": r["at"], "from": r["at"], "to": r["at"]} for r in mine]
        hit = maneuver.score(events, truth, TOLERANCE_H)
        wide = maneuver.score(events, truth, WIDE_H)
        box = out[g]
        system = navburns.navhealth.SYSTEMS[spans[-1][0][0]][0]
        box["satellites"] += 1
        box["systems"][system] = box["systems"].get(system, 0) + 1
        box["first_set"] = min(filter(None, (box["first_set"], sets[0][0])))
        box["sets"] += len(sets)
        box["satellite_days"] += (end - start).total_seconds() / 86400
        who = {"norad": norad, "system": system, "sets": len(sets)}
        brief = lambda e: {k: e[k] for k in ("from", "to", "dv_ms", "dominant", "da_km", "z")}
        for r, h, w in zip(mine, hit["announced"], wide["announced"]):
            no = why_not(sets, r["at"])
            box["maneuvers"].append({**who, "prn": r["prn"], "name": r["name"], "at": r["at"], "approximate": r["approximate"],
                                      "testable": no is None, **({"why_not": no} if no else {}), "found": bool(h["events"]),
                                      "found_72h": bool(w["events"]), "changes": [brief(e) for e in h["events"]],
                                      "near_share": near_share(events, start, end)})
        prn = lambda e: next((p for p, a, b in spans if a <= e["to"] and (b is None or e["from"] < b)), None)
        name = next((w.get("name") for w in meta["satellites"].values() if w.get("norad") == norad), None)
        box["unmatched"] += [{**who, "prn": prn(e), "name": name, "noise_ms": found.get("noise_ms"), **brief(e)} for e in hit["extra"]]
    for box in out.values():
        test = [m for m in box["maneuvers"] if m["testable"]]
        n, f = len(test), sum(m["found"] for m in test)
        box.update(satellite_days=round(box["satellite_days"]), testable=n, found=f, missed=n - f,
                   found_72h=sum(m["found_72h"] for m in test), unmatched_count=len(box["unmatched"]),
                   unmatched_satellites=len({u["norad"] for u in box["unmatched"]}),
                   found_share=round(f / n, 2) if n >= RATE_FROM else None)
        box["maneuvers"].sort(key=lambda m: m["at"])
        box["unmatched"].sort(key=lambda u: (u["from"], u["norad"]))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--list", required=True, type=Path)
    ap.add_argument("--metadata", required=True, type=Path)
    ap.add_argument("--sets", required=True, type=Path, action="append")
    ap.add_argument("--until", required=True, help="last UTC day scored, YYYY-MM-DD")
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args(argv)
    listed = json.loads(a.list.read_text(encoding="utf-8"))
    until = datetime.fromisoformat(a.until).replace(tzinfo=timezone.utc) + timedelta(days=1)
    meta = json.loads(a.metadata.read_text(encoding="utf-8"))
    numbered = {w["norad"] for w in meta["satellites"].values() if w.get("norad")}   # those IGS gives a broadcast number
    groups = score(listed["maneuvers"], meta, read_sets(a.sets, numbered), until)
    doc = {"schema": SCHEMA, "until": a.until, "list_last_modified": listed["source"]["last_modified"],
           "note": NOTE, "limits": LIMITS, "attribution": CREDIT,
           "rule": {"min_sets": MIN_SETS, "near_days": NEAR_DAYS, "tolerance_h": TOLERANCE_H, "wide_h": WIDE_H,
                    "min_inclination": MIN_INCLINATION, "rate_from": RATE_FROM, "z": maneuver.Z, "floor_ms": maneuver.FLOOR_MS,
                    "report_ms": maneuver.REPORT_MS}, "groups": groups}
    a.out.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    for g, b in groups.items():
        print(g, {k: v for k, v in b.items() if k not in ("maneuvers", "unmatched")})
    return 0


if __name__ == "__main__":
    sys.exit(main())

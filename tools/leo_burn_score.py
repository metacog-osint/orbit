#!/usr/bin/env python3
"""Orbit's change detector in low orbit against the manoeuvres the missions record (doctrine/method.md, "Low-orbit manoeuvres
against the missions' own records"; docs/validation/leo-maneuvers.md).

    python tools/leo_burn_score.py --files DIR --sets DIR --until DAY --out FILE

--files is a folder with IDS's manoeuvre files as read (ja3man.txt and so on). --sets is a folder of daily copies of the
satellite map's file (sats.json, schema orbit-sats/1). It reads files only and asks no server for anything.

The rule was written down before the first run. maneuver.detect() runs unchanged. A manoeuvre is testable with MIN_SETS sets held,
one within NEAR_DAYS before it and two within NEAR_DAYS after it. It is found when a listed change comes within TOLERANCE_H
hours of it. It is visible when a pair of consecutive sets that near is Z deviations above the satellite's own noise in-track or
cross-track, whatever its size.
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from orbit import idsburns, maneuver  # noqa: E402

SCHEMA = "orbit-leo-score/1"
MIN_SETS = maneuver.MIN_PAIRS + 1
NEAR_DAYS = 3
TOLERANCE_H = 12
RATE_FROM = 10              # testable manoeuvres in a group before a rate is given
BINS = ((0.005, "under 5 mm/s"), (0.010, "5 to 10 mm/s"), (0.020, "10 to 20 mm/s"), (0.050, "20 to 50 mm/s"),
        (1.0, "50 mm/s to 1 m/s"), (float("inf"), "1 m/s or more"))


def _iso(t: datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def read_sets(folder: Path, keep: set[int]) -> dict[int, list]:
    """{catalog number: sets in time order} of the satellites in `keep`. A repeated epoch counts once."""
    out: dict[int, dict[str, list]] = {}
    for p in sorted(q for q in folder.iterdir() if q.name.endswith((".json", ".json.gz"))):
        raw = p.read_bytes()
        doc = json.loads(gzip.decompress(raw) if p.name.endswith(".gz") else raw)
        k = [doc["fields"].index(c) for c in ("norad", "epoch", "n", "e", "i", "raan", "argp", "ma")]
        for r in doc["rows"]:
            if int(r[k[0]]) in keep:
                epoch = maneuver._iso(maneuver._dt(r[k[1]]))
                out.setdefault(int(r[k[0]]), {})[epoch] = [epoch, *(float(r[j]) for j in k[2:]), ""]
    return {n: [e[k] for k in sorted(e)] for n, e in out.items()}


def why_not(t: list[datetime], m: dict) -> str | None:
    """Why a manoeuvre can't be tested, or None when it can."""
    if len(t) < MIN_SETS:
        return f"{len(t)} sets held, {MIN_SETS} needed"
    near = timedelta(days=NEAR_DAYS)
    if not any(m["from"] - near <= x <= m["from"] for x in t):
        return f"no set in the {NEAR_DAYS} days before it"
    after = sum(m["to"] < x <= m["to"] + near for x in t)
    return None if after >= 2 else f"{after} sets in the {NEAR_DAYS} days after it, 2 needed"


def marked_pairs(sets: list) -> list[dict]:
    """Pairs of consecutive sets Z deviations above the satellite's own noise in-track or cross-track, with no floor on size."""
    pairs = maneuver._pairs(sets)
    if len(pairs) < maneuver.MIN_PAIRS:
        return []
    maneuver.terms(pairs)
    base = {c: maneuver._robust([p["dv"][c] for p in pairs]) for c in ("in-track", "cross-track")}
    out = []
    for p in pairs:
        z = {c: (p["dv"][c] - m) / max(s, 1e-6) for c, (m, s) in base.items()}
        top = max(z, key=z.get)
        if z[top] >= maneuver.Z:
            out.append({"from": p["from"], "to": p["to"], "term": top, "z": round(z[top], 1), "ms": round(p["dv"][top], 4)})
    return out


def near_share(spans: list[dict], start: datetime, end: datetime) -> float:
    """Share of the scored period within TOLERANCE_H of any span: the chance that a random time would match."""
    tol, total, last = timedelta(hours=TOLERANCE_H), timedelta(0), start
    for a, b in sorted((maneuver._dt(e["from"]) - tol, maneuver._dt(e["to"]) + tol) for e in spans):
        a, b = max(a, last), min(b, end)
        if b > a:
            total, last = total + (b - a), b
    return round(total / (end - start), 3) if end > start else 0.0


def score(records: dict[int, list[dict]], held: dict[int, list], until: datetime) -> dict:
    """The score of every satellite in `records` ({catalog number: idsburns.parse() rows}) on the sets held."""
    names = {n: name for _, n, name in idsburns.SATELLITES.values()}
    rows, unmatched, satellites = [], [], []
    for norad in sorted(records):
        sets = [s for s in held.get(norad, []) if maneuver._dt(s[0]) <= until]
        t = [maneuver._dt(s[0]) for s in sets]
        if not sets:
            satellites.append({"norad": norad, "name": names[norad], "sets": 0})
            continue
        found = maneuver.detect({"sets": sets}, until, (until - t[0]).days + 1)
        events, marks = found["events"], marked_pairs(sets)
        mine = [m for m in records[norad] if t[0] <= m["from"] <= until]
        truth = [{"from": _iso(m["from"]), "to": _iso(m["to"])} for m in mine]
        hit = maneuver.score(events, truth, TOLERANCE_H)
        seen = maneuver.score(marks, truth, TOLERANCE_H)
        who = {"norad": norad, "name": names[norad]}
        satellites.append({**who, "sets": len(sets), "from": sets[0][0], "to": sets[-1][0], "days": round((t[-1] - t[0]).total_seconds() / 86400, 1),
                           "longest_gap_h": found["max_gap_h"], "noise_ms": found.get("noise_ms"), "manoeuvres": len(mine), "listed": len(events),
                           "under_floor_off_track": found.get("leo_off_track"), "newest_record": _iso(records[norad][-1]["to"]),
                           "marked_pairs": len(marks), "marked_pairs_unmatched": len(seen["extra"])})
        unmatched += [{**who, **{k: e[k] for k in ("from", "to", "dv_ms", "dominant", "da_km", "z")}} for e in hit["extra"]]
        for m, h, v in zip(mine, hit["announced"], seen["announced"]):
            n = min(sets, key=lambda s: abs(maneuver._dt(s[0]) - m["from"]))[1]
            net, no = idsburns.net_ms(m, n), why_not(t, m)
            rows.append({**who, "from": h["from"], "to": h["to"], "burns": len(m["burns"]), "total_ms": round(idsburns.total_ms(m), 4),
                         "net_ms": round(net["net"], 4), "net_along_ms": round(net["along"], 4), "net_cross_ms": round(net["cross"], 4),
                         "size": next(label for top, label in BINS if net["net"] < top), "testable": no is None,
                         **({"why_not": no} if no else {}), "found": bool(h["events"]), "visible": bool(v["events"]), "pairs": v["events"],
                         "chance_found": near_share(events, t[0], t[-1]), "chance_visible": near_share(marks, t[0], t[-1])})
    test = [r for r in rows if r["testable"]]

    def tally(group: list[dict]) -> dict:
        n = len(group)
        out = {"testable": n, "found": sum(r["found"] for r in group), "visible": sum(r["visible"] for r in group)}
        return out | ({"found_share": round(out["found"] / n, 2), "visible_share": round(out["visible"] / n, 2)} if n >= RATE_FROM else {})

    days = sum(s.get("days", 0) for s in satellites)
    loose = sum(s.get("marked_pairs_unmatched", 0) for s in satellites)
    return {"satellites": satellites, "satellite_days": round(days), "manoeuvres": len(rows), "all": tally(test),
            "by_size": [{"size": label, **tally([r for r in test if r["size"] == label])} for _, label in BINS],
            "unmatched": unmatched, "unmatched_per_100_days": round(100 * len(unmatched) / days, 1) if days else None,
            "marked_pairs_unmatched": loose, "marked_pairs_unmatched_per_100_days": round(100 * loose / days, 1) if days else None,
            "rows": sorted(rows, key=lambda r: r["from"])}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--files", required=True, type=Path)
    ap.add_argument("--sets", required=True, type=Path)
    ap.add_argument("--until", required=True, help="last UTC day scored, YYYY-MM-DD")
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args(argv)
    records = {norad: idsburns.parse((a.files / f"{stem}man.txt").read_bytes(), key)
               for key, (stem, norad, _) in idsburns.SATELLITES.items()}
    until = datetime.fromisoformat(a.until).replace(tzinfo=timezone.utc) + timedelta(days=1)
    doc = {"schema": SCHEMA, "until": a.until,
           "rule": {"min_sets": MIN_SETS, "near_days": NEAR_DAYS, "tolerance_h": TOLERANCE_H, "rate_from": RATE_FROM, "z": maneuver.Z,
                    "floor_ms": maneuver.FLOOR_MS, "leo_off_track_ms": maneuver.LEO_OFF_TRACK_MS},
           "attribution": idsburns.CITATION, **score(records, read_sets(a.sets, set(records)), until)}
    a.out.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print({k: v for k, v in doc.items() if k not in ("rows", "satellites", "rule", "attribution")})
    return 0


if __name__ == "__main__":
    sys.exit(main())

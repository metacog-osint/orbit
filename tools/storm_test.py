"""The storm-mark back test (orbit-2.82): Orbit's orbit-change detector on ten objects in low orbit through the
geomagnetic storms of April to November 2024, set against NOAA's Kp record. Local only.

    python tools/storm_test.py [--json]

Reads the stored case `storms24` (tools/orbit.py CASES; Space-Track GP_HISTORY, kept in data/state/spacetrack/,
never in the repository) and NOAA SWPC's archived quarterly Daily Geomagnetic Data files for 2024
(tests/fixtures/noaa_dgd_2024Q*.txt, US Government work). Nothing is requested. What it found is written up in
docs/validation/storm-mark.md; tests/test_swx.py pins it where the case file is present."""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))

from orbit import maneuver, swx  # noqa: E402

# Objects that cannot manoeuvre: no propulsion system (HST, Swift, WISE, AIM, TIMED), or dead since 2012 (Envisat).
# A change the detector lists for one of them is not a manoeuvre.
PASSIVE = {20580: "no propulsion", 28485: "no propulsion", 36119: "no propulsion", 31304: "no propulsion",
           26998: "no propulsion", 27386: "dead since April 2012"}
FLOWN = {25544: "crewed station, reboosts", 48274: "crewed station, reboosts", 43476: "flown, rare manoeuvres",
         39452: "flown, rare manoeuvres"}
# An object's last 15 days before it reentered are left out: the final decay is a steady steepening, not a storm.
FINAL_DAYS = 15
TAILS = (0, 12, 24, 48)
BEFORE_DAYS = 7


def cli():
    spec = importlib.util.spec_from_file_location("orbit_cli", ROOT / "tools" / "orbit.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def kp_2024() -> list[dict]:
    rows = []
    for q in ("Q2", "Q3", "Q4"):
        rows += swx.kp_from_dgd((ROOT / "tests" / "fixtures" / f"noaa_dgd_2024{q}.txt").read_text(encoding="utf-8"))
    return rows


def run(data_dir: Path | None = None) -> dict | None:
    c = cli()
    case = c.CASES["storms24"]
    data_dir = data_dir or ROOT / "data"
    own = c._st_read(data_dir, case["file"], None)
    if own is None:
        return None
    records = c.case_records(data_dir, case, own)
    now = datetime.fromisoformat(case["now"].replace("Z", "+00:00"))
    store = maneuver.merge({}, records, now, keep_days=case["keep_days"])
    t0, t1 = case["from"] + "T00:00:00Z", case["to"] + "T00:00:00Z"
    for obj in store.values():  # the ISS's stored case starts in January; this test reads the storm span only
        obj["sets"] = [s for s in obj["sets"] if t0 <= s[0] <= t1]
        obj.pop("view_from", None)
    rep = maneuver.report(store, now, case["window_days"])
    kp = [r for r in kp_2024() if t0 <= r["t"] < t1]
    windows = swx.storm_windows(kp)
    span_h = (swx._dt(t1) - swx._dt(t0)).total_seconds() / 3600

    def share(min_g: int, tail: float) -> float:
        """The share of the whole span inside a drag span at min_g or above (overlaps counted once)."""
        spans = sorted((swx._dt(w["from"]), swx._dt(w["to"]) + timedelta(hours=tail)) for w in windows if w["g"] >= min_g)
        tot, end = 0.0, None
        for a, b in spans:
            a = max(a, end) if end else a
            if b > a:
                tot += (b - a).total_seconds() / 3600
                end = b
        return round(tot / span_h, 3)

    objects = []
    for o in rep["objects"]:
        n = o["norad"]
        obj = store[str(n)]
        sets = obj["sets"]
        last = swx._dt(sets[-1][0])
        gone = bool(obj.get("decay")) and last < now - timedelta(days=2)
        cut = swx._iso(last - timedelta(days=FINAL_DAYS)) if gone else None
        events = []
        for e in o["events"]:
            ev = {k: e[k] for k in ("from", "to", "dv_ms", "dv_sma_ms", "dominant", "da_km", "z", "pairs")}
            ev["final_decay"] = bool(cut and e["to"] > cut)
            ev["by"] = {f"g{g}_t{t}": bool(swx.storm_for(e["from"], e["to"], windows, t, g))
                        for g in (1, 2, 3) for t in TAILS}
            st = swx.storm_for(e["from"], e["to"], windows)
            ev["storm"] = st
            events.append(ev)
        # The drag itself, listed or not: the semi-major axis lost across each window's drag span, against what
        # the object's own median rate of the BEFORE_DAYS days before the window would give in the same time
        # (pairs inside another G3+ window's drag span are not part of "before"). Left out: a window with under
        # 2 pairs inside or under 5 before it, and one with a raise of 0.5 km or more inside or before it (a reboost).
        pairs = maneuver._pairs(sets)
        rate = median(p["da"] / p["dt"] for p in pairs if p["dt"] >= maneuver.MIN_RATE_DT)
        alt = round(maneuver._a(sets[0][1]) - maneuver.RE)
        drag = []
        for w in windows:
            a, b = w["from"], swx._iso(swx._dt(w["to"]) + timedelta(hours=swx.TAIL_H))
            a0 = swx._iso(swx._dt(a) - timedelta(days=BEFORE_DAYS))
            inside = [p for p in pairs if p["from"] >= a and p["to"] <= b and (not cut or p["to"] <= cut)]
            before = [p for p in pairs if p["from"] >= a0 and p["to"] <= a and p["dt"] >= maneuver.MIN_RATE_DT
                      and not any(v is not w and v["g"] >= 3 and p["to"] >= v["from"] and p["from"] <= swx._iso(
                          swx._dt(v["to"]) + timedelta(hours=swx.TAIL_H)) for v in windows)]
            if len(inside) < 2 or len(before) < 5 or any(p["da"] > 0.5 for p in inside + before):
                continue
            days = sum(p["dt"] for p in inside)
            da = sum(p["da"] for p in inside)
            base = median(p["da"] / p["dt"] for p in before)
            if base >= 0:
                continue
            drag.append({"window": w["from"], "g": w["g"], "sets": len(inside) + 1, "days": round(days, 2),
                         "da_km": round(da, 3), "usual_km": round(base * days, 3), "ratio": round(da / (base * days), 2)})
        objects.append({"norad": n, "name": o["name"], "kind": PASSIVE.get(n) or FLOWN.get(n), "passive": n in PASSIVE,
                        "alt_km": alt, "sets": len(sets), "usual_km_day": round(rate, 4), "events": events,
                        "leo_off_track": o.get("leo_off_track"), "drag": drag})

    def tally(objs, key):
        evs = [e for o in objs for e in o["events"] if not e["final_decay"]]
        return {"listed": len(evs), "marked": sum(1 for e in evs if e["by"][key]),
                "lowering_marked": sum(1 for e in evs if e["by"][key] and e["dominant"] == "in-track" and e["da_km"] < 0),
                "lowering_unmarked": sum(1 for e in evs if not e["by"][key] and e["dominant"] == "in-track" and e["da_km"] < 0)}

    passive = [o for o in objects if o["passive"]]
    flown = [o for o in objects if not o["passive"]]
    grid = {f"g{g}_t{t}": {"share_of_time": share(g, t), "passive": tally(passive, f"g{g}_t{t}"),
                           "flown": tally(flown, f"g{g}_t{t}")} for g in (1, 2, 3) for t in TAILS}
    ratios = {}
    for g in (1, 2, 3, 4, 5):
        xs = sorted(d["ratio"] for o in objects for d in o["drag"] if d["g"] == g)
        if xs:
            ratios[g] = {"n": len(xs), "median": round(median(xs), 2), "min": xs[0], "max": xs[-1],
                         "over_1_5": sum(1 for x in xs if x >= 1.5)}
    return {"span": [t0, t1], "kp_intervals": len(kp), "windows": windows, "drag_ratio_by_g": ratios,
            "windows_by_g": {g: sum(1 for w in windows if w["g"] == g) for g in (1, 2, 3, 4, 5)},
            "objects": objects, "grid": grid, "final_decay_listed": sum(1 for o in objects for e in o["events"] if e["final_decay"])}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    res = run()
    if res is None:
        print("No stored case file (data/state/spacetrack/case_storms_2024.json.gz): run "
              "`python tools/orbit.py maneuver-case storms24` once with Space-Track credentials.")
        return 1
    if "--json" in argv:
        print(json.dumps(res, indent=1))
        return 0
    print(f"Span {res['span'][0]} to {res['span'][1]}: {res['kp_intervals']} Kp intervals, {len(res['windows'])} "
          f"storm windows at G1 or above, by highest level {res['windows_by_g']}.")
    for w in res["windows"]:
        if w["g"] >= 3:
            print(f"  G{w['g']} Kp {w['kp_max']:.2f}  {w['from']} to {w['to']} ({w['intervals']} intervals)")
    for o in res["objects"]:
        print(f"{o['norad']:>6} {o['name'][:16]:16s} {o['alt_km']:>4} km  {o['kind']:26s} sets {o['sets']:4d}  "
              f"usual {o['usual_km_day'] * 1000:.0f} m/day")
        for e in o["events"]:
            st = e["storm"]
            tag = f"G{st['g']} window from {st['from'][:13]}" if st else "no window"
            print(f"         {e['from'][:16]} -> {e['to'][:16]} {e['dv_ms']:7.3f} m/s {e['dominant']:12s} da {e['da_km']:8.2f} km  "
                  f"{tag}{'  [final decay]' if e['final_decay'] else ''}")
        for d in o["drag"]:
            if d["g"] >= 3:
                print(f"         drag  {d['window'][:10]} G{d['g']}: {d['da_km'] * 1000:7.0f} m in {d['days']} d, "
                      f"before-rate gives {d['usual_km'] * 1000:6.0f} m, x{d['ratio']}")
    print("Semi-major axis lost in a window's drag span against the rate of the 7 days before it, by the window's "
          "highest level (object-windows; median, least, most; how many at 1.5 times or more):")
    for g, r in res["drag_ratio_by_g"].items():
        print(f"  G{g}: {r['n']:3d}  median x{r['median']}  x{r['min']} to x{r['max']}  {r['over_1_5']} at x1.5 or more")
    print("min level / tail h: share of time, then passive and flown objects' listed changes (marked of listed; "
          "in-track lowerings marked and unmarked)")
    for k, v in res["grid"].items():
        p, f = v["passive"], v["flown"]
        print(f"  {k:8s} {v['share_of_time'] * 100:5.1f}%  passive {p['marked']}/{p['listed']} (lowerings {p['lowering_marked']} "
              f"marked, {p['lowering_unmarked']} not)  flown {f['marked']}/{f['listed']} (lowerings {f['lowering_marked']} marked, "
              f"{f['lowering_unmarked']} not)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

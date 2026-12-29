"""Sun-synchronous orbits (ideas#1016): for each sun-synchronous satellite in the active set, the node's local time,
how fast that time drifts, how fast the orbit loses height, and its height against its name family's median, each
with its basis, and from orbit-2.81 a status in words about the orbit only (status()), never whether the
satellite works. Rules: doctrine/method.md, "Sun-synchronous orbits" and "Sun-synchronous upkeep status".

Inputs are the files the `sats` lane already writes (CelesTrak's "active" group, once a UTC day; 18th Space Defense
Squadron GP data). The lane also keeps a short daily history of each sun-synchronous satellite's mean motion
(data/state/sso_history.json), because the height trend from successive daily sets is steadier than the one from a
set's own decay term; until an object has HISTORY_MIN daily sets the trend falls back to that term and says so.
Design life is shown only where a reviewed entry in orbit/data/catalog/design-life.yml gives it with its source.
Standard library only."""
from __future__ import annotations

import json
import re
import math
import statistics
from pathlib import Path

from orbit import neighbours as nb

SCHEMA = "orbit-sso/1"
HISTORY_SCHEMA = "orbit-sso-history/1"
HISTORY_KEEP = 30     # daily sets kept per object (the state archive keeps every earlier copy)
HISTORY_MIN = 7       # daily sets before the trend comes from them
HISTORY_SPAN = 6.0    # days those sets must span
FAMILY_MIN = 3        # members before a family median is shown
FIELDS = ["norad", "name", "cc", "family", "epoch", "ltan", "ltdn", "drift_min_yr", "h_km", "i",
          "family_median_h_km", "family_n", "trend_m_day", "trend_basis", "trend_sets", "trend_days", "status"]
HELD_MIN_YR = 10.0    # measured node-time change under this many minutes a year reads "held"
HELD_M_DAY = 5.0      # measured height change under this many metres a day reads "held"
CREDIT = ("Element sets: CelesTrak (celestrak.org), GP group 'active', from the 18th Space Defense Squadron's GP data; "
          "node times, drift and height trends are Orbit's own arithmetic on those sets")
DESIGN_LIFE = Path(__file__).with_name("data") / "catalog" / "design-life.yml"


def _sso_rows(sats_doc: dict) -> list[tuple[dict, dict]]:
    out = []
    for el in nb.active_index(sats_doc):
        sec = nb.secular(el["n"], el["e"], el["i"])
        if nb.is_sun_sync(el, sec):
            out.append((el, sec))
    return out


def update_history(hist: dict | None, sats_doc: dict) -> dict:
    """Add today's set of each sun-synchronous satellite to the history: [epoch, mean motion, node], one per
    new epoch, newest HISTORY_KEEP kept. Objects no longer sun-synchronous or no longer in the active set drop out
    (the state lane's archive keeps every earlier copy)."""
    old = (hist or {}).get("objects") or {}
    objs = {}
    for el, _ in _sso_rows(sats_doc):
        pts = [p for p in old.get(el["norad"], []) if p[0] != el["epoch"][:19]]
        pts.append([el["epoch"][:19], el["n"], el["raan"]])
        pts.sort(key=lambda p: p[0])
        objs[el["norad"]] = pts[-HISTORY_KEEP:]
    return {"schema": HISTORY_SCHEMA, "read_at": sats_doc.get("read_at"), "objects": objs}


def _trend(pts: list, e: float, i: float) -> tuple[float, int, float] | None:
    """Least-squares slope of mean height (metres a day) over the daily sets, with the count and span in days."""
    if len(pts) < HISTORY_MIN:
        return None
    t0 = nb.parse_epoch(pts[0][0])
    xs = [(nb.parse_epoch(p[0]) - t0).total_seconds() / 86400.0 for p in pts]
    if xs[-1] - xs[0] < HISTORY_SPAN:
        return None
    ys = [nb.secular(p[1], e, i)["h_km"] * 1000.0 for p in pts]
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx <= 0:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx, len(pts), xs[-1] - xs[0]


def status(pts: list, e: float, i: float) -> str | None:
    """A status in words about the orbit only, from the daily sets once there are HISTORY_MIN of them over
    HISTORY_SPAN days: the measured change of node local time (least squares, minutes a year) and of height. Never a
    word about whether the satellite works."""
    pts = [p for p in pts if len(p) >= 3]
    if len(pts) < HISTORY_MIN:
        return None
    t0 = nb.parse_epoch(pts[0][0])
    xs = [(nb.parse_epoch(p[0]) - t0).total_seconds() / 86400.0 for p in pts]
    if xs[-1] - xs[0] < HISTORY_SPAN:
        return None
    lt0 = nb.node_local_time(pts[0][2], t0)["ltdn"]
    ys = [lt0 * 60 + nb.wrap180((nb.node_local_time(p[2], nb.parse_epoch(p[0]))["ltdn"] - lt0) * 15) * 4 for p in pts]
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    rate = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx * 365.25
    h = _trend(pts, e, i)
    days = round(xs[-1])
    node = (f"node time held within {max(1, math.ceil(max(ys) - min(ys)))} min over {days} days"
            if abs(rate) < HELD_MIN_YR else f"node time drifting {abs(rate):.0f} min a year "
            f"{'later' if rate > 0 else 'earlier'} (measured over {days} days)")
    height = "" if not h else ("height held" if abs(h[0]) < HELD_M_DAY else f"losing {abs(h[0]):.0f} m a day" if h[0] < 0
                               else f"gaining {h[0]:.0f} m a day")
    return node + (", " + height if height else "")


def _trend_from_set(n: float, ndot: float, a_km: float) -> float:
    """The set's own decay term: MEAN_MOTION_DOT is half the rate of change of mean motion (rev/day^2), and
    da/dt = -(2/3) a (dn/dt) / n. Metres a day."""
    return -(2.0 / 3.0) * a_km * (2.0 * ndot) / n * 1000.0


def load_design_life(path: Path = DESIGN_LIFE) -> dict:
    """Reviewed design-life entries by NORAD number. Each needs years, a source name, a URL and the date it was read;
    an entry without one stops the build, so no value goes out without its source. A tiny reader for the file's own
    flat format (a list of `- norad:` blocks of `key: value` lines), standard library only."""
    if not path.exists():
        return {}
    out, cur = {}, None
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split(" #", 1)[0].rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^(\s*-\s+|\s+)(\w+):\s*(.*)$", line)
        if not m:
            raise ValueError(f"design-life.yml: cannot read {raw!r}")
        if m.group(1).strip() == "-":
            cur = {}
            out.setdefault("_list", []).append(cur)
        if cur is None:
            raise ValueError(f"design-life.yml: {raw!r} is outside an entry")
        cur[m.group(2)] = m.group(3).strip().strip('"')
    res = {}
    for e in out.get("_list", []):
        for k in ("norad", "name", "years", "source", "url", "read", "says"):
            if not e.get(k):
                raise ValueError(f"design-life.yml: entry {e} has no {k}")
        res[str(int(e["norad"]))] = {"years": float(e["years"]), "source": e["source"], "url": e["url"],
                                     "read": e["read"], "says": e["says"]}
    return res


def build(sats_doc: dict, hist: dict | None, design_life: dict | None = None) -> dict:
    """The public file: one row per sun-synchronous satellite (FIELDS), plus design life where sourced."""
    rows = _sso_rows(sats_doc)
    fam_h: dict[str, list[float]] = {}
    for el, sec in rows:
        f = nb.family(el["name"])
        if f:
            fam_h.setdefault(f, []).append(sec["h_km"])
    hobjs = (hist or {}).get("objects") or {}
    out = []
    for el, sec in rows:
        t = nb.parse_epoch(el["epoch"])
        lt = nb.node_local_time(el["raan"], t)
        f = nb.family(el["name"])
        members = fam_h.get(f) or []
        med = statistics.median(members) if len(members) >= FAMILY_MIN else None
        tr = _trend(hobjs.get(el["norad"]) or [], el["e"], el["i"])
        if tr:
            trend, basis, sets, days = tr[0], "daily", tr[1], tr[2]
        else:
            trend = _trend_from_set(el["n"], el.get("ndot") or 0.0, sec["a_km"])
            basis, sets, days = "set", len(hobjs.get(el["norad"]) or []), None
        out.append([int(el["norad"]), el["name"], el.get("cc"), f or None, el["epoch"][:19], lt["ltan"], lt["ltdn"],
                    round(nb.drift_min_per_year(sec["nodedot"]), 1), round(sec["h_km"], 1), round(el["i"], 3),
                    None if med is None else round(med, 1), len(members) if f else 0, round(trend, 1), basis, sets,
                    None if days is None else round(days, 1), status(hobjs.get(el["norad"]) or [], el["e"], el["i"])])
    out.sort(key=lambda r: r[0])
    dl = {k: v for k, v in (design_life or {}).items() if int(k) in {r[0] for r in out}}
    return {"schema": SCHEMA, "read_at": sats_doc.get("read_at"), "credit": CREDIT, "count": len(out),
            "rules": {"sun_sync_max_drift_deg_day": nb.SSO_MAX_DRIFT, "history_min_sets": HISTORY_MIN,
                      "history_min_days": HISTORY_SPAN, "family_min": FAMILY_MIN},
            "fields": FIELDS, "rows": out, "design_life": dl}


def read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    except ValueError:
        return None

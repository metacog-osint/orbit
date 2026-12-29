"""Orbit changes in watched objects' element sets (orbit-2.4, 14 Nov 2026). Replaces the 1 Nov seed engine, which
called any 0.35 m/s difference a manoeuvre (drag and fit noise exceed that in low orbit) and gave its confidence
from a formula.

The method, for each watched object, over its stored Space-Track element sets (GP and GP_HISTORY):
  1. One set per epoch: where Space-Track has re-issued an epoch, the later-created set is kept.
  2. For each pair of consecutive sets, the changes in semi-major axis (from mean motion), inclination, right
     ascension of the ascending node and eccentricity, less what the object's own steady drift would give over
     that interval (the median rate across its pairs: drag decay, nodal precession). From orbit-2.43 the node's
     J2 precession is first removed at the rate of each pair's own orbit (node_rate_j2), and the median then takes
     only what is left (lunar and solar pull, higher zonal terms): one median rate left a decaying orbit's faster
     precession in long pairs (15 Nov 2026 review: a 4.5-day gap at 450 km and 51.6 deg listed 2.5 m/s
     cross-track with no burn).
  3. Each change as a velocity: in-track from semi-major axis (v * da / 2a), cross-track from inclination and node
     (v * angle), eccentricity (v * de / 2).
  4. The object's own noise: for each of the three, the median and 1.4826 * median absolute deviation across all
     its pairs. A pair is marked when one of them is at least Z (8) of those deviations above the median AND the
     total is at least FLOOR_MS (0.05 m/s). At least MIN_PAIRS (10) pairs are needed before anything is marked.
     A change is reported only when its total is at least REPORT_MS for its regime: 0.25 m/s at GEO (14 Nov
     2026, after the known case gave four 0.06-0.19 m/s marks on the dead BeiDou-2 G2), FLOOR_MS elsewhere.
  5. Marked pairs less than a day apart are one change, but only when they agree: the same dominant term
     (in-track, cross-track or eccentricity) and the same sign of semi-major-axis change as the change so far
     (orbit-2.6, 15 Nov 2026; before, SJ-21's lowering, raising, tow and return of 17-26 Jan 2022 read as one).
  6. In low orbit a change is listed only when it is mainly in-track, or when its cross-track or eccentricity
     total is LEO_OFF_TRACK_MS (1 m/s) or more; the rest are counted, not listed (orbit-2.8, 15 Nov 2026). On
     the ISS known case low-orbit cross-track noise is 0.32 m/s against 0.006 m/s in-track, and all nine marks
     NASA did not list were cross-track or eccentricity at 0.28-0.84 m/s.
  7. Each listed change also carries dv_sma_ms, the velocity the net semi-major-axis change alone gives
     (v * |da| / 2a, steady drift removed), beside the total, which adds the noisier cross-track and eccentricity
     terms.
  8. At GEO a change is listed only once the set after it confirms it (orbit-2.47): from the set before the change
     to the set after its first marked pair, the change again reaches Z deviations and 0.25 m/s. When it does not,
     that one set lay off the orbit (it gives a change and its return); the set is left out, counted as `one_set`,
     and the rule runs again. A change at the newest set is counted as `awaiting_next_set` until the next set.
  9. At GEO, listed cross-track changes less than EPISODE_DAYS (2) apart are one north-south episode, listed once at
     its net size (orbit-2.60): the median orbit of the EPISODE_SETS (3) sets before its first change against the 3
     sets after its last, as a plane change (the orbit normal), with the object's steady drift (lunar and solar
     pull on the plane) removed over the time between them. Neither window crosses another listed change or a
     tracking gap; when one can't hold 3 sets the changes stay as listed. A lone change is an episode of one. In the days after a station-keeping burn the published sets jump
     back and forth in plane before they settle, and each jump was listed; the net size is what the burn left. An
     episode whose net size is under the GEO floor is counted (`episode_below_report`), not listed; one with fewer
     than 3 sets after it waits (`awaiting_settle`). In-track and eccentricity changes are listed as before.

 10. The window lists whole changes (orbit-2.86). A change is listed while its last set is inside the last
     WINDOW_DAYS, with every marked pair that belongs to it, also those that ended before the window. Until then the
     window cut the pairs first, so a change of several pairs lost its oldest ones as it aged: its start date, its
     size and its id moved, and what was left read as a change nobody had listed before (Luch (Olymp) 2, 22 Dec
     2026: the change of 15 Oct to 30 Nov, 16.1 m/s, became one of 22 to 30 Nov, 8.0 m/s).

What a mark means: the published orbit moved by more than this object's element sets usually move. Most such
marks are manoeuvres; a re-fit after a tracking gap, a single element set fitted off the orbit, a mis-tagged set,
or (in low orbit) a geomagnetic storm's drag can give the same. Orbit says which object, when and how much; never why, and never a warning. What the
known cases measure (`python tools/orbit.py maneuver-case sj21|iss|luch2`; docs/validation/maneuver-calibration.md):
in low orbit all five of NASA's announced ISS reboosts of 2024, and no change outside NASA's list (10 listed,
each within 12 hours of a reboost); at GEO the Shijian-21 tow of BeiDou-2
G2 (January 2022). Before step 8, about a quarter of Luch (Olymp) 2's listed changes came in out-and-back pairs, the
pattern of a single off set (21 pairs in 176 changes; 1 pair in 119 after it). No case covers highly elliptical orbits or small GEO station-keeping burns.
In medium orbit, satellites get listed changes about as often as rocket bodies and debris do (0.24 and 0.21 per object-month,
Nov-Dec 2026), so one listed change there is weak evidence of a manoeuvre.
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from statistics import median


def event_ids(events: list[dict]) -> list[str]:
    """Each listed change's public id, in the order of `events` (orbit-2.64): `orbit:maneuver:<norad>:<from day>`,
    the form used before, for an object's first change starting that UTC day; a later change of the same
    object starting the same day adds `:2`, `:3` in order of `from`. Two changes under a day apart that disagree
    stay separate (`_agrees`), and before 2.64 they shared one id."""
    order = sorted(range(len(events)), key=lambda i: (events[i]["norad"], events[i]["from"]))
    seen: dict[str, int] = {}
    ids = [""] * len(events)
    for i in order:
        base = f"orbit:maneuver:{events[i]['norad']}:{events[i]['from'][:10]}"
        seen[base] = seen.get(base, 0) + 1
        ids[i] = base if seen[base] == 1 else f"{base}:{seen[base]}"
    return ids

PUBLISH = True  # disclaimer approved 14 Nov 2026 (doctrine/spacetrack-disclaimer.md); False holds the lane
ATTRIBUTION = ("Element sets: Space-Track.org, United States Space Command (USSPACECOM), 18th Space Defense Squadron, "
               "redistributed under USSPACECOM's blanket approval for basic SSA data. Orbit-change analysis: The "
               "Intelligence Company, not reviewed or endorsed by USSPACECOM. Not for operational use.")  # section 3

MU = 398600.4418  # km^3/s^2
RE = 6378.137     # km
J2 = 0.001082616  # WGS-72, the gravity model SGP4 element sets are fitted with
SIDEREAL_REV_DAY = 1.0027379093
LUNISOLAR_DEG_DAY = 0.00638  # the Sun's and Moon's part of geo_turn() at zero inclination, fitted on Nov 2026 sets (orbit-2.98)
Z = 8.0
FLOOR_MS = 0.05
REPORT_MS = {"GEO": 0.25}  # smallest reported change by regime; FLOOR_MS where a regime is not listed
LEO_OFF_TRACK_MS = {"cross-track": 1.0, "eccentricity": 1.0}  # LEO: smallest listed change by dominant term (orbit-2.8)
IMPLAUSIBLE_FRAC = 1.0  # a pair needing more than the orbital speed itself is a fitting error, never published
MIN_PAIRS = 10
MERGE_DAYS = 1.0
MIN_RATE_DT = 0.1   # days: pairs closer than this do not set the steady-drift rate
WINDOW_DAYS = 30    # changes reported from the last 30 days
KEEP_DAYS = 120     # the analysis reads the sets of the last 120 days (view()); the store keeps every set
STALE_DAYS = 3      # no new set for this long is named: an untracked object looks exactly like a quiet one
WINDOW_MARGIN_DAYS = 10  # changes this much older than the window are still worked out, so an episode keeps its start
GAP_LABEL_H = 48    # a change measured across a gap this long or longer is labelled: it happened somewhere inside it
CONFIRM_REGIMES = ("GEO",)  # a change is listed once the next set confirms it (orbit-2.47); see confirmed()
EPISODE_REGIMES = ("GEO",)  # cross-track changes close together are one episode at its net size (orbit-2.60)
EPISODE_DAYS = 2.0          # listed cross-track changes less than this apart (end of one to start of the next)
EPISODE_SETS = 3            # sets either side whose median orbit gives the episode's net change
REVERSAL_REGIMES = ("GEO",)  # a listed cross-track change that nearly cancels the one before it says so (orbit-2.115)
REVERSAL_LEFT = 0.25        # the two turns of the orbit plane together leave this share of the smaller one, or less
REVERSAL_DAYS = 15          # from the end of the older change to the start of the newer one
J2000 = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)
COMPONENTS = ("in-track", "cross-track", "eccentricity")


def _dt(s: str) -> datetime:
    s = s.strip().replace(" ", "T").rstrip("Z")
    return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)


def _iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def norm(rec: dict) -> list:
    """A Space-Track GP / GP_HISTORY record reduced to [epoch, mean motion, e, i, node, perigee arg, mean anomaly,
    created]."""
    return [_iso(_dt(rec["EPOCH"])), float(rec["MEAN_MOTION"]), float(rec["ECCENTRICITY"]), float(rec["INCLINATION"]),
            float(rec["RA_OF_ASC_NODE"]), float(rec["ARG_OF_PERICENTER"]), float(rec["MEAN_ANOMALY"]),
            str(rec.get("CREATION_DATE") or "")]


def merge(store: dict, records: list[dict], now: datetime, keep_days: int = KEEP_DAYS) -> dict:
    """Add Space-Track records to the store {norad: {name, object_id, country, decay, sets, view_from}}; one set
    per epoch (the later-created one). Every set is kept (retention rule, 18 Nov 2026: the store is copied to the
    private archive, tic-archive release orbit-state-YYYY-MM). Until 19 Nov 2026 sets older than keep_days were
    dropped here; now `view_from` records that cutoff and view() applies it, so the analysis reads exactly what
    it read before."""
    cutoff = _iso(now - timedelta(days=keep_days))
    for rec in records:
        key = str(int(rec["NORAD_CAT_ID"]))
        obj = store.setdefault(key, {"sets": []})
        obj.update({"name": rec.get("OBJECT_NAME"), "object_id": rec.get("OBJECT_ID"),
                    "country": rec.get("COUNTRY_CODE"), "decay": rec.get("DECAY_DATE")})
        row = norm(rec)
        by_epoch = {s[0]: s for s in obj["sets"]}
        old = by_epoch.get(row[0])
        if old is None or row[7] >= old[7]:
            by_epoch[row[0]] = row
        obj["sets"] = sorted(by_epoch.values(), key=lambda s: s[0])
        obj["view_from"] = cutoff
    return store


def view(obj: dict) -> list:
    """The sets the analysis reads: those from `view_from` (keep_days before the last merge that touched the
    object), as the store held them when merge() still dropped older sets. A store written before 19 Nov 2026 has
    no view_from and was already cut, so all its sets are read."""
    sets = obj.get("sets") or []
    cut = obj.get("view_from")
    return [s for s in sets if s[0] >= cut] if cut else sets


def _a(n_rev_day: float) -> float:
    n = n_rev_day * 2 * math.pi / 86400.0
    return (MU / n ** 2) ** (1 / 3)


def _gmst_deg(t: datetime) -> float:
    d = (t - J2000).total_seconds() / 86400.0
    return (280.46061837 + 360.98564736629 * d) % 360.0


def _wrap180(x: float) -> float:
    return (x + 180.0) % 360.0 - 180.0


def regime(n: float, e: float) -> str:
    a = _a(n)
    if e > 0.25:
        return "HEO"
    if a * (1 + e) - RE < 2000:
        return "LEO"
    if 0.9 < n < 1.1 and e < 0.05:
        return "GEO"
    return "MEO"


def geo_turn(n: float, e: float, i_deg: float) -> float:
    """Degrees a day (east +) that a near-geosynchronous orbit's mean longitude gains beyond its mean motion, because
    perigee and node turn slowly: Earth's oblateness, 1.5 n J2 (Re / p)^2 (2 - 2.5 sin^2 i - cos i), less the Sun's
    and Moon's part, LUNISOLAR_DEG_DAY (1 - 1.5 sin^2 i + 0.75 sin i cos i tan(i / 2)). About +0.007 at zero
    inclination, +0.006 at 10 degrees and -0.004 at 55 (method.md, "GEO drift counts the turn of perigee and node")."""
    i = math.radians(i_deg)
    s, c = math.sin(i), math.cos(i)
    p = _a(n) * (1.0 - e * e)
    return (1.5 * n * 360.0 * J2 * (RE / p) ** 2 * (2.0 - 2.5 * s * s - c)
            - LUNISOLAR_DEG_DAY * (1.0 - 1.5 * s * s + 0.75 * s * c * math.tan(i / 2.0)))


def geo_drift(n: float, e: float, i_deg: float) -> float:
    """Drift along the belt in degrees a day (east +) of a near-geosynchronous orbit: the mean motion against Earth's
    rotation, plus geo_turn()."""
    return (n - SIDEREAL_REV_DAY) * 360.0 + geo_turn(n, e, i_deg)


def geo_height(n: float) -> float:
    """Height above (+) or below (-) geostationary altitude (km), from the mean motion alone."""
    return _a(n) - _a(SIDEREAL_REV_DAY)


def geo_position(s: list) -> dict:
    """Sub-satellite longitude (east +) at the set's epoch and drift in degrees a day (east +), near-circular
    geosynchronous orbits only."""
    t = _dt(s[0])
    lon = _wrap180(s[4] + s[5] + s[6] - _gmst_deg(t))
    return {"lon": round(lon, 2), "drift_deg_day": round(geo_drift(s[1], s[2], s[3]), 3)}


def node_rate_j2(a: float, e: float, i_deg: float) -> float:
    """The first-order secular nodal precession from Earth's oblateness (J2), degrees a day:
    -1.5 n J2 (Re / p)^2 cos i, with n from a (two-body), p = a (1 - e^2)."""
    n = math.sqrt(MU / a ** 3)
    p = a * (1.0 - e * e)
    return math.degrees(-1.5 * n * J2 * (RE / p) ** 2 * math.cos(math.radians(i_deg))) * 86400.0


def _pairs(sets: list) -> list[dict]:
    """Consecutive set pairs. `dnode` is the node's change less the J2 precession each pair's own orbit gives
    (orbit-2.43): the mean of the rates at its two sets, times the interval, so a decaying orbit's faster
    precession is not left in the residual. Wrapped to +-180 degrees only after that removal."""
    out = []
    for p, q in zip(sets, sets[1:]):
        dt = (_dt(q[0]) - _dt(p[0])).total_seconds() / 86400.0
        if dt <= 0:
            continue
        a0, a1 = _a(p[1]), _a(q[1])
        j2 = (node_rate_j2(a0, p[2], p[3]) + node_rate_j2(a1, q[2], q[3])) / 2 * dt
        out.append({"from": p[0], "to": q[0], "dt": dt, "a": (a0 + a1) / 2, "i": (p[3] + q[3]) / 2,
                    "da": a1 - a0, "di": q[3] - p[3], "dnode": _wrap180(q[4] - p[4] - j2), "de": q[2] - p[2],
                    "p": p, "q": q})
    return out


def _robust(xs: list[float]) -> tuple[float, float]:
    m = median(xs)
    return m, 1.4826 * median(abs(x - m) for x in xs)


def _dominant(g: list[dict]) -> str:
    dv = {c: sum(p["dv"][c] for p in g) for c in COMPONENTS}
    return max(dv, key=dv.get)


def _agrees(g: list[dict], p: dict) -> bool:
    """A marked pair joins the change before it only with the same dominant term and the same sign of
    semi-major-axis change (a zero change agrees with either sign)."""
    da_g, da_p = sum(q["da"] for q in g), p["da"]
    return _dominant(g) == _dominant([p]) and da_g * da_p >= 0


def terms(pairs: list[dict], rate: dict | None = None) -> dict:
    """Each pair's change as velocities (p["dv"], p["total"]), less the object's own steady drift: the median rate
    across its pairs of the semi-major axis, inclination, node (after J2) and eccentricity, or `rate` when given
    (a confirming pair is judged with the rates of the object's own pairs). Returns the rates."""
    if rate is None:
        rated = [p for p in pairs if p["dt"] >= MIN_RATE_DT] or pairs
        rate = {k: median(p[k] / p["dt"] for p in rated) for k in ("da", "di", "dnode", "de")}
    for p in pairs:
        v = math.sqrt(MU / p["a"]) * 1000.0  # m/s
        ja = p["da"] - rate["da"] * p["dt"]
        ji = math.radians(p["di"] - rate["di"] * p["dt"])
        # Wrap the residual, not only the raw change: over a long gap the expected precession passes 180 degrees
        # and an unwrapped residual is off by 360 (a 28.5 deg orbit, 30-day gap, gave 22,902 m/s cross-track).
        jn = math.radians(_wrap180(p["dnode"] - rate["dnode"] * p["dt"])) * math.sin(math.radians(p["i"]))
        je = p["de"] - rate["de"] * p["dt"]
        p["ja"], p["v"] = ja, v
        p["dv"] = {"in-track": abs(v * ja / (2 * p["a"])), "cross-track": v * math.hypot(ji, jn),
                   "eccentricity": abs(v * je / 2)}
        p["total"] = math.sqrt(sum(x * x for x in p["dv"].values()))
    return rate


def detect(obj: dict, now: datetime, window_days: int = WINDOW_DAYS) -> dict:
    """Orbit's rule on the object's sets. In CONFIRM_REGIMES (GEO) a change is listed only once the set after it
    confirms it (orbit-2.47): from the set before the change to the set after its first marked pair, the change must again
    reach Z robust deviations of the object's noise and the regime's listing floor. When it does not, the set that
    ends the change's first marked pair alone made it (one set off the orbit, which also gives the out-and-back pair it returns by): that set
    is left out and the rule runs again. A change ending at the newest set waits for the next set."""
    sets = list(view(obj))
    off: list[str] = []
    while True:
        out, drop = _detect(sets, now, window_days)
        if drop is None:
            break
        off.append(sets[drop][0])
        sets = sets[:drop] + sets[drop + 1:]
    cutoff = _iso(now - timedelta(days=window_days))
    if out["regime"] in CONFIRM_REGIMES:
        out["sets"] = len(sets) + len(off)
        off = [e for e in off if e >= cutoff]
        out["one_set"] = len(off)          # changes the next set did not confirm: counted, not listed
        out["one_set_epochs"] = off
    if out["regime"] in EPISODE_REGIMES and out["events"]:
        episodes(out, sets, cutoff)
    if out["regime"] in REVERSAL_REGIMES:
        reversals(out["events"], sets, cutoff)
    out["events"] = [e for e in out["events"] if e["to"] >= cutoff]   # whole changes that end inside the window
    return out


def _nvec(s: list) -> tuple[float, float, float]:
    """The orbit normal (sin i sin node, -sin i cos node, cos i), a unit vector: near zero inclination it moves
    smoothly where the node alone swings through tens of degrees, and at any inclination the angle it turns through
    is the plane change, so an inclination change on an inclined geosynchronous orbit keeps its full size."""
    i, o = math.radians(s[3]), math.radians(s[4])
    return math.sin(i) * math.sin(o), -math.sin(i) * math.cos(o), math.cos(i)


def _settled(sets: list, t: list) -> dict:
    """Median orbit normal and semi-major axis of a few sets, at the median of their epochs."""
    h = [_nvec(s) for s in sets]
    ts = sorted(t)
    k = len(ts) // 2
    mid = ts[k] if len(ts) % 2 else ts[k - 1] + (ts[k] - ts[k - 1]) / 2
    return {"n": [median(v[c] for v in h) for c in range(3)], "a": median(_a(s[1]) for s in sets),
            "i": median(s[3] for s in sets), "t": mid}


def _normal_rate(sets: list, t: list) -> list[float]:
    """The steady drift of the orbit normal a day: the median rate across the object's pairs of sets."""
    rated = [(p, q, (tq - tp).total_seconds() / 86400.0) for p, q, tp, tq in zip(sets, sets[1:], t, t[1:])]
    rated = [(_nvec(p), _nvec(q), dt) for p, q, dt in rated if dt >= MIN_RATE_DT]
    return [median((q[c] - p[c]) / dt for p, q, dt in rated) for c in range(3)]


def _turn(sets: list, t: list, before: list[int], after: list[int], rate: list) -> tuple[list[float], float, float]:
    """The change of the orbit normal from the sets at indices `before` to those at `after`, its steady drift removed
    (a vector), with the orbital speed (m/s) and the inclination change (deg)."""
    b = _settled([sets[k] for k in before], [t[k] for k in before])
    a = _settled([sets[k] for k in after], [t[k] for k in after])
    dt = (a["t"] - b["t"]).total_seconds() / 86400.0
    sma = (a["a"] + b["a"]) / 2
    v = math.sqrt(MU / sma) * 1000.0
    return [a["n"][c] - b["n"][c] - rate[c] * dt for c in range(3)], v, a["i"] - b["i"]


def _net(sets: list, t: list, before: list[int], after: list[int], rate: list) -> tuple[float, float]:
    """Net plane change (m/s) and inclination change (deg) from the sets at indices `before` to those at `after`,
    the steady drift of the orbit normal removed. The caller picks windows of EPISODE_SETS sets that cross no
    other listed change and no tracking gap (_window)."""
    dn, v, di = _turn(sets, t, before, after, rate)
    return v * math.hypot(*dn), di


def _window(t: list, start: int, step: int, bound: int) -> tuple[list[int], bool]:
    """Up to EPISODE_SETS set indices from `start` going `step` (-1 back, +1 on), none past `bound` (the set that
    ends the listed change before, or starts the one after) and no pair GAP_LABEL_H or more apart. Also whether the
    window stopped only at the end of the record (more sets may come), not at a change or a gap."""
    w, k, end = [start], start, False
    while len(w) < EPISODE_SETS:
        j = k + step
        if j < 0 or j >= len(t):
            end = True
            break
        if (step < 0 and j < bound) or (step > 0 and j > bound):
            break
        if abs((t[j] - t[k]).total_seconds()) / 3600.0 >= GAP_LABEL_H:
            break
        w.append(j)
        k = j
    return sorted(w), end


def episodes(out: dict, sets: list, cutoff: str = "") -> None:
    """Step 9 (orbit-2.60): the listed cross-track changes of a GEO object, grouped into episodes (less than
    EPISODE_DAYS from the end of one to the start of the next), each listed once at its net size. A change measured
    across a tracking gap (`gap`, GAP_LABEL_H) is left as listed: sparse sets give no settled orbit either side, and
    chained gap changes would make one episode of weeks. So is an episode with fewer than EPISODE_SETS sets before
    it (the start of the record). Changes in place in out["events"]; counts in out["episode_merged"],
    out["episode_below_report"] and out["awaiting_settle"], of the episodes that end at `cutoff` or later."""
    t = [_dt(s[0]) for s in sets]
    idx = {s[0]: k for k, s in enumerate(sets)}
    rate = _normal_rate(sets, t)
    grouped = lambda e: e["dominant"] == "cross-track" and not e.get("gap")
    ct = sorted((e for e in out["events"] if grouped(e)), key=lambda e: e["from"])
    groups: list[list[dict]] = []
    for e in ct:
        if groups and (_dt(e["from"]) - _dt(groups[-1][-1]["to"])).total_seconds() / 86400.0 < EPISODE_DAYS:
            groups[-1].append(e)
        else:
            groups.append([e])
    keep = [e for e in out["events"] if not grouped(e)]
    out["episode_merged"] = 0           # listed cross-track changes folded into an episode with others
    out["episode_below_report"] = 0     # episodes whose net change is under the floor: counted, not listed
    out["awaiting_settle"] = 0          # episodes without EPISODE_SETS sets after them yet
    floor = REPORT_MS.get(out["regime"], FLOOR_MS)
    listed = [(idx[e["from"]], idx[e["to"]], id(e)) for e in out["events"]]
    for g in groups:
        first, last = g[0], g[-1]
        k0, k1 = idx[first["from"]], idx[last["to"]]
        own = {id(e) for e in g}
        # neither window may reach across another listed change (any term) or a tracking gap: a window that did
        # would take that change's plane change into this episode (27 Nov review, BeiDou-2 G2 after its raise)
        lo = max((b for a, b, i in listed if i not in own and b <= k0), default=0)
        hi = min((a for a, b, i in listed if i not in own and a >= k1), default=len(sets) - 1)
        before, _ = _window(t, k0, -1, lo)
        after, at_end = _window(t, k1, +1, hi)
        if len(before) < EPISODE_SETS:
            keep.extend(g)  # no settled orbit before it (the start of the record, a change or a gap): as listed
            continue
        if len(after) < EPISODE_SETS:
            if at_end:   # more sets may come: it waits for them
                out["awaiting_settle"] += last["to"] >= cutoff
                out.setdefault("awaiting", []).append({"from": first["from"], "to": last["to"]})
            else:        # a change or a gap comes first: as listed
                keep.extend(g)
            continue
        total, di = _net(sets, t, before, after, rate)  # the plane change alone: an in-track burn is listed apart
        if total < floor:
            out["episode_below_report"] += last["to"] >= cutoff
            continue
        out["episode_merged"] += len(g) - 1 if last["to"] >= cutoff else 0
        ev = {"from": first["from"], "to": last["to"], "dv_ms": round(total, 3),
              "dv_sma_ms": round(sum(e["dv_sma_ms"] for e in g), 3),
              "dominant": "cross-track", "da_km": round(sum(e["da_km"] for e in g), 2),
              "di_deg": round(di, 4),
              "z": max(e["z"] for e in g), "pairs": sum(e["pairs"] for e in g),
              "longest_gap_h": max(e["longest_gap_h"] for e in g),
              "episode": {"changes": len(g), "listed_ms": round(sum(e["dv_ms"] for e in g), 3),
                          "sets_each_side": EPISODE_SETS}}
        gaps = [e["gap"] for e in g if e.get("gap")]
        if gaps:
            ev["gap"] = max(gaps, key=lambda x: x["hours"])
        if first.get("geo") and last.get("geo"):
            ev["geo"] = {"lon_before": first["geo"]["lon_before"], "lon_after": last["geo"]["lon_after"],
                         "drift_before": first["geo"]["drift_before"], "drift_after": last["geo"]["drift_after"],
                         "height_before_km": first["geo"]["height_before_km"],
                         "height_after_km": last["geo"]["height_after_km"]}
        if last.get("confirmed_by"):
            ev["confirmed_by"] = last["confirmed_by"]
        keep.append(ev)
    out["events"] = sorted(keep, key=lambda e: e["from"])


def reversals(events: list[dict], sets: list, cutoff: str = "") -> None:
    """Step 10 (orbit-2.115): a listed cross-track change that nearly cancels the listed cross-track change before it
    gets `reverses`: that change's `from` and `to`, and the plane change the two leave together (`left_ms`). Each is
    the turn of the orbit normal from up to EPISODE_SETS sets before it to as many after it (_window). They nearly
    cancel when the two turns added together leave REVERSAL_LEFT of the smaller one or less, and the newer starts
    within REVERSAL_DAYS of the older one's end. The sum is of the two changes alone: what the orbit did between
    them is not in it. It changes no listing and says nothing of a cause. Both must end at `cutoff` or later, so the
    change that is named is always on the list too."""
    plane = sorted((e for e in events if e["dominant"] == "cross-track" and e["to"] >= cutoff), key=lambda e: e["from"])
    if len(plane) < 2:
        return
    t = [_dt(s[0]) for s in sets]
    idx = {s[0]: k for k, s in enumerate(sets)}
    rate = _normal_rate(sets, t)
    spans = [(idx[e["from"]], idx[e["to"]], id(e)) for e in events]

    def turn(e):
        k0, k1 = idx[e["from"]], idx[e["to"]]
        lo = max((b for a, b, i in spans if i != id(e) and b <= k0), default=0)
        hi = min((a for a, b, i in spans if i != id(e) and a >= k1), default=len(sets) - 1)
        return _turn(sets, t, _window(t, k0, -1, lo)[0], _window(t, k1, +1, hi)[0], rate)

    for old, new in zip(plane, plane[1:]):
        if not timedelta(0) <= _dt(new["from"]) - _dt(old["to"]) <= timedelta(days=REVERSAL_DAYS):
            continue
        (a, _, _), (b, v, _) = turn(old), turn(new)
        left = math.hypot(*(x + y for x, y in zip(a, b)))
        if left <= REVERSAL_LEFT * min(math.hypot(*a), math.hypot(*b)):
            new["reverses"] = {"from": old["from"], "to": old["to"], "left_ms": round(v * left, 3)}


def _confirmed(g: list[dict], sets: list, idx: dict, rate: dict, base: dict, reg: str):
    """For a change (its marked pairs `g`): the index of the set after its first marked pair, and whether the pair
    from the set before the change to that set is marked again by the same rule. A change that goes on over several
    sets is confirmed by its own next set. None when no later set is held yet."""
    j = idx[g[0]["to"]]
    if j + 1 >= len(sets):
        return None, False
    pair = _pairs([g[0]["p"], sets[j + 1]])
    if not pair:
        return j + 1, False
    p = pair[0]
    terms([p], rate)
    z = max((p["dv"][c] - base[c][0]) / max(base[c][1], 1e-6) for c in COMPONENTS)
    return j + 1, z >= Z and p["total"] >= REPORT_MS.get(reg, FLOOR_MS) and p["total"] <= p["v"] * IMPLAUSIBLE_FRAC


def _detect(sets: list, now: datetime, window_days: int) -> tuple[dict, int | None]:
    """One pass of the rule. Returns (result, None), or (partial result, index of a set to leave out) when a GEO
    change is not confirmed by the set after it."""
    out = {"sets": len(sets), "events": [], "regime": None, "last_epoch": sets[-1][0] if sets else None,
           "max_gap_h": None, "note": None}
    if not sets:
        out["note"] = "no element sets"
        return out, None
    last = sets[-1]
    out["regime"] = reg = regime(last[1], last[2])
    if reg == "GEO":
        out["geo"] = geo_position(last)
    age = (now - _dt(last[0])).total_seconds() / 86400.0
    if age > STALE_DAYS:
        out["note"] = f"no new element set for {age:.1f} days"
    pairs = _pairs(sets)
    if pairs:
        out["max_gap_h"] = round(max(p["dt"] for p in pairs) * 24, 1)
    if len(pairs) < MIN_PAIRS:
        out["note"] = out["note"] or f"baseline too short ({len(pairs)} pairs of {MIN_PAIRS})"
        return out, None
    rate = terms(pairs)
    base = {c: _robust([p["dv"][c] for p in pairs]) for c in COMPONENTS}
    out["noise_ms"] = {c: round(base[c][1], 4) for c in COMPONENTS}
    cutoff = _iso(now - timedelta(days=window_days))
    out["implausible"] = 0
    marked = []
    for p in pairs:
        z = {c: (p["dv"][c] - base[c][0]) / max(base[c][1], 1e-6) for c in COMPONENTS}
        p["z"] = z
        if p["total"] > p["v"] * IMPLAUSIBLE_FRAC:
            if p["to"] >= cutoff:
                out["implausible"] += 1  # counted, never listed: no burn changes velocity by the orbital speed
            continue
        if max(z.values()) >= Z and p["total"] >= FLOOR_MS:
            marked.append(p)
    groups: list[list[dict]] = []
    for p in marked:
        if groups and (_dt(p["from"]) - _dt(groups[-1][-1]["to"])).total_seconds() / 86400.0 < MERGE_DAYS                 and _agrees(groups[-1], p):
            groups[-1].append(p)
        else:
            groups.append([p])
    out["below_report"] = 0
    out["leo_off_track"] = 0
    confirm = reg in CONFIRM_REGIMES
    if confirm:
        out["awaiting_next_set"] = 0
        idx = {s[0]: k for k, s in enumerate(sets)}
    reach = _iso(now - timedelta(days=window_days + WINDOW_MARGIN_DAYS))
    for g in groups:
        if g[-1]["to"] < reach:
            continue
        inside = g[-1]["to"] >= cutoff  # the counts are the window's; older changes only keep an episode whole
        total = sum(p["total"] for p in g)
        if total < REPORT_MS.get(reg, FLOOR_MS):
            out["below_report"] += inside  # counted, not listed
            continue
        dv = {c: sum(p["dv"][c] for p in g) for c in COMPONENTS}
        dominant = max(dv, key=dv.get)
        if reg == "LEO" and total < LEO_OFF_TRACK_MS.get(dominant, 0.0):
            out["leo_off_track"] += inside  # counted, not listed: low-orbit cross-track and eccentricity noise
            continue
        if confirm:
            nxt, ok = _confirmed(g, sets, idx, rate, base, reg)
            if nxt is None:
                out["awaiting_next_set"] += 1  # counted, not listed until the next set confirms it
                out.setdefault("awaiting", []).append({"from": g[0]["from"], "to": g[-1]["to"]})
                continue
            if not ok:
                return out, idx[g[0]["to"]]
        a = sum(p["a"] for p in g) / len(g)
        ev = {"from": g[0]["from"], "to": g[-1]["to"], "dv_ms": round(total, 3),
              "dv_sma_ms": round(g[0]["v"] * abs(sum(p["ja"] for p in g)) / (2 * a), 3),
              "dominant": dominant, "da_km": round(sum(p["da"] for p in g), 2),
              "di_deg": round(sum(p["di"] for p in g), 4), "z": round(max(max(p["z"].values()) for p in g), 1),
              "pairs": len(g)}
        gap = max(g, key=lambda p: p["dt"])  # the widest pair: the change can sit anywhere inside it
        ev["longest_gap_h"] = round(gap["dt"] * 24, 1)
        if ev["longest_gap_h"] >= GAP_LABEL_H:
            ev["gap"] = {"from": gap["from"], "to": gap["to"], "hours": ev["longest_gap_h"]}
        if reg == "GEO":
            b, a = geo_position(g[0]["p"]), geo_position(g[-1]["q"])
            ev["geo"] = {"lon_before": b["lon"], "lon_after": a["lon"], "drift_before": b["drift_deg_day"],
                         "drift_after": a["drift_deg_day"], "height_before_km": round(geo_height(g[0]["p"][1]), 1),
                         "height_after_km": round(geo_height(g[-1]["q"][1]), 1)}
        if confirm:
            ev["confirmed_by"] = sets[nxt][0]
        out["events"].append(ev)
    return out, None


def score(events: list[dict], announced: list[dict], tolerance_h: float = 12.0, storm: dict | None = None) -> dict:
    """Listed changes against announced manoeuvres. A change (somewhere between its first and last element set)
    hits an announced one when the two spans come within tolerance_h hours. Changes that hit nothing are extra;
    those inside the storm span are named apart (drag, not a manoeuvre)."""
    tol = timedelta(hours=tolerance_h)

    def near(e, a):
        return _dt(e["from"]) - tol <= _dt(a["to"]) and _dt(e["to"]) + tol >= _dt(a["from"])

    out = [{**a, "events": [e for e in events if near(e, a)]} for a in announced]
    used = {id(e) for h in out for e in h["events"]}
    extra = sorted((e for e in events if id(e) not in used), key=lambda e: e["from"])
    in_storm = [e for e in extra if storm and _dt(e["from"]) <= _dt(storm["to"]) and _dt(e["to"]) >= _dt(storm["from"])]
    hits = sum(1 for h in out if h["events"])
    return {"announced": out, "hits": hits, "misses": len(out) - hits, "extra": extra, "in_storm": in_storm}


def report(store: dict, now: datetime, window_days: int = WINDOW_DAYS) -> dict:
    objs = []
    for key, obj in sorted(store.items(), key=lambda kv: int(kv[0])):
        d = detect(obj, now, window_days)
        objs.append({"norad": int(key), "name": obj.get("name"), "object_id": obj.get("object_id"),
                     "country": obj.get("country"), "decay": obj.get("decay"), **d})
    events = sorted(({"norad": o["norad"], "name": o["name"], "object_id": o["object_id"], "country": o["country"],
                      "regime": o["regime"], **e} for o in objs for e in o["events"]),
                    key=lambda e: e["to"], reverse=True)
    return {"objects": objs, "events": events, "window_days": window_days,
            "thresholds": {"z": Z, "floor_ms": FLOOR_MS, "report_ms": REPORT_MS, "leo_off_track_ms": LEO_OFF_TRACK_MS,
                           "confirm_regimes": list(CONFIRM_REGIMES),
                           "episode_regimes": list(EPISODE_REGIMES), "episode_days": EPISODE_DAYS,
                           "episode_sets": EPISODE_SETS, "reversal_regimes": list(REVERSAL_REGIMES),
                           "reversal_left": REVERSAL_LEFT, "reversal_days": REVERSAL_DAYS,
                           "min_pairs": MIN_PAIRS, "merge_days": MERGE_DAYS}}

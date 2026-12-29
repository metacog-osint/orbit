"""Worked examples for the Sources page ("How the numbers are worked out"): each picks a current object from the run's
own data and keeps every step of its arithmetic, so the page can fill the numbers into the rule. Published at
data/examples.json; the page shows times in the viewer's zone.

1. node_time(): the local mean solar time at an orbit's ascending node, from one element set (CelesTrak's GP group
   'active', the satellite map's file): at the set's epoch the node lies at right ascension RAAN; Earth's rotation
   angle then (GMST, the same formula as maneuver._gmst_deg) puts it at longitude RAAN - GMST; local mean time there is
   UT + longitude / 15 h. Landsat 9 when the file holds it (a published reference: a 10:00 descending node, so about
   22:00 ascending), else the newest near-polar, retrograde, near-circular low orbit. Spherical earth, mean sun;
   the node drifts between sets (sun-synchronous orbits are built to hold it).
2. manoeuvre(): the first orbit change listed in the snapshot (maneuvers.events): the velocity the semi-major axis
   change alone implies, v |da| / 2a, against the size Orbit lists (dv_sma_ms, worked on each pair's own a and v,
   so it can differ in the second decimal).
3. drift(): a geostationary object's drift along the belt from its mean motion n (revolutions a day): (n - 1.0027379)
   x 360 degrees a day plus the slow turn of perigee and node (maneuver.geo_drift), and its height above or below the geostationary radius from n
   (a = (mu / n^2)^(1/3)). The listed change's object when it is geostationary and drifting, else the object in
   the satellite map's file within NEAR_KM of the geostationary radius drifting fastest, with a set under 3 days old.

Each returns None when the data has no such object; the page then says so.
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

from . import maneuver

MU = maneuver.MU
GEO_A = (MU / (maneuver.SIDEREAL_REV_DAY * 2 * math.pi / 86400.0) ** 2) ** (1 / 3)
NODE_NORAD = 49260          # Landsat 9
DRIFT_MIN = 0.1             # degrees a day: drifting, as the GEO page's rule
FRESH_DAYS = 3
NEAR_KM = 1000           # within this of the geostationary radius: an object of the belt, not one long left in a disposal orbit


def _dt(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _iso(t: datetime) -> str:
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def a_km(n_rev_day: float) -> float:
    return maneuver._a(n_rev_day)


def _rows(sats: dict | None) -> list[dict]:
    if not sats:
        return []
    f = sats.get("fields") or []
    return [dict(zip(f, r)) for r in sats.get("rows") or []]


def node_time(sats: dict | None) -> dict | None:
    rows = [r for r in _rows(sats) if r.get("epoch") and r.get("raan") is not None and r.get("n")]
    pick = next((r for r in rows if r.get("norad") == NODE_NORAD), None)
    if pick is None:
        polar = [r for r in rows if 96 <= (r.get("i") or 0) <= 101 and (r.get("e") or 1) < 0.01 and 13.5 <= r["n"] <= 15.6]
        pick = max(polar, key=lambda r: r["epoch"], default=None)
    if pick is None:
        return None
    t = _dt(pick["epoch"])
    gmst = maneuver._gmst_deg(t)
    lon = maneuver._wrap180(pick["raan"] - gmst)
    ut_h = t.hour + t.minute / 60 + (t.second + t.microsecond / 1e6) / 3600
    lmt = (ut_h + lon / 15) % 24
    return {"norad": pick["norad"], "name": pick["name"], "epoch": _iso(t), "inc": pick["i"], "raan": pick["raan"],
            "gmst": round(gmst, 3), "node_lon": round(lon, 3), "ut_h": round(ut_h, 4), "lmt_h": round(lmt, 4),
            "lmt": "%02d:%02d" % divmod(round(lmt * 60) % 1440, 60),
            "descending_h": round((lmt + 12) % 24, 4)}


def manoeuvre(snap: dict) -> dict | None:
    evs = [e for e in ((snap.get("maneuvers") or {}).get("events") or []) if e.get("da_km") is not None
           and e.get("dv_sma_ms") is not None and (e.get("elements") or {}).get("n")]
    if not evs:
        return None
    e = max(evs, key=lambda x: x.get("to") or "")
    a_after = a_km(e["elements"]["n"])
    a = a_after - e["da_km"] / 2                       # midway between before and after
    v = math.sqrt(MU / a) * 1000                       # m/s
    dv = v * abs(e["da_km"]) / (2 * a)
    return {"norad": e.get("norad"), "name": e.get("gcat_name") or e.get("name"), "regime": e.get("regime"),
            "from": e.get("from"), "to": e.get("to"), "da_km": e["da_km"], "a_km": round(a, 1), "v_ms": round(v, 1),
            "dv_sma_ms": round(dv, 2), "listed_dv_sma_ms": e["dv_sma_ms"], "listed_dv_ms": e.get("dv_ms"),
            "dominant": e.get("dominant"), "di_deg": e.get("di_deg")}


def _drift(c: dict) -> float:
    return maneuver.geo_drift(c["n"], c["e"], c["i"])


def drift(snap: dict, sats: dict | None, now: datetime | None = None) -> dict | None:
    cand = []
    for e in (snap.get("maneuvers") or {}).get("events") or []:
        el = e.get("elements") or {}
        if e.get("regime") == "GEO" and el.get("n") and el.get("epoch") and "e" in el and "i" in el and abs(_drift(el)) >= DRIFT_MIN:
            cand.append({"norad": e.get("norad"), "name": e.get("gcat_name") or e.get("name"), "epoch": el["epoch"],
                         "n": el["n"], "e": el["e"], "i": el["i"], "from": "a listed orbit change"})
    if not cand:
        now = now or _dt(snap.get("generated_at")) or datetime.now(timezone.utc)
        for r in _rows(sats):
            t = _dt(r.get("epoch"))
            n, ecc = r.get("n"), r.get("e")
            if (t and n and ecc is not None and 0.9 < n < 1.1 and ecc < 0.05 and now - t <= timedelta(days=FRESH_DAYS)
                    and r.get("i") is not None and abs(_drift(r)) >= DRIFT_MIN and abs(a_km(n) - GEO_A) <= NEAR_KM):
                cand.append({"norad": r["norad"], "name": r["name"], "epoch": _iso(t), "n": n, "e": ecc, "i": r["i"],
                             "from": "the satellite map's element sets"})
        cand.sort(key=lambda c: -abs(_drift(c)))
    if not cand:
        return None
    c = cand[0]
    a = a_km(c["n"])
    d, turn = _drift(c), maneuver.geo_turn(c["n"], c["e"], c["i"])
    return dict(c, epoch=_iso(_dt(c["epoch"])), sidereal=maneuver.SIDEREAL_REV_DAY, drift_deg_day=round(d, 3),
                from_n_deg_day=round(d - turn, 4), turn_deg_day=round(turn, 4),
                a_km=round(a, 1), geo_a_km=round(GEO_A, 1), dh_km=round(a - GEO_A, 1),
                direction="east" if d > 0 else "west", days_per_rev=round(360 / abs(d), 1))


def build(snap: dict, sats: dict | None) -> dict:
    return {"schema": "orbit-examples/1", "generated_at": snap.get("generated_at"),
            "sats_read_at": (sats or {}).get("read_at"), "node_time": node_time(sats),
            "manoeuvre": manoeuvre(snap), "drift": drift(snap, sats)}

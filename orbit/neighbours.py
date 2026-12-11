"""Neighbours of a new object (ideas#1015) and the orbit geometry Orbit's sun-synchronous figures use (ideas#1016).

For a newly catalogued payload: the active satellites that share its orbital plane (inclination and node) and its
height, grouped by owner and by name family, with the phase angle to each along the orbit and the count of satellites
in the plane. Rules and tolerances: doctrine/method.md, "Neighbours of a new object". Wording is an observation
("shares a plane with"), never a purpose.

Both sides come from files Orbit already holds: the new payloads' sets from the `paths` lane (CelesTrak's
last-30-days group) and the active set from the `sats` lane (CelesTrak's "active" group, once a UTC day). No request
is made here. Both are the 18th Space Defense Squadron's GP data, credited as the lanes credit them.

Rates are SGP4's own secular rates (the "un-Kozai" step of its initialisation, WGS-72 constants as GP sets use), so a
set is carried to another epoch the way SGP4 would carry it without drag. Standard library only.
"""
from __future__ import annotations

import math
import re
from datetime import datetime, timezone

# WGS-72, as SGP4 and the GP element sets use.
RE_KM = 6378.135
MU = 398600.8
J2 = 0.001082616
J4 = -0.00000165597
XKE = 60.0 / math.sqrt(RE_KM ** 3 / MU)  # per minute, Earth radii
SUN_RATE = 0.98564736  # mean Sun's right ascension, degrees a day
TWO_PI = 2.0 * math.pi
J2000 = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)

# Tolerances (doctrine/method.md, "Neighbours of a new object"; measured on the active set of 10 Dec 2026).
TOL_I = 0.1           # degrees of inclination
TOL_NODE = 2.0        # degrees of node (right ascension of the ascending node) at the new object's epoch
TOL_LT = 8.0          # minutes of node local time, sun-synchronous orbits
TOL_H = 25.0          # km of mean height
MAX_LIST = 40         # neighbours listed by name; the counts cover all
SSO_MAX_DRIFT = 0.12  # degrees a day: node rate within this of the mean Sun's makes an orbit sun-synchronous here


def parse_epoch(s: str) -> datetime:
    s = str(s).replace("Z", "")
    if "." in s:
        head, frac = s.split(".", 1)
        s = head + "." + (frac + "000000")[:6]
    return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)


def secular(n_rev_day: float, e: float, i_deg: float) -> dict:
    """SGP4's initialisation for one set: Brouwer mean motion, semi-major axis, and the secular rates of mean anomaly,
    argument of perigee and node (degrees a day). Drag left out: these carry a set a day or two, not a month."""
    no = n_rev_day * TWO_PI / 1440.0  # rad/min, Kozai
    cosio = math.cos(math.radians(i_deg))
    cosio2 = cosio * cosio
    cosio4 = cosio2 * cosio2
    eccsq = e * e
    omeosq = 1.0 - eccsq
    rteosq = math.sqrt(omeosq)
    x3thm1 = 3.0 * cosio2 - 1.0
    ak = (XKE / no) ** (2.0 / 3.0)
    d1 = 0.75 * J2 * x3thm1 / (rteosq * omeosq)
    delta = d1 / (ak * ak)
    adel = ak * (1.0 - delta * delta - delta * (1.0 / 3.0 + 134.0 * delta * delta / 81.0))
    delta = d1 / (adel * adel)
    no = no / (1.0 + delta)  # Brouwer
    ao = (XKE / no) ** (2.0 / 3.0)
    po = ao * omeosq
    pinvsq = 1.0 / (po * po)
    temp1 = 1.5 * J2 * pinvsq * no
    temp2 = 0.5 * temp1 * J2 * pinvsq
    temp3 = -0.46875 * J4 * pinvsq * pinvsq * no
    con41 = x3thm1
    con42 = 1.0 - 5.0 * cosio2
    mdot = no + 0.5 * temp1 * rteosq * con41 + 0.0625 * temp2 * rteosq * (13.0 - 78.0 * cosio2 + 137.0 * cosio4)
    argpdot = (-0.5 * temp1 * con42 + 0.0625 * temp2 * (7.0 - 114.0 * cosio2 + 395.0 * cosio4)
               + temp3 * (3.0 - 36.0 * cosio2 + 49.0 * cosio4))
    nodedot = -temp1 * cosio + (0.5 * temp2 * (4.0 - 19.0 * cosio2) + 2.0 * temp3 * (3.0 - 7.0 * cosio2)) * cosio
    per_day = 1440.0 * 180.0 / math.pi
    return {"a_km": ao * RE_KM, "h_km": ao * RE_KM - RE_KM, "mdot": mdot * per_day, "argpdot": argpdot * per_day,
            "nodedot": nodedot * per_day}


def wrap180(x: float) -> float:
    return (x + 180.0) % 360.0 - 180.0


def mean_sun_ra(t: datetime) -> float:
    """The mean Sun's right ascension, degrees (its mean longitude: Astronomical Almanac low-precision formula)."""
    d = (t - J2000).total_seconds() / 86400.0
    return (280.460 + SUN_RATE * d) % 360.0


def node_local_time(raan: float, t: datetime) -> dict:
    """Local mean solar time of the ascending and descending nodes, hours: LTDN = (RAAN - mean Sun RA) / 15."""
    ltdn = ((raan - mean_sun_ra(t)) / 15.0) % 24.0
    return {"ltan": round((ltdn + 12.0) % 24.0, 4), "ltdn": round(ltdn, 4)}


def drift_min_per_year(nodedot: float) -> float:
    """How fast the node's local time moves: the node's rate less the mean Sun's, as minutes of local time a year."""
    return (nodedot - SUN_RATE) * 4.0 * 365.25


def is_sun_sync(el: dict, sec: dict | None = None) -> bool:
    """Low orbit (period under 128 min), near-circular, and a node that keeps pace with the mean Sun."""
    if el["n"] <= 11.25 or el["e"] >= 0.05:
        return False
    sec = sec or secular(el["n"], el["e"], el["i"])
    return abs(sec["nodedot"] - SUN_RATE) <= SSO_MAX_DRIFT


def at_epoch(el: dict, t: datetime) -> dict:
    """One set carried to time t with SGP4's secular rates: node, argument of latitude (perigee + mean anomaly; the
    orbits compared are near-circular), height."""
    sec = secular(el["n"], el["e"], el["i"])
    dt = (t - parse_epoch(el["epoch"])).total_seconds() / 86400.0
    return {"node": (el["raan"] + sec["nodedot"] * dt) % 360.0,
            "u": (el["argp"] + el["ma"] + (sec["mdot"] + sec["argpdot"]) * dt) % 360.0,
            "h_km": sec["h_km"], "nodedot": sec["nodedot"], "dt_days": dt,
            "sso": is_sun_sync(el, sec)}


_PAREN = re.compile(r"\s*[\(\[].*?[\)\]]")
_OBJECT = re.compile(r"\s+OBJECT\s+[A-Z]{1,3}$")


def family(name: str) -> str:
    """A name family from a catalog name: brackets and "OBJECT A" dropped, then the last numbered token
    ("YAOGAN-36 01A" -> "YAOGAN-36", "STARLINK-1234" -> "STARLINK", "JILIN-1 GAOFEN 03D19" -> "JILIN-1 GAOFEN").
    Names say what an object was called, not what it is; an unnamed object ("2026-257A") has no family."""
    s = _OBJECT.sub("", _PAREN.sub("", str(name or "")).strip()).strip().upper()
    if not s or re.fullmatch(r"\d{4}-\d{3}[A-Z]{0,3}", s):
        return ""
    parts = s.split()
    if len(parts) > 1 and re.fullmatch(r"\d+-\d+[A-Z]?", parts[-1]):  # ZIYUAN 3-02 -> ZIYUAN 3
        return " ".join(parts[:-1] + [parts[-1].split("-")[0]])
    if len(parts) > 1 and re.fullmatch(r"[A-Z]+-\d+", parts[-1]):  # HULIANWANG DIGUI-241
        return " ".join(parts[:-1] + [parts[-1].split("-")[0]])
    if len(parts) > 1 and re.search(r"\d", parts[-1]):
        return " ".join(parts[:-1])
    m = re.fullmatch(r"(.+?)[-\s]?(\d+[A-Z]?)", s)
    if m and m.group(1).endswith("-"):
        return m.group(1).rstrip("-")
    m = re.fullmatch(r"(.+?)-(\d+)", s)
    if m:
        return m.group(1)
    m = re.fullmatch(r"(.+?-\d+)[A-Z]", s)  # SENTINEL-2A -> SENTINEL-2
    return m.group(1) if m else s


def row_elements(row: list, fields: list[str]) -> dict:
    d = dict(zip(fields, row))
    return {"norad": str(d["norad"]), "name": d["name"], "cospar": d.get("cospar"), "cc": d.get("cc"),
            "epoch": d["epoch"], "n": d["n"], "e": d["e"], "i": d["i"], "raan": d["raan"], "argp": d["argp"],
            "ma": d["ma"], "ndot": d.get("ndot") or 0.0}


def active_index(sats_doc: dict) -> list[dict]:
    """The active set (orbit/satmap.py's file) as element dicts, low orbits only (the neighbour rule's scope)."""
    fields = sats_doc.get("fields") or []
    out = []
    for r in sats_doc.get("rows") or []:
        el = row_elements(r, fields)
        if el["n"] > 11.25 and el["e"] < 0.05:
            out.append(el)
    return out


def neighbours(new: dict, active: list[dict], exclude_launch: str | None = None,
               tol_i: float = TOL_I, tol_node: float = TOL_NODE, tol_lt: float = TOL_LT, tol_h: float = TOL_H) -> dict | None:
    """The neighbours of one new object. `new` is an element dict (epoch, n, e, i, raan, argp, ma). Objects of the
    same launch (COSPAR prefix `exclude_launch`) are left out: they share the plane by construction.

    In the plane: inclination within tol_i and node within tol_node degrees at the new object's epoch (for a
    sun-synchronous new object, node local time within tol_lt minutes, which is the same test held still against the
    Sun). Neighbours: in the plane and mean height within tol_h km. Returns None for an orbit outside the rule's scope
    (not low, or eccentric)."""
    if new["n"] <= 11.25 or new["e"] >= 0.05:
        return None
    t0 = parse_epoch(new["epoch"])
    me = at_epoch(new, t0)
    my_lt = node_local_time(me["node"], t0)
    plane, near = [], []
    for o in active:
        if o["norad"] == str(new.get("norad")):
            continue
        if exclude_launch and str(o.get("cospar") or "").startswith(exclude_launch):
            continue
        di = o["i"] - new["i"]
        if abs(di) > tol_i:
            continue
        p = at_epoch(o, t0)
        dnode = wrap180(p["node"] - me["node"])
        if me["sso"]:
            if abs(dnode) * 4.0 > tol_lt:
                continue
        elif abs(dnode) > tol_node:
            continue
        dh = p["h_km"] - me["h_km"]
        fam = family(o["name"]) or ("unnamed, launch " + str(o.get("cospar") or "")[:8]).strip()
        rec = {"norad": o["norad"], "name": o["name"], "cc": o.get("cc"), "family": fam,
               "di": round(di, 3), "dnode": round(dnode, 3), "dh_km": round(dh, 1),
               "phase": round(wrap180(p["u"] - me["u"]), 1), "epoch_gap_days": round(abs(p["dt_days"]), 2)}
        plane.append(rec)
        if abs(dh) <= tol_h:
            near.append(rec)
    near.sort(key=lambda r: (abs(r["phase"]), r["norad"]))
    groups: dict[tuple, dict] = {}
    for r in near:
        g = groups.setdefault((r["cc"] or "", r["family"]), {"cc": r["cc"], "family": r["family"], "count": 0,
                                                              "nearest_phase": r["phase"]})
        g["count"] += 1
        if abs(r["phase"]) < abs(g["nearest_phase"]):
            g["nearest_phase"] = r["phase"]
    owners: dict[str, int] = {}
    for r in plane:
        owners[r["cc"] or "unknown"] = owners.get(r["cc"] or "unknown", 0) + 1
    return {"epoch": new["epoch"], "h_km": round(me["h_km"], 1), "i": round(new["i"], 3), "sso": me["sso"],
            "ltan": my_lt["ltan"] if me["sso"] else None, "ltdn": my_lt["ltdn"] if me["sso"] else None,
            "tolerances": {"i_deg": tol_i, "node_deg": None if me["sso"] else tol_node,
                           "node_local_time_min": tol_lt if me["sso"] else None, "h_km": tol_h},
            "in_plane": len(plane), "in_plane_by_owner": dict(sorted(owners.items(), key=lambda kv: (-kv[1], kv[0]))),
            "neighbours": len(near),
            "groups": sorted(groups.values(), key=lambda g: (-g["count"], abs(g["nearest_phase"]))),
            "list": near[:MAX_LIST]}


SCHEMA = "orbit-neighbours/1"
CREDIT = ("Element sets: CelesTrak (celestrak.org), GP groups 'last-30-days' and 'active', from the 18th Space Defense "
          "Squadron's GP data; the neighbour lists are Orbit's own arithmetic on those sets")


def public(payload_sets: dict | None, sats_doc: dict | None) -> dict:
    """/data/neighbours.json: the neighbours of every payload the `paths` lane holds a set for (launches of the last
    30 days), against the day's active set, each object's own launch left out. Without either file it says so."""
    base = {"schema": SCHEMA, "credit": CREDIT,
            "tolerances": {"i_deg": TOL_I, "node_deg": TOL_NODE, "node_local_time_min": TOL_LT, "h_km": TOL_H},
            "active_read_at": (sats_doc or {}).get("read_at"), "sets_read_at": (payload_sets or {}).get("read_at"),
            "objects": {}}
    if not payload_sets or not sats_doc:
        return {**base, "note": "no active set or no new payloads' sets this run"}
    active = active_index(sats_doc)
    for tag, objs in sorted((payload_sets.get("by_launch") or {}).items()):
        for o in objs:
            r = neighbours({**o["elements"], "norad": o["norad"]}, active, exclude_launch=tag)
            if r is not None:
                base["objects"][str(o["norad"])] = {"name": o["name"], "launch": tag, **r}
    return base

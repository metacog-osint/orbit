"""The GEO belt by region (orbit-2.111): which satellites are over each region's part of the belt now, and which came in, left or moved
within it in the last 1, 7 and 30 days. Written to /data/geo/regions.json by tools/geo_page.py; read by the GEO page.

Regions and longitudes are the brief files' (orbit/brief.py, REGIONS). A longitude is the point on the equator below the satellite, and
says nothing of what the satellite covers or serves. Moves come only from the belt-wide list (orbit/beltmoves.py): a satellite that is
not on it is never called an arrival or a departure. Every position is one element set's, with its time; nothing is carried forward.
Rules: doctrine/method.md, "The belt by region". Standard library only."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta

from orbit import beltmoves as B, brief, feed, gcat, maneuver as M, stcat

SCHEMA = "orbit-geo-regions/1"
CHANGES = ("came_in", "left", "moved_within", "passed_through")
READING = {
    "over": "The longitude in the satellite's newest element set is inside the region's longitudes. A longitude is the point on the equator "
            "below the satellite. It does not say what the satellite covers, serves or is for. For a tilted orbit it is the middle of a daily "
            "figure of eight, whose width and height grow with the tilt.",
    "counted": "Payloads that are on CelesTrak's list of active satellites near the belt, have a listed role on the GEO page, or are on the "
               "list of satellites that moved. Other payloads near the belt are counted apart, in not_active.",
    "holding": f"Drifting by less than {B.KEPT} degree a day.",
    "drifting": f"Drifting by {B.KEPT} degree a day or more, so it is over the region only for a time.",
    "last_seen": f"Drifting, with no public element set for more than {M.STALE_DAYS} days. Its position now is unknown, so it is not counted.",
    "came_in": "Over the region in its newest element set, and not over it at the start of the period.",
    "left": "Over the region at the start of the period, and not in its newest element set.",
    "moved_within": f"Over the region at both ends, and it moved {B.MOVED_DEG:g} degree or more along the belt or changed its height in the period.",
    "passed_through": "Over the region in an element set of the period, and at neither end.",
    "between": "The two element sets in a row between which it crossed. For passed_through, its first and last sets over the region.",
    "may_be_earlier": "It crossed between a set from before the period and a set inside it, so it may have crossed before the period.",
    "late": "The satellite crossed before the period, and the element sets that confirmed its move came inside the period.",
    "moved_deg": "Degrees along the belt from the first position to the last, east positive. Null when a gap between element sets is too long to "
                 "say how far it went.",
}
LIMITS = [
    "The regions' longitudes overlap, so their counts cannot be added.",
    "A satellite is named as coming in, leaving or moving only when it is on Orbit's list of satellites that moved, which misses a change of "
    "height under 8 km. The numbers over a region can therefore change with no move listed.",
    f"A satellite that has gone less than {B.MOVED_DEG:g} degree along the belt is not said to have crossed into a region or out of it.",
    "A satellite that crossed a region between two element sets, with no set inside it, is not listed as passing through.",
    "A new satellite is on the list of moves only after six element sets.",
    "Active is CelesTrak's word for the satellites on its list. It is not an operator's statement of service.",
    "Objects that the catalog does not call payloads are left out.",
]
CREDITS = [M.ATTRIBUTION, "Active satellites: CelesTrak (celestrak.org)", "Owner countries: " + brief.GCAT_CREDIT]


def _wrap(x: float) -> float:
    return (x + 540.0) % 360.0 - 180.0


def travel(sets: list) -> list[float]:
    """The longitudes of the sets, unrolled: a satellite that goes round the belt keeps counting. Between two sets the drift says how
    many whole turns were made."""
    out = [B.lon(sets[0])] if sets else []
    for a, b in zip(sets, sets[1:]):
        step = _wrap(B.lon(b) - B.lon(a))
        guess = (B.drift(a) + B.drift(b)) / 2 * B._days(a[0], b[0])
        out.append(out[-1] + step + 360.0 * round((guess - step) / 360.0))
    return out


def _sure(sets: list) -> bool:
    """False when a satellite could have gone half way round the belt between two of these sets, so the way it went is a guess."""
    return all(max(abs(B.drift(a)), abs(B.drift(b))) * B._days(a[0], b[0]) < 180 for a, b in zip(sets, sets[1:]))


def periods(now: datetime) -> dict:
    """The brief files' periods, ending at `now`."""
    start = lambda d: now - timedelta(days=1) if d == 1 else brief.dt(gcat.first_day(now.date(), d).isoformat())
    return {k: {"days": d, "from": M._iso(start(d)), "to": M._iso(now)} for k, d in brief.PERIODS.items()}


def crossings(e: dict, sets: list, since: str) -> dict:
    """{region: (change, row)} of one satellite on the list of moves, for the period that starts at `since`. `sets` are its element
    sets, oldest first."""
    first = [k for k in range(len(sets)) if sets[k][0] <= since]
    a = first[-1] if first else 0
    listed = ""                                      # when the move could first be listed: the set that confirmed its first step
    if e["steps"]:
        at = [s[0] for s in sets]
        k = at.index(e["steps"][0]["to"])
        listed = at[k + B.CONFIRM_SETS]
        if listed >= since:
            a = min(a, k - 1)
    u, over = travel(sets), [brief.over(B.lon(s)) for s in sets]
    gone = u[-1] - u[a]
    far = max(u[min(a, _start(e, sets)):]) - min(u[min(a, _start(e, sets)):]) >= B.MOVED_DEG
    still = all(abs(B.drift(sets[k])) < B.KEPT for k in (a, -1)) and abs(gone) < B.MOVED_DEG
    changed = any(x and x >= since for x in (e["changed_at"], e["confirmed_at"]))
    out = {}
    for key in brief.REGIONS:
        was, now, seen = key in over[a], key in over[-1], [k for k in range(a, len(sets)) if key in over[k]]
        cross = None
        if was != now and far and not still:
            what = "came_in" if now else "left"
            k = next(j for j in range(len(sets) - 1, a, -1) if (key in over[j - 1]) != now and (key in over[j]) == now)
            cross = [sets[k - 1][0], sets[k][0]]
        elif now and (abs(gone) >= B.MOVED_DEG or changed):
            what = "moved_within"
        elif seen and not was and not now and far:
            what = "passed_through"
            cross = [sets[seen[0]][0], sets[seen[-1]][0]]
        else:
            continue
        out[key] = (what, {"from": {"t": sets[a][0], "lon": round(B.lon(sets[a]), 2)}, "to": {"t": sets[-1][0], "lon": round(B.lon(sets[-1]), 2)},
                           "moved_deg": round(gone, 2) if _sure(sets[a:]) else None, "between": cross,
                           "may_be_earlier": bool(cross and cross[0] < since <= cross[1]), "late": bool(cross and cross[1] < since)})
    return out


def _start(e: dict, sets: list) -> int:
    """Index of the first set of the entry's track: the 30 days, or the move's first step when that is older."""
    t = e["track"][0][0] if e["track"] else sets[-1][0]
    return next(k for k, s in enumerate(sets) if s[0] >= t)


def _groups(rows: list[dict], key: str, **more) -> list[dict]:
    """Counts by one field, most first, with the satellites behind each."""
    n = Counter(r[key] for r in rows if r[key])
    return [{key: k, **{m: next(r[f] for r in rows if r[key] == k) for m, f in more.items()}, "count": c,
             "satellites": [r["norad"] for r in rows if r[key] == k]} for k, c in sorted(n.items(), key=lambda x: (-x[1], x[0]))]


def says(what: str, row: dict, where: str) -> str:
    """What the satellite did over the region, to follow its name."""
    a, b = (brief.day(x) for x in row["between"] or (row["from"]["t"], row["to"]["t"]))
    when, deg = f"on {a}" if a == b else f"between {a} and {b}", row["moved_deg"]
    early = " The earlier element set is from before the period, so this may have happened before it." if row["may_be_earlier"] else ""
    if what == "moved_within" and deg is not None and abs(deg) >= B.MOVED_DEG:
        return f"moved {abs(deg):.1f}° {B._way(deg)} {when} and stayed above longitudes {where}."
    return {"came_in": f"came in over longitudes {where} {when}.", "left": f"left longitudes {where} {when}.",
            "passed_through": f"was over longitudes {where} {when} and has left them.",
            "moved_within": f"moved or changed its height above longitudes {where} {when}."}[what] + early


def owner_name(code: str, owners: dict[str, str]) -> str:
    """A country's name, or an organization's from CelesTrak's owner list by the Space-Track code that stands for it."""
    if code in brief._countries():
        return brief._countries()[code].removeprefix("the ")
    same = [k for k, states in stcat.COUNTRY_TO_STATE.items() if code in states]
    return next((owners[k].replace("theE", "the E") for k in [code, *same] if k in owners), "Owner not given" if code == "?" else code)


def arc(longitude: list) -> str:
    return " to ".join(f"{abs(x):g}°{'W' if x < 0 else 'E'}" for x in map(_wrap, longitude))


def build(objs: list[dict], elsets: dict[int, list[dict]], moves: dict, roles: dict[str, str], countries: dict[int, str], owners: dict[str, str],
          now: datetime, fetched: str | None = None, active_from: str | None = None) -> dict:
    """The whole file. `objs` are the day file's payloads near the belt (`active` is CelesTrak's list), `elsets` the stored sets, `moves`
    the belt-wide list, `countries` {norad: country} and `owners` {owner code: name}."""
    if "error" in moves:
        return {"error": f"the list of moves was not built ({moves['error']})"}
    if not any(o["active"] for o in objs):
        return {"error": "the GEO pull has no list of active satellites"}
    listed, end = {e["norad"]: e for e in moves["satellites"]}, M._iso(now)
    sats, others = {}, {k: Counter() for k in brief.REGIONS}
    for o in objs:
        s = [o["epoch"][:19] + "Z", *(float(o[k]) for k in ("n", "e", "i", "raan", "argp", "M"))]
        keys, drift, role = brief.over(B.lon(s)), B.drift(s), roles.get(str(o["norad"]))
        state = "drifting" if abs(drift) >= B.KEPT else "holding"
        if not (o["active"] or role or o["norad"] in listed):
            for k in keys:
                others[k][state] += 1
            continue
        old = B._days(s[0], end) > M.STALE_DAYS
        cc = countries.get(o["norad"]) or feed.owner_country(o["owner"]) or o["owner"] or "?"
        name = owner_name(cc, owners)
        sats[o["norad"]] = {"norad": o["norad"], "name": o["name"], "country": cc, "country_name": name, "owner": o["owner"],
                            "role": role, "active": bool(o["active"]), "state": "last_seen" if old and state == "drifting" else state,
                            "lon": round(B.lon(s), 2), "drift_deg_day": round(drift, 3), "inclination_deg": round(s[3], 2), "set_at": s[0],
                            "stale": old, "regions": keys}
    span = periods(now)
    change = {k: {p: {c: [] for c in CHANGES} for p in span} for k in brief.REGIONS}
    for n, e in listed.items():
        sets = B.as_sets(elsets.get(n, []), now)
        if n not in sats or not sets:
            continue
        x = sats[n]
        for p, when in span.items():
            for key, (what, row) in crossings(e, sets, when["from"]).items():
                change[key][p][what].append({**{f: x[f] for f in ("norad", "name", "country", "country_name", "owner", "role")}, "group": e["group"], **row,
                                             "stale": x["state"] == "last_seen", "text": f"{e['name']} ({x['country_name']}) {says(what, row, arc(brief.REGIONS[key]['longitude']))} "
                                                                              f"{B.plain(e['text'])}", "link": feed.object_url(n)})
    regions = {}
    for key, r in brief.REGIONS.items():
        here = sorted((x for x in sats.values() if key in x["regions"]), key=lambda x: _wrap(x["lon"] - r["longitude"][0]) % 360)
        in_sight = [x for x in here if x["state"] != "last_seen"]
        times, n = sorted(x["set_at"] for x in in_sight), Counter(x["state"] for x in in_sight)
        by = _groups(in_sight, "country", name="country_name")
        most = brief._and([f"{c['count']} of {brief.country(c['country']) if c['country'] in brief._countries() else c['name']}" for c in by[:brief.SHOW]])
        text = (f"On {brief.day(end)}, {len(in_sight)} active or listed satellites were above longitudes {arc(r['longitude'])}: {n['holding']} holding "
                f"their place and {n['drifting']} drifting. The largest numbers are {most}." if in_sight
                else f"On {brief.day(end)}, no active or listed satellite was above longitudes {arc(r['longitude'])}.")
        regions[key] = {"name": r["name"], "longitude": r["longitude"], "text": text,
                        "now": {"count": len(in_sight), "holding": n["holding"], "drifting": n["drifting"], "oldest_set": times[0] if times else None,
                                "newest_set": times[-1] if times else None, "by_country": by, "by_role": _groups(in_sight, "role"),
                                "last_seen": [x["norad"] for x in here if x["state"] == "last_seen"],
                                "not_active": {s: others[key][s] for s in ("holding", "drifting")}},
                        "change": change[key]}
    return {"schema": SCHEMA, "at_utc": end, "method_version": brief.METHOD, "elements_fetched_utc": fetched, "active_from": active_from,
            "periods": span, "reading": READING, "limits": LIMITS, "regions": regions,
            "satellites": {str(k): sats[k] for k in sorted(sats)}, "credits": CREDITS}

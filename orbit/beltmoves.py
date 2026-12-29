"""Satellites that moved along or off the geostationary belt in the last 30 days (orbit-2.108): one entry per satellite, for every
payload near the belt, from Orbit's stored element sets. Read by the Orbit changes page, the GEO page's belt board (orbit-2.109), the feed
and the brief files.

The rule (doctrine/method.md, "Moves across the whole belt"; test: docs/validation/belt-moves.md). Height is the average height
above the geostationary radius. A satellite is listed when all hold:
  step    between two sets in a row, the later one in the last WINDOW_DAYS, the height changes by STEP_KM (8) or more plus DRIFT_KM
          (0.14, the most natural drift can do) for each day between them, and the CONFIRM_SETS (2) sets after it each show at least half
          of that change in the same direction. A step at either of the two newest sets waits.
  lasts   the median height of the 3 newest sets differs from the median of the 5 sets before the first step by STEP_KM or more; or
          the satellite held its longitude before the first step and is now MOVED_DEG (1) or more away; or the two sets before the
          first step were drifting and the 3 newest are not.
  away    a satellite that is holding again within MOVED_DEG of where it held before the drift that ran up to the first step, 30 days or
          less before it, is not listed (`came_back`): it made a short trip, or several sets in a row were off the orbit.
A satellite with a listed role that is drifting or has just stopped is shown too, with no step, because the GEO page's tracker
follows it (`role_only`). Groups come from where the orbit was and is, never from why. Standard library only.
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta
from statistics import median

from orbit import maneuver as M

SCHEMA = "orbit-belt-moves/1"
WINDOW_DAYS = 30
STEP_KM = 8.0
DRIFT_KM = 0.14          # km of height a day: 0.0017 deg/day^2, the largest natural drift acceleration at GEO
KEPT = 0.1               # deg a day: the belt board's line between holding and drifting
MOVED_DEG = 1.0
MIN_SETS = 6
CONFIRM_SETS = 2         # sets after a step that must support it: one until orbit-2.109
CHAIN_DAYS = 30          # steps this close together are one move, so its start and id stay put as the window moves on
NEW_DAYS = 7
ZONE_KM = 200.0          # the protected zone's half-height (IADC): 200 km above and below the belt
MS_PER_KM = 0.03646      # m/s along the track for 1 km of average height at the belt: v / 2a
TRACK_MAX = 120
TILT_DEG = 0.5           # a change of inclination this large between two sets is noted; nature makes under 0.003 deg a day
GROUPS = {
    "leaving": ("Leaving the belt", "The whole orbit is clear of the protected zone, or the operator has announced the satellite's "
                                    "retirement and its orbit is being raised."),
    "moving": ("Moving along the belt", "The satellite is drifting to a new longitude, or has been drifting for the whole period."),
    "arrived": ("Arrived or stopped", "The satellite was drifting earlier in the period and is now holding a longitude."),
    "height": ("Changed height", "The satellite moved to a different height. It was already outside the protected zone, or it kept its "
                                 "longitude."),
    "unseen": ("No recent reading", "These satellites were moving when last seen. No public element set has been issued for more than "
                                    "three days, so their positions now are unknown."),
}
LIMITS = [
    "A change under about 0.3 m/s along the track is not listed, nor is a change of the orbit's tilt or shape alone.",
    "A step is not listed until the two element sets after it support it.",
    "A satellite that is back within 1 degree of the longitude it left, after a trip of up to about 30 days, is not listed.",
    "A listed change can be withdrawn when later sets do not support it. In a test on August to mid-December 2026, 8 of 83 additions to "
    "this list were gone from it 14 days later.",
    "About two rocket bodies or pieces of debris in a thousand pass this rule in a 30-day period, though they cannot manoeuvre. So a listed "
    "change can be an error in the element sets.",
    "Raising the orbit is the first step of retirement and also of a move to the west, so the first days can look the same.",
]


def height(s: list) -> float:
    return M._a(s[1]) - M._a(M.SIDEREAL_REV_DAY)


def drift(s: list) -> float:
    return M.geo_drift(s[1], s[2], s[3])


def lon(s: list) -> float:
    return M._wrap180(s[4] + s[5] + s[6] - M._gmst_deg(M._dt(s[0])))


def _apart(a: float, b: float) -> float:
    return abs((a - b + 540.0) % 360.0 - 180.0)


def _days(a: str, b: str) -> float:
    return (M._dt(b) - M._dt(a)).total_seconds() / 86400.0


def as_sets(rows: list[dict], now: datetime) -> list[list]:
    """The monthly files' rows of one object as [epoch, n, e, i, node, perigee, anomaly], oldest first, none after `now`."""
    by = {r["epoch"][:19] + "Z": [float(r[k]) for k in ("n", "e", "i", "raan", "argp", "M")] for r in rows}
    end = M._iso(now)
    return [[t, *by[t]] for t in sorted(by) if t <= end]


def all_steps(sets: list) -> list[int]:
    """Index of the later set of every step that the CONFIRM_SETS sets after it support."""
    h, out = [height(s) for s in sets], []
    for k in range(1, len(sets) - CONFIRM_SETS):
        d = h[k] - h[k - 1]
        if abs(d) >= STEP_KM + DRIFT_KM * _days(sets[k - 1][0], sets[k][0]) and all(
                (x - h[k - 1]) * math.copysign(1, d) >= abs(d) / 2 for x in h[k + 1:k + 1 + CONFIRM_SETS]):
            out.append(k)
    return out


def came_back(sets: list, f: int) -> bool:
    """True when the satellite is holding again where it held before the drift that ran up to the step at `f`: a short trip, or
    several sets in a row off the orbit (orbit-2.109)."""
    if abs(drift(sets[f - 1])) < KEPT or any(abs(drift(s)) >= KEPT for s in sets[-3:]):
        return False
    j = f - 1
    while j >= 0 and abs(drift(sets[j])) >= KEPT:
        j -= 1
    return j >= 0 and _days(sets[j][0], sets[f][0]) <= CHAIN_DAYS and _apart(lon(sets[j]), lon(sets[-1])) < MOVED_DEG


def listed_steps(sets: list, now: datetime, window_days: int = WINDOW_DAYS) -> list[int]:
    """The steps inside the window when the change lasts, else none: the tested rule."""
    if len(sets) < MIN_SETS:
        return []
    cut = M._iso(now - timedelta(days=window_days))
    st = [k for k in all_steps(sets) if sets[k][0] >= cut]
    if not st:
        return []
    f = st[0]
    if came_back(sets, f):
        return []
    before, after = median(height(s) for s in sets[max(0, f - 5):f]), median(height(s) for s in sets[-3:])
    left = abs(drift(sets[f - 1])) < KEPT and _apart(lon(sets[-1]), lon(sets[f - 1])) >= MOVED_DEG
    stopped = f >= 2 and all(abs(drift(s)) >= KEPT for s in sets[f - 2:f]) and all(abs(drift(s)) < KEPT for s in sets[-3:])
    return st if abs(after - before) >= STEP_KM or left or stopped else []


def chain(sets: list, st: list[int]) -> list[int]:
    """The window's steps with the earlier ones of the same move: each at most CHAIN_DAYS from the next."""
    if not st:
        return []
    out = [st[0]]
    for k in reversed([k for k in all_steps(sets) if k < st[0]]):
        if _days(sets[k][0], sets[out[0]][0]) > CHAIN_DAYS:
            break
        out.insert(0, k)
    return out + st[1:]


def _low(s: list) -> float:
    return M._a(s[1]) * (1 - s[2]) - M._a(M.SIDEREAL_REV_DAY)


def _high(s: list) -> float:
    return M._a(s[1]) * (1 + s[2]) - M._a(M.SIDEREAL_REV_DAY)


def _side(s: list) -> int:
    """1 when the whole orbit is above the protected zone, -1 when it is below, 0 when any of it is inside."""
    return 1 if _low(s) >= ZONE_KM else -1 if _high(s) <= -ZONE_KM else 0


def lon_text(x: float) -> str:
    return f"{abs(x):.1f}°{'W' if x < 0 else 'E'}"


def _way(d: float) -> str:
    return "west" if d < 0 else "east"


def _held_from(sets: list) -> int | None:
    """Index of the first set of the hold the newest set is in, or None when it is drifting."""
    k = len(sets)
    while k and abs(drift(sets[k - 1])) < KEPT:
        k -= 1
    return k if k < len(sets) else None


def group(sets: list, ch: list[int], now: datetime, role: str | None, retired: bool) -> str:
    last, first = sets[-1], sets[ch[0] - 1] if ch else None
    if _days(last[0], M._iso(now)) > M.STALE_DAYS and abs(drift(last)) >= KEPT:
        return "unseen"
    if abs(drift(last)) < KEPT:
        return "height" if ch and _held_from(sets) < ch[-1] else "arrived"     # it held its longitude through the change
    if first is not None:
        raised = height(last) - height(first) >= STEP_KM
        if raised and (retired or (_side(last) == 1 and _side(first) != 1 and not role)):
            return "leaving"
        if _side(first) and _side(first) == _side(last):
            return "height"
    return "moving"


def sentence(sets: list, ch: list[int], g: str, now: datetime) -> str:
    """What the element sets show, in one to three sentences. A time is [[ISO]] and a span is [[ISO|ISO]], so each reader can write
    it in its own time zone (`plain` writes UTC days)."""
    last, d = sets[-1], drift(sets[-1])
    cut = M._iso(now - timedelta(days=WINDOW_DAYS))
    seen = f"It was drifting {_way(d)} when last seen on [[{last[0]}]]."
    if g == "unseen" and not ch:
        return seen
    if g == "arrived":
        k = _held_from(sets)
        n = len(sets) - k
        moved = sets[ch[0] - 1] if ch else None
        start = (f"It left {lon_text(lon(moved))} after [[{moved[0]}]] and" if moved and abs(drift(moved)) < KEPT and ch[0] <= k
                 else f"It had been drifting {_way(drift(sets[k - 1]))} and" if k else "It")
        rest = {1: "The stop rests on one reading so far.", 2: "The stop rests on two readings so far."}.get(n, "It has held that place since.")
        return f"{start} was holding near {lon_text(lon(last))} by [[{sets[k][0]}]]. {rest}"
    if not ch:
        window = [s for s in sets if s[0] >= cut]
        whole = window and all(abs(drift(s)) >= KEPT and _way(drift(s)) == _way(d) for s in window)
        return (f"It has drifted {_way(d)} for the whole period, with no change in height listed." if whole
                else f"It is drifting {_way(d)}, with no change in height listed.")
    first, end = sets[ch[0] - 1], sets[ch[-1]]
    ups = [height(sets[k]) - height(sets[k - 1]) for k in ch]
    net, n = height(last) - height(first), len(ch)
    span = f"[[{first[0]}|{end[0]}]]"
    total = " in all" if n > 1 else ""
    times = {1: "", 2: " twice"}.get(n, f" in {n} steps")
    if all(u > 0 for u in ups) or all(u < 0 for u in ups):
        did = f"It was {'raised' if ups[0] > 0 else 'lowered'}{times} {span}, by about {abs(net):.0f} km{total}"
    else:
        now_at = "about where it was before" if abs(net) < STEP_KM else f"about {abs(net):.0f} km {'higher' if net > 0 else 'lower'}"
        did = f"Its height changed{times} {span}, up and down, and is now {now_at}"
    if g == "unseen":
        return f"{did}. {seen}"
    held = abs(drift(first)) < KEPT
    if g == "height":
        return f"{did}. " + (f"It remains {'above' if _side(last) > 0 else 'below'} the protected zone." if abs(d) >= KEPT or _side(last)
                             else f"It kept its longitude, near {lon_text(lon(last))}.")
    left = f" It left {lon_text(lon(first))} and is drifting {_way(d)}." if held else ""
    if g == "leaving":
        zone = ("Its whole orbit is now above the protected zone." if _side(last) == 1 else
                "Its whole orbit is still inside the protected zone." if _high(last) <= ZONE_KM else
                "The low point of its orbit is still inside the protected zone.")
        return f"{did}.{left} {zone}"
    if not held:
        left = (f" It had been drifting {_way(drift(first))} and now drifts {_way(d)}." if _way(drift(first)) != _way(d)
                else f" It was already drifting {_way(d)}, and still is.")
    return f"{did}.{left}"


def plain(text: str) -> str:
    """The sentence with its times as UTC days, for the feed and the brief files."""
    day = lambda iso: f"{int(iso[8:10])} {M._dt(iso):%b}"
    out = []
    for k, part in enumerate(text.replace("]]", "[[").split("[[")):
        if k % 2 == 0:
            out.append(part)
        elif "|" in part:
            a, b = part.split("|")
            out.append(f"on {day(a)}" if a[:10] == b[:10] else f"between {day(a)} and {day(b)}")
        else:
            out.append(day(part))
    return "".join(out)


def tilt(sets: list) -> dict | None:
    """The largest jump in inclination between two of these sets in a row, when it is TILT_DEG or more. Noted beside the entry and
    never listed as a change: one jump can be a burn, a poor fit or two objects mixed up, and the sets cannot say which."""
    k = max(range(1, len(sets)), key=lambda j: abs(sets[j][3] - sets[j - 1][3]), default=None)
    if k is None or abs(sets[k][3] - sets[k - 1][3]) < TILT_DEG:
        return None
    return {"from": sets[k - 1][0], "to": sets[k][0], "deg_from": round(sets[k - 1][3], 2), "deg_to": round(sets[k][3], 2)}


def _row(s: list) -> list:
    return [s[0], round(height(s), 1), round(_low(s)), round(_high(s)), round(lon(s), 2), round(drift(s), 3)]


def entry(o: dict, sets: list, now: datetime, role: str | None = None, statement: dict | None = None, follow: bool = False) -> dict | None:
    """One satellite's entry, or None when nothing is listed for it. `follow`: the tracker follows it, so it is shown without a step."""
    st = listed_steps(sets, now)
    if not st and not (follow and sets):
        return None
    ch = chain(sets, st)
    g = group(sets, ch, now, role, bool(statement and statement.get("retired")))
    last, week = sets[-1], M._iso(now - timedelta(days=NEW_DAYS))
    k = _held_from(sets) if g == "arrived" else None
    changed = max([sets[ch[-1]][0]] if ch else [], default="")
    if k:                                        # a stop is a change on the day its first held set shows it
        changed = max(changed, sets[k][0])
    begin = min(M._iso(now - timedelta(days=WINDOW_DAYS)), sets[ch[0] - 1][0] if ch else "9")
    tr = [s for s in sets if s[0] >= begin]
    jump = tilt(tr)
    keep = {sets[j][0] for c in ch for j in (c - 1, c)} | {last[0]}
    if len(tr) > TRACK_MAX:
        every = len(tr) / (TRACK_MAX - len(keep)) if len(keep) < TRACK_MAX else 1
        pick = {int(j * every) for j in range(TRACK_MAX)}
        tr = [s for j, s in enumerate(tr) if j in pick or s[0] in keep]
    return {"id": f"orbit:belt-move:{o['norad']}:{sets[ch[0] - 1][0][:10]}" if ch else None, "norad": o["norad"], "name": o["name"],
            "owner": o.get("owner"), "role": role, "role_only": not ch, "group": g, "changed_at": changed or None,
            "confirmed_at": sets[ch[-1] + CONFIRM_SETS][0] if ch else None, "new": changed >= week,
            "text": sentence(sets, ch, g, now),
            "newest": {"t": last[0], "lon": round(lon(last), 2), "drift": round(drift(last), 3), "height": round(height(last), 1),
                       "low": round(_low(last)), "high": round(_high(last)), "age_h": round(_days(last[0], M._iso(now)) * 24, 1)},
            "steps": [{"from": sets[c - 1][0], "to": sets[c][0], "height_from": round(height(sets[c - 1]), 1),
                       "height_to": round(height(sets[c]), 1), "dv_ms": round(abs(height(sets[c]) - height(sets[c - 1])) * MS_PER_KM, 2)}
                      for c in ch],
            "tilt": jump, "statement": statement, "track": [_row(s) for s in tr]}


def build(objs: list[dict], elsets: dict[int, list[dict]], roles: dict[str, str], statements: dict[str, dict], follow: set[int],
          now: datetime) -> dict:
    """The whole file. `objs` are the near-belt payloads of the day file, `elsets` the stored sets by catalog number, `follow` the
    objects the GEO page's tracker follows."""
    out, short = [], 0
    for o in objs:
        sets = as_sets(elsets.get(o["norad"], []), now)
        short += len(sets) < MIN_SETS
        e = entry(o, sets, now, roles.get(str(o["norad"])), statements.get(str(o["norad"])), o["norad"] in follow)
        if e:
            out.append(e)
    order = list(GROUPS)
    out.sort(key=lambda e: (e["changed_at"] or "", e["newest"]["t"]), reverse=True)
    out.sort(key=lambda e: order.index(e["group"]))
    return {"schema": SCHEMA, "at_utc": M._iso(now), "window_days": WINDOW_DAYS, "payloads": len(objs), "too_few_sets": short,
            "groups": [{"key": k, "title": t, "what": w, "count": sum(e["group"] == k for e in out)} for k, (t, w) in GROUPS.items()],
            "rule": {"step_km": STEP_KM, "drift_km_per_day": DRIFT_KM, "kept_deg_day": KEPT, "moved_deg": MOVED_DEG, "min_sets": MIN_SETS,
                     "confirm_sets": CONFIRM_SETS,
                     "zone_km": ZONE_KM, "chain_days": CHAIN_DAYS, "new_days": NEW_DAYS},
            "limits": LIMITS, "track_cols": ["epoch", "height_km", "low_km", "high_km", "lon", "drift_deg_day"],
            "satellites": out, "attribution": M.ATTRIBUTION}

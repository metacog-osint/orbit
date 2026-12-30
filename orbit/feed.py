"""Build Orbit's contract-v2 feed (tic-feed/2, GeoJSON) from the snapshot.

Every item is an observation: Orbit gives what was measured or reported, flags behaviour by published rules, and does
not say why a satellite moved. Most are tier "routine"; from orbit-2.49 two kinds can be tier "anomaly", each against
a baseline from GCAT's own history (doctrine/method.md, "Anomalies against GCAT's history"): a 30-day count outside every one of its 24 prior windows, and a breakup or collision for 72 hours
from the reading that first listed it. Items:
  - what GCAT has cataloged from each orbital launch it dates in the last 7 days: payloads, owners and orbits (one
    item per launch with at least one payload, off-map, orbit-2.74). The launch itself (its time, pad, vehicle and
    closures) is the suite's Launch program's item, launch:flown:*;
  - reentries GCAT dates in the last 7 days (one summary item, off-map);
  - catalog changes since Orbit's previous reading: new objects from launches more than 30 days old (one item
    per launch), and owner or state changes (one item);
  - reentries predicted by Space-Track's TIP messages (orbit-2.85): one item per object whose predicted window is
    still open, off-map, USSPACECOM's prediction quoted and never an observed reentry (reentry_forecast_features);
  - orbit changes in watched objects listed on the page (Space-Track element sets, last 30 days; one item each,
    off-map), kind "maneuver" (14 Nov 2026). COP's gate holds this kind as military context;
  - 30-day counts outside every prior window (orbit-2.49; one item per series, off-map, tier anomaly);
  - GEO relocations of listed-role objects (orbit-2.30, ideas#323): one item per move, updated in place, off-map,
    from the GEO page's tracker (tools/geo_tracker.py). tools/geo_page.py adds them to site/data/feed.geojson after
    the tracker runs, since the tracker is built after the feed in the same run (relocation_features below);
  - imaging (orbit-2.58): one item per reviewed place of the imaging lane, off-map, with the newest Landsat,
    Sentinel-2 and Sentinel-1 scene a public catalogue lists over it and Landsat's next due days (imaging_features).
Scheduled launches (orbit:upcoming:*, Launch Library 2) left the feed in orbit-2.32: Launch's feed carries them as
launch:upcoming:* (ideas#69).
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))
from tic_doctrine import CONTRACT, __version__ as KIT_VERSION, geo  # noqa: E402

from orbit import beltmoves, constellations, gcat, maneuver, names, navhealth, notable, satmap, stcat, swx, tip  # noqa: E402

SITE = "https://orbit.theintelligence.company"
METHOD = "orbit-2.118"            # the newest section of doctrine/method.md (test_method_stamp)
LANGUAGE_KEY = "https://github.com/metacog-osint/tic-doctrine/blob/main/docs/language-key.md"
LAUNCH_DAYS = 7
REENTRY_DAYS = 7

SRC_GCAT = {
    "id": "gcat-mcdowell",
    "publisher": "Jonathan McDowell (GCAT)",
    "title": "General Catalog of Artificial Space Objects",
    "url": "https://planet4589.org/space/gcat/",
    "licence": "CC BY 4.0. Data from GCAT (J. McDowell, planet4589.org/space/gcat)",
    "grade": "A2",
    "independence_group": "gcat",
    "source_type": "registry",
}


SRC_ST = {
    "id": "space-track",
    "publisher": "Space-Track.org (United States Space Command, USSPACECOM, 18th Space Defense Squadron)",
    "title": "GP and GP_HISTORY element sets for a watch list",
    "url": "https://www.space-track.org/",
    "grade": "A2",
    "independence_group": "usspacecom",
    "source_type": "registry",
}


def _dt(iso: str) -> datetime:
    return datetime.fromisoformat(iso.replace("Z", "+00:00"))


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# What each kind of item is about, in the kit's framework words (orbit-2.87): (PMESII-PT, ASCOPE, aspects of the
# information environment, National Critical Functions). The functions are doctrine/ncf_map.json's, by the same kind.
# A reentry or a scene listing tells nothing about satellite service, so those carry no function.
_SAT = ("provide_satellite_access",)
_NAV = ("provide_pnt",)
TAGS = {
    "launch": (("infrastructure",), ("capabilities",), ("physical",), _SAT),
    "reentries": (("physical_environment",), ("events",), ("physical",), ()),
    "reentry-forecast": (("physical_environment",), ("events",), ("physical",), ()),
    "breakup": (("infrastructure", "physical_environment"), ("events",), ("physical",), _SAT),
    "late-object": (("infrastructure",), ("capabilities",), ("physical",), _SAT),
    "owner-change": (("infrastructure",), ("organizations",), ("informational",), _SAT),
    "baseline-launch": (("infrastructure",), ("capabilities", "events"), ("physical",), _SAT),
    "baseline-reentry": (("physical_environment",), ("events",), ("physical",), ()),
    "maneuver": (("infrastructure", "military"), ("capabilities", "events"), ("physical",), _SAT),
    "relocation": (("infrastructure", "military"), ("capabilities", "events"), ("physical",), _SAT),
    "belt-move": (("infrastructure",), ("capabilities", "events"), ("physical",), _SAT),
    "constellations": (("infrastructure",), ("capabilities",), ("physical",), _SAT),
    "navhealth": (("infrastructure",), ("capabilities",), ("informational", "physical"), _NAV),
    "imaging": (("information", "infrastructure"), ("areas",), ("informational", "physical"), ()),
}


def _tags(kind: str) -> dict:
    pmesii, ascope, aspect, ncf = TAGS[kind]
    return {"pmesii_pt": list(pmesii), "ascope": list(ascope), "ie_aspect": list(aspect),
            **({"ncf": list(ncf)} if ncf else {})}


def object_url(norad=None, jcat=None) -> str | None:
    """An object's own page: by catalog number, else by GCAT's id (orbit-2.20); None with neither."""
    n = str(norad or "").lstrip("0")
    return f"{SITE}/object?n={n}" if n.isdigit() else f"{SITE}/object?j={quote(jcat, safe='')}" if jcat else None


# orbit-2.89: which items come first. A label for order only: it says nothing about tier, likelihood or importance to a reader.
PROMINENCE = ("lead", "standard", "background")
# Constellations whose satellites come down many a week, so one more predicted reentry is routine (satmap.CONSTELLATIONS'
# keys). GCAT names Guowang's satellites "WHDW nn-nn" or "Xingwang Digui nn-nn", CelesTrak HULIANWANG DIGUI-nn.
BIG_CONSTELLATIONS = ("starlink", "oneweb", "kuiper", "guowang", "qianfan", "iridium")
GCAT_GUOWANG = re.compile(r"^(WHDW|XINGWANG DIGUI)\b")


def constellation(name: str | None, object_type: str | None) -> str | None:
    """The big constellation a payload belongs to, by its GCAT or CelesTrak name; None for anything else."""
    if object_type != "payload" or not name:
        return None
    up = name.upper()
    key = "guowang" if GCAT_GUOWANG.search(up) else satmap.constellation(up)
    return key if key in BIG_CONSTELLATIONS else None


def prominence(p: dict) -> str:
    """lead, standard or background, from an item's own properties (doctrine/method.md, orbit-2.89)."""
    kind, m = p["id"].split(":")[1], p.get("measures") or {}
    if p.get("tier", "routine") != "routine" or kind == "breakup":
        return "lead"
    if kind == "relocation":
        return "standard" if m.get("stale") else "lead"
    if kind == "belt-move":
        return "standard" if m.get("new") and not m.get("stale") else "background"
    if kind == "maneuver":
        return "lead" if m.get("notable") else "standard"
    if kind == "reentry-forecast":
        return "lead" if m.get("high_interest") else "background" if m.get("constellation") else "standard"
    if kind == "navhealth":   # a satellite back in service, or a number that changed hands, comes last
        return "standard" if m.get("change") == "flagged" else "background"
    return "background" if kind == "imaging" else "standard"


def order(feed_doc: dict) -> dict:
    """Label every item, put lead before standard before background, and count each in the header. Inside a label the
    items keep the order they were built in; none is dropped."""
    for f in feed_doc["features"]:
        f["properties"]["prominence"] = prominence(f["properties"])
    feed_doc["features"].sort(key=lambda f: PROMINENCE.index(f["properties"]["prominence"]))
    feed_doc["prominence"] = {k: sum(f["properties"]["prominence"] == k for f in feed_doc["features"]) for k in PROMINENCE}
    return feed_doc


def _base(generated: str, kind: str, valid_hours: int = 48) -> dict:
    return {
        "contract": CONTRACT,
        "program": "orbit",
        "kind": "observation",
        "tier": "routine",
        "status": "actual",
        "msg_type": "new",
        "human_review": "none",
        "us_person_data": "organizations",
        "status_class": "reported",
        "product_category": "current",
        "published_at": generated,
        "valid_until": _iso(_dt(generated) + timedelta(hours=valid_hours)),
        **_tags(kind),
        "method_version": METHOD,
    }


def _floor(iso: str, precision: str | None) -> str:
    """A time at the start of its period, as the contract's event_time_precision reads it."""
    if precision == "month":
        return f"{iso[:7]}-01T00:00:00Z"
    if precision == "day":
        return f"{iso[:10]}T00:00:00Z"
    if precision == "hour":
        return f"{iso[:13]}:00:00Z"
    return iso


def _day(value) -> str | None:
    text = str(value or "")[:10]
    return f"{text}T00:00:00Z" if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text) else None


def _change(kind: str, at: str | None, generated: str) -> dict:
    """last_change from the source's own date, never after this build. Orbit keeps no log of its feed items, so an
    item says what its source dates: a launch, a breakup or an orbit change is new at its own time, a catalog change
    at the reading that found it, and the rolling reentry count changed when last added to."""
    return {"last_change": kind, "last_change_at": min(at, generated)} if at else {"last_change": "none"}


PART_OF = {"GF": "FR"}


def _countries(*codes) -> list[str]:
    """Owners' or places' country codes for an item. French Guiana (GF) is a French department with its own ISO code
    and no entry in the kit's country list, so it reads France (orbit-2.87)."""
    return sorted({c for c in (PART_OF.get(c, c) for c in codes) if c and geo.name(c)})


LAUNCH_SITE = "https://launch.theintelligence.company"


def launch_record(tag: str) -> str:
    """A launch's own record in Launch's history, under GCAT's tag (orbit-2.57; the page's launchHref)."""
    return f"{LAUNCH_SITE}/#history?st=launched&q={quote(tag, safe='')}&sel={quote('gcat:' + tag, safe='')}"


def _orbit_groups(pls: list[dict]) -> tuple[list[str], int]:
    """GCAT's orbits of a launch's payloads, one line per shared orbit (to 10 km and 0.1 degree), largest group
    first, and the number of payloads with no orbital elements in GCAT yet."""
    groups, without = {}, 0
    for p in pls:
        if p.get("inc") is None or p.get("perigee") is None:
            without += 1
            continue
        esc = p.get("apogee") is None
        key = (round(p["inc"], 1), round(p["perigee"] / 10), "esc" if esc else round(p["apogee"] / 10))
        groups.setdefault(key, []).append(p)
    out = []
    for ps in sorted(groups.values(), key=lambda g: -len(g)):
        p = ps[0]
        shape = (f"perigee {p['perigee']:,.0f} km, escape" if p.get("apogee") is None
                 else f"{p['perigee']:,.0f} x {p['apogee']:,.0f} km")
        out.append(f"{shape} at {p['inc']:.1f} deg" + (f" ({len(ps)} payloads)" if len(ps) > 1 else f" ({p['name']})"))
    return out, without


def _kp_credit(gfz: bool) -> str:
    """Whose Kp a sentence rests on. It goes in the text and the feed's attribution, never in an item's `sources`:
    those are the sources of the orbit record, and a Kp value does not corroborate one (orbit-2.84)."""
    return ("GFZ Helmholtz Centre for Geosciences" if gfz else "NOAA Space Weather Prediction Center") + ", read from Noisefloor"


def _launch_kp(at: dict | None) -> tuple[str, dict]:
    """(sentence, measures) for the Kp of the 3 hours that hold a launch's time (orbit-2.84). Nothing for a launch
    with no reading, or while NOAA's value is still its first estimate: the observed one follows within hours."""
    if not at or at.get("status") == "estimated":
        return "", {}
    gfz, g = at.get("source") == "gfz", at["g"]
    level = f"NOAA storm level G{g}" if g else "below NOAA's first storm level, G1"
    return (f" In the 3 hours from {at['t'][:16].replace('T', ' ')} UTC that hold the launch time, the planetary Kp index "
            f"was {at['kp']:g}, {level} (Kp: {_kp_credit(gfz)}); a fact about the time, not about the launch."), {
        "kp_at_launch": at["kp"], "g_level_at_launch": g, "kp_source": "gfz-kp" if gfz else "noaa-swpc"}


def _storm(e: dict) -> tuple[str, dict]:
    """(sentence, measures) for the storm mark of a low-orbit change (orbit/swx.py; in the feed from orbit-2.84). The
    mark says when, not why. A change outside low orbit carries nothing; a low-orbit one whose span the Kp history
    does not cover says it was not checked, never "no storm"."""
    if "storm_checked" not in e:
        return "", {}
    s, t = e.get("storm"), lambda x: x[:16].replace("T", " ")
    if not s:
        return ("" if e["storm_checked"] else " Whether it fell during a geomagnetic storm was not checked: Orbit holds "
                "no Kp value for part of its span."), {"storm_checked": e["storm_checked"]}
    gfz = bool(s.get("gfz"))
    return (f" It fell during a G{swx.MARK_G} or stronger geomagnetic storm or the {swx.TAIL_H} hours after one: NOAA level "
            f"G{s['g']}, Kp up to {s['kp_max']:g}, {t(s['from'])} to {t(s['to'])} UTC (Kp: {_kp_credit(gfz)}). A storm "
            "raises drag on low orbits; this says when, and is not given as the cause."), {
        "storm_checked": e["storm_checked"],
        "storm": {"g_level": s["g"], "kp_max": s["kp_max"], "from": s["from"], "to": s["to"],
                  "estimated": bool(s.get("estimated")), "kp_source": "gfz-kp" if gfz else "noaa-swpc"}}


def _launch_item(x: dict, generated: str, accessed: str, at: dict | None = None) -> dict | None:
    """What GCAT has cataloged from one launch (orbit-2.74): its payloads, their owners and orbits, off-map. The
    launch itself (time, pad, vehicle, closures) is Launch's item; this one names it only to say where the objects
    came from, and links Launch's record. None until GCAT lists a payload from the launch."""
    pls = x.get("payloads") or []
    n = x.get("payloads_cataloged") or len(pls)
    if not pls or not n:
        return None
    tag = x["launch_tag"]
    when = x["time"] or f"{x['date']}T00:00:00Z"
    label = x["flight"] or x["mission"] or tag
    if x["flight"] and x["mission"] and x["mission"] != x["flight"]:
        label = f"{x['flight']} ({x['mission']})"
    states = list(dict.fromkeys(p["state"] for p in pls if p.get("state")))
    # GCAT lists new payloads under a shared or provisional name until each is identified: a name once, with its count
    named = Counter((p["name"], p.get("state") or "?") for p in pls)
    shown = list(named.items())[:8]
    names = ", ".join(f"{nm} ({st})" + (f" x {k}" if k > 1 else "") for (nm, st), k in shown)
    rest = n - sum(k for _, k in shown)
    names += f" and {rest} more" if rest > 0 else ""
    orbits, without = _orbit_groups(pls)
    orbit_text = (f" Orbits from GCAT's elements: {'; '.join(orbits[:4])}"
                  + (f"; {len(orbits) - 4} more" if len(orbits) > 4 else "") + "." if orbits else "")
    if without:
        orbit_text += f" {without} with no orbital elements in GCAT yet."
    if len(pls) < n:
        orbit_text += f" Orbits are read for the first {len(pls)} of {n}."
    outcome = "" if x["outcome"] == "success" else f" GCAT gives the launch's outcome as {x['outcome']}."
    kp_text, kp_measures = _launch_kp(at)
    props = {
        **_base(generated, "launch"),
        "id": f"orbit:launch:{tag.lower().replace(' ', '-')}",
        "subject_id": f"orbit:launch:{tag.lower().replace(' ', '-')}",
        "event_start": _floor(when, "day") if not x["time"] or x["time_uncertain"] else when,
        **({"event_time_precision": "day"} if not x["time"] or x["time_uncertain"] else {}),
        **_change("new", when, generated),
        "title": (f"In orbit from launch {tag} ({label}): {n} payload{'s' if n != 1 else ''}, "
                  f"owner{'s' if len(states) != 1 else ''} {', '.join(states[:6])}{' and more' if len(states) > 6 else ''}"),
        "summary": (f"GCAT has cataloged {n} payload{'s' if n != 1 else ''} from launch {tag} ({x['vehicle']}, {label}, "
                    f"{x['date']}): {names}.{orbit_text}{outcome}{kp_text} The launch itself (its time, pad, vehicle and "
                    f"closures) is on the suite's Launch program: {launch_record(tag)}"),
        "data_as_of": accessed,
        "countries": _countries(*(p.get("country") for p in pls)),   # the payloads' owners, named
        **({"place_basis": "named"} if _countries(*(p.get("country") for p in pls)) else {}),
        "requirement_ids": ["OR-PIR-2"],
        "coverage_fraction": 1.0,
        "precision_class": "none",
        "measures": {"payloads_cataloged": n, "gcat_tag": tag, "owner_states": states, **kp_measures},
        "link": (object_url(pls[0].get("norad"), pls[0].get("jcat")) if n == 1 else None)
                or f"{SITE}/launches#launch-{tag.replace(' ', '-')}",
        "visual": {"type": "table", "url": f"{SITE}/launches#launch-{tag.replace(' ', '-')}"},
        "sources": [{**SRC_GCAT, "accessed_at": accessed}],
    }
    return {"type": "Feature", "geometry": None, "properties": props}


def _reentry_item(rows: list[dict], generated: str, accessed: str, since: str) -> dict:
    by_type = Counter(r["type"] for r in rows)
    by_state = Counter(r["state"] for r in rows)
    payloads = [r for r in rows if r["type"] == "payload"]
    named = ", ".join(f"{r['name']} ({r['state']}, {r['reentry_date']})" for r in payloads[:12])
    more = f" and {len(payloads) - 12} more" if len(payloads) > 12 else ""
    days = sorted(d for d in (_day(r["reentry_date"]) for r in rows) if d)
    first = days[0] if days else _day(since)
    props = {
        **_base(generated, "reentries", 24),
        "id": f"orbit:reentries:{generated[:10]}",
        "subject_id": "orbit:reentries:last-7-days",     # the id carries the day; the rolling count is one subject
        "event_start": first,
        **({"event_end": days[-1]} if days and days[-1] > first else {}),
        "event_time_precision": "day",
        **_change("changed", days[-1] if days else None, generated),
        "title": f"Reentries dated by GCAT since {since}: {len(rows)} objects, {len(payloads)} payloads",
        "summary": (f"GCAT dates {len(rows)} reentries since {since} ("
                    + ", ".join(f"{n} {t}" for t, n in by_type.most_common()) + "; by owner state "
                    + ", ".join(f"{s} {n}" for s, n in by_state.most_common(6)) + ")."
                    + (f" Payloads: {named}{more}." if payloads else "")
                    + " GCAT's dates are often approximate and are revised as reports arrive."),
        "data_as_of": accessed,
        "countries": _countries(*(r.get("country") for r in rows)),
        "requirement_ids": ["OR-EEI-4"],
        "coverage_fraction": 1.0,
        "precision_class": "none",
        "measures": {"reentries": len(rows), "payloads": len(payloads)},
        "link": f"{SITE}/reentries#reentries",
        "visual": {"type": "table", "url": f"{SITE}/reentries#reentries"},
        "sources": [{**SRC_GCAT, "accessed_at": accessed}],
    }
    return {"type": "Feature", "geometry": None, "properties": props}


FORECAST_METHOD = "orbit-2.85"
FORECAST_PREFIX = "orbit:reentry-forecast:"
FORECAST_READ_HOURS = 24   # a prediction not read again for this long leaves the feed: TIP revises them every few hours
TIP_LANE = "space-track-tip"                     # the health entry of the lane `decay`, apart from the element sets'
SRC_TIP = {**SRC_ST, "title": "Tracking and Impact Prediction (TIP) messages", "lane": TIP_LANE}


def _span(minutes: int) -> str:
    """Minutes as a reader says them: 45 min, 9 h, 13.5 h."""
    return f"{minutes} min" if minutes < 120 else f"{minutes / 60:.1f}".removesuffix(".0") + " h"


def _tip_record(lead_h: float, errors: dict | None) -> tuple[str, dict]:
    """(sentence, measures): how earlier TIP predictions issued about this long before the reentry turned out, from
    Orbit's own count (tip.errors). Nothing when the row holds fewer than tip.P90_MIN predictions."""
    row = next((b for b in (errors or {}).get("bins") or []
                if b["from_h"] <= lead_h and (b["to_h"] is None or lead_h < b["to_h"])), None)
    if not row or (row.get("predictions") or 0) < tip.P90_MIN:
        return "", {}
    span = (f"{row['from_h']} hours or more" if row["to_h"] is None else f"{row['from_h']} to {row['to_h']} hours")
    return (f" Orbit's count of earlier TIP predictions issued {span} before the reentry: {row['inside']} of "
            f"{row['predictions']} had the reentry inside their window, and the median miss was "
            f"{_span(row['median_miss_min'])}."), {
        "tip_record": {"from_h": row["from_h"], "to_h": row["to_h"], "predictions": row["predictions"],
                       "inside_window": row["inside"], "median_miss_min": row["median_miss_min"],
                       "p90_miss_min": row.get("p90_miss_min")}}


def _reentry_forecast_item(o: dict, opens: datetime, closes: datetime, generated: str, read_at: str,
                           attribution: str, errors: dict | None) -> dict:
    norad, at, win = o["norad"], o["decay_epoch"], o.get("window_min")
    name = o.get("name") or f"NORAD {norad}"
    kind = gcat.TYPE_NAMES.get((o.get("type") or "")[:1])
    owner = o.get("state")
    what = ", ".join(x for x in (kind or "type not listed", owner) if x)
    t = lambda x: x[:16].replace("T", " ")
    lead_h = (_dt(at) - _dt(o["msg_epoch"])).total_seconds() / 3600
    record, measures = _tip_record(lead_h, errors) if lead_h >= 0 else ("", {})
    window = (f"The message gives a window of {win} minutes, which Orbit reads as that long either side: "
              f"{t(_iso(opens))} to {t(_iso(closes))} UTC." if win else "The message gives no window.")
    props = {
        **_base(generated, "reentry-forecast"),
        "method_version": FORECAST_METHOD,
        "valid_until": _iso(min(closes, _dt(read_at) + timedelta(hours=FORECAST_READ_HOURS))),
        "id": f"{FORECAST_PREFIX}{norad}",
        "subject_id": f"{FORECAST_PREFIX}{norad}",       # one object; each newer message updates the item in place
        "event_start": _iso(opens),                      # the predicted window, not an observed time
        "event_end": _iso(closes),
        **_change("new" if o.get("messages") == 1 else "changed", o["msg_epoch"], generated),
        "title": (f"Predicted reentry: {name} ({what}), {t(at)} UTC" + (f" ± {_span(win)}" if win else "")
                  + " (USSPACECOM)"),
        "summary": (f"USSPACECOM's newest TIP message for {name} (NORAD {norad}, {what}), issued {t(o['msg_epoch'])} "
                    f"UTC, predicts its reentry at {t(at)} UTC. {window} This is a prediction, not an observed "
                    f"reentry, and it moves as new messages arrive.{record} No place is given: inside a window of "
                    "hours the object circles the Earth several times."
                    + (" USSPACECOM flags the object as high interest." if o.get("high_interest") else "")
                    + " " + attribution),
        "data_as_of": min(o["msg_epoch"], generated),
        "countries": _countries(o.get("cc")),
        **({"place_basis": "named"} if _countries(o.get("cc")) else {}),
        "requirement_ids": ["OR-EEI-6"],
        "coverage_fraction": 1.0,
        "precision_class": "none",
        "measures": {"record_type": "prediction", "observed": False, "norad": norad, "object_name": o.get("name"),
                     "object_type": kind, "payload": kind == "payload" if kind else None, "owner_state": owner,
                     "constellation": constellation(o.get("name"), kind),
                     "launch_tag": o.get("launch_tag"), "predicted_at": at, "window_min": win,
                     "window_opens": _iso(opens), "window_closes": _iso(closes), "message_at": o["msg_epoch"],
                     "next_report_h": o.get("next_report_h"), "high_interest": bool(o.get("high_interest")), **measures},
        "link": object_url(norad),
        "visual": {"type": "table", "url": f"{SITE}/reentries#decay"},
        "sources": [{**SRC_TIP, "licence": attribution, "accessed_at": read_at}],
    }
    return {"type": "Feature", "geometry": None, "properties": props}


def reentry_forecast_features(snap: dict, generated: str) -> list[dict]:
    """One item per object whose newest TIP prediction is still ahead or inside its window (orbit-2.85), from the
    block the reentries card shows, soonest first. Left out: a window that has closed; an object whose reentry is
    confirmed, by TIP's message after it (tip._after, tip_check) or by a reentry GCAT has dated; and a prediction
    last read more than FORECAST_READ_HOURS ago, since newer messages would have replaced it."""
    dc = snap.get("decay") or {}
    read_at, now = dc.get("read_at"), _dt(generated)
    if not read_at or now - _dt(read_at) >= timedelta(hours=FORECAST_READ_HOURS):
        return []
    down = {str(r["norad"]) for r in snap.get("reentries") or [] if r.get("norad")}
    down |= {str(r["norad"]) for r in (snap.get("tip_check") or {}).get("objects") or [] if r.get("after")}
    out = []
    for o in sorted(dc.get("objects") or [], key=lambda x: (x["decay_epoch"], x["norad"])):
        half = timedelta(minutes=o.get("window_min") or 0)
        opens, closes = _dt(o["decay_epoch"]) - half, _dt(o["decay_epoch"]) + half
        after = tip._after([o["norad"], o["msg_epoch"], o["decay_epoch"], o.get("window_min"), None])
        if closes <= now or after or str(o["norad"]) in down:
            continue
        out.append(_reentry_forecast_item(o, opens, closes, generated, read_at, dc.get("attribution") or tip.ATTRIBUTION,
                                          snap.get("tip_error")))
    return out


BREAKUP_WORD = {"E": "exploded (broke up in orbit)", "C": "collided"}


ANOMALY_METHOD = "orbit-2.49"
ANOMALY_HOLD_HOURS = 72   # the kit's hold for an event (feed contract revision 2.1, D5)
FLAG_RATE_CAP = 0.05      # the kit's cap: a series the rule flagged on more than 5% of its baseline windows is not flagged
SMALL_COUNT = 3           # high tail: at least 3 in the recent window; low tail: at least 3 in every prior window
# (series key in gcat.baseline, tails Orbit flags). Payloads and reentries only on the high side: GCAT adds payloads
# and dates reentries as it learns of them, so a low recent window there can be lag (method "Baselines" item 3).
ANOMALY_SERIES = (("launches_all", ("high", "low")), ("launches_by_country", ("high", "low")),
                  ("launches_by_agency", ("high", "low")), ("payloads_by_owner", ("high",)),
                  ("reentries_all", ("high",)), ("reentries_by_owner", ("high",)))


def _series_label(series: str, r: dict) -> tuple[str, str]:
    """(what is counted, its unit) for one baseline row."""
    cc = r.get("country")
    place = geo.name(cc) if cc else None
    if series == "launches_all":
        return "Orbital launch attempts, all launchers", "launches"
    if series == "launches_by_country":
        return f"Orbital launch attempts with a launching agency of {place or r['key']}", "launches"
    if series == "launches_by_agency":
        return f"Orbital launch attempts by {r.get('name') or r['key']} (GCAT agency {r['key']})", "launches"
    if series == "payloads_by_owner":
        return f"Payloads launched for owner {place or r['key']} (GCAT state {r['key']})", "payloads"
    if series == "reentries_all":
        return "Reentries, all owners", "reentries"
    return f"Reentries of objects owned by {place or r['key']} (GCAT state {r['key']})", "reentries"


def _baseline_tail(r: dict, tails: tuple) -> str | None:
    """The tail this row departs on under the orbit-2.49 rule, or None."""
    fr = r.get("flag_rate")
    if not fr or r.get("prior_windows") != 24:
        return None
    if "high" in tails and r["position"] == "above" and r["recent"] >= SMALL_COUNT and fr["high"] <= FLAG_RATE_CAP:
        return "high"
    if "low" in tails and r["position"] == "below" and r["prior_min"] >= SMALL_COUNT and fr["low"] <= FLAG_RATE_CAP:
        return "low"
    return None


def _main_launch(series: str, r: dict, window: list, launches: list, reentries: list) -> dict | None:
    """The launch that supplied more than half of a payload or reentry count, or None (orbit-2.117). The rows come from
    the same reading as the count. More rows than the count means they do not belong together, and nothing is named."""
    start, end = window
    if series == "payloads_by_owner":
        rows = [(x["launch_tag"], x.get("date")) for x in launches if start <= (x.get("date") or "") <= end
                for p in x.get("payloads") or [] if (p.get("state") or "?") == r["key"]]
    elif series in ("reentries_all", "reentries_by_owner"):
        rows = [(o.get("launch_tag"), o.get("launch_date")) for o in reentries
                if start <= (o.get("reentry_date") or "") <= end
                and (series == "reentries_all" or (o.get("state") or "?") == r["key"])]
    else:
        return None                                     # one launch adds one to a count of launches
    if not rows or len(rows) > r["recent"]:
        return None
    (tag, day), n = Counter(rows).most_common(1)[0]
    if not tag or 2 * n <= r["recent"]:
        return None
    mission = next((x.get("mission") for x in launches if x.get("launch_tag") == tag), None)
    return {"tag": tag, "date": day, "mission": mission or None, "count": n}


def _baseline_item(series: str, r: dict, tail: str, base: dict, generated: str, accessed: str,
                   launches: list = (), reentries: list = ()) -> dict:
    """A 30-day count outside every one of its 24 prior windows (orbit-2.49): tier anomaly, against GCAT's history.
    A payload or reentry count names the launch behind most of it (orbit-2.117)."""
    what, unit = _series_label(series, r)
    start, end = base["recent"]
    n = r["prior_windows"]
    fr = r["flag_rate"][tail]
    word = "more" if tail == "high" else "fewer"
    fired = round(fr * r["flag_rate"]["windows"])
    lag = (" GCAT lists a launch about one to three days after it, so the last days of the window can still fill in."
           if series.startswith("launches") and tail == "low" else "")
    each = (" A launch counts once for each country among its GCAT agencies." if series == "launches_by_country" else "")
    key = re.sub(r"[^a-z0-9-]+", "-", str(r["key"]).lower()).strip("-") or "x"
    countries = _countries(r.get("country"))
    prior = base.get("prior") or ["", ""]
    main = _main_launch(series, r, base["recent"], launches, reentries) if tail == "high" else None
    share = one = ""
    if main:
        every = main["count"] == r["recent"]
        share = f", {'all' if every else str(main['count']) + ' of them'} from launch {main['tag']}"
        one = (f" {'All ' + str(r['recent']) if every else str(main['count']) + ' of the ' + str(r['recent'])} went up on one "
               f"launch, {main['tag']}{' (' + main['mission'] + ')' if main['mission'] else ''}"
               f"{', on ' + main['date'] if main['date'] else ''}.")
    props = {
        **_base(generated, "baseline-reentry" if series.startswith("reentries") else "baseline-launch"),
        "tier": "anomaly",
        "method_version": ANOMALY_METHOD,
        "id": f"orbit:baseline:{series}:{key}",
        "subject_id": f"orbit:baseline:{series}:{key}",
        "event_start": f"{start}T00:00:00Z",
        "event_end": f"{end}T00:00:00Z",
        "event_time_precision": "day",
        **_change("changed", accessed, generated),
        "title": (f"{what}: {r['recent']} in the last 30 days{share}, {word} than in any of the {n} windows of 30 days "
                  "before (GCAT)"),
        "summary": (f"{what}, from GCAT's own history: {r['recent']} in the 30 days {start} to {end}, against "
                    f"{r['prior_min']} to {r['prior_max']} (median {r['prior_median']:g}) in each of the {n} windows "
                    f"of 30 days before ({prior[0]} to {prior[1]}).{each}{one} Outside every prior window is Orbit's "
                    f"rule, a count, not a warning or a judgment of why. Over the {n} windows before those, the same "
                    f"rule fired on this series {fired} time(s) on this side.{lag}"),
        "data_as_of": accessed,
        "countries": countries,
        **({"place_basis": "subject" if series == "launches_by_country" else "named"} if countries else {}),
        "requirement_ids": ["OR-REQ-1"],
        "coverage_fraction": 1.0,
        "precision_class": "none",
        "signal": {"name": f"{what}, 30 days", "value": r["recent"], "expected": r["prior_median"], "unit": unit,
                   "tail": tail, "baseline_n": n, "exceedance": round(1 / (n + 1), 4)},
        "baseline_ref": {"id": f"gcat-30d:{series}", "type": "rolling", "version": ANOMALY_METHOD,
                         "window": f"the last 30 days against each of the {n} windows of 30 days before them",
                         "flag_rate": fr},
        "measures": {"recent": r["recent"], "prior_median": r["prior_median"], "prior_min": r["prior_min"],
                     "prior_max": r["prior_max"], "series_oldest_first": r["series"],
                     **({"main_launch": main} if main else {})},
        "link": f"{SITE}/catalog#baseline",
        "visual": {"type": "table", "url": f"{SITE}/catalog#baseline"},
        "sources": [{**SRC_GCAT, "accessed_at": accessed}],
    }
    return {"type": "Feature", "geometry": None, "properties": props}


def baseline_features(base: dict, generated: str, accessed: str, launches: list = (), reentries: list = ()) -> list[dict]:
    """Every baseline row outside all of its prior windows under the orbit-2.49 rule. None when the baseline's
    recent window ended more than the hold before this build (GCAT unchanged for days): the count is then old."""
    if not base or not base.get("recent"):
        return []
    end = _dt(f"{base['recent'][1]}T00:00:00Z") + timedelta(days=1)
    if _dt(generated) - end > timedelta(hours=ANOMALY_HOLD_HOURS):
        return []
    out = []
    for series, tails in ANOMALY_SERIES:
        for r in base.get(series) or []:
            tail = _baseline_tail(r, tails)
            if tail:
                out.append(_baseline_item(series, r, tail, base, generated, accessed, launches or (), reentries or ()))
    return out


def _breakup_item(b: dict, generated: str, accessed: str, base: dict | None = None) -> dict:
    """One object GCAT marks as broken up (E) or collided (C) in the last 30 days (OR-EEI-5, 16 Nov 2026).
    Kept apart from reentries since orbit-2.12: the object did not come down; its fragments are catalogued anew."""
    word = BREAKUP_WORD.get(b.get("status"), "ended in orbit")
    when = b["breakup_date"] + (" (GCAT marks the date uncertain)" if b.get("breakup_uncertain") else "")
    parent = f", from {b['parent']}" if b.get("parent") else ""
    launched = f" Launched {b['launch_date']} ({b['launch_tag']})." if b.get("launch_date") else ""
    props = {
        **_base(generated, "breakup"),
        "id": f"orbit:breakup:{b['jcat']}",
        "subject_id": f"orbit:breakup:{b['jcat']}",
        **({"event_start": _day(b["breakup_date"]), "event_time_precision": "day"} if _day(b["breakup_date"])
           else {"event_start": accessed}),
        **_change("new", b.get("first_listed") or _day(b["breakup_date"]) or accessed, generated),
        "title": f"{b['name']} ({b['type']}, {b['state']}) {word}, {b['breakup_date']} (GCAT)",
        "summary": (f"GCAT gives {b['name']} ({b['jcat']}{', NORAD ' + str(b['norad']) if b.get('norad') else ''}"
                    f"{parent}) status {b.get('status')}: {word}, on {when}.{launched} Orbit class "
                    f"{b.get('op_orbit') or 'not given'}. This is GCAT's record, not a reentry; any fragments get "
                    "their own catalog entries, which Orbit's catalog-change items count. GCAT's dates are often "
                    "approximate and are revised as reports arrive."),
        "data_as_of": accessed,
        "countries": _countries(b.get("country")),
        "requirement_ids": ["OR-EEI-5"],
        "coverage_fraction": 1.0,
        "precision_class": "none",
        "measures": {"status": b.get("status"), "breakup_date": b["breakup_date"],
                     "uncertain": bool(b.get("breakup_uncertain"))},
        "link": object_url(b.get("norad"), b["jcat"]),
        "visual": {"type": "table", "url": f"{SITE}/catalog#breakups"},
        "sources": [{**SRC_GCAT, "accessed_at": accessed}],
    }
    listed = b.get("first_listed")
    if listed and timedelta(0) <= _dt(generated) - _dt(listed) <= timedelta(hours=ANOMALY_HOLD_HOURS):
        # orbit-2.49: a breakup or collision is rare in GCAT's record; tier anomaly for 72 hours from the reading
        # that first listed it, then routine. The record it is set against is stated in the item.
        row = next(iter((base or {}).get("breakups_all") or []), None)
        before = sum(row["series"][:-1]) if row else 0
        span = (base or {}).get("prior")
        within = f" ({span[0]} to {span[1]})" if span else ""
        props["tier"] = "anomaly"
        props["method_version"] = ANOMALY_METHOD
        props["baseline_ref"] = {"id": "gcat-breakups", "type": "rolling", "version": ANOMALY_METHOD,
                                 "window": "GCAT's breakups and collisions (status E or C) in the 24 windows of 30 "
                                           "days before the last 30 days"}
        props["measures"]["breakups_in_prior_24_windows"] = before
        props["summary"] += (f" GCAT dates {before} breakup(s) or collision(s) in the 24 windows of 30 days before "
                             f"the last 30{within}. Orbit calls a breakup an anomaly for {ANOMALY_HOLD_HOURS} hours "
                             f"from the reading that first listed it ({listed}).")
    return {"type": "Feature", "geometry": None, "properties": props}


def _late_item(g: dict, generated: str, accessed: str, prev_at: str) -> dict:
    types = ", ".join(f"{n} {t}" for t, n in sorted(g["by_type"].items(), key=lambda kv: -kv[1]))
    names = ", ".join(f"{o['name']} ({o['jcat']})" for o in g["objects"][:10])
    props = {
        **_base(generated, "late-object"),
        "id": f"orbit:late-object:{g['launch_tag'].lower().replace(' ', '-')}:{accessed[:10]}",
        "subject_id": f"orbit:late-object:{g['launch_tag'].lower().replace(' ', '-')}",
        "event_start": prev_at,                          # the two readings between which GCAT added the entries
        "event_end": accessed,
        **_change("new", accessed, generated),
        "title": f"New catalog entries from launch {g['launch_tag']} ({g['launch_date']}): {g['count']} ({types})",
        "summary": (f"Between Orbit's readings of {prev_at[:16].replace('T', ' ')} UTC and "
                    f"{accessed[:16].replace('T', ' ')} UTC, GCAT added {g['count']} objects ({types}) from launch "
                    f"{g['launch_tag']} of {g['launch_date']}, owner state {', '.join(g['states'])}"
                    + (f", parent object {', '.join(g['parents'])}" if g["parents"] else "") + f": {names}"
                    + (" and more" if g["count"] > 10 else "") + ". "
                    "A new entry from an old launch can be a release from a host, a breakup, or an object only now "
                    "identified; Orbit reports which objects, not why."),
        "data_as_of": accessed,
        "countries": _countries(*g["countries"]),
        "requirement_ids": ["OR-EEI-3"],
        "coverage_fraction": 1.0,
        "precision_class": "none",
        "measures": {"new_entries": g["count"]},
        "link": (object_url(jcat=g["objects"][0]["jcat"]) if g["count"] == 1 and g["objects"] else None)
                or f"{SITE}/catalog#catalog",
        "visual": {"type": "table", "url": f"{SITE}/catalog#catalog"},
        "sources": [{**SRC_GCAT, "accessed_at": accessed}],
    }
    return {"type": "Feature", "geometry": None, "properties": props}


def _owner_item(changes: list[dict], generated: str, accessed: str, prev_at: str) -> dict:
    def fmt(c):
        f = c["fields"]
        parts = [f"{k} {f[k][0] or '-'} to {f[k][1] or '-'}" for k in ("state", "owner") if k in f]
        return f"{c['name']} ({c['jcat']}): {', '.join(parts)}"
    props = {
        **_base(generated, "owner-change"),
        "id": f"orbit:owner-change:{accessed[:10]}",
        "subject_id": "orbit:owner-change:gcat",
        "event_start": prev_at,
        "event_end": accessed,
        **_change("new", accessed, generated),
        "title": f"Owner or owner-state changes in GCAT: {len(changes)} objects",
        "summary": (f"Between Orbit's readings of {prev_at[:16].replace('T', ' ')} UTC and "
                    f"{accessed[:16].replace('T', ' ')} UTC, GCAT changed the owner or owner state of "
                    f"{len(changes)} objects: " + "; ".join(fmt(c) for c in changes[:10])
                    + (" and more" if len(changes) > 10 else "") + ". Most are corrections, not transfers."),
        "data_as_of": accessed,
        "countries": _countries(*(c.get("country") for c in changes)),
        "requirement_ids": ["OR-EEI-3"],
        "coverage_fraction": 1.0,
        "precision_class": "none",
        "measures": {"objects": len(changes)},
        "link": object_url(jcat=changes[0]["jcat"]) if len(changes) == 1 else f"{SITE}/catalog#catalog",
        "visual": {"type": "table", "url": f"{SITE}/catalog#catalog"},
        "sources": [{**SRC_GCAT, "accessed_at": accessed}],
    }
    return {"type": "Feature", "geometry": None, "properties": props}


def _lon(x: float) -> str:
    x = ((x + 180) % 360) - 180
    return f"{abs(x):.2f} {'E' if x >= 0 else 'W'}"


def _maneuver_item(e: dict, generated: str, read_at: str, attribution: str, eid: str = "") -> dict:
    """Off the map (geometry null): where to draw a satellite on COP's map is an open decision (ground tracks)."""
    name = e.get("gcat_name") or e["name"]
    also = e.get("names") or []          # the other names the object goes by (orbit/names.py, orbit-2.26)
    shown = names.label(name, also)
    note = e.get("notable")              # orbit/notable.py: a listed-role GEO object, not station-keeping
    owner = e.get("state") or e.get("country") or "unknown owner"
    t = lambda s: s[:16].replace("T", " ")
    gap = e.get("gap")
    if gap:
        when = f"somewhere inside a {gap['hours']:g}-hour gap between element sets ({t(gap['from'])} to {t(gap['to'])} UTC)"
        if (gap["from"], gap["to"]) != (e["from"], e["to"]):
            when += f"; the change as measured spans {t(e['from'])} to {t(e['to'])} UTC"
    else:
        when = f"between {t(e['from'])} and {t(e['to'])} UTC"
    storm_text, storm_measures = _storm(e)
    r = e.get("reverses")                # orbit/maneuver.py: it nearly cancels the listed change before it
    reverse_text = (" This nearly reverses the change listed for " + " to ".join(dict.fromkeys((r["from"][:10], r["to"][:10])))
                    + " (UTC).") if r else ""
    g = e.get("geo")
    geo_text = (f" Geostationary longitude {_lon(g['lon_before'])} before and {_lon(g['lon_after'])} after, drift "
                f"{g['drift_before']:+.3f} to {g['drift_after']:+.3f} deg/day." if g else "")
    what = notable.text(e.get("what"))   # what happened, in words, for a geostationary change
    moved = bool(what) and (g or {}).get("kind") not in (None, notable.KEPT)
    lead_in = f"{name} {what}. " if what else ""
    if moved:
        lead_in += ("Drift is how far along the belt the satellite moves each day; an orbit above geostationary "
                    "altitude circles slower than the Earth turns, so the satellite falls back to the west, and one "
                    "below it runs ahead to the east. ")
    if also:
        lead_in += (f"Also known as {'; '.join(also)} (names from the TIC catalog; the object's page on Orbit says "
                    "which source gives which). ")
    if note:
        lead_in += (f"Orbit marks this change as notable: the object has a listed role on Orbit's GEO page "
                    f"({note.get('role_text') or note['role']}"
                    + (f"; basis: {note['basis']}" if note.get("basis") else "") + ") and the change is not "
                    "station-keeping. Notable is not a tier, a warning or a judgment of why. ")
    title_what = (f": {g['kind']} {'east' if g['drift_after'] > 0 else 'west'} at {abs(g['drift_after']):.2f} deg/day "
                  f"from {_lon(g['lon_before'])};" if moved and g["kind"] == notable.STARTED else
                  f": {g['kind']} at {_lon(g['lon_after'])};" if moved and g["kind"] == notable.STOPPED else
                  f": {g['kind']}, {g['drift_before']:+.2f} to {g['drift_after']:+.2f} deg/day;" if moved else ",")
    props = {
        **_base(generated, "maneuver"),
        "id": eid or maneuver.event_ids([e])[0],
        "subject_id": eid or maneuver.event_ids([e])[0],   # one change of one object; its date (and order) is its identity
        "event_start": e["from"],
        "event_end": e["to"],
        **_change("new", e["to"], generated),
        "title": (f"{'Notable orbit change' if note else 'Orbit change'}: {shown} ({e['regime'] or 'orbit unknown'}, "
                  f"{owner}){title_what} {e['dv_ms']:g} m/s {e['dominant']}"),
        "summary": (f"{lead_in}{name} (catalog {e['norad']}, {e['object_id']}, owner {owner}): its published orbit changed by "
                    f"about {e['dv_ms']:g} m/s, mostly {e['dominant']}, semi-major axis {e['da_km']:+g} km"
                    + (f" (about {e['dv_sma_ms']:g} m/s from that change alone)" if e.get("dv_sma_ms") is not None else "")
                    + ", "
                    f"inclination {e['di_deg']:+g} deg, {when}.{reverse_text}{geo_text}{storm_text} A listed change means the object's "
                    "published orbit moved more than its element sets usually move; it is not a confirmed manoeuvre, "
                    "a statement of intent or a warning. Velocities are differences between published orbits, not "
                    "burn records. " + attribution),
        "data_as_of": e["to"],
        "countries": _countries(e.get("cc")),
        "requirement_ids": ["OR-PIR-1", "OR-EEI-1"] + (["OR-EEI-2"] if gap else []),
        "coverage_fraction": 1.0,
        "precision_class": "none",
        "measures": {"dv_ms": e["dv_ms"], "da_km": e["da_km"], "di_deg": e["di_deg"], "notable": bool(note),
                     **({"dv_sma_ms": e["dv_sma_ms"]} if e.get("dv_sma_ms") is not None else {}),
                     **({"gap_hours": gap["hours"]} if gap else {}), **storm_measures,
                     **({"lon_before_deg": g["lon_before"], "lon_after_deg": g["lon_after"],
                         "drift_before_deg_day": g["drift_before"], "drift_after_deg_day": g["drift_after"]} if g else {}),
                     **({"alt_after_km": g["alt_km_after"]} if g and "alt_km_after" in g else {})},
        "link": object_url(e["norad"]),
        "visual": {"type": "table", "url": f"{SITE}/changes#maneuvers"},
        "sources": [{**SRC_ST, "licence": attribution, "accessed_at": read_at}],
    }
    return {"type": "Feature", "geometry": None, "properties": props}


RELOCATION_METHOD = "orbit-2.86"                 # 2.30, departure as the move left it 2.55, unconfirmed stop 2.78, stale 2.86
RELOCATION_PREFIX = "orbit:relocation:"
RELOCATION_NOTE = ("Arithmetic on the last public element sets, at the last measured rate: not a forecast, and no "
                   "statement of why the satellite moves or where it is going.")


def owner_country(code: str | None) -> str | None:
    """A Space-Track or CelesTrak owner code as an ISO country, when the code stands for one state (stcat's table).
    CIS (Soviet Union or Russia) and joint owners give None."""
    states = stcat.COUNTRY_TO_STATE.get(code or "", ())
    return gcat.iso_country(states[0]) if len(states) == 1 else None


def _start(m: dict) -> dict | None:
    """The estimate a move's identity rests on: the first moving set's distance and rate, fixed once that set
    exists (the rate-change estimate needs a second set and would move the id)."""
    est = ((m.get("departure") or {}).get("estimated_start")) or []
    return est[0] if est else None


def _relocation_item(m: dict, generated: str, read_at: str, attribution: str, stopped: bool) -> dict | None:
    dep = m.get("departure") or {}
    start = _start(m)
    if not start:
        return None                          # no held stop in Orbit's sets: not a move this item can date
    new = m["newest"]
    t = lambda x: x[:16].replace("T", " ")
    role = m.get("role") or "listed"
    owner = m.get("owner") or "unknown owner"
    steps = {"move_began": {"estimated": start["t"], "basis": start["basis"],
                            "sets": [dep["last_held_set"], *start["sets"]]}}
    change = ("new", start["sets"][0])
    title_what = f"moving {m['direction']} at {abs(new['drift']):.2f} deg/day from {_lon(dep['lon'])}"
    parts = [f"{m['name']} (catalog {m['norad']}, owner {owner}, listed role on Orbit's GEO page: {role}) left its "
             f"stop at {_lon(dep['lon'])}. The move began about {start['t'][:10]} (estimated from the "
             f"{start['basis']}, assuming it sped up evenly from rest); its last held set is dated "
             f"{t(dep['last_held_set'])} UTC and its first moving set {t(start['sets'][0])} UTC."]
    brake = m.get("brake") or {}
    confirmed = not stopped or m["stop"].get("confirmed", True)
    if stopped and confirmed:
        stop = m["stop"]
        steps["stopped"] = {"at": stop["arrival"], "sets": stop["sets"]}
        change = ("ended", stop["arrival"])
        title_what = f"stopped at {_lon(stop['lon'])} after moving {m['direction']} from {_lon(dep['lon'])}"
        parts.append(f"It stopped at {_lon(stop['lon'])}: drift under 0.1 deg/day for 2 days or more, from the set "
                     f"dated {t(stop['arrival'])} UTC ({stop['sets']} sets so far).")
    elif stopped:                            # under the line, held for less than the stop rule's 2 days so far
        stop = m["stop"]
        steps["stopping"] = {"at": stop["arrival"], "sets": stop["sets"]}
        change = ("changed", stop["arrival"])
        title_what = (f"drift under 0.1 deg/day at {_lon(stop['lon'])} after moving {m['direction']} from "
                      f"{_lon(dep['lon'])}; stop not yet confirmed")
        n = stop["sets"]
        parts.append(f"From the set dated {t(stop['arrival'])} UTC its drift is under 0.1 deg/day, at "
                     f"{_lon(stop['lon'])} ({n} set{'s' if n != 1 else ''} so far). The stop rule needs 2 days of "
                     f"sets under that line, so the stop is not yet confirmed.")
    elif m.get("stale"):                     # orbit-2.86: a rate from an old set is never said in the present tense
        title_what = (f"last measured moving {m['direction']} at {abs(new['drift']):.2f} deg/day on {new['t'][:10]}, "
                      f"after leaving {_lon(dep['lon'])}; no newer public set")
    elif brake.get("state") in ("braking seen", "steady"):
        steps["braking"] = {"state": brake["state"], "at": brake["at"], "sets": brake.get("sets")}
        if brake["state"] == "steady":
            change = ("changed", brake["at"])
            title_what = f"braking while moving {m['direction']} from {_lon(dep['lon'])}"
        parts.append("Braking is seen: its drift fell between sets"
                     + ("; the stop projection from constant braking at the measured rate has held steady "
                        "(the GEO page shows it)." if brake["state"] == "steady"
                        else "; no steady stop projection yet."))
    if not stopped or not confirmed:
        parts.append(f"Newest set: {t(new['t'])} UTC, {new['age_h']:g} hours old at this build, at "
                     f"{_lon(new['lon'])} drifting {new['drift']:+.3f} deg/day."
                     + (" That set is too old to give a position now." if m.get("stale") else ""))
    parts.append(RELOCATION_NOTE + " " + attribution)
    ident = f"{RELOCATION_PREFIX}{m['norad']}:{start['t'][:10]}"
    props = {
        **_base(generated, "relocation"),
        "method_version": RELOCATION_METHOD,
        "id": ident,
        "subject_id": ident,                  # one move of one object, updated in place
        "event_start": _floor(start["t"], "day"),
        "event_time_precision": "day",
        **({"event_end": _floor(m["stop"]["arrival"], "day")} if stopped and confirmed else {}),
        **_change(change[0], change[1], generated),
        "title": f"GEO relocation: {m['name']} ({role}, {owner}): {title_what}",
        "summary": " ".join(parts),
        "data_as_of": new["t"],
        "countries": _countries(m.get("cc") or owner_country(m.get("owner"))),
        "requirement_ids": ["OR-PIR-1", "OR-EEI-1"],
        "coverage_fraction": 1.0,
        "precision_class": "none",
        "steps": steps,
        "measures": {"from_lon_deg": dep["lon"], "drift_deg_day": new["drift"], "newest_set_age_h": new["age_h"],
                     "newest_set_at": new["t"], "stale": bool(m.get("stale")),
                     "moving_sets": m.get("moving_sets"),
                     **({"stop_lon_deg": m["stop"]["lon"]} if stopped else {})},
        "link": object_url(m["norad"]),
        "visual": {"type": "table", "url": f"{SITE}/geo#movers"},
        "sources": [{**SRC_ST, "licence": attribution, "accessed_at": read_at}],
    }
    return {"type": "Feature", "geometry": None, "properties": props}


def relocation_features(tracker: dict, generated: str) -> list[dict]:
    """Relocation items from the GEO tracker's output (movers and arrivals); none when it failed."""
    if not tracker or "error" in tracker:
        return []
    read_at, attribution = tracker.get("at_utc") or generated, tracker.get("attribution") or ""
    out = [_relocation_item(m, generated, read_at, attribution, False) for m in tracker.get("movers") or []]
    out += [_relocation_item(m, generated, read_at, attribution, True) for m in tracker.get("arrived") or []]
    return [f for f in out if f]


def merge_relocations(feed_doc: dict, tracker: dict, owners: dict | None = None) -> dict:
    """The feed with this run's relocation items in place of any earlier ones. `owners` is {norad: ISO country} from
    GCAT; an object not in it takes its owner code's country (owner_country)."""
    if owners and tracker and "error" not in tracker:
        tracker = {**tracker, **{k: [{**m, "cc": m.get("cc") or owners.get(m["norad"])} for m in tracker.get(k) or []]
                                 for k in ("movers", "arrived")}}
    keep = [f for f in feed_doc.get("features") or []
            if not str((f.get("properties") or {}).get("id", "")).startswith(RELOCATION_PREFIX)]
    items = relocation_features(tracker, feed_doc["generated_at"])
    feed_doc["features"] = keep + items
    if items and "Space-Track" not in feed_doc.get("attribution", ""):
        feed_doc["attribution"] += (". Satellite element sets from Space-Track.org, United States Space Command "
                                    "(USSPACECOM), 18th Space Defense Squadron; relocation arithmetic is Orbit's own")
        feed_doc["licence"] += ("; Space-Track element sets redistributed under USSPACECOM's blanket approval for "
                                "basic SSA data, with citation")
    return order(feed_doc)


BELT_PREFIX = "orbit:belt-move:"
BELT_NOTE = ("Orbit's reading of public element sets by one rule for every payload near the belt (orbit-2.108). It is not a confirmed "
             "manoeuvre, a statement of intent or a warning.")


def _belt_item(e: dict, doc: dict, generated: str, cc: str | None) -> dict:
    new, stale = e["newest"], e["group"] == "unseen"
    said = e.get("statement")
    text = beltmoves.plain(e["text"])
    title = {"leaving": "raised", "moving": "moving along the belt", "arrived": "stopped", "height": "changed height",
             "unseen": "moving when last seen"}[e["group"]]
    parts = [f"{e['name']} (catalog {e['norad']}, owner {e.get('owner') or 'unknown'}): {text}",
             f"Newest set: {new['t'][:16].replace('T', ' ')} UTC, at {_lon(new['lon'])}, drifting {new['drift']:+.2f} deg/day, "
             f"{new['low']:+d} to {new['high']:+d} km from the belt's height."]
    if said:
        parts.append(f"{said['publisher']} said on {said['date']}: {said['says']}")
    props = {
        **_base(generated, "belt-move"), "id": e["id"], "subject_id": e["id"],
        "event_start": _floor(e["steps"][0]["from"], "day"), "event_time_precision": "day",
        **_change("changed", e["changed_at"], generated),
        "title": f"GEO belt: {e['name']} ({e.get('owner') or 'unknown owner'}) {title}",
        "summary": " ".join(parts + [BELT_NOTE + " " + doc["attribution"]]),
        "data_as_of": new["t"],
        "countries": _countries(cc or owner_country(e.get("owner"))),
        "requirement_ids": ["OR-PIR-1", "OR-EEI-1"],
        "coverage_fraction": 1.0, "precision_class": "none",
        "measures": {"group": e["group"], "new": e["new"], "stale": stale, "steps": len(e["steps"]), "lon_deg": new["lon"],
                     "drift_deg_day": new["drift"], "low_km": new["low"], "high_km": new["high"], "newest_set_at": new["t"],
                     "newest_set_age_h": new["age_h"]},
        "link": object_url(e["norad"]), "visual": {"type": "table", "url": f"{SITE}/changes#moves"},
        "sources": [{**SRC_ST, "title": "GP element sets of objects near the geostationary belt", "licence": doc["attribution"],
                     "accessed_at": doc["at_utc"]}],
    }
    return {"type": "Feature", "geometry": None, "properties": props}


def merge_belt_moves(feed_doc: dict, moves: dict, owners: dict | None = None) -> dict:
    """The feed with this run's belt moves (orbit/beltmoves.py) in place of any earlier ones. A satellite that already has a
    relocation item or a listed orbit change gets no second item."""
    keep = [f for f in feed_doc.get("features") or [] if not f["properties"]["id"].startswith(BELT_PREFIX)]
    told = {f["properties"]["id"].split(":")[2] for f in keep if f["properties"]["id"].startswith((RELOCATION_PREFIX, "orbit:maneuver:"))}
    items = [_belt_item(e, moves, feed_doc["generated_at"], (owners or {}).get(e["norad"]))
             for e in moves.get("satellites") or [] if e["id"] and str(e["norad"]) not in told]
    feed_doc["features"] = keep + items
    if items and "Space-Track" not in feed_doc.get("attribution", ""):
        feed_doc["attribution"] += (". Satellite element sets from Space-Track.org, United States Space Command "
                                    "(USSPACECOM), 18th Space Defense Squadron; the reading of belt moves is Orbit's own")
        feed_doc["licence"] += ("; Space-Track element sets redistributed under USSPACECOM's blanket approval for "
                                "basic SSA data, with citation")
    return order(feed_doc)


# Each item's first source id and the collect lane that reads it. A lane that fails keeps its last good copy in the
# feed (from_previous), so readers need to know which source was really read on this run.
IMAGING_METHOD = "orbit-2.58"
IMAGING_MAX_AGE_HOURS = 72   # a lane file older than this (the lane read once a UTC day) gives no items
SRC_LANDSAT = {
    "id": "usgs-landsatlook-stac",
    "publisher": "U.S. Geological Survey",
    "title": "LandsatLook STAC server, collection landsat-c2l1 (Landsat Collection 2 Level-1 scenes)",
    "url": "https://landsatlook.usgs.gov/stac-server",
    "licence": "USGS public domain; credit U.S. Geological Survey",
    "grade": "A1",
    "independence_group": "usgs",
    "source_type": "registry",
}
SRC_CDSE = {
    "id": "cdse-stac",
    "publisher": "Copernicus Data Space Ecosystem (ESA)",
    "title": "Copernicus Data Space STAC catalogue, collections sentinel-2-l1c and sentinel-1-grd",
    "url": "https://stac.dataspace.copernicus.eu/v1/",
    "licence": "Legal Notice on the use of Copernicus Sentinel Data; credit Copernicus Sentinel data {year}",
    "grade": "A1",
    "independence_group": "esa-copernicus",
    "source_type": "registry",
}
IMAGING_SENSORS = (("landsat", "Landsat"), ("sentinel2", "Sentinel-2"), ("sentinel1", "Sentinel-1"))


def _scene_words(key: str, s: dict | None) -> str:
    """One catalogue's newest scene as the item states it: satellite, UTC time, and what the scene itself records."""
    if not s:
        return dict(IMAGING_SENSORS)[key] + ": none listed"
    plat = (s.get("platform") or "").replace("_", " ").title()          # LANDSAT_9, sentinel-2c: Landsat 9, Sentinel-2C
    when = (s.get("datetime") or "")[:16].replace("T", " ") + " UTC"
    extra = []
    if key == "sentinel1":
        extra += [x for x in (s.get("mode"), s.get("orbit_state")) if x]
    else:
        if s.get("cloud_cover") is not None:
            extra.append(f"scene cloud estimate {s['cloud_cover']:g}%")
        if key == "landsat" and s.get("sun_elevation") is not None and s["sun_elevation"] <= 0:
            extra.append("night")
    return f"{plat} {when}" + (f" ({', '.join(extra)})" if extra else "")


def _imaging_item(row: dict, doc: dict, generated: str) -> dict:
    read_at = doc["read_at"]
    today = generated[:10]
    lnext = (row.get("landsat") or {}).get("next") or {}
    due = [d for d in lnext.get("due") or [] if d["date"] >= today]
    if lnext.get("status") == "unknown":
        due_words = f"Landsat next due: unknown ({lnext.get('why', 'not given')})"
    elif due:
        due_words = "Landsat next due (USGS's nominal calendar): " + ", ".join(
            f"{d['date']} {d['platform']} path {d['wrs_path']}" for d in due[:4])
    else:
        due_words = "Landsat next due: no day on USGS's nominal calendar in the days read"
    last = {k: (row.get(k) or {}).get("last_acquired") for k, _ in IMAGING_SENSORS}
    times = sorted(s["datetime"] for s in last.values() if s and s.get("datetime"))
    newest = (times[-1][:19] + "Z") if times else None
    year = read_at[:4]
    props = {
        **_base(generated, "imaging", 36),
        "id": f"orbit:imaging:{row['id']}",
        "subject_id": f"orbit:imaging:{row['id']}",
        "event_start": newest or read_at,
        **_change("changed", newest, generated),
        "title": (f"{row['name']}: newest Landsat, Sentinel-2 and Sentinel-1 scenes listed"
                  + (f"; Landsat next due {due[0]['date']}" if due else "")),
        "summary": ("Newest scene each public catalogue lists over the place's point in the last "
                    f"{doc.get('lookback_days', 32)} days (read {read_at}): "
                    + "; ".join(_scene_words(k, last[k]) for k, _ in IMAGING_SENSORS)
                    + f". {due_words}. Sentinel planned dates are not given. These are USGS LandsatLook and "
                    "Copernicus Data Space catalogue listings only: they say nothing about imaging outside these "
                    "catalogues or by other satellites, a due day is a nominal calendar day, not a promise of a scene "
                    "or a clear sky, and nothing here says who asked for a scene or why. Not for planning."),
        "data_as_of": generated if _dt(read_at) > _dt(generated) else read_at,
        "countries": _countries(row.get("country")),
        **({"place_basis": "location"} if _countries(row.get("country")) else {}),
        "requirement_ids": ["OR-PIR-4"],
        "coverage_fraction": 1.0,
        "precision_class": "none",
        "method_version": IMAGING_METHOD,
        "measures": {
            **{f"{k}_scenes_listed": (row.get(k) or {}).get("scenes_listed", 0) for k, _ in IMAGING_SENSORS},
            **{f"{k}_last": (last[k] or {}).get("datetime") for k, _ in IMAGING_SENSORS},
            "landsat_next_status": lnext.get("status"),
            "landsat_next_due": due[0]["date"] if due else None,
        },
        "link": f"{SITE}/imaging",
        "visual": {"type": "table", "url": f"{SITE}/imaging"},
        "sources": [{**SRC_LANDSAT, "accessed_at": read_at},
                    {**SRC_CDSE, "licence": SRC_CDSE["licence"].format(year=year), "accessed_at": read_at}],
    }
    return {"type": "Feature", "geometry": None, "properties": props}


def imaging_features(doc: dict | None, generated: str) -> list[dict]:
    """One off-map item per place of the imaging lane's file (orbit-2.58), when the file was read in the last
    IMAGING_MAX_AGE_HOURS; an older file gives none, so stale due days never reach the feed."""
    if not doc or not doc.get("read_at") or not doc.get("places"):
        return []
    if _dt(generated) - _dt(doc["read_at"]) > timedelta(hours=IMAGING_MAX_AGE_HOURS):
        return []
    return [_imaging_item(row, doc, generated) for row in doc["places"]]


CONSTELLATION_READ_HOURS = 72   # counts from a GCAT copy read longer ago than this leave the feed


def constellation_features(snap: dict, generated: str) -> list[dict]:
    """One off-map item with the communications constellations' counts (orbit-2.92, orbit/constellations.py)."""
    block = snap.get("constellations") or {}
    own = constellations.item(block)
    if not own or _dt(generated) - _dt(block["read_at"]) > timedelta(hours=CONSTELLATION_READ_HOURS):
        return []
    at = min(block["read_at"], generated)   # a run stamps itself before it downloads GCAT; an item is never newer than its run
    owners = _countries(*(c.get("country") for c in block["constellations"]))
    return [{"type": "Feature", "geometry": None, "properties": {
        **_base(generated, "constellations"), "event_start": at, **_change("changed", at, generated),
        "data_as_of": at, "countries": owners, **({"place_basis": "named"} if owners else {}),
        "requirement_ids": ["OR-EEI-7"], "coverage_fraction": 1.0, "precision_class": "none", **own,
        "sources": [{**SRC_GCAT, "accessed_at": at}]}}]


SRC_IGS = {
    "id": "igs-brdc-gssc",
    "publisher": "International GNSS Service (IGS)",
    "title": "Merged broadcast navigation file of all systems (BRDC00IGS), from the IGS data centre at ESA's GSSC",
    "url": "https://igs.org/products-access/",
    "licence": "IGS terms of use, 5 August 2020: open, with attribution to IGS and its contributing organizations",
    "grade": "A2",
    "independence_group": "gnss-operators",
    "source_type": "registry",
}
SRC_IGS_META = {**SRC_IGS, "id": "igs-satellite-metadata", "title": "IGS satellite metadata file (igs_satellite_metadata.snx)",
                "url": navhealth.META_URL, "independence_group": "igs"}
NAVHEALTH_READ_HOURS = 96   # with no new day read for longer than this, its changes leave the feed


def navhealth_features(snap: dict, generated: str) -> list[dict]:
    """One off-map item per navigation satellite newly flagged unhealthy, no longer flagged, or on a reassigned
    broadcast number, in the newest two days read (orbit-2.96, orbit/navhealth.py)."""
    block = snap.get("navhealth") or {}
    if not block.get("read_at") or _dt(generated) - _dt(block["read_at"]) > timedelta(hours=NAVHEALTH_READ_HOURS):
        return []
    at, out = min(block["read_at"], generated), []   # a run stamps itself before it reads the file
    for own in navhealth.items(block):
        owners, change = _countries(own.pop("_country")), own.pop("_change")
        out.append({"type": "Feature", "geometry": None, "properties": {
            **_base(generated, "navhealth"), **_change("changed", own["event_start"], generated), "data_as_of": at,
            "countries": owners, **({"place_basis": "named"} if owners else {}), "requirement_ids": ["OR-PIR-5"],
            "coverage_fraction": 1.0, "precision_class": "none", **own,
            "sources": [{**(SRC_IGS_META if change == "reassigned" else SRC_IGS), "accessed_at": at}]}})
    return out


# Every source the update run's lanes read (orbit-2.91; before it, only the sources items name). The GEO region and what
# the catalog workflow reads are added after the GEO page is built (tools/orbit.py source-health, orbit/stbudget.py).
SOURCE_LANES = {"gcat-mcdowell": "catalog", "space-track": "maneuver", TIP_LANE: "decay", "usgs-landsatlook-stac": "imaging",
                "cdse-stac": "imaging", "usgs-landsat-calendar": "imaging", "swf-counterspace": "counterspace",
                "swf-rpo": "rpo", "celestrak-gp": "paths", "celestrak-gp-active": "sats", "celestrak-intelsat": "pmsets",
                "tic-noisefloor-swx": "swx", "igs-brdc-gssc": "navhealth", "igs-satellite-metadata": "navhealth",
                "uk-nspoc-monthly": "nspoc", "code-aiub-crx": "navburns",
                "noaa-ospo-messages": "planned"}
# Hours after which a source that still answers counts as late: its newest reading is older than two of its turns.
# The update run is due every six hours; the lanes read once a UTC day get 36, and GCAT, which republishes about daily
# at no fixed time, 72.
LATE_H = {"catalog": 72, "sats": 36, "imaging": 36, "navhealth": 48, "navburns": 36, "nspoc": 36}
LATE_DEFAULT_H = 13


def _http_time(stamp: str | None) -> str | None:
    try:
        return parsedate_to_datetime(stamp).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if stamp else None
    except (TypeError, ValueError):
        return None


def _source_data_time(snap: dict, src: str) -> str | None:
    """How new a source's own data are, where the source or its reading says so: GCAT's file date, the day a sheet was
    updated, the space weather file's own time, else when the element sets or messages were read."""
    def block(k):
        return snap.get(k) if isinstance(snap.get(k), dict) else {}
    if src == "gcat-mcdowell":
        stamp = ((((snap.get("lanes") or {}).get("catalog") or {}).get("last_modified")) or {}).get("satcat")
        return _http_time(stamp)
    if src in ("swf-counterspace", "swf-rpo"):
        day = block("counterspace" if src == "swf-counterspace" else "rpo").get("updated")
        return f"{day}T00:00:00Z" if day and len(day) == 10 else None
    if src == "uk-nspoc-monthly":   # when GOV.UK published the newest report read
        stamp = (block("nspoc").get("latest") or {}).get("published")
        return _dt(stamp).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if stamp else None
    if src == "tic-noisefloor-swx":
        return block("swx").get("generated")
    if src == "igs-brdc-gssc":
        return f"{block('navhealth')['day']}T23:59:59Z" if block("navhealth").get("day") else None
    if src == "igs-satellite-metadata":
        return _http_time((block("navhealth").get("metadata") or {}).get("last_modified"))
    if src == "code-aiub-crx":
        return _http_time((block("navburns").get("source") or {}).get("last_modified"))
    if src == "noaa-ospo-messages":
        return block("planned").get("read_at")
    key = {"space-track": "maneuvers", "celestrak-gp": "payload_sets", "celestrak-gp-active": "sats",
           "celestrak-intelsat": "intelsat_pm", "cdse-stac": "imaging", "usgs-landsatlook-stac": "imaging",
           "usgs-landsat-calendar": "imaging", TIP_LANE: "decay"}.get(src)
    return block(key).get("read_at") if key else None


def source_health(snap: dict, features: list | None = None) -> dict:
    """The feed's per-source `health` block (the doctrine kit's form, as Headwind's and Blackout's): one entry per
    source id the items carry (or the lane their first source names), from the snapshot's lane records. A source counts as read when last_ok equals
    checked_at and the state is up: its lane was fetched, or GCAT said its files had not changed (as
    archive._fresh). A failed lane (its items are the last good copy), an unconfigured one (off), one not run this
    time, or one carried from an earlier run (--only) is not read, so COP's ledger neither ends its items nor counts
    the kept copies as sightings (15 Nov 2026). States are the kit's health_state words (vocab/enums.json, feed
    contract revision 2.1): up, failing, never (off or never fetched), stale (fetched on an earlier run only)."""
    lanes = snap.get("lanes") or {}
    newest: dict[str, str] = {}
    for f in features or []:
        p = f["properties"]
        sid = p["sources"][0].get("lane") or p["sources"][0]["id"]
        newest[sid] = max(newest.get(sid, ""), min(p["data_as_of"], p["published_at"]))
    out = {}
    for src, lane in SOURCE_LANES.items():
        rec = lanes.get(lane)
        if not isinstance(rec, dict):
            continue  # a held or absent lane carries no items
        status = rec.get("status")
        read = status in ("ok", "unchanged") and not rec.get("from_previous")
        checked = ({"ok": rec.get("fetched_at"), "unchanged": rec.get("checked_at")}.get(status) if read else
                   {"off": rec.get("checked_at"), "failed": rec.get("failed_at")}.get(status)) or snap["generated_at"]
        if read:
            state = "up"
        elif status == "failed":
            state = "failing"
        else:
            state = "stale" if rec.get("fetched_at") and status != "off" else "never"
        read_at = rec.get("fetched_at")
        if state == "up" and read_at and _dt(snap["generated_at"]) - _dt(read_at) > timedelta(hours=LATE_H.get(lane, LATE_DEFAULT_H)):
            state = "late"   # still a read state to COP's ledger, so the lane's items are neither ended nor unseen
        detail = status or "unknown"
        if rec.get("from_previous"):
            detail += ", last good copy kept"
        if rec.get("error") or rec.get("reason"):
            detail += f": {(rec.get('error') or rec.get('reason'))[:200]}"
        elif rec.get("note"):
            detail += f": {rec['note'][:200]}"
        out[src] = {"state": state, "last_ok": checked if read else rec.get("fetched_at"), "checked_at": checked,
                    "last_error": (rec.get("error") or "")[:200] or None if status == "failed" else None,
                    "failures": int(rec.get("failures") or 0) if status == "failed" else 0,
                    "data_as_of": _source_data_time(snap, src) or newest.get(src), "read_at": read_at, "lane": lane,
                    "detail": detail}
    return out


def build_feed(snap: dict, imaging_doc: dict | None = None) -> dict:
    generated = snap["generated_at"]
    now = _dt(generated)
    cat_at = ((snap.get("lanes") or {}).get("catalog") or {}).get("fetched_at") or generated
    features = []

    launch_since = gcat.first_day(now.date(), LAUNCH_DAYS).isoformat()
    at_launch = (snap.get("swx") or {}).get("launches") or {}
    for x in snap.get("launches") or []:
        if x["date"] >= launch_since and (item := _launch_item(x, generated, cat_at, at_launch.get(x["launch_tag"]))):
            features.append(item)

    re_since = gcat.first_day(now.date(), REENTRY_DAYS).isoformat()
    rows = [r for r in snap.get("reentries") or [] if r["reentry_date"] >= re_since]
    if rows:
        features.append(_reentry_item(rows, generated, cat_at, re_since))
    for b in (snap.get("breakups") or [])[:10]:   # GCAT E and C, last 30 days (gcat.recent_breakups)
        features.append(_breakup_item(b, generated, cat_at, snap.get("baseline")))
    features += baseline_features(snap.get("baseline") or {}, generated, cat_at, snap.get("launches"), snap.get("reentries"))
    forecasts = reentry_forecast_features(snap, generated)
    features += forecasts
    features += constellation_features(snap, generated)
    nav = navhealth_features(snap, generated)
    features += nav

    changes = snap.get("catalog_changes") or {}
    # Change items stay in the feed for two days after the reading that found them.
    if changes.get("previous_reading_at") and now - _dt(cat_at) <= timedelta(days=2):
        for g in (changes.get("late_groups") or [])[:10]:
            features.append(_late_item(g, generated, cat_at, changes["previous_reading_at"]))
        if changes.get("owner_changes"):
            features.append(_owner_item(changes["owner_changes"], generated, cat_at, changes["previous_reading_at"]))

    man = snap.get("maneuvers") or {}
    events = man.get("events") or []
    for e, eid in zip(events, maneuver.event_ids(events)):  # the card's own list: 30 days, above the reporting floor
        features.append(_maneuver_item(e, generated, man.get("read_at") or generated, man["attribution"], eid))
    credit = (". Satellite element sets from Space-Track.org, United States Space Command (USSPACECOM), 18th Space "
              "Defense Squadron; orbit-change analysis is Orbit's own" if man.get("events") else "")  # disclaimer section 4
    if forecasts:
        credit += (". Reentry predictions: Space-Track.org TIP messages, United States Space Command (USSPACECOM), 18th "
                   "Space Defense Squadron, quoted as issued")
    kp_used = {src for f in features if (m := f["properties"].get("measures") or {})
               for src in (m.get("kp_source"), (m.get("storm") or {}).get("kp_source")) if src}
    if "noaa-swpc" in kp_used:
        credit += ". Planetary Kp index: NOAA Space Weather Prediction Center, read from Noisefloor"
    if "gfz-kp" in kp_used:
        credit += (". Kp where NOAA's is not held: GFZ Helmholtz Centre for Geosciences, Matzka et al., 2021, "
                   "https://doi.org/10.1029/2020SW002641, CC BY 4.0, read from Noisefloor")
    if nav:
        credit += f". {navhealth.CITATION}"
    imaged = imaging_features(imaging_doc, generated)
    features += imaged
    if imaged:
        credit += (". Scene listings: U.S. Geological Survey (Landsat); Copernicus Sentinel data "
                   + imaging_doc["read_at"][:4])

    return order({
        "type": "FeatureCollection",
        "contract": CONTRACT,
        "contract_rev": "2.2",
        "kit": KIT_VERSION,
        "program": "orbit",
        "generated_at": generated,
        "method_version": METHOD,
        "licence": "GCAT data CC BY 4.0 (J. McDowell, planet4589.org/space/gcat)" + (
                       "; Space-Track element sets redistributed under USSPACECOM's blanket approval for basic SSA "
                       "data, with citation" if man.get("events") else "") + (
                       "; Space-Track reentry predictions redistributed under the same approval, with citation"
                       if forecasts and man.get("events") else
                       "; Space-Track reentry predictions redistributed under USSPACECOM's blanket approval for basic "
                       "SSA data, with citation" if forecasts else "") + (
                       "; Landsat scene listings USGS public domain; Sentinel scene listings under the Legal Notice "
                       "on the use of Copernicus Sentinel Data" if imaged else ""),
        "attribution": "Orbit, The Intelligence Company. Data from GCAT (J. McDowell, planet4589.org/space/gcat)" + credit,
        "language_key": LANGUAGE_KEY,
        "health": source_health(snap, features),
        "features": features,
    })

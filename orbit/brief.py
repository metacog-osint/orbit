"""The brief files (orbit-2.90): everything Orbit holds about the last 1, 7 or 30 days, one row per thing, ready to cite.

Built from the snapshot, the daily archive, the GEO page's tracker and the neighbours file: no request. A row is
  {"id", "kind", "status", "at", "text", "numbers", "countries", "regions", "object", "link", "source", "credit", "as_of"}
`text` is a sentence that stands on its own, with UTC dates. `status` is "new" (it happened in the period, or Orbit first saw it
then: `late` says so) or "standing" (it began before the period and is still listed). `regions` gives each region with the
fact that put the row there (REGION_RULE). Ids are the feed's where the feed has the item. Observations, plus USSPACECOM's
reentry predictions quoted as such: no probability of Orbit's own, no judgment of why. Rules: doctrine/method.md, orbit-2.90.
"""
from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

from orbit import archive, beltmoves, constellations, feed, gcat, lead, maneuver, names, tip

SCHEMA = "orbit-brief/1"
METHOD = "orbit-2.111"
PERIODS = {"1d": 1, "7d": 7, "30d": 30}
PERIOD_RULE = ("1 day is the 24 hours before `to`. 7 and 30 days are that many UTC dates, the date of `to` the last of them and "
               "so far incomplete: the same dates as the 30-day counts when GCAT's file was read that day.")
SHOW = 3                 # names given in a sentence before "and N more"
SITE = feed.SITE
KINDS = ("breakup", "geo-move", "orbit-change", "correction", "launch", "neighbours", "reentry", "reentry-forecast", "constellation",
         "count")
READING = {
    "breakup": "GCAT's record of an object that exploded or collided in orbit. GCAT dates some of them weeks late.",
    "geo-move": "A satellite that moved along or off the geostationary belt, by its public element sets: one with a listed role on the "
                "GEO page that is drifting or newly stopped, or any payload whose height changed by 8 km or more and stayed changed. "
                "No statement of where it is going or why.",
    "orbit-change": "A change in a watched object's published element sets. Not a confirmed manoeuvre, an intent or a warning.",
    "correction": "A listed orbit change that later element sets, or a changed rule, no longer support.",
    "launch": "What GCAT has cataloged from the launch so far. The count can grow for weeks.",
    "neighbours": "New payloads whose orbital plane and height match active satellites of other owners. Not a purpose or an intent.",
    "reentry": "Reentries GCAT has dated. GCAT gives no place.",
    "reentry-forecast": "USSPACECOM's prediction, quoted. Not an observed reentry, and no place can be given.",
    "constellation": "Communications satellites by GCAT's status letter, one analyst's reading of each orbit and not an operator's "
                     "statement of service. Working is every satellite in orbit that is neither failed nor in a graveyard orbit; "
                     "retiring is lowering to reentry.",
    "count": "GCAT's count for the last 30 days against the 24 windows of 30 days before it. The same in every file.",
}
REGION_RULE = ("A row is filed under a region by a fact it states: the owner's country, the launch site's country, or the longitude "
               "a geostationary satellite was measured at. `by` names which. Longitude bands overlap, and say what lies "
               "below the satellite on the map, not what it covers, serves or is for. A row with no owner country, site or longitude has no region.")
REGIONS = {
    "americas": {"name": "The Americas", "longitude": [-170, -30], "countries": (
        "AG AI AR AW BB BL BM BO BR BS BZ CA CL CO CR CU CW DM DO EC FK GD GF GL GP GT GY HN HT JM KN KY LC MF MQ MS MX NI PA PE PM "
        "PR PY SR SV SX TC TT US UY VC VE VG VI").split()},
    "europe-russia": {"name": "Europe and Russia", "longitude": [-30, 60], "countries": (
        "AD AL AM AT AX AZ BA BE BG BY CH CY CZ DE DK EE ES FI FO FR GB GE GG GI GR HR HU IE IM IS IT JE KG KZ LI LT LU LV MC MD ME "
        "MK MT NL NO PL PT RO RS RU SE SI SJ SK SM TJ TM TR UA UZ VA XK").split()},
    "middle-east": {"name": "Middle East", "longitude": [25, 65], "countries": (
        "AE BH EG IL IQ IR JO KW LB OM PS QA SA SY YE").split()},
    "africa": {"name": "Africa", "longitude": [-20, 55], "countries": (
        "AO BF BI BJ BW CD CF CG CI CM CV DJ DZ EH ER ET GA GH GM GN GQ GW KE KM LR LS LY MA MG ML MR MU MW MZ NA NE NG RE RW SC SD "
        "SH SL SN SO SS ST SZ TD TG TN TZ UG YT ZA ZM ZW").split()},
    "indo-pacific": {"name": "Indo-Pacific", "longitude": [60, 190], "countries": (
        "AF AS AU BD BN BT CC CK CN CX FJ FM GU HK ID IN IO JP KH KI KP KR LA LK MH MM MN MO MP MV MY NC NF NP NR NU NZ PF PG PH PK "
        "PN PW SB SG TH TK TL TO TV TW UM VN VU WF WS").split()},
}
REGION_OF = {cc: key for key, r in REGIONS.items() for cc in r["countries"]}
CONSTELLATIONS = {"starlink": "Starlink", "oneweb": "OneWeb", "kuiper": "Amazon Leo", "guowang": "Guowang", "qianfan": "Qianfan",
                  "iridium": "Iridium"}
GCAT_CREDIT = "GCAT (J. McDowell, planet4589.org/space/gcat), CC BY 4.0"
DOMINANT = {"in-track": "along its track", "cross-track": "a plane change", "eccentricity": "orbit shape"}


def dt(iso: str) -> datetime:
    return datetime.fromisoformat(iso.replace("Z", "+00:00") if len(iso) > 10 else iso + "T00:00:00+00:00").astimezone(timezone.utc)


def _iso(t: datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def day(iso: str) -> str:
    t = dt(iso)
    return f"{t.day} {t:%b %Y}"


@lru_cache(1)
def _countries() -> dict[str, str]:
    path = Path(__file__).resolve().parents[1] / "doctrine" / "kit" / "geo" / "countries.json"
    out = {c["cc"]: c["name"] for c in json.loads(path.read_text(encoding="utf-8"))["countries"]}
    return {**out, "US": "the United States", "GB": "the United Kingdom", "AE": "the United Arab Emirates", "NL": "the Netherlands",
            "PH": "the Philippines"}


def country(cc: str | None, code: str | None = None) -> str:
    if code == "SU":
        return "the Soviet Union"
    return _countries().get(cc or "") or (f"owner {code}" if code else "an owner not given")


def _n(n: int, one: str, many: str | None = None) -> str:
    return f"{n} {one if n == 1 else many or one + 's'}"


def _and(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1] if items else ""


def _named(items: list[str]) -> str:
    more = len(items) - SHOW
    return ", ".join(items[:SHOW]) + f" and {more} more" if more > 0 else _and(items)


def _lon(x: float) -> str:
    x = (x + 180) % 360 - 180
    return f"{abs(x):.2f} {'E' if x >= 0 else 'W'}"


def over(lon: float) -> list[str]:
    """The regions whose longitudes hold this one, in degrees east."""
    return [k for k, r in REGIONS.items() if any(r["longitude"][0] <= x <= r["longitude"][1] for x in (lon, lon + 360, lon - 360))]


def _regions(owners=(), site: str | None = None, lon: float | None = None, when: str = "") -> list[dict]:
    out = [{"region": k, "by": "owner"} for k in dict.fromkeys(REGION_OF[c] for c in owners if c in REGION_OF)]
    if site in REGION_OF:
        out.append({"region": REGION_OF[site], "by": "launch site"})
    if lon is not None:
        out += [{"region": k, "by": f"longitude {_lon(lon)}{when}"} for k in over(lon)]
    return out


def _by(rows: list[dict]) -> dict[str, int]:
    """Counts by owner country, or by GCAT's owner code where that is no single country, most first."""
    return dict(Counter(r.get("country") or r.get("state") or "?" for r in rows).most_common())


def _owned(by: dict[str, int]) -> str:
    return _and([f"{n} for {country(k, k)}" for k, n in by.items()])


class _Brief:
    def __init__(self, snap, arc, key, movers, neigh, as_of):
        self.snap, self.arc, self.movers, self.neigh = snap, arc or {}, movers, neigh or {}
        self.past = bool(as_of and as_of < snap["generated_at"])       # a back-test: only what is dated by then
        self.at = as_of if self.past else snap["generated_at"]
        self.now = dt(self.at)
        self.since = self.now - timedelta(days=1) if PERIODS[key] == 1 else dt(gcat.first_day(self.now.date(), PERIODS[key]).isoformat())
        self.seen = archive.first_seen(arc)
        self.rows, self.gaps, self.sources = [], [], {}
        self.lanes = snap.get("lanes") or {}

    def inside(self, iso: str | None) -> bool:
        """In the period. A day with no time counts from the period's first day."""
        if not iso:
            return False
        t = dt(iso)
        return (t.date() >= self.since.date() if len(iso) == 10 else t >= self.since) and t <= self.now

    def news(self, happened: str, series: str, key: str) -> dict | None:
        """{"status", "late"?} for something dated: it happened in the period, or Orbit first saw it then."""
        if dt(happened) > self.now:
            return None
        if self.inside(happened):
            return {"status": "new"}
        return {"status": "new", "late": True} if self.inside(self.seen[series].get(key)) else None

    def source(self, sid, publisher, url, credit, lane, as_of):
        rec = self.lanes.get(lane) or {}
        ok = rec.get("status") in ("ok", "unchanged") and not rec.get("from_previous")
        self.sources[sid] = {"publisher": publisher, "url": url, "credit": credit, "lane": lane, "data_as_of": as_of,
                             "state": "read" if ok else "not read this run", "age_h": round((dt(self.snap["generated_at"]) - dt(as_of))
                             .total_seconds() / 3600, 1) if as_of else None}

    def add(self, rid, kind, state, at, text, numbers, link, sid, countries=(), regions=(), obj=None, **more):
        src = self.sources[sid]
        self.rows.append({"id": rid, "kind": kind, **state, "at": at, "text": text, "numbers": numbers,
                          "countries": list(dict.fromkeys(c for c in countries if c)), "regions": list(regions), "object": obj, "link": link,
                          "source": sid, "credit": src["credit"], "as_of": more.pop("as_of", None) or src["data_as_of"] or self.at, **more})

    # --- rows -----------------------------------------------------------------------------------------------------
    def launches(self):
        empty = []
        for x in self.snap.get("launches") or []:
            tag, when, pls, n = x["launch_tag"], x.get("time") or x["date"], x.get("payloads") or [], x["payloads_cataloged"]
            state = self.news(when, "launch", tag)
            if not state:
                continue
            by = _by(pls)
            rocket, site = f"{x['vehicle']} launch from {x['site']['name']}", x["site"].get("country") or ("GF" if x.get("site_code") == "CSG" else None)
            fleet = CONSTELLATIONS.get(feed.constellation(pls[0]["name"], "payload")) if pls else None
            mission = f", mission {x['mission']}" if x.get("mission") else ""
            mission += f" ({fleet})" if fleet and fleet not in mission else ""
            head = f"{day(when)}: {rocket}{mission}"
            if x["outcome"] != "success":
                text = f"{head}: GCAT records the outcome as {x['outcome']}, with {_n(n, 'payload')} cataloged."
            elif not n:
                empty.append(tag)
                text = f"{head}: GCAT has no payload cataloged from it yet."
            else:
                owned = _owned(by) if len(pls) == n else f"{_owned(by)} among the first {len(pls)} listed"
                whose = f" for {country(next(iter(by)), next(iter(by)))} cataloged in orbit" if len(by) == 1 else f" cataloged in orbit ({owned})"
                text = f"{head}: {_n(n, 'payload')}{whose}: {_named([p['name'] for p in pls])}."
            if state.get("late"):
                text = text[:-1] + ". GCAT first listed it in this period."
            link = (feed.object_url(pls[0].get("norad"), pls[0]["jcat"]) if n == 1 and pls else None) or f"{SITE}/launches#launch-{tag}"
            ccs = [p.get("country") for p in pls]
            self.add(f"orbit:launch:{tag.lower()}", "launch", state, when, text,
                     {"launch_tag": tag, "payloads": n, "payloads_by_owner": by, "outcome": x["outcome"], "vehicle": x["vehicle"],
                      "mission": x.get("mission") or None, "constellation": fleet, "names": [p["name"] for p in pls]}, link, "gcat", ccs, _regions(ccs, site))
        if empty:
            self.gaps.append(f"GCAT has no payload cataloged yet from {_n(len(empty), 'launch', 'launches')} in this period: {', '.join(empty)}.")

    def reentries(self):
        groups: dict[str, list] = {}
        for r in self.snap.get("reentries") or []:
            when = r.get("reentry_time") or r["reentry_date"]
            state = self.news(when, "reentry", r["jcat"])
            if not state:
                continue
            con = feed.constellation(r["name"], r["type"])
            if con or r["type"] != "payload":
                groups.setdefault(con or "other", []).append({**r, "when": when})
                continue
            who, about = country(r.get("country"), r.get("state")), "about " if r.get("reentry_uncertain") else ""
            self.add(f"orbit:brief:reentry:{r.get('norad') or r['jcat']}", "reentry", state, when,
                     f"{r['name']}, a payload of {who} launched {day(r['launch_date'])}, reentered {about}{day(when)}."
                     if r.get("launch_date") else f"{r['name']}, a payload of {who}, reentered {about}{day(when)}.",
                     {"objects": 1, "launch_tag": r.get("launch_tag"), "time_uncertain": bool(r.get("reentry_uncertain"))},
                     feed.object_url(r.get("norad"), r["jcat"]), "gcat", [r.get("country")], _regions([r.get("country")]),
                     {"norad": r.get("norad") or None, "name": r["name"]})
        for key, rs in groups.items():
            by, types, last = _by(rs), dict(Counter(r["type"] for r in rs).most_common()), max(r["when"] for r in rs)
            start = min(r["when"] for r in rs)
            what = _and([_n(n, t, "debris objects" if t == "debris" else None) if t != "debris" or n > 1 else "1 debris object" for t, n in types.items()])
            label = "" if key == "other" else rs[0]["name"].split()[0] + " "
            first = f"{label}{what}" if not label else f"{len(rs)} {label}{'payload' if len(rs) == 1 else 'payloads'}"
            self.add(f"orbit:brief:reentries:{key}", "reentry", {"status": "new"}, last,
                     f"{first} reentered " + (f"on {day(last)}" if day(start) == day(last) else f"between {day(start)} and {day(last)}")
                     + f" ({_owned(by)}).",
                     {"objects": len(rs), "by_type": types, "by_owner": by}, f"{SITE}/reentries#reentries", "gcat",
                     [r.get("country") for r in rs], _regions([r.get("country") for r in rs]))

    def forecasts(self):
        if self.past:
            self.gaps.append("Reentry predictions are not rebuilt for a past date.")
            return
        first = {}
        for d in (self.arc.get("days") or {}).values():
            for m in d.get("tip") or []:
                first[m[0]] = min(first.get(m[0], m[1]), m[1])
        groups: dict[str, list] = {}
        for f in feed.reentry_forecast_features(self.snap, self.at):
            p, m = f["properties"], f["properties"]["measures"]
            new = {"status": "new" if self.inside(min(first.get(m["norad"], m["message_at"]), m["message_at"])) else "standing"}
            if m["constellation"] and not m["high_interest"]:
                groups.setdefault(m["constellation"], []).append((p, m, new))
                continue
            cc, half = (p["countries"] or [None])[0], f", give or take {feed._span(m['window_min'])}" if m["window_min"] else ""
            t = dt(m["predicted_at"])
            self.add(p["id"], "reentry-forecast", new, m["predicted_at"],
                     f"{m['object_name'] or 'NORAD ' + str(m['norad'])}, a {m['object_type'] or 'tracked object'} of {country(cc, m['owner_state'])}, is predicted by USSPACECOM to "
                     f"reenter {day(m['predicted_at'])} at {t:%H:%M} UTC{half}"
                     + ("; USSPACECOM flags it as high interest." if m["high_interest"] else "."),
                     {"objects": 1, "observed": False, "predicted_at": m["predicted_at"], "window_min": m["window_min"],
                      "high_interest": m["high_interest"]}, p["link"], "space-track-tip", [cc], _regions([cc]),
                     {"norad": m["norad"], "name": m["object_name"]}, as_of=m["message_at"])
        for key, rs in groups.items():
            ts, ccs = sorted(m["predicted_at"] for _, m, _ in rs), [c for p, _, _ in rs for c in p["countries"]]
            label = (rs[0][1]["object_name"] or key).split()[0]
            self.add(f"orbit:brief:reentry-forecasts:{key}", "reentry-forecast",
                     {"status": "new" if any(s["status"] == "new" for *_, s in rs) else "standing"}, ts[0],
                     f"{len(rs)} {label} {'payload is' if len(rs) == 1 else 'payloads are'} predicted by USSPACECOM to reenter "
                     + (f"on {day(ts[0])}." if day(ts[0]) == day(ts[-1]) else f"between {day(ts[0])} and {day(ts[-1])}."),
                     {"objects": len(rs), "observed": False, "first_predicted_at": ts[0], "last_predicted_at": ts[-1]}, f"{SITE}/reentries#decay",
                     "space-track-tip", ccs, _regions(ccs), as_of=max(m["message_at"] for _, m, _ in rs))

    def _changes(self) -> list[tuple[str, dict]]:
        """(id, change) as listed at self.at: this run's events, or for a past time the archive's last day by then."""
        if not self.past:
            ev = (self.snap.get("maneuvers") or {}).get("events") or []
            return list(zip(maneuver.event_ids(ev), ev))
        days = [d for d in sorted(self.arc.get("days") or {}) if d <= self.at[:10] and "maneuver" in self.arc["days"][d]]
        listed = self.arc["days"][days[-1]]["maneuver"]["listed"] if days else {}
        return [(f"orbit:maneuver:{k}", {**e, "cc": e.get("country"), "past_kind": e.get("notable")}) for k, e in listed.items()
                if (e.get("listed_at") or "") <= self.at]

    def changes(self):
        first = {}
        for d, rec in sorted((self.arc.get("days") or {}).items()):
            for k, e in ((rec.get("maneuver") or {}).get("listed") or {}).items():
                first.setdefault(f"orbit:maneuver:{k}", e.get("listed_at") or d)
        for rid, e in self._changes():
            recent, listed = self.inside(e["to"]), first.get(rid)
            late = not recent and listed and dt(listed) >= self.since and listed > min(first.values())
            state = {"status": "new"} if recent else {"status": "new", "late": True} if late else {"status": "standing"}
            g, cc = e.get("geo") or {}, e.get("cc")
            who = names.label(e.get("gcat_name") or e["name"], e.get("names"))
            kind = g.get("kind") or e.get("past_kind")
            did = {"started drifting": "started drifting along the geostationary belt", "stopped drifting": "stopped drifting along the geostationary belt",
                   "drift rate changed": "changed its drift rate along the geostationary belt"}.get(kind, "changed its orbit")
            place = (f", from {_lon(g['lon_before'])} to {_lon(g['lon_after'])}, drift {g['drift_before']:+.2f} to {g['drift_after']:+.2f} deg/day"
                     if g and kind in ("started drifting", "drift rate changed") else f" at {_lon(g['lon_after'])}" if g else "")
            text = (f"{who} ({country(cc, e.get('state'))}, {e['regime'] or 'orbit class not given'}) {did}{place}: about {e['dv_ms']:.3g} m/s, mostly "
                    f"{DOMINANT.get(e['dominant'], e['dominant'])}, in element sets from {day(e['from'])} to {day(e['to'])}.")
            r = e.get("reverses")
            if r:
                text += " This nearly reverses the change listed for " + " to ".join(dict.fromkeys((day(r["from"]), day(r["to"])))) + "."
            if late:
                text += f" Orbit first listed it on {day(listed)}."
            lon = g.get("lon_after")
            self.add(rid, "orbit-change", state, e["to"], text,
                     {"dv_ms": e["dv_ms"], "direction": e["dominant"], "from": e["from"], "to": e["to"], "notable": bool(e.get("notable")),
                      **({"lon_deg": lon, "drift_deg_day": g["drift_after"]} if g else {}), "first_listed": listed},
                     feed.object_url(e["norad"]), "space-track", [cc], _regions([cc], lon=lon, when=f" on {day(e['to'])}"),
                     {"norad": e["norad"], "name": e.get("gcat_name") or e["name"]}, as_of=e["to"])
        for x in (self.snap.get("corrections") or {}).get("items") or []:
            if x["outcome"] != "withdrawn" or not self.inside(x["last_listed"]):
                continue                                               # a re-dated change is still listed, so nothing to retract
            self.add(f"orbit:brief:correction:{x['id'].split(':', 2)[2]}", "correction", {"status": "new"}, x["last_listed"],
                     f"Correction: the {x['dv_ms']:.3g} m/s change of {x['name']} listed for {day(x['from'])} was withdrawn from Orbit's list on or after {day(x['last_listed'])}.",
                     {"dv_ms": x["dv_ms"], "outcome": x["outcome"], "withdrawn_id": x["id"]}, f"{SITE}/changes#corrections", "space-track",
                     [x.get("country")], _regions([x.get("country")]), {"norad": x["norad"], "name": x["name"]})

    def geo(self, owners):
        t = self.movers
        if not t or "error" in t:
            self.gaps.append("GEO moves are not in this file: the GEO page's tracker " + ("is not rebuilt for a past date." if self.past
                             else "was not read on this run."))
            return
        self.source("geo-tracker", "Space-Track.org (USSPACECOM), tracked by Orbit", f"{SITE}/geo#movers", t.get("attribution") or maneuver.ATTRIBUTION,
                    "maneuver", _iso(dt(t["at_utc"])) if t.get("at_utc") else None)
        stale = []
        for m, stopped in [(m, False) for m in t.get("movers") or []] + [(m, True) for m in t.get("arrived") or []]:
            new, start, stop = m["newest"], feed._start(m), m.get("stop") or {}
            cc = m.get("cc") or (owners or {}).get(m["norad"]) or feed.owner_country(m.get("owner"))
            head = f"{m['name']} ({country(cc, m.get('owner'))}, listed role: {m.get('role') or 'listed'})"
            left = f" It left {_lon(m['departure']['lon'])} about {day(start['t'])}." if start else " Orbit's sets hold no stop that it left."
            lon, when = new["lon"], f" on {day(new['t'])}"
            if stopped:
                lon, when = stop["lon"], f" on {day(stop['arrival'])}"
                text = (f"{head} " + ("stopped" if stop.get("confirmed", True) else "fell under 0.1 deg/day, not yet confirmed as a stop,")
                        + f" at {_lon(lon)} by its set of {day(stop['arrival'])}.{left}")
            elif m.get("stale"):
                stale.append(m["name"])
                text = (f"{head} was last measured drifting {m['direction']} at {abs(new['drift']):.2f} deg/day on {day(new['t'])}, at {_lon(lon)}; no newer "
                        f"public element set.{left}")
                lon = None
            else:
                text = f"{head} is drifting {m['direction']} at {abs(new['drift']):.2f} deg/day, at {_lon(lon)} in its set of {day(new['t'])}.{left}"
            fresh = self.inside(stop.get("arrival")) if stopped else bool(start and self.inside(_iso(dt(start["t"]))))
            rid = f"{feed.RELOCATION_PREFIX}{m['norad']}:{start['t'][:10]}" if start else f"orbit:brief:drift:{m['norad']}"
            self.add(rid, "geo-move", {"status": "new" if fresh else "standing"}, _iso(dt(stop["arrival"] if stopped else new["t"])), text,
                     {"lon_deg": stop["lon"] if stopped else new["lon"], "drift_deg_day": new["drift"], "stopped": stopped, "stale": bool(m.get("stale")),
                      "newest_set_at": new["t"], "newest_set_age_h": new["age_h"]}, feed.object_url(m["norad"]), "geo-tracker", [cc],
                     _regions([cc], lon=lon, when=when), {"norad": m["norad"], "name": m["name"]}, as_of=new["t"])
        if stale:
            self.gaps.append(f"No public element set for more than 3 days, so no position now: {_and(stale)}.")

    def belt(self, moves, owners):
        """Payloads that moved along or off the belt in the period (orbit-2.108), less those the tracker or the listed changes already
        tell. A change is new by its own set or by the set that confirmed it."""
        if self.past or not moves or "error" in moves:
            self.gaps.append("Moves across the whole belt are not in this file: they are " + ("not rebuilt for a past date." if self.past
                             else "worked out later in the run, or were not on this one."))
            return
        self.source("geo-belt", "Space-Track.org (USSPACECOM), analysed by Orbit", f"{SITE}/changes#moves", moves["attribution"], "maneuver",
                    moves["at_utc"])
        told = {(r.get("object") or {}).get("norad") for r in self.rows if r["kind"] in ("geo-move", "orbit-change")}
        for e in moves["satellites"]:
            if not e["id"] or e["norad"] in told or not (self.inside(e["changed_at"]) or self.inside(e["confirmed_at"])):
                continue
            new, said, cc = e["newest"], e.get("statement"), (owners or {}).get(e["norad"]) or feed.owner_country(e.get("owner"))
            stale = e["group"] == "unseen"
            text = f"{e['name']} ({country(cc, e.get('owner'))}): {beltmoves.plain(e['text'])}"
            if said:
                text += f" {said['publisher']} said on {day(said['date'])}: {said['says']}"
            self.add(e["id"], "geo-move", {"status": "new"}, e["changed_at"], text,
                     {"lon_deg": new["lon"], "drift_deg_day": new["drift"], "stopped": e["group"] == "arrived", "stale": stale, "group": e["group"],
                      "low_km": new["low"], "high_km": new["high"], "newest_set_at": new["t"], "newest_set_age_h": new["age_h"]},
                     feed.object_url(e["norad"]), "geo-belt", [cc],
                     _regions([cc], lon=None if stale else new["lon"], when=f" on {day(new['t'])}"), {"norad": e["norad"], "name": e["name"]},
                     as_of=new["t"])

    def neighbours(self):
        objs = self.neigh.get("objects") or {}
        for x in [] if self.past else self.snap.get("launches") or []:
            if not self.news(x.get("time") or x["date"], "launch", x["launch_tag"]):
                continue
            best = None
            for p in x.get("payloads") or []:
                o = objs.get(str(p.get("norad")))
                other = [g for g in (o or {}).get("groups") or [] if g.get("cc") and p.get("country") and g["cc"] != p["country"]]
                n = sum(g["count"] for g in other)
                if n and (best is None or n > best[1]):
                    best = (p, n, o, other)
            if best:
                p, n, o, other = best
                by = Counter()
                for g in other:
                    by[g["cc"]] += g["count"]
                self.add(f"orbit:brief:neighbours:{x['launch_tag'].lower()}", "neighbours", {"status": "new"}, x.get("time") or x["date"],
                         f"{p['name']} ({country(p['country'])}, launch {x['launch_tag']}) shares its orbital plane and height with "
                         f"{_n(n, 'active satellite')} of other owners ({_and([f'{country(c)} {k}' for c, k in by.most_common(5)])}); its plane holds {o['in_plane']} in all.",
                         {"neighbours_other_owners": n, "by_owner": dict(by.most_common()), "in_plane": o["in_plane"], "launch_tag": x["launch_tag"]},
                         feed.object_url(p.get("norad"), p["jcat"]), "celestrak", [p["country"]], _regions([p["country"]]),
                         {"norad": p.get("norad"), "name": p["name"]})

    def breakups(self):
        for b in self.snap.get("breakups") or []:
            state = self.news(b["breakup_date"], "breakup", b["jcat"])
            if state:
                what = "collided" if b["status"] == "C" else "broke up"
                self.add(f"orbit:breakup:{b['jcat']}", "breakup", state, b["breakup_date"],
                         f"{b['name']} ({country(b.get('country'), b.get('state'))}, {b['type']}) {what} in orbit on {day(b['breakup_date'])}, by GCAT's date.",
                         {"objects": 1, "gcat_status": b["status"]}, feed.object_url(b.get("norad"), b["jcat"]), "gcat", [b.get("country")],
                         _regions([b.get("country")]), {"norad": b.get("norad"), "name": b["name"]})

    def counts(self):
        base = self.snap.get("baseline") or {}
        if self.past or not base.get("recent"):
            self.gaps.append("Counts against their usual range are not in this file" + (": they are not rebuilt for a past date." if self.past else "."))
            return
        noun = {"launches_all": "orbital launch attempts", "launches_by_country": "orbital launch attempts by launchers of {}",
                "payloads_by_owner": "payloads launched for {}", "reentries_all": "reentries", "reentries_by_owner": "reentries of objects of {}",
                "breakups_all": "breakups or collisions in orbit"}
        end = base["recent"][1]
        for series, words in noun.items():
            for r in base.get(series) or []:
                out = r["position"] != "within"
                cc = r.get("country") if "{}" in words else None
                if "{}" in words and (r.get("state") or cc) not in ("US", "CN", "RU") and not (out and r["recent"] >= 3):
                    continue
                self.add(f"orbit:brief:count:{series}:{str(r['key']).lower()}", "count", {"status": "standing"}, end,
                         f"{r['recent']} {words.format(country(cc, r.get('state')))} in the 30 days to {day(end)}, "
                         + (f"{r['position']} the range of the 24 windows before" if out else "inside the range of the 24 windows before")
                         + f" ({r['prior_min']} to {r['prior_max']}, middle {r['prior_median']:g}).",
                         {"recent": r["recent"], "prior_min": r["prior_min"], "prior_max": r["prior_max"], "prior_median": r["prior_median"],
                          "outside_range": out}, f"{SITE}/catalog#baseline", "gcat", [cc], _regions([cc]))

    def constellations(self, key):
        if self.past:
            self.gaps.append("Constellation counts are not rebuilt for a past date.")
            return
        block = self.snap.get("constellations") or {}
        if not block.get("constellations"):
            self.gaps.append("Communications constellation counts are not in this file: GCAT's status letters were not counted.")
            return
        unknown = []
        for c in block["constellations"]:
            change = (c.get("change") or {}).get(key)
            moved = bool(change) and any(change.get(k) for k in constellations.COUNTS)
            cc = c.get("country")
            text = (f"{c['name']} ({country(cc, c.get('state'))}), by GCAT's status letters read {day(block['read_at'])}: "
                    f"{c['working']:,} satellites working of {c['in_orbit']:,} in orbit, {c['operational']:,} of them in operational "
                    f"orbit, {c['raising']:,} raising and {c['retiring']:,} retiring.")
            if change:
                since = ", ".join(f"{k} {change[k]:+,}" if change[k] else f"{k} no change" for k in ("working", "raising", "retiring"))
                text += f" Since {day(change['since'])}: {since}."
            else:
                unknown.append(c["name"])
            self.add(f"orbit:brief:constellation:{c['key']}", "constellation", {"status": "new" if moved else "standing"},
                     block["read_at"], text,
                     {**{k: c[k] for k in constellations.COUNTS}, "change": change}, constellations.PAGE, "gcat", [cc], _regions([cc]))
        if unknown:
            kept = sorted(d for d, x in (self.arc.get("days") or {}).items() if x.get("constellations"))
            full = day((dt(kept[0]) + timedelta(days=PERIODS[key])).date().isoformat()) if kept else None
            self.gaps.append(f"No constellation count from {_n(PERIODS[key], 'day')} back, so no change is given for {_and(unknown)}."
                             + (f" The counts start {day(kept[0])}: the {PERIODS[key]}-day change is complete from {full}." if full else ""))

    def say_gaps(self):
        g = self.sources["gcat"]
        if self.past:
            self.gaps.append("Launches and reentries come from today's copy of the catalog, cut at this date: it can hold entries that "
                             "GCAT had not published then.")
        elif g["age_h"] is not None and g["age_h"] > lead.GCAT_STALE_H:
            self.gaps.append(f"GCAT's newest file is {round(g['age_h'])} hours old: launches and reentries since {day(g['data_as_of'])} may be missing.")
        for lane, what in (("catalog", "GCAT"), ("maneuver", "Space-Track element sets"), ("decay", "Space-Track reentry predictions")):
            rec = self.lanes.get(lane) or {}
            if rec.get("status") not in ("ok", "unchanged") or rec.get("from_previous"):
                last = rec.get("fetched_at")
                self.gaps.append(f"{what} were not read on this run" + (f"; the last good copy is of {day(last)}." if last else "."))


def build(snap: dict, arc: dict | None, period: str, movers: dict | None = None, neigh: dict | None = None,
          owners: dict | None = None, as_of: str | None = None, moves: dict | None = None) -> dict:
    """One period's file. `movers` is the GEO tracker's output, `neigh` neighbours.json, `owners` {norad: ISO country}, `moves` the whole belt's (orbit/beltmoves.py);
    `as_of` cuts it at an earlier time, for a back-test."""
    b = _Brief(snap, arc, period, movers, neigh, as_of)
    stamp = lead.gcat_stamp((snap.get("gcat_updated") or {}).get("satcat"))
    lane = b.lanes
    b.source("gcat", "Jonathan McDowell (GCAT)", "https://planet4589.org/space/gcat/", GCAT_CREDIT, "catalog",
             _iso(stamp) if stamp else (lane.get("catalog") or {}).get("fetched_at"))
    man = snap.get("maneuvers") or {}
    b.source("space-track", "Space-Track.org (USSPACECOM), analysed by Orbit", "https://www.space-track.org", man.get("attribution") or maneuver.ATTRIBUTION,
             "maneuver", man.get("read_at"))
    dec = snap.get("decay") or {}
    b.source("space-track-tip", "Space-Track.org TIP messages (USSPACECOM)", "https://www.space-track.org", dec.get("attribution") or tip.ATTRIBUTION,
             "decay", dec.get("read_at"))
    b.source("celestrak", "CelesTrak", "https://celestrak.org", (neigh or {}).get("credit") or "CelesTrak (celestrak.org)", "paths",
             (neigh or {}).get("sets_read_at"))
    b.breakups()
    b.geo(owners)
    b.changes()
    b.belt(moves, owners)
    b.launches()
    b.neighbours()
    b.reentries()
    b.forecasts()
    b.constellations(period)
    b.counts()
    b.say_gaps()
    rows = sorted(b.rows, key=lambda r: r["at"], reverse=True)
    rows.sort(key=lambda r: (KINDS.index(r["kind"]), r["status"] != "new"))
    used = {r["source"] for r in rows}
    return {"schema": SCHEMA, "generated_at": snap["generated_at"], "method_version": METHOD,
            "period": {"key": period, "days": PERIODS[period], "from": _iso(b.since), "to": b.at, "rule": PERIOD_RULE},
            "counts": {k: sum(r["kind"] == k for r in rows) for k in KINDS}, "reading": READING, "rows": rows,
            "region_rule": REGION_RULE,
            "regions": {k: {"name": r["name"], "countries": r["countries"], "longitude": r["longitude"],
                            "rows": [x["id"] for x in rows if k in {g["region"] for g in x["regions"]}]} for k, r in REGIONS.items()},
            "sources": {k: v for k, v in b.sources.items() if k in used or k not in ("geo-tracker", "geo-belt")}, "gaps": b.gaps}


def write(site: Path, movers: dict | None = None, moves: dict | None = None) -> list[str]:
    """Write site/data/brief/{1d,7d,30d}.json from the files the build put in site/data. Run by the build, and again by
    tools/geo_page.py once the tracker's output is there."""
    data = Path(site) / "data"

    def read(name):
        try:
            return json.loads((data / name).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
    snap = read("snapshot.json")
    if not snap or not snap.get("generated_at"):
        return []
    sats, owners = read("sats.json"), {}
    if sats and "fields" in sats:
        n, cc = sats["fields"].index("norad"), sats["fields"].index("cc")
        owners = {int(r[n]): r[cc] for r in sats["rows"] if r[cc]}
    arc, neigh, out = read("archive.json"), read("neighbours.json"), []
    (data / "brief").mkdir(parents=True, exist_ok=True)
    for key in PERIODS:
        doc = build(snap, arc, key, movers, neigh, owners, moves=moves)
        (data / "brief" / f"{key}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        out.append(f"data/brief/{key}.json")
    return out

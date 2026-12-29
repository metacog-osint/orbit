"""The daily lead: what changed in the last 24 hours and what is due in the next 24 (orbit-2.18, 18 Nov 2026).

18 Nov 2026: the daily lead was built first; plan in the private planning notes.
Readers are mostly informed, some new to the topic, so each line is exact (source, time, number) and the page
defines its terms beside it.

Built from the snapshot alone (and the daily archive, for orbit changes first listed today): no request. Each line
says where it comes from and links to its card. A source that was not read this run, or has not published in a
while, gets its own line: no line ever reads as "nothing happened" for lack of data. Observations only: no
probability, warning or judgment of why.

A line is {"kind", "href", "source", "parts"}. `parts` mixes text with {"t": ISO time}, {"d": ISO date},
{"cc": ISO country code} and, from orbit-2.20, {"s": an object's name, "o": its NORAD number or JCAT id} so the
page writes times in the viewer's zone and countries by name, and links each object to its page.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from orbit import gcat, names

HOURS = 24
GCAT_STALE_H = 36      # GCAT usually publishes daily; past this the lead says how old its copy is
BREAKUP_DAYS = 7       # GCAT dates breakups late, so a week, said as such
LATE_H = 72            # a change first listed this long after its last set says so (orbit-2.86)
SHOW = 3               # names per line before "and N more"
MAX_LINES = 7

SOURCES = {"tip": "Space-Track.org TIP (USSPACECOM)", "tipcheck": "Space-Track.org TIP and GCAT",
           "maneuver": "Space-Track.org element sets; Orbit's analysis", "gcat": "GCAT (Jonathan McDowell)",
           "baseline": "GCAT's history"}


def _dt(iso: str | None) -> datetime | None:
    try:
        return datetime.strptime((iso or "")[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def gcat_stamp(s: str | None) -> datetime | None:
    """GCAT's file stamp, e.g. '2026 Nov 18 0144:40' (UTC), to a datetime."""
    try:
        return datetime.strptime((s or "").strip(), "%Y %b %d %H%M:%S").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _iso(t: datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def _plural(n: int, one: str, many: str | None = None) -> str:
    return f"{n} {one if n == 1 else (many or one + 's')}"


def _obj(name: str, norad=None, jcat=None):
    """An object's name, with its key for the page's link (orbit-2.20); plain text when it has neither."""
    key = str(norad).lstrip("0") or None if norad not in (None, "") else jcat
    return {"s": name, "o": key} if key else name


def _names(parts: list, items: list, render) -> None:
    """Append up to SHOW rendered items, then 'and N more'."""
    for i, x in enumerate(items[:SHOW]):
        parts.append("; " if i else ": ")
        parts.extend(render(x))
    if len(items) > SHOW:
        parts.append(f"; and {len(items) - SHOW} more")
    parts.append(".")


def _lane(snap: dict, name: str) -> dict:
    return (snap.get("lanes") or {}).get(name) or {}


def _fresh(snap: dict, name: str) -> bool:
    rec = _lane(snap, name)
    return rec.get("status") in ("ok", "unchanged") and not rec.get("from_previous")


def _win(m) -> str:
    m = m or 0
    return f"±{m} min" if m < 120 else f"±{m / 60:.1f}".rstrip("0").rstrip(".") + " h"


def _kind(k: str, n: int) -> str:
    if k == "debris":
        return f"{n} {'piece' if n == 1 else 'pieces'} of debris"
    return f"{n} {k}" + ("" if n == 1 else "s")


def _dv(x) -> str:
    x = x or 0
    return f"{x:.1f}" if x >= 1 else f"{x:.2f}"


def reentries_ahead(snap: dict, now: datetime) -> dict | None:
    dc = snap.get("decay") or {}
    soon = [o for o in dc.get("objects") or [] if not o.get("passed")
            and (t := _dt(o.get("decay_epoch"))) and now <= t <= now + timedelta(hours=HOURS)]
    if not soon:
        return None
    soon.sort(key=lambda o: (not o.get("high_interest"), o["decay_epoch"]))
    parts = [_plural(len(soon), "object") + (" is" if len(soon) == 1 else " are") +
             " predicted to reenter in the next 24 hours"]
    _names(parts, soon, lambda o: [_obj(o.get('name') or 'NORAD ' + str(o['norad']), o['norad']), " at ", {"t": o["decay_epoch"]},
                                    f" {_win(o.get('window_min'))}"])
    hi = sum(1 for o in soon if o.get("high_interest"))
    if hi:
        parts.append(f" USSPACECOM flags {hi} of them as high interest" + (", listed first." if hi < len(soon) else "."))
    return {"kind": "reentry_ahead", "href": "#decay", "source": SOURCES["tip"], "parts": parts}


def _count(n: int, unit: str) -> str:
    return f"{n} {unit}" + ("" if n == 1 else "s")


def _span(minutes) -> str:
    """A length of time in words: minutes under an hour, then hours and minutes, then days and hours."""
    m = abs(round(minutes))
    if m < 60:
        return _count(m, "minute")
    if m >= 1440:
        m = round(m / 60) * 60
    (big, a), (small, b) = ((("day", m // 1440), ("hour", m % 1440 // 60)) if m >= 1440
                            else (("hour", m // 60), ("minute", m % 60)))
    return _count(a, big) + (" " + _count(b, small) if b else "")


def _age(hours) -> str:
    """How long before the reentry a prediction was issued: whole hours, or whole days from two days up."""
    if hours < 1:
        return _span(hours * 60)
    return _count(round(hours / 24), "day") if hours >= 48 else _count(round(hours), "hour")


def reentries_done(snap: dict, now: datetime) -> dict | None:
    """Reentries that a TIP message of the last 24 hours reports (orbit-2.113 words). The 24 hours count from the
    message, so the line says so when a reentry is older. Each miss gives the age of the prediction it is measured
    from: the newest one Orbit read, which can be days old."""
    c = snap.get("tip_check") or {}
    done = [o for o in c.get("objects") or [] if (a := o.get("after"))
            and (t := _dt(a.get("msg_epoch"))) and t >= now - timedelta(hours=HOURS)]
    if not done:
        return None
    done.sort(key=lambda o: o["after"]["decay_epoch"], reverse=True)

    def render(o):
        out = [_obj(o.get('name') or 'NORAD ' + str(o['norad']), o['norad']), " at ", {"t": o["after"]["decay_epoch"]}]
        if "offset_min" in o:
            m = o["offset_min"]
            how = f"{_span(m)} {'later' if m > 0 else 'earlier'} than" if m else "at the time of"
            age = f", issued {_age(o['lead_h'])} before the reentry" if o.get("lead_h") is not None else ""
            out.append(f" ({how} the last prediction Orbit read{age}, and {'inside' if o['inside'] else 'outside'} its window)")
        return out
    parts = ["TIP messages that USSPACECOM issued in the last 24 hours report " + _plural(len(done), "reentry", "reentries")]
    _names(parts, done, render)
    old = sum(1 for o in done if (t := _dt(o["after"]["decay_epoch"])) and t < now - timedelta(hours=HOURS))
    if old:
        which = ("The object came down" if len(done) == 1 else f"All {old} came down" if old == len(done)
                 else f"{old} of them came down")
        parts.append(f" {which} more than 24 hours ago, because the 24 hours count from the message.")
    return {"kind": "reentry_done", "href": "#tipcheck-h", "source": SOURCES["tipcheck"], "parts": parts}


def _who(e: dict) -> list:
    """The object as the lane names it, linked, with up to two of the other names it goes by (orbit-2.26)."""
    also = (e.get("names") or [])[:names.TITLE_NAMES]
    return [_obj(e.get('gcat_name') or e.get('name'), e.get('norad'))] + ([", also " + " and ".join(also)] if also else [])


def _new_changes(snap: dict, archive_doc: dict | None, now: datetime) -> list[dict]:
    """Changes first listed in the last 24 hours, by the archive (orbit-2.86). A listing's time is the archive's
    `listed_at`; a day kept before that field counts at its last run. A change the archive already lists under
    another start (the same object and main direction, spans that overlap) is not new: its dates moved, not the
    satellite."""
    m = snap.get("maneuvers") or {}
    if not m.get("read_at"):
        return []
    seen: dict[str, list[tuple]] = {}
    for day, rec in ((archive_doc or {}).get("days") or {}).items():
        for k, x in (((rec.get("maneuver") or {}).get("listed")) or {}).items():
            norad, _, start = k.partition(":")
            seen.setdefault(norad, []).append((x.get("listed_at") or rec.get("last_run") or f"{day}T23:59:59Z", start, x))
    since = _iso(now - timedelta(hours=HOURS))

    def first(e):
        lo, hi = e.get("from") or "", e.get("to") or ""
        return min((at for at, start, x in seen.get(str(e.get("norad")), [])
                    if start == lo[:10] or (x.get("from") and x["from"] < hi and lo < (x.get("to") or "")
                                            and x.get("dominant") == e.get("dominant"))), default=_iso(now))
    return [e for e in m.get("events") or [] if first(e) >= since]


def _newest(snap: dict) -> dict:
    """Each object's newest listed change: {norad: change}."""
    out: dict = {}
    for e in (snap.get("maneuvers") or {}).get("events") or []:
        if e.get("norad") not in out or (e.get("to") or "") > (out[e["norad"]].get("to") or ""):
            out[e.get("norad")] = e
    return out


def _late(e: dict, now: datetime) -> list:
    """Says so when a change reached the list long after its last set, so it never reads as today's."""
    t = _dt(e.get("to"))
    return ["first listed in the last 24 hours, measured to ", {"d": e["to"][:10]}, ": "] \
        if t and now - t > timedelta(hours=LATE_H) else []


def _since(e: dict, newest: dict, shown: list) -> list:
    """The object's newest listed change, when `e` is an older one and the newest has no line of its own."""
    n = newest.get(e.get("norad"))
    if n is None or n is e or any(n is x for x in shown):
        return []
    return [" (its newest listed change: it "] + (list(n["what"]) if n.get("what") else
                                             [f"changed its orbit by {_dv(n.get('dv_ms'))} m/s by ", {"t": n.get("to")}]) + [")"]


def _gap(e: dict) -> list:
    g = e.get("gap")
    if not g:
        return []
    days = g["hours"] / 24
    return [f", measured across a {round(days) if days >= 10 else round(days, 1):g}-day gap between element sets (",
            {"t": g["from"]}, " to ", {"t": g["to"]}, ")"]


def _reverses(e: dict) -> list:
    """Says so when the change nearly cancels the listed one before it (maneuver.reversals, orbit-2.115)."""
    r = e.get("reverses")
    if not r:
        return []
    a, b = r["from"][:10], r["to"][:10]
    return [", which nearly reverses the change listed for ", {"d": a}] + ([" to ", {"d": b}] if b != a else [])


def notable_changes(snap: dict, archive_doc: dict | None, now: datetime) -> list[dict]:
    """One line for each notable change (orbit/notable.py: a listed-role GEO object that started drifting, stopped
    or changed its drift rate), while it is new or its newest element set is under 24 hours old. First in the
    lead (23 Nov 2026). What moved and how, from which sets; never why."""
    m = snap.get("maneuvers") or {}
    new = {id(e) for e in _new_changes(snap, archive_doc, now)}
    newest, out = _newest(snap), []
    rows = [e for e in m.get("events") or [] if e.get("notable") and
            (id(e) in new or ((t := _dt(e.get("to"))) and t >= now - timedelta(hours=HOURS)))]
    for e in sorted(rows, key=lambda e: e.get("to") or "", reverse=True):
        parts = ["Notable: "] + _late(e, now) + _who(e) + [" (", {"cc": e.get("cc") or e.get("country")},
                                          f"; listed role on Orbit's GEO page: {e['notable']['role']}) "]
        parts += list(e.get("what") or []) + [f"; {_dv(e.get('dv_ms'))} m/s"] + _gap(e) + _reverses(e) + _since(e, newest, rows) + ["."]
        out.append({"kind": "notable", "href": "#maneuvers", "source": SOURCES["maneuver"], "parts": parts})
    return out


def orbit_changes(snap: dict, archive_doc: dict | None, now: datetime) -> dict | None:
    new = [e for e in _new_changes(snap, archive_doc, now) if not e.get("notable")]  # notable ones have their own line
    if not new:
        return None
    new.sort(key=lambda e: -(e.get("dv_ms") or 0))
    newest = _newest(snap)
    parts = ["Orbit lists " + _plural(len(new), "new orbit change") + " among the satellites it watches"]

    def render(e):
        out = _late(e, now) + _who(e) + [" (", {"cc": e.get("cc") or e.get("country")}, f", {e.get('regime')})"]
        if e.get("what"):  # a geostationary change: where it was and how it drifts now (orbit-2.26)
            out += [" "] + list(e["what"])
        return out + [f", {_dv(e.get('dv_ms'))} m/s between ", {"t": e.get("from")}, " and ", {"t": e.get("to")}] \
            + _reverses(e) + _since(e, newest, new)
    _names(parts, new, render)
    return {"kind": "orbit_change", "href": "#maneuvers", "source": SOURCES["maneuver"], "parts": parts}


def catalog(snap: dict, now: datetime) -> dict | None:
    stamp = gcat_stamp((snap.get("gcat_updated") or {}).get("satcat"))
    if stamp is None:
        return None
    age_h = (now - stamp).total_seconds() / 3600
    cc = snap.get("catalog_changes") or {}
    if age_h <= HOURS and cc.get("previous_reading_at"):
        parts = ["GCAT published a new copy at ", {"t": _iso(stamp)}, ": " + _plural(cc.get("added") or 0, "new entry", "new entries")]
        late, added = cc.get("added_late") or 0, cc.get("added") or 0
        if late:
            parts.append(" (all from launches over 30 days old)" if late == added else f" ({late} from launches over 30 days old)")
        owners = cc.get("owner_changes") or 0
        owners = len(owners) if isinstance(owners, list) else owners
        parts.append(f", {cc.get('changed') or 0} changed, {_plural(owners, 'owner change')}")
        groups = sorted(cc.get("late_groups") or [], key=lambda g: -(g.get("count") or 0))
        if groups:
            g = groups[0]
            kinds = ", ".join(_kind(k, n) for k, n in sorted((g.get("by_type") or {}).items(), key=lambda kv: -kv[1]))
            parts += ["; the largest group is ", kinds, " from launch ", g.get("launch_tag") or "", " (", {"d": g.get("launch_date")}, ")"]
        parts.append(".")
        return {"kind": "catalog", "href": "#catalog", "source": SOURCES["gcat"], "parts": parts}
    if age_h > GCAT_STALE_H:
        return {"kind": "stale", "href": "#catalog", "source": SOURCES["gcat"],
                "parts": ["GCAT has not published a new copy since ", {"t": _iso(stamp)}, f" (about {round(age_h)} hours): "
                          "the catalog, reentries, breakups and baseline cards carry that copy."]}
    return None


def breakups(snap: dict, now: datetime) -> dict | None:
    since = gcat.first_day(now.date(), BREAKUP_DAYS).isoformat()
    rows = [b for b in snap.get("breakups") or [] if (b.get("date") or b.get("breakup_date") or "") >= since]
    if not rows:
        return None
    parts = ["GCAT records " + _plural(len(rows), "breakup") + " in the last 7 days"]
    _names(parts, rows, lambda b: [_obj(b.get('name'), b.get('norad'), b.get('jcat')), " (", {"d": (b.get('date') or b.get('breakup_date'))[:10]}, ")"])
    return {"kind": "breakup", "href": "#breakups", "source": SOURCES["gcat"], "parts": parts}


def launches(snap: dict, now: datetime) -> dict | None:
    """The orbital launches of the last 24 hours, by what GCAT has cataloged from each (orbit-2.74): payloads and
    their owners. The launch itself (time, pad, vehicle) is Launch's; the line names it only to say where from."""
    rows = [x for x in snap.get("launches") or [] if x.get("kind") == "orbital"
            and (t := _dt(x.get("time"))) and t >= now - timedelta(hours=HOURS)]
    if not rows:
        return None
    parts = ["Put in orbit in the last 24 hours, as GCAT catalogs it"]

    def render(x):
        label = x.get("mission") or x.get("flight") or x.get("launch_tag")
        out = [f"{label} ({x.get('launch_tag')})" if x.get("launch_tag") and x.get("launch_tag") != label else str(label)]
        pls, n = x.get("payloads") or [], x.get("payloads_cataloged") or 0
        if not n:
            outcome = x.get("outcome")
            note = f" (outcome per GCAT: {outcome})" if outcome not in (None, "", "success") else ""
            return out + [f": no payloads in GCAT yet{note}"]
        out.append(f": {_plural(n, 'payload')} for ")
        owners = list(dict.fromkeys((p.get("country") or "", p.get("state") or "") for p in pls))
        for i, (cc, st) in enumerate(owners[:3]):
            out += ([", "] if i else []) + [{"cc": cc} if cc else st]
        if len(owners) > 3:
            out.append(f" and {len(owners) - 3} more owners")
        return out
    _names(parts, rows, render)
    return {"kind": "launch", "href": "#launches", "source": SOURCES["gcat"], "parts": parts}


def baseline(snap: dict) -> dict | None:
    """Launches or reentries in the newest 30-day window outside every prior window. A reentry count under them
    reads 'filling' in gcat.baseline (GCAT dates reentries late, orbit-2.61) and is not a line."""
    b = snap.get("baseline") or {}
    out = []
    for key, noun in (("reentries_all", "reentries"), ("launches_all", "orbital launches")):
        rows = b.get(key) or []
        if rows and rows[0].get("position") in ("above", "below"):
            r = rows[0]
            word = "fewer" if r["position"] == "below" else "more"
            out.append(f"{r['recent']} {noun}, {word} than in any 30-day stretch of the two years before "
                       f"({r['prior_min']}-{r['prior_max']}, median {r['prior_median']:g})")
    if not out:
        return None
    end = (b.get("recent") or [None, None])[1]
    head = ["The 30 days to ", {"d": end}, ": "] if end else ["The last 30 days: "]
    return {"kind": "baseline", "href": "#baseline", "source": SOURCES["baseline"],
            "parts": head + ["; ".join(out) + "."]}


def gaps(snap: dict) -> dict | None:
    names = {"decay": "TIP predictions", "maneuver": "orbit changes", "catalog": "GCAT"}
    out = []
    for lane, label in names.items():
        rec = _lane(snap, lane)
        if not rec or rec.get("status") == "off":
            continue
        if not _fresh(snap, lane):
            out.append(label + (" (kept copy)" if rec.get("from_previous") else " (not read)"))
    if not out:
        return None
    return {"kind": "gap", "href": "#sources", "source": "Orbit's run record",
            "parts": ["Not read on this run: " + ", ".join(out) + ". Their lines use the last copy Orbit holds."]}


# ---------------------------------------------------------------- GEO element-set gaps (orbit-2.40)
# The collect writes the lead before the update run downloads the GEO release, so tools/geo_page.py adds this line
# afterwards (merge_geo) from tools/geo_gaps.py's block. Until it does, the lead carries GEO_PENDING, so a GEO step
# that fails leaves a line saying the check was not made, never silence.
GEO_HREF = "geo.html#set-gaps"
GEO_SOURCE = "Space-Track.org element sets, in Orbit's GEO files"
GEO_STALE_H = 36       # Orbit's GEO files are read twice a day; past this the lead says how old they are
GEO_PENDING = {"kind": "gap", "geo": True, "href": GEO_HREF, "source": "Orbit's run record",
               "parts": ["Listed GEO satellites' public element sets were not checked on this run "
                         "(the GEO page's data was not built)."]}


# The GEO files carry CelesTrak's owner codes; the three that need words get them (orbit-2.65).
OWNER_WORDS = {"US": "United States", "PRC": "China", "CIS": "CIS (Russia and the former Soviet states)"}


def _owner(code) -> list:
    """', owner <name>' for a lead line, from CelesTrak's owner code; nothing when the file has no owner."""
    return [", owner " + OWNER_WORDS.get(code, code)] if code else []


def _lon(x: float) -> str:
    return f"{abs(x):.2f}° {'W' if x < 0 else 'E'}"


def _gap_days(d: float) -> str:
    return f"{round(d) if d >= 10 else round(d, 1):g} days"


def _list(items: list, render) -> list:
    out = []
    for i, x in enumerate(items[:SHOW]):
        out.append(" " if i == 0 else "; ")
        out.extend(render(x))
    if len(items) > SHOW:
        out.append(f"; and {len(items) - SHOW} more")
    return out


def _end_of(day: str) -> datetime | None:
    t = _dt((day or "") + "T00:00:00")
    return t + timedelta(days=1) if t else None


def geo_line(block: dict | None, at: str) -> dict:
    """The GEO element-set line, or None when there is nothing to say. Names listed-role GEO objects whose newest
    public set passed 7 days old in the 24 hours before `at`, and sets that first reached Orbit's GEO files in those
    24 hours after 7 days or more with none newer there (tools/geo_gaps.backs). Worded about the source: a missing
    set is never read as a satellite at rest. A block that failed gives a gap line; GEO files over GEO_STALE_H old
    give a stale line."""
    now = _dt(at)
    if not block or block.get("error") or now is None:
        why = (block or {}).get("error") or "the GEO page's data was not built"
        return dict(GEO_PENDING, parts=[f"Listed GEO satellites' public element sets were not checked on this run ({why})."])
    day = block.get("region_day") or ""
    read = _dt(block.get("read_utc")) or _end_of(day)
    if read is None or (now - read).total_seconds() / 3600 > GEO_STALE_H:
        return {"kind": "stale", "geo": True, "href": GEO_HREF, "source": GEO_SOURCE,
                "parts": (["Orbit's GEO files were last read at ", {"t": _iso(read)},
                           f" (about {round((now - read).total_seconds() / 3600)} hours ago)"] if read else
                          ["Orbit's GEO files have no recorded read time"]) +
                         [": listed GEO satellites' element sets are not checked past that."]}
    since = now - timedelta(hours=HOURS)

    def first_read(b):
        fr = b.get("first_read") or {}
        return _dt(fr.get("read_utc")) or _end_of(fr.get("day"))
    quiet = [o for o in block.get("objects") or [] if (t := _dt(o.get("silent_since"))) and since < t <= now]
    back = [b for b in block.get("back") or [] if (t := first_read(b)) and since < t <= now]
    if not quiet and not back:
        return None
    parts = []
    if quiet:
        parts.append("No public orbit update for a week (7 days without a new public element set) for these listed "
                     "GEO satellites:")
        parts += _list(quiet, lambda o: [_obj(o["name"], o["norad"])] + _owner(o.get("owner")) +
                       [", newest set ", {"t": o["newest"]["t"]}])
        parts.append(".")
    if back:
        parts.append((" A public set again" if quiet else "Listed GEO satellites with a public element set again")
                     + ", after 7 days or more with none newer in Orbit's files:")

        def render(b):
            out = [_obj(b["name"], b["norad"]), " (set of ", {"t": b["after"]["t"]}, ", the first since ", {"t": b["before"]["t"]},
                   f", {_gap_days(b['gap_days'])} apart"]
            if b.get("late"):  # under 7 days apart: the set reached Orbit's files late (geo_gaps.backs)
                out += ["; it reached Orbit's files on ", {"d": b["first_read"]["day"]}]
            return out + [f"; {_lon(b['before']['lon'])} then, {_lon(b['after']['lon'])} at the new set)"]
        parts += _list(back, render)
        parts.append(".")
    if quiet:
        parts.append(" No public set is not the same as no movement.")
    parts += [" Orbit's GEO files read at ", {"t": block["read_utc"]}, "."] if block.get("read_utc") else \
             [" Orbit's GEO day file of ", {"d": day}, "."]
    return {"kind": "geo_sets", "geo": True, "href": GEO_HREF, "source": GEO_SOURCE, "parts": parts}


def merge_geo(lead_doc: dict, line: dict | None) -> dict:
    """The lead with this run's GEO line in place of any earlier one (or of GEO_PENDING): after the notable lines,
    within MAX_LINES, with the gap lines last. Run twice, it gives the same lead."""
    lines = [x for x in lead_doc.get("lines") or [] if not x.get("geo")]
    body = [x for x in lines if x["kind"] != "gap"]
    tail = [x for x in lines if x["kind"] == "gap"]
    if line is not None:
        if line["kind"] == "gap":
            tail.append(line)
        else:
            body.insert(sum(1 for x in body if x["kind"] == "notable"), line)
    lead_doc["lines"] = body[:MAX_LINES] + tail
    lead_doc["nothing_new"] = not any(x["kind"] not in ("baseline", "gap", "stale") for x in lead_doc["lines"])
    return lead_doc


def build(snap: dict, archive_doc: dict | None = None) -> dict:
    now = _dt(snap.get("generated_at")) or datetime.now(timezone.utc)
    lines = notable_changes(snap, archive_doc, now)
    lines += [x for x in (reentries_ahead(snap, now), reentries_done(snap, now), orbit_changes(snap, archive_doc, now),
                          breakups(snap, now), catalog(snap, now), launches(snap, now), baseline(snap)) if x]
    lines = lines[:MAX_LINES]
    g = gaps(snap)
    if g:
        lines.append(g)
    return {"at": _iso(now), "hours": HOURS, "lines": lines,
            "nothing_new": not any(x["kind"] not in ("baseline", "gap", "stale") for x in lines)}

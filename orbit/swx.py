"""The space environment beside Orbit's records (orbit-2.82): a reader of Noisefloor's published space weather file.

Orbit owns objects in orbit. The space environment is Noisefloor's (github.com/metacog-osint/noise-floor), which
collects it from NOAA and others and publishes it under contract `nf-swx/1` at
https://noisefloor.theintelligence.company/data/swx/ . Orbit reads that file and nothing else: no request here
goes to NOAA or to any other space weather source. One GET of `current.json` a run; `index.json` at most once a UTC
day while the stored history has gaps, and then at most DAY_READS day files a run to fill them.

What Orbit takes from it, and why each sits beside an orbit record:
  - the planetary K index (Kp, 3-hour values) and NOAA's G level for it, with the daily A index (Ap) and the 10.7 cm
    solar radio flux (F10.7): a geomagnetic storm heats and swells the upper atmosphere, and a high F10.7 does the
    same more slowly, so drag on low orbits rises with both. They are drawn on the time axis of reentry predictions.
  - storm windows (below), which mark a listed orbit change in low orbit as "during a G-level storm".
  - GOES electron and proton flux, NOAA's measurements at geostationary orbit, for the GEO belt page.

A reading is a fact measured at the same time as an orbit record. Orbit never gives it as the cause of a change,
and attributes no effect to a named satellite.

Missing keys are tolerated. A file whose `generated` is more than STALE_H hours old, or whose Kp source is marked
stale, is "no current reading", never "quiet". Past values (the Kp history) stay facts however old the file is.

Storm windows and the mark (docs/validation/storm-mark.md has the back test on the storms of 2024):
  - NOAA's G scale from Kp: G1 at Kp 5, G2 at 6, G3 at 7, G4 at 8 (a 9- included), G5 at 9. Kp comes in thirds;
    a 5- (4.67) reads as Kp 5, the way NOAA's own table reads a 9- into G4.
  - A storm window is a run of 3-hour intervals at G1 or above; runs less than JOIN_H hours apart are one window,
    at the highest level reached. Estimated values count as they are given and are replaced when the observed
    value arrives; forecast values never make a window.
  - A window opens a drag span from its first interval to TAIL_H hours after its last: the upper atmosphere stays
    swollen for hours after Kp falls, and an element set is fitted over a day or more of tracking.
  - A listed orbit change in low orbit (regime LEO) whose own span meets a drag span of a window at MARK_G or
    above carries `storm`: the window's level, peak Kp and times. The mark says when, not why: a manoeuvre can
    fall inside a storm too.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

CONTRACT = "nf-swx/1"
BASE = "https://noisefloor.theintelligence.company/data/swx/"
CURRENT_URL = BASE + "current.json"
INDEX_URL = BASE + "index.json"
DAY_URL = BASE + "days/{day}.json"
PAGE = "https://noisefloor.theintelligence.company/sun"
STALE_H = 3        # the contract's own rule: older than this is no current reading
DAY_READS = 3      # day files read in one run, newest missing day first
JOIN_H = 9         # runs of storm intervals closer than this are one window
TAIL_H = 24        # the drag span runs this long past a window's last interval (back test: storm-mark.md)
MARK_G = 3         # the lowest G level whose window marks a change (back test: storm-mark.md)
SNAPSHOT_DAYS = 35  # days of Kp history the snapshot carries (the orbit-change list covers 30)
CREDIT = ("Space weather: read from Noisefloor (The Intelligence Company), contract nf-swx/1; planetary K index, "
          "A index, F10.7 and GOES particle flux are NOAA Space Weather Prediction Center's.")


def _dt(s) -> datetime | None:
    """An ISO time, or NOAA's 'YYYY-MM-DD HH:MM:SS', to an aware UTC datetime; None for anything else."""
    if not isinstance(s, str) or len(s) < 10:
        return None
    try:
        d = datetime.fromisoformat(s.strip().replace(" ", "T").replace("Z", "+00:00"))
    except ValueError:
        return None
    return d.replace(tzinfo=timezone.utc) if d.tzinfo is None else d.astimezone(timezone.utc)


def _iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _num(x) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v and abs(v) != float("inf") else None


def _first(d: dict, *keys):
    for k in keys:
        if isinstance(d, dict) and d.get(k) is not None:
            return d[k]
    return None


def g_level(kp) -> int | None:
    """NOAA's G level for a Kp value (0 below a storm); None when there is no value."""
    v = _num(kp)
    if v is None or v < 0 or v > 9.01:
        return None
    if v >= 8.99:
        return 5
    for g, floor in ((4, 7.66), (3, 6.66), (2, 5.66), (1, 4.66)):
        if v >= floor:
            return g
    return 0


def kp_rows(items) -> list[dict]:
    """A contract `kp_3h` (or `kp_forecast`) list to [{t, kp, status}], oldest first, one per interval start.
    `t` is the start of the 3-hour interval. Rows without a time or a value are left out."""
    out: dict[str, dict] = {}
    for it in items if isinstance(items, list) else []:
        if isinstance(it, dict):
            t, kp = _dt(_first(it, "t", "start", "time", "time_tag", "from")), _num(_first(it, "kp", "value"))
            status = _first(it, "status", "kind", "observed")
        elif isinstance(it, (list, tuple)) and len(it) >= 2:
            t, kp, status = _dt(it[0]), _num(it[1]), it[2] if len(it) > 2 else None
        else:
            continue
        if t is None or kp is None or not 0 <= kp <= 9.01:
            continue
        if status is True:
            status = "observed"
        out[_iso(t)] = {"t": _iso(t), "kp": round(kp, 2), "status": str(status or "observed").lower()}
    return [out[k] for k in sorted(out)]


def daily_rows(items, key: str) -> dict[str, float]:
    """A contract daily series (`f107`: {daily: [{day, sfu}]}) to {UTC day: value}. Also takes a bare list of
    {day|date, value|<key>} rows or [day, value] pairs."""
    out: dict[str, float] = {}
    if isinstance(items, dict):
        items = items.get("daily") or items.get("days") or items.get("history") or [items]
    for it in items if isinstance(items, list) else []:
        if isinstance(it, dict):
            day, v = _first(it, "day", "date", "t", "time"), _num(_first(it, "value", key, "sfu", "observed"))
        elif isinstance(it, (list, tuple)) and len(it) >= 2:
            day, v = it[0], _num(it[1])
        else:
            continue
        if isinstance(day, str) and len(day) >= 10 and v is not None:
            out[day[:10]] = v
    return out


def ap_rows(ap) -> dict[str, dict]:
    """The contract's `ap` ({observed: {day, ap}, estimated: {day, ap}, forecast: [...]}) to {UTC day: {ap, status}}.
    A `daily` list ([{day, ap, kind}]) is taken too when the file carries one. NOAA's forecast days are left out:
    they are not history."""
    out: dict[str, dict] = {}
    for it in (ap.get("daily") if isinstance(ap, dict) and isinstance(ap.get("daily"), list) else []):
        if isinstance(it, dict) and isinstance(it.get("day"), str) and _num(_first(it, "ap", "value")) is not None:
            status = str(_first(it, "kind", "status") or "observed").lower()
            if status != "forecast":
                out[it["day"][:10]] = {"ap": _num(_first(it, "ap", "value")), "status": status}
    for status in ("estimated", "observed"):
        it = ap.get(status) if isinstance(ap, dict) else None
        if isinstance(it, dict) and isinstance(it.get("day"), str) and _num(it.get("ap")) is not None:
            out[it["day"][:10]] = {"ap": _num(it["ap"]), "status": status}
    return out


def _series(items) -> list[list]:
    """A flux series ([{time|start|t, pfu|value|max}] or [time, value] pairs) to [[UTC time, pfu]], oldest first."""
    out = {}
    for r in items if isinstance(items, list) else []:
        if isinstance(r, dict):
            t, f = _dt(_first(r, "t", "time", "start", "time_tag")), _num(_first(r, "pfu", "value", "max", "flux"))
        elif isinstance(r, (list, tuple)) and len(r) >= 2:
            t, f = _dt(r[0]), _num(r[1])
        else:
            continue
        if t is not None and f is not None and f >= 0:
            out[_iso(t)] = f
    return [[t, out[t]] for t in sorted(out)]


def _flat_particle(part: dict, value_key: str, time_key: str) -> dict | None:
    """The contract's flat particle keys (`electrons_2mev_pfu`, `electrons_time`, `satellite`) as one reading, with
    the series beside it when the file carries one (`electrons_2mev_series`, or `series: {electrons_2mev: [...]}`)."""
    v = _num(part.get(value_key))
    t = _dt(part.get(time_key))
    stem = value_key[:-4] if value_key.endswith("_pfu") else value_key
    nested = part.get("series") if isinstance(part.get("series"), dict) else {}
    series = _series(_first(part, stem + "_series", stem + "_hourly") or _first(nested, stem, value_key))
    if v is None and not series:
        return None
    return {"value": v if v is not None else series[-1][1], "t": _iso(t) if t else (series[-1][0] if series else None),
            "unit": "pfu", "satellite": part.get("satellite"), "series": series}


def _particle(x) -> dict | None:
    """One GOES flux reading as {value, t, unit, satellite, series}; None without a value."""
    if isinstance(x, (int, float)):
        x = {"value": x}
    if not isinstance(x, dict):
        return None
    v = _num(_first(x, "value", "flux", "pfu"))
    series = []
    for r in x.get("series") if isinstance(x.get("series"), list) else []:
        t, f = (_dt(_first(r, "t", "time", "time_tag")), _num(_first(r, "value", "flux", "pfu"))) if isinstance(
            r, dict) else (_dt(r[0]), _num(r[1])) if isinstance(r, (list, tuple)) and len(r) >= 2 else (None, None)
        if t is not None and f is not None:
            series.append([_iso(t), f])
    if v is None and not series:
        return None
    t = _dt(_first(x, "t", "time", "time_tag"))
    return {"value": v if v is not None else series[-1][1], "t": _iso(t) if t else (series[-1][0] if series else None),
            "unit": x.get("unit") or "pfu", "satellite": _first(x, "satellite", "source"), "series": series}


def read_current(doc, now: datetime) -> dict:
    """Noisefloor's `current.json` reduced to what Orbit shows. Raises ValueError when the file is not the
    contract at all; every other gap leaves a key empty. `current` is False for a file older than STALE_H hours or
    whose Kp source is marked stale: its numbers are then history, not the present."""
    if not isinstance(doc, dict):
        raise ValueError("space weather file: not an object")
    contract = str(doc.get("contract") or "")
    if contract.split("/")[0] != CONTRACT.split("/")[0]:
        raise ValueError(f"space weather file: contract {contract!r}, expected {CONTRACT}")
    gen = _dt(doc.get("generated"))
    scales = doc.get("scales") if isinstance(doc.get("scales"), dict) else {}
    g = scales.get("G") if isinstance(scales.get("G"), dict) else {}
    s = scales.get("S") if isinstance(scales.get("S"), dict) else {}
    ind = doc.get("indices") if isinstance(doc.get("indices"), dict) else {}
    part = doc.get("particles") if isinstance(doc.get("particles"), dict) else {}
    sources = [s for s in doc.get("sources") or [] if isinstance(s, dict) and s.get("id")]
    # Kp is NOAA's: stale when Noisefloor marks that source stale, or its `kp` feed inside the source.
    kp_stale = any(s.get("stale") and "noaa" in str(s["id"]).lower() for s in sources) or any(
        f.get("stale") for s in sources for f in s.get("feeds") or [] if isinstance(f, dict) and f.get("name") == "kp")
    fresh = gen is not None and timedelta(0) <= now - gen <= timedelta(hours=STALE_H) or (
        gen is not None and gen > now)
    forecast = []
    for f in g.get("forecast") if isinstance(g.get("forecast"), list) else []:
        if isinstance(f, dict) and isinstance(_first(f, "day", "date"), str):
            forecast.append({"day": _first(f, "day", "date")[:10], "g": _num(_first(f, "max", "g")),
                             "kp_max": _num(f.get("kp_max"))})
    eff = doc.get("effects") if isinstance(doc.get("effects"), dict) else {}
    sc = eff.get("spacecraft")
    return {
        "contract": contract, "generated": _iso(gen) if gen else None, "current": bool(fresh and not kp_stale),
        "s": {"now": _num(s.get("now")), "text": s.get("text")},
        "g": {"now": _num(g.get("now")), "text": g.get("text"), "kp": _num(g.get("kp")), "kp_status": g.get("kp_kind"),
              "kp_window_end": _iso(_dt(g.get("kp_window_end"))) if _dt(g.get("kp_window_end")) else None,
              "max_24h": _num(g.get("max_24h")), "forecast": forecast},
        "kp_3h": kp_rows(ind.get("kp_3h")),
        "kp_forecast": [{**r, "status": "forecast"} for r in kp_rows(ind.get("kp_forecast"))],
        "ap": ap_rows(ind.get("ap")), "f107": daily_rows(ind.get("f107"), "f107"),
        "particles": {"protons_10mev": _flat_particle(part, "protons_10mev_pfu", "protons_time")
                      or _particle(_first(part, "protons_10mev", "protons")),
                      "electrons_2mev": _flat_particle(part, "electrons_2mev_pfu", "electrons_time")
                      or _particle(_first(part, "electrons_2mev", "electrons")),
                      "electrons_alert_pfu": _num(part.get("electrons_alert_pfu")),
                      "protons_s1_pfu": _num(part.get("protons_s1_pfu"))},
        "valid_for_s": _num(doc.get("valid_for_s")),
        "spacecraft_line": (sc if isinstance(sc, str) else (sc or {}).get("text") if isinstance(sc, dict) else None),
        "method_url": eff.get("method") or eff.get("method_url") or doc.get("about"),
        "sources": [{k: s.get(k) for k in ("id", "publisher", "licence", "credit", "url", "fetched", "stale")}
                    for s in sources],
    }


def merge_history(store: dict | None, reading: dict) -> dict:
    """Add a reading's Kp, Ap and F10.7 to Orbit's stored history {kp_3h: {start: [kp, status]}, ap: {day: v},
    f107: {day: v}}. An observed Kp is never replaced by an estimated one; nothing is ever dropped (8 values a day).
    Forecasts are not history and are not stored."""
    store = store if isinstance(store, dict) else {}
    kp = store.setdefault("kp_3h", {})
    for r in reading.get("kp_3h") or []:
        if r.get("status") == "forecast":
            continue
        old = kp.get(r["t"])
        if old and old[1] == "observed" and r["status"] != "observed":
            continue
        kp[r["t"]] = [r["kp"], r["status"]]
    ap = store.setdefault("ap", {})
    for day, row in (reading.get("ap") or {}).items():
        old = ap.get(day)
        if not (old and old.get("status") == "observed" and row.get("status") != "observed"):
            ap[day] = row
    store.setdefault("f107", {}).update(reading.get("f107") or {})
    return store


def read_day(doc) -> dict:
    """One of Noisefloor's day files (`days/<YYYY-MM-DD>.json`) as a reading merge_history takes: the day's Kp
    intervals and its F10.7. Raises ValueError when it is not the contract."""
    if not isinstance(doc, dict) or str(doc.get("contract") or "").split("/")[0] != CONTRACT.split("/")[0]:
        raise ValueError("space weather day file: not the contract")
    day, f, a = doc.get("day"), _num(doc.get("f107")), _num(doc.get("ap"))
    ok = isinstance(day, str) and len(day) >= 10
    return {"kp_3h": kp_rows(doc.get("kp")),
            "ap": {day[:10]: {"ap": a, "status": "observed" if doc.get("complete") else "estimated"}}
            if ok and a is not None else {},
            "f107": {day[:10]: f} if ok and f is not None else {}}


def history_rows(store: dict | None, since: datetime | None = None) -> list[dict]:
    cut = _iso(since) if since else ""
    return [{"t": t, "kp": v[0], "status": v[1]} for t, v in sorted(((store or {}).get("kp_3h") or {}).items())
            if t >= cut]


def gap_days(store: dict | None, now: datetime, days: int = SNAPSHOT_DAYS) -> list[str]:
    """The UTC days of the last `days` (today left out) of which the stored history holds fewer than 8 Kp
    intervals, newest first: the days worth asking Noisefloor's index about."""
    have: dict[str, int] = {}
    for t in ((store or {}).get("kp_3h") or {}):
        have[t[:10]] = have.get(t[:10], 0) + 1
    out = []
    for k in range(1, days + 1):
        d = (now - timedelta(days=k)).strftime("%Y-%m-%d")
        if have.get(d, 0) < 8:
            out.append(d)
    return out


def snapshot_block(reading: dict, store: dict, now: datetime, days: int = SNAPSHOT_DAYS) -> dict:
    """What Orbit's snapshot carries of a reading and the stored history: the reading itself (G level, particles,
    forecast, Noisefloor's own line on spacecraft, its sources), the last `days` days of Kp with the storm windows
    in them, and the Ap and F10.7 of those days. The page draws from this; nothing here reaches the feed."""
    since = now - timedelta(days=days)
    first = since.strftime("%Y-%m-%d")
    rows = history_rows(store, since)
    return {
        "contract": reading.get("contract"), "generated": reading.get("generated"),
        "valid_for_s": reading.get("valid_for_s") or STALE_H * 3600, "current": bool(reading.get("current")),
        "g": reading.get("g") or {}, "s": reading.get("s") or {}, "kp_3h": rows, "kp_forecast": reading.get("kp_forecast") or [],
        "windows": storm_windows(rows),
        "ap": {d: v for d, v in sorted(((store or {}).get("ap") or {}).items()) if d >= first},
        "f107": {d: v for d, v in sorted(((store or {}).get("f107") or {}).items()) if d >= first},
        "particles": reading.get("particles") or {}, "spacecraft_line": reading.get("spacecraft_line"),
        "method_url": reading.get("method_url"), "sources": reading.get("sources") or [],
        "mark": {"min_g": MARK_G, "tail_h": TAIL_H}, "page": PAGE, "file": CURRENT_URL, "credit": CREDIT,
    }


def launch_readings(launches: list[dict], rows: list[dict]) -> dict[str, dict]:
    """The Kp interval that holds each launch's time, by GCAT launch tag: {t, kp, status, g}. A launch GCAT dates to
    the day only (no time) gets none; neither does one whose interval the history lacks."""
    out = {}
    for x in launches or []:
        tag, when = x.get("launch_tag"), x.get("time")
        got = at(rows, when) if tag and when else None
        if got:
            out[tag] = got
    return out


def missing_days(store: dict | None, index, now: datetime, days: int = SNAPSHOT_DAYS) -> list[str]:
    """The UTC days Noisefloor's index lists, inside the last `days`, of which the stored history holds fewer than
    8 Kp intervals: newest first, at most DAY_READS. Today is left to `current.json`."""
    listed = index.get("days") if isinstance(index, dict) else index
    names = sorted({(d.get("day") or d.get("date") or "")[:10] if isinstance(d, dict) else str(d)[:10]
                    for d in listed or []}, reverse=True)
    have: dict[str, int] = {}
    for t in ((store or {}).get("kp_3h") or {}):
        have[t[:10]] = have.get(t[:10], 0) + 1
    first, today = (now - timedelta(days=days)).strftime("%Y-%m-%d"), now.strftime("%Y-%m-%d")
    return [d for d in names if len(d) == 10 and first <= d < today and have.get(d, 0) < 8][:DAY_READS]


def storm_windows(rows: list[dict], min_g: int = 1, join_h: float = JOIN_H) -> list[dict]:
    """Storm windows in a Kp series ([{t, kp, status}], `t` the start of each 3-hour interval): runs at `min_g` or
    above, joined when less than join_h hours apart. Each: from, to (the end of its last interval), g (highest
    level), kp_max, intervals, and `estimated` when any of its values is not yet the observed one."""
    out: list[dict] = []
    for r in sorted(rows, key=lambda r: r["t"]):
        g = g_level(r.get("kp"))
        if r.get("status") == "forecast" or g is None or g < min_g:
            continue
        t0 = _dt(r["t"])
        t1 = t0 + timedelta(hours=3)
        est = r.get("status") != "observed"
        if out and (t0 - _dt(out[-1]["to"])).total_seconds() < join_h * 3600:
            w = out[-1]
            w.update({"to": _iso(t1), "g": max(w["g"], g), "kp_max": max(w["kp_max"], r["kp"]),
                      "intervals": w["intervals"] + 1, "estimated": w["estimated"] or est})
        else:
            out.append({"from": _iso(t0), "to": _iso(t1), "g": g, "kp_max": r["kp"], "intervals": 1, "estimated": est})
    return out


def storm_for(span_from: str, span_to: str, windows: list[dict], tail_h: float = TAIL_H,
              min_g: int = MARK_G) -> dict | None:
    """The storm window whose drag span (its start to tail_h hours after its end) meets the span of an orbit change;
    the highest level when several do. None when none does."""
    a, b = _dt(span_from), _dt(span_to)
    if a is None or b is None:
        return None
    best = None
    for w in windows:
        if w["g"] < min_g:
            continue
        if a <= _dt(w["to"]) + timedelta(hours=tail_h) and b >= _dt(w["from"]):
            if best is None or (w["g"], w["kp_max"]) > (best["g"], best["kp_max"]):
                best = w
    return {k: best[k] for k in ("from", "to", "g", "kp_max", "estimated")} if best else None


def covered(span_from: str, span_to: str, rows: list[dict]) -> bool:
    """True when the Kp history holds every 3-hour interval of a span: without that, "no storm mark" would read as
    "no storm" for hours Orbit holds no value for."""
    a, b = _dt(span_from), _dt(span_to)
    if a is None or b is None:
        return False
    have = {r["t"] for r in rows if r.get("status") != "forecast"}
    t = a.replace(minute=0, second=0, microsecond=0)
    t -= timedelta(hours=t.hour % 3)
    while t <= b:
        if _iso(t) not in have:
            return False
        t += timedelta(hours=3)
    return True


def mark_events(events: list[dict], rows: list[dict], windows: list[dict] | None = None) -> int:
    """Set `storm` on each listed change in low orbit that meets a storm window's drag span, and `storm_checked`
    (True when the Kp history covers the change's whole span) on every low-orbit change. Changes in other regimes
    are left alone: drag does not reach them. Returns how many carry a mark."""
    windows = storm_windows(rows) if windows is None else windows
    n = 0
    for e in events:
        e.pop("storm", None)
        e.pop("storm_checked", None)
        if e.get("regime") != "LEO":
            continue
        e["storm_checked"] = covered(e["from"], e["to"], rows)
        st = storm_for(e["from"], e["to"], windows)
        if st:
            e["storm"] = st
            n += 1
    return n


def at(rows: list[dict], when: str) -> dict | None:
    """The Kp interval that holds a time, as {t, kp, status, g}; None when the history has no value for it."""
    t = _dt(when)
    if t is None:
        return None
    t0 = t.replace(minute=0, second=0, microsecond=0)
    t0 -= timedelta(hours=t0.hour % 3)
    key = _iso(t0)
    for r in rows:
        if r["t"] == key and r.get("status") != "forecast":
            return {**r, "g": g_level(r["kp"])}
    return None


def kp_from_dgd(text: str) -> list[dict]:
    """NOAA SWPC's archived Daily Geomagnetic Data file (quarterly `*_DGD.txt`) to Kp rows: the estimated
    planetary K of each 3-hour interval, the last eight numbers of a day's line. For the back test's fixtures
    only; no lane reads NOAA."""
    out = []
    for line in text.splitlines():
        p = line.split()
        if len(p) < 12 or not (p[0].isdigit() and len(p[0]) == 4):
            continue
        try:
            day = datetime(int(p[0]), int(p[1]), int(p[2]), tzinfo=timezone.utc)
            vals = [float(x) for x in p[-8:]]
        except ValueError:
            continue
        for k, v in enumerate(vals):
            if v >= 0:
                out.append({"t": _iso(day + timedelta(hours=3 * k)), "kp": v, "status": "observed"})
    return out

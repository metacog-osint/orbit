"""Space-Track requests counted, GEO pulls logged, and the health of the sources the feed's own lanes do not cover
(doctrine/method.md, orbit-2.91).

Three workflows share one Space-Track account: update.yml (watch-list GP and TIP), geo.yml (the GEO region) and
catalog.yml (SATCAT, DECAY, rocket bodies and debris). Each keeps its own count, because none can write another's state:
  update   data/state/spacetrack/requests.json, copied to the snapshot's `spacetrack_requests`
  geo      <year>.geo-pulls.json on release geo-<year>: one row per run, what it did and why
  catalog  `requests_by_day` in the release's spacetrack-catalog.json and in sats-rd.json.gz
`budget` adds them up by UTC day for data/spacetrack-requests.json. Counts only: no query, no satellite.
Standard library only."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from . import catsources

SCHEMA = "orbit-spacetrack-requests/1"
PULLS_SCHEMA = "orbit-geo-pulls/1"
DAYS = 30                 # days in the published count; the logs themselves are never cut
GEO_EVERY_H = 12          # the GEO region is due twice a day
GEO_LATE_H = 13           # a pull older than this when the page is built was missed or skipped
GEO_STALE_H = 24
CATALOG_LATE_H = 36       # sources catalog.yml reads once a day
# How often each catalog source is due, in hours, before it counts as late (its own rule in orbit/catsources.py or
# orbit/oscar.py: a week, plus a day).
CATALOG_LATE = {"wikidata": 8 * 24, "wmo-oscar-space": 8 * 24}


def _dt(s) -> datetime | None:
    if not s:
        return None
    s = str(s)
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%MZ"):
        try:
            return datetime.strptime(s, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    return None


def iso(t: datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def reason_key(text: str | None) -> str:
    """A short, stable word for why a query was not made, for counting."""
    t = text or ""
    for key, words in (("geo-slot", "GEO pull's slot"), ("fallback-not-needed", "was not missed"),
                       ("retry-not-needed", "no pull was missed"), ("could-not-check", "could not read"),
                       ("shared-account", "shared account"), ("shared-account", "may fall within the hour"),
                       ("under-an-hour", "an hour")):
        if words in t:
            return key
    return "other"


# ---------------------------------------------------------------- the update run's own count
def record(log: dict, now: datetime, job: str, requests: int = 0, declined: str | None = None) -> dict:
    """Add one use, or one declined query, to a log {"days": {day: {job: {...}}}}. Returns the log."""
    log.setdefault("schema", SCHEMA)
    row = log.setdefault("days", {}).setdefault(now.strftime("%Y-%m-%d"), {}).setdefault(
        job, {"runs": 0, "requests": 0, "declined": {}})
    if declined is None:
        row["runs"] += 1
        row["requests"] += int(requests)
    else:
        key = reason_key(declined)
        row["declined"][key] = row["declined"].get(key, 0) + 1
    return log


def add_day(by_day: dict | None, now: datetime, requests: int) -> dict:
    """{day: requests} with this run's added (the catalog workflow's two files)."""
    out = dict(by_day or {})
    day = now.strftime("%Y-%m-%d")
    out[day] = out.get(day, 0) + int(requests)
    return out


# ---------------------------------------------------------------- the GEO pulls
def pulls_name(day: str) -> str:
    return f"{day[:4]}.geo-pulls.json"


def add_pull(doc: dict | None, now: datetime, outcome: str, reason: str | None, requests: int, retry: bool,
             started_by: str | None) -> dict:
    """One row for one run of geo.yml. `outcome`: landed, skipped, not-needed or failed."""
    doc = doc or {"schema": PULLS_SCHEMA, "rows": []}
    doc["rows"].append({"at": iso(now), "outcome": outcome, "reason": reason, "requests": int(requests),
                        "retry": bool(retry), "started_by": started_by})
    return doc


def pull_status(rows: list[dict], fetched_utc: str | None, now: datetime) -> dict:
    """The newest GEO pull's age, whether it is late, and the last run since it that should have pulled and did not."""
    at = _dt(fetched_utc)
    age = round((now - at).total_seconds() / 3600, 1) if at else None
    state = ("never" if at is None else "up" if age <= GEO_LATE_H else "late" if age <= GEO_STALE_H else "stale")
    missed = [r for r in rows if r["outcome"] in ("skipped", "failed") and (at is None or _dt(r["at"]) > at)]
    last = max(missed, key=lambda r: r["at"]) if missed else None
    return {"pulled_utc": iso(at) if at else None, "age_h": age, "every_h": GEO_EVERY_H, "late_after_h": GEO_LATE_H,
            "state": state, "missed": len(missed),
            "last_missed": {k: last[k] for k in ("at", "outcome", "reason")} if last else None}


# ---------------------------------------------------------------- adding up
def budget(update_log: dict | None, pull_rows: list[dict], satcat: dict | None, debris: dict | None,
           now: datetime, days: int = DAYS) -> dict:
    """Requests by UTC day and job over the last `days` days, logins and logouts included, and why queries were not made."""
    out: dict[str, dict] = {}

    def row(day, job):
        return out.setdefault(day, {}).setdefault(job, {"runs": 0, "requests": 0, "declined": {}})

    for day, jobs in ((update_log or {}).get("days") or {}).items():
        for job, r in jobs.items():
            t = row(day, job)
            t["runs"] += r.get("runs", 0)
            t["requests"] += r.get("requests", 0)
            for k, n in (r.get("declined") or {}).items():
                t["declined"][k] = t["declined"].get(k, 0) + n
    for p in pull_rows:
        t = row(p["at"][:10], "geo-region")
        t["requests"] += p["requests"]
        if p["requests"]:
            t["runs"] += 1
        if p["outcome"] in ("skipped", "not-needed"):
            k = reason_key(p["reason"])
            t["declined"][k] = t["declined"].get(k, 0) + 1
    for job, by_day in (("catalog-satcat-decay", (satcat or {}).get("requests_by_day")),
                        ("map-debris", (debris or {}).get("requests_by_day"))):
        for day, n in (by_day or {}).items():
            t = row(day, job)
            t["runs"] += 1
            t["requests"] += n
    first = (now - timedelta(days=days - 1)).strftime("%Y-%m-%d")
    kept = {d: {"requests": sum(r["requests"] for r in out[d].values()), "jobs": dict(sorted(out[d].items()))}
            for d in sorted(out, reverse=True) if d >= first}
    return {"schema": SCHEMA, "generated_at": iso(now), "window_days": days,
            "note": ("Requests this site made to Space-Track, by UTC day and job, logins and logouts included, and how often "
                     "a job made no query and why. Counting starts on the first day listed; a job writes its count when it "
                     "finishes, so a job that broke off can be missing. Requests made outside these jobs are not seen."),
            "limits": {"gp_per_hour": 1, "requests_per_minute": 30, "requests_per_hour": 300},
            "days": kept}


# ---------------------------------------------------------------- health of the sources outside the update run's lanes
def _entry(state, last_ok, checked, data_as_of, lane, detail, error=None) -> dict:
    return {"state": state, "last_ok": last_ok, "checked_at": checked, "last_error": error, "failures": 1 if error else 0,
            "data_as_of": data_as_of, "read_at": last_ok, "lane": lane, "detail": detail[:300]}


def geo_health(status: dict, now: datetime) -> dict:
    words = (f"GEO region, pulled twice a day; the newest pull was {status['age_h']} h old when this was built"
             if status["pulled_utc"] else "GEO region: no pull found")
    last = status["last_missed"]
    if last:
        words += f"; {status['missed']} run(s) since then made no pull, the last at {last['at']}: {last['reason']}"
    err = last["reason"][:200] if last and last["outcome"] == "failed" and last["reason"] else None
    return _entry(status["state"], status["pulled_utc"], iso(now), status["pulled_utc"], "geo-region", words, err)


def catalog_health(satcat: dict | None, sources: dict | None, debris: dict | None, now: datetime) -> dict:
    """Entries for what catalog.yml reads, from the state files it leaves on release `catalog`. A file that did not
    download gives no entry, so nothing is called late for want of a look."""
    out = {}

    def add(sid, read_at, lane, words, data=None, held=None):
        at = _dt(read_at)
        age = (now - at).total_seconds() / 3600 if at else None
        state = ("failing" if held else "never" if at is None
                 else "up" if age <= CATALOG_LATE.get(sid, CATALOG_LATE_H) else "late")
        out[sid] = _entry(state, iso(at) if at else None, iso(now), data or (iso(at) if at else None), lane,
                          f"{words}; read {read_at or 'never'}" + (f"; on hold: {held}" if held else ""), held)

    if satcat:
        add("space-track-satcat", satcat.get("satcat_read_at"), "catalog-workflow", "SATCAT, once a day after 17:00 UTC")
        add("space-track-decay", satcat.get("decay_read_at"), "catalog-workflow", "DECAY, once a day after 17:00 UTC")
    if debris:
        add("space-track-debris", debris.get("read_at"), "catalog-workflow", "GP of rocket bodies and debris, once a day")
    for sid, words in (("celestrak-satcat", "SATCAT records, daily at most"), ("wikidata", "weekly"),
                       ("wmo-oscar-space", "weekly")):
        st = (sources or {}).get(sid)
        if st:
            held = (catsources.held(st, now) or "")[:200] or None
            mt = str(st.get("file_mtime") or "").replace(" UTC", "Z").replace(" ", "T")
            add(sid, st.get("read_at"), "catalog-workflow", words, mt if _dt(mt) else None, held)
    return out

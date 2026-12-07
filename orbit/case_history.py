"""Space-Track gp_history for the published GEO callout cases that predate the held history.

Used by `tools/geo_callouts.py pull`. One gp_history request per case, for the case's objects over its own span,
stored as data/geo/region/history/cases/<id>_<start>_<end>.json and never fetched again. At most MAX_REQUESTS
requests a run, 2.5 s apart (spacetrack.Client), after a clear minute (spacetrack.wait_for_clear_minute).
Standard library only, so the offline tests can run it without numpy or sgp4.
Orbital data: USSPACECOM (space-track.org).
"""
import json
import os
from datetime import datetime, timedelta

from . import spacetrack

MAX_REQUESTS = 4     # Orbit's Space-Track rule: at most 4 requests a run


def case_file(case_dir, case):
    p = case["pull"]
    return os.path.join(case_dir, f"{case['id']}_{p['start']}_{p['end']}.json")


def epoch_extra(start, end):
    """The EPOCH range for a case: its start day through the whole of its end day."""
    stop = (datetime.strptime(end, "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")
    return f"/EPOCH/{start}--{stop}"


def missing(cases, case_dir, only=None):
    """The history cases with no stored file, in file order; `only` limits them to those ids."""
    hist = [c for c in cases if c.get("scope") == "history"]
    if only:
        known = {c["id"] for c in hist}
        unknown = [k for k in only if k not in known]
        if unknown:
            raise ValueError("not a history case: " + ", ".join(unknown))
        hist = [c for c in hist if c["id"] in only]
    return [c for c in hist if not os.path.exists(case_file(case_dir, c))]


def pull(cases, case_dir, client, only=None, wait=spacetrack.wait_for_clear_minute, say=print):
    """Fetch and store each missing case's gp_history. `client` is a spacetrack.Client (not yet logged in).
    Returns {case id: element sets stored}."""
    todo = missing(cases, case_dir, only)
    if not todo:
        say("every case's history is held")
        return {}
    if len(todo) > MAX_REQUESTS:
        raise ValueError(f"{len(todo)} cases need a request ({', '.join(c['id'] for c in todo)}); "
                         f"at most {MAX_REQUESTS} a run: name them with --only")
    os.makedirs(case_dir, exist_ok=True)
    wait()
    client.login()
    done = {}
    try:
        for c in todo:
            p = c["pull"]
            rows = client.query("gp_history", p["ids"], epoch_extra(p["start"], p["end"]))
            path = case_file(case_dir, c)
            with open(path + ".part", "w", encoding="utf-8", newline="\n") as f:
                json.dump(rows, f, separators=(",", ":"))
            os.replace(path + ".part", path)
            done[c["id"]] = len(rows)
            say(f"{c['id']}: {len(rows)} element sets for {p['ids']}, {p['start']} to {p['end']}")
    finally:
        client.logout()
    return done

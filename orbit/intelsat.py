"""Intelsat's post-manoeuvre element sets, from CelesTrak's supplemental GP data (orbit-2.76, 10 Dec 2026).

CelesTrak publishes the element sets Intelsat makes for its own fleet (Intelsat, Galaxy, Horizons and others),
`sup-gp.php?FILE=intelsat&FORMAT=json`. CelesTrak's supplemental page says Intelsat's post-maneuver sets are marked
"[PM]"; in the JSON the mark is the end of OBJECT_NAME ("INTELSAT 902 [PM]"). A [PM] set is the operator's own set
for the orbit after a manoeuvre, and its epoch can lie days ahead: it is a planned manoeuvre, announced. That makes it
ground truth for the GEO manoeuvre detector, from a source independent of the 18th Space Defense Squadron's sets.

The file shows only each satellite's current sets, so the [PM] sets are kept as they are seen (data/state, restored
from the private archive each run) until there are enough to score the detector against. Nothing here is published
except counts. Read on 10 Dec 2026 03:31Z: 121 sets for 44 satellites, 33 of them [PM], 7 with an epoch ahead.

One request a run, inside the update run (about every six hours). CelesTrak's usage policy asks for one download per
update; a 403 for a repeat download keeps what was kept, and any other failure fails the lane until the next run.
Standard library only."""
from __future__ import annotations

import json
from datetime import datetime, timedelta

URL = "https://celestrak.org/NORAD/elements/supplemental/sup-gp.php?FILE=intelsat&FORMAT=json"
CREDIT = "Post-manoeuvre element sets: Intelsat, via CelesTrak's supplemental GP data (celestrak.org)"
FORMAT = "orbit-intelsat-pm/1"
MARK = "[PM]"


def _epoch(text: str) -> str:
    """An epoch to the nearest second, UTC, ending in Z. Intelsat's epochs carry float noise
    ("20:39:59.999990"), which would make one set look like two between reads."""
    t = datetime.fromisoformat(str(text).replace("Z", ""))
    t = (t + timedelta(microseconds=500_000)).replace(microsecond=0)
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse(body: bytes) -> dict:
    """The file's rows: every [PM] set with its catalog number, name without the mark, epoch and three elements
    (mean motion in revs a day, eccentricity, inclination in degrees), and the file's counts."""
    rows = json.loads(body.decode("utf-8"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("CelesTrak's Intelsat file held no element sets")
    pm, sats = [], set()
    for r in rows:
        norad = int(r["NORAD_CAT_ID"])
        sats.add(norad)
        name = str(r.get("OBJECT_NAME") or "").strip()
        if not name.endswith(MARK):
            continue
        pm.append({"norad": norad, "name": name[:-len(MARK)].strip(), "epoch": _epoch(r["EPOCH"]),
                   "n": float(r["MEAN_MOTION"]), "e": float(r["ECCENTRICITY"]), "i": float(r["INCLINATION"]),
                   "source": str(r.get("DATA_SOURCE") or "")})
    return {"sets_in_file": len(rows), "satellites_in_file": len(sats), "pm": pm}


def merge(store: dict | None, doc: dict, read_at: str) -> dict:
    """Adds this read's [PM] sets to the kept ones. A set is keyed by catalog number and epoch; one seen again keeps
    its first sighting and gains a last one. A set that leaves the file is kept: the file shows only current sets."""
    store = dict(store or {})
    sets = dict(store.get("sets") or {})
    for s in doc["pm"]:
        key = f"{s['norad']}|{s['epoch']}"
        old = sets.get(key)
        sets[key] = {**s, "first_seen": old["first_seen"] if old else read_at, "last_seen": read_at}
    return {"format": FORMAT, "credit": CREDIT, "url": URL, "first_read": store.get("first_read") or read_at,
            "reads": int(store.get("reads") or 0) + 1, "last_read": read_at, "sets": sets}


def summary(store: dict, doc: dict, read_at: str) -> dict:
    """The snapshot's counts: what this read held and what has been kept. No element set is published."""
    now = datetime.fromisoformat(read_at.replace("Z", "+00:00"))
    sets = (store.get("sets") or {}).values()
    ahead = sum(1 for s in doc["pm"] if datetime.fromisoformat(s["epoch"].replace("Z", "+00:00")) > now)
    return {"read_at": read_at, "credit": CREDIT, "sets_in_file": doc["sets_in_file"],
            "satellites_in_file": doc["satellites_in_file"], "pm_in_file": len(doc["pm"]), "pm_epoch_ahead": ahead,
            "pm_kept": len(store.get("sets") or {}), "pm_satellites_kept": len({s["norad"] for s in sets}),
            "first_read": store.get("first_read"), "reads": store.get("reads")}

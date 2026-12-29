"""Navigation satellites' manoeuvres, as listed by CODE (doctrine/method.md, "Navigation satellite manoeuvres").

The Center for Orbit Determination in Europe (CODE) at the University of Bern computes precise orbits of navigation
satellites. It keeps a yearly file of the times at which it treats a satellite's orbit as broken by a manoeuvre. Orbit
reads that file once a UTC day, in memory, and keeps the satellite and the time of each manoeuvre. The file itself is not
stored or published: the university's notice allows quoting with credit, not copies on other servers.

IGS's satellite metadata (orbit/navhealth.py) says which satellite held each broadcast number (PRN) at the manoeuvre's own
time, so a number that later moved to another satellite still names the right one. Standard library only.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone

from orbit import navhealth

SCHEMA = "orbit-nav-maneuvers/1"
FILE_URL = "https://www.aiub.unibe.ch/download/BSWUSER54/CONFIG/SAT_{}.CRX"
LINK = "https://www.aiub.unibe.ch/research/code___analysis_center/index_eng.html"
CITATION = ("Manoeuvre times: Center for Orbit Determination in Europe (CODE), Astronomical Institute, University of Bern, yearly "
            "satellite problem file. Satellite numbers: International GNSS Service (IGS) and its contributing organizations")
# CODE numbers a satellite by hundreds for the system and the PRN within it, as in the Bernese GNSS Software.
LETTER = {0: "G", 1: "R", 2: "E", 3: "S", 4: "C", 5: "J"}
HEAD = "SATELLITE PROBLEMS: MANEUVERS"
LEGEND = re.compile(r"SATELLITE MANEUVER\s+0\s")
ROW = re.compile(r"\s*([+-]?)(\d{1,3})\s+(\d+)\s+(\d+)\s+(\d{4}) (\d\d) (\d\d) (\d\d) (\d\d) (\d\d)(?:\s|$)")
MANEUVER, SATELLITE_CHANGE = 0, 5   # problem 0 is a manoeuvre; its action 5 allows for a change of satellite instead
ROUND_S = 15            # a time this close to a quarter hour reads as rounded, so it is marked approximate
MIN_KEEP = 0.5          # a file with under half the manoeuvres listed at the last reading is refused as short
MIN_ROWS = 6            # with fewer listed than this, early in a year, any may go

NOTE = ("CODE lists the time at which it treats a satellite's orbit as broken by a manoeuvre. The list gives no size, direction, "
        "duration or reason.")
LIMITS = (
    "CODE makes the list for its own orbit processing and does not say it is complete. A satellite that is not in it may still "
    "have manoeuvred. The 2026 file, read on 28 December 2026, names no Galileo manoeuvre and none by a geostationary satellite.",
    "A row can come, change or go days after the manoeuvre. A row that leaves the file is kept here and marked as withdrawn.",
    "The file does not say whether a time is the start or the middle of the manoeuvre, nor which clock it uses. GPS time, "
    "which this kind of processing normally uses, is 18 seconds ahead of UTC.",
    f"A time within {ROUND_S} seconds of a quarter hour is marked approximate, because it looks rounded. About one exact time in "
    "30 would be marked by chance.",
    "The satellite is the one IGS lists on that broadcast number at that time. IGS corrects its dates for number changes later.",
)


def parse(body: bytes) -> list[dict]:
    """[{prn, at}] for each manoeuvre in one yearly file, in time order. A file without its heading or its key is refused."""
    text = body.decode("latin-1")
    if HEAD not in text[:200] or not LEGEND.search(text):
        raise ValueError(f"not CODE's satellite problem file: {text[:60].strip()!r}")
    out = {}
    for line in text.splitlines():
        m = ROW.match(line)
        if not m or int(m[3]) != MANEUVER or int(m[4]) == SATELLITE_CHANGE:
            continue
        number = int(m[2])
        letter = LETTER.get(number // 100)
        if letter is None or not number % 100:
            raise ValueError(f"unknown satellite number {number} in CODE's file")
        at = datetime(*(int(m[k]) for k in range(5, 11)), tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        out[(at, f"{letter}{number % 100:02d}")] = True
    return [{"prn": prn, "at": at} for at, prn in sorted(out)]


def years(now: datetime) -> list[int]:
    """The files to read: this year's, and in January last year's too, because rows come days late."""
    return [now.year] + ([now.year - 1] if now.month == 1 else [])


def merge(store: dict, year: int, rows: list[dict], read_at: str) -> dict:
    """One reading of a year's file into the store {"files", "rows"}. Nothing is dropped: a row that left the file stays,
    with the time of the first reading without it. Rows of another year in the file are left to that year's own file."""
    held = store.setdefault("rows", {})
    now_listed = {f"{r['prn']}|{r['at']}": r for r in rows if r["at"][:4] == str(year)}
    before = [k for k, r in held.items() if r["at"][:4] == str(year) and not r.get("withdrawn_at")]
    if len(before) >= MIN_ROWS and len(now_listed) < MIN_KEEP * len(before):
        raise ValueError(f"CODE's {year} file lists {len(now_listed)} manoeuvres against {len(before)} last time; "
                         "refusing a short reading")
    for k, r in now_listed.items():
        row = held.setdefault(k, {**r, "first_read": read_at})
        row.pop("withdrawn_at", None)
    for k in before:
        if k not in now_listed:
            held[k]["withdrawn_at"] = read_at
    return store


def holder(meta: dict | None, prn: str, at: str) -> dict:
    """The satellite IGS lists on a broadcast number at a time, or {} when it lists none."""
    for p, svn, since, until in (meta or {}).get("prn") or []:
        if p == prn and (since or "") <= at and (until is None or at < until):
            return {"svn": svn, **(meta["satellites"].get(svn) or {})}
    return {}


def approximate(at: str) -> bool:
    """Whether a time looks rounded: within ROUND_S seconds of a quarter hour."""
    s = (int(at[14:16]) * 60 + int(at[17:19])) % 900
    return min(s, 900 - s) <= ROUND_S


def public(store: dict, meta: dict | None) -> dict:
    """/data/nav-maneuvers.json and the snapshot's `navburns`: every manoeuvre held, newest first."""
    if not store.get("rows"):
        return {}
    rows, gone = [], []
    for r in sorted(store["rows"].values(), key=lambda r: (r["at"], r["prn"]), reverse=True):
        who = holder(meta, r["prn"], r["at"])
        name, country = navhealth.SYSTEMS.get(r["prn"][0], ("SBAS", None))
        row = {"at": r["at"], "approximate": approximate(r["at"]), "system": name, "country": country, "prn": r["prn"],
               "norad": who.get("norad"), "name": who.get("name"), "cospar": who.get("cospar"), "svn": who.get("svn"),
               "block": who.get("block"), "first_read": r["first_read"]}
        (gone if r.get("withdrawn_at") else rows).append(row | ({"withdrawn_at": r["withdrawn_at"]} if r.get("withdrawn_at") else {}))
    files = store["files"]
    newest = max(files, key=int)
    count: dict[str, dict[str, int]] = {}
    for r in rows:
        year = count.setdefault(r["at"][:4], {})
        year[r["system"]] = year.get(r["system"], 0) + 1
    return {"schema": SCHEMA, "read_at": store["checked_at"], "first_read": min(r["first_read"] for r in store["rows"].values()),
            "note": NOTE, "limits": list(LIMITS), "attribution": CITATION, "link": LINK,
            "source": {"url": FILE_URL.format(newest), "last_modified": files[newest].get("last_modified")},
            "metadata": {"url": navhealth.META_URL, "release": (meta or {}).get("release"),
                         "last_modified": (meta or {}).get("last_modified")},
            "counts": dict(sorted(count.items(), reverse=True)), "maneuvers": rows, "withdrawn": gone}

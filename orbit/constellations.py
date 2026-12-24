"""Communications constellations by status, from GCAT's SatType string (doctrine/method.md, "Constellation counts").

GCAT's `Type` is a 12-byte string. Byte 8 is its "Failure flag/Constellation status flag": one letter for where GCAT's
author reads a satellite to be, from its orbit. Orbit counts those letters for each constellation at every GCAT reading,
keeps the counts in the daily archive, and gives the change over 1, 7 and 30 days. No request of its own: the catalog
lane has already downloaded the tables.

A letter is one analyst's reading of an orbit. It is not an operator's statement of service.
"""
from __future__ import annotations

import re
from collections import Counter
from datetime import date, timedelta

from orbit import gcat

SCHEMA = "orbit-constellations/1"
SITE = "https://orbit.theintelligence.company"
PAGE = f"{SITE}/constellations"
DEFINITIONS = "https://planet4589.org/space/gcat/web/intro/type.html"   # the letters, read 23 Dec 2026
GCAT_PAGES = "https://planet4589.org/space/con/"

# (key, name shown, GCAT `Name` pattern, GCAT's own page). Keys are the satellite map's (satmap.CONSTELLATIONS) where it has one.
MEMBERS = (
    ("starlink", "Starlink", re.compile(r"^(Starlink|Tintin)\b"), "star"),
    ("oneweb", "OneWeb", re.compile(r"^OneWeb\b"), "ow"),
    ("kuiper", "Amazon Leo (Kuiper)", re.compile(r"^Kuiper\b"), "kp"),
    ("guowang", "Guowang (Xingwang)", re.compile(r"^(Xingwang|WHDW)\b"), "xw"),
    ("qianfan", "Qianfan", re.compile(r"^Qianfan\b"), "qf"),
    ("rassvet", "Rassvet", re.compile(r"^Rassvet\b"), "ras"),
    ("iridium", "Iridium", re.compile(r"^Iridium\b(?! MFS)"), "iri"),   # MFS: Chinese mass models flown before Iridium
    ("globalstar", "Globalstar", re.compile(r"^Globalstar\b"), "gbl"),
)
# GCAT's meanings of byte 8 for a satellite in orbit, shortened from DEFINITIONS and the notes on its constellation pages.
LETTERS = {
    "O": "in operational orbit",
    "A": "ascending: orbit raising to the operational orbit (or lowering from a high drift orbit)",
    "D": "in a plane drift orbit",
    "T": "slightly, and possibly for a time, out of the operational constellation",
    "S": "used for special tests outside the main constellation",
    "U": "apparently malfunctioning, held in an intermediate orbit",
    "L": "removed far from the operational constellation by lowering or raising the orbit",
    "R": "actively lowering its orbit to reentry",
    "F": "failed early, before reaching the operational orbit",
    "M": "failed in the operational orbit, in uncontrolled decay",
    "G": "retired to a graveyard orbit",
}
GROUPS = {"operational": "O", "raising": "A", "drifting": "D", "off_station": "TSUL", "retiring": "R", "failed": "FM",
          "graveyard": "G"}
GROUP_OF = {letter: g for g, letters in GROUPS.items() for letter in letters}
COUNTS = ("in_orbit", "working", *GROUPS, "unstated")   # what the archive keeps and a change is given for
IN_ORBIT = ("O", "OX", "AO")                           # GCAT Status, as gcat.hygiene
PERIODS = {"1d": (1, 1), "7d": (7, 2), "30d": (30, 3)}   # days back, and how many days further back a count may be
MAX_UNSTATED = 0.5   # more than this share with no letter: the column has changed, so nothing is counted
HISTORY_DAYS = 40
NOTE = ("GCAT's status letters are one analyst's reading of each satellite's orbit, not an operator's statement of service: "
        "a satellite outside the operational orbit may be providing service, and one in it may not be.")
LIMITS = (
    "Counts are of satellites GCAT lists in orbit. Satellites lost in a launch failure are in a GCAT table Orbit does not read.",
    "A satellite belongs to a constellation by its GCAT name. Test satellites with other names are left out.",
    "GCAT marks letters by hand and in batches, so a change over one day can hold several days of orbit changes. "
    "GCAT says it seldom marks Starlink's short moves (T).",
    "A day on which Orbit read no new copy of GCAT has no count.",
)


def status_letter(sattype: str | None) -> str | None:
    """Byte 8 of GCAT's SatType. Trailing blanks are lost when the table is read, so the string is padded back.
    Blank and '-' are GCAT's two ways to write nothing; '*' and digits mark launches and debris, not a status."""
    c = (sattype or "").ljust(12)[7]
    return c if c in LETTERS else None


def member(o: dict) -> str | None:
    """The constellation a GCAT object belongs to. Byte 1 P with byte 2 blank is a satellite in its own right (not an
    alias entry PA, a pressurized ship or module PP, or a non-standard payload PX); byte 4 D is a dummy satellite."""
    t = (o.get("sattype") or "").ljust(12)
    if t[0] != "P" or t[1] not in " -" or t[3] == "D":
        return None
    return next((key for key, _, rx, _ in MEMBERS if rx.search(o.get("name") or "")), None)


def read(objs: list[dict], today: date, read_at: str, gcat_updated: str | None) -> dict:
    """Counts per constellation from one GCAT reading (gcat.objects). {} with a note when the letters are not there."""
    rows: dict[str, list[dict]] = {key: [] for key, *_ in MEMBERS}
    for o in objs:
        if key := member(o):
            rows[key].append(o)
    out, total, unstated = [], 0, 0
    for key, name, _, page in MEMBERS:
        up = [o for o in rows[key] if o["status"] in IN_ORBIT]
        if not up:
            continue
        letters = Counter(status_letter(o["sattype"]) for o in up)
        groups = {g: sum(letters[x] for x in xs) for g, xs in GROUPS.items()}
        state = Counter(o["state"] for o in up).most_common(1)[0][0]
        total, unstated = total + len(up), unstated + letters[None]
        out.append({
            "key": key, "name": name, "state": state, "country": gcat.iso_country(state), "in_orbit": len(up),
            "working": len(up) - groups["failed"] - groups["graveyard"], **groups, "unstated": letters[None],
            "by_letter": {x: letters[x] for x in LETTERS if letters[x]},
            "dated": {f"{n}d": {"launched": _dated(rows[key], "ldate", today, n),
                                "reentered": _dated([o for o in rows[key] if o["status"] in gcat.REENTERED], "ddate", today, n)}
                      for n in (7, 30)},
            "gcat_page": f"{GCAT_PAGES}{page}/stats.html"})
    if not total or unstated > MAX_UNSTATED * total:
        return {"read_at": read_at, "gcat_updated": gcat_updated, "constellations": [],
                "note": f"{unstated} of {total} satellites carry no status letter; nothing counted"}
    return {"read_at": read_at, "gcat_updated": gcat_updated, "constellations": out}


def _dated(rows: list[dict], field: str, today: date, days: int) -> int:
    since = (today - timedelta(days=days)).isoformat()
    return sum(1 for o in rows if (d := gcat.vague_date(o[field])["date"]) and since < d <= today.isoformat())


def day_counts(block: dict | None) -> dict | None:
    """What the daily archive keeps of a reading: None when it counted nothing, so the day has no count."""
    if not (block or {}).get("constellations"):
        return None
    return {"read_at": block["read_at"], "gcat_updated": block["gcat_updated"],
            "counts": {c["key"]: {k: c[k] for k in COUNTS} for c in block["constellations"]}}


def _days(doc: dict | None) -> dict[str, dict]:
    return {d: x["constellations"] for d, x in ((doc or {}).get("days") or {}).items() if x.get("constellations")}


def add_changes(block: dict | None, doc: dict | None) -> None:
    """Set each constellation's `change`: this reading less the newest kept count at least 1, 7 or 30 days older, no
    more than 1, 2 or 3 days older again (`since` names the day it was). None when the archive holds no such count."""
    if not (block or {}).get("constellations"):
        return
    at, kept = date.fromisoformat(block["read_at"][:10]), _days(doc)
    for c in block["constellations"]:
        c["change"] = {}
        for period, (back, slack) in PERIODS.items():
            day = next((d for k in range(back, back + slack + 1)
                        if (d := (at - timedelta(days=k)).isoformat()) in kept and c["key"] in kept[d]["counts"]), None)
            old = kept[day]["counts"][c["key"]] if day else None
            c["change"][period] = {"since": day, **{k: c[k] - old[k] for k in COUNTS if k in old}} if old else None


def public(snap: dict, doc: dict | None) -> dict:
    """/data/constellations.json: the newest counts, their changes, GCAT's definitions and the last 40 days' counts."""
    block, kept = snap.get("constellations") or {}, _days(doc)
    return {"schema": SCHEMA, "generated_at": snap.get("generated_at"), "read_at": block.get("read_at"),
            "gcat_updated": block.get("gcat_updated"), "attribution": gcat.CITATION, "definitions": DEFINITIONS,
            "note": NOTE, "limits": list(LIMITS), "letters": LETTERS, "groups": {g: list(x) for g, x in GROUPS.items()},
            "constellations": block.get("constellations") or [], **({"empty": block["note"]} if block.get("note") else {}),
            "days": {d: kept[d] for d in sorted(kept)[-HISTORY_DAYS:]}}


def _signed(n: int) -> str:
    return f"{n:+,}" if n else "no change"


def _line(c: dict) -> str:
    parts = [f"{c[k]:,} {word}" for k, word in (("raising", "raising"), ("drifting", "in plane drift"),
             ("off_station", "off station"), ("retiring", "lowering to reentry"), ("failed", "failed"),
             ("graveyard", "in graveyard orbit"), ("unstated", "with no letter")) if c[k]]
    week = (c.get("change") or {}).get("7d")
    moved = f"; operational {_signed(week['operational'])} since {week['since']}" if week else ""
    return f"{c['name']}: {c['operational']:,} of {c['in_orbit']:,} in operational orbit" + (
        f" ({', '.join(parts)})" if parts else "") + moved


def item(block: dict | None) -> dict | None:
    """The one feed item's own properties; orbit/feed.py adds the contract's. None when there are no counts."""
    rows = (block or {}).get("constellations") or []
    if not rows:
        return None
    top = sorted(rows, key=lambda c: -c["operational"])
    return {
        "id": "orbit:constellations:communications", "subject_id": "orbit:constellations:communications",
        "title": "Satellites in operational orbit by GCAT's reading: " + ", ".join(
            f"{c['name']} {c['operational']:,}" for c in top[:5]),
        "summary": ". ".join(_line(c) for c in top) + f". {NOTE}",
        "measures": {"gcat_updated": block["gcat_updated"], "constellations": {
            c["key"]: {**{k: c[k] for k in COUNTS}, "change": c.get("change") or {}} for c in rows}},
        "link": PAGE, "visual": {"type": "table", "url": PAGE},
    }

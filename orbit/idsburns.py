"""Low-orbit manoeuvres as the missions record them, from the International DORIS Service (doctrine/method.md, "Low-orbit
manoeuvres against the missions' own records").

IDS keeps a file for each satellite that carries a DORIS receiver: one line for each manoeuvre, with the middle time, duration
and velocity change of every burn. Orbit scores its own change detection against them (tools/leo_burn_score.py). The files
are read, never stored or published: no licence covers them. Standard library only.

The files' times are TAI, which has no leap seconds. UTC has been 37 seconds behind it since 1 January 2017.
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

FILE_URL = "https://ids-doris.org/documents/BC/satellites/{}man.txt"
LINK = "https://ids-doris.org/documents/BC/satellites/"
CITATION = ("Manoeuvre records: International DORIS Service (IDS). Willis et al. 2015, The International DORIS Service (IDS), recent "
            "developments in preparation for ITRF2013, DOI 10.1007/1345_2015_164")
# The files that still change, by the satellite's name in them: (file, catalog number, name).
SATELLITES = {"CRYO2": ("cs2", 36508, "CryoSat-2"), "HY-2C": ("h2c", 46469, "HY-2C"), "HY-2D": ("h2d", 48621, "HY-2D"),
              "JASO3": ("ja3", 41240, "Jason-3"), "SARAL": ("srl", 39086, "SARAL"), "SEN3A": ("s3a", 41335, "Sentinel-3A"),
              "SEN3B": ("s3b", 43437, "Sentinel-3B"), "SEN3C": ("s3c", 100690, "Sentinel-3C"),
              "SEN6A": ("s6a", 46984, "Sentinel-6A"), "SEN6B": ("s6b", 66514, "Sentinel-6B"), "SWOT1": ("swo", 54754, "SWOT")}
# TAI less UTC in seconds from each date (IERS Bulletin C). Only the years these files cover.
LEAP = ((datetime(2017, 1, 1), 37), (datetime(2015, 7, 1), 36), (datetime(2012, 7, 1), 35), (datetime(2009, 1, 1), 34),
        (datetime(2006, 1, 1), 33), (datetime(1999, 1, 1), 32))
BURN_WORDS = 15     # numbers a burn takes in a line: its middle time (5), duration, velocity change (3), accelerations (6)
ORDERS = {"006", "007"}     # both give the velocity change as radial, along-track, cross-track


def tai_to_utc(t: datetime) -> datetime:
    """A naive TAI time as UTC. The step falls at 0h UTC, so the time is taken back first and then compared."""
    for since, seconds in LEAP:
        utc = t - timedelta(seconds=seconds)
        if utc >= since:
            return utc.replace(tzinfo=timezone.utc)
    raise ValueError(f"no leap second value held for {t}")


def _when(w: list[str]) -> datetime:
    return tai_to_utc(datetime(int(w[0]), 1, 1) + timedelta(days=int(w[1]) - 1, hours=int(w[2]), minutes=int(w[3]),
                                                            seconds=float(w[4])))


def parse(body: bytes, satellite: str) -> list[dict]:
    """[{from, to, burns: [{at, seconds, radial, along, cross}]}] in UTC and m/s, one for each line, in time order. A file of another
    satellite, an unknown axis order or a line that is not as long as its burn count says is refused."""
    out = []
    for line in body.decode("ascii").splitlines():
        w = line.split()
        if not w:
            continue
        if w[0] != satellite:
            raise ValueError(f"expected {satellite}, found {w[0][:12]!r}")
        if len(w) < 11 or w[9] not in ORDERS:
            raise ValueError(f"unknown line layout for {satellite}: {line[:48]!r}")
        n, rest = int(w[10]), w[11:]
        if n < 1 or len(rest) != n * BURN_WORDS:
            raise ValueError(f"{satellite}: {n} burns announced, {len(rest)} numbers found")
        burns = []
        for k in range(n):
            b = rest[k * BURN_WORDS:(k + 1) * BURN_WORDS]
            burns.append({"at": _when(b), "seconds": float(b[5]), "radial": float(b[6]), "along": float(b[7]), "cross": float(b[8])})
        out.append({"from": min(b["at"] - timedelta(seconds=b["seconds"] / 2) for b in burns),
                    "to": max(b["at"] + timedelta(seconds=b["seconds"] / 2) for b in burns), "burns": burns})
    if not out:
        raise ValueError(f"no manoeuvres in the file of {satellite}")
    return sorted(out, key=lambda m: m["from"])


def total_ms(m: dict) -> float:
    """The burns' velocity changes added up, m/s."""
    return sum(math.sqrt(b["radial"] ** 2 + b["along"] ** 2 + b["cross"] ** 2) for b in m["burns"])


def net_ms(m: dict, rev_day: float) -> dict:
    """What the burns leave together, m/s: {along, cross, net}. Along-track parts add with their sign. Cross-track parts add as
    vectors turned by the angle travelled since the first burn: the same burn half an orbit later undoes the first."""
    first = m["burns"][0]["at"]
    along = sum(b["along"] for b in m["burns"])
    x = y = 0.0
    for b in m["burns"]:
        u = 2 * math.pi * rev_day * (b["at"] - first).total_seconds() / 86400.0
        x, y = x + b["cross"] * math.cos(u), y + b["cross"] * math.sin(u)
    cross = math.hypot(x, y)
    return {"along": along, "cross": cross, "net": math.hypot(along, cross)}

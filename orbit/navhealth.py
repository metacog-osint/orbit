"""Navigation constellation health, one UTC day at a time (doctrine/method.md, "Navigation satellite health").

Every navigation satellite sends a health field in its own broadcast message. The International GNSS Service (IGS) merges the
messages its stations received in a day into one RINEX 3 file. Orbit reads that file once, after the day has ended, and says which GPS,
GLONASS, Galileo, BeiDou, QZSS and NavIC satellites it holds, which were flagged unhealthy, and when. IGS's satellite
metadata file ties each broadcast number (PRN) to a catalog number.

A flag is the operator's own statement about its satellite. It is not a measurement, and it says nothing of interference.

QZSS is given as raw values only: its field holds a bit per signal, and the document that defines the bits has not been read.
SBAS is left out: its field is a mask, not a yes or no. Standard library only.
"""
from __future__ import annotations

import ftplib
import gzip
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from orbit import fetch

SCHEMA = "orbit-navhealth/1"
DAY_SCHEMA = "orbit-navhealth-day/1"
SITE = "https://orbit.theintelligence.company"
PAGE = f"{SITE}/constellations#navigation-health"
DAY_URL = "ftp://gssc.esa.int/gnss/data/daily/{0:%Y}/{0:%j}/BRDC00IGS_R_{0:%Y%j}0000_01D_MN.rnx.gz"
META_URL = "https://files.igs.org/pub/station/general/igs_satellite_metadata.snx"
CITATION = ("Broadcast messages and satellite metadata: International GNSS Service (IGS) and its contributing organizations; "
            "daily file from the IGS data centre at ESA's GNSS Science Support Centre")

# RINEX letter: (name, ISO country of the operator or None). Galileo is the European Union's, which has no country code.
SYSTEMS = {"G": ("GPS", "US"), "R": ("GLONASS", "RU"), "E": ("Galileo", None), "C": ("BeiDou", "CN"), "J": ("QZSS", "JP"),
           "I": ("NavIC", "IN")}
RAW_ONLY = ("J",)
READY_HOUR = 18         # a day's file was seen on the server from about 20:00 UTC the next day; not asked for before this
LOOKBACK_DAYS = 14      # a day not held is asked for again until it is this old
FILES_PER_RUN = 2
MIN_SATELLITES = 90     # fewer in the file, or none of its messages in the day's last two hours, and it is not whole yet
MIN_META_ROWS = 200     # the metadata file held 295 satellites and 410 PRN rows on 11 Dec 2026
MIN_MESSAGES = 4        # fewer in a day: too few to call the day, so no share and no change is given
PREVIOUS_DAYS = 3       # a change is against the newest held day before it, no more than this many days back
CHANGE_DAYS = 14        # the page's list
FEED_DAYS = 2           # changes of the newest this many days are feed items
GROUP_OVER = 6          # more changes of one kind in one system on one day than this make one item together
E_FNAV, E_INAV = 1 << 1, (1 << 0) | (1 << 2)    # Galileo data sources (RINEX 3, broadcast orbit 5): E5a; E1B or E5b

NOTE = ("A health flag is the operator's own statement in the satellite's broadcast. It does not say why, and it does not measure "
        "interference: a satellite can read healthy while its signals are jammed on the ground.")
LIMITS = (
    "The file holds what IGS's stations received and merged. A satellite missing from it was not necessarily off the air.",
    "Shares count messages, not time: GLONASS sends a new one each half hour, BeiDou and QZSS about each hour, GPS about each "
    "two hours, Galileo about each ten minutes.",
    "Times are the messages' own reference times, which for GPS can be up to two hours ahead of the first broadcast. Each "
    "system keeps its own clock, within 18 seconds of UTC.",
    "Galileo: flagged when E1, E5a or E5b reads \"out of service\" or \"currently in test\". GPS and NavIC: any value but 0. "
    "GLONASS and BeiDou: their one health bit; both systems have further status fields this file does not carry.",
    "QZSS is given as raw values. Its field has a bit per signal, and satellites their operator lists as in service send "
    "values other than 0, so a value is not read as healthy or unhealthy here.",
    f"A satellite with fewer than {MIN_MESSAGES} messages in the day is listed and not judged.",
    "Catalog numbers are as IGS listed them when the day was read. IGS corrects its dates for PRN changes later.",
)


class NotReady(RuntimeError):
    """The day's file is not on the server yet, or is not whole."""


# --- reading -------------------------------------------------------------------------------------------------------

def ftp_get(url: str, timeout: int = 90) -> bytes:
    """One file by anonymous FTP (passive). NotReady when the server says it has no such file (550)."""
    u = urllib.parse.urlparse(url)
    parts: list[bytes] = []
    with ftplib.FTP(u.hostname, timeout=timeout) as ftp:
        ftp.login()
        try:
            ftp.retrbinary(f"RETR {u.path}", parts.append)
        except ftplib.error_perm as exc:
            if str(exc).startswith("550"):
                raise NotReady("not on the server yet") from exc
            raise
    return b"".join(parts)


def get_if_changed(url: str, etag: str | None, modified: str | None, timeout: int = 60) -> tuple[bytes | None, dict]:
    """(body, {etag, last_modified}); body is None when the server says the file has not changed (304)."""
    headers = {"User-Agent": fetch.UA, "Accept": "*/*"}
    if etag:
        headers["If-None-Match"] = etag
    if modified:
        headers["If-Modified-Since"] = modified
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as resp:
            return resp.read(), {"etag": resp.headers.get("ETag"), "last_modified": resp.headers.get("Last-Modified")}
    except urllib.error.HTTPError as exc:
        if exc.code == 304:
            return None, {"etag": etag, "last_modified": modified}
        raise


def _sinex_time(s: str) -> str | None:
    """SINEX yyyy:ddd:sssss as an ISO time; 0000:000:00000 is an open end."""
    y, d, sec = (int(x) for x in s.split(":"))
    if not y:
        return None
    return (datetime(y, 1, 1, tzinfo=timezone.utc) + timedelta(days=d - 1, seconds=sec)).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_metadata(body: bytes) -> dict:
    """{"release", "satellites": {svn: {...}}, "prn": [[prn, svn, from, to]]} from IGS's satellite metadata (SINEX)."""
    block, sats, prns, release = None, {}, [], None
    for line in body.decode("utf-8", "replace").splitlines():
        if m := re.match(r" DESCRIPTION .*release (\d+)", line):
            release = m[1]
        if line[:1] in "+-":
            block = line[1:].strip() if line[0] == "+" else None
        elif line[:1] != " " or not line.strip():
            continue
        elif block == "SATELLITE/IDENTIFIER":
            comment = line[42:].strip()
            norad = line[16:22].strip()
            sats[line[1:5]] = {"cospar": line[6:15].strip() or None, "norad": int(norad) if norad.isdigit() else None,
                               "block": line[23:38].strip() or None,
                               "name": comment.split(";", 1)[1].strip() if ";" in comment else None}
        elif block == "SATELLITE/PRN":
            svn, since, until, prn = line.split()[:4]
            prns.append([prn, svn, _sinex_time(since), _sinex_time(until)])
    if min(len(sats), len(prns)) < MIN_META_ROWS:
        raise ValueError(f"IGS metadata read {len(sats)} satellites and {len(prns)} PRN rows; refusing a short reading")
    return {"release": release, "satellites": sats, "prn": prns}


def holders(meta: dict, day: str) -> dict[str, dict]:
    """{prn: its satellite} at the end of a UTC day (the later holder when a PRN changed hands within it)."""
    end = f"{day}T23:59:59Z"
    out: dict[str, dict] = {}
    for prn, svn, since, until in sorted(meta["prn"], key=lambda r: r[2] or ""):
        if prn[0] in SYSTEMS and (since or "") <= end and (until is None or until > end):
            out[prn] = {"svn": svn, "since": since, **(meta["satellites"].get(svn) or {})}
    return out


def _value(line: str, k: int) -> float | None:
    s = line[4 + 19 * k:23 + 19 * k].strip().replace("D", "E").replace("d", "e")
    return float(s) if s else None


def flags(system: str, code: int, sources: int = 0) -> list[str]:
    """What a health value flags, as signal names, or ["satellite"] where the field is one statement for all of it.

    RINEX 3.04 tables A6, A8, A10, A14 and A18 give the places; the meanings are the interface documents':
    GPS (IS-GPS-200N, 20.3.3.3.1.4): 6 bits, the first "some or all LNAV data are bad", five a code whose 0 is "All Signals OK".
    Galileo (OS SIS ICD 2.2, tables 81 and 84): two bits per signal, 0 "Signal OK", 1 "Signal out of service", 2 "Signal in
    Extended Operations Mode", 3 "Signal Component currently in Test"; and a data validity bit, 1 "Working without
    guarantee". 1 and 3 flag; 2 and the validity bit stay in the raw value. Only the fields the message's own
    source fills are read (`sources`)."""
    if system == "E":
        fields = ([("E5a", 4)] if sources & E_FNAV else []) + ([("E1", 1), ("E5b", 7)] if sources & E_INAV else [])
        return [name for name, shift in fields if (code >> shift) & 3 in (1, 3)]
    if system == "I":
        return [name for name, bit in (("S", 1), ("L5", 2)) if code & bit]
    return ["satellite"] if code else []


def parse_day(body: bytes, day: str) -> dict[str, dict]:
    """{prn: {"epochs": {time: set of what is flagged}, "codes": Counter}} for the messages dated inside the day.

    The file also holds the last half hour of the day before and the first message of the day after; those belong to
    their own days. A message is one reference time: Galileo's F/NAV and I/NAV messages of one time count once."""
    lines = gzip.decompress(body).decode("ascii", "replace").split("\n")
    if lines[0][:9].strip()[:2] != "3." or lines[0][20:21] != "N":
        raise ValueError(f"not a RINEX 3 navigation file: {lines[0][:60].strip()}")
    i = next(k for k, x in enumerate(lines) if "END OF HEADER" in x) + 1
    out: dict[str, dict] = {}
    while i < len(lines):
        head, i = lines[i], i + 1
        orbit = []
        while i < len(lines) and lines[i][:4] == "    ":
            orbit.append(lines[i])
            i += 1
        system = head[:1]
        if system not in SYSTEMS or len(orbit) < (1 if system == "R" else 6):   # SBAS, or a record cut short
            continue
        t = head[4:23].split()
        at = "{}-{}-{}T{}:{}:{}Z".format(*(x.zfill(2) for x in t))
        if at[:10] != day:
            continue
        code = _value(orbit[0], 3) if system == "R" else _value(orbit[5], 1)
        if code is None:
            continue
        sources = int(_value(orbit[4], 1) or 0) if system == "E" else 0
        row = out.setdefault(head[:3].replace(" ", "0"), {"epochs": {}, "codes": Counter()})
        row["epochs"].setdefault(at, set()).update(flags(system, int(code), sources))
        row["codes"][str(int(code))] += 1
    last = max((t for r in out.values() for t in r["epochs"]), default="")
    if len(out) < MIN_SATELLITES or last < f"{day}T22:00:00Z":
        raise NotReady(f"the file holds {len(out)} satellites to {last or 'no time'}: not whole yet")
    return out


def day_record(body: bytes, meta: dict, day: str, read_at: str, sha256: str | None = None) -> dict:
    """The public file for one day, from the merged file and the metadata as read."""
    heard, held = parse_day(body, day), holders(meta, day)
    rows = []
    for prn in sorted(heard, key=lambda p: (list(SYSTEMS).index(p[0]), p)):
        r, who = heard[prn], held.get(prn) or {}
        times = sorted(r["epochs"])
        bad = [t for t in times if r["epochs"][t]]
        raw = prn[0] in RAW_ONLY
        few = len(times) < MIN_MESSAGES
        rows.append({
            "prn": prn, "system": SYSTEMS[prn[0]][0], "norad": who.get("norad"), "name": who.get("name"),
            "cospar": who.get("cospar"), "svn": who.get("svn"), "block": who.get("block"), "prn_since": who.get("since"),
            "messages": len(times), "flagged": None if raw else len(bad),
            "share": None if raw or few else round(len(bad) / len(times), 3),
            **({"first_flagged": bad[0], "last_flagged": bad[-1], "flagged_at_end": bad[-1] == times[-1],
                "signals": sorted({s for t in bad for s in r["epochs"][t]})} if bad and not raw else {}),
            "codes": dict(sorted(r["codes"].items(), key=lambda kv: int(kv[0])))})
    absent = [{"prn": p, "system": SYSTEMS[p[0]][0], "norad": w.get("norad"), "name": w.get("name")}
              for p, w in sorted(held.items()) if p not in heard]
    return {"schema": DAY_SCHEMA, "day": day, "read_at": read_at, "note": NOTE,
            "source": {"url": DAY_URL.format(date.fromisoformat(day)), "bytes": len(body), "sha256": sha256},
            "metadata": {"url": META_URL, "release": meta.get("release"), "last_modified": meta.get("last_modified")},
            "attribution": CITATION, "systems": system_counts(rows, absent), "satellites": rows, "not_in_file": absent}


def system_counts(rows: list[dict], absent: list[dict]) -> list[dict]:
    out = []
    for letter, (name, country) in SYSTEMS.items():
        mine = [r for r in rows if r["system"] == name]
        judged = [r for r in mine if r["share"] is not None]
        raw = letter in RAW_ONLY
        out.append({"system": name, "country": country, "in_file": len(mine),
                    "flagged_all_day": None if raw else sum(r["share"] == 1 for r in judged),
                    "flagged_part_of_day": None if raw else sum(0 < r["share"] < 1 for r in judged),
                    "not_flagged": None if raw else sum(r["share"] == 0 for r in judged),
                    "too_few_messages": None if raw else len(mine) - len(judged),
                    "not_in_file": [a["prn"] for a in absent if a["system"] == name]})
    return out


# --- days, runs and changes ----------------------------------------------------------------------------------------

def wanted(held, now: datetime, asked: dict | None = None) -> list[str]:
    """The days to ask for this run: ended, their file due, not held, and no older than LOOKBACK_DAYS.

    The newest of them always, then those asked longest ago (`asked`: {day: time last asked}; never asked comes first,
    newer before older), so that newer days with no file yet do not stand in front of older ones."""
    newest = (now - timedelta(days=1, hours=READY_HOUR)).date()
    days = [(newest - timedelta(days=k)).isoformat() for k in range(LOOKBACK_DAYS)]
    missing = [d for d in days if d not in held]
    rest = sorted(missing[1:], key=lambda d: (asked or {}).get(d, ""))
    return (missing[:1] + rest)[:FILES_PER_RUN]


def load_days(folder: Path) -> dict[str, dict]:
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(Path(folder).glob("????-??-??.json"))}


def _by_prn(doc: dict) -> dict[str, dict]:
    return {r["prn"]: r for r in doc["satellites"]}


def run_of_days(days: dict, day: str, prn: str) -> dict:
    """How long a satellite has been flagged on every day: {"days", "since", "at_least"}. The count stops at a day with no
    flag, another satellite on the PRN, or a day that is not held or says too little; for the last two it is `at_least`."""
    d, n, norad = date.fromisoformat(day), 0, _by_prn(days[day])[prn]["norad"]
    while True:
        doc = days.get((d - timedelta(days=n)).isoformat())
        r = _by_prn(doc).get(prn) if doc else None
        if not r or r["share"] is None or r["norad"] != norad or not r["share"]:
            break
        n += 1
    return {"days": n, "since": (d - timedelta(days=n - 1)).isoformat(),
            "at_least": not r or (r["share"] is None and r["norad"] == norad)}


def day_changes(days: dict, day: str) -> list[dict]:
    """What differs from the day before: `flagged` (flagged in the day, not at all the day before), `returned` (the reverse)
    and `reassigned` (IGS gives the PRN to another satellite). Each satellite is held against the newest of the
    PREVIOUS_DAYS days before that is held and has enough of its messages; with none it gives no change. QZSS gives no
    flag change: its values are not read as flags."""
    d, out = date.fromisoformat(day), []
    earlier = [(x, _by_prn(days[x])) for k in range(1, PREVIOUS_DAYS + 1) if (x := (d - timedelta(days=k)).isoformat()) in days]
    for r in days[day]["satellites"]:
        prev, p = next(((x, rows[r["prn"]]) for x, rows in earlier if r["prn"] in rows
                        and rows[r["prn"]]["messages"] >= MIN_MESSAGES), (None, None))
        if not p:
            continue
        base = {k: r.get(k) for k in ("prn", "system", "norad", "name", "messages", "flagged")} | {"day": day, "against": prev}
        if r["norad"] and p["norad"] and r["norad"] != p["norad"]:
            out.append({"change": "reassigned", **base, "was_norad": p["norad"], "was_name": p["name"], "prn_since": r["prn_since"]})
        elif r["share"] is None or p["share"] is None or bool(r["share"]) == bool(p["share"]):
            continue
        elif r["share"]:
            out.append({"change": "flagged", **base, **{k: r[k] for k in ("first_flagged", "last_flagged", "flagged_at_end", "signals")}})
        else:
            out.append({"change": "returned", **base, "was_flagged": run_of_days(days, prev, r["prn"])})
    return out


def public(days: dict[str, dict], checked: dict | None = None) -> dict:
    """/data/navhealth.json and the snapshot's `navhealth`: the newest day, its flagged satellites, and recent changes."""
    if not days:
        return {}
    newest = max(days)
    doc = days[newest]
    floor = (date.fromisoformat(newest) - timedelta(days=CHANGE_DAYS - 1)).isoformat()
    changes = [c for d in sorted(days, reverse=True) if d >= floor for c in day_changes(days, d)]
    flagged = [{k: v for k, v in r.items() if k not in ("cospar", "svn", "share", "prn_since")} | {
        "share": r["share"], "run": run_of_days(days, newest, r["prn"])} for r in doc["satellites"] if r["share"]]
    return {"schema": SCHEMA, "day": newest, "read_at": doc["read_at"], "first_day": min(days), "days_held": len(days),
            "note": NOTE, "limits": list(LIMITS), "attribution": CITATION, "source": doc["source"], "metadata": doc["metadata"],
            "systems": doc["systems"],
            "flagged": sorted(flagged, key=lambda r: (-r["share"], list(x[0] for x in SYSTEMS.values()).index(r["system"]), r["prn"])),
            "raw": [{k: r[k] for k in ("prn", "system", "norad", "name", "messages", "codes")}
                    for r in doc["satellites"] if r["prn"][0] in RAW_ONLY],
            "few": [{k: r[k] for k in ("prn", "system", "norad", "name", "messages", "flagged")}
                    for r in doc["satellites"] if r["flagged"] is not None and r["share"] is None],
            "not_in_file": doc["not_in_file"], "changes": changes,
            "day_files": f"{SITE}/data/navhealth/YYYY-MM-DD.json", **(checked or {})}


# --- feed ----------------------------------------------------------------------------------------------------------

def _day_words(day: str) -> str:
    return f"{date.fromisoformat(day):%d %b %Y}".lstrip("0")


def _who(c: dict) -> str:
    more = [x for x in (c.get("name"), f"catalog number {c['norad']}" if c.get("norad") else None) if x]
    return f"{c['system']} {c['prn']}" + (f" ({', '.join(more)})" if more else "")


def _span(c: dict) -> str:
    a, b = c["first_flagged"][11:16], c["last_flagged"][11:16]
    return f"at {a} UTC" if a == b else f"between {a} and {b} UTC"


def _run_words(run: dict) -> str:
    n = f"{run['days']} day{'s' if run['days'] != 1 else ''}"
    return ("at least " if run["at_least"] else "") + n


def _one(c: dict) -> tuple[str, str]:
    """(title, sentence) for a change."""
    day, against = _day_words(c["day"]), _day_words(c["against"])
    if c["change"] == "flagged":
        what = "" if c["signals"] == ["satellite"] else f" ({', '.join(c['signals'])})"
        return (f"{c['system']} {c['prn']} newly flagged unhealthy by its operator on {day}",
                f"{_who(c)} was flagged unhealthy{what} in {c['flagged']} of its {c['messages']} broadcast messages on {day}, "
                f"{_span(c)}, and in none on {against}. "
                + ("It was still flagged in the day's last message." if c["flagged_at_end"] else "The day's last message was not flagged."))
    if c["change"] == "returned":
        return (f"{c['system']} {c['prn']} no longer flagged unhealthy on {day}",
                f"{_who(c)} was not flagged unhealthy in any of its {c['messages']} broadcast messages on {day}, after "
                f"{_run_words(c['was_flagged'])} with a flag to {against}.")
    since = f", from {_day_words(c['prn_since'][:10])}" if c.get("prn_since") else ""
    return (f"{c['system']} number {c['prn']} now belongs to another satellite",
            f"IGS lists {_who(c)} as the holder of broadcast number {c['prn']}{since}. Orbit's reading of {against} had "
            f"{c.get('was_name') or 'another satellite'} (catalog number {c['was_norad']}) there.")


VERB = {"flagged": "newly flagged unhealthy by their operator", "returned": "no longer flagged unhealthy",
        "reassigned": "with a broadcast number that changed hands"}


def items(block: dict | None) -> list[dict]:
    """The feed items' own properties (orbit/feed.py adds the contract's): one per change of the newest FEED_DAYS days, or
    one for all when a system has more than GROUP_OVER of a kind in a day."""
    if not (block or {}).get("changes"):
        return []
    floor = (date.fromisoformat(block["day"]) - timedelta(days=FEED_DAYS - 1)).isoformat()
    groups: dict[tuple, list[dict]] = {}
    for c in block["changes"]:
        if c["day"] >= floor:
            groups.setdefault((c["day"], c["system"], c["change"]), []).append(c)
    country = {name: cc for name, cc in SYSTEMS.values()}
    out = []
    for (day, system, change), cs in groups.items():
        if len(cs) > GROUP_OVER:
            out.append(_item(f"{system.lower()}:{change}:{day}", f"{len(cs)} {system} satellites {VERB[change]} on {_day_words(day)}",
                             " ".join(_one(c)[1] for c in cs), cs, country[system], PAGE))
            continue
        for c in cs:
            title, text = _one(c)
            link = f"{SITE}/object?n={c['norad']}" if c["norad"] else PAGE
            out.append(_item(f"{c['prn'].lower()}:{change}:{day}", title, text, [c], country[system], link))
    return out


def _item(key: str, title: str, text: str, cs: list[dict], country: str | None, link: str) -> dict:
    c = cs[0]
    starts = [x["first_flagged"] for x in cs if x.get("first_flagged")]
    return {"id": f"orbit:navhealth:{key}", "subject_id": f"orbit:navhealth:{key.split(':')[0]}", "title": title,
            "summary": f"{text} {NOTE}", "link": link, "visual": {"type": "table", "url": PAGE},
            "event_start": min(starts) if starts else f"{c['day']}T00:00:00Z",
            **({} if starts else {"event_time_precision": "day"}),
            "measures": {"change": c["change"], "day": c["day"], "against": c["against"], "system": c["system"],
                         "satellites": [{k: x[k] for k in ("prn", "norad", "messages", "flagged", "first_flagged", "last_flagged",
                                                           "signals", "was_flagged", "was_norad") if x.get(k) is not None} for x in cs]},
            "_country": country, "_change": c["change"]}

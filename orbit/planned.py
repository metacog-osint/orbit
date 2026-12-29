"""Manoeuvres announced by NOAA before they are flown (doctrine/method.md, "Manoeuvres NOAA announces").

NOAA's Office of Satellite and Product Operations posts notices about its satellites and those of its partners. A few of them
announce an orbit manoeuvre. Orbit reads the list, opens only those notices, and keeps the satellite, the window, the burn
time and the size where the notice states them.

The notices are written by hand, and their times sometimes disagree with each other. Nothing is guessed: a time that does not read,
or that another time in the same notice contradicts, is left out and the notice is linked. Standard library only.
"""
from __future__ import annotations

import html
import math
import re
from datetime import datetime, timedelta, timezone

SCHEMA = "orbit-planned-maneuvers/1"
PARSER = 2              # raise it when parse() changes: the notices held are then read again, a few at each run
SITE = "https://www.ospo.noaa.gov"
LIST_URL = SITE + "/operations/messages.html"                   # the 100 newest notices
MONTH_URL = SITE + "/data/messages/{0:%Y}/{0:%Y-%m}-include.html"    # every notice of a month
NOTICE_URL = SITE + "/data/messages/{}/{}/{}.html"
CITATION = "Notices: NOAA, Office of Satellite and Product Operations. The reading of each notice is Orbit's, not NOAA's."
MAX_NOTICES = 15        # opened in one run
GAP_DAYS = 5            # after this long without a reading the month pages are read too: the list holds about two weeks
MIN_HOURS = 3           # the list is not asked for again sooner than this
BEFORE, AFTER = timedelta(days=10), timedelta(days=60)   # a stated time further than this from the notice is a slip

LINK = re.compile(r'href="[^"]*?/(MSG_(\d{8})_(\d{4})\w*)\.html"[^>]*>(.*?)</a>', re.S)
WORDS = re.compile(r"man(?:eu|oeu)v(?:er|re)|\bDMU\b|\bIAM\b|\bSK ?#|station ?-?keeping", re.I)
ATTITUDE = re.compile(r"lunar|\broll\b|calibrat|\byaw\b|\bpitch\b|attitude|\bflip\b", re.I)    # turns, not orbit changes
SATELLITES = (          # what the notices call it, name, catalog number, where it is
    (r"NOAA[- ]?20\b", "NOAA-20", 43013, "low orbit"), (r"NOAA[- ]?21\b", "NOAA-21", 54234, "low orbit"),
    (r"\b(?:S-?)?NPP\b", "Suomi NPP", 37849, "low orbit"), (r"Metop ?- ?B\b", "Metop-B", 38771, "low orbit"),
    (r"Metop ?- ?C\b", "Metop-C", 43689, "low orbit"), (r"\bSG-?A1", "Metop-SG A1", 65159, "low orbit"),
    (r"GCOM-?W1?\b", "GCOM-W1", 38337, "low orbit"), (r"Jason ?- ?3\b", "Jason-3", 41240, "low orbit"),
    (r"Sentinel[- ]?6 ?A\b", "Sentinel-6A", 46984, "low orbit"), (r"Sentinel[- ]?6 ?B\b", "Sentinel-6B", 66514, "low orbit"),
    (r"GOES[- ]?16\b", "GOES-16", 41866, "geostationary orbit"), (r"GOES[- ]?17\b", "GOES-17", 43226, "geostationary orbit"),
    (r"GOES[- ]?18\b", "GOES-18", 51850, "geostationary orbit"), (r"GOES[- ]?19\b", "GOES-19", 60133, "geostationary orbit"),
    (r"SOLAR-?1\b", "SOLAR-1", None, "Sun-Earth L1 point"))
KINDS = (               # the first that the title, then the text, names
    (r"collision avoidance", "Collision avoidance"), (r"out[- ]of[- ]plane", "Out-of-plane burn"),
    (r"inclination adjust|\bIAM\b", "Inclination adjustment"), (r"drag make-?up|\bDMU\b", "Drag make-up"),
    (r"drift stop", "Drift stop"), (r"\bin[- ]plane", "In-plane burn"), (r"\bSK ?#|station ?-?keeping", "Station keeping"))

MONTHS = {m: k for k, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}
_M = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*"
_D = r"\d{1,2}(?:st|nd|rd|th)?"
DATE = (rf"(?:{_M}\.? ?{_D}(?: ?, ?\d{{4}})?|{_D}[- ]{_M}(?:[- ]\d{{4}})?|\d{{4}}/\d{{1,2}}/\d{{1,2}})")
# 07:49, 07:49:02(.1), 0749Z, 2004:32Z and 23:1836Z. Four bare digits count only with Z or UTC, or a year would read as a time.
TIME = (r"(?<![\d:])(?:[01]\d|2[0-3])(?::[0-5]\d(?::[0-5]\d(?:\.\d+)?)?(?![\d:]\d)(?!\d)|(?::?[0-5]\d:?[0-5]\d|[0-5]\d)(?= ?(?:Z|z|UTC)\b))")
STAMP = rf"({DATE}),? ?(?:at |-|starting at )?({TIME})"
PAST = re.compile(rf"performed ({DATE}),? beginning at ({TIME}),?.{{0,60}}?ending at ({TIME})", re.I)
SCHEDULED = re.compile(rf"(?:maneuver|thrust|burn) is scheduled for (?:today,? )?({DATE}) ?(?:starting )?at ({TIME})", re.I)
PERFORM = re.compile(rf"{STAMP} ?(?:Z|UTC)?,? [\w-]+ will perform an? ([\d.]+)[- ](?:thruster |wall-clock )?second", re.I)
DURATION = re.compile(rf"Burn Duration ?: ?[\d.]+ ?s\W*({DATE}) ({TIME}) ?- ?({TIME})", re.I)
MAIN = re.compile(rf"Start time \(UTC\) ?: ?({DATE})[- ]({TIME}).{{0,120}}?Duration(?: \(s\))? ?: ?([\d.]+)", re.I | re.S)
BEFORE_BURN = re.compile(rf"before the burn at ({TIME})", re.I)
MAGNITUDE = re.compile(r"Burn Magnitude ?: ?[+-]? ?([\d.]+) ?m/s", re.I)
DELTA_V = re.compile(r"Delta-V (?:radial|along-track|cross-track) \(m/s\) ?: ?([+-]?[\d.]+)", re.I)
AXIS = re.compile(r"(increase|decrease) of (?:around |about )?\+?([\d.]+) ?m in the semi-major axis", re.I)
START = re.compile(r"Date/Time (?:of )?Initial (?:Impact|Implementation) ?:?(.*?)(?=Date/Time|Length of|Details|$)", re.I)
END = re.compile(r"Date/Time (?:of )?(?:Expected )?End(?:ed)? ?:?(.*?)(?=Length of|Details|Contact|$)", re.I)

NOTE = ("A notice says what is planned. It does not say that the manoeuvre was flown. The window is the time NOAA expects its data "
        "to be affected, which is longer than the burn.")
LIMITS = (
    "Only satellites NOAA reports on: its own and some of its partners'. No notice does not mean no manoeuvre.",
    "Some notices are posted after the manoeuvre. They are marked.",
    "The notices are written by hand and contain slips. Where a notice's times contradict each other, only the day is shown here. "
    "The notice itself is linked.",
    "Turns that point the satellite elsewhere, such as rolls to look at the Moon, are left out, because they do not change the orbit.",
    "A notice is read once. A change made later in the same notice is missed. A new notice for the same satellite and day replaces the older one.",
)


def listing(body: bytes) -> list[dict]:
    """[{id, title, issued}] of the notices a list page links, newest first. A page without any is refused."""
    text = body.decode("utf-8", "replace")
    out = {}
    for m in LINK.finditer(text):
        try:
            issued = datetime.strptime(m[2] + m[3], "%Y%m%d%H%M").strftime("%Y-%m-%dT%H:%M:00Z")
        except ValueError:      # an id that is not a time
            continue
        out[m[1]] = {"id": m[1], "title": _flat(m[4]), "issued": issued}
    if not out:
        raise ValueError("no notices on NOAA's list page")
    return sorted(out.values(), key=lambda r: (r["issued"], r["id"]), reverse=True)


def announces(title: str) -> bool:
    """Whether a title is about an orbit manoeuvre."""
    return bool(WORDS.search(title)) and not ATTITUDE.search(title)


def url(notice_id: str) -> str:
    return NOTICE_URL.format(notice_id[4:8], notice_id[8:10], notice_id)


def _flat(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def _day(s: str, issued: datetime) -> datetime | None:
    """A date as DATE matches it. One without a year is the nearest to the notice's issue, so a notice of 31 December
    can name 1 January."""
    if "/" in s:
        y, m, d = (int(x) for x in s.split("/"))
    else:
        nums = [int(x) for x in re.findall(r"\d+", s)]
        m = MONTHS[re.search(_M, s, re.I)[0][:3].lower()]
        d, y = nums[0], nums[1] if len(nums) > 1 else None
    days = []
    for n in (y,) if y else (issued.year, issued.year - 1, issued.year + 1):
        try:
            days.append(datetime(n, m, d, tzinfo=timezone.utc))
        except ValueError:
            pass
    return min(days, key=lambda t: abs(t - issued), default=None)


def _at(date: str, clock: str, issued: datetime) -> datetime | None:
    day, digits = _day(date, issued), re.sub(r"\D", "", clock.split(".")[0]).ljust(6, "0")
    return day and day + timedelta(hours=int(digits[:2]), minutes=int(digits[2:4]), seconds=int(digits[4:6]))


def _iso(t: datetime | None) -> str | None:
    return t and t.strftime("%Y-%m-%dT%H:%M:%SZ")


def _field(rx: re.Pattern, text: str, issued: datetime) -> tuple[list[datetime], datetime | None]:
    """The days a field names, and its time when it names one day and one time that reads."""
    m = rx.search(text)
    raw = re.sub(r"\(?J/?DAY ?\d+\)?|\(\d{1,3}\)", " ", m[1], flags=re.I) if m else ""
    dates = re.findall(DATE, raw, re.I)
    days = [d for d in (_day(x, issued) for x in dates) if d]
    clock = re.search(TIME, re.sub(DATE, " ", raw, flags=re.I))
    return days, _at(dates[0], clock[0], issued) if len(days) == 1 and clock else None


def _burns(text: str, issued: datetime) -> list[tuple[datetime, datetime | None]]:
    """The burns a notice gives a time for, as (start, end or None). The form with both ends is preferred."""
    for rx in (DURATION, PAST):
        if m := rx.search(text):
            a, b = _at(m[1], m[2], issued), _at(m[1], m[3], issued)
            return [(a, b if b and a and b >= a else None)] if a else []
    for rx in (MAIN, PERFORM):
        if m := rx.search(text):
            a = _at(m[1], m[2], issued)
            return [(a, a + timedelta(seconds=float(m[3])))] if a else []
    return [(a, None) for a in (_at(m[1], m[2], issued) for m in SCHEDULED.finditer(text)) if a]


def _size(text: str) -> dict:
    """The size as the notice states it: dv_ms (m/s), or sma_m, the change of the semi-major axis (m)."""
    if m := MAGNITUDE.search(text):
        return {"dv_ms": float(m[1])}
    if len(v := [float(x) for x in DELTA_V.findall(text)]) == 3:
        return {"dv_ms": round(math.sqrt(sum(x * x for x in v)), 4)}
    if a := AXIS.findall(text):
        return {"sma_m": round(sum(float(x) * (1 if w.lower() == "increase" else -1) for w, x in a), 1)}
    return {}


def parse(body: bytes, head: dict) -> dict:
    """What one notice announces. `head` is its row from listing(). A page without the notice's fields is refused."""
    text = _flat(body.decode("utf-8", "replace"))
    start = re.search(r"Date(?:/Time)? Issued", text, re.I)
    if not start:
        raise ValueError(f"{head['id']} does not read as a notice")
    title, text = head["title"], text[start.start():]
    issued = datetime.strptime(head["issued"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    near = lambda t: t is not None and issued - BEFORE <= t <= issued + AFTER
    who = next((s[1:] for s in SATELLITES if re.search(s[0], title, re.I)), (None, None, None))
    kind = next((k for where in (title, text) for rx, k in KINDS if re.search(rx, where, re.I)), None)
    days, first = _field(START, text, issued)
    _, last = _field(END, text, issued)
    days = [d for d in days if near(d)]
    if not days:        # no usable day in its own field: the title's, else the first in the details
        plan = re.split(r"\bIssued\b", title, flags=re.I)[0] + " " + text[m.start():] if (m := re.search(r"Details", text)) else title
        days = [d for d in (_day(x, issued) for x in re.findall(DATE, plan, re.I)) if d and near(d)][:1]
    first = first if near(first) else None
    last = last if near(last) and first and last > first else None
    burns = [b for b in _burns(text, issued) if near(b[0])]
    # Times that contradict each other: a burn outside the window, or a time given as just before the burn that is.
    slack = timedelta(minutes=1)
    outside = lambda t: first is not None and (t < first - slack or (last is not None and t > last + slack))
    marks = [b[0] for b in burns]
    if first and (m := BEFORE_BURN.search(text)):
        marks.append(first.replace(hour=0, minute=0, second=0) + (_at("2000/1/1", m[1], issued) - datetime(2000, 1, 1, tzinfo=timezone.utc)))
    conflict = any(outside(t) for t in marks)
    if conflict:
        days = days or [first.replace(hour=0, minute=0, second=0)]
        first = last = None
        burns = []
    elif burns:
        days = [b[0].replace(hour=0, minute=0, second=0) for b in burns]
    days = sorted(set(days))
    row = {"id": head["id"], "url": url(head["id"]), "title": title, "issued": head["issued"], "satellite": who[0], "norad": who[1],
           "orbit": who[2], "kind": kind, "days": [d.strftime("%Y-%m-%d") for d in days],
           "window": {"from": _iso(first), "to": _iso(last)} if first else None,
           "burns": [{"from": _iso(a), "to": _iso(b)} for a, b in burns], "size": {} if conflict and len(days) > 1 else _size(text),
           "contradicts_itself": conflict, "parser": PARSER}
    begins = burns[0][0] if burns else first or (days[-1] + timedelta(days=1) if days else None)
    row["after_the_fact"] = begins is not None and begins < issued
    if re.search(r"cancel|postpone|reschedul", title, re.I):
        row["changed"] = True
    return row


def months(now: datetime, checked_at: str | None) -> list[str]:
    """The month pages to read beside the list: this month's and last month's at the first reading or after a long gap."""
    if checked_at and now - datetime.strptime(checked_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) < timedelta(days=GAP_DAYS):
        return []
    return [MONTH_URL.format(now), MONTH_URL.format(now.replace(day=1) - timedelta(days=1))]


def wanted(store: dict, heads: list[dict]) -> list[dict]:
    """The notices to open now, newest first: those that announce a manoeuvre and are not held, then those an older parser read."""
    held = store.get("notices") or {}
    new = [h for h in heads if announces(h["title"]) and h["id"] not in held]
    old = [{k: r[k] for k in ("id", "title", "issued")} for r in held.values() if r["parser"] < PARSER]
    return (new + sorted(old, key=lambda r: r["issued"], reverse=True))[:MAX_NOTICES]


def public(store: dict) -> dict:
    """/data/planned-maneuvers.json and the snapshot's `planned`: every notice held, latest manoeuvre first."""
    if not store.get("checked_at"):
        return {}
    rows = sorted(store.get("notices", {}).values(), key=lambda r: (r["issued"], r["id"]))
    newest: dict[tuple, str] = {}
    for r in rows:
        if r["satellite"] and len(r["days"]) == 1:
            newest[(r["satellite"], r["days"][0])] = r["id"]
    out = []
    for r in rows:
        later = newest.get((r["satellite"], r["days"][0])) if len(r["days"]) == 1 else None
        out.append({k: v for k, v in r.items() if k != "parser"} | ({"replaced_by": later} if later and later != r["id"] else {}))
    out.sort(key=lambda r: ((r["burns"][0]["from"] if r["burns"] else (r["window"] or {}).get("from") or (r["days"] or [r["issued"][:10]])[0]),
                            r["issued"]), reverse=True)
    return {"schema": SCHEMA, "read_at": store["checked_at"], "since": store["since"], "note": NOTE, "limits": list(LIMITS),
            "attribution": CITATION, "link": LIST_URL, "announced": out, "unread": store.get("unread") or []}

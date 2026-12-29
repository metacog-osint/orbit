"""The two files the home page's globe draws from: data/globe-sats.json (every active satellite's element set, in
columns) and data/globe-news.json (the satellites it names, and the newest launch it can show with its family).

Both are cut from files the site already publishes: sats.json, snapshot.json and geo/belt-moves.json. No request is
made. Rules in doctrine/method.md, "The globe on the home page". Standard library only."""
from __future__ import annotations

import json
import math
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

SATS = "data/globe-sats.json"
NEWS = "data/globe-news.json"
SATS_SCHEMA = "orbit-globe-sats/1"
NEWS_SCHEMA = "orbit-globe-news/1"
COLS = ["norad", "name", "cc", "kind", "launch", "t", "n", "e", "i", "raan", "argp", "ma", "bstar"]
BELT_DAYS = 3          # an older belt-moves.json is left out
LAUNCH_DAYS = 14       # how long a launch keeps its view
FAMILY = (4, 12)       # how many satellites make a family that a launch is drawn with
CLOSE = {"i": 2.0, "n": 0.02, "e": 0.1}     # degrees, share of the mean motion, eccentricity
HOLDS_HEIGHT_KM = 450  # Starlink satellites at or above this mean height are drawn without drag

STATIONS = [
    (25544, "Space Station (ISS)", "This is the first module of the International Space Station."),
    (48274, "Tiangong", "This is the core module of China's crewed space station."),
]
# Words that stay in capitals when a catalogue name is written in ordinary letters.
ACRONYMS = {"GSAT", "IRNSS", "LDPE", "MUOS", "AEHF", "SBIRS", "GOES", "EDRS", "JCSAT", "BSAT", "GSSAP", "TDRS", "COMS",
            "SMILE"}
PEOPLE = {"US": "American", "CN": "Chinese", "RU": "Russian", "JP": "Japanese", "IN": "Indian", "FR": "French",
          "GB": "British", "DE": "German", "IT": "Italian", "KR": "South Korean"}
NUMBERS = "zero one two three four five six seven eight nine ten eleven twelve".split()
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def when(text: str) -> datetime:
    """An ISO time as an aware UTC datetime; a time without a zone is UTC, as element-set epochs are."""
    t = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def mean_height(n: float) -> float:
    """Mean height in km above the equator, from the mean motion in revolutions a day."""
    return (398600.4418 / (n * 2 * math.pi / 86400) ** 2) ** (1 / 3) - 6378.137


def label(name: str) -> str:
    """A catalogue name in ordinary letters: words of four or more capital letters get one capital."""
    return re.sub(r"[A-Z]{4,}", lambda m: m[0] if m[0] in ACRONYMS else m[0].capitalize(), name or "")


def sat_rows(sats: dict) -> list[dict]:
    return [dict(zip(sats["fields"], r)) for r in sats.get("rows") or []]


def newest_sets(rows: list[dict], payload_sets: dict | None) -> list[dict]:
    """The newer of the two public sets for the payloads of recent launches. The active list is read once a day and the
    recent-launch group at every update. That group's file has no BSTAR, so a set taken from it is drawn without drag."""
    fresh = {}
    for payloads in ((payload_sets or {}).get("by_launch") or {}).values():
        for p in payloads:
            if p.get("elements"):
                fresh[int(p["norad"])] = p["elements"]
    out = []
    for r in rows:
        el = fresh.get(r["norad"])
        if el and when(el["epoch"]) > when(r["epoch"]):
            r = {**r, **{k: el[k] for k in ("epoch", "n", "e", "i", "raan", "argp", "ma")}, "bstar": 0.0}
        out.append(r)
    return out


def drag(row: dict) -> float:
    """BSTAR to five figures, or 0 for the Starlink satellites that hold their height with thrusters."""
    if row.get("con") == "starlink" and mean_height(row["n"]) >= HOLDS_HEIGHT_KM:
        return 0
    return float(f"{row.get('bstar') or 0:.4e}") or 0


def pack(rows: list[dict], read_at: str, until: dict[int, str], credit: str | None = None) -> dict:
    """The satellite file, in columns. Precision: epochs to 0.01 s; angles to 0.001 degree in low orbit and 0.0001 above
    it; mean motion to 6 decimals in low orbit and 7 above it; eccentricity to 6. `t` counts hundredths of a second from
    `epoch0`."""
    rows = sorted(rows, key=lambda r: r["norad"])
    first = min((when(r["epoch"]) for r in rows), default=when(read_at)).replace(hour=0, minute=0, second=0, microsecond=0)
    col = {k: [] for k in COLS}
    for r in rows:
        low = r["n"] > 11.25
        a = 3 if low else 4
        col["norad"].append(r["norad"])
        col["name"].append(r["name"])
        col["cc"].append(r.get("cc"))
        col["kind"].append(r.get("con") or r.get("cls"))
        col["launch"].append(r.get("launch"))
        col["t"].append(round((when(r["epoch"]) - first) / timedelta(milliseconds=10)))
        col["n"].append(round(r["n"], 6 if low else 7))
        col["e"].append(round(r["e"], 6))
        for k in ("i", "raan", "argp", "ma"):
            col[k].append(round(r[k], a))
        col["bstar"].append(drag(r))
    return {"schema": SATS_SCHEMA, "read_at": read_at, "credit": credit, "count": len(rows),
            "epoch0": first.strftime("%Y-%m-%dT%H:%M:%SZ"), "until": {str(k): v for k, v in sorted(until.items())},
            "cols": COLS, "data": [col[k] for k in COLS]}


def lead_lines(snapshot: dict) -> dict[str, dict]:
    return {ln.get("kind"): ln for ln in ((snapshot.get("lead") or {}).get("lines") or []) if ln.get("kind")}


def named(line: dict | None) -> list[int]:
    """The catalogue numbers one lead line names, in its order."""
    return [int(p["o"]) for p in (line or {}).get("parts") or []
            if isinstance(p, dict) and str(p.get("o") or "").isdigit()]


def braces(text: str) -> str:
    """belt-moves.json marks its times [[a]] and [[a|b]]; the globe's file marks each time {a}."""
    text = re.sub(r"\[\[([^|\]]+)\|([^\]]+)\]\]", r"between {\1} and {\2}", text or "")
    return re.sub(r"\[\[([^\]]+)\]\]", r"{\1}", text)


def give_or_take(minutes: float) -> str:
    n, unit = (minutes / 60, "hour") if minutes >= 60 else (minutes, "minute")
    return f"{n:.3g} {unit}" + ("" if n == 1 else "s")


def belt_news(snapshot: dict, belt: dict | None, have: set[int]) -> list[dict]:
    """The satellites newly added to the list of belt moves, and any satellite the lead's orbit-change line names."""
    lead = snapshot.get("lead") or {}
    in_lead = named(lead_lines(snapshot).get("orbit_change"))
    out, seen = [], set()
    for s in (belt or {}).get("satellites") or []:
        if (s.get("new") or s["norad"] in in_lead) and s["norad"] in have:
            at = s.get("newest") or {}
            out.append({"norad": s["norad"], "label": label(s["name"]), "kind": "belt", "text": braces(s["text"]),
                        "seen": at.get("t"), "seen_lon": at.get("lon"), "source": "Orbit's list of GEO belt moves"})
            seen.add(s["norad"])
    names = {int(p["o"]): p.get("s") for p in (lead_lines(snapshot).get("orbit_change") or {}).get("parts") or []
             if isinstance(p, dict) and str(p.get("o") or "").isdigit()}
    for k in in_lead:
        if k in have and k not in seen:
            seen.add(k)
            out.append({"norad": k, "label": names.get(k) or str(k), "kind": "belt", "seen": None, "seen_lon": None,
                        "text": f"Orbit lists a new change of its orbit in the lead of {{{lead.get('at')}}}.",
                        "source": "Orbit's lead"})
    return out


def reentry_news(snapshot: dict, have: set[int], now: datetime) -> list[dict]:
    """The predicted reentries the lead names, while their predicted time is still ahead."""
    decay = {o["norad"]: o for o in (snapshot.get("decay") or {}).get("objects") or []}
    out = []
    for k in named(lead_lines(snapshot).get("reentry_ahead")):
        d = decay.get(k)
        if not d or k not in have or d.get("passed") or when(d["decay_epoch"]) <= now:
            continue
        out.append({"norad": k, "label": d.get("name") or str(k), "kind": "reentry", "at": d["decay_epoch"],
                    "window_min": d["window_min"],
                    "text": f"USSPACECOM predicts that it will reenter at {{{d['decay_epoch']}}}, give or take "
                            f"{give_or_take(d['window_min'])}. Its orbit is falling fast, so the height and place shown here are rough.",
                    "source": "Space-Track.org TIP message, through Orbit's lead"})
    return out


def series(name: str) -> str:
    """The word a catalogue numbers a satellite under: COSMOS for "COSMOS 2510 (EKS 1)", QZS for "QZS-2 (MICHIBIKI-2)"."""
    m = re.match(r"[A-Z]+", (name or "").upper())
    return m[0] if m else ""


def family_name(names: list[str]) -> str | None:
    """The one name CelesTrak gives every member in brackets with a number, such as EKS, or None."""
    found = {(m[1] if (m := re.search(r"\(([A-Z][A-Z-]*?)[ -]?\d+[A-Z]?\)$", n)) else None) for n in names}
    return found.pop() if len(found) == 1 else None


def node_at(row: dict, t: datetime) -> float:
    """The ascending node at another time, turned at the rate Earth's equatorial bulge gives (J2)."""
    a = (398600.4418 / (row["n"] * 2 * math.pi / 86400) ** 2) ** (1 / 3)
    p = a * (1 - row["e"] ** 2)
    rate = -1.5 * 0.00108263 * (6378.137 / p) ** 2 * row["n"] * 360 * math.cos(math.radians(row["i"]))   # degrees a day
    return (row["raan"] + rate * (t - when(row["epoch"])).total_seconds() / 86400) % 360


def widest_gap(new: dict, family: list[dict]) -> tuple[dict, dict] | None:
    """The two family members on either side of the new satellite's plane, when it lies in the widest gap between them.
    Every plane is taken at the new satellite's epoch."""
    t = when(new["epoch"])
    planes = sorted(((node_at(r, t), r) for r in family), key=lambda x: x[0])
    gaps = [((planes[(k + 1) % len(planes)][0] - p[0]) % 360, p, planes[(k + 1) % len(planes)]) for k, p in enumerate(planes)]
    size, a, b = max(gaps, key=lambda g: g[0])
    if sum(1 for g in gaps if abs(g[0] - size) < 0.5) > 1:      # two gaps as wide as each other: neither is the widest
        return None
    return (a[1], b[1]) if 0 < (node_at(new, t) - a[0]) % 360 < size else None


def find_family(new: dict, rows: list[dict]) -> list[dict]:
    """Active satellites of the same owner in the same kind of orbit: those catalogued in the new satellite's own series,
    or, when they are too few or too many, all of them. Empty when neither has 4 to 12."""
    like = [r for r in rows if r["norad"] != new["norad"] and r.get("cc") and r.get("cc") == new.get("cc")
            and r.get("launch") != new.get("launch") and r.get("cls") == new.get("cls")
            and abs(r["i"] - new["i"]) <= CLOSE["i"] and abs(r["n"] / new["n"] - 1) <= CLOSE["n"]
            and abs(r["e"] - new["e"]) <= CLOSE["e"]]
    same = [r for r in like if series(r["name"]) and series(r["name"]) == series(new["name"])]
    return next((f for f in (same, like) if FAMILY[0] <= len(f) <= FAMILY[1]), [])


def launch_view(snapshot: dict, rows: list[dict], now: datetime) -> dict | None:
    """The newest launch of the last 14 days whose payload joined a family outside low orbit, or None. Low orbits are
    left out because their planes turn at different rates, so a drawing of the planes would soon be wrong."""
    by_id = {r["norad"]: r for r in rows}
    flown = {ln.get("launch_tag"): ln for ln in snapshot.get("launches") or []}
    best = None
    for tag, payloads in ((snapshot.get("payload_sets") or {}).get("by_launch") or {}).items():
        date = (flown.get(tag) or {}).get("date")
        if not date or not timedelta(0) <= now - when(date) <= timedelta(days=LAUNCH_DAYS + 1):
            continue
        for p in payloads:
            new = by_id.get(int(p["norad"]))
            if not new or new.get("cls") not in ("meo", "heo", "geo") or new["i"] < 10:
                continue
            fam = find_family(new, rows)
            if fam and (best is None or date > best[0]):
                best = (date, flown[tag], new, fam)
    if not best:
        return None
    date, flight, new, fam = best
    fam = sorted(fam, key=lambda r: r["name"])
    group = family_name([r["name"] for r in fam])
    short = {r["norad"]: (label(r["name"]) if not group else
                          group + " " + re.search(r"(\d+[A-Z]?)\)$", r["name"])[1]) for r in fam}
    fam.sort(key=lambda r: (len(short[r["norad"]]), short[r["norad"]]))
    many = NUMBERS[len(fam)]
    whose = PEOPLE.get(new["cc"])
    family = (f"the {many} active {group} satellites" if group else
              f"{many} other {whose} satellites" if whose else f"{many} other satellites of the same owner")
    d = when(date)
    day = f"{d.day} {MONTHS[d.month - 1]} {d.year}"
    name = label(new["name"])
    site = (flight.get("site") or {}).get("name")
    text = f"It was launched{f' from {site}' if site else ''} on {day} (UTC)."
    if flight.get("mission") and flight["mission"].lower() not in (new["name"].lower(), (flight.get("flight") or "").lower()):
        text += f" GCAT lists the mission as {flight['mission']}."
    text += f" It is in the same kind of orbit as {family}."
    gap = widest_gap(new, fam)
    if gap:
        text += (" Its orbital plane lies in the widest gap between their planes, between "
                 f"{short[gap[0]['norad']]} and {short[gap[1]['norad']]}.")
    return {"tag": flight["launch_tag"], "date": date, "norad": new["norad"], "name": name, "family": family,
            "family_norads": [r["norad"] for r in fam], "gap": [short[g["norad"]] for g in gap] if gap else None,
            "caption": f"The white orbit is {name}, launched on {day} (UTC). The other orbits are {family} in the same kind of orbit.",
            "news": [{"norad": new["norad"], "label": name, "kind": "launch", "text": text,
                      "source": "GCAT, and element sets from CelesTrak"}]
            + [{"norad": r["norad"], "label": short[r["norad"]], "kind": "family", "source": None,
                "text": f"It is in the same kind of orbit as {name}, which was launched on {day} (UTC)."} for r in fam]}


def build(snapshot: dict, sats: dict | None, belt: dict | None = None) -> tuple[dict | None, dict]:
    """(satellite file, news file). Missing lead lines, an empty list and a missing belt file each leave their part out.
    Without the active list there is no satellite file, and the news names nothing."""
    now = when(snapshot.get("generated_at") or (sats or {}).get("read_at") or "1970-01-01T00:00:00Z")
    decay = {o["norad"]: o for o in (snapshot.get("decay") or {}).get("objects") or []}
    gone = {k for k, o in decay.items() if o.get("passed") or when(o["decay_epoch"]) <= now}
    rows = newest_sets(sat_rows(sats), snapshot.get("payload_sets")) if sats else []
    rows = [r for r in rows if r["norad"] not in gone]
    have = {r["norad"] for r in rows}
    until = {k: o["decay_epoch"] for k, o in decay.items() if k in have}
    if belt and not (belt.get("at_utc") and abs(now - when(belt["at_utc"])) <= timedelta(days=BELT_DAYS)):
        belt = None
    launch = launch_view(snapshot, rows, now)
    items = belt_news(snapshot, belt, have) + reentry_news(snapshot, have, now)
    seen = {n["norad"] for n in items}
    if launch:
        items += [n for n in launch.pop("news") if n["norad"] not in seen]
    seen = {n["norad"] for n in items}
    items += [{"norad": k, "label": name, "kind": "mark", "text": text, "source": None}
              for k, name, text in STATIONS if k in have and k not in seen]
    news = {"schema": NEWS_SCHEMA, "at": snapshot.get("generated_at"), "lead_at": (snapshot.get("lead") or {}).get("at"),
            "belt_at": (belt or {}).get("at_utc"), "launch": launch, "names": items}
    return (pack(rows, sats["read_at"], until, sats.get("credit")) if sats else None), news


def dump(doc: dict) -> str:
    """Compact JSON, one column or one name to a line, so a day's changes can be read in a diff."""
    line = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    long = "data" if "data" in doc else "names"
    head = ",\n".join(f"{json.dumps(k)}:{line(v)}" for k, v in doc.items() if k != long)
    return "{" + head + f',\n"{long}":[\n' + ",\n".join(line(v) for v in doc[long]) + "\n]}\n"


def write(site: Path | str) -> list[str]:
    """Write both files into a built site, from the files already in it. Returns the paths written."""
    site = Path(site)

    def read(rel):
        p = site / "data" / rel
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    sats, news = build(read("snapshot.json") or {}, read("sats.json"), read("geo/belt-moves.json"))
    made = {rel: doc for rel, doc in ((SATS, sats), (NEWS, news)) if doc}
    for rel, doc in made.items():
        (site / rel).write_text(dump(doc), encoding="utf-8", newline="\n")
    return list(made)

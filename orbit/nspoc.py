"""The UK National Space Operations Centre's monthly report on GOV.UK (doctrine/method.md, "UK monthly counts").

Each report gives 12 months of three counts (objects that re-entered, collision risks to UK-licensed satellites, tracked
objects) and a few sentences on its own month. One request a UTC day lists the reports; the newest month's report is read
only when it is new or GOV.UK has updated it. A month whose figure a later report changes keeps the old figure as a
revision. Wording or layout this module does not know raises ParseError: nothing is guessed. Open Government Licence
v3.0. Standard library only.
"""
from __future__ import annotations

import html
import json
import re
from datetime import date

SCHEMA = "orbit-nspoc/1"
SEARCH_URL = ("https://www.gov.uk/api/search.json?q=%22how+we+protected+the+UK+and+space%22"
              "&order=-public_timestamp&count=10&fields=title,link,public_timestamp")
CONTENT_URL = "https://www.gov.uk/api/content"
WEB = "https://www.gov.uk"
LICENCE_URL = "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"
ATTRIBUTION = ("Figures: UK National Space Operations Centre, monthly report on GOV.UK. Contains public sector "
               "information licensed under the Open Government Licence v3.0.")
# A report came out 17 to 30 days after its month. A newest report older than this means the search no longer finds them.
STALE_DAYS = 80

MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")
TITLE_RE = re.compile(r"^How we protected the UK and space in (%s) (\d{4})$" % "|".join(MONTHS))
# GOV.UK's own captions once wrote "September, 31,612", so a comma may stand where the colon does.
ENTRY = r"(?:%s)\s*[:,]\s*\d{1,3}(?:,\d{3})*" % "|".join(MONTHS)
CAPTION_RE = re.compile(r"(?:%s)(?:\s*,\s*(?:%s)){11}" % (ENTRY, ENTRY))
PAIR_RE = re.compile(r"(%s)\s*[:,]\s*(\d{1,3}(?:,\d{3})*)" % "|".join(MONTHS))
WORDS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}
NUM = r"(\d[\d,]*|%s)" % "|".join(WORDS)
SERIES = {"reentries": "Re-entry analysis", "collision_risks_uk": "Collision avoidance analysis",
          "tracked_objects": "Registered Space Objects (RSOs) analysis"}
FRAGMENTS = "Fragmentation analysis"


class ParseError(ValueError):
    """The report or the list of reports does not read as expected."""


def _number(text: str) -> int:
    text = text.lower()
    return WORDS[text] if text in WORDS else int(text.replace(",", ""))


def _text(fragment: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def _month_end(key: str) -> date:
    y, m = int(key[:4]), int(key[5:])
    return date.fromordinal(date(y + m // 12, m % 12 + 1, 1).toordinal() - 1)


def newest(body: bytes, today: date) -> dict:
    """The newest month's report in the search reply: {month, path, published}."""
    found = []
    for r in json.loads(body.decode("utf-8")).get("results") or []:
        m = TITLE_RE.match((r.get("title") or "").strip())
        if m and r.get("link", "").startswith("/government/"):
            found.append({"month": f"{m[2]}-{MONTHS.index(m[1]) + 1:02d}", "path": r["link"],
                          "published": r.get("public_timestamp")})
    if not found:
        raise ParseError("GOV.UK's search lists no report under the expected title")
    top = max(found, key=lambda x: x["month"])
    if (today - _month_end(top["month"])).days > STALE_DAYS:
        raise ParseError(f"the newest report GOV.UK's search lists is for {top['month']}, over {STALE_DAYS} days old")
    return top


def _sections(body: str) -> dict[str, str]:
    parts = re.split(r"<h2[^>]*>(.*?)</h2>", body, flags=re.S)
    return {_text(parts[i]): parts[i + 1] for i in range(1, len(parts) - 1, 2)}


def _find(pattern: str, text: str, what: str) -> re.Match:
    m = re.search(pattern, text, flags=re.I)
    if not m:
        raise ParseError(f"{what}: the wording has changed")
    return m


def _series(section: str, what: str, month: str) -> dict[str, int]:
    """The figure's caption: 12 months in order, the report's own month last, without years."""
    captions = [_text(c) for c in re.findall(r"<figcaption[^>]*>(.*?)</figcaption>", section, flags=re.S)]
    good = [c for c in captions if CAPTION_RE.fullmatch(c)]
    if len(good) != 1:
        raise ParseError(f"{what}: no caption with 12 months of figures")
    pairs = PAIR_RE.findall(good[0])
    y, m = int(month[:4]), int(month[5:])
    out = {}
    for back, (name, value) in enumerate(reversed(pairs)):
        n = y * 12 + m - 1 - back
        if MONTHS.index(name) != n % 12:
            raise ParseError(f"{what}: the caption's months do not run in order up to {month}")
        out[f"{n // 12}-{n % 12 + 1:02d}"] = _number(value)
    return dict(sorted(out.items()))


def parse(body: bytes) -> dict:
    """One report from GOV.UK's content API."""
    doc = json.loads(body.decode("utf-8"))
    title = TITLE_RE.match((doc.get("title") or "").strip())
    if not title:
        raise ParseError(f"unexpected title {doc.get('title')!r}")
    month = f"{title[2]}-{MONTHS.index(title[1]) + 1:02d}"
    sections = _sections((doc.get("details") or {}).get("body") or "")
    for heading in (*SERIES.values(), FRAGMENTS):
        if heading not in sections:
            raise ParseError(f"no section headed {heading!r}")
    series = {key: _series(sections[h], h, month) for key, h in SERIES.items()}
    text = {h: _text(s) for h, s in sections.items()}

    re_text = text[SERIES["reentries"]]
    head = _find(r"Of the %s objects that re-entered, ([^.]*)\." % NUM, re_text, "re-entry sentence")
    total = _number(head[1])
    kinds = {}
    for key, words in (("satellites", "satellites?"), ("rocket_bodies", "rocket bod(?:y|ies)"),
                       ("debris", "(?:likely )?(?:a )?pieces? of debris")):
        m = re.search(r"\b%s (?:were |was )?(?:likely )?(?:a )?%s" % (NUM, words), head[2], flags=re.I)
        kinds[key] = _number(m[1]) if m else None
    if kinds["satellites"] is None or kinds["rocket_bodies"] is None:
        raise ParseError("re-entry sentence: the wording has changed")
    # October 2026's sentence said 59 where its caption and its parts gave 56: one of the two must match the caption.
    caption = series["reentries"][month]
    if caption not in (total, sum(v or 0 for v in kinds.values())):
        raise ParseError(f"re-entries: the sentence says {total}, the caption {caption}, and the parts do not add to it")

    _find(r"Collision risks to UK-licensed satellites", text[SERIES["collision_risks_uk"]], "collision sentence")
    rso = text[SERIES["tracked_objects"]]
    net = _find(r"net addition of %s objects to the US Satellite Catalogue" % NUM, rso, "catalogue sentence")

    frag = text[FRAGMENTS]
    if re.search(r"(?:There were|There have been) no new fragmentation", frag, flags=re.I):
        breakups = 0
    else:
        breakups = _number(_find(r"\b%s fragmentation incidents? took place" % NUM, frag, "break-up sentence")[1])

    return {"month": month, "published": doc.get("public_updated_at"), "url": WEB + doc.get("base_path", ""),
            "series": series, "stated_reentries": total, **kinds, "net_added": _number(net[1]), "breakups": breakups, "breakups_text": frag}


def merge(store: dict, report: dict, seen_at: str) -> dict:
    """The held months with this report's figures. A figure that changed is kept, with both reports, under revisions."""
    months = {k: {**v} for k, v in (store.get("months") or {}).items()}
    revisions = list(store.get("revisions") or [])
    for key in SERIES:
        for month, value in report["series"][key].items():
            row = months.setdefault(month, {})
            held = row.get(key)
            if held and held["value"] != value:
                revisions.append({"month": month, "count": key, "was": held["value"], "now": value,
                                  "report_was": held["report"], "report_now": report["url"], "seen_at": seen_at})
            if not held or held["value"] != value:
                row[key] = {"value": value, "report": report["url"]}
    months.setdefault(report["month"], {})["detail"] = {
        k: report[k] for k in ("stated_reentries", "satellites", "rocket_bodies", "debris", "net_added", "breakups", "breakups_text",
                               "url", "published")}
    return {**store, "months": dict(sorted(months.items())), "revisions": revisions}


def public(store: dict) -> dict:
    """The snapshot's `nspoc` block."""
    return {"schema": SCHEMA, "attribution": ATTRIBUTION, "licence": LICENCE_URL,
            "latest": store.get("latest"), "months": store.get("months") or {},
            "revisions": store.get("revisions") or []}

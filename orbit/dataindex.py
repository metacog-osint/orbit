"""One machine-readable index of everything Orbit publishes: /data/index.json (schema orbit-index/1).

doctrine/datasets.json holds what a person writes for each file or series: its address, meaning, fields with units, licence,
credit, how often it is written and what it cannot see. This module adds what is measured: the number of files, the newest one
with its size and time, the first and last day, and the days missing. The entry format follows Noisefloor's data catalog
(noisefloor.theintelligence.company/data/catalog.json), with the same names for the same things.

A published file that no entry and no `not_listed` line covers is named in `uncatalogued`. tools/orbit.py check fails on one
the build wrote; tools/orbit.py data-index warns of any other. `held` in the register names the fields other programs
read: held_problems() checks a file against them.

Release files come from GitHub's release list (one paged request with the workflow's token). Without it the release entries keep
their description, their counts are null, and `releases.state` says so. Standard library only.
"""
from __future__ import annotations

import json
import re
import subprocess
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFS = ROOT / "doctrine" / "datasets.json"
SCHEMA_FILE = ROOT / "doctrine" / "datasets.schema.json"
SCHEMA = "orbit-index/1"
SITE = "https://orbit.theintelligence.company"
REPO = "metacog-osint/orbit"
DOWNLOAD = f"https://github.com/{REPO}/releases/download"
OUT, OUT_SCHEMA = "data/index.json", "data/index.schema.json"
VARS = {"day": r"\d{4}-\d{2}-\d{2}", "month": r"\d{4}-\d{2}", "year": r"\d{4}", "stamp": r"\d[0-9TZ-]*", "days": r"\d+",
        "window": r"\d+d", "nn": r"\d{2}", "shard": r"(?!(?:index|search|rules)\.)[A-Za-z0-9_-]+", "name": r"(?!index\.)[a-z0-9/-]+", "ext": r"json|xml"}
DAILY = ("daily", "twice daily")   # series where a day without a file is a gap
MAX_URLS = 8                       # a site series this short lists every address
MAX_GAPS = 40                      # gaps are listed one by one up to this many
# Files written after the build by other steps (GEO page data, the catalog's shards): reported, not failed, by check.
LATER = ("/data/geo/", "/data/catalog/")


def load(path: Path = DEFS) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pattern(template: str) -> re.Pattern:
    """A template such as '{day}.geo-region.json' as a full-match pattern; a name used twice must match the same."""
    out, seen = "", set()
    for part in re.split(r"(\{\w+\})", template):
        if re.fullmatch(r"\{\w+\}", part):
            n = part[1:-1]
            out += f"(?P={n})" if n in seen else f"(?P<{n}>{VARS[n]})"
            seen.add(n)
        else:
            out += re.escape(part)
    return re.compile(out + r"\Z")


# ---------------------------------------------------------------- what is published
def site_files(site: Path) -> dict[str, int]:
    """Every published data file as its URL path, with its size: site/data, site/feeds and JSON at the site's root."""
    site = Path(site)
    found = [p for top in ("data", "feeds") for p in (site / top).rglob("*") if p.is_file()]
    found += [p for ext in ("*.json", "*.geojson") for p in site.glob(ext)]
    return {"/" + p.relative_to(site).as_posix(): p.stat().st_size for p in sorted(found)}


def _gh(*args):
    return subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8", timeout=90)


def listing(repo: str = REPO, gh=_gh) -> dict[str, list]:
    """{release tag: [[file name, bytes, uploaded at], ...]} from GitHub. Raises when it cannot be read."""
    r = gh("api", "--paginate", f"repos/{repo}/releases?per_page=30", "--jq",
           ".[] | {tag: .tag_name, assets: [.assets[] | [.name, .size, .updated_at]]}")
    if r.returncode:
        raise RuntimeError(f"release list not read: {(r.stderr or '').strip()[:200]}")
    rows = [json.loads(line) for line in r.stdout.splitlines() if line.strip()]
    if not rows:
        raise RuntimeError("release list is empty")
    return {x["tag"]: x["assets"] for x in rows}


def files_of(d: dict, releases: dict, site: dict) -> list[dict]:
    """The entry's files, oldest first."""
    rows = []
    if d.get("release"):
        tag_re, name_re = pattern(d["release"]), pattern(d["file"])
        for tag, assets in releases.items():
            if not tag_re.match(tag):
                continue
            for name, size, at in assets:
                if m := name_re.match(name):
                    rows.append({"url": f"{DOWNLOAD}/{tag}/{name}", "bytes": size, "published": at, **_keys(m)})
    else:
        path_re = pattern(d["path"])
        rows = [{"url": SITE + path, "bytes": size, "published": None, "path": path, **_keys(m)}
                for path, size in site.items() if (m := path_re.match(path))]
    return sorted(rows, key=lambda r: (r["key"], r["published"] or "", r["url"]))


def _keys(m: re.Match) -> dict:
    g = m.groupdict()
    return {"day": g.get("day"), "key": g.get("day") or g.get("stamp") or g.get("month") or g.get("year") or ""}


def gaps(days) -> list[str]:
    have, d, last = set(days), date.fromisoformat(min(days)), date.fromisoformat(max(days))
    out = []
    while d < last:
        if d.isoformat() not in have:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def uncatalogued(defs: dict, releases: dict, site: dict) -> list[str]:
    """Published files in no entry and not excluded, as 'release/file' or a site path."""
    rel = [(pattern(d["release"]), pattern(d["file"])) for d in defs["datasets"] if d.get("release")]
    paths = [pattern(d["path"]) for d in defs["datasets"] if d.get("path")]
    paths += [pattern(n["where"][5:]) for n in defs["not_listed"] if n["where"].startswith("site:")]
    rel += [tuple(pattern(x) for x in n["where"][8:].split("/", 1)) for n in defs["not_listed"] if n["where"].startswith("release:")]
    out = [f"{tag}/{a[0]}" for tag, assets in releases.items() for a in assets
           if not any(t.match(tag) and f.match(a[0]) for t, f in rel)]
    return sorted(out + [p for p in site if not any(r.match(p) for r in paths)])


# ---------------------------------------------------------------- the index
def entry(d: dict, defs: dict, releases: dict | None, site: dict, times: dict) -> dict:
    out = {k: d[k] for k in ("id", "title", "group", "status", "meaning", "cannot_see")}
    known = not d.get("release") or releases is not None
    rows = files_of(d, releases or {}, site)
    if d.get("release"):
        out.update(kind="release", url_template=f"{DOWNLOAD}/{d['release']}/{d['file']}", release_template=d["release"])
    else:
        out.update(kind="site", url_template=SITE + d["path"])
    out["format"] = d["format"]
    if d.get("schema_id"):
        out["schema_id"] = d["schema_id"]
    out["files"] = len(rows) if known else None
    if d.get("path") and "{" in d["path"] and 0 < len(rows) <= MAX_URLS:
        out["urls"] = [r["url"] for r in rows]
    new = rows[-1] if rows else None
    out["newest"] = new and {"url": new["url"], "day": new["day"], "published": new["published"],
                             "bytes": None if new.get("path") == "/" + OUT else new["bytes"], "data_time": times.get(new.get("path"))}
    days = sorted({r["day"] for r in rows if r["day"]})
    out["first_day"], out["last_day"] = (days[0], days[-1]) if days else (None, None)
    missing = gaps(days) if days and d["cadence"] in DAILY else []
    out["days_missing"] = len(missing)
    if 0 < len(missing) <= MAX_GAPS:
        out["missing"] = missing
    out.update(cadence=d["cadence"], rhythm=d["rhythm"], licence=defs["licences"][d["licence"]], credit=defs["credits"][d["credit"]],
               sources=d["sources"], method=f"https://github.com/{REPO}/blob/main/{d['doc']}")
    if d.get("held"):
        out["stable_fields"] = list(d["held"])
    out["fields"] = d["fields"]
    return out


def build(defs: dict, releases: dict | None, site: dict, now: datetime, times: dict | None = None) -> dict:
    at = now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"version": defs["version"], "schema": f"{SITE}/{OUT_SCHEMA}", "built_utc": at, "program": "orbit", "home": f"{SITE}/sources",
            "about": "Every file Orbit publishes. url_template names a file: replace {day} with a UTC day (YYYY-MM-DD), {month} with "
                     "YYYY-MM and {year} with YYYY. newest.url is ready to open; newest.data_time is the time the file itself gives "
                     "for its data. In field names, [] marks each item of a list and {} each value of an object keyed by "
                     "name. A table keeps its column names once (fields, cols, object_cols or columns), and rows[].norad means the column "
                     "norad. stable_fields are the fields other programs rely on; tests hold their names and types. A count here is "
                     "of files, never of events. The health of each source is in the feed's health block.",
            "releases": {"state": "read" if releases is not None else "not read", "read_at": at if releases is not None else None},
            "datasets": [entry(d, defs, releases, site, times or {}) for d in defs["datasets"]],
            "not_listed": defs["not_listed"], "uncatalogued": uncatalogued(defs, releases or {}, site)}


# ---------------------------------------------------------------- a file against its entry
TABLES = (("fields", "rows"), ("cols", "rows"), ("cols", "objects"), ("object_cols", "objects"), ("columns", "objects"))
TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "list": list, "object": dict}


def tables(doc):
    """The document with each table's rows as {column: value}, so a column can be named like any other field."""
    if not isinstance(doc, dict):
        return doc
    doc = dict(doc)
    for cols, rows in TABLES:
        c, r = doc.get(cols), doc.get(rows)
        if isinstance(c, list) and isinstance(r, list) and r and isinstance(r[0], list):
            doc[rows] = [dict(zip(c, x)) for x in r]
    return doc


def reach(doc, path: str):
    """Every value a field path names: yields (found, value). A missing key yields (False, None); a null on the way ends it."""
    level = [doc]
    for step in re.findall(r"\[\d*\]|\{\}|[^.\[\]{}]+", path):
        nxt = []
        for v in level:
            if v is None:
                continue
            if step == "[]":
                nxt += v if isinstance(v, list) else []
            elif step == "{}":
                nxt += list(v.values()) if isinstance(v, dict) else []
            elif step[0] == "[":
                k = int(step[1:-1])
                if isinstance(v, list) and len(v) > k:
                    nxt.append(v[k])
                else:
                    yield False, None
            elif isinstance(v, dict) and step in v:
                nxt.append(v[step])
            else:
                yield False, None
        level = nxt
    for v in level:
        yield True, v


def _is(v, t: str) -> bool:
    if t.endswith("?"):
        return v is None or _is(v, t[:-1])
    return isinstance(v, TYPES[t]) and (t == "boolean" or not isinstance(v, bool))


def held_problems(d: dict, doc, seen: set | None = None) -> list[str]:
    """What an entry's held fields and the document disagree on. `seen` collects the paths that met a value."""
    doc, out = tables(doc), []
    for path, t in (d.get("held") or {}).items():
        bad = set()
        for found, v in reach(doc, path):
            if not found:
                bad.add("missing")
            elif not _is(v, t):
                bad.add(f"{type(v).__name__}, not {t}")
            elif seen is not None:
                seen.add(path)
        out += [f"{d['id']}: {path}: {b}" for b in sorted(bad)]
    return out


def undescribed(d: dict, doc) -> list[str]:
    """The document's top-level keys that no field of the entry names."""
    if not isinstance(doc, dict):
        return []
    names = {re.split(r"[.\[{]", f["name"])[0] for f in d["fields"]}
    return [f"{d['id']}: {k}" for k in doc if k not in names]


# ---------------------------------------------------------------- the schema, checked without a library
def schema_errors(v, s: dict, at: str = "$") -> list[str]:
    """The parts of JSON Schema the index's schema uses: type, enum, pattern, required, properties, additionalProperties, items."""
    ts = s.get("type")
    ts = [ts] if isinstance(ts, str) else ts
    if ts and not any(v is None if t == "null" else _is(v, {"array": "list"}.get(t, t)) for t in ts):
        return [f"{at}: {type(v).__name__} is not {'/'.join(ts)}"]
    out = []
    if "enum" in s and v not in s["enum"]:
        out.append(f"{at}: {v!r} not in {s['enum']}")
    if "pattern" in s and isinstance(v, str) and not re.search(s["pattern"], v):
        out.append(f"{at}: {v!r} does not match {s['pattern']}")
    if isinstance(v, dict):
        out += [f"{at}: no {k}" for k in s.get("required", []) if k not in v]
        for k, x in v.items():
            sub = s.get("properties", {}).get(k, s.get("additionalProperties", {}))
            if sub is False:
                out.append(f"{at}: {k} is not in the schema")
            elif isinstance(sub, dict):
                out += schema_errors(x, sub, f"{at}.{k}")
    if isinstance(v, list) and "items" in s:
        for i, x in enumerate(v):
            out += schema_errors(x, s["items"], f"{at}[{i}]")
    return out


# ---------------------------------------------------------------- the step
def write(site: Path, releases: dict | None, now: datetime | None = None, defs: dict | None = None) -> tuple[dict, list[str]]:
    """Write site/data/index.json and its schema from the files in `site`. Returns the index and what to warn of: files with no entry,
    fields with no description, held fields a file no longer has."""
    site, defs = Path(site), defs or load()
    (site / "data").mkdir(parents=True, exist_ok=True)
    schema = load(SCHEMA_FILE)
    for rel in (OUT_SCHEMA, OUT):   # both list themselves, so both exist before the files are counted
        (site / rel).write_text(json.dumps(schema, indent=1) + "\n", encoding="utf-8", newline="\n")
    files, times, warn = site_files(site), {}, []
    for d in defs["datasets"]:
        if not d.get("path") or d["id"] == "index" or not (d.get("time_field") or d.get("held")):
            continue
        for path in [p for p in files if pattern(d["path"]).match(p) and p.endswith("json")][:MAX_URLS]:
            try:
                doc = json.loads((site / path[1:]).read_text(encoding="utf-8"))
            except ValueError as exc:
                warn.append(f"{path}: not JSON ({exc})")
                continue
            times[path] = doc.get(d.get("time_field")) if isinstance(doc, dict) else None
            warn += held_problems(d, doc) + ([f"field with no description: {x}" for x in undescribed(d, doc)] if "{" not in d["path"] else [])
    doc = build(defs, releases, files, now or datetime.now(timezone.utc), times)
    errs = schema_errors(doc, schema)
    if errs:
        (site / OUT).unlink()
        raise ValueError("index does not match its schema: " + "; ".join(errs[:5]))
    (site / OUT).write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    return doc, [f"no entry in doctrine/datasets.json: {x}" for x in doc["uncatalogued"]] + warn


def build_errors(site: Path) -> list[str]:
    """For tools/orbit.py check: files the build wrote that no entry covers."""
    return [f"{p}: published but not described in doctrine/datasets.json" for p in uncatalogued(load(), {}, site_files(site))
            if not p.startswith(LATER)]

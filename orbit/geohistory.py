"""The element-set history of each object near GEO, for the object page (method.md, "Element-set history near GEO").

  /data/history/geo/<year>/<nn>.json   every set held with an epoch in that year, for the catalog numbers ending in nn
  /data/history/geo/index.json         which objects have sets, and how many in each year

Made at each site update from the monthly geo-elements-YYYY-MM.json.gz files of the geo-YYYY releases, which the update run
downloads for the GEO page (this year's and last year's). No request and no store of its own: the same monthly files give the same
bytes, so a past year's files stop changing. Those files hold every object in the public GEO region query and nothing else.

Each set keeps its orbit as the GEO page rounds it (epoch to the second), with the mean longitude at the epoch and the drift from
maneuver.geo_position, worked out before the rounding. The release holds the sets unrounded. Standard library only."""
from __future__ import annotations

import gzip
import json
import re
import shutil
from pathlib import Path

from orbit import maneuver

SCHEMA, INDEX_SCHEMA = "orbit-geo-history/1", "orbit-geo-history-index/1"
CITE = "Orbital data: USSPACECOM (space-track.org); basic SSA data, redistributed with citation"
COLS = ["epoch", "n", "e", "i", "raan", "argp", "M", "lon", "drift_deg_day"]
FOLDER = Path("data") / "history" / "geo"
MONTH_FILE = re.compile(r"geo-elements-(\d{4})-(\d{2})\.json\.gz\Z")


def shard(norad: int) -> str:
    """The last two digits of a catalog number, which name its file."""
    return f"{int(norad) % 100:02d}"


def month_files(release: Path) -> dict[str, list[Path]]:
    """{year: its monthly element files, in order}."""
    out: dict[str, list[Path]] = {}
    for p in sorted(Path(release).glob("geo-elements-*.json.gz")):
        if m := MONTH_FILE.match(p.name):
            out.setdefault(m.group(1), []).append(p)
    return out


def set_row(epoch: str, n: float, e: float, i: float, raan: float, argp: float, ma: float) -> list:
    """One element set as a row of COLS."""
    at = maneuver.geo_position([epoch, n, e, i, raan, argp, ma])
    return [epoch[:19], round(n, 8), round(e, 7), round(i, 4), round(raan, 4), round(argp, 4), round(ma, 4),
            at["lon"], at["drift_deg_day"]]


def year_sets(paths: list[Path]) -> dict[int, dict[str, str]]:
    """{norad: {epoch: its row as JSON}} from one year's monthly files. A repeated epoch keeps the last one read. A set
    with a missing number is left out."""
    want = ("norad", "epoch", "n", "e", "i", "raan", "argp", "M")
    out: dict[int, dict[str, str]] = {}
    for p in paths:
        with gzip.open(p, "rt", encoding="utf-8") as f:
            doc = json.load(f)
        at = [doc["cols"].index(c) for c in want]
        for r in doc["rows"]:
            norad, *el = (r[k] for k in at)
            if None not in el:
                out.setdefault(int(norad), {})[el[0]] = json.dumps(set_row(*el), separators=(",", ":"))
    return out


def write(release: Path, site: Path) -> dict:
    """Write the history files into `site` and return the index. A month file that cannot be read raises, and leaves no
    history files rather than some."""
    out = Path(site) / FOLDER
    shutil.rmtree(out, ignore_errors=True)
    objects: dict[int, dict[str, int]] = {}
    first = last = None
    try:
        for year, paths in month_files(release).items():
            held = year_sets(paths)
            (out / year).mkdir(parents=True, exist_ok=True)
            files: dict[str, list[str]] = {}
            for norad in sorted(held):
                epochs = sorted(held[norad])
                files.setdefault(shard(norad), []).append(f'"{norad}":[' + ",".join(held[norad][t] for t in epochs) + "]")
                objects.setdefault(norad, {})[year] = len(epochs)
                first, last = min(first or epochs[0], epochs[0]), max(last or epochs[-1], epochs[-1])
            head = json.dumps({"schema": SCHEMA, "source": CITE, "year": int(year), "cols": COLS}, separators=(",", ":"))
            for nn, parts in files.items():
                (out / year / f"{nn}.json").write_text(head[:-1] + ',"objects":{' + ",".join(parts) + "}}\n",
                                                       encoding="utf-8", newline="\n")
        if not objects:
            raise ValueError("no element sets in the monthly files")
        index = {"schema": INDEX_SCHEMA, "source": CITE, "path": "/data/history/geo/{year}/{nn}.json",
                 "first_epoch": first[:19] + "Z", "newest_epoch": last[:19] + "Z", "years": sorted({y for v in objects.values() for y in v}),
                 "sets": sum(sum(v.values()) for v in objects.values()),
                 "objects": {str(k): objects[k] for k in sorted(objects)}}
        (out / "index.json").write_text(json.dumps(index, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    except Exception:
        shutil.rmtree(out, ignore_errors=True)
        raise
    return index

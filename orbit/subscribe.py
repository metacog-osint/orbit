"""Subscription files (orbit-2.77): Atom and JSON Feed of every feed item, one pair for orbit changes and one per kind
of item, under site/feeds/, written with the kit's builder. tools/orbit.py writes them at build; tools/geo_page.py
writes them again once it has added the relocation items to the feed."""

from __future__ import annotations

import sys
from pathlib import Path

from orbit import feed

KIT = Path(__file__).resolve().parents[1] / "doctrine" / "kit" / "python"

# The kinds of feed item (the second part of an item id) that get a feed of their own even when none is in the feed
# this run, so a subscription never breaks; and the kinds in the "changes" feed.
FEED_KINDS = ("launch", "late-object", "reentries", "breakup", "relocation", "maneuver", "owner-change", "baseline",
              "imaging", "reentry-forecast", "constellations", "navhealth", "belt-move")
FEED_CHANGE_KINDS = ("relocation", "belt-move", "maneuver", "breakup")


def write(site: Path, feed_doc: dict) -> dict:
    """Write site/feeds/ from a feed document and return its index."""
    if str(KIT) not in sys.path:
        sys.path.insert(0, str(KIT))
    from tic_doctrine import feeds as tic_feeds
    return tic_feeds.build(feed_doc, Path(site) / "feeds", site=feed.SITE, title="Orbit", by=[("kind", "id:2")],
                           views=[("changes", "id:2", list(FEED_CHANGE_KINDS))], known={"kind": list(FEED_KINDS)})

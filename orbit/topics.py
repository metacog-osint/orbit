"""One file per topic, for a reader that needs one part of data/snapshot.json (about 600 KB): /data/topics/<topic>.json.

Each file holds the snapshot's own blocks under their own names, word for word, with the statuses of the lanes they come from. The snapshot
stays as it is. A block the snapshot does not have is left out, never written as empty.
"""
from __future__ import annotations

SCHEMA = "orbit-topic/1"
# topic: (the snapshot's blocks, the lanes they come from)
TOPICS = {
    "launches": (("launches", "payload_sets"), ("catalog", "paths")),
    "reentries": (("reentries", "reentry_months", "nspoc", "decay", "reentry_sets", "tip_check", "tip_error"),
                  ("catalog", "decay", "nspoc")),
    "orbit-changes": (("maneuvers", "corrections"), ("maneuver",)),
    "catalog-counts": (("gcat_updated", "hygiene", "catalog_changes", "breakups", "baseline"), ("catalog",)),
    "asat-rpo": (("counterspace", "rpo"), ("counterspace", "rpo")),
}


def build(snapshot: dict) -> dict[str, dict]:
    """{topic: document}."""
    lanes = snapshot.get("lanes") or {}
    return {t: {"schema": SCHEMA, "topic": t, "generated_at": snapshot.get("generated_at"),
                "method_version": snapshot.get("method_version"), "lanes": {k: lanes[k] for k in from_ if k in lanes},
                **{b: snapshot[b] for b in blocks if b in snapshot}} for t, (blocks, from_) in TOPICS.items()}

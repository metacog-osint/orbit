"""On an Actions cache miss, update.yml takes the last run's state from the private archive: data/state from lane
`state`, data/snapshot.json from lane `site`. Both are restored to a temporary folder first and copied into data/
only when both are complete, so a half restore never reaches a run. Always exits 0: without a restore the run is a
first reading, and the warning says so.

    python tools/restore_state.py --tmp "$RUNNER_TEMP/restore"
"""
from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tic_archive as ta  # noqa: E402


def restore(data_dir: Path, store, tmp: Path) -> str:
    """The sentence to warn with: which source the state came from, or why there is none."""
    got = {}
    for lane in ("state", "site"):
        try:
            got[lane] = ta.Archive(store, "orbit", lane).restore(Path(tmp) / lane)["stamp"]
            if lane == "site" and not (Path(tmp) / lane / "snapshot.json").is_file():
                raise ta.ArchiveError("the snapshot holds no snapshot.json")
        except Exception as exc:  # noqa: BLE001  (any failure leaves data/ as it was)
            return (f"No Actions cache entry and the archive restore failed (lane {lane}: {type(exc).__name__}), "
                    "so this run is a first reading and can report no catalog change.")
    data_dir = Path(data_dir)
    shutil.copytree(Path(tmp) / "state", data_dir / "state", dirs_exist_ok=True)
    shutil.copyfile(Path(tmp) / "site" / "snapshot.json", data_dir / "snapshot.json")
    return (f"No Actions cache entry; state restored from tic-archive, snapshot {got['state']} (lane state) and "
            f"{got['site']} (lane site).")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", default=str(Path(__file__).resolve().parents[1] / "data"))
    ap.add_argument("--tmp", help="empty folder to restore into first (default: a new temporary one)")
    a = ap.parse_args(argv)
    tmp = Path(a.tmp) if a.tmp else Path(tempfile.mkdtemp(prefix="orbit-restore-"))
    print(f"::warning::{restore(Path(a.data), ta.GhStore(), tmp)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

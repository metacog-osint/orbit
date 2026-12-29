"""tools/restore_state.py: an Actions cache miss restores the state from the archive. Offline (DirStore)."""
import contextlib
import io
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import restore_state  # noqa: E402
import tic_archive as ta  # noqa: E402

NOW = datetime(2026, 11, 27, 12, 0, tzinfo=timezone.utc)


def write(root: Path, files: dict):
    for name, body in files.items():
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body)


def tree(root: Path) -> dict:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


class Restore(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.td = Path(td.name)
        self.store = ta.DirStore(self.td / "store")
        self.state = {"catalog_index.json.gz": b"index", "spacetrack/state.json": b"{}"}
        write(self.td / "src" / "state", self.state)
        write(self.td / "src" / "site", {"snapshot.json": b'{"lanes": {}}\n', "feed.geojson": b"{}"})

    def put(self, lane):
        with contextlib.redirect_stdout(io.StringIO()):
            ta.Archive(self.store, "orbit", lane).put(self.td / "src" / lane, now=NOW + timedelta(seconds=len(lane)))

    def run_restore(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return restore_state.restore(self.td / "data", self.store, self.td / "tmp")

    def test_gives_back_what_the_cache_holds(self):
        self.put("state")
        self.put("site")
        said = self.run_restore()
        self.assertIn("State restored from tic-archive", said)
        want = {f"state/{k}": v for k, v in self.state.items()}
        want["snapshot.json"] = b'{"lanes": {}}\n'
        self.assertEqual(tree(self.td / "data"), want)

    def test_a_half_restore_copies_nothing(self):
        self.put("state")
        said = self.run_restore()
        self.assertIn("lane site", said)
        self.assertIn("first reading", said)
        self.assertFalse((self.td / "data").exists())

    def test_required_stops_the_run_when_the_restore_fails(self):
        self.put("state")   # no site lane: the restore fails
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = restore_state.main(["--data", str(self.td / "data"), "--tmp", str(self.td / "tmp"), "--required"],
                                    store=self.store)
        self.assertEqual(rc, 1)
        self.assertIn("::error::The archive restore failed", out.getvalue())
        self.assertFalse((self.td / "data").exists())
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(restore_state.main(["--data", str(self.td / "data"), "--tmp", str(self.td / "tmp2")],
                                                store=self.store), 0)

    def test_the_workflow_keeps_the_state_out_of_the_actions_cache(self):
        wf = (ROOT / ".github" / "workflows" / "update.yml").read_text(encoding="utf-8")
        self.assertIn("python tools/restore_state.py --required", wf)
        self.assertNotIn("--exclude 'catalog_index.json.gz'", wf)
        self.assertNotIn("actions/cache", wf)        # Space-Track material stays in the private archive only
        self.assertNotIn("key: orbit-state-", wf)
        self.assertIn("ORBIT_CASES_REQUIRED", wf)    # the known-case checks run where the case files are
        self.assertIn("--lane cases --dest data/state/spacetrack", wf)


if __name__ == "__main__":
    unittest.main()

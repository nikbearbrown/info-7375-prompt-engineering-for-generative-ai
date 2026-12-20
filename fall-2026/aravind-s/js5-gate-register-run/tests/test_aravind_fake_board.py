"""Aravind's own JS4 test: the fake board leaves the run incomplete and its memory unchanged (PLAN.md).

My situation, as I wrote it on 2026-11-28: "The fake board returns an unsuccessful response while the other boards
complete their checks."

What must happen, as I wrote it: "The overall run must be marked incomplete, and the fake board's memory must remain
unchanged. The successful boards should not cause the failed board to be treated as successfully checked."

The case is real: W2's live run of 2026-11-28 (runs/2026-11-28T235430.917309Z-W2), where Verkada and Palantir were
read and the fake board answered HTTP 404. It is replayed in a temporary folder, against copies of the memory W2 read
that day; the repo's state/ is never touched. My expected results are the five values below.

Run it from the repo root:  python3 -m unittest tests.test_aravind_fake_board -v
"""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from job_agent import policy, search

from .loop_helpers import REPO

# ---------------------------------------------------------------------------------------------------------------
# My expected results: based on my own prediction.
#
# 1. The whole run should end as incomplete.
EXPECTED_RUN_EXIT = "incomplete"
#
# 2. The two real boards should be read successfully.
EXPECTED_REAL_BOARDS_STATUS = "read"
#
# 3. The fake board should be unverified.
EXPECTED_FAKE_BOARD_STATUS = "unverified"
#
# 4. The fake board should have no counts.
EXPECTED_FAKE_BOARD_COUNTS = None
#
# 5. The fake board's memory should remain unchanged.
EXPECTED_FAKE_BOARD_MEMORY_CHANGES = False
# ---------------------------------------------------------------------------------------------------------------

SAVED = "2026-11-28T235430.917309Z-W2"
FAKE = "greenhouse-no-such-board-js2-test"
REAL = ("greenhouse-verkada", "lever-palantir")
# The memory W2 read on 2026-11-28: version 1 of each real board and notes version 2, with the earlier files beside
# them, as they were in state/ before that run.
STATE_FILES = ("greenhouse-verkada.json", "greenhouse-verkada.v1.json", "lever-palantir.json",
               "lever-palantir.v1.json", "notes.v0.json", "notes.v1.json", "notes.v2.json")


def fake_board_files(state: Path) -> dict:
    """Every file in state/ named after the fake board (a temporary file's hidden name too), with its bytes."""
    return {p.name: p.read_bytes() for p in sorted(state.iterdir()) if p.name.lstrip(".").startswith(FAKE)}


@unittest.skipUnless((REPO / "runs" / SAVED).is_dir() and all((REPO / "state" / name).exists() for name in STATE_FILES),
                     "the saved run or the memory files are not in this copy of the repo")
class MyFakeBoardTest(unittest.TestCase):

    def test_the_fake_board_leaves_the_run_incomplete_and_its_memory_unchanged(self):
        expected = {"EXPECTED_RUN_EXIT": EXPECTED_RUN_EXIT, "EXPECTED_REAL_BOARDS_STATUS": EXPECTED_REAL_BOARDS_STATUS,
                    "EXPECTED_FAKE_BOARD_STATUS": EXPECTED_FAKE_BOARD_STATUS,
                    "EXPECTED_FAKE_BOARD_COUNTS": EXPECTED_FAKE_BOARD_COUNTS,
                    "EXPECTED_FAKE_BOARD_MEMORY_CHANGES": EXPECTED_FAKE_BOARD_MEMORY_CHANGES}
        blanks = [name for name, value in expected.items() if value is ...]
        if blanks:
            self.skipTest("my expected results are not filled in yet: " + ", ".join(blanks))

        root = Path(tempfile.mkdtemp(prefix="aravind-fake-board-"))
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        for folder in ("persona", "boards", "state", "runs", "history"):
            (root / folder).mkdir()
        shutil.copy(REPO / "persona" / "jane-doe.json", root / "persona")
        shutil.copy(REPO / "FILTER.md", root)
        for name in ("w1.json", "w2.json"):
            shutil.copy(REPO / "boards" / name, root / "boards")
        for name in STATE_FILES:
            shutil.copy(REPO / "state" / name, root / "state")
        shutil.copytree(REPO / "runs" / SAVED, root / "runs" / SAVED)
        files = policy.Files(root, write_roots=["runs", "state"],
                             read_roots=["persona", "boards", "state", "runs", "history", "FILTER.md"])

        before = fake_board_files(root / "state")
        report = search.search(
            worker="W2", files=files, state_root=root / "state", runs_root=root / "runs", live=False,
            label="staged: Aravind's own test", replay=root / "runs" / SAVED,
            lists={"W1": root / "boards" / "w1.json", "W2": root / "boards" / "w2.json"},
            persona=root / "persona" / "jane-doe.json", filter_md=root / "FILTER.md",
            history_root=root / "history", say=lambda line: None)
        after = fake_board_files(root / "state")
        summary = json.loads((root / "runs" / report["run_id"] / "summary.json").read_text(encoding="utf-8"))
        boards = {entry["board"]: entry for entry in summary["boards"]}

        self.assertEqual(report["exit"]["status"], EXPECTED_RUN_EXIT, report["exit"])
        for name in REAL:
            self.assertEqual(boards[name]["status"], EXPECTED_REAL_BOARDS_STATUS, name)
        self.assertEqual(boards[FAKE]["status"], EXPECTED_FAKE_BOARD_STATUS)
        self.assertEqual(boards[FAKE]["counts"], EXPECTED_FAKE_BOARD_COUNTS)
        self.assertEqual(after != before, EXPECTED_FAKE_BOARD_MEMORY_CHANGES, sorted(after))


if __name__ == "__main__":
    unittest.main()

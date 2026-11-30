"""Runs tests/expected/watch_cases.json through the real state boundary.

JS4 (CONTRACT v0.13 items 4-5, ported from JS2's v0.5 item 4 and v0.6 items 1-2): state lives
in state/state_v<N>.json, one section per board key, read and written through the tool layer
by agent/memory.py's S2 (diff_board) and S7 (next_state, write_state). Each case writes (or,
for state_before null, does not write) a state file holding the case's ids under
greenhouse:stripe, and builds a board response whose ids are JSON numbers, so the str(id)
conversion and the string-to-string comparison are both exercised. The table itself is
unchanged; only the state format changed.
"""

import json
import tempfile
import unittest
from pathlib import Path

from support import constructed_state, load_table

from agent.memory import diff_board, load_state, next_state, write_state
from agent.policy import Policy
from agent.state import parse_board_response
from agent.tool_layer import ToolLayer

TABLE = load_table("watch_cases.json")
BOARD = "greenhouse:stripe"
SOURCE = {"file": "constructed_watch_case.json", "sha256": "1" * 64, "at": "2026-11-02T00:00:00+00:00"}


class WatchCases(unittest.TestCase):
    def test_every_case(self):
        for row in TABLE["cases"]:
            with self.subTest(case=row["id"]), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "state").mkdir()
                if row["state_before"] is not None:
                    (root / "state" / "state_v1.json").write_text(
                        json.dumps(constructed_state({BOARD: row["state_before"]})), encoding="utf-8")
                tools = ToolLayer(Policy(root, [("boards-api.greenhouse.io", "stripe")]))
                raw = json.dumps({"jobs": [{"id": i, "title": f"Job {i}"} for i in row["response_ids"]]}).encode()

                postings = parse_board_response(raw)
                state = load_state(tools, "state")
                diff = diff_board(state, BOARD, postings, set(), SOURCE)
                write_state(tools, "state", state.version, next_state(state, [diff], "constructed", SOURCE["at"]))

                self.assertEqual(diff.baseline, row["expect_baseline"], "baseline")
                self.assertEqual(diff.new, row["expect_new"], "new ids")
                saved = load_state(tools, "state")
                self.assertEqual(saved.version, state.version + 1)
                self.assertCountEqual(saved.boards[BOARD], row["expect_state_after"], "state after the run")


if __name__ == "__main__":
    unittest.main()

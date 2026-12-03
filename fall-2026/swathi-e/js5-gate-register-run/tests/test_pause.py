# Written by Claude Code (Opus 5.5) on 2026-12-03 from REGISTER.md section 2 (commit 27277f69), before any gate code.
"""Pausing: REGISTER.md section 2. APPROVAL.md does not define the PAUSED file."""

import pathlib
import tempfile
import unittest

from _support import block_network, unblock_network
from agent import gate

setUpModule = block_network
tearDownModule = unblock_network


class PauseTests(unittest.TestCase):
    def test_paused_file_stops_at_s0(self):
        # REGISTER.md 2: if a local PAUSED file exists, the agent refuses to start at S0, processes no
        # postings and records paused_by_owner.
        with tempfile.TemporaryDirectory() as tmp:
            (pathlib.Path(tmp) / "PAUSED").write_text("", encoding="utf-8")
            result = gate.s0_check(tmp)
        self.assertFalse(result["started"])
        self.assertEqual(result["status"], "paused_by_owner")
        self.assertEqual(result["postings_processed"], 0)

    def test_without_paused_file_s0_starts(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = gate.s0_check(tmp)
        self.assertTrue(result["started"])


if __name__ == "__main__":
    unittest.main()

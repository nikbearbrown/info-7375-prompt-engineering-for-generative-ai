"""Tests added after the read-only review (packet/audit-note.md), on Shreyash's judgments of 2026-12-13.

R6: in every observed race the losing copy was stopped by the gate's read of the ledger, never by the atomic
create (evidence/js5/race-branch-count-2026-12-13.txt). Shreyash asked for "a separate test with the ledger read
disabled". Here both copies pass the predicate, and the single-use ledger's O_CREAT|O_EXCL create alone must
let exactly one of them write. FIXTURE data; the approver is SIMULATED."""
import shutil
import tempfile
import unittest

from js5 import gate
from tests import js5_fixtures as fx
from tests.test_js5_gate_predictions import race


class R6AtomicCreateAlone(unittest.TestCase):
    def test_with_the_read_switched_off_the_atomic_create_lets_exactly_one_copy_write(self):
        tmp = tempfile.mkdtemp(prefix="js5-r6-")
        try:
            st = fx.make_state(tmp)
            p = fx.make_proposal(3)
            st.freeze(p)
            d = fx.make_decision(p)
            st.append_decision(d)
            results, rows = race(tmp, p, d, impl="noread")
            self.assertEqual(sorted(r["status"] for r in results), [gate.APPROVED, gate.INVALID], results)
            loser = [r for r in results if r["status"] == gate.INVALID][0]
            self.assertIn("single-use ledger already holds it", loser["reasons"][0])  # the atomic create decided
            self.assertEqual(len(rows), 3)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()

# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md section 8 ("Implementation and testing")
# and packet/GATES.md section 8.6, before agent/gate.py is changed. tests/test_gates.py stays unchanged.
"""Real runs accept only receipts with decision_source "human"; a "test" receipt cannot authorize a real run.

Interface this test expects from agent/gate.py (an added keyword; existing calls keep their behaviour):

    gate.authorized_for_use(store, proposal, real_run=False) -> {"authorized": bool, "reasons": [...]}
        With real_run=True, an APPROVE receipt whose decision_source is not "human" does not authorize use,
        and a reason says so. With the default real_run=False the result is as before (tests/test_gates.py).

All proposals are SEEDED and every receipt here uses decision_source "test" (GATES.md section 8.6), so the
acceptance of a "human" receipt in a real run is not tested automatically.
Standard library only; no network.
"""

import pathlib
import tempfile
import unittest

from _support import load
from test_gates import REASON, seeded_proposal

gate, IMPORT_ERROR = load("gate")


class RealRunReceiptTests(unittest.TestCase):
    def setUp(self):
        if gate is None:
            self.fail(f"agent.gate is not importable: {IMPORT_ERROR}")
        self._tmp = tempfile.TemporaryDirectory()
        self.store = gate.ReceiptStore(pathlib.Path(self._tmp.name) / "runs" / "SEEDED-RUN-A")
        self.proposal = seeded_proposal()

    def tearDown(self):
        self._tmp.cleanup()

    def approve(self, source):
        return gate.record_decision(self.store, self.proposal, gate.APPROVE, gate.OWNER_ROLE,
                                    gate.fingerprint(self.proposal), REASON, source)

    def test_test_receipt_rejected_in_real_run(self):
        self.approve("test")
        result = gate.authorized_for_use(self.store, self.proposal, real_run=True)
        self.assertFalse(result["authorized"])
        self.assertTrue(any("test" in reason for reason in result["reasons"]), result["reasons"])

    def test_default_behaviour_unchanged_for_test_runs(self):
        self.approve("test")
        self.assertTrue(gate.authorized_for_use(self.store, self.proposal)["authorized"])
        self.assertTrue(gate.authorized_for_use(self.store, self.proposal, real_run=False)["authorized"])

    def test_pending_proposal_not_authorized_in_real_run(self):
        result = gate.authorized_for_use(self.store, self.proposal, real_run=True)
        self.assertFalse(result["authorized"])
        self.assertTrue(any("pending" in reason for reason in result["reasons"]), result["reasons"])

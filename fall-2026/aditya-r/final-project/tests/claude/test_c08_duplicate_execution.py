"""C08 — duplicate execution across database instances (H5, C5 "atomically").

AI-authored (Claude Opus 5.5, 2026-12-17). Not part of Aditya's student-authored gate.
The sequential test shows the "used" state is persisted in the database; the threaded
test exercises two instances racing on the same approval.
"""

from __future__ import annotations

import threading
import unittest

from daythread.testing import ConstantChecker
from tests.claude._support import ClaudeCase


class DuplicateExecution(ClaudeCase):
    def test_second_instance_sees_the_approval(self):
        first = self.make()
        _records, _rid, snap, _decision = self.approved(first)
        second = self.make()
        self.assertEqual(self.proposal(second, snap.proposal_id)["status"], "approved")
        self.assertNoReceipts(first, second)

    def test_sequential_instances_produce_one_receipt(self):
        first = self.make()
        _records, _rid, snap, decision = self.approved(first)
        second = self.make()
        results = [first.execute(snap.proposal_id), second.execute(snap.proposal_id)]
        self.assertEqual(sorted(r.reason for r in results), ["already_executed", "executed"])
        self.assertEqual(sum(r.executed for r in results), 1)
        loser = next(r for r in results if not r.executed)
        self.assertIsNone(loser.receipt)
        winner = next(r for r in results if r.executed)
        self.assertSimulatedReceipt(winner.receipt, proposal_id=snap.proposal_id,
                                    digest=snap.digest, decision_id=decision.decision_id,
                                    action=snap.content["proposed_action"])
        self.assertEqual(list(first.receipts()), [winner.receipt])
        self.assertEqual(list(second.receipts()), [winner.receipt])
        third = self.make()
        self.assertEqual(third.execute(snap.proposal_id).reason, "already_executed")
        self.assertEqual(len(third.receipts()), 1)

    def test_concurrent_instances_produce_one_receipt(self):
        setup = self.make()
        _records, _rid, snap, _decision = self.approved(setup)
        barrier = threading.Barrier(2)
        results, errors = [], []

        def worker():
            try:
                app = self.make(ConstantChecker(0.95))   # each thread opens its own instance
                barrier.wait(timeout=10)
                results.append(app.execute(snap.proposal_id))
            except BaseException as exc:   # re-raised below in the main thread
                errors.append(exc)
                barrier.abort()

        threads = [threading.Thread(target=worker) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)
        real_errors = [e for e in errors if not isinstance(e, threading.BrokenBarrierError)]
        if real_errors:
            raise real_errors[0]
        self.assertEqual(len(results), 2)
        self.assertEqual(sorted(r.reason for r in results), ["already_executed", "executed"])
        self.assertEqual(len(self.make().receipts()), 1)


if __name__ == "__main__":
    unittest.main()

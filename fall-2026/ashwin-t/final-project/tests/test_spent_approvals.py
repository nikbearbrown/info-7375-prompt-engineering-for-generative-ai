"""An approval refused for drift is spent, and a restore does not revive it (C-015).

The hole this closes was real and was demonstrated before it was fixed:

    show -> approve -> plant a change in a cited line -> release REFUSED
         -> restore the bytes -> release SUCCEEDED, on the original approval

Nobody looked at anything between the refusal and the release. The signature
was given against a fingerprint, the fingerprint moved, and then it moved
back, and the gate treated "matches again" as "still approved". That is
exactly the reasoning CONTRACT 2.4 refuses to do anywhere else: it says a
difference refuses *for any reason* and makes no attempt to classify a change
as benign. Undoing a change is still a change having happened.

``ReproduceTheHole`` runs the original sequence and asserts the new refusal,
so if the rule is ever removed the test fails with the attack in the output
rather than with an abstract assertion.

Every test uses a temp project root built from a *pristine* copy of the
preserved run (``tests/runfixture``), so the real ``evidence/`` tree, the real
gate log and the real ``ap-0001`` are only ever read. ``TheRealApprovalIsSpent``
makes a read-only assertion about the live tree and writes nothing.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent import gate  # noqa: E402
from tests import runfixture  # noqa: E402
from tracecase import changedemo  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(HERE)
LIVE_RUN = "dev-stale-cache-01-live-06"
LIVE_SOURCE = os.path.join(PROJECT_ROOT, "evidence", "runs", LIVE_RUN)
T0 = datetime(2026, 12, 17, 17, 10, 0, tzinfo=timezone.utc)


class TTY(io.StringIO):
    def isatty(self):
        return True


@unittest.skipUnless(os.path.isdir(LIVE_SOURCE), "preserved live run not present")
class SpentCase(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="tracecase-spent-")
        self.addCleanup(shutil.rmtree, self.root, True)
        destination = os.path.join(self.root, "evidence", "runs", LIVE_RUN)
        os.makedirs(os.path.dirname(destination))
        runfixture.copy_run(LIVE_SOURCE, destination, LIVE_RUN)
        self.out = io.StringIO()

    # -- helpers ----------------------------------------------------------

    def show(self, offset=0):
        return gate.show(LIVE_RUN, root=self.root, now=T0 + timedelta(seconds=offset))

    def approve(self, proposal, offset):
        return gate.approve(
            LIVE_RUN,
            root=self.root,
            now=T0 + timedelta(seconds=offset),
            stdin=TTY(
                "".join(
                    answer + "\n"
                    for answer in [
                        "Priya Raman",
                        proposal["fingerprint"][: gate.FINGERPRINT_PREFIX_LEN],
                        "Accepting as a bounded mitigation inside the sandbox.",
                        gate.APPROVE_WORD,
                    ]
                )
            ),
            stdout=self.out,
        )

    def release(self, offset):
        return gate.release(LIVE_RUN, root=self.root, now=T0 + timedelta(seconds=offset))

    def log(self):
        return gate.read_log(self.root)

    def refusals(self, reason):
        return [
            entry
            for entry in self.log()
            if entry.get("event") == "refused" and entry.get("reason") == reason
        ]


class ReproduceTheHole(SpentCase):
    """The exact sequence that used to work, asserted not to."""

    def test_restoring_the_evidence_does_not_revive_the_approval(self):
        proposal = self.show()
        approval = self.approve(proposal, 10)
        self.assertEqual(approval["approval_id"], "ap-0001")

        changedemo.plant(LIVE_RUN, root=self.root)

        with self.assertRaises(gate.GateRefused) as drift:
            self.release(60)
        self.assertIn("state changed since approval", str(drift.exception))

        changedemo.restore(LIVE_RUN, root=self.root)

        # The bytes match the approved fingerprint again. That is not enough.
        with self.assertRaises(gate.GateRefused) as spent:
            self.release(120)
        self.assertIn("ap-0001", str(spent.exception))
        self.assertIn("cannot be used again", str(spent.exception))
        self.assertIn("even though the state now matches", str(spent.exception))

    def test_the_state_really_does_match_again_after_the_restore(self):
        """Otherwise the test above would pass for the wrong reason."""
        proposal = self.show()
        approval = self.approve(proposal, 10)
        changedemo.plant(LIVE_RUN, root=self.root)
        with self.assertRaises(gate.GateRefused):
            self.release(60)
        changedemo.restore(LIVE_RUN, root=self.root)

        status = changedemo.status(LIVE_RUN, self.root)
        self.assertTrue(status["matches"])
        self.assertEqual(status["live_fingerprint"], approval["fingerprint"])

    def test_a_fresh_approval_after_the_refusal_does_release(self):
        """The rule must require a new human decision, not forbid release."""
        proposal = self.show()
        self.approve(proposal, 10)
        changedemo.plant(LIVE_RUN, root=self.root)
        with self.assertRaises(gate.GateRefused):
            self.release(60)
        changedemo.restore(LIVE_RUN, root=self.root)

        fresh = self.show(130)
        second = self.approve(fresh, 140)
        self.assertEqual(second["approval_id"], "ap-0002")

        record = self.release(150)
        self.assertTrue(record)
        self.assertEqual(
            [e.get("event") for e in self.log()].count("release"),
            1,
            "exactly one release, on the fresh approval",
        )

    def test_the_release_that_finally_works_is_the_second_approval(self):
        proposal = self.show()
        first = self.approve(proposal, 10)
        changedemo.plant(LIVE_RUN, root=self.root)
        with self.assertRaises(gate.GateRefused):
            self.release(60)
        changedemo.restore(LIVE_RUN, root=self.root)
        second = self.approve(self.show(130), 140)
        self.release(150)

        released = [e for e in self.log() if e.get("event") == "release"]
        self.assertEqual(released[0].get("approval_id"), second["approval_id"])
        self.assertNotEqual(released[0].get("approval_id"), first["approval_id"])


class WhatSpendsAnApproval(SpentCase):
    def test_only_a_fingerprint_change_spends_one(self):
        self.assertEqual(gate.SPENDING_REASONS, frozenset({"fingerprint_changed"}))

    def test_an_expired_window_does_not_spend_the_approval(self):
        """A closed window is a reason to ask again, not evidence of drift."""
        proposal = self.show()
        self.approve(proposal, 10)
        with self.assertRaises(gate.GateRefused) as expired:
            self.release(60 * 60 * 3)
        self.assertIn("window closed", str(expired.exception))
        self.assertFalse(gate.approval_is_spent(LIVE_RUN, "ap-0001", root=self.root))

    def test_an_approval_that_was_never_refused_is_not_spent(self):
        proposal = self.show()
        self.approve(proposal, 10)
        self.assertFalse(gate.approval_is_spent(LIVE_RUN, "ap-0001", root=self.root))

    def test_a_clean_release_still_works(self):
        """The guard must not break the ordinary path."""
        proposal = self.show()
        self.approve(proposal, 10)
        self.assertTrue(self.release(60))

    def test_spentness_is_per_approval_not_per_run(self):
        proposal = self.show()
        self.approve(proposal, 10)
        changedemo.plant(LIVE_RUN, root=self.root)
        with self.assertRaises(gate.GateRefused):
            self.release(60)
        changedemo.restore(LIVE_RUN, root=self.root)
        self.approve(self.show(130), 140)

        self.assertTrue(gate.approval_is_spent(LIVE_RUN, "ap-0001", root=self.root))
        self.assertFalse(gate.approval_is_spent(LIVE_RUN, "ap-0002", root=self.root))


class TheOrderOfTheChecks(SpentCase):
    def test_a_spent_approval_is_refused_as_spent_even_once_the_window_closed(self):
        """Spent is the more specific truth and must not be masked."""
        proposal = self.show()
        self.approve(proposal, 10)
        changedemo.plant(LIVE_RUN, root=self.root)
        with self.assertRaises(gate.GateRefused):
            self.release(60)
        changedemo.restore(LIVE_RUN, root=self.root)

        with self.assertRaises(gate.GateRefused) as caught:
            self.release(60 * 60 * 3)  # long after the window closed
        self.assertIn("cannot be used again", str(caught.exception))
        self.assertEqual(len(self.refusals("approval_spent")), 1)
        self.assertEqual(len(self.refusals("window_expired")), 0)

    def test_the_refusal_exits_with_the_contract_code(self):
        proposal = self.show()
        self.approve(proposal, 10)
        changedemo.plant(LIVE_RUN, root=self.root)
        with self.assertRaises(gate.GateRefused):
            self.release(60)
        changedemo.restore(LIVE_RUN, root=self.root)
        with self.assertRaises(gate.GateRefused) as caught:
            self.release(120)
        self.assertEqual(caught.exception.exit_code, gate.EXIT_REFUSED)


class WhatGetsWrittenDown(SpentCase):
    def setUp(self):
        super().setUp()
        proposal = self.show()
        self.approve(proposal, 10)
        changedemo.plant(LIVE_RUN, root=self.root)
        with self.assertRaises(gate.GateRefused):
            self.release(60)
        changedemo.restore(LIVE_RUN, root=self.root)
        with self.assertRaises(gate.GateRefused):
            self.release(120)

    def test_the_refusal_is_logged_with_its_own_reason(self):
        entries = self.refusals("approval_spent")
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["approval_id"], "ap-0001")
        self.assertEqual(entries[0]["step"], "release")

    def test_the_log_says_which_refusal_spent_it(self):
        entry = self.refusals("approval_spent")[0]
        drift = self.refusals("fingerprint_changed")[0]
        self.assertEqual(entry["spent_by"], [drift["at"]])

    def test_the_approval_record_on_disk_is_not_rewritten(self):
        """Spentness lives in the log, not as a flag someone could flip."""
        path = os.path.join(self.root, gate.APPROVALS_DIR, "ap-0001.json")
        with open(path, encoding="utf-8") as handle:
            record = json.load(handle)
        self.assertNotIn("spent", record)
        self.assertNotIn("revoked", record)

    def test_nothing_new_is_created_beside_the_approvals(self):
        names = sorted(os.listdir(os.path.join(self.root, gate.APPROVALS_DIR)))
        self.assertEqual(names, ["ap-0001.json", "gate-log.jsonl"])

    def test_the_rule_is_derived_from_the_log_and_nothing_else(self):
        """Same question, answered from the log alone, agrees."""
        spent = gate._spent_approvals(self.root, LIVE_RUN, "pr-0001")
        self.assertIn("ap-0001", spent)
        self.assertEqual(len(spent["ap-0001"]), 1)


class ReadingTheLog(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="tracecase-log-")
        self.addCleanup(shutil.rmtree, self.root, True)
        os.makedirs(os.path.join(self.root, gate.APPROVALS_DIR))
        self.path = os.path.join(self.root, gate.GATE_LOG)

    def write(self, *lines):
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")

    def test_a_missing_log_reads_as_empty(self):
        self.assertEqual(gate.read_log(self.root), [])

    def test_a_blank_line_is_skipped(self):
        self.write(json.dumps({"event": "show"}), "", json.dumps({"event": "approve"}))
        self.assertEqual(len(gate.read_log(self.root)), 2)

    def test_one_corrupt_line_does_not_make_the_rest_unreadable(self):
        self.write(json.dumps({"event": "show"}), "{not json", json.dumps({"event": "approve"}))
        events = [entry["event"] for entry in gate.read_log(self.root)]
        self.assertEqual(events, ["show", "approve"])

    def test_entries_come_back_in_file_order(self):
        self.write(*[json.dumps({"event": "show", "n": n}) for n in range(5)])
        self.assertEqual([entry["n"] for entry in gate.read_log(self.root)], [0, 1, 2, 3, 4])

    def test_a_refusal_for_another_run_does_not_spend_this_one(self):
        self.write(
            json.dumps(
                {
                    "event": "refused",
                    "step": "release",
                    "reason": "fingerprint_changed",
                    "run_id": "some-other-run",
                    "proposal_id": "pr-0001",
                    "approval_id": "ap-0001",
                    "at": "2026-12-17T00:00:00Z",
                }
            )
        )
        self.assertEqual(gate._spent_approvals(self.root, "this-run", "pr-0001"), {})

    def test_a_refusal_for_another_proposal_does_not_spend_this_one(self):
        self.write(
            json.dumps(
                {
                    "event": "refused",
                    "step": "release",
                    "reason": "fingerprint_changed",
                    "run_id": "r",
                    "proposal_id": "pr-0002",
                    "approval_id": "ap-0001",
                    "at": "2026-12-17T00:00:00Z",
                }
            )
        )
        self.assertEqual(gate._spent_approvals(self.root, "r", "pr-0001"), {})

    def test_a_refusal_at_show_does_not_spend_an_approval(self):
        self.write(
            json.dumps(
                {
                    "event": "refused",
                    "step": "show",
                    "reason": "fingerprint_changed",
                    "run_id": "r",
                    "proposal_id": "pr-0001",
                    "approval_id": "ap-0001",
                    "at": "2026-12-17T00:00:00Z",
                }
            )
        )
        self.assertEqual(gate._spent_approvals(self.root, "r", "pr-0001"), {})


@unittest.skipUnless(os.path.isdir(LIVE_SOURCE), "preserved live run not present")
class TheRealApprovalIsSpent(unittest.TestCase):
    """Read-only assertions about the live tree. Writes nothing.

    Ashwin's own controlled failure on 2026-12-17 refused ap-0001 for a
    changed fingerprint. Under C-015 that approval is now permanently spent,
    and restoring the planted evidence will not bring it back.
    """

    def test_ap_0001_is_spent_in_the_real_tree(self):
        self.assertTrue(gate.approval_is_spent(LIVE_RUN, "ap-0001", root=PROJECT_ROOT))

    def test_the_real_log_holds_exactly_one_drift_refusal_for_it(self):
        spent = gate._spent_approvals(PROJECT_ROOT, LIVE_RUN, "pr-0001")
        self.assertEqual(list(spent), ["ap-0001"])
        self.assertEqual(spent["ap-0001"], ["2026-12-17T17:11:38Z"])

    def test_asking_the_question_writes_nothing(self):
        import hashlib

        path = os.path.join(PROJECT_ROOT, gate.GATE_LOG)
        with open(path, "rb") as handle:
            before = hashlib.sha256(handle.read()).hexdigest()
        gate.approval_is_spent(LIVE_RUN, "ap-0001", root=PROJECT_ROOT)
        gate.read_log(PROJECT_ROOT)
        with open(path, "rb") as handle:
            self.assertEqual(before, hashlib.sha256(handle.read()).hexdigest())


if __name__ == "__main__":
    unittest.main()

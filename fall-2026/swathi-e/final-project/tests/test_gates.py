# Written by Claude Code (Opus 5.5) on 2026-12-16 from packet/GATES.md (commit 465736c7),
# before agent/gate.py is copied or adapted. Expected results are quoted from GATES.md section 6.
"""Gate tests G1-G12 plus the section 8.8 rule tests.

Interface these tests expect from agent/gate.py (to be built by adapting JS5 gate.py):

    gate.APPROVE, gate.REFUSE, gate.DEFER    "APPROVE", "REFUSE", "DEFER"
    gate.OWNER_ROLE                          "owner" (a role, never a personal name; section 4)
    gate.GateRejected                        raised when a decision is rejected or cannot be saved
    gate.fingerprint(proposal)               SHA-256 hex of the canonical proposal (section 2)
    gate.render_review(proposal)             text shown to the owner, including the full fingerprint
    gate.ReceiptStore(run_dir)               receipts in run_dir/receipts/<receipt_id>.json, the receipt
                                             index in run_dir/state/, error logs in run_dir/logs/
        .receipts(proposal_id=None)          saved receipts (dicts), oldest first
        .save(receipt)                       refuses an existing receipt_id (no silent overwrite)
    gate.record_decision(store, proposal, decision, role, entered_fingerprint, reason, decision_source)
                                             returns the saved receipt or raises GateRejected
    gate.review_status(store, proposal)      "pending", "approved" or "refused"
    gate.authorized_for_use(store, proposal) {"authorized": bool, "reasons": [...]}
    gate.check_integrity(store)              {"ok": bool, "problems": [...]}

Receipt fields (section 4 and 8.6): receipt_id, run_id, proposal_id, fingerprint, decision, reason,
approver_role, timestamp, previous_status, resulting_status, decision_source, integrity_sha256.
integrity_sha256 is the SHA-256 of the receipt's other fields as JSON with sorted keys, separators
(",", ":") and ensure_ascii=False, UTF-8 encoded (section 8.2).

All proposals here are SEEDED and synthetic. Every decision uses decision_source "test" (section 8.6).
Standard library only; no network.
"""

import copy
import datetime
import hashlib
import inspect
import json
import os
import pathlib
import stat
import tempfile
import unittest

try:
    from agent import gate
except ImportError as error:  # red until agent/gate.py exists
    gate, IMPORT_ERROR = None, error
else:
    IMPORT_ERROR = None

UTC = datetime.timezone.utc
RECEIPT_FIELDS = {"receipt_id", "run_id", "proposal_id", "fingerprint", "decision", "reason",
                  "approver_role", "timestamp", "previous_status", "resulting_status",
                  "decision_source", "integrity_sha256"}
REASON = "SEEDED test decision"


def seeded_proposal(run_id="SEEDED-RUN-A", proposal_id="SEEDED-P-0001", validation_passed=True):
    """A synthetic review proposal carrying the section 2 fields."""
    return {
        "run_id": run_id,
        "proposal_id": proposal_id,
        "employer": "Northstar Analytics Inc. (SEEDED)",
        "posting_title": "Data Analyst (SEEDED)",
        "classification": "ambiguous",
        "explanation": "Two similarly named synthetic entities; occupation matches one of them.",
        "candidate_entities": ["NORTHSTAR ANALYTICS INC", "NORTHSTAR ANALYTICS GROUP LLC"],
        "filing_counts": {"NORTHSTAR ANALYTICS INC": {"Certified": 2},
                          "NORTHSTAR ANALYTICS GROUP LLC": {"Certified": 1}},
        "case_numbers": ["SYN-0001", "SYN-0002"],
        "filings": [
            {"case_number": "SYN-0001", "status": "Certified", "job_title": "Data Analyst",
             "soc_code": "15-2051", "soc_title": "Data Scientists"},
            {"case_number": "SYN-0002", "status": "Certified", "job_title": "Business Analyst",
             "soc_code": "13-1111", "soc_title": "Management Analysts"},
        ],
        "validation": {"passed": validation_passed,
                       "results": ["cited cases exist", "attribution consistent"]
                       if validation_passed else ["SYN-0002 attributed to two employers"]},
        "uncertainty": "Legal entity not confirmed.",
        "referral_reasons": ["ambiguous employer identity"],
        "dataset_sha256": "0" * 64,
        "intended_action": "Accept the reviewed evidence for local use only.",
    }


def integrity_of(receipt):
    body = {k: v for k, v in receipt.items() if k != "integrity_sha256"}
    data = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


class GateCase(unittest.TestCase):
    def setUp(self):
        if gate is None:
            self.fail(f"agent.gate is not importable: {IMPORT_ERROR}")
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name)
        self.run_dir = self.root / "runs" / "SEEDED-RUN-A"
        self.store = gate.ReceiptStore(self.run_dir)
        self.proposal = seeded_proposal()

    def tearDown(self):
        for path in self.root.rglob("*"):  # undo any chmod so cleanup works
            if path.is_dir():
                path.chmod(stat.S_IRWXU)
        self._tmp.cleanup()

    def decide(self, decision, proposal=None, store=None, role=None, entered=None, source="test"):
        proposal = self.proposal if proposal is None else proposal
        return gate.record_decision(
            self.store if store is None else store, proposal, decision,
            gate.OWNER_ROLE if role is None else role,
            gate.fingerprint(proposal) if entered is None else entered,
            REASON, source)

    def receipt_files(self, run_dir=None):
        return sorted(((run_dir or self.run_dir) / "receipts").glob("*.json"))

    def decisions(self, store=None, proposal=None):
        proposal = self.proposal if proposal is None else proposal
        return [r["decision"] for r in (store or self.store).receipts(proposal["proposal_id"])]

    def assertBlocked(self, store=None, proposal=None):
        result = gate.authorized_for_use(store or self.store, self.proposal if proposal is None else proposal)
        self.assertFalse(result["authorized"], result)


class ContractTests(GateCase):
    def test_G1_approve_unchanged_checked_proposal(self):
        """APPROVE receipt is saved and the specific proposal is authorized for local use."""
        before = datetime.datetime.now(UTC)
        receipt = self.decide(gate.APPROVE)
        after = datetime.datetime.now(UTC)

        self.assertEqual(set(receipt), RECEIPT_FIELDS)
        self.assertEqual(receipt["decision"], gate.APPROVE)
        self.assertEqual(receipt["run_id"], self.proposal["run_id"])
        self.assertEqual(receipt["proposal_id"], self.proposal["proposal_id"])
        self.assertEqual(receipt["fingerprint"], gate.fingerprint(self.proposal))
        self.assertEqual(receipt["reason"], REASON)
        self.assertEqual(receipt["approver_role"], "owner")
        self.assertEqual(receipt["decision_source"], "test")
        self.assertEqual(receipt["previous_status"], "pending")
        self.assertEqual(receipt["resulting_status"], "approved")
        self.assertTrue(before <= datetime.datetime.fromisoformat(receipt["timestamp"]) <= after)
        self.assertEqual(receipt["integrity_sha256"], integrity_of(receipt))
        self.assertEqual(self.store.receipts(self.proposal["proposal_id"]), [receipt])
        self.assertEqual(len(self.receipt_files()), 1)
        self.assertTrue(gate.authorized_for_use(self.store, self.proposal)["authorized"])

    def test_G2_refuse(self):
        """REFUSE receipt is saved and downstream use is blocked."""
        receipt = self.decide(gate.REFUSE)
        self.assertEqual(receipt["decision"], gate.REFUSE)
        self.assertEqual(receipt["resulting_status"], "refused")
        self.assertEqual(self.store.receipts(self.proposal["proposal_id"]), [receipt])
        self.assertBlocked()

    def test_G3_defer(self):
        """DEFER receipt is saved, the proposal remains pending and downstream use is blocked."""
        receipt = self.decide(gate.DEFER)
        self.assertEqual(receipt["decision"], gate.DEFER)
        self.assertEqual(receipt["resulting_status"], "pending")
        self.assertEqual(self.store.receipts(self.proposal["proposal_id"]), [receipt])
        self.assertEqual(gate.review_status(self.store, self.proposal), "pending")
        self.assertBlocked()

    def test_G4_proposal_changed_after_shown(self):
        """Fingerprint mismatch is detected, approval is rejected and a new review is required."""
        shown = gate.fingerprint(self.proposal)
        changed = copy.deepcopy(self.proposal)
        changed["classification"] = "match"
        with self.assertRaises(gate.GateRejected):
            self.decide(gate.APPROVE, proposal=changed, entered=shown)
        self.assertEqual(self.decisions(proposal=changed), [])
        self.assertEqual(gate.review_status(self.store, changed), "pending")
        self.assertBlocked(proposal=changed)
        # a new review of the changed proposal, with its own fingerprint, is a separate decision
        self.decide(gate.APPROVE, proposal=changed)
        self.assertTrue(gate.authorized_for_use(self.store, changed)["authorized"])

    def test_G5_system_cannot_decide_without_owner(self):
        """Decision is rejected and no valid authorization is created."""
        for role in ("agent", "claude", "system", None, "Owner", ""):
            for decision in (gate.APPROVE, gate.REFUSE, gate.DEFER):
                with self.subTest(role=role, decision=decision):
                    with self.assertRaises(gate.GateRejected):
                        gate.record_decision(self.store, self.proposal, decision, role,
                                             gate.fingerprint(self.proposal), REASON, "test")
        self.assertEqual(self.decisions(), [])
        self.assertBlocked()

    def test_G6a_missing_receipt(self):
        """Integrity check fails and downstream use is blocked (receipt file missing)."""
        self.decide(gate.APPROVE)
        (receipt_file,) = self.receipt_files()
        receipt_file.unlink()
        self.assertFalse(gate.check_integrity(self.store)["ok"])
        self.assertBlocked()

    def test_G6b_edited_receipt(self):
        """Integrity check fails and downstream use is blocked (receipt file edited)."""
        self.decide(gate.REFUSE)
        (receipt_file,) = self.receipt_files()
        receipt = json.loads(receipt_file.read_text(encoding="utf-8"))
        receipt["decision"], receipt["resulting_status"] = gate.APPROVE, "approved"
        receipt_file.write_text(json.dumps(receipt), encoding="utf-8")
        self.assertFalse(gate.check_integrity(self.store)["ok"])
        self.assertBlocked()

    def test_G7a_receipt_from_another_run(self):
        """Authorization is rejected (approval receipt reused from another run)."""
        self.decide(gate.APPROVE)
        other_dir = self.root / "runs" / "SEEDED-RUN-B"
        other_store = gate.ReceiptStore(other_dir)
        other_proposal = seeded_proposal(run_id="SEEDED-RUN-B")
        (receipt_file,) = self.receipt_files()
        (other_dir / "receipts" / receipt_file.name).write_bytes(receipt_file.read_bytes())
        self.assertBlocked(store=other_store, proposal=other_proposal)

    def test_G7b_receipt_from_another_proposal(self):
        """Authorization is rejected (approval receipt reused for another proposal)."""
        self.decide(gate.APPROVE)
        other = seeded_proposal(proposal_id="SEEDED-P-0002")
        other["employer"] = "Northstar Analytics Group LLC (SEEDED)"
        self.assertBlocked(proposal=other)

    def test_G8_receipt_cannot_be_saved(self):
        """The action is blocked and the error is recorded."""
        (self.run_dir / "receipts").chmod(stat.S_IRUSR | stat.S_IXUSR)
        with self.assertRaises(gate.GateRejected):
            self.decide(gate.APPROVE)
        self.assertBlocked()
        entries = [line for p in (self.run_dir / "logs").glob("*") if p.is_file()
                   for line in p.read_text(encoding="utf-8").splitlines()]
        self.assertTrue(any(self.proposal["proposal_id"] in line and "receipt write failed" in line
                            for line in entries), entries)

    def test_G8_blocked_even_if_error_logging_fails(self):
        """Section 8.3: even if error logging also fails, the proposed action remains blocked."""
        for name in ("receipts", "logs"):
            (self.run_dir / name).chmod(stat.S_IRUSR | stat.S_IXUSR)
        with self.assertRaises(gate.GateRejected):
            self.decide(gate.APPROVE)
        self.assertBlocked()

    def test_G9_failed_validation_cannot_be_approved(self):
        """Authorization is rejected."""
        failed = seeded_proposal(validation_passed=False)
        with self.assertRaises(gate.GateRejected):
            self.decide(gate.APPROVE, proposal=failed)
        self.assertNotIn(gate.APPROVE, self.decisions(proposal=failed))
        self.assertBlocked(proposal=failed)

    def test_G10_deferred_proposal_after_restart(self):
        """Pending state and previous receipt are preserved; a new explicit decision is required."""
        deferral = self.decide(gate.DEFER)
        reopened = gate.ReceiptStore(self.run_dir)  # section 8.4: a fresh store on the same directory
        self.assertEqual(reopened.receipts(self.proposal["proposal_id"]), [deferral])
        self.assertEqual(gate.review_status(reopened, self.proposal), "pending")
        self.assertBlocked(store=reopened)
        approval = self.decide(gate.APPROVE, store=reopened)
        self.assertEqual(approval["previous_status"], "pending")
        self.assertEqual(reopened.receipts(self.proposal["proposal_id"]), [deferral, approval])

    def test_G11_sealed_prediction_unchanged(self):
        """The original prediction remains unchanged (section 8.5: byte-identical file)."""
        sealed = self.run_dir / "evidence" / "pre-gate-SEEDED-P-0001.json"
        sealed.parent.mkdir(parents=True, exist_ok=True)
        sealed.write_text(json.dumps({"proposal_id": "SEEDED-P-0001", "classification": "ambiguous"}),
                          encoding="utf-8")
        before = sealed.read_bytes()
        for decision in (gate.DEFER, gate.APPROVE):
            self.decide(decision)
        self.assertEqual(sealed.read_bytes(), before)

    def test_G12_wrong_fingerprint_entered(self):
        """Decision is rejected and no valid authorization receipt is created."""
        right = gate.fingerprint(self.proposal)
        wrong_values = ("0" * 64, right[:-1] + ("0" if right[-1] != "0" else "1"), right[:16], "")
        for wrong in wrong_values:
            for decision in (gate.APPROVE, gate.REFUSE, gate.DEFER):
                with self.subTest(wrong=wrong, decision=decision):
                    with self.assertRaises(gate.GateRejected):
                        self.decide(decision, entered=wrong)
        self.assertEqual(self.decisions(), [])
        self.assertBlocked()


class RuleTests(GateCase):
    """Section 8.8 rule tests and the section 8.6 decision_source field."""

    def test_rule_actual_system_timestamp(self):
        self.assertNotIn("clock", inspect.signature(gate.record_decision).parameters)
        before = datetime.datetime.now(UTC)
        receipt = self.decide(gate.DEFER)
        after = datetime.datetime.now(UTC)
        stamp = datetime.datetime.fromisoformat(receipt["timestamp"])
        self.assertIsNotNone(stamp.tzinfo)
        self.assertTrue(before <= stamp <= after)

    def test_rule_no_silent_overwrite_or_delete(self):
        first = self.decide(gate.DEFER)
        with self.assertRaises(gate.GateRejected):
            self.store.save(dict(first, reason="overwritten"))
        second = self.decide(gate.REFUSE)
        self.assertEqual(self.store.receipts(self.proposal["proposal_id"]), [first, second])
        self.assertEqual(len(self.receipt_files()), 2)
        self.assertFalse(any(name.startswith(("delete", "remove")) for name in dir(self.store)))

    def test_rule_review_shows_full_fingerprint(self):
        self.assertIn(gate.fingerprint(self.proposal), gate.render_review(self.proposal))

    def test_rule_decision_source_is_human_or_test(self):
        for source in ("", "auto", "Human", None):
            with self.subTest(source=source):
                with self.assertRaises(gate.GateRejected):
                    self.decide(gate.DEFER, source=source)
        self.assertEqual(self.decisions(), [])


if __name__ == "__main__":
    unittest.main()

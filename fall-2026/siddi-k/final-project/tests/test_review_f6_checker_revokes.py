"""Review finding 6, judged genuine by Siddi (D21); fix decided in D22: "The checker should independently enforce signed
revocations and unsigned holds while remaining separate from the agent's implementation."

Before this, check/fingerprint_check.py looked only at approve records: after a signed revoke (which the gate treats as
permanent) or an unsigned hold, the gate refused while the checker said CHECK PASSED. Fixtures use js5.gate and
contract_helpers for convenience; the checker under test still imports nothing from js4/ or js5/ (a D5 test).
Written before the fix.  Run: python -m unittest discover -s tests -v"""
import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "check"))
import contract_helpers as h  # noqa: E402
import fingerprint_check as fc  # noqa: E402
from js5 import gate, signing  # noqa: E402


@unittest.skipUnless(h.KEYGEN, "ssh-keygen not found")
class TheCheckerHonoursRevokesAndHolds(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.d = Path(self._tmp.name)
        self.key = h.make_key(self.d)
        self.allowed = h.allowed_signers(self.d, self.key, namespace=signing.NAMESPACE)
        self.cfg = h.cfg(self.allowed)
        self.p = gate.build_proposal("R", "2026-12-18", h.BOARDS, [h.cand("stripe:1")], self.cfg, now=h.T0)
        self.snapshots = {fc.recompute(self.p): self.p}
        self.now = h.T0 + timedelta(hours=3)

    def tearDown(self):
        self._tmp.cleanup()

    def record(self, decision, hours, signed=True):
        rec = signing.unsigned_record(decision, self.p, h.PRINCIPAL, note="", now=h.T0 + timedelta(hours=hours))
        if signed:
            rec["signature"] = h.ssh_sign(self.d, self.key, signing.payload(rec), signing.NAMESPACE)
        return rec

    def both(self, records):
        gate_ok = gate.approval_counts(records, self.p, self.cfg, now=self.now)[0]
        check_ok, lines = fc.verify(self.p, records, self.snapshots.get, fc.signature_checker(self.allowed))
        return gate_ok, check_ok, "\n".join(lines)

    def test_a_plain_approval_passes_both(self):
        self.assertEqual(self.both([self.record("approve", 1)])[:2], (True, True))

    def test_a_signed_revoke_fails_the_checker_as_it_fails_the_gate(self):
        gate_ok, check_ok, lines = self.both([self.record("approve", 1), self.record("revoke", 2)])
        self.assertFalse(gate_ok)
        self.assertFalse(check_ok, "the checker passed a proposal ended by a signed revoke:\n" + lines)
        self.assertIn("revoke", lines)

    def test_a_signed_revoke_is_permanent_even_after_a_newer_approval(self):
        _, check_ok, lines = self.both([self.record("approve", 1), self.record("revoke", 2), self.record("approve", 2.5)])
        self.assertFalse(check_ok, lines)

    def test_an_unsigned_hold_fails_the_checker_as_it_fails_the_gate(self):
        gate_ok, check_ok, lines = self.both([self.record("approve", 1), self.record("revoke", 2, signed=False)])
        self.assertFalse(gate_ok)
        self.assertFalse(check_ok, "the checker passed a proposal under an unsigned hold:\n" + lines)
        self.assertIn("hold", lines)

    def test_a_signed_approval_made_after_the_hold_releases_it_in_both(self):
        records = [self.record("approve", 1), self.record("revoke", 2, signed=False), self.record("approve", 2.5)]
        self.assertEqual(self.both(records)[:2], (True, True))


if __name__ == "__main__":
    unittest.main()

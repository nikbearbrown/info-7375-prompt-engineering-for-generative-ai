"""Contract tests for D4, written from Siddi's words BEFORE any implementation (DECISIONS.md, 2026-12-17 18:32 ET):

    "I want to use a digital signature with a passphrase-protected private key that only I control. My approval
    should be tied to the exact proposal, run ID, decision, and timestamp. Any changes or expiration should
    invalidate it."

Interfaces these tests assume (to be built): js5/signing.py with NAMESPACE, unsigned_record(), payload(), sign(),
key_is_encrypted(), SigningRefused; gate.approval_counts(records, proposal, cfg, now=...) where cfg names the
approver principals and the allowed_signers file. Signatures are real OpenSSH (ssh-keygen -Y) signatures.
"""
import inspect
import json
import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import contract_helpers as h  # noqa: E402
from js5 import gate, signing  # noqa: E402


class TestToolchain(unittest.TestCase):
    def test_ssh_keygen_is_available(self):
        self.assertIsNotNone(h.KEYGEN, "OpenSSH ssh-keygen is required for signed approvals (README: toolchain)")


@unittest.skipUnless(h.KEYGEN, "ssh-keygen not found; TestToolchain fails instead of hiding this")
class TestD4SignedApprovals(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.d = Path(self._tmp.name)
        self.key = h.make_key(self.d)
        self.allowed = h.allowed_signers(self.d, self.key, namespace=signing.NAMESPACE)
        self.cfg = h.cfg(self.allowed)
        self.prop = gate.build_proposal("R1", "2026-12-18", h.BOARDS,
                                        [h.cand("stripe:101"), h.cand("notion:202", title="Analytics Engineer")],
                                        self.cfg, now=h.T0)

    def tearDown(self):
        self._tmp.cleanup()

    def signed(self, decision="approve", prop=None, at=None, approver=h.PRINCIPAL, key=None, note=""):
        rec = signing.unsigned_record(decision, prop or self.prop, approver, note=note, now=at or h.T0)
        rec["signature"] = h.ssh_sign(self.d, key or self.key, signing.payload(rec), signing.NAMESPACE)
        return rec

    def counts(self, records, prop=None, now=None):
        return gate.approval_counts(records, prop or self.prop, self.cfg, now=now or h.T0 + timedelta(hours=1))

    # "a digital signature ... that only I control"
    def test_valid_signed_approval_counts(self):
        ok, why = self.counts([self.signed()])
        self.assertTrue(ok, why)

    def test_unsigned_approval_never_counts(self):
        rec = signing.unsigned_record("approve", self.prop, h.PRINCIPAL, note="", now=h.T0)
        ok, why = self.counts([rec])
        self.assertFalse(ok)
        self.assertIn("signature", " ".join(why).lower())

    def test_typed_name_alone_never_counts(self):
        """JS5 finding 3: `decide --by "Siddi Kommuri"` passed for anyone who typed the name."""
        old_style = gate.record("approve", self.prop, h.PRINCIPAL, now=h.T0)
        self.assertFalse(self.counts([old_style])[0])

    def test_signature_from_a_key_not_in_allowed_signers_never_counts(self):
        other = h.make_key(self.d, name="someone_elses_key")
        self.assertFalse(self.counts([self.signed(key=other)])[0])

    def test_approver_name_must_match_the_signing_principal(self):
        self.assertFalse(self.counts([self.signed(approver="someone-else")])[0])

    # "tied to the exact proposal, run ID, decision, and timestamp"
    def test_changing_the_decision_breaks_it(self):
        rec = self.signed(decision="refuse")
        rec["decision"] = "approve"
        self.assertFalse(self.counts([rec])[0])

    def test_changing_the_run_id_breaks_it(self):
        rec = self.signed()
        rec["run_id"] = "R2"
        other = {**self.prop, "run_id": "R2"}
        self.assertFalse(self.counts([rec], prop=other)[0])

    def test_changing_the_timestamp_breaks_it(self):
        rec = self.signed()
        rec["signed_at"] = gate._iso(h.T0 + timedelta(hours=20))
        self.assertFalse(self.counts([rec])[0])

    def test_changing_the_note_breaks_it(self):
        rec = self.signed(note="approved after checking both postings")
        rec["note"] = "approved without checking"
        self.assertFalse(self.counts([rec])[0])

    def test_approval_names_its_exact_proposal_not_a_rebuilt_copy(self):
        rebuilt = gate.rebuild(self.prop, self.cfg, now=h.T0 + timedelta(minutes=30))
        self.assertFalse(self.counts([self.signed()], prop=rebuilt)[0])

    def test_a_signed_refusal_never_releases(self):
        self.assertFalse(self.counts([self.signed(decision="refuse")])[0])

    # "Any changes or expiration should invalidate it"
    def test_any_change_to_the_shortlisted_evidence_invalidates_it(self):
        rec = self.signed()
        for field, value in (("title", "Senior Data Engineer"), ("location", "Dublin"), ("liveness", "unknown"),
                             ("rules_verdict", "skip"), ("claude_verdict", "not_relevant"),
                             ("liveness_checked_at", "2026-12-18T16:00:00+00:00")):
            edited = json.loads(json.dumps(self.prop))
            next(x for x in edited["items"] if x["key"] == "stripe:101")[field] = value
            self.assertFalse(self.counts([rec], prop=edited)[0], field)

    def test_a_change_in_the_posting_text_invalidates_it(self):
        """The requirements can change while title and verdicts stay the same: the text's hash is in the fingerprint."""
        self.assertIn("content_sha256", gate.FINGERPRINT_FIELDS)
        rec = self.signed()
        edited = json.loads(json.dumps(self.prop))
        next(x for x in edited["items"] if x["key"] == "stripe:101")["content_sha256"] = "b" * 64
        self.assertFalse(self.counts([rec], prop=edited)[0])

    def test_expires_24_hours_after_signing(self):
        rec = self.signed()
        self.assertTrue(self.counts([rec], now=h.T0 + timedelta(hours=23, minutes=59))[0])
        self.assertFalse(self.counts([rec], now=h.T0 + timedelta(hours=24, seconds=1))[0])

    def test_a_timestamp_in_the_future_never_counts(self):
        rec = self.signed(at=h.T0 + timedelta(hours=2))
        self.assertFalse(self.counts([rec], now=h.T0)[0])

    # D7 item 1: "An unsigned revocation should block release as a precaution, but I want a signed confirmation
    # before treating it as a permanent revocation."
    def test_an_unsigned_revoke_holds_release_as_a_precaution(self):
        revoke = signing.unsigned_record("revoke", self.prop, h.PRINCIPAL, note="", now=h.T0 + timedelta(minutes=5))
        ok, why = self.counts([self.signed(), revoke])
        self.assertFalse(ok)
        text = " ".join(why).lower()
        self.assertIn("hold", text)
        self.assertIn("unsigned", text)
        self.assertIn("signed confirmation", text)
        self.assertNotIn("permanent", text)

    def test_a_signed_revoke_is_a_permanent_revocation(self):
        recs = [self.signed(), self.signed(decision="revoke", at=h.T0 + timedelta(minutes=5))]
        ok, why = self.counts(recs)
        self.assertFalse(ok)
        self.assertIn("permanent", " ".join(why).lower())

    def test_even_a_newer_signed_approval_does_not_undo_a_signed_revoke(self):
        """Permanent for this proposal: a new proposal (new run, new fingerprint) needs its own approval."""
        recs = [self.signed(), self.signed(decision="revoke", at=h.T0 + timedelta(minutes=5)),
                self.signed(at=h.T0 + timedelta(minutes=10))]
        self.assertFalse(self.counts(recs)[0])

    def test_a_signed_approval_made_after_a_hold_releases_it(self):
        """Reading 8: the hold is a precaution, so Siddi's own signature after it decides; nothing unsigned does."""
        hold = signing.unsigned_record("revoke", self.prop, h.PRINCIPAL, note="", now=h.T0 + timedelta(minutes=5))
        ok, why = self.counts([self.signed(), hold, self.signed(at=h.T0 + timedelta(minutes=10))])
        self.assertTrue(ok, why)

    def test_an_approval_signed_before_the_hold_does_not_release_it(self):
        hold = signing.unsigned_record("revoke", self.prop, h.PRINCIPAL, note="", now=h.T0 + timedelta(minutes=5))
        self.assertFalse(self.counts([self.signed(at=h.T0 + timedelta(minutes=1)), hold])[0])

    def test_an_unsigned_approval_after_a_hold_does_not_release_it(self):
        hold = signing.unsigned_record("revoke", self.prop, h.PRINCIPAL, note="", now=h.T0 + timedelta(minutes=5))
        later = signing.unsigned_record("approve", self.prop, h.PRINCIPAL, note="", now=h.T0 + timedelta(minutes=10))
        self.assertFalse(self.counts([self.signed(), hold, later])[0])

    # "a passphrase-protected private key"
    def test_signing_refuses_a_key_without_a_passphrase(self):
        plain = h.make_key(self.d, name="no_passphrase_key", passphrase="")
        self.assertFalse(signing.key_is_encrypted(plain))
        self.assertTrue(signing.key_is_encrypted(self.key))
        with self.assertRaises(signing.SigningRefused):
            signing.sign(b"anything", plain)

    def test_the_passphrase_never_passes_through_the_agent(self):
        """sign() lets ssh-keygen ask for the passphrase in Siddi's own terminal; it accepts no passphrase argument."""
        params = {p.lower() for p in inspect.signature(signing.sign).parameters}
        self.assertFalse(any("pass" in p for p in params), params)


if __name__ == "__main__":
    unittest.main()

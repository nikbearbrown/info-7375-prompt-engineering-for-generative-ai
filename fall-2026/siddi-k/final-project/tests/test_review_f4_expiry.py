"""Review finding 4, judged genuine by Siddi (D21); fix decided in D22: "Enforce expiration during signing, gate
verification and release. An expired proposal should require a fresh review."

Before this, a proposal's `expires_at` was shown but never read: only the approval's own age was checked, so evidence
built days earlier could be approved and released. The proposal's window is computed from its creation time (which
the signature binds) plus 24 hours; the stored `expires_at` can only shorten it. Written before the fix.
Run: python -m unittest discover -s tests -v"""
import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import timedelta
from pathlib import Path
from unittest import mock


class _Out(io.StringIO):
    """Captured stdout: js5's main() calls reconfigure() on stdout, which StringIO lacks."""

    def reconfigure(self, **kw):
        pass

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
import contract_helpers as h  # noqa: E402
from js4 import policy  # noqa: E402
from js5 import __main__ as cli  # noqa: E402
from js5 import gate, signing  # noqa: E402


@unittest.skipUnless(h.KEYGEN, "ssh-keygen not found")
class TheGateEnforcesTheProposalWindow(unittest.TestCase):
    """Gate verification, which `release` also uses."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.d = Path(self._tmp.name)
        self.key = h.make_key(self.d)
        self.cfg = h.cfg(h.allowed_signers(self.d, self.key, namespace=signing.NAMESPACE))
        self.p = gate.build_proposal("R", "2026-12-18", h.BOARDS, [h.cand("stripe:1")], self.cfg, now=h.T0)

    def tearDown(self):
        self._tmp.cleanup()

    def signed(self, at):
        rec = signing.unsigned_record("approve", self.p, h.PRINCIPAL, note="", now=at)
        rec["signature"] = h.ssh_sign(self.d, self.key, signing.payload(rec), signing.NAMESPACE)
        return rec

    def test_an_approval_inside_the_window_counts(self):
        self.assertTrue(gate.approval_counts([self.signed(h.T0 + timedelta(hours=1))], self.p, self.cfg,
                                             now=h.T0 + timedelta(hours=2))[0])

    def test_a_recent_approval_of_an_expired_proposal_does_not_count(self):
        """Signed 20 h after the proposal was built, checked at 25 h: the approval is 5 h old, the proposal expired."""
        counts, why = gate.approval_counts([self.signed(h.T0 + timedelta(hours=20))], self.p, self.cfg,
                                           now=h.T0 + timedelta(hours=25))
        self.assertFalse(counts, why)
        self.assertIn("expired", " ".join(why))

    def test_an_approval_signed_after_the_proposal_expired_does_not_count(self):
        counts, why = gate.approval_counts([self.signed(h.T0 + timedelta(days=3))], self.p, self.cfg,
                                           now=h.T0 + timedelta(days=3, hours=1))
        self.assertFalse(counts, why)

    def test_an_edited_expires_at_cannot_extend_the_window(self):
        self.p["expires_at"] = (h.T0 + timedelta(days=30)).isoformat()
        counts, why = gate.approval_counts([self.signed(h.T0 + timedelta(hours=20))], self.p, self.cfg,
                                           now=h.T0 + timedelta(hours=25))
        self.assertFalse(counts, why)


class SigningRefusesAnExpiredProposal(unittest.TestCase):
    """The real `sign` command: an expired proposal is refused before the key is ever used."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "config").mkdir()
        for f in ("gate.json", "sources.json", "allowed_signers"):
            shutil.copy(PROJECT / "config" / f, self.root / "config" / f)
        old = gate.build_proposal("R", "2026-12-18", h.BOARDS, [h.cand("stripe:1")], {"attention_budget": 10},
                                  now=gate._now() - timedelta(hours=30))
        (self.root / "runs" / "R" / "js5").mkdir(parents=True)
        (self.root / "runs" / "R" / "js5" / "proposal.json").write_text(json.dumps(old), encoding="utf-8")
        for name, value in (("ROOT", self.root), ("REFUSALS", self.root / "evidence" / "refusals.jsonl")):
            p = mock.patch.object(policy, name, value)
            p.start()
            self.addCleanup(p.stop)

    def tearDown(self):
        self._tmp.cleanup()

    def test_sign_refuses_and_never_reaches_the_key(self):
        def must_not_sign(*a, **k):
            raise AssertionError("sign() was called for an expired proposal")
        out = _Out()
        with mock.patch.object(signing, "key_is_encrypted", lambda k: True), \
                mock.patch.object(signing, "sign", must_not_sign), redirect_stdout(out):
            code = cli.main(["sign", "R", "approve", "--key", str(self.root / "unused-key")])
        self.assertEqual(code, 1)
        self.assertIn("expired", out.getvalue())
        self.assertFalse((self.root / "evidence" / "approvals" / "approvals.jsonl").exists())


if __name__ == "__main__":
    unittest.main()

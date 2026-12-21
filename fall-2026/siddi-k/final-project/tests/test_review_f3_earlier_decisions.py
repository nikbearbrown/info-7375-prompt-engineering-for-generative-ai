"""Review finding 3, judged genuine by Siddi (D21); fix decided in D22: "Show my previous signed refusal, its timestamp,
my reasoning and what has changed whenever the posting returns. I don't want a permanent rejection because
circumstances can change." D23: "Preserve my previous decisions and display what has changed when a posting returns."

Before this, no code read earlier decisions: run B shortlisted stripe:8379544 38 minutes after Siddi's signed refusal
of run A's proposal, and `show` said nothing about it. All postings, keys and notes here are synthetic; signatures use
a throwaway key. Written before the fix.  Run: python -m unittest discover -s tests -v"""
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

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
import contract_helpers as h  # noqa: E402
from js4 import policy  # noqa: E402
from js5 import __main__ as cli  # noqa: E402
from js5 import gate, signing  # noqa: E402

NOTE = "SYNTHETIC: the location does not fit Jordan"


class _Out(io.StringIO):
    """Captured stdout: js5's main() calls reconfigure() on stdout, which StringIO lacks."""

    def reconfigure(self, **kw):
        pass


@unittest.skipUnless(h.KEYGEN, "ssh-keygen not found")
class AnEarlierSignedDecisionIsShownWhenThePostingReturns(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.keydir = self.root / "keys"
        self.keydir.mkdir()
        self.key = h.make_key(self.keydir)
        (self.root / "config").mkdir()
        for f in ("gate.json", "sources.json"):
            shutil.copy(PROJECT / "config" / f, self.root / "config" / f)
        shutil.copy(h.allowed_signers(self.keydir, self.key, namespace=signing.NAMESPACE),
                    self.root / "config" / "allowed_signers")
        for name, value in (("ROOT", self.root), ("REFUSALS", self.root / "evidence" / "refusals.jsonl")):
            p = mock.patch.object(policy, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.cfg = cli._gate_cfg(cli._cfg())
        self.t0 = gate._now() - timedelta(hours=3)
        self.a = self.proposal("RA", self.t0, h.cand("stripe:1"))
        rec = signing.unsigned_record("refuse", self.a, h.PRINCIPAL, NOTE, now=self.t0 + timedelta(minutes=30))
        rec["signature"] = h.ssh_sign(self.keydir, self.key, signing.payload(rec), signing.NAMESPACE)
        self.refusal = rec
        cli._record(dict(rec), self.a, "runs/RA/js5/proposal.json")

    def proposal(self, run, when, *cands):
        p = gate.build_proposal(run, when.date().isoformat(), h.BOARDS, list(cands), {"attention_budget": 10},
                                now=when)
        d = self.root / "runs" / run / "js5"
        d.mkdir(parents=True, exist_ok=True)
        (d / "proposal.json").write_text(json.dumps(p), encoding="utf-8")
        return p

    def main(self, *argv):
        out = _Out()
        with redirect_stdout(out):
            code = cli.main(list(argv))
        return code, out.getvalue()

    def test_show_names_the_earlier_refusal_its_time_and_the_reason(self):
        self.proposal("RB", self.t0 + timedelta(hours=1), h.cand("stripe:1", content_sha256="b" * 64))
        code, out = self.main("show", "RB")
        self.assertEqual(code, 0)
        self.assertIn("refuse", out)
        self.assertIn(self.refusal["signed_at"], out)
        self.assertIn(NOTE, out)
        self.assertIn("RA", out)

    def test_show_says_what_changed_since_that_decision(self):
        self.proposal("RB", self.t0 + timedelta(hours=1),
                      h.cand("stripe:1", content_sha256="b" * 64, title="Data Engineer II"))
        _, out = self.main("show", "RB")
        self.assertIn("content_sha256", out)
        self.assertIn("Data Engineer -> Data Engineer II", out)

    def test_show_says_when_nothing_changed(self):
        self.proposal("RB", self.t0 + timedelta(hours=1), h.cand("stripe:1"))
        _, out = self.main("show", "RB")
        self.assertIn(NOTE, out)
        self.assertIn("nothing changed since that decision", out)

    def test_it_is_not_a_permanent_rejection(self):
        b = self.proposal("RB", self.t0 + timedelta(hours=1), h.cand("stripe:1", content_sha256="b" * 64))
        self.assertEqual(b["shortlist"], ["stripe:1"])
        rec = signing.unsigned_record("approve", b, h.PRINCIPAL, "", now=self.t0 + timedelta(hours=2))
        rec["signature"] = h.ssh_sign(self.keydir, self.key, signing.payload(rec), signing.NAMESPACE)
        records = [self.refusal, rec]
        self.assertTrue(gate.approval_counts(records, b, self.cfg)[0])

    def test_sign_shows_the_earlier_refusal_before_signing(self):
        self.proposal("RB", self.t0 + timedelta(hours=1), h.cand("stripe:1", content_sha256="b" * 64))
        seen = {}

        def fake_sign(data, key):
            seen["before_signing"] = out.getvalue()
            return h.ssh_sign(self.keydir, self.key, data, signing.NAMESPACE)
        out = _Out()
        with mock.patch.object(signing, "key_is_encrypted", lambda k: True), \
                mock.patch.object(signing, "sign", fake_sign), redirect_stdout(out):
            code = cli.main(["sign", "RB", "approve", "--key", str(self.key)])
        self.assertEqual(code, 0, out.getvalue())
        self.assertIn(NOTE, seen.get("before_signing", ""))

    def test_a_record_whose_signature_does_not_verify_is_not_shown_as_a_decision(self):
        forged = dict(self.refusal, note="SYNTHETIC: forged reason", signed_at=gate._iso(self.t0 + timedelta(minutes=40)))
        policy.append_line(self.root / "evidence" / "approvals" / "approvals.jsonl", json.dumps(forged))
        self.proposal("RB", self.t0 + timedelta(hours=1), h.cand("stripe:1"))
        _, out = self.main("show", "RB")
        self.assertIn(NOTE, out)
        self.assertNotIn("forged reason", out)

    def test_a_field_the_earlier_snapshot_lacks_is_not_recorded_not_a_change(self):
        snap = self.root / "evidence" / "approvals" / f"{self.refusal['fingerprint']}.json"
        old = json.loads(snap.read_text(encoding="utf-8"))
        for item in old["items"]:
            item.pop("url", None)
        snap.write_bytes(json.dumps(old).encode("utf-8"))     # a decided snapshot from before the field existed
        self.proposal("RB", self.t0 + timedelta(hours=1), h.cand("stripe:1"))
        _, out = self.main("show", "RB")
        self.assertIn("url: not recorded", out)
        self.assertIn("nothing changed since that decision", out)


if __name__ == "__main__":
    unittest.main()

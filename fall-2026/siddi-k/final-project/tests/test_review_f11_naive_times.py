"""Review finding 11, judged genuine by Siddi (D21); fix decided in D22: "Reject timestamps without timezone information
gracefully and provide a clear reason." D23: "Handle them gracefully with clear refusal messages."

Before this, `_when` parsed "2026-12-20T05:00:00" (no offset) and comparing it with a timezone-aware time raised
TypeError, so `check` and `release` crashed instead of refusing. An unsigned hold whose time cannot be read still
holds (the safe side), with a reason. All data here is synthetic. Written before the fix.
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

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "check"))
import contract_helpers as h  # noqa: E402
import fingerprint_check as fc  # noqa: E402
from js4 import policy  # noqa: E402
from js5 import __main__ as cli  # noqa: E402
from js5 import gate, signing  # noqa: E402

NAIVE = "2026-12-20T05:00:00"


class _Out(io.StringIO):
    def reconfigure(self, **kw):
        pass


@unittest.skipUnless(h.KEYGEN, "ssh-keygen not found")
class ATimeWithoutATimezoneIsRefusedWithAReason(unittest.TestCase):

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
        self.allowed = self.root / "config" / "allowed_signers"
        shutil.copy(h.allowed_signers(self.keydir, self.key, namespace=signing.NAMESPACE), self.allowed)
        for name, value in (("ROOT", self.root), ("REFUSALS", self.root / "evidence" / "refusals.jsonl")):
            p = mock.patch.object(policy, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.cfg = h.cfg(self.allowed)
        self.t0 = gate._now() - timedelta(hours=2)
        self.p = gate.build_proposal("R", "2026-12-20", h.BOARDS, [h.cand("stripe:1")], self.cfg, now=self.t0)
        d = self.root / "runs" / "R" / "js5"
        d.mkdir(parents=True)
        (d / "proposal.json").write_text(json.dumps(self.p), encoding="utf-8")

    def record(self, decision, signed_at, signed=True):
        rec = signing.unsigned_record(decision, self.p, h.PRINCIPAL, "", now=self.t0 + timedelta(minutes=30))
        rec["signed_at"] = signed_at
        if signed:
            rec["signature"] = h.ssh_sign(self.keydir, self.key, signing.payload(rec), signing.NAMESPACE)
        return rec

    def good_approval(self):
        return self.record("approve", gate._iso(self.t0 + timedelta(minutes=30)))

    def test_an_unsigned_hold_without_a_timezone_holds_with_a_reason(self):
        records = [self.good_approval(), self.record("revoke", NAIVE, signed=False)]
        counts, why = gate.approval_counts(records, self.p, self.cfg)
        self.assertFalse(counts)
        self.assertIn("no timezone", " | ".join(why))

    def test_a_signed_approval_without_a_timezone_does_not_count_and_says_why(self):
        counts, why = gate.approval_counts([self.record("approve", NAIVE)], self.p, self.cfg)
        self.assertFalse(counts)
        self.assertIn("no timezone", " | ".join(why))

    def test_a_proposal_created_without_a_timezone_says_so(self):
        reason = gate.expired_reason({**self.p, "created_at": NAIVE}, gate._now())
        self.assertIsNotNone(reason)
        self.assertIn("timezone", reason)

    def test_check_refuses_instead_of_crashing(self):
        for rec in (self.good_approval(), self.record("revoke", NAIVE, signed=False)):
            policy.append_line(self.root / "evidence" / "approvals" / "approvals.jsonl", json.dumps(rec))
        out = _Out()
        with redirect_stdout(out):
            code = cli.main(["check", "R"])
        self.assertEqual(code, 1)
        self.assertIn("no timezone", out.getvalue())

    def test_the_checker_does_not_crash_either(self):
        records = [self.good_approval(), self.record("revoke", NAIVE, signed=False)]
        ok, lines = fc.verify(self.p, records, {}.get, fc.signature_checker(self.allowed))
        self.assertFalse(ok, "\n".join(lines))


if __name__ == "__main__":
    unittest.main()

"""Review finding 7, judged genuine by Siddi (D21); fix decided in D22: "Record blocked releases and refused signing
attempts with timestamps and reasons, without exposing sensitive information." D23: "Ensure blocked actions leave an
appropriate audit record."

Before this, `release` and `sign` refusals were only printed: D5 says "Any unauthorized action should be blocked and
logged", but nothing reached evidence/refusals.jsonl. A seeded proposal's refusal is logged beside the other seeded
evidence (D17). The log names a key by its file name only, never its folder. All data here is synthetic.
Written before the fix.  Run: python -m unittest discover -s tests -v"""
import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
import contract_helpers as h  # noqa: E402
from js4 import policy  # noqa: E402
from js5 import __main__ as cli  # noqa: E402
from js5 import gate, recheck, signing  # noqa: E402


class _Out(io.StringIO):
    """Captured stdout: js5's main() calls reconfigure() on stdout, which StringIO lacks."""

    def reconfigure(self, **kw):
        pass


@unittest.skipUnless(h.KEYGEN, "ssh-keygen not found")
class BlockedActionsAreLogged(unittest.TestCase):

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
        self.log = self.root / "evidence" / "refusals.jsonl"
        self.seeded_log = self.root / "evidence" / "controlled-failure" / "refusals.jsonl"
        for name, value in (("ROOT", self.root), ("REFUSALS", self.log)):
            p = mock.patch.object(policy, name, value)
            p.start()
            self.addCleanup(p.stop)

    def proposal(self, run="R", hours_ago=1, seeded=False):
        p = gate.build_proposal(run, "2026-12-20", h.BOARDS, [h.cand("stripe:1")], {"attention_budget": 10},
                                now=gate._now() - timedelta(hours=hours_ago))
        if seeded:
            p = {"_seeded_change": {"what": "SYNTHETIC test change"}, **p}
        d = self.root / "runs" / run / "js5"
        d.mkdir(parents=True, exist_ok=True)
        (d / "proposal.json").write_text(json.dumps(p), encoding="utf-8")
        return p

    def main(self, *argv):
        out = _Out()
        with redirect_stdout(out):
            code = cli.main(list(argv))
        return code, out.getvalue()

    def lines(self, log=None):
        f = log or self.log
        return [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []

    def assert_one(self, action, words, log=None):
        got = self.lines(log)
        self.assertEqual(len(got), 1, got)
        rec = got[0]
        self.assertEqual(rec["action"], action)
        self.assertIsNotNone(datetime.fromisoformat(rec["at"]).tzinfo, "the time has no timezone")
        for w in words:
            self.assertIn(w, rec["reason"])
        return rec

    def test_a_release_without_a_counting_approval_is_logged(self):
        self.proposal()
        code, _ = self.main("release", "R")
        self.assertEqual(code, 1)
        self.assert_one("release", ["counting approval"])

    def test_a_release_blocked_by_the_recheck_is_logged(self):
        self.proposal()
        rec = {"key": "stripe:1", "verdict": "live", "at": gate._iso(gate._now()), "on_today_list": True,
               "lookup": None, "content_sha256_approved": "a" * 64, "content_sha256_now": "b" * 64}
        with mock.patch.object(gate, "approval_counts", lambda *a, **k: (True, ["approved (test fixture)"])), \
                mock.patch.object(recheck, "recheck", lambda prop, out_dir, **k: ([rec], {})):
            code, _ = self.main("release", "R")
        self.assertEqual(code, 1)
        self.assert_one("release", ["text changed since approval"])

    def test_signing_an_expired_proposal_is_logged(self):
        self.proposal(hours_ago=30)
        code, _ = self.main("sign", "R", "approve", "--key", str(self.key))
        self.assertEqual(code, 1)
        self.assert_one("sign", ["expired"])

    def test_signing_with_a_key_without_a_passphrase_is_logged_by_file_name_only(self):
        self.proposal()
        bare = h.make_key(self.keydir, name="bare_key", passphrase="")
        code, _ = self.main("sign", "R", "approve", "--key", str(bare))
        self.assertEqual(code, 1)
        rec = self.assert_one("sign", ["no passphrase"])
        line = json.dumps(rec)
        self.assertIn("bare_key", line)
        for folder in (str(self.keydir), self.keydir.as_posix(), json.dumps(str(self.keydir))[1:-1]):
            self.assertNotIn(folder, line, "the key's folder is in the refusal log")

    def test_a_signature_that_does_not_verify_is_logged(self):
        self.proposal()
        other = h.make_key(self.keydir, name="other_key")
        with mock.patch.object(signing, "key_is_encrypted", lambda k: True), \
                mock.patch.object(signing, "sign", lambda data, key: h.ssh_sign(self.keydir, other, data,
                                                                                 signing.NAMESPACE)):
            code, _ = self.main("sign", "R", "approve", "--key", str(self.key))
        self.assertEqual(code, 1)
        self.assert_one("sign", ["does not verify"])
        self.assertFalse((self.root / "evidence" / "approvals" / "approvals.jsonl").exists())

    def test_a_seeded_proposal_is_logged_with_the_seeded_evidence(self):
        self.proposal(run="S", seeded=True)
        code, _ = self.main("release", "S")
        self.assertEqual(code, 1)
        self.assert_one("release", ["counting approval"], log=self.seeded_log)
        self.assertEqual(self.lines(), [], "a seeded refusal reached the real refusal log")


if __name__ == "__main__":
    unittest.main()

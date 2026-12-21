"""Review finding 10a, judged genuine by Siddi (D21, the confirmed part of finding 10); fix decided in D22: "If the agent
cannot establish whether a key is passphrase-protected, I want it to refuse signing with a clear explanation."

Before this, js5/signing.py key_is_encrypted() returned `returncode != 0` for `ssh-keygen -y -P "" -f KEY`, so ANY
failure (a garbage file, a .pub file, a permissions error) was read as "has a passphrase". Observed on both ssh-keygen
builds on this machine (Windows OpenSSH and Git's): a protected key answers "incorrect passphrase supplied to decrypt
private key"; an unprotected key exits 0; a garbage file, a .pub file or a missing file fail with other messages.
Only the first now counts as protected. Written before the fix.  Run: python -m unittest discover -s tests -v"""
import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
import contract_helpers as h  # noqa: E402
from js4 import policy  # noqa: E402
from js5 import __main__ as cli  # noqa: E402
from js5 import gate, signing  # noqa: E402


class _Out(io.StringIO):
    def reconfigure(self, **kw):
        pass


@unittest.skipUnless(h.KEYGEN, "ssh-keygen not found")
class OnlyARealPassphraseAnswerCounts(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.d = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_a_protected_key_is_protected(self):
        self.assertTrue(signing.key_is_encrypted(h.make_key(self.d)))

    def test_an_unprotected_key_is_not(self):
        self.assertFalse(signing.key_is_encrypted(h.make_key(self.d, name="plain", passphrase="")))

    def test_a_file_that_is_not_a_key_is_refused(self):
        junk = self.d / "junk"
        junk.write_text("not a key\n", encoding="utf-8")
        with self.assertRaises(signing.SigningRefused):
            signing.key_is_encrypted(junk)

    def test_a_public_key_file_is_refused(self):
        key = h.make_key(self.d)
        with self.assertRaises(signing.SigningRefused):
            signing.key_is_encrypted(Path(f"{key}.pub"))


class SignRefusesWithAClearReason(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "config").mkdir()
        for f in ("gate.json", "sources.json", "allowed_signers"):
            shutil.copy(PROJECT / "config" / f, self.root / "config" / f)
        p = gate.build_proposal("R", "2026-12-18", h.BOARDS, [h.cand("stripe:1")], {"attention_budget": 10})
        (self.root / "runs" / "R" / "js5").mkdir(parents=True)
        (self.root / "runs" / "R" / "js5" / "proposal.json").write_text(json.dumps(p), encoding="utf-8")
        (self.root / "junk-key").write_text("not a key\n", encoding="utf-8")
        for name, value in (("ROOT", self.root), ("REFUSALS", self.root / "evidence" / "refusals.jsonl")):
            m = mock.patch.object(policy, name, value)
            m.start()
            self.addCleanup(m.stop)

    def tearDown(self):
        self._tmp.cleanup()

    @unittest.skipUnless(h.KEYGEN, "ssh-keygen not found")
    def test_sign_with_a_key_it_cannot_judge_refuses_and_never_signs(self):
        def must_not_sign(*a, **k):
            raise AssertionError("sign() was called with a key whose protection could not be established")
        out = _Out()
        with mock.patch.object(signing, "sign", must_not_sign), redirect_stdout(out):
            code = cli.main(["sign", "R", "approve", "--key", str(self.root / "junk-key")])
        self.assertEqual(code, 1)
        self.assertIn("cannot tell", out.getvalue())


if __name__ == "__main__":
    unittest.main()

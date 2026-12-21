"""A follow-up to review findings 7 and 10a, found by Claude on 2026-12-20 while reproducing 10b (evidence 50).

D22 (finding 7): "Record blocked releases and refused signing attempts with timestamps and reasons, without exposing
sensitive information." The key check named a key by its file name only when ssh-keygen echoed the path exactly as
given; ssh-keygen can print it in another spelling (doubled backslashes, a different drive form), and then the whole
folder path, with the account name, reached the message and the refusal log. Written before the fix.
Run: python -m unittest discover -s tests -v"""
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

MARKER = "PRIVATE-FOLDER-MARKER"


class _Out(io.StringIO):
    def reconfigure(self, **kw):
        pass


@unittest.skipUnless(h.KEYGEN, "ssh-keygen not found")
class NoFolderPathInRefusals(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.private = self.root / MARKER
        self.private.mkdir()
        self.junk = self.private / "junk_key"
        self.junk.write_text("not a key\n", encoding="utf-8")

    def spellings(self, path: Path):
        return [str(path), path.as_posix(), str(path).replace("\\", "\\\\"), f"/{path.drive[:1].lower()}"
                + path.as_posix()[2:] if path.drive else path.as_posix()]

    def test_the_key_check_message_names_the_file_only(self):
        with self.assertRaises(signing.SigningRefused) as ctx:
            signing.key_is_encrypted(self.junk)
        self.assertIn("junk_key", str(ctx.exception))
        self.assertNotIn(MARKER, str(ctx.exception))

    def test_the_message_is_clean_when_given_a_path_in_another_spelling(self):
        for spelling in self.spellings(self.junk):
            with self.assertRaises(signing.SigningRefused, msg=spelling) as ctx:
                signing.key_is_encrypted(spelling)
            self.assertNotIn(MARKER, str(ctx.exception), spelling)

    def test_the_refusal_log_has_no_folder_path(self):
        (self.root / "config").mkdir()
        for f in ("gate.json", "sources.json", "allowed_signers"):
            shutil.copy(PROJECT / "config" / f, self.root / "config" / f)
        log = self.root / "evidence" / "refusals.jsonl"
        for name, value in (("ROOT", self.root), ("REFUSALS", log)):
            p = mock.patch.object(policy, name, value)
            p.start()
            self.addCleanup(p.stop)
        prop = gate.build_proposal("R", "2026-12-20", h.BOARDS, [h.cand("stripe:1")], h.cfg(), now=gate._now())
        (self.root / "runs" / "R" / "js5").mkdir(parents=True)
        (self.root / "runs" / "R" / "js5" / "proposal.json").write_text(json.dumps(prop), encoding="utf-8")
        with redirect_stdout(_Out()):
            code = cli.main(["sign", "R", "approve", "--key", str(self.junk)])
        self.assertEqual(code, 1)
        text = log.read_text(encoding="utf-8")
        self.assertIn("junk_key", text)
        self.assertNotIn(MARKER, text)


if __name__ == "__main__":
    unittest.main()

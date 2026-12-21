"""Review finding 5, judged genuine by Siddi (D21); fix decided in D22: "include the JS3 collection in the folder with
provenance; run from a fresh clone; fix claims/links to perform meaningful checks."

Before this, the agent read JS3's saved collection from a sibling folder (`DAY1_DIR`, `READ_ALSO`), so an exported or
freshly cloned project folder stopped with FileNotFoundError at `propose`, `run` and `evalset`. `python -m js5 links`
scanned only `packet/` and passed with "0 links, 0 not OK"; `python -m js5 claims` crashed without `evidence/claims.json`
and would pass with an empty claims list. Written before the fix.
Run: python -m unittest discover -s tests -v"""
import gzip
import hashlib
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
from js4 import memory, policy  # noqa: E402
from js5 import __main__ as cli  # noqa: E402


class _Out(io.StringIO):
    """Captured stdout: js5's main() calls reconfigure() on stdout, which StringIO lacks."""

    def reconfigure(self, **kw):
        pass


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


class TheJS3CollectionIsInsideThisFolder(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        p = mock.patch.object(policy, "REFUSALS", Path(self._tmp.name) / "refusals.jsonl")
        p.start()
        self.addCleanup(p.stop)

    def test_day1_collection_is_read_from_inside_this_folder(self):
        self.assertTrue(memory.DAY1_DIR.resolve().is_relative_to(policy.ROOT.resolve()), memory.DAY1_DIR)
        self.assertTrue((memory.DAY1_DIR / "postings.jsonl.gz").is_file())

    def test_the_copy_is_byte_for_byte_what_js3_recorded(self):
        summary = json.loads((memory.DAY1_DIR / "summary.json").read_text(encoding="utf-8"))
        postings = gzip.decompress((memory.DAY1_DIR / "postings.jsonl.gz").read_bytes())
        self.assertEqual(_sha(postings), summary["postings_sha256"])
        # JS3 recorded each raw file's hash over its decompressed content (js3/collect.py), not over the .gz bytes.
        # Corrected at 06:28 ET (clock): the first version of this test hashed the .gz bytes and so failed for that reason.
        for rel, want in summary["raw_sha256"].items():
            self.assertEqual(_sha(gzip.decompress((memory.DAY1_DIR / rel).read_bytes())), want, rel)

    def test_reads_outside_this_folder_are_refused(self):
        sibling = (policy.ROOT.parent / "js3-filter-tool-score" / "data" / "collections" / memory.DAY1_RUN
                   / "summary.json")
        with self.assertRaises(policy.Refused):
            policy.check_read(sibling)


class TheLinkAndClaimChecksCheckSomething(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        (self.root / "config").mkdir()
        shutil.copy(PROJECT / "config" / "gate.json", self.root / "config" / "gate.json")
        for name, value in (("ROOT", self.root), ("REFUSALS", self.root / "evidence" / "refusals.jsonl")):
            p = mock.patch.object(policy, name, value)
            p.start()
            self.addCleanup(p.stop)

    def _main(self, *argv):
        out = _Out()
        with redirect_stdout(out):
            code = cli.main(list(argv))
        return code, out.getvalue()

    def test_links_with_no_documents_is_a_failure_not_a_pass(self):
        code, out = self._main("links")
        self.assertEqual(code, 1, out)

    def test_links_opens_the_readme_too(self):
        (self.root / "README.md").write_text("See [the plan](packet/plan.md \"expects: Steps\").\n", encoding="utf-8")
        code, out = self._main("links")
        self.assertEqual(code, 1, out)
        self.assertIn("BROKEN", out)
        self.assertIn("README.md", out)

    def test_claims_without_a_claims_file_refuses_with_a_reason(self):
        code, out = self._main("claims")
        self.assertEqual(code, 1, out)
        self.assertIn("claims.json", out)

    def test_claims_with_no_claims_is_a_failure_not_a_pass(self):
        (self.root / "evidence").mkdir()
        (self.root / "evidence" / "claims.json").write_text('{"claims": []}', encoding="utf-8")
        code, out = self._main("claims")
        self.assertEqual(code, 1, out)


class TheReadmeGivesTheCommands(unittest.TestCase):
    """evidence/implementation/ISSUES.md: "The README must give the discovery command"; js5/signing.py: "README: toolchain";
    ISSUES 16 (D15): "the README and STRANGER-RUN must show the allowed values and mark what to replace"."""

    def test_readme_names_the_test_command_the_claude_binary_and_the_toolchain(self):
        readme = PROJECT / "README.md"
        self.assertTrue(readme.is_file(), "README.md is missing")
        text = readme.read_text(encoding="utf-8")
        for needed in ("python -m unittest discover -s tests", "CLAUDE_BIN", "ssh-keygen", "Python 3",
                       "approve|refuse|defer|escalate|revoke"):
            self.assertIn(needed, text)


if __name__ == "__main__":
    unittest.main()

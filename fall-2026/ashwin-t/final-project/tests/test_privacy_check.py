"""The privacy check must be able to fail. A green pass that checks nothing is the
exact failure mode this project was built around (see F3 in packet/audit-note.md).

scripts/privacy_check.py scans what actually gets PUBLISHED -- the tracked tree and
the Canvas zip -- rather than the sanitised copies under presentation/, which are a
different surface from the one that is uploaded.
"""

from __future__ import annotations

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(HERE)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

sys.path.insert(0, os.path.join(PROJECT_ROOT, "scripts"))
import privacy_check  # noqa: E402


class ItCatchesWhatItClaimsTo(unittest.TestCase):
    """Each pattern is fed a string it must catch. Planted, never real."""

    def _scan(self, relpath, text):
        findings = []
        privacy_check.scan_blob(relpath, text.encode("utf-8"), findings)
        return findings

    def test_an_email_address(self):
        found = self._scan("README.md", "write to someone@example.edu for access")
        self.assertTrue(any(k == "SECRET" for k, _, _ in found))

    def test_an_aws_key(self):
        found = self._scan("README.md", "AKIAIOSFODNN7EXAMPLE")
        self.assertTrue(any("AWS" in d for _, _, d in found))

    def test_a_private_key_block(self):
        found = self._scan("x.pem", "-----BEGIN RSA PRIVATE KEY-----\nabc\n")
        self.assertTrue(any("private key" in d for _, _, d in found))

    def test_an_anthropic_key(self):
        found = self._scan("config.json", 'k = "sk-ant-abcdefghijklmnop"')
        self.assertTrue(found)

    def test_a_password_assignment(self):
        found = self._scan("settings.py", 'password = "hunter2hunter2hunter2"')
        self.assertTrue(found)

    def test_a_home_directory_outside_the_accepted_places(self):
        found = self._scan("packet/brief.md", "see /Users/someone/Desktop/thing")
        self.assertTrue(any(k == "HOME PATH" for k, _, _ in found))

    def test_a_home_directory_inside_an_accepted_place_is_not_a_finding(self):
        """C-017.3 keeps absolute paths in the measurement record on purpose."""
        found = self._scan("evidence/runs/x/steps.json", "/Users/someone/project")
        self.assertEqual(found, [])

    def test_a_clean_file_produces_nothing(self):
        self.assertEqual(self._scan("README.md", "nothing to see here"), [])


class ItKnowsWhatDoesNotBelongInASubmission(unittest.TestCase):
    def test_junk_paths_are_recognised(self):
        for path in ("agent/__pycache__/loop.cpython-312.pyc",
                     "web/node_modules/react/index.js",
                     "docs/.DS_Store", ".env", "x/.venv/bin/python"):
            self.assertTrue(privacy_check.JUNK.search(path), path)

    def test_real_project_paths_are_not_mistaken_for_junk(self):
        for path in ("agent/loop.py", "eval/harness.py", "packet/brief.md",
                     "scripts/ms1_coverage.py", "web/src/pages/Evaluation.tsx"):
            self.assertIsNone(privacy_check.JUNK.search(path), path)


class TheAcceptedListIsNotAnEscapeHatch(unittest.TestCase):
    def test_the_packet_is_not_wholesale_exempt(self):
        """Only packet/artifact.md is accepted, and only because it quotes a terminal."""
        accepted = privacy_check.HOME_PATH_ACCEPTED
        self.assertIn("packet/artifact.md", accepted)
        self.assertNotIn("packet/", accepted)

    def test_neither_is_the_whole_tree(self):
        for dangerous in ("", "/", ".", "agent/", "web/", "tests/", "README.md"):
            self.assertNotIn(dangerous, privacy_check.HOME_PATH_ACCEPTED)


if __name__ == "__main__":
    unittest.main()

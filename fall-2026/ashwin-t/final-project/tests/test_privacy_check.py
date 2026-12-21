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


def plant(*parts):
    """Assemble a test string at runtime so this FILE contains no match.

    The first version of these tests wrote the planted secrets as literals, and
    scripts/privacy_check.py duly flagged its own test file: six findings, all
    of them fake. The tempting fix -- add tests/test_privacy_check.py to
    HOME_PATH_ACCEPTED -- is the exact move the checker's own failure message
    forbids ("Do not widen that list to silence a leak"), and it would have
    carved a permanent hole in the scan at the one path most likely to grow
    more look-alike strings later.

    So the fixtures are built from fragments instead. The checker stays strict
    over every tracked file, this file included, and still gets fed the inputs
    it must catch.
    """
    return "".join(parts)


class ItCatchesWhatItClaimsTo(unittest.TestCase):
    """Each pattern is fed a string it must catch. Planted, never real."""

    def _scan(self, relpath, text):
        findings = []
        privacy_check.scan_blob(relpath, text.encode("utf-8"), findings)
        return findings

    def test_an_email_address(self):
        found = self._scan("README.md", plant("write to someone", "@", "example", ".edu"))
        self.assertTrue(any(k == "SECRET" for k, _, _ in found))

    def test_an_aws_key(self):
        found = self._scan("README.md", plant("AKI", "AIOSFODNN7EXAMPLE"))
        self.assertTrue(any("AWS" in d for _, _, d in found))

    def test_a_private_key_block(self):
        found = self._scan("x.pem", plant("-----BEGIN RSA ", "PRIVATE ", "KEY-----\nabc\n"))
        self.assertTrue(any("private key" in d for _, _, d in found))

    def test_an_anthropic_key(self):
        found = self._scan("config.json", plant('k = "sk-', 'ant-', 'abcdefghijklmnop"'))
        self.assertTrue(found)

    def test_a_password_assignment(self):
        found = self._scan("settings.py", plant('pass', 'word = ', '"hunter2hunter2hunter2"'))
        self.assertTrue(found)

    def test_a_home_directory_outside_the_accepted_places(self):
        found = self._scan("packet/brief.md", plant("see /Use", "rs/someone/Desktop/thing"))
        self.assertTrue(any(k == "HOME PATH" for k, _, _ in found))

    def test_a_home_directory_inside_an_accepted_place_is_not_a_finding(self):
        """C-017.3 keeps absolute paths in the measurement record on purpose."""
        found = self._scan("evidence/runs/x/steps.json", plant("/Use", "rs/someone/project"))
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

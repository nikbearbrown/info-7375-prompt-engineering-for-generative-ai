"""Seal check on Windows (found in the stranger run, 2026-12-20).

On Windows, os.path.relpath returns backslash paths ("fixtures\\heldout\\..."), while the seal file
lists forward-slash paths, so every sealed file was reported as changed even though nothing had
changed. Keys must be compared in one form: forward slashes. Claude's test, from that finding.
"""
import unittest

from checker import seal


class SealPathKeys(unittest.TestCase):
    def test_windows_path_becomes_seal_key(self):
        self.assertEqual(seal.to_key("fixtures\\heldout\\h06-settings-reader\\README.md"),
                         "fixtures/heldout/h06-settings-reader/README.md")

    def test_posix_path_is_unchanged(self):
        self.assertEqual(seal.to_key("eval/answer-key.json"), "eval/answer-key.json")

    def test_listed_files_use_forward_slashes(self):
        self.assertTrue(all("\\" not in k for k in seal.files()))

    def test_seal_is_unchanged_on_this_machine(self):
        self.assertEqual(seal.main(["check"]), 0)


if __name__ == "__main__":
    unittest.main()

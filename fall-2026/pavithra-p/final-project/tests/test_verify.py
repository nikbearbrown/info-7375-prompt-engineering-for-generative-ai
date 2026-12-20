"""The independent post-apply check (PLAN.md A3). Written 2026-12-17 before the implementation."""
import os
import shutil
import unittest
from pathlib import Path

from tests.helpers import TempCase


class Verify(TempCase):
    def copy(self):
        dst = self.tmp / "copy"
        shutil.copytree(self.ws, dst, symlinks=True)
        return dst

    def test_equal_trees(self):
        from dryrun.verify import compare_trees
        self.assertEqual(compare_trees(self.ws, self.copy()), [])

    def test_detects_hidden_file_deletion(self):
        from dryrun.verify import compare_trees
        c = self.copy()
        (c / "logs" / ".debug.log").unlink()
        self.assertTrue(compare_trees(self.ws, c))

    def test_detects_content_mode_and_symlink_target(self):
        from dryrun.verify import compare_trees
        for change in ("content", "mode", "link"):
            with self.subTest(change=change):
                c = self.copy()
                if change == "content":
                    (c / "src" / "main.py").write_text("x")
                elif change == "mode":
                    os.chmod(c / "src" / "main.py", 0o600)
                else:
                    (c / "outside-link").unlink()
                    (c / "outside-link").symlink_to("/tmp")
                self.assertTrue(compare_trees(self.ws, c))
                shutil.rmtree(c)

    def test_shares_no_code_with_snapshot_or_compare(self):
        import dryrun.verify as v
        src = Path(v.__file__).read_text()
        self.assertNotIn("snapshot", src)
        self.assertNotIn("compare import", src)

    def test_still_catches_a_change_when_snapshot_has_a_planted_bug(self):
        """Plant a bug in snapshot (hidden files skipped): compare misses a hidden deletion, verify does not."""
        import dryrun.snapshot as s
        from dryrun.compare import diff
        from dryrun.verify import compare_trees
        original = s.snapshot
        s.snapshot = lambda root: {k: v for k, v in original(root).items() if not os.path.basename(k).startswith(".")}
        try:
            c = self.copy()
            (c / "logs" / ".debug.log").unlink()
            self.assertEqual(diff(s.snapshot(self.ws), s.snapshot(c))["delete"], [])
            self.assertTrue(compare_trees(self.ws, c))
        finally:
            s.snapshot = original


if __name__ == "__main__":
    unittest.main()

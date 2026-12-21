"""tools/make_v0.py: the README's way to get v0 must change the test harness only, never the firewall."""

import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def v0_commit_available():
    try:
        return subprocess.run(["git", "rev-parse", "--verify", "--quiet", "821e33e9^{commit}"],
                              cwd=ROOT, capture_output=True).returncode == 0
    except FileNotFoundError:
        return False


@unittest.skipUnless(v0_commit_available(), "git could not read commit 821e33e9: it needs git 2.25 or newer "
                     "and a clone with the history (not --depth 1, not the Canvas zip)")
class MakeV0(unittest.TestCase):
    def run_script(self, folder):
        return subprocess.run([sys.executable, os.path.join("tools", "make_v0.py"), folder],
                              cwd=ROOT, capture_output=True, text=True)

    def test_copy_is_v0_with_only_the_harness_rename(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "v0")
            done = self.run_script(folder)
            if done.returncode == 2 and "git archive" in done.stderr and "failed" in done.stderr:
                # A blobless or sparse clone holds the commit but not v0's files, which git fetches
                # on demand over the network. Without the network there is nothing to test here.
                # (Added 2026-12-20: before, this test failed in such a clone instead of skipping.)
                self.skipTest("git could not read v0's files (a sparse clone without the network?): "
                              + done.stderr.strip().splitlines()[-1][:200])
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("evals/approver.py only", done.stdout)
            with open(os.path.join(folder, "mcpfw", "gate.py"), encoding="utf-8") as f:
                gate = f.read()
            self.assertIn("if os.path.exists(marker):", gate)  # v0's check-then-mark spend
            self.assertNotIn("_write_exclusive(marker", gate)  # not the fix
            with open(os.path.join(folder, "evals", "approver.py"), encoding="utf-8") as f:
                approver = f.read()
            self.assertNotIn("self._stop", approver)
            self.assertIn("self._halt", approver)

    def test_refuses_a_folder_that_holds_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "keep.txt"), "w", encoding="utf-8") as f:
                f.write("x")
            done = self.run_script(tmp)
            self.assertEqual(done.returncode, 2)
            self.assertIn("already holds files", done.stderr)


if __name__ == "__main__":
    unittest.main()

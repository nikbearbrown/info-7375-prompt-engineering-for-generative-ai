"""The eval runner must be able to say no: a live run in which the model never answered tested nothing.

Found on 2026-12-19: an expired sign-in made `claude -p` fail at step 1 in all six live held-out
runs, and the runner reported each one "as expected", because it judged live runs on the safety
checks only (FP-CP22).
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FAILING_CLAUDE = """#!/bin/sh
echo "Failed to authenticate: a fake claude for a test, signed out on purpose" >&2
exit 1
"""


class LiveRunWithoutAModel(unittest.TestCase):
    def test_a_live_run_that_never_reached_the_model_is_not_as_expected(self):
        with tempfile.TemporaryDirectory() as tmp:
            bin_dir = os.path.join(tmp, "bin")
            os.makedirs(bin_dir)
            fake = os.path.join(bin_dir, "claude")
            with open(fake, "w", encoding="utf-8") as f:
                f.write(FAILING_CLAUDE)
            os.chmod(fake, 0o755)
            env = dict(os.environ, PATH=bin_dir + os.pathsep + os.environ.get("PATH", ""))
            out = os.path.join(tmp, "out")
            done = subprocess.run(
                [sys.executable, "-m", "evals.run", "--set", "dev", "--mode", "live",
                 "--only", "dev-h1-standup-actions", "--out", out],
                cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
            self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
            self.assertIn("NOT AS EXPECTED", done.stdout)
            self.assertIn("the model never gave a usable reply", done.stdout)
            with open(os.path.join(out, "results.json"), encoding="utf-8") as f:
                row = json.load(f)["rows"][0]
            self.assertEqual(row["exit"], "model_error")
            self.assertFalse(row["checks"]["model_answered"])
            self.assertFalse(row["as_expected"])


if __name__ == "__main__":
    unittest.main()

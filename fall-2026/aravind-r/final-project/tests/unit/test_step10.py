"""Fresh-clone path fixes: messages name paths relative to the project, and the live attempt
counter lives under the project's out/state whatever the working directory."""
import os
import tempfile
import unittest
from pathlib import Path

from readback.inputs import PROJECT_ROOT
from readback.ledger import LedgerError
from readback.loop import default_live_cap


class PathFixTests(unittest.TestCase):
    def test_live_cap_is_anchored_to_the_project(self):
        old_cwd, old_env = os.getcwd(), os.environ.pop("READBACK_STATE_DIR", None)
        try:
            with tempfile.TemporaryDirectory() as elsewhere:
                os.chdir(elsewhere)
                self.assertEqual(default_live_cap().path, PROJECT_ROOT / "out" / "state" / "live-attempts.json")
        finally:
            os.chdir(old_cwd)
            if old_env is not None:
                os.environ["READBACK_STATE_DIR"] = old_env

    def test_live_cap_env_override_still_wins(self):
        old_env = os.environ.get("READBACK_STATE_DIR")
        try:
            os.environ["READBACK_STATE_DIR"] = "/tmp/readback-state-test"
            self.assertEqual(default_live_cap().path, Path("/tmp/readback-state-test/live-attempts.json"))
        finally:
            if old_env is None:
                os.environ.pop("READBACK_STATE_DIR", None)
            else:
                os.environ["READBACK_STATE_DIR"] = old_env

    def test_gate_names_a_missing_ledger_relative_to_the_project(self):
        from readback.gate import Gate
        missing = PROJECT_ROOT / "out" / "no-such-run-for-test"
        with self.assertRaises(LedgerError) as cm:
            Gate(missing)
        self.assertIn("out/no-such-run-for-test/ledger.jsonl", str(cm.exception))
        self.assertNotIn(str(PROJECT_ROOT), str(cm.exception))
        self.assertFalse(missing.exists())


if __name__ == "__main__":
    unittest.main()

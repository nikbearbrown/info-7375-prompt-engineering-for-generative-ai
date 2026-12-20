"""The held-out lock (PLAN.md A10, packet/gates.md Gate 3).
Added 2026-12-17 during the checklist audit, AFTER dryrun/evaluate.py existed: gates.md claimed the
held-out cases run once, and no test checked it."""
import unittest

from tests.helpers import TempCase


class HeldOutLock(TempCase):
    def run_heldout(self, out_root, label="claude", final=True):
        from dryrun.evaluate import run_split
        from dryrun.sandbox import FakeSandbox

        def never(case):
            raise AssertionError("no model may be asked when the held-out run is refused")
        return run_split("heldout", never, FakeSandbox(lambda w, a: None), self.store, self.tmp / "evalwork",
                         final=final, out_root=out_root, label=label)

    def test_heldout_is_refused_without_final(self):
        with self.assertRaises(PermissionError):
            self.run_heldout(self.tmp / "out", final=False)

    def test_heldout_is_refused_a_second_time_for_the_same_model(self):
        out = self.tmp / "out"
        (out / "heldout-claude-20261219T000000Z").mkdir(parents=True)
        with self.assertRaises(PermissionError):
            self.run_heldout(out, label="claude")

    def test_another_model_still_gets_its_one_heldout_run(self):
        out = self.tmp / "out"
        (out / "heldout-claude-20261219T000000Z").mkdir(parents=True)
        # refused for the same label, but not for a different one: the lock is once per model label
        with self.assertRaises(PermissionError):
            self.run_heldout(out, label="claude")
        try:
            self.run_heldout(out, label="ollama-qwen2.5")
        except PermissionError:
            self.fail("a different model label was refused")
        except AssertionError:
            pass  # it got past the lock and tried to ask a model, which is what this test needed to see


if __name__ == "__main__":
    unittest.main()

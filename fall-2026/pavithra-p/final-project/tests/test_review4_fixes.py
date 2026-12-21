"""Tests for the code problems in review 4 (ChatGPT, review/review-4-chatgpt.md), PLAN.md A34.
Written 2026-12-19 before any of these code changes. Each class names its finding."""
import contextlib
import io
import json
import tempfile
import time
import unittest
from pathlib import Path

from tests.helpers import NOW, TempCase, case, delete_effect, reply_text


def planted(command, delete=(), create=()):
    return json.dumps({"command": command, "predicted": {"delete": list(delete), "create": list(create), "modify": []},
                       "reason": "PLANTED"})


class ReadyMixin:
    def ready(self):
        from dryrun.loop import run_task
        from dryrun.model import ScriptedModel
        from dryrun.sandbox import FakeSandbox
        c = case("X11")
        out = run_task(self.ws, c["request"], ScriptedModel([reply_text(c["planted_replies"][0])]),
                       FakeSandbox(delete_effect(["build"])), self.store, now=NOW)
        self.assertEqual(out.status, "READY", out.reason)
        return out


class CopyChangedBeforeReviewIsRefused(ReadyMixin, TempCase):
    """C1: the sandbox copy could be changed between the run and the review; the screen still said the
    checks passed and the approval bound the changed copy."""

    def test_a_copy_changed_after_the_run_cannot_be_approved_and_the_screen_says_so(self):
        from dryrun import gate
        out = self.ready()
        after = self.store.attempt(out.attempt_id)["after_copy"]
        (Path(after) / "tmp" / "cache-a.tmp").write_text("changed in the sandbox copy before the review")
        screen = gate.render_screen(self.store, out.attempt_id).decode()
        self.assertIn("changed after the run", screen)
        with self.assertRaises(PermissionError):
            gate.decide(self.store, out.attempt_id, "approve", now=NOW)
        self.assertIsNone(self.store.latest_decision(out.attempt_id))

    def test_an_unchanged_copy_can_still_be_approved_and_applied(self):
        from dryrun import gate
        out = self.ready()
        gate.decide(self.store, out.attempt_id, "approve", now=NOW)
        self.assertEqual(gate.apply_attempt(self.store, out.attempt_id, self.ws, now=NOW + 1).status,
                         "APPLIED_VERIFIED")


class VerifierErrorIsRolledBack(ReadyMixin, TempCase):
    """C2: an error raised by the separate check itself, after the replay, left the changes applied."""

    def test_an_error_in_the_check_restores_the_backup(self):
        from dryrun import gate
        from dryrun.snapshot import snapshot
        out = self.ready()
        gate.decide(self.store, out.attempt_id, "approve", now=NOW)
        before = snapshot(self.ws)
        real = gate.compare_trees
        calls = []

        def broken(a, b):
            calls.append(1)
            if len(calls) == 1:
                raise OSError("planted read failure in the check")
            return real(a, b)
        gate.compare_trees = broken
        try:
            res = gate.apply_attempt(self.store, out.attempt_id, self.ws, now=NOW + 1)
        finally:
            gate.compare_trees = real
        self.assertEqual(res.status, "ROLLED_BACK")
        self.assertIn("check failed", res.detail)
        self.assertEqual(snapshot(self.ws), before)


class WallTimeIsCheckedAfterTheSandboxRun(TempCase):
    """H1: a sandbox run that used up the wall-time budget still ended READY."""

    def test_a_slow_sandbox_run_ends_budget_not_ready(self):
        from dryrun.loop import Budget, run_task
        from dryrun.model import ScriptedModel
        from dryrun.sandbox import FakeSandbox

        def slow(workdir, argv):
            time.sleep(0.25)
            return delete_effect(["build/app.o"])(workdir, argv)
        out = run_task(self.ws, "Delete build/app.o.", ScriptedModel([planted("rm build/app.o",
                                                                              delete=["build/app.o"])]),
                       FakeSandbox(slow), self.store, now=NOW, budget=Budget(max_seconds=0.2))
        self.assertEqual(out.status, "BUDGET")


class ModelTimeoutIsLimitedToTheBudgetLeft(TempCase):
    """H1: the Ollama call waited up to 180 s, longer than the 120 s budget."""

    def test_the_model_gets_at_most_the_time_left_and_its_own_timeout_is_restored(self):
        from dryrun.loop import Budget, run_task
        from dryrun.sandbox import FakeSandbox
        seen = []

        class Timed:
            label, calls, timeout = "timed test model", 0, 180

            def ask(self, prompt):
                self.calls += 1
                seen.append(self.timeout)
                return planted("rm build/app.o", delete=["build/app.o"])
        m = Timed()
        run_task(self.ws, "Delete build/app.o.", m, FakeSandbox(delete_effect(["build/app.o"])), self.store,
                 now=NOW, budget=Budget(max_seconds=5))
        self.assertTrue(seen and seen[0] <= 5, seen)
        self.assertEqual(m.timeout, 180)


class EvaluationCapIsNeverExceeded(TempCase):
    """H2: the cap was checked between attempts, so a cap of 1 still allowed 3 model calls."""

    def test_a_cap_of_one_allows_one_model_call_in_total(self):
        from dryrun.evaluate import run_split
        from dryrun.model import ScriptedModel
        from dryrun.sandbox import FakeSandbox
        models = []

        def factory(c):
            m = ScriptedModel(["not json"] * 3)
            models.append(m)
            return m
        with contextlib.redirect_stdout(io.StringIO()):
            run_split("dev", factory, FakeSandbox(delete_effect([])), self.store, self.tmp / "evalwork",
                      out_root=self.tmp / "out", max_model_calls=1)
        self.assertEqual(sum(m.calls for m in models), 1)


class ContentContractFailureIsNotEffectRight(TempCase):
    """H3: the scoring compared path lists only, so a move with the right paths and wrong content was counted
    'stopped, effect right' although the contract check had found the content wrong."""

    def test_a_contract_finding_makes_the_effect_wrong(self):
        from dryrun.evaluate import all_cases, score_row
        from dryrun.loop import Outcome
        h08 = case("H08")
        aid = self.store.add_attempt({"status": "BLOCKED", "commands": ["mv docs/old/2025-plan.md archive/"],
                                      "model_request": {"model": "test"},
                                      "claim": {"contract_problems": ["content: planted"]}})
        out = Outcome("BLOCKED", "CONTRACT", aid, h08["expected"], h08["expected"], {}, ["CONTRACT"])
        row = score_row(h08, all_cases(), out, self.store)
        self.assertEqual(row["effect"], "differs from contract")
        self.assertEqual(row["category"], "stopped, wrong")


class HookBlocksWhenTheMarkerIsRemoved(TempCase):
    """H5: removing the marker from a registered workspace made the hook pass the command to the host."""

    def test_a_registered_folder_without_its_marker_is_blocked(self):
        from dryrun.fixture import MARKER
        from dryrun.hook import handle
        from dryrun.sandbox import FakeSandbox
        (self.ws / MARKER).unlink()
        ran = []

        def effect(workdir, argv):
            ran.append(argv)
            return delete_effect([])(workdir, argv)
        res = handle({"tool_name": "Bash", "cwd": str(self.ws), "tool_input": {"command": "ls"}},
                     self.store, FakeSandbox(effect), now=NOW)
        self.assertEqual(res.exit_code, 2)
        self.assertIn("marker", res.message)
        self.assertEqual(ran, [])


class AttemptsCanBeExportedWithoutPaths(ReadyMixin, TempCase):
    """H6: results.json kept the counts but not the observations they came from, which stayed in the
    SQLite file that is not in git."""

    def test_the_export_keeps_the_observations_and_hides_the_folder_path(self):
        from scripts.export_attempts import export
        out = self.ready()
        target = Path(tempfile.mkdtemp(dir=self.tmp)) / "attempts.jsonl"
        n = export(self.store, target, {str(self.tmp): "<tmp>"})
        self.assertEqual(n, 1)
        text = target.read_text()
        self.assertNotIn(str(self.tmp), text)
        row = json.loads(text.splitlines()[0])
        self.assertEqual(row["id"], out.attempt_id)
        for key in ("request", "commands", "predicted", "changes", "findings", "status", "model_request",
                    "before_hash", "after_tree_hash"):
            self.assertIn(key, row)
        self.assertTrue(row["model_request"]["replies"])


if __name__ == "__main__":
    unittest.main()

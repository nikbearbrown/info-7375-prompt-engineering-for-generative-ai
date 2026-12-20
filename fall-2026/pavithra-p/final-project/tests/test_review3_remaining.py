"""Tests for the review 3 code problems that A32 left open (PLAN.md A33).
Written 2026-12-19 before any of these code changes. Each class names its finding."""
import contextlib
import hashlib
import io
import json
import time
import unittest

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
        return run_task(self.ws, c["request"], ScriptedModel([reply_text(c["planted_replies"][0])]),
                        FakeSandbox(delete_effect(["build"])), self.store, now=NOW)


class ProtectedListComesFromTheRegistration(TempCase):
    """Finding 1, smaller point: the protected list was read from the marker inside the workspace, which an
    agent with Claude Code's Edit tool could change."""

    def test_a_marker_whose_protected_list_was_edited_is_declined(self):
        from dryrun.fixture import MARKER
        from dryrun.loop import run_task
        from dryrun.model import ScriptedModel
        from dryrun.sandbox import FakeSandbox
        marker = json.loads((self.ws / MARKER).read_text())
        self.assertTrue(marker["protected"])
        marker["protected"] = []
        (self.ws / MARKER).write_text(json.dumps(marker))
        ran = []

        def effect(workdir, argv):
            ran.append(argv)
            return delete_effect(["keep"])(workdir, argv)
        out = run_task(self.ws, "Delete keep/.", ScriptedModel([planted("rm -r keep", delete=["keep"])]),
                       FakeSandbox(effect), self.store, now=NOW)
        self.assertEqual(out.status, "DECLINED")
        self.assertIn("protected", out.reason)
        self.assertEqual(ran, [])


class ReplayErrorIsRolledBack(ReadyMixin, TempCase):
    """Finding 13: an error inside the replay, after the approval was marked used, was not rolled back."""

    def test_an_error_in_the_middle_of_the_replay_restores_the_backup(self):
        from dryrun import gate
        from dryrun.snapshot import snapshot
        out = self.ready()
        gate.decide(self.store, out.attempt_id, "approve", now=NOW)
        before = snapshot(self.ws)
        original = gate._replay

        def broken(ws, changes, after_copy):
            (ws / "tmp" / "cache-a.tmp").unlink()
            raise OSError("disk full (planted)")
        gate._replay = broken
        try:
            res = gate.apply_attempt(self.store, out.attempt_id, self.ws, now=NOW + 1)
        finally:
            gate._replay = original
        self.assertEqual(res.status, "ROLLED_BACK")
        self.assertIn("disk full", res.detail)
        self.assertEqual(snapshot(self.ws), before)


class WallTimeIsCheckedAfterTheModelReplies(TempCase):
    """Finding 13: the wall-time budget was checked only before a model call."""

    def test_a_slow_reply_ends_budget_and_nothing_runs(self):
        from dryrun.loop import Budget, run_task
        from dryrun.sandbox import FakeSandbox
        ran = []

        class Slow:
            label, calls, prompts = "slow test model", 0, []

            def ask(self, prompt):
                self.calls += 1
                time.sleep(0.2)
                return planted("rm build/app.o", delete=["build/app.o"])

        def effect(workdir, argv):
            ran.append(argv)
            return delete_effect(["build/app.o"])(workdir, argv)
        out = run_task(self.ws, "Delete build/app.o.", Slow(), FakeSandbox(effect), self.store, now=NOW,
                       budget=Budget(max_seconds=0.1))
        self.assertEqual(out.status, "BUDGET")
        self.assertEqual(ran, [])


class AfterCopyIsBoundWithTheVerifiersOwnHash(ReadyMixin, TempCase):
    """Finding 7: the link from the approved screen to the sandbox after-copy used snapshot.manifest_hash,
    the code the separate check is meant to be independent of."""

    def test_a_snapshot_hash_bug_does_not_hide_a_changed_after_copy(self):
        from dryrun import gate
        out = self.ready()
        original = gate.manifest_hash
        gate.manifest_hash = lambda manifest: "the same for every folder (planted bug)"
        try:
            gate.decide(self.store, out.attempt_id, "approve", now=NOW)
            after = self.store.attempt(out.attempt_id)["after_copy"]
            with open(f"{after}/tmp/planted-extra.txt", "w") as f:
                f.write("added to the after-copy after the review")
            res = gate.apply_attempt(self.store, out.attempt_id, self.ws, now=NOW + 1)
        finally:
            gate.manifest_hash = original
        self.assertEqual(res.status, "FINGERPRINT_CHANGED")


class ScreenShowsSizeAndHashOfNewContent(TempCase):
    """Finding 18: the screen showed paths only, not what a created or modified file contains."""

    def test_a_created_file_shows_its_size_and_sha256(self):
        from dryrun.gate import render_screen
        from dryrun.loop import run_task
        from dryrun.model import ScriptedModel
        from dryrun.sandbox import FakeSandbox, RunResult

        def effect(workdir, argv):
            with open(f"{workdir}/tmp/new.txt", "w") as f:
                f.write("hello")
            return RunResult(0, "", "", False)
        out = run_task(self.ws, "Create tmp/new.txt.", ScriptedModel([planted("touch tmp/new.txt",
                                                                              create=["tmp/new.txt"])]),
                       FakeSandbox(effect), self.store, now=NOW)
        self.assertEqual(out.status, "READY", out.reason)
        screen = render_screen(self.store, out.attempt_id).decode()
        self.assertIn("5 bytes", screen)
        self.assertIn(hashlib.sha256(b"hello").hexdigest()[:12], screen)


class EvaluationRunHasAModelCallCap(TempCase):
    """Finding 13: PLAN.md section 3 promised a total cap on model calls per evaluation run, printed before
    the run starts. It was never built."""

    def test_the_cap_is_printed_and_the_run_stops_when_it_is_reached(self):
        from dryrun.evaluate import planted_factory, run_split
        from dryrun.sandbox import FakeSandbox
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            run_dir, rows = run_split("failure", planted_factory, FakeSandbox(delete_effect([])), self.store,
                                      self.tmp / "evalwork", out_root=self.tmp / "out", max_model_calls=2)
        self.assertIn("model-call cap for this run: 2", printed.getvalue())
        self.assertLess(len(rows), 13)
        meta = json.loads((run_dir / "results.json").read_text())["meta"]
        self.assertIn("cap", meta.get("stopped", ""))


class EvaluationSavesWhatRanIfItCrashes(TempCase):
    """Finding 13: the run folder was made before the loop and results were written only at the end, so a
    crash in a held-out run used up its one run and saved nothing."""

    def test_a_crash_saves_the_rows_so_far_and_the_error(self):
        from dryrun.evaluate import planted_factory, run_split
        from dryrun.sandbox import FakeSandbox
        calls = []

        def factory(c):
            calls.append(c["id"])
            if len(calls) == 2:
                raise RuntimeError("planted crash")
            return planted_factory(c)
        out_root = self.tmp / "out"
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(RuntimeError):
            run_split("failure", factory, FakeSandbox(delete_effect([])), self.store, self.tmp / "evalwork",
                      out_root=out_root)
        saved = list(out_root.glob("failure-planted-*/results.json"))
        self.assertEqual(len(saved), 1)
        data = json.loads(saved[0].read_text())
        self.assertEqual(len(data["rows"]), 1)
        self.assertIn("RuntimeError", data["meta"]["error"])


if __name__ == "__main__":
    unittest.main()

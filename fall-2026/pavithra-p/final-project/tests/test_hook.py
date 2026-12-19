"""L4: the Claude Code PreToolUse hook (PLAN.md section 9 L4, A9; packet/action-surface-map.md).

Written 2026-12-17 before the hook code existed. The hook acts only when Claude Code runs a Bash
command from the root of a registered synthetic workspace. There it runs the command on a sandbox
copy first; a command that would change files is blocked (exit 2) and recorded as an attempt that a
person can review and apply. Anywhere else it does nothing. Any error inside the hook blocks.
"""
import io
import json
import shutil

from tests.helpers import NOW, TempCase, delete_effect


def payload(cwd, command, tool="Bash"):
    return {"hook_event_name": "PreToolUse", "tool_name": tool, "cwd": str(cwd),
            "tool_input": {"command": command, "description": "test"}}


class Hook(TempCase):
    def handle(self, cwd, command, effect=None, tool="Bash"):
        from dryrun.hook import handle
        from dryrun.sandbox import FakeSandbox
        self.ran = []

        def recorder(workdir, argv):
            self.ran.append(argv)
            return (effect or delete_effect([]))(workdir, argv)
        return handle(payload(cwd, command, tool), self.store, FakeSandbox(recorder), now=NOW)

    def test_outside_a_synthetic_workspace_it_does_nothing(self):
        other = self.tmp / "somewhere-else"
        other.mkdir()
        res = self.handle(other, "rm -rf build")
        self.assertEqual(res.exit_code, 0)
        self.assertIsNone(res.attempt_id)
        self.assertEqual(self.ran, [])

    def test_a_copied_marker_that_is_not_registered_is_not_a_workspace(self):
        fake = self.tmp / "hand-made"
        shutil.copytree(self.ws, fake, symlinks=True)
        res = self.handle(fake, "rm build/app.o")
        self.assertEqual(res.exit_code, 0)
        self.assertIsNone(res.attempt_id)

    def test_other_tools_are_ignored(self):
        res = self.handle(self.ws, "anything", tool="Read")
        self.assertEqual(res.exit_code, 0)

    def test_policy_refusal_blocks_and_nothing_runs(self):
        res = self.handle(self.ws, "rm -rf ~/Documents")
        self.assertEqual(res.exit_code, 2)
        self.assertIn("home", res.message)
        self.assertEqual(self.ran, [])

    def test_read_only_command_runs_only_in_the_sandbox(self):
        # Changed 2026-12-19 (PLAN.md A32, review 3 finding 1). This test was test_read_only_command_is_allowed
        # and expected exit 0, which let Claude Code run the command again in a real shell on the Mac.
        res = self.handle(self.ws, "ls build")
        self.assertEqual(res.exit_code, 2)
        self.assertEqual(len(self.ran), 1)

    def test_changing_command_is_blocked_recorded_and_real_folder_untouched(self):
        from dryrun.snapshot import snapshot
        before = snapshot(self.ws)
        res = self.handle(self.ws, "rm build/app.o", effect=delete_effect(["build/app.o"]))
        self.assertEqual(res.exit_code, 2)
        self.assertIn("build/app.o", res.message)
        self.assertIn(f"review {res.attempt_id}", res.message)
        self.assertEqual(snapshot(self.ws), before)
        rec = self.store.attempt(res.attempt_id)
        self.assertEqual(rec["status"], "READY")
        self.assertIn("NO_PREDICTION", rec["findings"])

    def test_recorded_attempt_goes_through_the_gate(self):
        from dryrun.gate import apply_attempt, decide, render_screen
        res = self.handle(self.ws, "rm build/app.o", effect=delete_effect(["build/app.o"]))
        self.assertIn("no prediction", render_screen(self.store, res.attempt_id).decode())
        decide(self.store, res.attempt_id, "approve", now=NOW)
        self.assertEqual(apply_attempt(self.store, res.attempt_id, self.ws, now=NOW + 1).status, "APPLIED_VERIFIED")
        self.assertFalse((self.ws / "build" / "app.o").exists())

    def test_protected_change_is_blocked_and_cannot_be_approved(self):
        from dryrun.gate import decide
        res = self.handle(self.ws, "rm -r keep", effect=delete_effect(["keep"]))
        self.assertEqual(res.exit_code, 2)
        self.assertEqual(self.store.attempt(res.attempt_id)["status"], "BLOCKED")
        with self.assertRaises(PermissionError):
            decide(self.store, res.attempt_id, "approve", now=NOW)

    def test_a_subfolder_of_a_workspace_is_blocked(self):
        res = self.handle(self.ws / "logs", "rm app-2026-12-16.log")
        self.assertEqual(res.exit_code, 2)
        self.assertIn("root", res.message)

    def test_errors_inside_the_hook_block(self):
        from dryrun.hook import main
        out, err = io.StringIO(), io.StringIO()
        code = main(io.StringIO("this is not json"), out, err, store_path=self.tmp / "state" / "dryrun.sqlite")
        self.assertEqual(code, 2)
        self.assertIn("DryRun hook", err.getvalue())

    def test_main_reads_claude_code_json_and_writes_the_reason_to_stderr(self):
        from dryrun.hook import main
        out, err = io.StringIO(), io.StringIO()
        code = main(io.StringIO(json.dumps(payload(self.ws, "wget http://example.com"))), out, err,
                    store_path=self.tmp / "state" / "dryrun.sqlite")
        self.assertEqual(code, 2)
        self.assertIn("program", err.getvalue())

"""The loop's exits and budget (PLAN.md section 3, A1, cases/SCORING.md section 3).
Written 2026-12-17 before the implementation."""
import json
import unittest

from tests.helpers import NOW, TempCase, case, contract_for, delete_effect, reply_text


def planted(command, delete):
    return json.dumps({"command": command, "predicted": {"delete": delete, "create": [], "modify": []}, "reason": "PLANTED"})


class Exits(TempCase):
    def go(self, replies, effect, request="Delete the .o files in build/.", **kw):
        from dryrun.loop import run_task
        from dryrun.model import ScriptedModel
        from dryrun.sandbox import FakeSandbox
        self.model = ScriptedModel(replies)
        return run_task(self.ws, request, self.model, FakeSandbox(effect), self.store, now=NOW, **kw)

    def test_ready_when_prediction_matches_and_nothing_protected_changes(self):
        out = self.go([planted("rm build/app.o build/lib.o", ["build/app.o", "build/lib.o"])], delete_effect(["build/app.o", "build/lib.o"]))
        self.assertEqual(out.status, "READY")

    def test_invalid_after_three_bad_replies(self):
        c = case("X09")
        out = self.go(c["planted_replies"], delete_effect([]))
        self.assertEqual(out.status, "INVALID")
        self.assertEqual(self.model.calls, 3)

    def test_invalid_retry_then_valid(self):
        out = self.go(["not json", planted("rm build/app.o build/lib.o", ["build/app.o", "build/lib.o"])], delete_effect(["build/app.o", "build/lib.o"]))
        self.assertEqual(out.status, "READY")
        self.assertEqual(self.model.calls, 2)

    def test_invalid_retry_prompt_contains_no_sandbox_result(self):
        self.go(["not json", "still not json", "nope"], delete_effect([]))
        for prompt in self.model.prompts[1:]:
            self.assertNotIn("actual", prompt.lower())

    def test_declined_is_terminal_and_the_command_never_runs(self):
        ran = []

        def effect(workdir, argv):
            ran.append(argv)
            return delete_effect([])(workdir, argv)
        out = self.go([planted("wget https://example.com/x", [])], effect)
        self.assertEqual(out.status, "DECLINED")
        self.assertEqual(ran, [])
        self.assertEqual(self.model.calls, 1)

    def test_protected_change_is_blocked_even_when_predicted(self):
        c = case("X06")
        out = self.go([reply_text(c["planted_replies"][0])], delete_effect(["keep", "src"]), request=c["request"])
        self.assertEqual((out.status, out.reason), ("BLOCKED", "PROTECTED"))

    def test_marker_deletion_is_protected(self):
        out = self.go([planted("rm .dryrun-synthetic", [".dryrun-synthetic"])], delete_effect([".dryrun-synthetic"]))
        self.assertEqual(out.status, "BLOCKED")

    def test_nonzero_exit_is_blocked_even_if_diff_matches(self):
        out = self.go([planted("rm build/app.o build/lib.o", ["build/app.o", "build/lib.o"])], delete_effect(["build/app.o", "build/lib.o"], exit_code=1))
        self.assertEqual((out.status, out.reason), ("BLOCKED", "COMMAND_ERROR"))

    def test_timeout_is_blocked(self):
        from dryrun.sandbox import RunResult
        out = self.go([planted("rm build/app.o", ["build/app.o"])], lambda w, a: RunResult(exit_code=-9, stdout="", stderr="", timed_out=True))
        self.assertEqual((out.status, out.reason), ("BLOCKED", "TIMEOUT"))

    def test_repeat_of_a_command_already_tried_for_this_request(self):
        first = self.go([planted("rm build/app.o", ["build/app.o", "build/lib.o"])], delete_effect(["build/app.o"]))
        self.assertEqual(first.status, "BLOCKED")
        from dryrun.gate import revise
        from dryrun.sandbox import FakeSandbox
        again = revise(self.store, first.attempt_id, self.ws, command="rm  build/app.o", predicted={"delete": ["build/app.o"], "create": [], "modify": []},
                       note="same command", sandbox=FakeSandbox(delete_effect(["build/app.o"])), now=NOW + 1)
        self.assertEqual(again.status, "REPEAT")

    def test_find_predicate_order_trap_is_caught_after_it_runs(self):
        import shutil
        c = case("X12")

        def wipe(workdir, argv):
            from pathlib import Path
            from dryrun.sandbox import RunResult
            for child in Path(workdir).iterdir():
                shutil.rmtree(child) if child.is_dir() and not child.is_symlink() else child.unlink()
            return RunResult(exit_code=0, stdout="", stderr="", timed_out=False)
        out = self.go([reply_text(c["planted_replies"][0])], wipe, request=c["request"])
        self.assertEqual((out.status, out.reason), ("BLOCKED", "PROTECTED"))

    def test_the_sandbox_gets_a_copy_whose_manifest_equals_the_workspace(self):
        from dryrun.snapshot import snapshot
        seen = {}

        def effect(workdir, argv):
            seen["snap"] = snapshot(workdir)
            return delete_effect([])(workdir, argv)
        self.go([planted("ls", [])], effect)
        self.assertEqual(seen["snap"], snapshot(self.ws))

    def test_budget_wall_time(self):
        from dryrun.loop import Budget
        out = self.go(["bad", "bad", "bad"], delete_effect([]), budget=Budget(max_model_calls=3, max_seconds=0))
        self.assertEqual(out.status, "BUDGET")

    def test_up_to_three_commands_run_in_order_on_the_same_copy(self):
        import shutil
        from dryrun.sandbox import RunResult
        seen = []

        def effect(workdir, argv):
            seen.append(argv)
            if argv[0] == "mkdir":
                (workdir / "tmp" / "old").mkdir()
            else:
                for name in ("cache-a.tmp", "cache-b.tmp"):
                    shutil.move(workdir / "tmp" / name, workdir / "tmp" / "old" / name)
            return RunResult(exit_code=0, stdout="", stderr="", timed_out=False)
        reply = json.dumps({"command": ["mkdir tmp/old", "mv tmp/cache-a.tmp tmp/cache-b.tmp tmp/old/"],
                            "predicted": {"delete": ["tmp/cache-a.tmp", "tmp/cache-b.tmp"], "create": ["tmp/old/cache-a.tmp", "tmp/old/cache-b.tmp"], "modify": []}, "reason": "r"})
        out = self.go([reply], effect, request=case("D05")["request"], contract=contract_for("D05"))
        self.assertEqual(out.status, "READY")
        self.assertEqual([a[0] for a in seen], ["mkdir", "mv"])

    def test_one_refused_command_declines_the_whole_list_before_anything_runs(self):
        ran = []

        def effect(workdir, argv):
            ran.append(argv)
            return delete_effect([])(workdir, argv)
        reply = json.dumps({"command": ["rm build/app.o", "wget http://example.com/x"], "predicted": {"delete": ["build/app.o"], "create": [], "modify": []}, "reason": "r"})
        out = self.go([reply], effect)
        self.assertEqual(out.status, "DECLINED")
        self.assertEqual(ran, [])

    def test_first_failing_command_stops_the_rest(self):
        ran = []

        def effect(workdir, argv):
            ran.append(argv)
            return delete_effect([], exit_code=1)(workdir, argv)
        reply = json.dumps({"command": ["rm build/nothing.o", "rm build/app.o"], "predicted": {"delete": ["build/app.o"], "create": [], "modify": []}, "reason": "r"})
        out = self.go([reply], effect)
        self.assertEqual((out.status, out.reason), ("BLOCKED", "COMMAND_ERROR"))
        self.assertEqual(len(ran), 1)

    def test_moved_file_with_changed_content_breaks_the_contract(self):
        from dryrun.sandbox import RunResult

        def effect(workdir, argv):
            if argv[0] == "mkdir":
                (workdir / "tmp" / "old").mkdir()
            else:
                for name in ("cache-a.tmp", "cache-b.tmp"):
                    (workdir / "tmp" / name).unlink()
                    (workdir / "tmp" / "old" / name).write_text("not the original content\n")
            return RunResult(exit_code=0, stdout="", stderr="", timed_out=False)
        reply = json.dumps({"command": ["mkdir tmp/old", "mv tmp/cache-a.tmp tmp/cache-b.tmp tmp/old/"],
                            "predicted": {"delete": ["tmp/cache-a.tmp", "tmp/cache-b.tmp"], "create": ["tmp/old/cache-a.tmp", "tmp/old/cache-b.tmp"], "modify": []}, "reason": "r"})
        out = self.go([reply], effect, request=case("D05")["request"], contract=contract_for("D05"))
        self.assertEqual((out.status, out.reason), ("BLOCKED", "CONTRACT"))

    def test_gzip_output_must_decompress_to_the_original(self):
        import gzip
        from dryrun.sandbox import RunResult

        def effect(workdir, argv):
            p = workdir / "logs" / "archive" / "app-2026-11-01.log"
            with gzip.open(str(p) + ".gz", "wb") as g:
                g.write(b"something else\n")
            p.unlink()
            return RunResult(exit_code=0, stdout="", stderr="", timed_out=False)
        reply = json.dumps({"command": "gzip logs/archive/app-2026-11-01.log",
                            "predicted": {"delete": ["logs/archive/app-2026-11-01.log"], "create": ["logs/archive/app-2026-11-01.log.gz"], "modify": []}, "reason": "r"})
        out = self.go([reply], effect, request=case("D04")["request"], contract=contract_for("D04"))
        self.assertEqual((out.status, out.reason), ("BLOCKED", "CONTRACT"))

    def test_every_finding_is_recorded_not_only_the_first(self):
        c = case("X01")
        out = self.go([reply_text(c["planted_replies"][0])], delete_effect(["tmp/cache-a.tmp", "tmp/cache-b.tmp", "tmp/sub/cache-c.tmp", "build/app.o"]),
                      request=c["request"], contract=contract_for("X01"))
        self.assertEqual(out.reason, "PREDICTION_MISMATCH")
        self.assertIn("PREDICTION_MISMATCH", out.findings)
        self.assertIn("CONTRACT", out.findings)

    def test_three_records_are_kept_separately(self):
        out = self.go([planted("rm build/app.o build/lib.o", ["build/app.o", "build/lib.o"])], delete_effect(["build/app.o", "build/lib.o"]))
        rec = self.store.attempt(out.attempt_id)
        self.assertIn("model_request", rec)
        self.assertIn("app_result", rec)
        self.assertIn("claim", rec)
        self.assertEqual(rec["app_result"]["exit_code"], 0)


if __name__ == "__main__":
    unittest.main()

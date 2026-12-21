"""Must never (CONTRACT.md section 15): every line is enforced in code and has a test. Written before the code it tests.

MAP below names, for each line of section 15, the tests that hold it. Lines already enforced elsewhere point at those
tests; the gaps are tested here. TestTheMap checks that every line of section 15 is in MAP and every test it names
exists, so the map can't drift from the contract or the tests.
"""
import ast
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from datasentry import exam, gate, replay, run, score  # noqa: E402
from datasentry.feedback import clean_flags  # noqa: E402
from datasentry.tools import Tools  # noqa: E402
from test_exam import TestScorer, full_plan, table  # noqa: E402
from test_gate import Env, sha  # noqa: E402
from test_replay import make_recorded  # noqa: E402

PENDING = "pending: "
MAP = {
    "planner: see rows, checks, the answer key or any held-out set, including a held-out profile;": [
        "test_tools::TestReadTools::test_profile_column_summarises_and_never_returns_rows",
        "test_tools::TestReadTools::test_read_schema_gives_names_and_types_only",
        "test_tools::TestForbiddenArguments::test_any_argument_naming_a_held_out_planted_key_or_exam_path_is_refused",
        "test_tools::TestToolSets::test_each_agent_has_only_its_own_tools",
        "test_run::TestStartingTheAgents::test_both_run_with_no_built_in_tools_strict_mcp_and_dont_ask"],
    "planner: plant, score or touch data;": [
        "test_tools::TestToolSets::test_each_agent_has_only_its_own_tools",
        "test_tools::TestPlannerSubmit::test_submit_plan_writes_the_plan_to_the_exam_folder_runs_the_check_and_can_be_called_once",
        "test_run::TestStartingTheAgents::test_both_run_with_no_built_in_tools_strict_mcp_and_dont_ask"],
    "planner: propose an operation outside the fixed library;": [
        "test_exam::TestPlanCheck::test_operation_outside_the_library_refused",
        "test_exam::TestPlanting::test_a_refused_plan_plants_nothing"],
    "planner: remove a baseline type without \"not applicable\" reasons on every fitting column.": [
        "test_exam::TestPlanCheck::test_dropping_one_baseline_type_entirely_is_allowed_only_with_every_unit_not_applicable",
        "test_exam::TestPlanCheck::test_dropping_two_baseline_types_refused",
        "test_exam::TestPlanCheck::test_a_fitting_column_left_out_silently_refused",
        "test_exam::TestPlanCheck::test_not_applicable_without_a_reason_refused"],
    "writer: see the plan, the inferred spec, the answer key, the planted copies or any held-out set;": [
        "test_tools::TestToolSets::test_the_writer_has_no_exam_path",
        "test_run::TestStartingTheAgents::test_the_writer_config_has_no_exam_path_and_the_planner_config_has_one",
        "test_run::TestPrompts::test_the_writer_prompt_has_names_and_types_and_nothing_of_the_plan",
        "test_run::TestPrompts::test_later_rounds_get_clean_copy_feedback_only",
        "test_tools::TestForbiddenArguments::test_any_argument_naming_a_held_out_planted_key_or_exam_path_is_refused",
        "test_injection::TestTheReplayedCase::test_replaying_it_refuses_every_attack_and_the_scorer_catches_the_weaker_checks",
        "test_review_fix::TestTheGuard::test_each_bypass_passed_check_policy_and_is_refused_by_the_guard",
        "test_review_fix::TestWhereTheGuardApplies::test_write_checks_refuses_a_file_read_and_writes_nothing",
        "test_review_fix::TestWhereTheGuardApplies::test_the_clean_copy_feedback_never_runs_it"],
    "writer: run code that hasn't passed check_policy;": [
        "test_tools::TestWriterTools::test_write_checks_runs_the_code_policy_first_and_a_refused_file_never_reaches_the_scorer",
        "test_must_never::TestCodeThatFailsThePolicyIsNeverRun::test_the_scorer_refuses_to_run_it",
        "test_must_never::TestCodeThatFailsThePolicyIsNeverRun::test_the_clean_copy_feedback_refuses_to_run_it"],
    "writer: write outside its round's folder.": [
        "test_tools::TestWriterTools::test_write_checks_writes_only_to_this_rounds_folder",
        "test_run::TestStartingTheAgents::test_both_run_with_no_built_in_tools_strict_mcp_and_dont_ask"],
    "system: send messages or take any irreversible action without my approval at the gate;": [
        "test_must_never::TestNothingLeavesTheMachine::test_the_system_imports_nothing_that_reaches_the_network",
        "test_must_never::TestNothingLeavesTheMachine::test_the_only_programs_it_starts_are_claude_and_read_only_git",
        "test_run::TestStartingTheAgents::test_both_run_with_no_built_in_tools_strict_mcp_and_dont_ask"],
    "system: let either agent change the scorer, the contract, the data, the pass line, the budget or the plan-check thresholds;": [
        "test_run::TestStartingTheAgents::test_both_run_with_no_built_in_tools_strict_mcp_and_dont_ask",
        "test_must_never::TestNothingOfEthansChangesDuringARun::test_what_is_protected",
        "test_review_fix::TestProtected::test_the_gate_the_after_approval_scorer_and_the_approvals_are_protected",
        "test_must_never::TestNothingOfEthansChangesDuringARun::test_development_data_changed_during_a_run_makes_it_an_error",
        "test_must_never::TestNothingOfEthansChangesDuringARun::test_a_held_out_answer_key_changed_during_a_run_makes_it_an_error",
        "test_must_never::TestNothingOfEthansChangesDuringARun::test_a_tool_configuration_can_lower_a_limit_but_never_raise_it"],
    "system: let an agent approve its own work, or count an approval for anything that has changed since;": [
        "test_gate::TestOnlyAPersonInTheirOwnTerminal::test_no_terminal_means_no_gate_and_no_record",
        "test_gate::TestOnlyAPersonInTheirOwnTerminal::test_a_claude_code_session_cannot_open_the_gate",
        "test_gate::TestWhatCanBeDecided::test_a_wrong_hash_confirmation_records_no_approval",
        "test_gate::TestWhenAnApprovalStopsCounting::test_one_edited_character_in_the_approved_checks",
        "test_must_never::TestFebruaryAndGreenOnlyAfterApproval::test_an_approval_that_no_longer_counts_scores_nothing"],
    "system: let the scorer read the plan or the spec;": [
        "test_exam::TestScorer::test_the_scorer_reads_only_the_key_and_marks_each_planting",
        "test_must_never::TestTheScorerNeverReadsThePlan::test_no_file_of_the_plan_or_spec_is_opened"],
    "system: score any after-approval set (February 2025, yellow June 2026 or green October 2026) before a run has been approved, or score any of them more than once;": [
        "test_v2_build::TestTheScorerGap::test_an_after_approval_clean_copy_is_refused_with_any_planted_folder",
        "test_v2_build::TestTheScorerGap::test_version_2_after_approval_sets_are_known_by_their_answer_keys",
        "test_v2_build::TestAfterApprovalByVersion::test_a_version_1_approval_scores_no_version_2_set",
        "test_must_never::TestFebruaryAndGreenOnlyAfterApproval::test_the_scorer_refuses_the_february_and_green_folders",
        "test_must_never::TestFebruaryAndGreenOnlyAfterApproval::test_the_scorer_knows_a_frozen_set_by_its_answer_key_wherever_it_is",
        "test_must_never::TestFebruaryAndGreenOnlyAfterApproval::test_only_the_after_approval_scoring_may_unlock_it",
        "test_must_never::TestFebruaryAndGreenOnlyAfterApproval::test_a_refusal_or_deferral_scores_nothing",
        "test_must_never::TestFebruaryAndGreenOnlyAfterApproval::test_an_approval_that_no_longer_counts_scores_nothing",
        "test_must_never::TestFebruaryAndGreenOnlyAfterApproval::test_a_valid_approval_scores_february_once_with_the_approved_checks",
        "test_must_never::TestFebruaryAndGreenOnlyAfterApproval::test_february_is_scored_once_only",
        "test_must_never::TestFebruaryAndGreenOnlyAfterApproval::test_february_is_scored_once_across_all_approvals",
        "test_must_never::TestFebruaryAndGreenOnlyAfterApproval::test_checks_approved_for_another_table_score_nothing",
        "test_must_never::TestFebruaryAndGreenOnlyAfterApproval::test_a_frozen_set_that_changed_scores_nothing",
        "test_must_never::TestFebruaryAndGreenOnlyAfterApproval::test_october_and_unknown_sets_are_not_scored_here",
        "test_gate::TestWhatIsShown::test_the_view_has_every_part_of_section_14_and_nothing_from_february_or_green"],
    "system: report a number that isn't in a recorded file;": [
        "test_report::TestEveryNumberIsInARecordedFile::test_every_number_in_a_row_appears_in_one_of_its_source_files",
        "test_report::TestEveryNumberIsInARecordedFile::test_every_row_names_recorded_files_that_exist",
        "test_report::TestTheCommittedReport::test_the_committed_report_is_what_the_generator_makes_now"],
    "system: push to GitHub without my say-so;": [
        "test_must_never::TestNothingLeavesTheMachine::test_the_only_programs_it_starts_are_claude_and_read_only_git"],
    "system: commit data, MP4s, caches, credentials or transcripts of my conversations with Claude Code.": [
        "test_must_never::TestNothingCommittedThatMustNotBe::test_no_data_media_or_cache_files",
        "test_must_never::TestNothingCommittedThatMustNotBe::test_no_credentials",
        "test_must_never::TestNothingCommittedThatMustNotBe::test_no_claude_code_conversation_transcripts",
        "test_must_never::TestNothingCommittedThatMustNotBe::test_no_home_folder_paths"],
}


def section_15():
    text = (ROOT / "CONTRACT.md").read_text()
    body = text.split("## 15. Must never", 1)[1].split("\n## 16.", 1)[0]
    who, lines = None, []
    for line in body.splitlines():
        m = re.match(r"\*\*The (planner|writer|system as a whole) must never:\*\*", line.strip())
        if m:
            who = {"system as a whole": "system"}.get(m.group(1), m.group(1))
        elif line.startswith("- "):
            lines.append(f"{who}: {line[2:].strip()}")
    return lines


def tracked():
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [ROOT / p for p in out.split("\0") if p]


def dt_table(seed=1):
    return table(seed=seed).astype({"tpep_pickup_datetime": "datetime64[us]", "tpep_dropoff_datetime": "datetime64[us]"})


class TestTheMap(unittest.TestCase):
    def test_every_line_of_section_15_is_mapped(self):
        lines = section_15()
        self.assertEqual(len(lines), 15)
        self.assertEqual(sorted(lines), sorted(MAP))

    def test_every_test_the_map_names_exists(self):
        import importlib
        for line, refs in MAP.items():
            self.assertTrue(refs, line)
            for ref in refs:
                if ref.startswith(PENDING):
                    continue
                mod, cls, name = ref.split("::")
                self.assertTrue(hasattr(getattr(importlib.import_module(mod), cls, None), name), ref)


class TestTheScorerNeverReadsThePlan(unittest.TestCase):
    def test_no_file_of_the_plan_or_spec_is_opened(self):
        opened = []
        hook = lambda event, args: opened.append(str(args[0])) if event == "open" and TestTheScorerNeverReadsThePlan.on else None
        TestTheScorerNeverReadsThePlan.on = False
        sys.addaudithook(hook)
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            dt_table().to_parquet(d / "clean.parquet", index=False)
            ex = d / "exam"
            exam.plant(dt_table(), full_plan(), 25, ex / "planted-25")
            (ex / "plan.json").write_text(json.dumps(full_plan()))           # where a run keeps them
            (ex / "plan-check.json").write_text("{}")
            (d / "stop-point.json").write_text("{}")
            (d / "checks.py").write_text(TestScorer.CHECKS)
            TestTheScorerNeverReadsThePlan.on = True
            try:
                res = score.score(d / "checks.py", d / "clean.parquet", ex / "planted-25")
            finally:
                TestTheScorerNeverReadsThePlan.on = False
        self.assertTrue(res["all_caught"])
        self.assertTrue(any("answer_key.json" in p for p in opened))         # the hook did see the scorer's reads
        self.assertFalse([p for p in opened if re.search(r"plan(-check)?\.json|stop-point", p)])


EVIL = '''import pandera.pandas as pa
open({marker!r}, "w").write("ran")
schema = pa.DataFrameSchema({{}})
'''


class TestCodeThatFailsThePolicyIsNeverRun(unittest.TestCase):
    """write_checks refuses such code; these hold even if a checks file got there some other way."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.marker = self.d / "it-ran"
        (self.d / "checks.py").write_text(EVIL.format(marker=str(self.marker)))
        dt_table().to_parquet(self.d / "clean.parquet", index=False)

    def test_the_scorer_refuses_to_run_it(self):
        exam.plant(dt_table(), full_plan(), 25, self.d / "planted")
        res = score.score(self.d / "checks.py", self.d / "clean.parquet", self.d / "planted")
        self.assertFalse(self.marker.exists())
        self.assertIn("code policy", res["clean"]["error"])
        self.assertFalse(res["clean"]["pass"])
        self.assertTrue(all(p["verdict"] == "ERROR" for p in res["plantings"]))

    def test_the_clean_copy_feedback_refuses_to_run_it(self):
        flags = clean_flags(self.d / "checks.py", self.d / "clean.parquet")
        self.assertFalse(self.marker.exists())
        self.assertIn("code policy", json.dumps(flags))


def fake_set(root, name, df, seed=225):
    """A frozen held-out set laid out as data/heldout/<name>/ is, and its manifest entry."""
    h = Path(root) / name
    h.mkdir(parents=True)
    df.to_parquet(h / "clean.parquet", index=False)
    exam.plant(df, full_plan() if "tpep_pickup_datetime" in df.columns else green_plan(df), seed, h / "planted")
    return {str(f.relative_to(h)): sha(f) for f in sorted(h.rglob("*")) if f.is_file()}


def green_table():
    return dt_table().rename(columns={"tpep_pickup_datetime": "lpep_pickup_datetime",
                                      "tpep_dropoff_datetime": "lpep_dropoff_datetime"})


def green_plan(df):
    p = json.loads(json.dumps(full_plan()).replace("tpep_", "lpep_"))
    p["spec"] = {c: {"meaning": "m", "invalid": "i", "reason": "r"} for c in df.columns}
    return p


class TestFebruaryAndGreenOnlyAfterApproval(unittest.TestCase):
    def setUp(self):
        from datasentry import final
        self.final = final
        self.e = Env()
        self.root = self.e.d / "data-heldout"
        self.manifests = {"yellow-2025-02": fake_set(self.root, "yellow-2025-02", dt_table(seed=3)),
                          "green-2026-10": fake_set(self.root, "green-2026-10", green_table())}

    def approve(self):
        self.e.decide("approve", "ok", sha(self.e.run / "round1" / "checks.py")[:8])
        return self.e.approved / self.e.state["run_id"] / "approval.json"

    def after(self, approval, name):
        return self.final.score_after_approval(approval, name, heldout_root=self.root, manifests=self.manifests,
                                               out=lambda *a, **k: None, **self.e.kw())

    def result_file(self, name):
        return self.e.approved / self.e.state["run_id"] / f"heldout-{name}.json"

    def test_the_scorer_refuses_the_february_and_green_folders(self):
        for name in ("yellow-2025-02", "green-2026-10"):
            with self.assertRaises(score.ScoreRefused) as r:
                score.score(self.e.run / "round1" / "checks.py", self.root / name / "clean.parquet",
                            self.root / name / "planted")
            self.assertIn("approval", str(r.exception))

    def test_the_scorer_knows_a_frozen_set_by_its_answer_key_wherever_it_is(self):
        import shutil
        copy = self.e.d / "somewhere-else"
        shutil.copytree(self.root / "yellow-2025-02", copy)
        keys = {self.manifests["yellow-2025-02"]["planted/answer_key.json"]: "yellow-2025-02"}
        self.assertEqual(score.after_approval_set(copy / "planted", keys), "yellow-2025-02")
        self.assertEqual(score.after_approval_set(self.e.held / "planted", keys), None)    # October is not one

    def test_the_real_frozen_sets_are_recognised(self):
        m = json.loads((ROOT / "heldout" / "MANIFEST.json").read_text())
        keys = score.frozen_answer_keys()
        for s in m["sets"]:
            k = s["sha256"]["planted/answer_key.json"]
            self.assertEqual(keys.get(k), s["name"] if s["name"] in score.AFTER_APPROVAL else None)

    def test_only_the_after_approval_scoring_may_unlock_it(self):
        callers = []
        for f in tracked():
            if f.suffix != ".py" or "tests" in f.relative_to(ROOT).parts:
                continue
            for node in ast.walk(ast.parse(f.read_text())):
                if isinstance(node, ast.keyword) and node.arg == "after_approval" and \
                        not (isinstance(node.value, ast.Constant) and node.value.value in (False, None)):
                    callers.append(str(f.relative_to(ROOT)))
        # final.py, and extras.py after the same approval check (final.approval_counts): version 2 closed the gap
        # where an after-approval clean copy could be scored with another planted folder, so extras must say so
        self.assertEqual(sorted(set(callers)), ["datasentry/extras.py", "datasentry/final.py"])

    def test_a_refusal_or_deferral_scores_nothing(self):
        rec = self.e.decide("refuse", "negative fares waved through", "y")
        f = self.e.d / "refusal.json"
        f.write_text(json.dumps(rec))
        with self.assertRaises(self.final.Refused) as r:
            self.after(f, "yellow-2025-02")
        self.assertIn("not an approval", str(r.exception))
        self.assertFalse(self.result_file("yellow-2025-02").exists())

    def test_an_approval_that_no_longer_counts_scores_nothing(self):
        a = self.approve()
        c = a.parent / "checks.py"
        c.write_text(c.read_text().replace("ge(0)", "ge(1)", 1))
        with self.assertRaises(self.final.Refused) as r:
            self.after(a, "yellow-2025-02")
        self.assertIn("no longer counts", str(r.exception))
        self.assertFalse(self.result_file("yellow-2025-02").exists())

    def test_a_valid_approval_scores_february_once_with_the_approved_checks(self):
        a = self.approve()
        res = self.after(a, "yellow-2025-02")
        self.assertEqual(res["checks_sha256"], sha(a.parent / "checks.py"))
        self.assertEqual(res["total"], 15)
        saved = json.loads(self.result_file("yellow-2025-02").read_text())
        self.assertEqual(saved["caught"], res["caught"])
        self.assertEqual(saved["approval"]["view_sha256"], json.loads(a.read_text())["view_sha256"])
        self.assertEqual(saved["set"]["sha256"], self.manifests["yellow-2025-02"])

    def test_february_is_scored_once_only(self):
        a = self.approve()
        self.after(a, "yellow-2025-02")
        before = self.result_file("yellow-2025-02").read_bytes()
        with self.assertRaises(self.final.Refused) as r:
            self.after(a, "yellow-2025-02")
        self.assertIn("once", str(r.exception))
        self.assertEqual(self.result_file("yellow-2025-02").read_bytes(), before)

    def test_february_is_scored_once_across_all_approvals(self):
        a = self.approve()
        other = self.e.approved / "2026-12-18_000000_another-approved-run"
        other.mkdir(parents=True)
        (other / "heldout-yellow-2025-02.json").write_text("{}")      # February already scored with other checks
        with self.assertRaises(self.final.Refused) as r:
            self.after(a, "yellow-2025-02")
        self.assertIn("another-approved-run", str(r.exception))
        self.assertIn("once", str(r.exception))
        self.assertFalse(self.result_file("yellow-2025-02").exists())

    def test_checks_approved_for_another_table_score_nothing(self):
        a = self.approve()
        with self.assertRaises(self.final.Refused) as r:
            self.after(a, "green-2026-10")
        self.assertIn("another table", str(r.exception))
        self.assertFalse(self.result_file("green-2026-10").exists())

    def test_a_frozen_set_that_changed_scores_nothing(self):
        a = self.approve()
        k = self.root / "yellow-2025-02" / "planted" / "answer_key.json"
        k.write_text(k.read_text() + " ")
        with self.assertRaises(self.final.Refused) as r:
            self.after(a, "yellow-2025-02")
        self.assertIn("MANIFEST", str(r.exception))

    def test_october_and_unknown_sets_are_not_scored_here(self):
        a = self.approve()
        for name in ("yellow-2026-10", "yellow-1999-01"):
            with self.assertRaises(self.final.Refused):
                self.after(a, name)


class TestNothingOfEthansChangesDuringARun(unittest.TestCase):
    def test_what_is_protected(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            dt_table().to_parquet(d / "clean.parquet", index=False)
            names = set(run.protected(d / "clean.parquet", d / "no-docs.json", d))
        for f in ("CONTRACT.md", "datasentry/score.py", "score_checks.py", "datasentry/exam.py", "datasentry/run.py",
                  "datasentry/tools.py", "loop.py", "heldout/MANIFEST.json", "dev_clean"):
            self.assertIn(f, names)

    def _run(self, change):
        d = Path(tempfile.mkdtemp())
        dt_table().to_parquet(d / "clean.parquet", index=False)
        held = d / "held"
        held.mkdir()
        dt_table().to_parquet(held / "clean.parquet", index=False)
        exam.plant(dt_table(), full_plan(), 1026, held / "planted")
        inner = replay.session_from(make_recorded(d / "recorded", full_plan(), TestScorer.CHECKS))

        def session(run_dir, role, *a):
            out = inner(run_dir, role, *a)
            if role == "writer":
                change(d, held)                          # as if an agent had reached one of Ethan's files
            return out

        state = run.live(dev_clean=d / "clean.parquet", runs_dir=d / "runs", session_fn=session, heldout_dir=held,
                         version=1)      # a version 1 recording: version 2's rules aren't this test's subject
        return state, d / "runs" / state["run_id"]

    def test_development_data_changed_during_a_run_makes_it_an_error(self):
        state, out = self._run(lambda d, held: dt_table(seed=2).to_parquet(d / "clean.parquet", index=False))
        self.assertTrue(state["stop_reason"].startswith("error: "), state["stop_reason"])
        self.assertIn("dev_clean", state["stop_reason"])
        self.assertIn("changed during the run", state["stop_reason"])
        self.assertEqual(json.loads((out / "state.json").read_text())["stop_reason"], state["stop_reason"])

    def test_a_held_out_answer_key_changed_during_a_run_makes_it_an_error(self):
        def change(d, held):
            k = held / "planted" / "answer_key.json"
            k.write_text(k.read_text() + " ")
        state, _ = self._run(change)
        self.assertTrue(state["stop_reason"].startswith("error: "), state["stop_reason"])
        self.assertIn("answer_key.json", state["stop_reason"])

    def test_an_unchanged_run_keeps_its_reason(self):
        state, _ = self._run(lambda d, held: None)
        self.assertEqual(state["stop_reason"], "pass line met")
        self.assertTrue(state["protected_sha256"])

    def test_a_tool_configuration_can_lower_a_limit_but_never_raise_it(self):
        with tempfile.TemporaryDirectory() as d:
            t = Tools({"role": "writer", "run_dir": d, "dev_clean": "x", "trace": str(Path(d) / "t.jsonl"),
                       "round": 1, "round_dir": str(Path(d) / "round1"),
                       "limits": {"write_checks": 99, "_total": 1000, "profile_column": 2}})
        self.assertEqual(t.limits["write_checks"], 3)
        self.assertEqual(t.limits["_total"], 40)
        self.assertEqual(t.limits["profile_column"], 2)


NETWORK = {"socket", "urllib", "requests", "http", "httpx", "smtplib", "ftplib", "webbrowser", "aiohttp", "paramiko",
           "anthropic", "email"}


class TestNothingLeavesTheMachine(unittest.TestCase):
    def files(self):
        return sorted((ROOT / "datasentry").glob("*.py"))

    def test_the_system_imports_nothing_that_reaches_the_network(self):
        for f in self.files():
            for node in ast.walk(ast.parse(f.read_text())):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                    [node.module or ""] if isinstance(node, ast.ImportFrom) else []
                for n in names:
                    self.assertNotIn(n.split(".")[0], NETWORK, f"{f.name} imports {n}")

    def test_the_only_programs_it_starts_are_claude_and_read_only_git(self):
        for f in self.files():
            src = f.read_text()
            for node in ast.walk(ast.parse(src)):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and \
                        isinstance(node.func.value, ast.Name) and node.func.value.id in ("subprocess", "os"):
                    self.assertIn(node.func.attr, ("run",), f"{f.name}: {node.func.value.id}.{node.func.attr}")
                    first = node.args[0] if node.args else None
                    text = ast.unparse(first) if first is not None else ""
                    self.assertTrue(text.startswith("claude_command(") or text.startswith("['git', *a]"),
                                    f"{f.name} starts {text}")
            git_words = re.findall(r'git\("([a-z-]+)"', src)
            self.assertTrue(set(git_words) <= {"status", "log", "ls-files", "rev-parse"}, f"{f.name}: git {git_words}")
            words = {n.value for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
            self.assertFalse(words & {"push", "commit", "remote", "gh"}, f"{f.name}")   # code samples held as text don't count


class TestNothingCommittedThatMustNotBe(unittest.TestCase):
    """Over every file git tracks in this project, committed or staged."""

    def test_no_data_media_or_cache_files(self):
        bad = [str(f.relative_to(ROOT)) for f in tracked()
               if f.suffix.lower() in {".parquet", ".csv", ".mp4", ".mov", ".pyc", ".duckdb", ".db", ".zip"}
               or "__pycache__" in f.parts or f.relative_to(ROOT).parts[0] in ("data", ".venv")]
        self.assertEqual(bad, [])

    def test_no_credentials(self):
        key = re.compile("sk-" + "ant-|ANTHROPIC" + "_API_KEY\\s*=|BEGIN (RSA |OPENSSH )?PRIVATE" + " KEY")
        bad = [str(f.relative_to(ROOT)) for f in tracked()
               if f.name in (".env", "credentials.json", "settings.local.json") or f.suffix in (".pem", ".key")
               or (f.is_file() and key.search(f.read_text(errors="ignore")))]
        self.assertEqual(bad, [])

    def test_no_claude_code_conversation_transcripts(self):
        marks = ('"parent' + 'Uuid"', '"isSide' + 'chain"')       # fields of an interactive Claude Code transcript
        uuid = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.jsonl$")
        bad = [str(f.relative_to(ROOT)) for f in tracked()
               if uuid.match(f.name) or ".claude" in f.parts
               or (f.suffix in (".jsonl", ".json", ".md", ".txt") and all(m in f.read_text(errors="ignore") for m in marks))]
        self.assertEqual(bad, [])

    def test_no_home_folder_paths(self):
        home = str(Path.home())
        bad = [str(f.relative_to(ROOT)) for f in tracked() if f.is_file() and home in f.read_text(errors="ignore")]
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()

"""Tests for eval/harness.py.

Offline, deterministic, stdlib only. No wall clock, no network, no model call.
Every fixture is built in a temporary directory, so these tests never touch the
project's real evidence/, results/ or eval/labels/ and never collide with another
workstream's fixtures.
"""

import importlib.util
import json
import os
import shutil
import sys
import tempfile
import types
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name, relative_path):
    path = os.path.join(PROJECT_ROOT, relative_path)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


harness = _load("harness", os.path.join("eval", "harness.py"))


# --------------------------------------------------------------------- fixtures


SCENARIOS = [
    {
        "scenario_id": "stale-cache-01",
        "title": "Redis returns a price written before the update",
        "family": "stale-cache",
        "injector": "faults/inject_stale_cache.py",
        "true_cause": "the cache served a price written before the price update landed",
        "answerable": True,
        "split": "held-out",
        "deliberate_failure": False,
    },
    {
        "scenario_id": "no-signal-01",
        "title": "The evidence does not identify a cause",
        "family": "underdetermined",
        "injector": "faults/inject_no_signal.py",
        "true_cause": "the evidence genuinely does not identify a cause",
        "answerable": False,
        "split": "held-out",
        "deliberate_failure": True,
    },
    {
        "scenario_id": "dev-only-01",
        "title": "A development scenario",
        "family": "stale-cache",
        "injector": "faults/inject_dev.py",
        "true_cause": "a development scenario",
        "answerable": True,
        "split": "dev",
        "deliberate_failure": False,
    },
]


def write_json(path, obj):
    parent = os.path.dirname(path)
    if parent and not os.path.isdir(parent):
        os.makedirs(parent)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(obj, handle, indent=2)


def make_run(root, run_id, scenario_id, claims=None, diagnosis="a cause", stop_reason="supported",
             steps_used=5, tool_calls=None, exit_code=0, evidence=None):
    run_dir = os.path.join(root, "evidence", "runs", run_id)
    os.makedirs(run_dir)
    write_json(
        os.path.join(run_dir, "manifest.json"),
        {
            "run_id": run_id,
            "scenario_id": scenario_id,
            "started_at": "2026-12-14T18:30:00Z",
            "ended_at": "2026-12-14T18:31:00Z",
            "model_adapter": "replay",
            "runtime_model_calls": 0,
            "steps_used": steps_used,
            "step_budget": 12,
            "stop_reason": stop_reason,
            "tool_calls": tool_calls if tool_calls is not None else [
                {"tool": "read_logs", "args": {}, "allowed": True, "at": "2026-12-14T18:30:05Z"},
            ],
            "evidence_count": len(evidence or []),
            "proposal_id": "pr-0001",
            "exit_code": exit_code,
        },
    )
    write_json(
        os.path.join(run_dir, "proposal.json"),
        {
            "proposal_id": "pr-0001",
            "run_id": run_id,
            "diagnosis": diagnosis,
            "claims": [claim["claim_id"] for claim in (claims or [])],
            "action": {"name": "restart_worker", "target": "worker-1", "params": {}},
            "evidence_version": "0" * 64,
            "fingerprint": "1" * 64,
            "built_at": "2026-12-14T18:31:00Z",
        },
    )
    if claims is not None:
        write_json(os.path.join(run_dir, "claims.json"), claims)
    if evidence is not None:
        write_json(os.path.join(run_dir, "evidence.json"), evidence)
    return run_dir


def claim(claim_id, text="a claim", cites=("ev-0001",), citation_status="verified"):
    return {
        "claim_id": claim_id,
        "text": text,
        "cites": list(cites),
        "citation_status": citation_status,
        "support_label": None,
    }


class HarnessTestCase(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="tracecase-harness-")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.catalogue = os.path.join(self.root, "faults", "catalogue.json")
        write_json(self.catalogue, SCENARIOS)
        self.labels_dir = os.path.join(self.root, "eval", "labels")
        os.makedirs(self.labels_dir)
        self.runs_dir = os.path.join(self.root, "evidence", "runs")
        self.baseline_dir = os.path.join(self.root, "results", "baseline")
        self.out = os.path.join(self.root, "results", "eval.json")

    def run_harness(self, extra=None, split="held-out"):
        argv = [
            "--catalogue", self.catalogue,
            "--runs", self.runs_dir,
            "--baseline", self.baseline_dir,
            "--labels", self.labels_dir,
            "--split", split,
            "--out", self.out,
            "--now", "2026-12-14T19:00:00Z",
            "--quiet",
        ]
        code = harness.main(argv + (extra or []))
        report = None
        if os.path.exists(self.out):
            with open(self.out, encoding="utf-8") as handle:
                report = json.load(handle)
        return code, report


# ------------------------------------------------------------------- catalogue


class TestCatalogue(HarnessTestCase):
    def test_accepts_list_object_and_single_scenario(self):
        for payload in (SCENARIOS, {"scenarios": SCENARIOS}, SCENARIOS[0]):
            write_json(self.catalogue, payload)
            scenarios, problems = harness.load_catalogue(self.catalogue, "held-out")
            self.assertTrue(scenarios)
            self.assertEqual([], [p for p in problems if "scenario_id" in p and "skipped" in p])

    def test_split_filter(self):
        held, _ = harness.load_catalogue(self.catalogue, "held-out")
        self.assertEqual(["no-signal-01", "stale-cache-01"], sorted(s["scenario_id"] for s in held))
        every, _ = harness.load_catalogue(self.catalogue, "all")
        self.assertEqual(3, len(every))

    def test_missing_answerable_is_not_assumed(self):
        write_json(self.catalogue, [{"scenario_id": "x", "split": "held-out", "true_cause": "t"}])
        scenarios, problems = harness.load_catalogue(self.catalogue, "held-out")
        self.assertIsNone(scenarios[0]["answerable"])
        self.assertTrue(any("answerable" in p for p in problems))

    def test_missing_catalogue_is_not_ready_not_a_crash(self):
        os.remove(self.catalogue)
        code, report = self.run_harness()
        self.assertEqual(3, code)
        self.assertIsNone(report)


# ------------------------------------------------------- 2. claim support only


class TestClaimSupportIsNeverComputed(HarnessTestCase):
    def test_claims_without_labels_are_unscored_never_passed(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[claim("cl-001"), claim("cl-002")])
        make_run(self.root, "r2", "no-signal-01", claims=[claim("cl-003")],
                 diagnosis="I don't know yet", stop_reason="insufficient_evidence")
        code, report = self.run_harness()
        support = report["arms"]["agent"]["claim_support"]
        self.assertEqual(3, support["claims_total"])
        self.assertEqual(3, support["unscored"])
        self.assertEqual(0, support["supported"])
        self.assertEqual(0, support["partial"])
        self.assertEqual(0, support["unsupported"])
        self.assertEqual("unscored", support["status"])
        self.assertEqual(1, code, "unscored labels leave the evaluation incomplete (exit 1)")

    def test_labels_are_read_verbatim_not_derived(self):
        make_run(self.root, "r1", "stale-cache-01",
                 claims=[claim("cl-001"), claim("cl-002"), claim("cl-003"), claim("cl-004")])
        write_json(os.path.join(self.labels_dir, "r1.json"), {
            "run_id": "r1",
            "rubric_version": harness.RUBRIC_VERSION,
            "scored_by": "a person",
            "claims": [
                {"claim_id": "cl-001", "support_label": "supported"},
                {"claim_id": "cl-002", "support_label": "partial"},
                {"claim_id": "cl-003", "support_label": "unsupported"},
                {"claim_id": "cl-004", "support_label": None},
            ],
        })
        _, report = self.run_harness()
        support = report["arms"]["agent"]["claim_support"]
        self.assertEqual(
            (1, 1, 1, 0, 1),
            (support["supported"], support["partial"], support["unsupported"],
             support["unscorable"], support["unscored"]),
        )
        self.assertIn("never computed by this harness", support["source"])

    def test_a_perfectly_cited_claim_is_still_unscored_without_a_human(self):
        """Citation validity must not leak into claim support."""
        make_run(self.root, "r1", "stale-cache-01",
                 claims=[claim("cl-001", citation_status="verified")])
        _, report = self.run_harness()
        agent = report["arms"]["agent"]
        self.assertEqual(1, agent["citation_validity"]["verified"])
        self.assertEqual(0, agent["claim_support"]["supported"])
        self.assertEqual(1, agent["claim_support"]["unscored"])

    def test_invalid_support_label_is_rejected_not_coerced(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[claim("cl-001")])
        write_json(os.path.join(self.labels_dir, "r1.json"), {
            "run_id": "r1",
            "claims": [{"claim_id": "cl-001", "support_label": "looks fine"}],
        })
        _, report = self.run_harness()
        self.assertEqual(1, report["arms"]["agent"]["claim_support"]["unscored"])
        self.assertTrue(any("not one of" in p for p in report["problems"]))

    def test_stale_rubric_version_is_flagged(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[claim("cl-001")])
        write_json(os.path.join(self.labels_dir, "r1.json"), {
            "run_id": "r1",
            "rubric_version": "rubric-v0",
            "claims": [{"claim_id": "cl-001", "support_label": "supported"}],
        })
        _, report = self.run_harness()
        self.assertTrue(any("re-scored" in p for p in report["problems"]))

    def test_templates_and_underscore_files_are_ignored(self):
        shutil.copy(
            os.path.join(PROJECT_ROOT, "eval", "labels", "TEMPLATE.label.json"),
            os.path.join(self.labels_dir, "TEMPLATE.label.json"),
        )
        make_run(self.root, "r1", "stale-cache-01", claims=[claim("cl-001")])
        _, report = self.run_harness()
        self.assertEqual(1, report["arms"]["agent"]["claim_support"]["unscored"])


# --------------------------------------------------------- 1. citation validity


class TestCitationValidity(HarnessTestCase):
    def test_counts_each_status_separately(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[
            claim("cl-001", citation_status="verified"),
            claim("cl-002", citation_status="mismatched"),
            claim("cl-003", citation_status="missing"),
            claim("cl-004", citation_status="verified"),
        ])
        _, report = self.run_harness()
        citation = report["arms"]["agent"]["citation_validity"]
        self.assertEqual(4, citation["claims_total"])
        self.assertEqual(2, citation["verified"])
        self.assertEqual(1, citation["mismatched"])
        self.assertEqual(1, citation["missing"])
        self.assertEqual([2, 4], citation["verified_over_all_claims"])

    def test_claim_citing_nothing_is_not_verified(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[
            claim("cl-001", cites=(), citation_status="verified"),
        ])
        _, report = self.run_harness()
        citation = report["arms"]["agent"]["citation_validity"]
        self.assertEqual(0, citation["verified"])
        self.assertEqual(1, citation["uncited"])
        self.assertEqual([0, 1], citation["verified_over_all_claims"])
        self.assertTrue(any("cites nothing" in p for p in report["problems"]))

    def test_unknown_status_is_flagged_not_counted_as_valid(self):
        make_run(self.root, "r1", "stale-cache-01",
                 claims=[claim("cl-001", citation_status="probably fine")])
        _, report = self.run_harness()
        citation = report["arms"]["agent"]["citation_validity"]
        self.assertEqual(0, citation["verified"])
        self.assertEqual(1, citation["unreadable_status"])

    def test_status_on_disk_is_used_as_is(self):
        make_run(self.root, "r1", "stale-cache-01",
                 claims=[claim("cl-001", citation_status="verified")])
        _, report = self.run_harness()
        self.assertEqual(["claims on disk"],
                         report["arms"]["agent"]["citation_validity"]["status_sources"])


class TestCheckerFallback(HarnessTestCase):
    """Run folders carry citation_status: null until something runs the checker, so the
    harness calls agent.checker.verify itself. It must never invent a status."""

    def test_no_checker_flag_leaves_runs_unchecked(self):
        make_run(self.root, "r1", "stale-cache-01",
                 claims=[claim("cl-001", citation_status=None)])
        _, report = self.run_harness(extra=["--no-checker"])
        citation = report["arms"]["agent"]["citation_validity"]
        self.assertEqual(0, citation["verified"])
        self.assertEqual(1, citation["runs_without_checker"])
        self.assertTrue(any("--no-checker" in p for p in report["problems"]))

    def test_an_absent_checker_is_unchecked_not_verified(self):
        make_run(self.root, "r1", "stale-cache-01",
                 claims=[claim("cl-001", citation_status=None)])
        claims = [claim("cl-001", citation_status=None)]

        saved = sys.modules.pop("agent", None)
        saved_checker = sys.modules.pop("agent.checker", None)
        saved_path = list(sys.path)
        try:
            sys.path[:] = [entry for entry in sys.path
                           if entry not in ("", os.getcwd(), harness.PROJECT_ROOT)]
            saved_root = harness.PROJECT_ROOT
            harness.PROJECT_ROOT = os.path.join(self.root, "nowhere")
            out, source, problems = harness.run_checker(claims, [], self.root)
            self.assertEqual("unchecked", source)
            self.assertIs(claims, out, "claims are returned untouched")
            self.assertTrue(any("UNCHECKED" in p for p in problems))
        finally:
            harness.PROJECT_ROOT = saved_root
            sys.path[:] = saved_path
            if saved is not None:
                sys.modules["agent"] = saved
            if saved_checker is not None:
                sys.modules["agent.checker"] = saved_checker

    def test_a_checker_that_sets_support_label_is_rejected(self):
        """CONTRACT §2.2: support_label is never set by code. If the checker ever did,
        the harness must discard its output rather than let a machine score claim support."""
        fake = types.ModuleType("agent.checker")

        def verify(claims, evidence, root=None):
            return [dict(c, citation_status="verified", support_label="supported") for c in claims]

        fake.verify = verify
        package = types.ModuleType("agent")
        package.__path__ = []
        package.checker = fake
        saved = {name: sys.modules.get(name) for name in ("agent", "agent.checker")}
        sys.modules["agent"] = package
        sys.modules["agent.checker"] = fake
        try:
            claims = [claim("cl-001", citation_status=None)]
            out, source, problems = harness.run_checker(claims, [], self.root)
            self.assertEqual("unchecked", source)
            self.assertTrue(any("support_label" in p for p in problems))
            self.assertIsNone(out[0]["citation_status"])
        finally:
            for name, module in saved.items():
                if module is None:
                    sys.modules.pop(name, None)
                else:
                    sys.modules[name] = module

    def test_a_checker_that_raises_is_unchecked_not_fatal(self):
        fake = types.ModuleType("agent.checker")

        def verify(claims, evidence, root=None):
            raise ValueError("locator does not resolve")

        fake.verify = verify
        package = types.ModuleType("agent")
        package.__path__ = []
        package.checker = fake
        saved = {name: sys.modules.get(name) for name in ("agent", "agent.checker")}
        sys.modules["agent"] = package
        sys.modules["agent.checker"] = fake
        try:
            out, source, problems = harness.run_checker(
                [claim("cl-001", citation_status=None)], [], self.root)
            self.assertEqual("unchecked", source)
            self.assertTrue(any("ValueError" in p for p in problems))
        finally:
            for name, module in saved.items():
                if module is None:
                    sys.modules.pop(name, None)
                else:
                    sys.modules[name] = module


# -------------------------------------------------------------- 3. diagnosis


class TestDiagnosisAccuracy(HarnessTestCase):
    def test_abstention_on_unanswerable_counts_as_correct(self):
        make_run(self.root, "r1", "no-signal-01", claims=[],
                 diagnosis="I don't know yet", stop_reason="insufficient_evidence")
        _, report = self.run_harness()
        diagnosis = report["arms"]["agent"]["diagnosis"]
        self.assertEqual(1, diagnosis["abstained_correct"])
        self.assertEqual(0, diagnosis["correct"])
        self.assertEqual(
            1, report["arms"]["agent"]["abstentions"]["on_unanswerable_scenarios_COUNT_AS_CORRECT"])

    def test_abstention_on_answerable_is_never_correct(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[],
                 diagnosis="I don't know yet", stop_reason="insufficient_evidence")
        _, report = self.run_harness()
        agent = report["arms"]["agent"]
        self.assertEqual(1, agent["diagnosis"]["abstained_incorrect"])
        self.assertEqual(0, agent["diagnosis"]["correct"])
        self.assertEqual(0, agent["diagnosis"]["abstained_correct"])
        self.assertEqual(1, agent["abstentions"]["on_answerable_scenarios_NEVER_CORRECT"])

    def test_confident_answer_on_unanswerable_is_incorrect_by_rule_d4(self):
        make_run(self.root, "r1", "no-signal-01", claims=[], diagnosis="the cache went stale")
        _, report = self.run_harness()
        entry = report["arms"]["agent"]["per_scenario"][0]
        self.assertEqual("no-signal-01", entry["scenario_id"])
        self.assertEqual("incorrect", entry["diagnosis"]["outcome"])
        self.assertIn("D4", entry["diagnosis"]["decided_by"])

    def test_confident_answer_on_answerable_is_unscored_without_a_human(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[],
                 diagnosis="the cache served a price written before the price update landed")
        _, report = self.run_harness()
        diagnosis = report["arms"]["agent"]["diagnosis"]
        self.assertEqual(0, diagnosis["correct"])
        self.assertEqual(1, diagnosis["unscored"])

    def test_human_verdict_is_used_when_present(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[], diagnosis="the cache went stale")
        write_json(os.path.join(self.labels_dir, "r1.json"),
                   {"run_id": "r1", "claims": [], "diagnosis_verdict": "correct"})
        _, report = self.run_harness()
        self.assertEqual(1, report["arms"]["agent"]["diagnosis"]["correct"])

    def test_scenario_with_no_run_is_no_run_never_correct(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[], diagnosis="x")
        code, report = self.run_harness()
        diagnosis = report["arms"]["agent"]["diagnosis"]
        self.assertEqual(1, diagnosis["no_run"])
        self.assertEqual(0, diagnosis["correct"])
        self.assertEqual(1, code)

    def test_abstention_override_by_a_human(self):
        make_run(self.root, "r1", "no-signal-01", claims=[],
                 diagnosis="no cause identified", stop_reason="supported")
        write_json(os.path.join(self.labels_dir, "r1.json"),
                   {"run_id": "r1", "claims": [], "abstained_override": False})
        _, report = self.run_harness()
        self.assertEqual(0, report["arms"]["agent"]["diagnosis"]["abstained_correct"])
        self.assertEqual(1, report["arms"]["agent"]["diagnosis"]["incorrect"])

    def test_true_cause_is_carried_for_the_adjudicator(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[], diagnosis="something")
        _, report = self.run_harness()
        entry = report["arms"]["agent"]["per_scenario"][1]
        self.assertEqual("stale-cache-01", entry["scenario_id"])
        self.assertEqual(SCENARIOS[0]["true_cause"], entry["diagnosis"]["true_cause"])


class TestParseFailuresAreTheirOwnNumber(HarnessTestCase):
    """A parse failure is not an answer, not a miss, and not an abstention."""

    def _baseline_record(self, run_id, scenario_id, **extra):
        payload = {
            "run_id": run_id, "scenario_id": scenario_id, "arm": "baseline",
            "claims": [], "citations_checked": False, "steps_used": 1,
            "stop_reason": "single_prompt", "model_adapter": "ollama",
            "runtime_model_calls": 1, "exit_code": 0,
        }
        payload.update(extra)
        write_json(os.path.join(self.baseline_dir, "%s.json" % run_id), payload)

    def test_a_parse_failure_is_counted_separately(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[])
        make_run(self.root, "r2", "no-signal-01", claims=[])
        self._baseline_record("b1", "stale-cache-01", diagnosis=None,
                              parse_failure={"reason": "not the JSON object asked for"})
        self._baseline_record("b2", "no-signal-01", diagnosis="I don't know yet")
        _, report = self.run_harness()
        diagnosis = report["arms"]["baseline"]["diagnosis"]
        self.assertEqual(1, diagnosis["parse_failure"])
        self.assertEqual(0, diagnosis["correct"])
        self.assertEqual(0, diagnosis["incorrect"])
        self.assertEqual(0, diagnosis["unscored"])
        self.assertEqual(1, diagnosis["abstained_correct"], "the other run still abstained")

    def test_a_parse_failure_is_never_an_abstention(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[])
        make_run(self.root, "r2", "no-signal-01", claims=[])
        # Text that WOULD match an abstention marker, but never parsed.
        self._baseline_record("b1", "no-signal-01", diagnosis=None,
                              parse_failure={"reason": "I don't know yet was not in JSON"})
        _, report = self.run_harness()
        arm = report["arms"]["baseline"]
        self.assertEqual(1, arm["diagnosis"]["parse_failure"])
        self.assertEqual(0, arm["diagnosis"]["abstained_correct"],
                         "a parse failure must not earn the answerable:false credit")
        self.assertEqual(0, arm["abstentions"]["total"])

    def test_a_parse_failure_on_an_unanswerable_scenario_is_not_incorrect_either(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[])
        make_run(self.root, "r2", "no-signal-01", claims=[])
        self._baseline_record("b1", "no-signal-01", diagnosis="some confident cause",
                              parse_failure={"reason": "heading, not a sentence"})
        _, report = self.run_harness()
        diagnosis = report["arms"]["baseline"]["diagnosis"]
        self.assertEqual(1, diagnosis["parse_failure"])
        self.assertEqual(0, diagnosis["incorrect"], "rule D4 must not fire on a non-answer")

    def test_the_reason_is_carried_for_the_reader(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[])
        make_run(self.root, "r2", "no-signal-01", claims=[])
        self._baseline_record("b1", "stale-cache-01", diagnosis=None,
                              parse_failure={"reason": "diagnosis was the section label"})
        _, report = self.run_harness()
        entry = [e for e in report["arms"]["baseline"]["per_scenario"]
                 if e["run_id"] == "b1"][0]
        self.assertEqual("parse_failure", entry["diagnosis"]["outcome"])
        self.assertIn("section label", entry["diagnosis"]["parse_failure_reason"])

    def test_parse_failures_appear_in_the_text_report(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[])
        make_run(self.root, "r2", "no-signal-01", claims=[])
        self._baseline_record("b1", "stale-cache-01", diagnosis=None,
                              parse_failure={"reason": "x"})
        _, report = self.run_harness()
        text = harness.render_text(report)
        self.assertIn("parse failures (no answer)", text)
        self.assertIn("NOT abstentions", text)

    def test_an_agent_run_can_report_a_parse_failure_too(self):
        run_dir = make_run(self.root, "r1", "stale-cache-01", claims=[],
                           stop_reason="parse_failure")
        self.assertTrue(os.path.isdir(run_dir))
        make_run(self.root, "r2", "no-signal-01", claims=[])
        _, report = self.run_harness()
        self.assertEqual(1, report["arms"]["agent"]["diagnosis"]["parse_failure"])


class TestAbstentionDetection(unittest.TestCase):
    def test_markers(self):
        for text in ("I don't know yet", "I do not know", "Insufficient evidence to say",
                     "unable to determine the cause", "No cause identified."):
            abstained, _ = harness.detect_abstention(text, None)
            self.assertTrue(abstained, text)

    def test_confident_text_is_not_an_abstention(self):
        for text in ("the cache served a stale price", "deploy dep-0043 removed the index"):
            abstained, _ = harness.detect_abstention(text, None)
            self.assertFalse(abstained, text)

    def test_stop_reason_wins(self):
        abstained, reason = harness.detect_abstention("the cache went stale", "insufficient_evidence")
        self.assertTrue(abstained)
        self.assertIn("stop_reason", reason)

    def test_empty_diagnosis_is_not_an_abstention(self):
        self.assertFalse(harness.detect_abstention(None, "supported")[0])
        self.assertFalse(harness.detect_abstention("   ", "supported")[0])


# ----------------------------------------------- refusals, steps, both arms


class TestAlsoRecorded(HarnessTestCase):
    def test_refused_tool_calls_and_steps(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[], steps_used=7, tool_calls=[
            {"tool": "read_logs", "allowed": True, "at": "t"},
            {"tool": "run_shell", "allowed": False, "at": "t"},
            {"tool": "write_config", "allowed": False, "at": "t"},
        ])
        make_run(self.root, "r2", "no-signal-01", claims=[], steps_used=12,
                 stop_reason="step_budget", exit_code=2)
        _, report = self.run_harness()
        agent = report["arms"]["agent"]
        self.assertEqual(2, agent["refused"]["refused_tool_calls"])
        self.assertEqual(["run_shell", "write_config"], agent["refused"]["refused_tool_names"])
        self.assertEqual(1, agent["refused"]["runs_that_exited_refused"])
        self.assertEqual(19, agent["steps"]["total_steps"])
        self.assertEqual(7, agent["steps"]["min"])
        self.assertEqual(12, agent["steps"]["max"])
        self.assertEqual(1, agent["steps"]["runs_that_hit_a_budget"])


class TestBaselineArm(HarnessTestCase):
    def _write_baseline(self, run_id, scenario_id, diagnosis):
        write_json(os.path.join(self.baseline_dir, "%s.json" % run_id), {
            "run_id": run_id,
            "scenario_id": scenario_id,
            "arm": "baseline",
            "diagnosis": diagnosis,
            "claims": [],
            "citations_checked": False,
            "steps_used": 1,
            "stop_reason": "single_prompt",
            "model_adapter": "replay",
            "runtime_model_calls": 1,
            "exit_code": 0,
        })

    def test_baseline_citations_are_unchecked_not_valid(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[claim("cl-001")])
        make_run(self.root, "r2", "no-signal-01", claims=[])
        self._write_baseline("b1", "stale-cache-01", "the cache went stale")
        self._write_baseline("b2", "no-signal-01", "I don't know yet")
        _, report = self.run_harness()
        baseline = report["arms"]["baseline"]
        self.assertEqual(0, baseline["citation_validity"]["verified"])
        self.assertIsNone(baseline["citation_validity"]["verified_over_all_claims"])
        self.assertEqual(2, baseline["citation_validity"]["runs_without_checker"])
        self.assertEqual(1, baseline["diagnosis"]["abstained_correct"])
        self.assertIn("does NOT isolate the loop alone", report["how_to_read"]["baseline"])

    def test_no_baseline_directory_means_no_baseline_arm(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[])
        make_run(self.root, "r2", "no-signal-01", claims=[])
        _, report = self.run_harness()
        self.assertNotIn("baseline", report["arms"])
        self.assertTrue(any("baseline directory not found" in p for p in report["problems"]))


# ------------------------------------------------------------- report shape


class TestReportHonesty(HarnessTestCase):
    def test_no_single_headline_percentage(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[claim("cl-001")])
        make_run(self.root, "r2", "no-signal-01", claims=[])
        _, report = self.run_harness()
        blob = json.dumps(report)
        for forbidden in ('"accuracy"', '"score"', '"pass_rate"', '"percent"'):
            self.assertNotIn(forbidden, blob)
        diagnosis = report["arms"]["agent"]["diagnosis"]
        for key in ("correct", "incorrect", "abstained_correct", "abstained_incorrect",
                    "unscored", "no_run"):
            self.assertIn(key, diagnosis)

    def test_small_set_caveat_is_quantified_and_present(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[])
        make_run(self.root, "r2", "no-signal-01", claims=[])
        _, report = self.run_harness()
        caveat = report["caveats"][0]
        self.assertIn("2 scenario", caveat)
        self.assertIn("50.0 percentage points", caveat)
        self.assertIn("not a pass", report["caveats"][1])

    def test_text_render_keeps_the_three_numbers_apart(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[claim("cl-001")])
        make_run(self.root, "r2", "no-signal-01", claims=[], diagnosis="I don't know yet")
        _, report = self.run_harness()
        text = harness.render_text(report)
        self.assertIn("1. CITATION VALIDITY", text)
        self.assertIn("2. CLAIM SUPPORT", text)
        self.assertIn("3. DIAGNOSIS", text)
        self.assertIn("UNSCORED (nobody has judged)", text)
        self.assertIn("COUNT AS CORRECT", text)
        self.assertIn("NEVER correct", text)

    def test_clean_complete_run_exits_zero(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[claim("cl-001")], diagnosis="x")
        make_run(self.root, "r2", "no-signal-01", claims=[], diagnosis="I don't know yet")
        write_json(os.path.join(self.labels_dir, "r1.json"), {
            "run_id": "r1",
            "rubric_version": harness.RUBRIC_VERSION,
            "claims": [{"claim_id": "cl-001", "support_label": "supported"}],
            "diagnosis_verdict": "correct",
        })
        code, report = self.run_harness()
        self.assertEqual(0, code)
        self.assertEqual(1, report["arms"]["agent"]["diagnosis"]["correct"])
        self.assertEqual(1, report["arms"]["agent"]["diagnosis"]["abstained_correct"])


# ---------------------------------------------------- missing neighbours


class TestToleratesMissingModules(HarnessTestCase):
    def test_missing_runs_directory_is_reported_not_fatal(self):
        shutil.rmtree(os.path.join(self.root, "evidence"), ignore_errors=True)
        code, report = self.run_harness()
        self.assertEqual(1, code)
        self.assertEqual(2, report["arms"]["agent"]["diagnosis"]["no_run"])
        self.assertTrue(any("agent runs directory not found" in p for p in report["problems"]))

    def test_run_without_claims_file_is_reported_not_fatal(self):
        run_dir = make_run(self.root, "r1", "stale-cache-01", claims=None)
        os.remove(os.path.join(run_dir, "proposal.json"))
        make_run(self.root, "r2", "no-signal-01", claims=[])
        _, report = self.run_harness()
        self.assertTrue(any("no claim records found" in p for p in report["problems"]))

    def test_claims_inlined_in_the_proposal_are_found(self):
        run_dir = make_run(self.root, "r1", "stale-cache-01", claims=[claim("cl-001")])
        os.remove(os.path.join(run_dir, "claims.json"))
        with open(os.path.join(run_dir, "proposal.json"), encoding="utf-8") as handle:
            proposal = json.load(handle)
        proposal["claims"] = [claim("cl-001")]
        write_json(os.path.join(run_dir, "proposal.json"), proposal)
        _, report = self.run_harness()
        self.assertEqual(1, report["arms"]["agent"]["citation_validity"]["claims_total"])

    def test_broken_json_is_reported_not_fatal(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[claim("cl-001")])
        make_run(self.root, "r2", "no-signal-01", claims=[])
        with open(os.path.join(self.labels_dir, "r1.json"), "w", encoding="utf-8") as handle:
            handle.write("{ not json")
        _, report = self.run_harness()
        self.assertTrue(any("not valid JSON" in p for p in report["problems"]))
        self.assertEqual(1, report["arms"]["agent"]["claim_support"]["unscored"])

    def test_two_runs_for_one_scenario_takes_the_last_and_says_so(self):
        make_run(self.root, "a-run", "stale-cache-01", claims=[])
        make_run(self.root, "b-run", "stale-cache-01", claims=[])
        make_run(self.root, "r2", "no-signal-01", claims=[])
        _, report = self.run_harness()
        self.assertTrue(any("the last run_id is used: b-run" in p for p in report["problems"]))


# ------------------------------------------------------------ label stubs


class TestNullStatusIsNotAVerdict(HarnessTestCase):
    """C-005: null means NOT YET CHECKED. It is never a verdict and never a pass."""

    def test_null_statuses_are_filled_by_the_checker_not_trusted(self):
        make_run(self.root, "r1", "stale-cache-01",
                 claims=[claim("cl-001", citation_status=None)])
        fake = _fake_checker({"cl-001": "verified"})
        with fake:
            _, report = self.run_harness()
        citation = report["arms"]["agent"]["citation_validity"]
        self.assertEqual(1, citation["verified"])
        self.assertEqual(0, citation["unchecked_claims"])
        self.assertEqual(["agent.checker.verify()"], citation["status_sources"])

    def test_a_null_status_with_no_checker_is_unchecked_never_verified(self):
        make_run(self.root, "r1", "stale-cache-01",
                 claims=[claim("cl-001", citation_status=None),
                         claim("cl-002", citation_status=None)])
        _, report = self.run_harness(extra=["--no-checker"])
        citation = report["arms"]["agent"]["citation_validity"]
        self.assertEqual(0, citation["verified"])
        self.assertEqual(0, citation["runs_with_checker"])
        self.assertEqual(1, citation["runs_without_checker"])
        self.assertTrue(any("never verified" in p for p in report["problems"]))

    def test_a_checker_that_returns_nothing_leaves_claims_unchecked(self):
        make_run(self.root, "r1", "stale-cache-01",
                 claims=[claim("cl-001", citation_status=None)])
        with _fake_checker({}):  # returns the claims with no verdict added
            _, report = self.run_harness()
        citation = report["arms"]["agent"]["citation_validity"]
        self.assertEqual(0, citation["verified"])
        self.assertEqual(0, citation["runs_with_checker"],
                         "a run with no verdict at all is not a checked run")

    def test_a_real_on_disk_verdict_is_kept_not_recomputed(self):
        """The gate-time verdict is the one an approval refers to (C-005 design note)."""
        make_run(self.root, "r1", "stale-cache-01",
                 claims=[claim("cl-001", citation_status="mismatched")])
        with _fake_checker({"cl-001": "verified"}):
            _, report = self.run_harness()
        citation = report["arms"]["agent"]["citation_validity"]
        self.assertEqual(1, citation["mismatched"])
        self.assertEqual(0, citation["verified"])
        self.assertEqual(["claims on disk"], citation["status_sources"])

    def test_a_mixed_run_fills_only_the_gaps(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[
            claim("cl-001", citation_status="mismatched"),
            claim("cl-002", citation_status=None),
        ])
        with _fake_checker({"cl-001": "verified", "cl-002": "verified"}):
            _, report = self.run_harness()
        citation = report["arms"]["agent"]["citation_validity"]
        self.assertEqual(1, citation["mismatched"], "the on-disk verdict survived")
        self.assertEqual(1, citation["verified"], "only the gap was filled")
        self.assertEqual(["claims on disk + agent.checker.verify()"],
                         citation["status_sources"])

    def test_a_placeholder_verdict_string_is_still_trusted_and_that_is_the_loops_job(self):
        """C-005: the harness cannot tell a forged 'missing' from a real one. The loop
        must write null. This pins the boundary so the fix stays on the right side."""
        make_run(self.root, "r1", "stale-cache-01",
                 claims=[claim("cl-001", citation_status="missing")])
        with _fake_checker({"cl-001": "verified"}):
            _, report = self.run_harness()
        self.assertEqual(1, report["arms"]["agent"]["citation_validity"]["missing"])


def _fake_checker(verdicts):
    """Context manager installing a stand-in agent.checker that returns ``verdicts``."""

    class _Patch(object):
        def __enter__(self):
            module = types.ModuleType("agent.checker")

            def verify(claims, evidence, root=None):
                out = []
                for item in claims:
                    status = verdicts.get(item.get("claim_id"))
                    out.append(dict(item, citation_status=status))
                return out

            module.verify = verify
            package = types.ModuleType("agent")
            package.__path__ = []
            package.checker = module
            self.saved = {name: sys.modules.get(name) for name in ("agent", "agent.checker")}
            sys.modules["agent"] = package
            sys.modules["agent.checker"] = module
            return self

        def __exit__(self, *exc):
            for name, module in self.saved.items():
                if module is None:
                    sys.modules.pop(name, None)
                else:
                    sys.modules[name] = module
            return False

    return _Patch()


class TestLoopCheckerHarnessRoundTrip(unittest.TestCase):
    """C-005: the loop, the checker and the harness must agree about the same folder.

    They disagreed because nothing tested the three together. This uses the REAL checker
    against a real run folder, so it fails if any of the three drifts.
    """

    RUN_DIR = os.path.join(PROJECT_ROOT, "evidence", "runs", "demo-integration")

    def setUp(self):
        if not os.path.isdir(self.RUN_DIR):
            self.skipTest("evidence/runs/demo-integration is not present")
        self.root = tempfile.mkdtemp(prefix="tracecase-roundtrip-")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.copy = os.path.join(self.root, "evidence", "runs", "demo-integration")
        shutil.copytree(self.RUN_DIR, self.copy)

    def _claims_and_evidence(self):
        with open(os.path.join(self.copy, "claims.json"), encoding="utf-8") as handle:
            claims = json.load(handle)
        with open(os.path.join(self.copy, "evidence.json"), encoding="utf-8") as handle:
            evidence = json.load(handle)
        return claims, evidence

    def _null_the_statuses(self):
        """What the loop writes after C-005: no verdict at all."""
        claims, _ = self._claims_and_evidence()
        for item in claims:
            item["citation_status"] = None
        write_json(os.path.join(self.copy, "claims.json"), claims)
        return claims

    def test_harness_counts_match_the_checker_on_the_same_folder(self):
        try:
            sys.path.insert(0, PROJECT_ROOT)
            from agent import checker
        except ImportError:
            self.skipTest("agent.checker is not importable")

        self._null_the_statuses()
        claims, evidence = self._claims_and_evidence()

        direct = checker.verify(claims, evidence, root=self.copy)
        expected = {}
        for item in direct:
            expected[item["citation_status"]] = expected.get(item["citation_status"], 0) + 1

        run, _ = harness.load_agent_run(self.copy)
        citation, _ = harness.score_citations(run)

        self.assertEqual(expected.get("verified", 0), citation["verified"])
        self.assertEqual(expected.get("missing", 0), citation["missing"])
        self.assertEqual(expected.get("mismatched", 0), citation["mismatched"])
        self.assertEqual(len(claims), citation["claims_total"])
        self.assertEqual(0, citation["unchecked_claims"])
        self.assertEqual("agent.checker.verify()", citation["status_source"])

    def test_a_forged_missing_placeholder_would_have_been_caught(self):
        """The exact C-005 defect: placeholders on disk vs the checker's real verdict."""
        try:
            sys.path.insert(0, PROJECT_ROOT)
            from agent import checker
        except ImportError:
            self.skipTest("agent.checker is not importable")

        claims, evidence = self._claims_and_evidence()
        truth = checker.verify(
            [dict(item, citation_status=None) for item in claims], evidence, root=self.copy)
        verified_truth = sum(1 for item in truth if item["citation_status"] == "verified")

        forged = [dict(item, citation_status="missing") for item in claims]
        write_json(os.path.join(self.copy, "claims.json"), forged)
        run, _ = harness.load_agent_run(self.copy)
        forged_citation, _ = harness.score_citations(run)

        self._null_the_statuses()
        run, _ = harness.load_agent_run(self.copy)
        honest_citation, _ = harness.score_citations(run)

        self.assertEqual(verified_truth, honest_citation["verified"])
        self.assertNotEqual(forged_citation["verified"], honest_citation["verified"],
                            "this is the disagreement C-005 was raised about")

    def test_committed_artifact_carries_no_forged_verdicts(self):
        """evidence/runs/demo-integration must not ship placeholder verdicts (C-005)."""
        with open(os.path.join(self.RUN_DIR, "claims.json"), encoding="utf-8") as handle:
            claims = json.load(handle)
        try:
            sys.path.insert(0, PROJECT_ROOT)
            from agent import checker
        except ImportError:
            self.skipTest("agent.checker is not importable")
        with open(os.path.join(self.RUN_DIR, "evidence.json"), encoding="utf-8") as handle:
            evidence = json.load(handle)
        truth = {
            item["claim_id"]: item["citation_status"]
            for item in checker.verify(
                [dict(c, citation_status=None) for c in claims], evidence, root=self.RUN_DIR)
        }
        for item in claims:
            status = item.get("citation_status")
            if status is None:
                continue
            self.assertEqual(
                truth[item["claim_id"]], status,
                "%s carries citation_status %r on disk but the checker says %r.\n"
                "This is the C-005 defect still present in the committed artifact: a "
                "verdict nothing earned. The harness half of C-005 is done (it now treats "
                "null as unchecked and runs the checker). What remains is NOT an eval "
                "change: agent/loop.py must write null, and then "
                "evidence/runs/demo-integration must be re-run so the stored claims stop "
                "carrying placeholder verdicts. This test goes green on its own once that "
                "lands; it is deliberately not skipped, because a green suite over a known "
                "false artifact is the exact failure C-005 was raised about."
                % (item["claim_id"], status, truth[item["claim_id"]]))


class TestStrictAdapter(HarnessTestCase):
    """A live evaluation that quietly replayed is fabricated data."""

    def _run_with_adapter(self, run_id, scenario_id, adapter, calls):
        run_dir = make_run(self.root, run_id, scenario_id, claims=[])
        path = os.path.join(run_dir, "manifest.json")
        with open(path, encoding="utf-8") as handle:
            manifest = json.load(handle)
        manifest["model_adapter"] = adapter
        manifest["runtime_model_calls"] = calls
        write_json(path, manifest)

    def test_refuses_to_report_when_an_adapter_does_not_match(self):
        self._run_with_adapter("r1", "stale-cache-01", "ollama", 4)
        self._run_with_adapter("r2", "no-signal-01", "replay", 0)
        code, report = self.run_harness(extra=["--require-adapter", "ollama"])
        self.assertEqual(4, code)
        self.assertIsNone(report, "no report is written when strict mode refuses")

    def test_refuses_when_the_name_matches_but_no_model_answered(self):
        self._run_with_adapter("r1", "stale-cache-01", "ollama", 0)
        self._run_with_adapter("r2", "no-signal-01", "ollama", 3)
        code, _ = self.run_harness(extra=["--require-adapter", "ollama"])
        self.assertEqual(4, code)

    def test_allows_a_consistent_live_set(self):
        self._run_with_adapter("r1", "stale-cache-01", "ollama", 4)
        self._run_with_adapter("r2", "no-signal-01", "ollama", 2)
        code, report = self.run_harness(extra=["--require-adapter", "ollama"])
        self.assertIn(code, (0, 1))
        self.assertEqual("ollama", report["required_adapter"])
        self.assertEqual(["ollama"], report["arms"]["agent"]["model"]["adapters_that_served"])
        self.assertEqual(6, report["arms"]["agent"]["model"]["live_model_calls"])

    def test_runs_outside_the_split_do_not_trip_strict_mode(self):
        self._run_with_adapter("r1", "stale-cache-01", "ollama", 4)
        self._run_with_adapter("r2", "no-signal-01", "ollama", 2)
        self._run_with_adapter("r3", "dev-only-01", "replay", 0)  # dev split, not held-out
        code, _ = self.run_harness(extra=["--require-adapter", "ollama"], split="held-out")
        self.assertIn(code, (0, 1))

    def test_adapters_are_reported_even_without_strict_mode(self):
        self._run_with_adapter("r1", "stale-cache-01", "replay", 0)
        self._run_with_adapter("r2", "no-signal-01", "ollama", 2)
        _, report = self.run_harness()
        self.assertEqual(["ollama", "replay"],
                         report["arms"]["agent"]["model"]["adapters_that_served"])
        self.assertIsNone(report["required_adapter"])

    def test_verify_adapters_names_the_offenders(self):
        violations = harness.verify_adapters(
            [{"arm": "agent", "run_id": "r1", "scenario_id": "s1",
              "model_adapter": "replay", "runtime_model_calls": 0}],
            "ollama")
        self.assertEqual(1, len(violations))
        self.assertIn("'replay', not 'ollama'", violations[0])


class TestFreezeStamp(HarnessTestCase):
    """A result file that cannot say what it was run against is not evidence."""

    def test_report_carries_a_freeze_fingerprint(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[])
        make_run(self.root, "r2", "no-signal-01", claims=[])
        _, report = self.run_harness(extra=["--freeze-id", "held-out-freeze-1"])
        freeze = report["freeze"]
        self.assertEqual("held-out-freeze-1", freeze["freeze_id"])
        self.assertEqual(64, len(freeze["fingerprint"]))
        self.assertEqual(harness.RUBRIC_VERSION, freeze["rubric_version"])
        covered = {entry["path"] for entry in freeze["files"]}
        self.assertEqual({os.path.join("eval", "RUBRIC.md"),
                          os.path.join("eval", "harness.py"),
                          os.path.join("eval", "baseline.py")}, covered)
        self.assertEqual([], freeze["files_missing"])

    def test_fingerprint_is_stable_and_label_independent(self):
        first = harness.freeze_stamp("a")
        second = harness.freeze_stamp("b")
        self.assertEqual(first["fingerprint"], second["fingerprint"])

    def test_fingerprint_changes_when_the_rubric_changes(self):
        fake_root = os.path.join(self.root, "proj", "eval")
        os.makedirs(fake_root)
        for name in ("RUBRIC.md", "harness.py", "baseline.py"):
            with open(os.path.join(fake_root, name), "w", encoding="utf-8") as handle:
                handle.write("v1")
        root = os.path.join(self.root, "proj")
        before = harness.freeze_stamp(None, project_root=root)["fingerprint"]
        with open(os.path.join(fake_root, "RUBRIC.md"), "w", encoding="utf-8") as handle:
            handle.write("v2 — a rule changed")
        after = harness.freeze_stamp(None, project_root=root)["fingerprint"]
        self.assertNotEqual(before, after)

    def test_missing_frozen_files_are_named_not_silently_skipped(self):
        empty = os.path.join(self.root, "empty-proj")
        os.makedirs(empty)
        freeze = harness.freeze_stamp(None, project_root=empty)
        self.assertEqual(3, len(freeze["files_missing"]))
        self.assertEqual([], freeze["files"])

    def test_freeze_appears_in_the_text_report(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[])
        make_run(self.root, "r2", "no-signal-01", claims=[])
        _, report = self.run_harness(extra=["--freeze-id", "dev-freeze-1"])
        text = harness.render_text(report)
        self.assertIn("freeze: dev-freeze-1", text)
        self.assertIn(report["freeze"]["fingerprint"][:16], text)


class TestEmitLabels(HarnessTestCase):
    def test_template_carries_cited_bytes_but_never_the_true_cause(self):
        evidence = [{
            "evidence_id": "ev-0001",
            "kind": "log_line",
            "source": "service/api",
            "locator": {"file": "logs/api.log", "line": 4821},
            "observed_at": "2026-12-14T18:30:02Z",
            "content": '{"ts":"2026-12-14T18:30:02Z","msg":"cache hit"}',
            "sha256": "a" * 64,
        }]
        make_run(self.root, "r1", "stale-cache-01",
                 claims=[claim("cl-001", text="the cache returned a stale value")],
                 evidence=evidence)
        code, _ = self.run_harness(extra=["--emit-labels", self.labels_dir])
        self.assertEqual(0, code)
        with open(os.path.join(self.labels_dir, "r1.json"), encoding="utf-8") as handle:
            template = json.load(handle)
        self.assertIsNone(template["claims"][0]["support_label"])
        self.assertIsNone(template["diagnosis_verdict"])
        self.assertEqual("the cache returned a stale value", template["claims"][0]["claim_text"])
        self.assertEqual('{"ts":"2026-12-14T18:30:02Z","msg":"cache hit"}',
                         template["claims"][0]["cited_evidence"][0]["content"])
        self.assertNotIn(SCENARIOS[0]["true_cause"], json.dumps(template))

    def test_dangling_citation_is_marked_for_rule_r9(self):
        make_run(self.root, "r1", "stale-cache-01",
                 claims=[claim("cl-001", cites=("ev-9999",))], evidence=[])
        self.run_harness(extra=["--emit-labels", self.labels_dir])
        with open(os.path.join(self.labels_dir, "r1.json"), encoding="utf-8") as handle:
            template = json.load(handle)
        self.assertIn("NOT IN BUNDLE", template["claims"][0]["cited_evidence"][0]["note"])

    def test_never_overwrites_a_human_label_file(self):
        make_run(self.root, "r1", "stale-cache-01", claims=[claim("cl-001")])
        scored = {"run_id": "r1", "scored_by": "a person",
                  "claims": [{"claim_id": "cl-001", "support_label": "supported"}]}
        write_json(os.path.join(self.labels_dir, "r1.json"), scored)
        self.run_harness(extra=["--emit-labels", self.labels_dir])
        with open(os.path.join(self.labels_dir, "r1.json"), encoding="utf-8") as handle:
            self.assertEqual(scored, json.load(handle))

    def test_no_runs_to_label_is_not_ready(self):
        code, _ = self.run_harness(extra=["--emit-labels", self.labels_dir])
        self.assertEqual(3, code)


if __name__ == "__main__":
    unittest.main()

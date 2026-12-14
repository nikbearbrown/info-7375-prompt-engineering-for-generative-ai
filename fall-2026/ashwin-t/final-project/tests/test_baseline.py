"""Tests for eval/baseline.py.

Offline, deterministic, stdlib only. The model is a fake callable injected into
``run_baseline``; no real adapter is loaded and no network is touched.
"""

import importlib.util
import json
import os
import shutil
import sys
import tempfile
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
baseline = _load("tracecase_baseline", os.path.join("eval", "baseline.py"))


LOG_LINES = [
    '{"ts":"2026-12-14T18:30:02Z","level":"info","service":"api","msg":"cache hit","fields":{"value":1299}}',
    '{"ts":"2026-12-14T18:30:03Z","level":"error","service":"api","msg":"database request timed out","fields":{}}',
]
TRACE = {
    "trace_id": "t-0001",
    "spans": [
        {"span_id": "s-1", "parent_id": None, "name": "GET /price", "start": "2026-12-14T18:30:02Z",
         "duration_ms": 5120, "attrs": {}},
        {"span_id": "s-2", "parent_id": "s-1", "name": "cache.get", "start": "2026-12-14T18:30:02Z",
         "duration_ms": 1, "attrs": {"hit": True}},
    ],
}
DEPLOYS = [
    {"deploy_id": "dep-0043", "ts": "2026-12-14T18:12:02Z", "service": "api",
     "change": "bump image tag to v1.9.3", "version": "v1.9.3"},
]


def make_bundle(root, name="2026-12-14T18-30-00Z-live", with_manifest=True):
    bundle = os.path.join(root, name)
    os.makedirs(os.path.join(bundle, "logs"))
    os.makedirs(os.path.join(bundle, "traces"))
    os.makedirs(os.path.join(bundle, "deploys"))
    with open(os.path.join(bundle, "logs", "api.log"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(LOG_LINES) + "\n")
    with open(os.path.join(bundle, "traces", "t-0001.json"), "w", encoding="utf-8") as handle:
        json.dump(TRACE, handle)
    with open(os.path.join(bundle, "deploys", "deploys.json"), "w", encoding="utf-8") as handle:
        json.dump(DEPLOYS, handle)
    if with_manifest:
        with open(os.path.join(bundle, "manifest.json"), "w", encoding="utf-8") as handle:
            json.dump({"run_id": name, "scenario_id": "stale-cache-01"}, handle)
    return bundle


class FakeModel(object):
    """Stands in for agent/model.py. Records every call so the single-call rule is testable."""

    def __init__(self, text="DIAGNOSIS: the cache served a stale price\nEVIDENCE: logs/api.log:1"):
        self.text = text
        self.calls = []

    def __call__(self, prompt, adapter="replay", max_tokens=1024):
        self.calls.append({"prompt": prompt, "adapter": adapter, "max_tokens": max_tokens})
        return {"text": self.text, "adapter": adapter, "calls": 1}


class BaselineTestCase(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="tracecase-baseline-")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.bundle = make_bundle(self.root)


class TestPrompt(BaselineTestCase):
    def test_prompt_carries_all_three_evidence_kinds_verbatim(self):
        bundle, problems = baseline.read_bundle(self.bundle)
        self.assertEqual([], problems)
        prompt, info = baseline.build_prompt(bundle)
        self.assertIn("=== LOGS ===", prompt)
        self.assertIn("=== TRACES ===", prompt)
        self.assertIn("=== DEPLOY HISTORY ===", prompt)
        for line in LOG_LINES:
            self.assertIn(line, prompt)
        self.assertIn("bump image tag to v1.9.3", prompt)
        self.assertIn("s-2", prompt)
        self.assertIn("cache.get", prompt)
        self.assertFalse(info["truncated"])

    def test_log_lines_are_numbered_one_based_like_a_locator(self):
        bundle, _ = baseline.read_bundle(self.bundle)
        prompt, _ = baseline.build_prompt(bundle)
        self.assertIn("1: " + LOG_LINES[0], prompt)
        self.assertIn("2: " + LOG_LINES[1], prompt)

    def test_prompt_is_deterministic(self):
        bundle, _ = baseline.read_bundle(self.bundle)
        first, _ = baseline.build_prompt(bundle)
        second, _ = baseline.build_prompt(bundle)
        self.assertEqual(first, second)

    def test_truncation_is_recorded_not_hidden(self):
        bundle, _ = baseline.read_bundle(self.bundle)
        prompt, info = baseline.build_prompt(bundle, max_chars=400)
        self.assertTrue(info["truncated"])
        self.assertGreater(info["characters_dropped"], 0)
        self.assertIn("TRUNCATED", prompt)

    def test_prompt_asks_for_an_abstention_option(self):
        self.assertIn("I don't know yet", baseline.PROMPT_HEADER)

    def test_counts_the_bundle(self):
        bundle, _ = baseline.read_bundle(self.bundle)
        counts = baseline.count_bundle(bundle)
        self.assertEqual(2, counts["log_lines"])
        self.assertEqual(2, counts["trace_spans"])
        self.assertEqual(1, counts["deploy_events"])


class TestSinglePrompt(BaselineTestCase):
    def test_exactly_one_model_call(self):
        model = FakeModel()
        baseline.run_baseline(self.bundle, "stale-cache-01", model)
        self.assertEqual(1, len(model.calls))

    def test_no_loop_no_tools_no_checker_is_recorded(self):
        record = baseline.run_baseline(self.bundle, "stale-cache-01", FakeModel())
        self.assertFalse(record["loop"])
        self.assertEqual([], record["tools_used"])
        self.assertFalse(record["citations_checked"])
        self.assertEqual([], record["claims"])
        self.assertEqual(1, record["steps_used"])
        self.assertEqual("single_prompt", record["stop_reason"])
        self.assertIn("does not", record["note"])
        self.assertIn("isolate the loop alone", record["note"])

    def test_the_guard_refuses_a_second_call(self):
        model = FakeModel()
        guarded = baseline.SingleCall(model)
        guarded("a prompt")
        with self.assertRaises(RuntimeError) as caught:
            guarded("a second prompt")
        self.assertIn("single prompt", str(caught.exception))
        self.assertEqual(1, len(model.calls), "the refused call never reached the model")

    def test_each_run_is_its_own_single_call(self):
        model = FakeModel()
        baseline.run_baseline(self.bundle, "stale-cache-01", model)
        baseline.run_baseline(self.bundle, "stale-cache-01", model)
        self.assertEqual(2, len(model.calls), "each baseline run makes exactly one call")
        self.assertEqual(model.calls[0]["prompt"], model.calls[1]["prompt"])

    def test_prompt_hash_is_recorded_for_reproducibility(self):
        record = baseline.run_baseline(self.bundle, "stale-cache-01", FakeModel())
        self.assertEqual(64, len(record["prompt_sha256"]))
        again = baseline.run_baseline(self.bundle, "stale-cache-01", FakeModel())
        self.assertEqual(record["prompt_sha256"], again["prompt_sha256"])


class TestDiagnosisExtraction(BaselineTestCase):
    def test_diagnosis_line_is_preferred(self):
        record = baseline.run_baseline(
            self.bundle, "stale-cache-01",
            FakeModel("thinking out loud\nDIAGNOSIS: the cache served a stale price\nEVIDENCE: x"))
        self.assertEqual("the cache served a stale price", record["diagnosis"])

    def test_falls_back_to_the_first_line(self):
        record = baseline.run_baseline(self.bundle, "stale-cache-01", FakeModel("the index was dropped"))
        self.assertEqual("the index was dropped", record["diagnosis"])

    def test_empty_response_yields_no_diagnosis(self):
        record = baseline.run_baseline(self.bundle, "stale-cache-01", FakeModel("   \n\n"))
        self.assertIsNone(record["diagnosis"])
        self.assertFalse(record["abstained"])

    def test_abstention_uses_the_same_rule_as_the_agent_arm(self):
        record = baseline.run_baseline(
            self.bundle, "no-signal-01", FakeModel("DIAGNOSIS: I don't know yet"))
        self.assertTrue(record["abstained"])
        self.assertEqual(harness.detect_abstention("I don't know yet", None)[0], record["abstained"])

    def test_plain_response_string_is_tolerated(self):
        def plain(prompt, adapter="replay", max_tokens=1024):
            return "DIAGNOSIS: the cache went stale"

        record = baseline.run_baseline(self.bundle, "stale-cache-01", plain)
        self.assertEqual("the cache went stale", record["diagnosis"])


class TestMissingNeighbours(BaselineTestCase):
    def test_missing_bundle_is_reported_not_fatal(self):
        record = baseline.run_baseline(
            os.path.join(self.root, "nope"), "stale-cache-01", FakeModel())
        self.assertTrue(any("not found" in problem for problem in record["problems"]))
        self.assertEqual(0, record["evidence_bundle"]["log_lines"])

    def test_partial_bundle_is_reported(self):
        shutil.rmtree(os.path.join(self.bundle, "traces"))
        record = baseline.run_baseline(self.bundle, "stale-cache-01", FakeModel())
        self.assertTrue(any("traces" in problem for problem in record["problems"]))

    def test_scenario_id_comes_from_the_manifest_when_present(self):
        scenario_id, error = baseline.scenario_id_for(self.bundle, None)
        self.assertEqual("stale-cache-01", scenario_id)
        self.assertIsNone(error)

    def test_scenario_id_is_required_when_nothing_identifies_the_bundle(self):
        bundle = make_bundle(self.root, name="bare", with_manifest=False)
        scenario_id, error = baseline.scenario_id_for(bundle, None)
        self.assertIsNone(scenario_id)
        self.assertIn("--scenario-id", error)

    def test_folder_name_is_used_only_when_the_catalogue_knows_it(self):
        bundle = make_bundle(self.root, name="stale-cache-01", with_manifest=False)
        scenario_id, error = baseline.scenario_id_for(bundle, None, {"stale-cache-01"})
        self.assertEqual("stale-cache-01", scenario_id)
        self.assertIsNone(error)

        unknown, error = baseline.scenario_id_for(bundle, None, {"something-else"})
        self.assertIsNone(unknown, "a run-id folder must not be mistaken for a scenario")
        self.assertIn("not a scenario_id in the catalogue", error)

    def test_explicit_scenario_id_wins_over_the_manifest(self):
        scenario_id, error = baseline.scenario_id_for(self.bundle, "forced-01", {"stale-cache-01"})
        self.assertEqual("forced-01", scenario_id)
        self.assertIsNone(error)

    def test_absent_model_adapter_is_a_clear_message_not_a_fabricated_answer(self):
        empty_root = os.path.join(self.root, "empty-project")
        os.makedirs(empty_root)
        saved_path = list(sys.path)
        saved_modules = {name: sys.modules.pop(name)
                         for name in list(sys.modules) if name == "agent" or name.startswith("agent.")}
        try:
            here = os.getcwd()
            sys.path[:] = [entry for entry in sys.path
                           if entry not in ("", here, PROJECT_ROOT, baseline.PROJECT_ROOT)]
            complete, error = baseline.load_model_complete(project_root=empty_root)
            self.assertIsNone(complete)
            self.assertIn("agent.model", error)
            self.assertIn("CONTRACT", error)
        finally:
            sys.path[:] = saved_path
            sys.modules.update(saved_modules)

    def test_present_model_adapter_is_picked_up(self):
        fake_root = os.path.join(self.root, "fake-project")
        os.makedirs(os.path.join(fake_root, "agent"))
        with open(os.path.join(fake_root, "agent", "__init__.py"), "w", encoding="utf-8") as handle:
            handle.write("")
        with open(os.path.join(fake_root, "agent", "model.py"), "w", encoding="utf-8") as handle:
            handle.write(
                "def complete(prompt, *, adapter='replay', max_tokens=1024):\n"
                "    return {'text': 'DIAGNOSIS: fake', 'adapter': adapter, 'calls': 1}\n"
            )
        saved_path = list(sys.path)
        saved_modules = {name: sys.modules.pop(name)
                         for name in list(sys.modules) if name == "agent" or name.startswith("agent.")}
        try:
            sys.path.insert(0, fake_root)
            complete, error = baseline.load_model_complete(project_root=fake_root)
            self.assertIsNone(error)
            self.assertTrue(callable(complete))
            record = baseline.run_baseline(self.bundle, "stale-cache-01", complete)
            self.assertEqual("fake", record["diagnosis"])
            self.assertEqual(1, record["runtime_model_calls"])
        finally:
            sys.path[:] = saved_path
            for name in [n for n in list(sys.modules) if n == "agent" or n.startswith("agent.")]:
                del sys.modules[name]
            sys.modules.update(saved_modules)


class TestRecordFeedsTheHarness(BaselineTestCase):
    def test_record_is_readable_by_the_harness_as_an_unchecked_arm(self):
        record = baseline.run_baseline(
            self.bundle, "stale-cache-01", FakeModel(), run_id="b1", now="2026-12-14T19:00:00Z")
        out_dir = os.path.join(self.root, "results", "baseline")
        harness.write_json(os.path.join(out_dir, "b1.json"), record)

        runs, problems = harness.load_baseline_runs(out_dir)
        self.assertEqual([], problems)
        self.assertEqual(1, len(runs))
        self.assertEqual("baseline", runs[0]["arm"])
        self.assertEqual("stale-cache-01", runs[0]["scenario_id"])
        self.assertFalse(runs[0]["citations_checked"])

        citation, _ = harness.score_citations(runs[0])
        self.assertFalse(citation["checked"])
        self.assertIsNone(citation["verified_over_all_claims"])
        self.assertIn("UNCHECKED", citation["note"])

    def test_run_id_defaults_to_the_bundle_name_plus_baseline(self):
        record = baseline.run_baseline(self.bundle, "stale-cache-01", FakeModel())
        self.assertTrue(record["run_id"].endswith("-baseline"))
        self.assertNotEqual(record["run_id"], os.path.basename(self.bundle))


if __name__ == "__main__":
    unittest.main()

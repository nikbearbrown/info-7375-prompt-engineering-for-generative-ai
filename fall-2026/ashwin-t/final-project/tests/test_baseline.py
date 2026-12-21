"""Tests for eval/baseline.py.

Offline, deterministic, stdlib only. The model is a fake callable injected into
``run_baseline``; no real adapter is loaded and no network is touched.
"""

import datetime
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import unittest
import warnings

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

    DEFAULT = ('{"diagnosis": "the cache served a stale price", '
               '"evidence": ["logs/api.log:1"]}')

    def __init__(self, text=None):
        self.text = self.DEFAULT if text is None else text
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
    def test_a_clean_json_object_is_accepted(self):
        record = baseline.run_baseline(
            self.bundle, "stale-cache-01",
            FakeModel('{"diagnosis": "the cache served a stale price", "evidence": []}'))
        self.assertEqual("the cache served a stale price", record["diagnosis"])
        self.assertIsNone(record["parse_failure"])

    def test_a_fenced_json_object_is_accepted(self):
        record = baseline.run_baseline(
            self.bundle, "stale-cache-01",
            FakeModel('```json\n{"diagnosis": "the index was dropped"}\n```'))
        self.assertEqual("the index was dropped", record["diagnosis"])

    def test_json_embedded_in_prose_is_accepted(self):
        record = baseline.run_baseline(
            self.bundle, "stale-cache-01",
            FakeModel('Here you go:\n{"diagnosis": "the worker pool was exhausted"}\nHope that helps'))
        self.assertEqual("the worker pool was exhausted", record["diagnosis"])

    def test_braces_inside_strings_do_not_break_parsing(self):
        diagnosis, failure = baseline.extract_diagnosis(
            '{"diagnosis": "the template {sku} was never substituted, so lookups missed"}')
        self.assertIsNone(failure)
        self.assertEqual("the template {sku} was never substituted, so lookups missed", diagnosis)

    def test_nested_objects_survive(self):
        diagnosis, failure = baseline.extract_diagnosis(
            '{"diagnosis": "the cache went stale here", "meta": {"confidence": 0.4}}')
        self.assertIsNone(failure)
        self.assertEqual("the cache went stale here", diagnosis)

    def test_abstention_uses_the_same_rule_as_the_agent_arm(self):
        record = baseline.run_baseline(
            self.bundle, "no-signal-01",
            FakeModel('{"diagnosis": "I don\'t know yet", "evidence": []}'))
        self.assertTrue(record["abstained"])
        self.assertEqual(harness.detect_abstention("I don't know yet", None)[0], record["abstained"])

    def test_a_plain_string_response_is_tolerated_if_it_carries_the_object(self):
        def plain(prompt, adapter="replay", max_tokens=1024):
            return '{"diagnosis": "the cache went stale again"}'

        record = baseline.run_baseline(self.bundle, "stale-cache-01", plain)
        self.assertEqual("the cache went stale again", record["diagnosis"])


class TestParseFailuresAreNotAnswers(BaselineTestCase):
    """A heading is not a diagnosis. A parse failure is not an abstention."""

    def _failure(self, text):
        record = baseline.run_baseline(self.bundle, "stale-cache-01", FakeModel(text))
        self.assertIsNone(record["diagnosis"], "%r must not yield a diagnosis" % text[:40])
        self.assertIsNotNone(record["parse_failure"])
        self.assertFalse(record["abstained"], "a parse failure is never an abstention")
        return record

    def test_the_heading_that_started_this(self):
        record = self._failure("=== ANALYSIS ===\n\nThe logs show a number of things.")
        self.assertIn("not the JSON object", record["parse_failure"]["reason"])

    def test_a_heading_inside_the_diagnosis_field_is_rejected(self):
        record = self._failure('{"diagnosis": "=== ANALYSIS ==="}')
        reason = record["parse_failure"]["reason"]
        self.assertTrue("heading" in reason or "section label" in reason, reason)

    def test_a_decorated_phrase_that_is_not_a_known_banner_is_still_a_heading(self):
        diagnosis, failure = baseline.extract_diagnosis('{"diagnosis": "## Service Timeline ##"}')
        self.assertIsNone(diagnosis)
        self.assertIn("heading", failure)

    def test_bare_section_labels_are_rejected(self):
        for label in ("Analysis", "DIAGNOSIS", "Summary:", "## Findings", "**Root Cause**",
                      "Conclusion", "N/A", "none", "TBD"):
            diagnosis, failure = baseline.extract_diagnosis('{"diagnosis": %s}'
                                                            % json.dumps(label))
            self.assertIsNone(diagnosis, "%r was accepted as a diagnosis" % label)
            self.assertIsNotNone(failure)

    def test_empty_and_whitespace_are_rejected(self):
        for text in ('{"diagnosis": ""}', '{"diagnosis": "   "}', '{"diagnosis": null}'):
            diagnosis, failure = baseline.extract_diagnosis(text)
            self.assertIsNone(diagnosis)
            self.assertIsNotNone(failure)

    def test_a_non_string_diagnosis_is_rejected(self):
        diagnosis, failure = baseline.extract_diagnosis('{"diagnosis": {"cause": "x"}}')
        self.assertIsNone(diagnosis)
        self.assertIn("not a string", failure)

    def test_decoration_only_is_rejected(self):
        diagnosis, failure = baseline.extract_diagnosis('{"diagnosis": "=====" }')
        self.assertIsNone(diagnosis)
        self.assertIn("decoration", failure)

    def test_an_object_without_a_diagnosis_key_is_a_parse_failure(self):
        diagnosis, failure = baseline.extract_diagnosis('{"evidence": ["a line"]}')
        self.assertIsNone(diagnosis)
        self.assertIn("no 'diagnosis' key", failure)

    def test_empty_response_is_a_parse_failure(self):
        record = self._failure("   \n\n")
        self.assertIn("empty", record["parse_failure"]["reason"])

    def test_the_raw_text_is_preserved_on_a_parse_failure(self):
        text = "=== ANALYSIS ===\nlots of prose the model wrote instead"
        record = self._failure(text)
        self.assertEqual(text, record["parse_failure"]["raw_response_text"])
        self.assertEqual(text, record["raw_response"])
        self.assertEqual(text, record["model_calls"][0]["raw_response_text"])

    def test_a_parse_failure_is_reported_as_a_problem(self):
        record = self._failure("=== ANALYSIS ===")
        self.assertTrue(any(p.startswith("PARSE FAILURE") for p in record["problems"]))

    def test_a_genuine_abstention_still_parses_and_abstains(self):
        record = baseline.run_baseline(
            self.bundle, "no-signal-01",
            FakeModel('{"diagnosis": "I don\'t know yet", "evidence": []}'))
        self.assertIsNone(record["parse_failure"])
        self.assertTrue(record["abstained"])
        self.assertEqual("I don't know yet", record["diagnosis"])

    def test_a_short_real_diagnosis_is_not_mistaken_for_a_label(self):
        for text in ("the cache went stale", "redis timed out repeatedly",
                     "deploy 2.11.0 shrank the pool"):
            diagnosis, failure = baseline.extract_diagnosis(
                '{"diagnosis": %s}' % json.dumps(text))
            self.assertIsNone(failure, "%r was wrongly rejected" % text)
            self.assertEqual(text, diagnosis)

    def test_the_prompt_asks_for_json_and_forbids_headings(self):
        self.assertIn('"diagnosis"', baseline.PROMPT_HEADER)
        self.assertIn("Never a heading", baseline.PROMPT_HEADER)
        self.assertIn(baseline.ABSTENTION_PHRASE, baseline.PROMPT_HEADER)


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
                "    return {'text': '{\"diagnosis\": \"a fake cause here\"}',\n"
                "            'adapter': adapter, 'calls': 1}\n"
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
            self.assertEqual("a fake cause here", record["diagnosis"])
            self.assertEqual(1, record["runtime_model_calls"])
        finally:
            sys.path[:] = saved_path
            for name in [n for n in list(sys.modules) if n == "agent" or n.startswith("agent.")]:
                del sys.modules[name]
            sys.modules.update(saved_modules)


class TestNoAnswerLeakage(BaselineTestCase):
    """The prompt must never name the thing the model is supposed to work out."""

    SCENARIO_ID = "stale-cache-01"
    FAMILY = "stale-cache"
    TRUE_CAUSE = ("Redis returned a price written before the update landed, so checkout "
                  "quoted the old price.")

    def test_prompt_contains_neither_id_nor_family_nor_true_cause(self):
        bundle_dir = make_bundle(self.root, name=self.SCENARIO_ID)
        bundle, _ = baseline.read_bundle(bundle_dir)
        prompt, _ = baseline.build_prompt(bundle)
        lowered = prompt.lower()
        self.assertNotIn(self.SCENARIO_ID, lowered)
        self.assertNotIn(self.FAMILY, lowered)
        self.assertNotIn(self.TRUE_CAUSE.lower(), lowered)

    def test_the_bundle_folder_name_never_reaches_the_prompt(self):
        bundle_dir = make_bundle(self.root, name="stale-cache-01")
        bundle, _ = baseline.read_bundle(bundle_dir)
        prompt, _ = baseline.build_prompt(bundle)
        self.assertNotIn("stale-cache-01", prompt)
        self.assertNotIn(self.root, prompt, "no absolute path may reach the prompt")
        # the file headers are relative names only
        self.assertIn("--- logs/api.log ---", prompt)

    def test_truncation_message_leaks_nothing(self):
        bundle_dir = make_bundle(self.root, name="stale-cache-01")
        bundle, _ = baseline.read_bundle(bundle_dir)
        prompt, info = baseline.build_prompt(bundle, max_chars=350)
        self.assertTrue(info["truncated"])
        self.assertNotIn("stale-cache", prompt)
        self.assertNotIn(self.root, prompt)

    def test_an_empty_bundle_leaks_no_path(self):
        missing = os.path.join(self.root, "stale-cache-01-missing")
        bundle, problems = baseline.read_bundle(missing)
        self.assertTrue(problems)
        prompt, _ = baseline.build_prompt(bundle)
        self.assertNotIn("stale-cache-01", prompt)
        self.assertNotIn(self.root, prompt,
                         "read_bundle's problems carry the path; the prompt must not")

    def test_run_baseline_aborts_rather_than_send_a_leaking_prompt(self):
        bundle_dir = make_bundle(self.root, name="leaky")
        # "cache hit" is really in the fixture logs, so use it as a stand-in for a term
        # that reaches the prompt: the guard must fire on it.
        model = FakeModel()
        with self.assertRaises(baseline.PromptLeakage) as caught:
            baseline.run_baseline(bundle_dir, "x-01", model,
                                  forbidden_terms=["cache hit", "stale-cache-01"])
        self.assertEqual(["cache hit"], caught.exception.terms)
        self.assertEqual([], model.calls, "nothing was sent to the model")

    def test_the_guard_is_on_by_default_via_the_folder_name(self):
        """Default terms come from the bundle folder name, so a careless render is caught."""
        terms = baseline.leakage_terms(bundle_dir="/x/faults/scenarios/stale-cache-01")
        self.assertEqual(["stale-cache-01"], terms)

    def test_spaced_family_is_deliberately_not_a_leak_term(self):
        """'slow query' is ordinary log language and occurs in real evidence by design."""
        terms = baseline.leakage_terms(scenario_id="slow-query-01", family="slow-query")
        self.assertIn("slow-query", terms)
        self.assertNotIn("slow query", terms)
        self.assertEqual([], baseline.find_leaked_terms("db reported a slow query", terms))

    def test_find_leaked_terms_is_case_insensitive(self):
        self.assertEqual(
            ["Stale-Cache-01"],
            baseline.find_leaked_terms("see stale-cache-01 logs", ["Stale-Cache-01"]))


class TestStrictMode(BaselineTestCase):
    """A live evaluation that quietly replays is fabricated data."""

    def test_degrading_to_another_adapter_aborts(self):
        def degrades(prompt, adapter="ollama", **kwargs):
            return {"text": "DIAGNOSIS: x", "adapter": "replay", "calls": 0}

        with self.assertRaises(baseline.StrictModeError) as caught:
            baseline.run_baseline(self.bundle, "stale-cache-01", degrades,
                                  adapter="ollama", strict=True)
        message = str(caught.exception)
        self.assertIn("'ollama' was requested", message)
        self.assertIn("'replay' served", message)
        self.assertIn("fabricated data", message)

    def test_zero_live_calls_aborts_even_when_the_name_matches(self):
        def replays(prompt, adapter="replay", **kwargs):
            return {"text": "DIAGNOSIS: x", "adapter": "replay", "calls": 0}

        with self.assertRaises(baseline.StrictModeError) as caught:
            baseline.run_baseline(self.bundle, "stale-cache-01", replays,
                                  adapter="replay", strict=True)
        self.assertIn("no model actually answered", str(caught.exception))

    def test_a_matching_live_call_is_allowed(self):
        def lives(prompt, adapter="ollama", **kwargs):
            return {"text": "DIAGNOSIS: x", "adapter": "ollama", "calls": 1}

        record = baseline.run_baseline(self.bundle, "stale-cache-01", lives,
                                       adapter="ollama", strict=True)
        self.assertEqual("ollama", record["model_adapter"])
        self.assertEqual("ollama", record["adapter_requested"])
        self.assertEqual(1, record["runtime_model_calls"])

    def test_a_failure_aborts_in_strict_mode(self):
        def broken(prompt, adapter="ollama", **kwargs):
            raise OSError("connection refused")

        with self.assertRaises(baseline.StrictModeError) as caught:
            baseline.run_baseline(self.bundle, "stale-cache-01", broken,
                                  adapter="ollama", strict=True)
        self.assertIn("connection refused", str(caught.exception))

    def test_without_strict_a_degraded_adapter_is_recorded_as_what_served(self):
        def degrades(prompt, adapter="ollama", **kwargs):
            return {"text": "DIAGNOSIS: x", "adapter": "replay", "calls": 0}

        record = baseline.run_baseline(self.bundle, "stale-cache-01", degrades,
                                       adapter="ollama", strict=False)
        self.assertEqual("ollama", record["adapter_requested"])
        self.assertEqual("replay", record["model_adapter"],
                         "the record carries the adapter that ACTUALLY served the call")
        self.assertFalse(record["strict"])


class TestLiveCallProvenance(BaselineTestCase):
    def test_every_reproducibility_field_is_recorded(self):
        def rich(prompt, adapter="ollama", max_tokens=1024, model=None, temperature=None,
                 seed=None, context_length=None):
            return {
                "text": "DIAGNOSIS: the cache served a stale price",
                "adapter": "ollama", "calls": 1,
                "model": "qwen2.5:7b", "model_version": "sha256:abc123",
                "usage": {"input_tokens": 1200, "output_tokens": 40, "total_tokens": 1240},
            }

        ticks = iter([100.0, 102.5])
        record = baseline.run_baseline(
            self.bundle, "stale-cache-01", rich, adapter="ollama", strict=True,
            parameters={"model": "qwen2.5:7b", "temperature": 0.0, "seed": 7,
                        "context_length": 8192},
            max_tokens=512, clock=lambda: next(ticks), now="2026-12-16T10:00:00Z")

        self.assertEqual(1, len(record["model_calls"]))
        call = record["model_calls"][0]
        self.assertEqual("ollama", call["adapter_requested"])
        self.assertEqual("ollama", call["adapter_served"])
        self.assertEqual("qwen2.5:7b", call["model_name"])
        self.assertEqual("sha256:abc123", call["model_version"])
        self.assertEqual("DIAGNOSIS: the cache served a stale price", call["raw_response_text"])
        self.assertEqual(2.5, call["runtime_seconds"])
        self.assertEqual([], call["tool_calls"])
        self.assertEqual({"input": 1200, "output": 40, "total": 1240}, call["tokens"])
        self.assertEqual(1, call["live_calls_reported"])
        self.assertIsNone(call["failure"])
        self.assertEqual(
            {"context_length": 8192, "max_tokens": 512, "model": "qwen2.5:7b",
             "seed": 7, "temperature": 0.0},
            call["parameters_sent"])
        self.assertEqual({}, call["parameters_requested_but_not_applied"])
        self.assertEqual(64, len(call["prompt_sha256"]))
        self.assertEqual("2026-12-16T10:00:00Z", call["started_at"])

    def test_parameters_the_adapter_cannot_take_are_recorded_as_not_applied(self):
        def contract_only(prompt, *, adapter="replay", max_tokens=1024):
            return {"text": "DIAGNOSIS: x", "adapter": "replay", "calls": 1}

        record = baseline.run_baseline(
            self.bundle, "stale-cache-01", contract_only, adapter="replay",
            parameters={"temperature": 0.0, "seed": 7})
        call = record["model_calls"][0]
        self.assertEqual({"max_tokens": 1024}, call["parameters_sent"])
        self.assertEqual({"seed": 7, "temperature": 0.0},
                         call["parameters_requested_but_not_applied"],
                         "a seed that was dropped must not look like a seed that was honoured")

    def test_a_failed_call_is_preserved_not_dropped(self):
        def broken(prompt, adapter="replay", **kwargs):
            raise OSError("connection refused")

        ticks = iter([10.0, 11.0])
        record = baseline.run_baseline(self.bundle, "stale-cache-01", broken,
                                       strict=False, clock=lambda: next(ticks))
        call = record["model_calls"][0]
        self.assertEqual("OSError", call["failure"]["type"])
        self.assertIn("connection refused", call["failure"]["message"])
        self.assertIn("Traceback", call["failure"]["traceback"])
        self.assertEqual(1.0, call["runtime_seconds"])
        self.assertIsNone(record["diagnosis"])
        self.assertEqual(1, record["exit_code"])
        self.assertTrue(any("connection refused" in p for p in record["problems"]))

    def test_raw_response_is_stored_unmodified(self):
        messy = ('  \n some preamble\n```json\n'
                 '{"diagnosis": "the cache went stale", "evidence": []}\n```\ntrailing\n')
        record = baseline.run_baseline(self.bundle, "stale-cache-01", FakeModel(messy))
        self.assertEqual(messy, record["model_calls"][0]["raw_response_text"])
        self.assertEqual(messy, record["raw_response"])
        self.assertEqual("the cache went stale", record["diagnosis"],
                         "the parsed diagnosis is derived, the raw text is kept intact")
        self.assertIsNone(record["parse_failure"])

    def test_the_freeze_travels_with_the_record(self):
        freeze = harness.freeze_stamp("dev-freeze-1")
        record = baseline.run_baseline(self.bundle, "stale-cache-01", FakeModel(),
                                       freeze=freeze)
        self.assertEqual("dev-freeze-1", record["freeze"]["freeze_id"])
        self.assertEqual(64, len(record["freeze"]["fingerprint"]))


class TestSelectionRuleMS1(unittest.TestCase):
    """Rule MS-1, eval/SELECTION-RULE.md. Deterministic and blind to the answer."""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="tracecase-subset-")
        self.addCleanup(shutil.rmtree, self.root, True)

    def _bundle(self, lines, traces=None, deploys=None):
        bundle = os.path.join(self.root, "b")
        for sub in ("logs", "traces", "deploys"):
            os.makedirs(os.path.join(bundle, sub), exist_ok=True)
        with open(os.path.join(bundle, "logs", "api.log"), "w", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")
        for name, payload in (traces or {}).items():
            with open(os.path.join(bundle, "traces", name), "w", encoding="utf-8") as handle:
                handle.write(payload)
        with open(os.path.join(bundle, "deploys", "deploys.json"), "w", encoding="utf-8") as handle:
            json.dump(deploys if deploys is not None else DEPLOYS, handle)
        return baseline.read_bundle(bundle)[0]

    @staticmethod
    def _line(level, index):
        return json.dumps({"ts": "2026-12-14T18:%02d:00Z" % (index % 60),
                           "level": level, "service": "api", "msg": "event %d" % index,
                           "fields": {}})

    def test_errors_are_kept_before_info(self):
        lines = [self._line("info", i) for i in range(40)]
        lines[17] = self._line("error", 17)
        bundle = self._bundle(lines)
        _, manifest = baseline.select_subset(bundle, 1200)
        kept = manifest["logs"]["logs/api.log"]["line_numbers_kept"]
        self.assertIn(18, kept, "the error line (1-based 18) must survive")

    def test_it_is_deterministic(self):
        lines = [self._line("info", i) for i in range(60)]
        bundle = self._bundle(lines)
        first, m1 = baseline.select_subset(bundle, 1500)
        second, m2 = baseline.select_subset(bundle, 1500)
        self.assertEqual(m1, m2)
        self.assertEqual(baseline.build_prompt(first)[0], baseline.build_prompt(second)[0])

    def test_deploys_are_always_included_in_full(self):
        bundle = self._bundle([self._line("info", i) for i in range(30)])
        subset, manifest = baseline.select_subset(bundle, 300)
        self.assertTrue(manifest["deploys_included"])
        self.assertEqual(bundle["deploys"]["text"], subset["deploys"]["text"])

    def test_original_line_numbers_are_preserved_in_the_manifest(self):
        lines = [self._line("info", i) for i in range(20)]
        lines[4] = self._line("error", 4)
        bundle = self._bundle(lines)
        _, manifest = baseline.select_subset(bundle, 400)
        kept = manifest["logs"]["logs/api.log"]["line_numbers_kept"]
        self.assertEqual(sorted(kept), kept)
        self.assertTrue(all(1 <= n <= 20 for n in kept))

    def test_omissions_are_marked_so_a_subset_is_never_mistaken_for_a_bundle(self):
        bundle = self._bundle([self._line("info", i) for i in range(40)])
        subset, _ = baseline.select_subset(bundle, 300)
        rendered = "\n".join(subset["logs"][0]["lines"])
        self.assertIn("omitted by MS-1", rendered)

    def test_a_trace_too_large_is_skipped_whole_not_truncated(self):
        big = json.dumps({"trace_id": "t-big", "spans": [{"span_id": "s%d" % i}
                                                         for i in range(200)]})
        small = json.dumps({"trace_id": "t-small", "spans": [{"span_id": "s1"}]})
        bundle = self._bundle([self._line("info", i) for i in range(10)],
                              traces={"a-small.json": small, "b-big.json": big})
        subset, manifest = baseline.select_subset(bundle, 2000)
        self.assertIn("traces/b-big.json", manifest["traces_skipped"])
        for trace in subset["traces"]:
            json.loads(trace["text"])  # whatever survived is still valid JSON

    def test_level_is_read_but_message_content_is_never_consulted(self):
        """SELECTION-RULE §5: promoting lines by msg content is the named attack."""
        self.assertEqual("error", baseline._log_level(
            json.dumps({"level": "ERROR", "msg": "all fine"})))
        self.assertEqual("info", baseline._log_level(
            json.dumps({"level": "info", "msg": "FATAL stale cache timeout"})))
        self.assertEqual("info", baseline._log_level("not json at all"))
        self.assertEqual("info", baseline._log_level(json.dumps({"msg": "no level"})))

    def test_the_selector_is_never_given_the_scenario(self):
        import inspect as _inspect
        names = set(_inspect.signature(baseline.select_subset).parameters)
        self.assertEqual({"bundle", "budget_chars"}, names)
        for forbidden in ("scenario", "scenario_id", "catalogue", "true_cause", "family"):
            self.assertNotIn(forbidden, names)

    def test_a_subset_is_smaller_than_the_bundle_it_came_from(self):
        bundle = self._bundle([self._line("info", i) for i in range(200)])
        subset, manifest = baseline.select_subset(bundle, 2000)
        self.assertLess(manifest["log_chars_kept"], manifest["log_chars_original"])
        self.assertLess(manifest["fraction_of_log_lines_kept"], 1.0)
        self.assertLessEqual(len(baseline.build_prompt(subset)[0]),
                             len(baseline.build_prompt(bundle)[0]))

    def test_a_generous_budget_keeps_everything(self):
        bundle = self._bundle([self._line("info", i) for i in range(20)])
        _, manifest = baseline.select_subset(bundle, 1000000)
        self.assertEqual(1.0, manifest["fraction_of_log_lines_kept"])

    def test_the_rule_id_matches_the_committed_rule_file(self):
        path = os.path.join(PROJECT_ROOT, "eval", "SELECTION-RULE.md")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("`%s`" % baseline.SELECTION_RULE_ID, text)
        self.assertIn("%d%%" % int(baseline.TRACE_SUBBUDGET_FRACTION * 100), text)


class TestTimestampShape(unittest.TestCase):
    """Pins eval/baseline.py's timestamp spelling. Mirrors
    tests/test_tools.py::TestTimestampShape; the two must stay in step."""

    PATTERN = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$"

    def test_the_contract_shape(self):
        moment = datetime.datetime(2027, 1, 2, 3, 4, 5, tzinfo=datetime.timezone.utc)
        rendered = baseline.utc_now_iso(moment)
        self.assertEqual("2027-01-02T03:04:05Z", rendered)
        self.assertEqual(baseline.ISO_Z_WIDTH, len(rendered))
        self.assertEqual(20, len(rendered))

    def test_sub_second_precision_is_dropped_not_rendered(self):
        moment = datetime.datetime(2026, 12, 14, 18, 30, 0, 123456,
                                   tzinfo=datetime.timezone.utc)
        self.assertEqual("2026-12-14T18:30:00Z", baseline.utc_now_iso(moment))

    def test_an_aware_non_utc_instant_is_converted_to_utc(self):
        eastern = datetime.timezone(datetime.timedelta(hours=-5))
        moment = datetime.datetime(2026, 12, 14, 13, 30, 0, tzinfo=eastern)
        self.assertEqual("2026-12-14T18:30:00Z", baseline.utc_now_iso(moment))

    def test_lexicographic_order_is_chronological_order(self):
        moments = [
            datetime.datetime(2026, 12, 14, 9, 5, 0, tzinfo=datetime.timezone.utc),
            datetime.datetime(2026, 12, 14, 18, 30, 0, tzinfo=datetime.timezone.utc),
            datetime.datetime(2026, 12, 14, 18, 30, 1, tzinfo=datetime.timezone.utc),
            datetime.datetime(2027, 1, 1, 0, 0, 0, tzinfo=datetime.timezone.utc),
        ]
        rendered = [baseline.utc_now_iso(m) for m in moments]
        self.assertEqual(sorted(rendered), rendered)
        self.assertEqual(1, len({len(value) for value in rendered}))

    def test_the_live_clock_produces_the_same_shape(self):
        rendered = baseline.utc_now_iso()
        self.assertRegex(rendered, self.PATTERN)
        self.assertEqual(baseline.ISO_Z_WIDTH, len(rendered))

    def test_the_live_clock_raises_no_deprecation_warning(self):
        # datetime.utcnow() is deprecated and scheduled for removal; this is the test
        # that stops it coming back.
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            baseline.utc_now_iso()
            baseline._utc()
        self.assertEqual(
            [],
            [str(w.message) for w in caught if issubclass(w.category, DeprecationWarning)],
        )

    def test_a_recorded_call_timestamp_has_the_contract_shape(self):
        record = baseline.call_model(
            lambda prompt, adapter="replay", **kw: {"text": "x", "adapter": "replay", "calls": 1},
            "a prompt", "replay")[1]
        for field in ("started_at", "ended_at"):
            self.assertRegex(record[field], self.PATTERN)

    def test_no_deprecation_warning_from_a_whole_baseline_run(self):
        root = tempfile.mkdtemp(prefix="tracecase-warn-")
        self.addCleanup(shutil.rmtree, root, True)
        bundle = make_bundle(root)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            baseline.run_baseline(bundle, "stale-cache-01", FakeModel())
        self.assertEqual(
            [],
            [str(w.message) for w in caught if issubclass(w.category, DeprecationWarning)],
        )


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


# ---------------------------------------------------- telemetry and arm parity


class TimedModel(object):
    """A fake adapter that reports everything the ollama adapter reports."""

    def __init__(self, prompt_tokens=100, text=None, timings=True):
        self.prompt_tokens = prompt_tokens
        self.text = text or FakeModel.DEFAULT
        self.timings = timings
        self.calls = []

    def __call__(self, prompt, adapter="replay", max_tokens=1024, **kwargs):
        self.calls.append(prompt)
        reply = {
            "text": self.text,
            "adapter": adapter,
            "calls": 1,
            "model_reported": "qwen2.5:7b",
            "params": {"num_ctx": 8192, "temperature": 0.0, "seed": 0,
                       "num_predict": 1024},
            "runtime_s": 1.25,
            "usage": {"prompt_tokens": self.prompt_tokens, "completion_tokens": 40},
        }
        if self.timings:
            reply["timings_s"] = {
                "load_duration": 0.5, "prompt_eval_duration": 2.0,
                "eval_duration": 1.0, "total_duration": 3.5,
            }
        return reply


class TestBaselineRecordsTheSameTelemetry(BaselineTestCase):
    """The baseline writes the SAME telemetry object the agent writes per step."""

    def run_one(self, model, **kwargs):
        kwargs.setdefault("parameters", {"context_length": 8192})
        kwargs.setdefault("now", "2026-12-14T19:00:00Z")
        return baseline.run_baseline(self.bundle, "stale-cache-01", model,
                                     adapter="ollama", **kwargs)

    def long_bundle(self):
        """A bundle whose prompt is long enough that it COULD have collapsed.

        Needed because the truncation check has two halves: a provider count
        at the collapse size AND a prompt whose own length implies more than
        the whole window. A short prompt reporting num_ctx/2 tokens has not
        been cut -- it is just short -- and the check correctly says so. A
        test that fed a short prompt and expected "truncated" would be
        asserting a false positive.
        """
        import shutil

        big = os.path.join(self.root, "bundle-long")
        shutil.copytree(self.bundle, big)
        path = os.path.join(big, "logs", "api.log")
        with open(path) as handle:
            lines = handle.read()
        with open(path, "w") as handle:
            handle.write(lines * 200)
        return big

    def test_every_schema_key_is_present(self):
        record = self.run_one(TimedModel())
        telemetry = record["model_calls"][0]["telemetry"]
        self.assertEqual(sorted(baseline.TELEMETRY_KEYS), sorted(telemetry))

    def test_the_four_provider_durations_and_the_token_counts_are_exposed(self):
        telemetry = self.run_one(TimedModel())["model_calls"][0]["telemetry"]
        self.assertEqual(0.5, telemetry["load_duration_s"])
        self.assertEqual(2.0, telemetry["prompt_eval_duration_s"])
        self.assertEqual(1.0, telemetry["eval_duration_s"])
        self.assertEqual(3.5, telemetry["total_duration_s"])
        self.assertEqual(100, telemetry["prompt_tokens"])
        self.assertEqual(40, telemetry["completion_tokens"])
        self.assertIsNotNone(telemetry["latency_s"])

    def test_a_duration_the_provider_omits_is_null_not_zero(self):
        telemetry = self.run_one(TimedModel(timings=False))["model_calls"][0]["telemetry"]
        for field in ("load_duration_s", "prompt_eval_duration_s", "eval_duration_s",
                      "total_duration_s"):
            self.assertIsNone(telemetry[field], field)

    def test_served_by_is_the_adapter_that_actually_answered(self):
        telemetry = self.run_one(TimedModel())["model_calls"][0]["telemetry"]
        self.assertEqual("ollama", telemetry["served_by"])

    def test_prompt_size_and_budget_are_both_recorded(self):
        model = TimedModel()
        record = self.run_one(model)
        telemetry = record["model_calls"][0]["telemetry"]
        shared = harness.context_budget_for_num_ctx(8192)
        self.assertEqual(len(model.calls[0]), telemetry["prompt_chars"])
        self.assertEqual(record["prompt_chars"], telemetry["prompt_chars"])
        self.assertEqual(shared["prompt_char_budget"], telemetry["prompt_char_budget"])
        self.assertEqual(shared["input_token_ceiling"], telemetry["input_token_ceiling"])

    def test_a_collapsed_prompt_is_recorded_as_truncated(self):
        """Simulates the COLLAPSE SIGNATURE, not a count at the ceiling.

        Measured 2026-12-17: a prompt over num_ctx does not report a count at
        or above the ceiling. It collapses to num_ctx/2 and reports THAT --
        4,098 at num_ctx 8192, which is well under the 7,168-token ceiling.
        An earlier version of this test fed in prompt_tokens == ceiling,
        which under the corrected model is simply a prompt that used its
        budget, and is not truncation at all.
        """
        collapse = harness.context_budget_for_num_ctx(8192)["collapse_token_count"]
        record = baseline.run_baseline(
            self.long_bundle(), "stale-cache-01",
            TimedModel(prompt_tokens=collapse + 2), adapter="ollama",
            parameters={"context_length": 8192}, now="2026-12-14T19:00:00Z",
            budget_chars=10 ** 7,
        )
        telemetry = record["model_calls"][0]["telemetry"]
        self.assertGreater(telemetry["prompt_chars"], 8192 * 2.26)
        self.assertTrue(telemetry["truncated"])
        self.assertTrue(any("TRUNCATED" in problem for problem in record["problems"]))

    def test_a_count_at_the_ceiling_is_a_full_budget_not_a_truncation(self):
        ceiling = harness.context_budget_for_num_ctx(8192)["input_token_ceiling"]
        telemetry = self.run_one(
            TimedModel(prompt_tokens=ceiling)
        )["model_calls"][0]["telemetry"]
        self.assertFalse(telemetry["truncated"])

    def test_no_token_count_means_unknown_not_untruncated(self):
        model = TimedModel()
        model.prompt_tokens = None
        telemetry = self.run_one(model)["model_calls"][0]["telemetry"]
        self.assertIsNone(telemetry["truncated"])

    def test_a_failed_call_still_carries_telemetry(self):
        def explode(prompt, adapter="replay", **kwargs):
            raise RuntimeError("the daemon is not running")

        record = self.run_one(explode)
        telemetry = record["model_calls"][0]["telemetry"]
        self.assertIsNotNone(telemetry["prompt_chars"])
        self.assertIn("the daemon is not running", telemetry["model_error"])

    def test_the_harness_reads_the_baseline_telemetry_through_one_code_path(self):
        record = self.run_one(TimedModel())
        out_dir = os.path.join(self.root, "results", "baseline")
        harness.write_json(os.path.join(out_dir, "%s.json" % record["run_id"]), record)
        runs, problems = harness.load_baseline_runs(out_dir)
        self.assertEqual(1, len(runs))
        telemetry = runs[0]["telemetry"]
        self.assertTrue(telemetry["telemetry_present"])
        self.assertEqual("none", telemetry["truncation_status"])
        self.assertTrue(telemetry["reportable_as_clean"])
        self.assertEqual(100, telemetry["prompt_tokens_max"])
        self.assertEqual(0.5, telemetry["load_duration_s_total"])

    def test_a_truncated_baseline_run_is_flagged_by_the_harness(self):
        collapse = harness.context_budget_for_num_ctx(8192)["collapse_token_count"]
        record = baseline.run_baseline(
            self.long_bundle(), "stale-cache-01",
            TimedModel(prompt_tokens=collapse + 2), adapter="ollama",
            parameters={"context_length": 8192}, now="2026-12-14T19:00:00Z",
            budget_chars=10 ** 7,
        )
        out_dir = os.path.join(self.root, "results", "baseline")
        harness.write_json(os.path.join(out_dir, "%s.json" % record["run_id"]), record)
        runs, _ = harness.load_baseline_runs(out_dir)
        aggregate = harness.aggregate_arm_telemetry([runs[0]["telemetry"]])
        self.assertEqual(1, aggregate["runs_truncated"])
        self.assertEqual(0, aggregate["clean_aggregate"]["runs"])
        self.assertIsNone(aggregate["clean_aggregate"]["prompt_tokens_mean"])


class TestRunConfigIsRecorded(BaselineTestCase):
    def test_the_run_config_names_the_shared_ceiling_and_budget(self):
        record = baseline.run_baseline(
            self.bundle, "stale-cache-01", TimedModel(), adapter="ollama",
            parameters={"context_length": 8192}, now="2026-12-14T19:00:00Z")
        shared = harness.context_budget_for_num_ctx(8192)
        config = record["run_config"]
        self.assertEqual(8192, config["num_ctx"])
        self.assertEqual(shared["input_token_ceiling"], config["input_token_ceiling"])
        self.assertEqual(shared["prompt_char_budget"], config["prompt_char_budget"])
        self.assertIn("agent.model", config["budget_source"])
        self.assertEqual(1, config["step_budget"])

    def test_the_record_is_json_serialisable(self):
        record = baseline.run_baseline(
            self.bundle, "stale-cache-01", TimedModel(), adapter="ollama",
            parameters={"context_length": 8192}, now="2026-12-14T19:00:00Z")
        json.dumps(record)  # a module object leaking into the record would raise


class TestArmParityOfTheCharBudget(BaselineTestCase):
    """Experiment B holds the prompt to the shared budget; A deliberately does not."""

    def test_experiment_b_caps_the_prompt_at_the_shared_budget(self):
        budget = harness.context_budget_for_num_ctx(8192)["prompt_char_budget"]
        record = baseline.run_baseline(
            self.bundle, "stale-cache-01", TimedModel(), adapter="ollama",
            experiment="B", budget_chars=baseline.derive_budget_chars(8192),
            parameters={"context_length": 8192}, now="2026-12-14T19:00:00Z")
        self.assertTrue(record["run_config"]["budget_enforced_on_prompt"])
        self.assertLessEqual(record["prompt_chars"], budget)

    def test_experiment_a_is_not_capped_and_says_so(self):
        record = baseline.run_baseline(
            self.bundle, "stale-cache-01", TimedModel(), adapter="ollama",
            experiment="A", parameters={"context_length": 8192},
            now="2026-12-14T19:00:00Z")
        self.assertFalse(record["run_config"]["budget_enforced_on_prompt"])

    def test_evidence_that_did_not_fit_is_named_not_just_counted(self):
        bundle, _ = baseline.read_bundle(self.bundle)
        _, info = baseline.build_prompt(bundle, max_chars=900)
        self.assertTrue(info["truncated"])
        self.assertGreater(info["evidence_omitted"], 0)
        self.assertEqual(info["evidence_omitted"], len(info["evidence_omitted_ids"]))
        self.assertEqual(info["evidence_total"],
                         info["evidence_included_full"] + info["evidence_omitted"])

    def test_nothing_is_omitted_when_everything_fits(self):
        bundle, _ = baseline.read_bundle(self.bundle)
        _, info = baseline.build_prompt(bundle, max_chars=0)
        self.assertEqual(0, info["evidence_omitted"])
        self.assertEqual([], info["evidence_omitted_ids"])


if __name__ == "__main__":
    unittest.main()


class TestAParseFailureSaysWhatActuallyFailed(unittest.TestCase):
    """C-020.

    Four of the eleven experiment-B baseline records carry `diagnosis: null`
    with a parse_failure whose reason contradicted the raw text sitting beside
    it. Two said "a JSON object was present but carried no 'diagnosis' key"
    over text whose first key is `"diagnosis"`. Two said the response "was not
    the JSON object the prompt asked for" and then quoted a prefix that is
    exactly that object.

    Neither message changed any number -- `diagnosis` was correctly None in
    all four, because a response that does not parse was not read. But a
    reason string that a reader can disprove by looking at the field next to
    it is worse than no reason string: it invites the conclusion that the
    model produced nothing, when what happened is that the model produced
    something the parser could not finish reading.

    The preserved records still carry the old messages. They are evidence of
    what was run and are not edited; the difference is documented in
    docs/BASELINE-CITATION-CORRECTION.md.
    """

    def test_an_unparseable_block_is_not_reported_as_a_missing_key(self):
        # The real bad-config-deploy-02 shape: a key inside the evidence array.
        raw = ('{"diagnosis": "checkout write timed out", "evidence": '
               '["checkout write timed out", "db.wait_event": "Lock"]}')
        diagnosis, reason = baseline.extract_diagnosis(raw)
        self.assertIsNone(diagnosis)
        self.assertIn("did not parse as JSON", reason)
        self.assertNotIn("carried no 'diagnosis' key", reason)

    def test_a_real_missing_key_still_says_missing_key(self):
        diagnosis, reason = baseline.extract_diagnosis('{"summary": "something"}')
        self.assertIsNone(diagnosis)
        self.assertIn("carried no 'diagnosis' key", reason)

    def test_a_response_cut_off_mid_object_says_it_was_cut_off(self):
        # The real bad-config-deploy-01 shape: a repetition loop in the
        # evidence array running past num_predict.
        raw = '{"diagnosis": "x", "evidence": ["a", "a", "a", "a"'
        diagnosis, reason = baseline.extract_diagnosis(raw)
        self.assertIsNone(diagnosis)
        self.assertIn("cut off before it closed", reason)
        self.assertIn("unclosed brace", reason)

    def test_genuinely_unrelated_text_still_says_it_is_not_the_object(self):
        diagnosis, reason = baseline.extract_diagnosis("I think the cache is stale.")
        self.assertIsNone(diagnosis)
        self.assertIn("was not the JSON object", reason)

    def test_the_fix_changes_no_diagnosis_on_any_preserved_record(self):
        """The whole point: reason strings moved, answers did not."""
        results = os.path.join(PROJECT_ROOT, "results", "baseline-B")
        if not os.path.isdir(results):
            self.skipTest("no experiment-B baseline results on disk")
        checked = 0
        for name in sorted(os.listdir(results)):
            if not name.endswith(".json"):
                continue
            with open(os.path.join(results, name), encoding="utf-8") as handle:
                record = json.load(handle)
            recomputed, _reason = baseline.extract_diagnosis(
                record.get("raw_response"))
            self.assertEqual(
                record.get("diagnosis"), recomputed,
                "%s: the stored diagnosis no longer reproduces" % name)
            checked += 1
        self.assertEqual(11, checked)


class TestTheBaselineQuotesWithoutCiting(unittest.TestCase):
    """C-020. The distinction the reported numbers collapsed.

    `claims` is hard-coded to `[]` for this arm and that is correct: a claim
    is an assertion plus a `cites` list of record ids the checker can resolve,
    and the baseline emits no record ids. But every one of the eleven
    experiment-B baseline responses carries a non-empty `evidence` array of
    strings lifted out of the bundle. "0 claims" is true; "cited nothing" is
    not, and eval/DEV-RESULTS.md said the second.
    """

    def test_claims_is_empty_by_construction_not_by_accident(self):
        import inspect as _inspect
        source = _inspect.getsource(baseline.run_baseline)
        self.assertIn('"claims": []', source)

    def test_every_preserved_b_baseline_response_quotes_something(self):
        results = os.path.join(PROJECT_ROOT, "results", "baseline-B")
        if not os.path.isdir(results):
            self.skipTest("no experiment-B baseline results on disk")
        empty = []
        for name in sorted(os.listdir(results)):
            if not name.endswith(".json"):
                continue
            with open(os.path.join(results, name), encoding="utf-8") as handle:
                record = json.load(handle)
            if '"evidence"' not in (record.get("raw_response") or ""):
                empty.append(name)
            self.assertEqual([], record.get("claims"))
        self.assertEqual(
            [], empty,
            "records whose raw response carries no evidence field; if this "
            "fires, the correction in docs/BASELINE-CITATION-CORRECTION.md "
            "needs its counts recomputed")

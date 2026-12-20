"""Tests for the loop and the model seam (CONTRACT.md 2.5, 3.1).

The one that matters most is
    TestModelDoesNotDecideWhenToStop.test_model_saying_done_does_not_stop_the_loop

Every test here is offline and deterministic: the model adapter is always
`replay` reading a hand-written transcript from tests/fixtures/transcripts/,
and both `now` and `clock` are injected, so nothing reads the wall clock and
nothing opens a socket (non-negotiables 1 and 5).
"""

from __future__ import annotations

import hashlib
import inspect
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent import loop as loop_module  # noqa: E402
from agent import model as model_module  # noqa: E402
from agent import policy  # noqa: E402
from agent import tools as tools_pkg  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(HERE)
RUN_DIR = os.path.join(HERE, "fixtures", "run-stale-cache-01")
TRANSCRIPTS = os.path.join(HERE, "fixtures", "transcripts")
SHIPPED_TRANSCRIPTS = os.path.join(PROJECT_ROOT, "evidence", "transcripts")

FIXED_NOW = "2026-12-14T18:30:00Z"
#: The same instant as an aware datetime, for modules whose clock seam takes
#: a datetime rather than a string (the gate). Matches T0 in test_gate.py.
GATE_T0 = datetime(2026, 12, 14, 18, 31, 0, tzinfo=timezone.utc)


def transcript(name):
    return os.path.join(TRANSCRIPTS, "%s.json" % name)


class FakeClock(object):
    """A monotonic clock that returns a scripted list of readings.

    The last reading repeats forever, so a test only has to script as far as
    the moment it cares about. Injecting this is what lets the time-budget
    test be exact instead of sleeping.
    """

    def __init__(self, readings):
        self.readings = list(readings)
        self.index = 0

    def __call__(self):
        value = self.readings[min(self.index, len(self.readings) - 1)]
        self.index += 1
        return value


def fixed_now():
    return FIXED_NOW


def run_with(name, **overrides):
    """Run the loop against a transcript fixture, in memory by default."""
    kwargs = dict(
        run_dir=RUN_DIR,
        scenario_id="stale-cache-01",
        adapter="replay",
        transcript=transcript(name),
        now=fixed_now,
        clock=FakeClock([0.0]),
        write=False,
    )
    kwargs.update(overrides)
    return loop_module.run(**kwargs)


# ---------------------------------------------------------------------------
# the headline requirement
# ---------------------------------------------------------------------------

class TestModelDoesNotDecideWhenToStop(unittest.TestCase):
    def test_model_saying_done_does_not_stop_the_loop(self):
        """The model says "done" on every single turn. The loop must not stop.

        The `premature-done` transcript concludes immediately and keeps
        concluding, never calling a tool, so there is no evidence and its one
        claim cites nothing. If the loop took the model's word for it, the run
        would end at step 1 with stop_reason "supported". It must instead run
        the budget out.
        """
        manifest = run_with("premature-done", step_budget=4)

        # It did NOT stop when told to.
        self.assertNotEqual(manifest["stop_reason"], "supported")
        self.assertEqual(manifest["stop_reason"], "step_budget")
        # It kept going for the whole budget: every "done" was rejected.
        self.assertEqual(manifest["steps_used"], 4)
        self.assertEqual(manifest["step_budget"], 4)
        # Nothing was collected and nothing was claimed.
        self.assertEqual(manifest["evidence_count"], 0)
        self.assertEqual(manifest["tool_calls"], [])
        self.assertEqual(manifest["exit_code"], policy.EXIT_PARTIAL)

    def test_a_conclusion_with_fabricated_citations_is_rejected(self):
        """Citing ev-0099, which this run never collected, is not support."""
        manifest = run_with("fabricated-citation", step_budget=4)
        self.assertNotEqual(manifest["stop_reason"], "supported")
        self.assertEqual(manifest["exit_code"], policy.EXIT_PARTIAL)
        # It did read the deploys, so evidence exists -- just not the cited id.
        self.assertEqual(manifest["evidence_count"], 3)

    def test_supported_is_decided_by_code_not_by_the_model(self):
        """`supported()` is pure and has no model in it."""
        evidence = [{"evidence_id": "ev-0001"}, {"evidence_id": "ev-0002"}]
        good = [{"claim_id": "cl-001", "text": "a", "cites": ["ev-0001"]}]

        self.assertEqual(loop_module.supported(good, evidence), (True, None))
        # No claims at all.
        self.assertFalse(loop_module.supported([], evidence)[0])
        self.assertFalse(loop_module.supported(None, evidence)[0])
        # A claim that cites nothing.
        self.assertFalse(
            loop_module.supported(
                [{"claim_id": "cl-001", "text": "a", "cites": []}], evidence
            )[0]
        )
        # A claim that cites something we never read.
        self.assertFalse(
            loop_module.supported(
                [{"claim_id": "cl-001", "text": "a", "cites": ["ev-0099"]}], evidence
            )[0]
        )
        # A claim with no text.
        self.assertFalse(
            loop_module.supported(
                [{"claim_id": "cl-001", "text": "   ", "cites": ["ev-0001"]}], evidence
            )[0]
        )
        # Too little evidence to be a cause at all.
        self.assertFalse(loop_module.supported(good, evidence[:1])[0])

    def test_supported_never_touches_support_label(self):
        # CONTRACT.md 2.2: support_label is "never set by code".
        claims = [
            {"claim_id": "cl-001", "text": "a", "cites": ["ev-0001"], "support_label": None}
        ]
        loop_module.supported(claims, [{"evidence_id": "ev-0001"}, {"evidence_id": "ev-0002"}])
        self.assertIsNone(claims[0]["support_label"])


# ---------------------------------------------------------------------------
# a complete, supported investigation
# ---------------------------------------------------------------------------

class TestSupportedRun(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.manifest = loop_module.run(
            run_dir=RUN_DIR,
            scenario_id="stale-cache-01",
            run_id="test-supported-0001",
            adapter="replay",
            transcript=os.path.join(SHIPPED_TRANSCRIPTS, "stale-cache-01.json"),
            now=fixed_now,
            clock=FakeClock([0.0]),
            evidence_root=self.tmp,
        )
        self.folder = os.path.join(self.tmp, "runs", "test-supported-0001")

    def test_it_reaches_a_supported_conclusion(self):
        self.assertEqual(self.manifest["stop_reason"], "supported")
        self.assertEqual(self.manifest["exit_code"], policy.EXIT_OK)
        self.assertEqual(self.manifest["steps_used"], 6)
        self.assertEqual(self.manifest["evidence_count"], 8)
        self.assertLess(self.manifest["steps_used"], self.manifest["step_budget"])

    def test_every_tool_call_was_allowed(self):
        self.assertEqual(len(self.manifest["tool_calls"]), 5)
        for call in self.manifest["tool_calls"]:
            self.assertTrue(call["allowed"])
            self.assertIn(call["tool"], policy.ALLOWED_TOOL_NAMES)
            self.assertEqual(tuple(call), ("tool", "args", "allowed", "at"))

    def test_the_manifest_is_written_where_the_contract_says(self):
        # CONTRACT.md 2.5: evidence/runs/<run_id>/manifest.json
        path = os.path.join(self.folder, "manifest.json")
        self.assertTrue(os.path.isfile(path))
        with open(path, "r", encoding="utf-8") as handle:
            on_disk = json.load(handle)
        self.assertEqual(on_disk, self.manifest)

    def test_every_claim_cites_evidence_that_exists(self):
        with open(os.path.join(self.folder, "claims.json"), "r", encoding="utf-8") as h:
            claims = json.load(h)
        with open(os.path.join(self.folder, "evidence.json"), "r", encoding="utf-8") as h:
            evidence = json.load(h)
        known = {record["evidence_id"] for record in evidence}
        self.assertEqual(len(claims), 4)
        for claim in claims:
            self.assertEqual(
                list(claim),
                ["claim_id", "text", "cites", "citation_status", "support_label"],
            )
            self.assertTrue(claim["cites"])
            for cite in claim["cites"]:
                self.assertIn(cite, known)

    def test_the_loop_leaves_the_checker_and_the_human_their_jobs(self):
        with open(os.path.join(self.folder, "claims.json"), "r", encoding="utf-8") as h:
            claims = json.load(h)
        for claim in claims:
            # The checker sets this (CONTRACT.md 3.3); the loop must not.
            # null, never a verdict (C-005).
            self.assertIsNone(claim["citation_status"])
            # A human sets this (CONTRACT.md 2.2); code must never.
            self.assertIsNone(claim["support_label"])

    def test_a_supported_run_mints_a_proposal_id(self):
        # C-002: the loop mints the id and puts it in draft.json; the gate
        # still builds and fingerprints the Proposal itself (CONTRACT.md 3.4).
        self.assertEqual(self.manifest["proposal_id"], loop_module.DRAFT_PROPOSAL_ID)
        self.assertEqual(self.manifest["proposal_id"], "pr-0001")

    def test_the_run_folder_holds_what_the_next_module_needs(self):
        for name in ("manifest.json", "evidence.json", "claims.json",
                     "steps.json", "draft.json"):
            self.assertTrue(os.path.isfile(os.path.join(self.folder, name)), name)

    def test_the_service_run_folder_was_not_modified(self):
        # Read-only against the service (non-negotiable 4).
        self.assertFalse(os.path.exists(os.path.join(RUN_DIR, "runs")))
        self.assertEqual(
            sorted(os.listdir(RUN_DIR)), ["deploys", "logs", "traces"]
        )


# ---------------------------------------------------------------------------
# answer leakage: the model must never be told which failure it is looking at
# ---------------------------------------------------------------------------

#: Several scenarios, not one, so the test cannot pass by accident on a single
#: hard-coded string. `true_cause` is the ground truth from the fault
#: catalogue's shape (CONTRACT.md 4) -- written before any run and never shown
#: to the agent.
LEAKAGE_SCENARIOS = [
    {
        "scenario_id": "stale-cache-01",
        "family": "stale-cache",
        "true_cause": "the price cache kept serving a value written before the update",
    },
    {
        "scenario_id": "exhausted-connection-pool-02",
        "family": "exhausted-connection-pool",
        "true_cause": "the database connection pool was exhausted by a slow query",
    },
    {
        "scenario_id": "bad-config-deploy-02",
        "family": "bad-config-deploy",
        "true_cause": "a deploy shipped a malformed timeout value",
    },
]


class TestPromptNeverIdentifiesTheScenario(unittest.TestCase):
    """CONTRACT.md 5 depends on the agent not being told the answer.

    Naming the scenario in the prompt hands over the answer family before the
    first log line is read, and on a trap scenario -- where the alert names
    the wrong subsystem on purpose -- it destroys the trap. Every number the
    evaluation produces would then be measuring the label.

    These tests run the real loop and capture every prompt it builds.
    """

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def _run_capturing_prompts(self, scenario_id, transcript_name, **overrides):
        """Run the loop with the run folder NAMED AFTER THE SCENARIO.

        That naming is the point: it is how real fault folders are laid out
        (faults/scenarios/<scenario_id>/), so it exercises the path-leak
        channel as well as the prompt header.
        """
        run_dir = os.path.join(self.tmp, scenario_id)
        shutil.copytree(RUN_DIR, run_dir)

        prompts = []
        real_complete = model_module.complete

        def recording(prompt, **kwargs):
            prompts.append(prompt)
            return real_complete(prompt, **kwargs)

        model_module.complete = recording
        try:
            kwargs = dict(
                run_dir=run_dir,
                scenario_id=scenario_id,
                adapter="replay",
                transcript=transcript(transcript_name),
                now=fixed_now,
                clock=FakeClock([0.0]),
                write=False,
            )
            kwargs.update(overrides)
            manifest = loop_module.run(**kwargs)
        finally:
            model_module.complete = real_complete
        return manifest, prompts, run_dir

    def _assert_clean(self, prompts, scenario, run_dir):
        self.assertTrue(prompts, "no prompts were captured")
        needles = [
            scenario["scenario_id"],
            scenario["family"],
            run_dir,
            os.path.basename(run_dir),
        ]
        # Ground truth, word by word: a leak does not have to be verbatim.
        needles += [
            word
            for word in scenario["true_cause"].split()
            if len(word) > 6 and word not in ("connection",)
        ]
        for index, prompt in enumerate(prompts):
            for needle in needles:
                self.assertNotIn(
                    needle,
                    prompt,
                    "prompt %d leaked %r for %s"
                    % (index, needle, scenario["scenario_id"]),
                )

    def test_no_prompt_names_the_scenario_on_a_clean_run(self):
        for scenario in LEAKAGE_SCENARIOS:
            with self.subTest(scenario=scenario["scenario_id"]):
                _m, prompts, run_dir = self._run_capturing_prompts(
                    scenario["scenario_id"],
                    "abstain",
                    transcript=os.path.join(
                        SHIPPED_TRANSCRIPTS, "stale-cache-01.json"
                    ),
                )
                self._assert_clean(prompts, scenario, run_dir)

    def test_no_prompt_names_the_scenario_through_the_error_path(self):
        # The tool-error transcript asks for services that do not exist. A
        # failed read used to echo the absolute path, which contains the
        # scenario folder name -- a leak that only ever fires on the error
        # path, where nobody looks.
        for scenario in LEAKAGE_SCENARIOS:
            with self.subTest(scenario=scenario["scenario_id"]):
                _m, prompts, run_dir = self._run_capturing_prompts(
                    scenario["scenario_id"],
                    "tool-error",
                    step_budget=6,
                    max_tool_errors=99,
                )
                self._assert_clean(prompts, scenario, run_dir)

    def test_no_prompt_names_the_scenario_through_a_refusal(self):
        for scenario in LEAKAGE_SCENARIOS:
            with self.subTest(scenario=scenario["scenario_id"]):
                _m, prompts, run_dir = self._run_capturing_prompts(
                    scenario["scenario_id"], "denied-tool", step_budget=6
                )
                self._assert_clean(prompts, scenario, run_dir)

    def test_no_prompt_names_the_transcript_when_it_runs_out(self):
        # The replay transcript is named after the scenario, and an exhausted
        # transcript used to report its own path back to the loop, which fed
        # it into the journal and then into the next prompt.
        for scenario in LEAKAGE_SCENARIOS:
            with self.subTest(scenario=scenario["scenario_id"]):
                _m, prompts, run_dir = self._run_capturing_prompts(
                    scenario["scenario_id"], "messy-output", step_budget=8
                )
                self._assert_clean(prompts, scenario, run_dir)
                self.assertNotIn("messy-output", "\n".join(prompts))

    def test_build_prompt_cannot_be_handed_a_scenario_id(self):
        # Structural, not behavioural: the parameter is gone, so a future edit
        # cannot casually render it.
        names = list(
            inspect.signature(loop_module.build_prompt).parameters
        )
        self.assertEqual(
            names,
            ["evidence", "journal", "step", "step_budget", "inventory",
             "char_budget", "prompt_version"],
        )
        # The planned form is the one the loop actually calls, so it is held
        # to the same rule -- a parameter added there would never be caught
        # by checking this function alone.
        planned = list(
            inspect.signature(loop_module.build_prompt_planned).parameters
        )
        self.assertEqual(
            planned,
            ["evidence", "journal", "step", "step_budget", "inventory",
             "char_budget", "prompt_version"],
        )
        # `prompt_version` selects WHICH worked example is rendered (P-1 or
        # P-2, docs/PROMPT-VERSIONS.md). It is a closed set of two literals
        # validated by resolve_prompt_version, so it cannot carry a scenario
        # id either: an unrecognised value raises rather than reaching the
        # prompt. tests/test_prompt_versions.py checks both versions against
        # every scenario_id and true_cause in the catalogue.
        for name in ("scenario_id", "family", "true_cause"):
            self.assertNotIn(name, planned)
        # The point of the test: no parameter carries scenario identity.
        # `inventory` is a directory listing of the run folder's contents,
        # which is a different kind of thing -- see
        # TestPromptNeverIdentifiesTheScenario.test_the_inventory_itself_leaks_nothing.
        self.assertNotIn("scenario_id", names)
        self.assertNotIn("family", names)
        self.assertNotIn("true_cause", names)

    def test_the_manifest_still_records_the_scenario_for_scoring(self):
        # Removing it from the prompt must not remove it from the record --
        # the evaluation needs it (CONTRACT.md 2.5).
        manifest, prompts, _run_dir = self._run_capturing_prompts(
            "stale-cache-01",
            "abstain",
            transcript=os.path.join(SHIPPED_TRANSCRIPTS, "stale-cache-01.json"),
        )
        self.assertEqual(manifest["scenario_id"], "stale-cache-01")
        self.assertNotIn("stale-cache-01", "\n".join(prompts))

    def test_the_neutral_framing_is_still_a_usable_brief(self):
        # Removing the id must not leave the model with no task description.
        prompt = loop_module.build_prompt([], [], 1, 12)
        self.assertIn("investigating a failure", prompt)
        self.assertIn("cite", prompt)
        for name in policy.ALLOWED_TOOL_NAMES:
            self.assertIn(name, prompt)

    def test_the_inventory_itself_leaks_nothing(self):
        # The inventory is new prompt surface, so it needs the same guarantee
        # as the rest: it may say what EXISTS, never what is wrong or which
        # scenario this is.
        for scenario in LEAKAGE_SCENARIOS:
            with self.subTest(scenario=scenario["scenario_id"]):
                run_dir = os.path.join(self.tmp, "inv-" + scenario["scenario_id"])
                shutil.copytree(RUN_DIR, run_dir)
                inventory = tools_pkg.run_inventory(run_dir)
                rendered = loop_module.build_prompt([], [], 1, 12, inventory=inventory)

                # It is genuinely populated -- otherwise this proves nothing.
                self.assertIn("api", inventory["services"])
                self.assertEqual(inventory["deploy_count"], 3)
                self.assertIn("WHAT THIS RUN CONTAINS", rendered)

                for needle in (
                    scenario["scenario_id"],
                    scenario["family"],
                    run_dir,
                    os.path.basename(run_dir),
                ):
                    self.assertNotIn(needle, rendered)
                    self.assertNotIn(needle, json.dumps(inventory))

    def test_the_inventory_never_reads_the_folder_name(self):
        # The structural reason it cannot leak: every value comes from inside
        # the run folder, and the scenario id is the folder itself.
        run_dir = os.path.join(self.tmp, "bad-config-deploy-02")
        shutil.copytree(RUN_DIR, run_dir)
        inventory = tools_pkg.run_inventory(run_dir)
        self.assertEqual(inventory["services"], ["api", "worker"])
        self.assertEqual(inventory["trace_ids"], ["9f3a1c77d2b44e01"])
        self.assertNotIn("bad-config-deploy-02", json.dumps(inventory))


class TestLoopWritesNoVerdict(unittest.TestCase):
    """docs/CONTRACT-CHANGES.md C-005, and CONTRACT.md 2.2.

    `citation_status` is set by the checker, in code. `support_label` is set
    by a human. The loop is entitled to write neither, and the value it does
    write must be distinguishable from all three verdicts -- not one of them
    wearing the word "placeholder".

    General over every claim of every run, not a single hard-coded case: the
    defect this replaces was uniform across four claims and a test pinned to
    one of them would have passed just as happily.
    """

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def _claims_from_disk(self, run_id, transcript_path, **overrides):
        kwargs = dict(
            run_dir=RUN_DIR,
            scenario_id="stale-cache-01",
            run_id=run_id,
            adapter="replay",
            transcript=transcript_path,
            now=fixed_now,
            clock=FakeClock([0.0]),
            evidence_root=os.path.join(self.tmp, run_id),
        )
        kwargs.update(overrides)
        loop_module.run(**kwargs)
        path = os.path.join(
            self.tmp, run_id, "runs", run_id, "claims.json"
        )
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)

    def test_every_claim_on_disk_has_a_null_citation_status(self):
        claims = self._claims_from_disk(
            "verdict-0001", os.path.join(SHIPPED_TRANSCRIPTS, "stale-cache-01.json")
        )
        self.assertTrue(claims, "the run produced no claims to check")
        for claim in claims:
            with self.subTest(claim=claim["claim_id"]):
                self.assertIsNone(claim["citation_status"])
                self.assertIsNone(claim["support_label"])

    def test_no_claim_ever_carries_a_verdict_string(self):
        # Stated as the prohibition itself, so it keeps holding if the null
        # sentinel is ever replaced by some other non-verdict value.
        claims = self._claims_from_disk(
            "verdict-0002", os.path.join(SHIPPED_TRANSCRIPTS, "stale-cache-01.json")
        )
        for claim in claims:
            self.assertNotIn(claim["citation_status"], loop_module.CITATION_VERDICTS)

    def test_the_prohibition_holds_across_several_transcripts(self):
        for index, name in enumerate(("abstain", "messy-output", "denied-tool")):
            with self.subTest(transcript=name):
                claims = self._claims_from_disk(
                    "verdict-multi-%d" % index, transcript(name), step_budget=6
                )
                for claim in claims:
                    self.assertIsNone(claim["citation_status"])
                    self.assertNotIn(
                        claim["citation_status"], loop_module.CITATION_VERDICTS
                    )

    def test_a_model_supplied_verdict_is_discarded(self):
        # The model does not get to grade its own citations either.
        claims = loop_module._number_claims(
            [
                {"text": "a", "cites": ["ev-0001"], "citation_status": "verified"},
                {"text": "b", "cites": ["ev-0002"], "citation_status": "mismatched"},
                {"text": "c", "cites": ["ev-0003"], "citation_status": "missing"},
            ]
        )
        self.assertEqual(len(claims), 3)
        for claim in claims:
            self.assertIsNone(claim["citation_status"])

    def test_null_is_distinguishable_from_every_verdict(self):
        # The property C-005 actually needs: "not yet checked" must not be
        # confusable with any conclusion.
        self.assertNotIn(None, loop_module.CITATION_VERDICTS)
        self.assertEqual(
            loop_module.CITATION_VERDICTS, ("verified", "missing", "mismatched")
        )

    def test_the_checker_still_fills_the_verdict_in(self):
        # Round trip: the loop leaves it null, the checker sets it. If this
        # fails, null broke the hand-off and the fix traded one bug for
        # another.
        gate_path = os.path.join(PROJECT_ROOT, "agent", "checker.py")
        if not os.path.isfile(gate_path):
            self.skipTest("agent/checker.py belongs to another workstream")
        from agent import checker

        run_id = "verdict-roundtrip"
        root = os.path.join(self.tmp, run_id)
        loop_module.run(
            run_dir=RUN_DIR,
            scenario_id="stale-cache-01",
            run_id=run_id,
            adapter="replay",
            transcript=os.path.join(SHIPPED_TRANSCRIPTS, "stale-cache-01.json"),
            now=fixed_now,
            clock=FakeClock([0.0]),
            evidence_root=root,
        )
        folder = os.path.join(root, "runs", run_id)
        with open(os.path.join(folder, "claims.json"), "r", encoding="utf-8") as h:
            claims = json.load(h)
        with open(os.path.join(folder, "evidence.json"), "r", encoding="utf-8") as h:
            evidence = json.load(h)
        for claim in claims:
            self.assertIsNone(claim["citation_status"])
        verified = checker.verify(claims, evidence, root=folder)
        for claim in verified:
            self.assertIn(claim["citation_status"], loop_module.CITATION_VERDICTS)
            # And the checker still does not touch the human's field.
            self.assertIsNone(claim["support_label"])


class TestPromptTeachesTheRealAffordances(unittest.TestCase):
    """The first live run died because the prompt hid what the tools can do.

    It called read_logs with service="service_name" -- a placeholder read as
    a value -- and query_traces with "tp-0001", an id of a shape that does
    not exist. Both were failures of the prompt, not of the model: the tools
    always worked with no arguments, and the run always knew which services
    and traces existed.
    """

    def setUp(self):
        self.inventory = tools_pkg.run_inventory(RUN_DIR)
        self.prompt = loop_module.build_prompt(
            [], [], 1, 12, inventory=self.inventory
        )

    def test_the_inventory_lists_services_traces_and_the_deploy_count(self):
        self.assertIn("services with logs: api, worker", self.prompt)
        self.assertIn("traces captured:    9f3a1c77d2b44e01", self.prompt)
        self.assertIn("deploy events:      3", self.prompt)

    def test_every_tool_states_its_zero_argument_behaviour(self):
        self.assertIn("EVERY ONE WORKS WITH NO ARGUMENTS", self.prompt)
        self.assertIn("with {} it returns the entire deploy history", self.prompt)
        self.assertIn("with {} it returns the spans of every trace", self.prompt)
        self.assertIn("with {} it reads the 'api' service", self.prompt)

    def test_every_tool_lists_its_optional_arguments(self):
        for name in policy.ALLOWED_TOOL_NAMES:
            for argument in policy.ALLOW_LIST[name]["optional_args"]:
                self.assertIn(argument, self.prompt)

    def test_no_placeholder_can_be_copied_as_a_value(self):
        # The exact defect: a token that looks like a slot and parses as a
        # string. "service_name" was copied verbatim into a tool call.
        for placeholder in (
            "service_name",
            "<service>",
            "<trace_id>",
            "trace_id_here",
            "your_service",
            '"args": {...}',
        ):
            self.assertNotIn(placeholder, self.prompt)

    def test_the_examples_use_real_values_from_this_run(self):
        # Each example is runnable as written against this very run folder.
        self.assertIn('{"tool": "read_deploys", "args": {}}', self.prompt)
        self.assertIn('{"service": "api"}', self.prompt)
        self.assertIn('{"trace_id": "9f3a1c77d2b44e01"}', self.prompt)

    def test_the_model_is_told_not_to_invent_identifiers(self):
        self.assertIn("Do not invent a", self.prompt)
        self.assertIn("call", self.prompt)

    def test_an_empty_run_falls_back_to_the_zero_argument_example(self):
        # No inventory means no real values to show, so the only example left
        # must still be valid rather than a placeholder.
        prompt = loop_module.build_prompt([], [], 1, 12, inventory=None)
        self.assertIn('{"tool": "read_deploys", "args": {}}', prompt)
        self.assertIn("services with logs: (none)", prompt)
        self.assertNotIn("service_name", prompt)

    def test_the_cite_example_uses_a_real_evidence_id_once_there_is_one(self):
        records = tools_pkg.dispatch(
            "read_deploys", run_dir=RUN_DIR, observed_at="2026-12-14T18:30:00Z"
        )
        prompt = loop_module.build_prompt(
            records, [], 2, 12, inventory=self.inventory
        )
        self.assertIn('"cites": ["%s"]' % records[0]["evidence_id"], prompt)

    def test_the_tools_really_do_work_with_no_arguments(self):
        # The prompt now promises this, so it had better be true.
        for name in policy.ALLOWED_TOOL_NAMES:
            with self.subTest(tool=name):
                records = tools_pkg.dispatch(
                    name, run_dir=RUN_DIR, observed_at="2026-12-14T18:30:00Z"
                )
                self.assertTrue(records, "%s returned nothing with no args" % name)

    def test_the_loop_passes_the_inventory_through(self):
        captured = []
        real = loop_module.build_prompt_planned

        def recording(*args, **kwargs):
            captured.append(kwargs.get("inventory"))
            return real(*args, **kwargs)

        loop_module.build_prompt_planned = recording
        try:
            loop_module.run(
                run_dir=RUN_DIR,
                scenario_id="stale-cache-01",
                adapter="replay",
                transcript=transcript("abstain"),
                now=fixed_now,
                clock=FakeClock([0.0]),
                write=False,
            )
        finally:
            loop_module.build_prompt_planned = real
        self.assertTrue(captured)
        self.assertEqual(captured[0]["services"], ["api", "worker"])
        self.assertEqual(captured[0]["deploy_count"], 3)


class TestRunInventory(unittest.TestCase):
    def test_a_missing_run_folder_is_an_empty_inventory_not_an_error(self):
        # A directory listing failing must not be what ends an investigation.
        inventory = tools_pkg.run_inventory("/no/such/folder")
        self.assertEqual(
            inventory, {"services": [], "trace_ids": [], "deploy_count": 0}
        )

    def test_none_and_empty_are_tolerated(self):
        for bad in (None, "", 0):
            self.assertEqual(tools_pkg.run_inventory(bad)["deploy_count"], 0)

    def test_a_malformed_deploy_file_counts_zero(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        os.makedirs(os.path.join(tmp, "deploys"))
        with open(os.path.join(tmp, "deploys", "deploys.json"), "w") as handle:
            handle.write("{not json")
        self.assertEqual(tools_pkg.run_inventory(tmp)["deploy_count"], 0)

    def test_it_reads_the_run_folder_and_nothing_above_it(self):
        inventory = tools_pkg.run_inventory(RUN_DIR)
        self.assertEqual(inventory["services"], ["api", "worker"])
        self.assertEqual(inventory["trace_ids"], ["9f3a1c77d2b44e01"])
        self.assertEqual(inventory["deploy_count"], 3)

    def test_it_is_sorted_and_therefore_reproducible(self):
        self.assertEqual(
            tools_pkg.run_inventory(RUN_DIR), tools_pkg.run_inventory(RUN_DIR)
        )
        self.assertEqual(
            tools_pkg.run_inventory(RUN_DIR)["services"],
            sorted(tools_pkg.run_inventory(RUN_DIR)["services"]),
        )


class TestScrub(unittest.TestCase):
    """`loop.scrub` is the backstop for the path-leak channel."""

    def test_it_replaces_the_run_folder_in_every_spelling(self):
        run_dir = "/tmp/faults/scenarios/stale-cache-01"
        for text in (
            "log file not found: /tmp/faults/scenarios/stale-cache-01/logs/a.log",
            "run folder /tmp/faults/scenarios/stale-cache-01 is missing",
        ):
            cleaned = loop_module.scrub(text, run_dir)
            self.assertNotIn("stale-cache-01", cleaned)

    def test_it_replaces_the_basename_alone(self):
        cleaned = loop_module.scrub(
            "scenario stale-cache-01 failed", "/tmp/stale-cache-01"
        )
        self.assertNotIn("stale-cache-01", cleaned)

    def test_any_remaining_path_like_token_goes_too(self):
        # The backstop: paths the loop never knew about.
        cleaned = loop_module.scrub(
            "could not open /var/other/exhausted-connection-pool-02/logs/db.log",
            "/tmp/unrelated",
        )
        self.assertNotIn("exhausted-connection-pool-02", cleaned)
        self.assertIn("<path>", cleaned)

    def test_ordinary_text_survives(self):
        # Over-scrubbing would make the journal useless to the model.
        cleaned = loop_module.scrub(
            "step 3 read_logs returned 4 records", "/tmp/stale-cache-01"
        )
        self.assertEqual(cleaned, "step 3 read_logs returned 4 records")

    def test_it_copes_with_no_run_dir(self):
        self.assertEqual(loop_module.scrub("plain text", None), "plain text")


# ---------------------------------------------------------------------------
# the hand-off to the gate (docs/CONTRACT-CHANGES.md C-002)
# ---------------------------------------------------------------------------

class TestRunFolderHandoff(unittest.TestCase):
    """C-002 pins the file names the loop writes and the gate reads.

    These are the cross-module tests: get a name, a key or a claim-id shape
    wrong here and the gate cannot build a proposal at all.
    """

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = self.tmp
        self.evidence_root = os.path.join(self.tmp, "evidence")
        self.run_id = "handoff-0001"
        self.manifest = loop_module.run(
            run_dir=RUN_DIR,
            scenario_id="stale-cache-01",
            run_id=self.run_id,
            adapter="replay",
            transcript=os.path.join(SHIPPED_TRANSCRIPTS, "stale-cache-01.json"),
            now=fixed_now,
            clock=FakeClock([0.0]),
            evidence_root=self.evidence_root,
        )
        self.folder = os.path.join(self.evidence_root, "runs", self.run_id)

    def _read(self, name):
        with open(os.path.join(self.folder, name), "r", encoding="utf-8") as handle:
            return json.load(handle)

    def test_draft_has_exactly_the_keys_c002_names(self):
        draft = self._read("draft.json")
        self.assertEqual(
            list(draft), ["proposal_id", "diagnosis", "action", "claims"]
        )

    def test_draft_fields_are_the_types_the_gate_expects(self):
        draft = self._read("draft.json")
        # gate.fingerprint(diagnosis, action, version) needs a real string and
        # a real action object, not None.
        self.assertIsInstance(draft["proposal_id"], str)
        self.assertIsInstance(draft["diagnosis"], str)
        self.assertTrue(draft["diagnosis"].strip())
        self.assertIsInstance(draft["action"], dict)
        self.assertEqual(set(draft["action"]), {"name", "target", "params"})
        self.assertIsInstance(draft["claims"], list)

    def test_draft_claims_are_claim_ids_that_exist_in_claims_json(self):
        # gate._cited_ids cross-references these against claims.json, so they
        # must be IDS, not Claim records, and every one must resolve.
        draft = self._read("draft.json")
        claims = self._read("claims.json")
        known = {claim["claim_id"] for claim in claims}
        self.assertTrue(draft["claims"])
        for claim_id in draft["claims"]:
            self.assertIsInstance(claim_id, str)
            self.assertIn(claim_id, known)
        self.assertEqual(sorted(draft["claims"]), sorted(known))

    def test_the_loop_never_writes_the_gates_files(self):
        # C-002: proposal.json is written by `gate show`, release.json by
        # `gate release`. The loop writing either would let an unapproved run
        # look approved.
        for name in ("proposal.json", "release.json"):
            self.assertFalse(
                os.path.exists(os.path.join(self.folder, name)),
                "the loop must not write %s" % name,
            )

    def test_the_run_folder_is_self_contained(self):
        # The checker re-resolves locators relative to THIS folder, so the
        # sources have to be in it. CONTRACT.md 6 relies on the same thing:
        # change-demo edits "a cited log line inside a copy of the run".
        self.assertEqual(
            sorted(os.listdir(self.folder)),
            ["claims.json", "deploys", "draft.json", "evidence.json", "logs",
             "manifest.json", "run-config.json", "steps.json", "traces"],
        )

    def test_the_snapshot_is_a_faithful_copy(self):
        # A snapshot that differed from what was read would break every
        # citation while looking fine.
        for name in ("logs/api.log", "logs/worker.log",
                     "traces/9f3a1c77d2b44e01.json", "deploys/deploys.json"):
            with open(os.path.join(RUN_DIR, name), "rb") as handle:
                original = handle.read()
            with open(os.path.join(self.folder, name), "rb") as handle:
                copied = handle.read()
            self.assertEqual(original, copied, name)

    def test_an_unsupported_run_writes_no_draft(self):
        # There is nothing to propose, so there must be no draft to approve.
        # `gate show` then refuses as "not ready" instead of asking a person to
        # approve a null diagnosis.
        other = os.path.join(self.tmp, "evidence2")
        manifest = loop_module.run(
            run_dir=RUN_DIR,
            scenario_id="stale-cache-01",
            run_id="unsupported-0001",
            adapter="replay",
            transcript=transcript("premature-done"),
            step_budget=3,
            now=fixed_now,
            clock=FakeClock([0.0]),
            evidence_root=other,
        )
        folder = os.path.join(other, "runs", "unsupported-0001")
        self.assertIsNone(manifest["proposal_id"])
        self.assertFalse(os.path.exists(os.path.join(folder, "draft.json")))
        # The rest of the hand-off is still written, so the run is auditable.
        for name in ("manifest.json", "evidence.json", "claims.json"):
            self.assertTrue(os.path.isfile(os.path.join(folder, name)), name)

    def test_claims_json_carries_support_label_null(self):
        # C-002 and CONTRACT.md 2.2. A human scores this later; neither the
        # loop nor the checker may populate it.
        for claim in self._read("claims.json"):
            self.assertIn("support_label", claim)
            self.assertIsNone(claim["support_label"])

    def test_no_transcript_can_make_the_loop_set_support_label(self):
        # Even if the model hands back a support_label, the loop drops it.
        # _number_claims rebuilds every Claim from scratch, which is why.
        claims = loop_module._number_claims(
            [
                {"text": "a", "cites": ["ev-0001"], "support_label": "supported"},
                {"text": "b", "cites": ["ev-0002"], "support_label": True},
            ]
        )
        for claim in claims:
            self.assertIsNone(claim["support_label"])
            self.assertIsNone(claim["citation_status"])

    def test_evidence_json_locators_resolve_to_the_recorded_hashes(self):
        # The property the checker re-tests across the whole system: 1-based
        # line numbers, and a sha256 of the exact unmodified bytes.
        evidence = self._read("evidence.json")
        checked = 0
        for record in evidence:
            if record["kind"] != "log_line":
                continue
            # Resolved against the RUN FOLDER, the way the checker does it.
            path = os.path.join(self.folder, record["locator"]["file"])
            with open(path, "r", encoding="utf-8", newline="") as handle:
                lines = handle.read().split("\n")
            line = lines[record["locator"]["line"] - 1]
            self.assertEqual(line, record["content"])
            self.assertEqual(
                hashlib.sha256(line.encode("utf-8")).hexdigest(), record["sha256"]
            )
            checked += 1
        self.assertEqual(checked, 4)


@unittest.skipUnless(
    os.path.isfile(os.path.join(PROJECT_ROOT, "agent", "gate.py")),
    "agent/gate.py belongs to another workstream and is not present",
)
class TestGateCanConsumeTheRunFolder(unittest.TestCase):
    """End-to-end: a real loop run, handed to the real gate.

    This is the only test here that reaches outside this workstream. It exists
    because C-002 is a coupling, and a coupling that nothing exercises is a
    coupling that breaks silently.
    """

    def test_gate_show_builds_a_proposal_from_a_loop_run(self):
        from agent import gate  # imported late so the skip above can fire

        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        run_id = "gate-handoff-0001"
        # The gate resolves evidence/runs/<run_id> under `root`, so the loop
        # has to write into <root>/evidence.
        loop_module.run(
            run_dir=RUN_DIR,
            scenario_id="stale-cache-01",
            run_id=run_id,
            adapter="replay",
            transcript=os.path.join(SHIPPED_TRANSCRIPTS, "stale-cache-01.json"),
            now=fixed_now,
            clock=FakeClock([0.0]),
            evidence_root=os.path.join(tmp, "evidence"),
        )
        # `now=` is not optional here even though `show` consults no window:
        # it stamps built_at from the real clock otherwise, and this test
        # becomes a time bomb the moment anyone extends it to approve or
        # release (both of which DO check the 30-minute window).
        proposal = gate.show(run_id, root=tmp, now=GATE_T0)

        self.assertEqual(proposal["proposal_id"], "pr-0001")
        self.assertEqual(proposal["run_id"], run_id)
        # A fingerprint was computed, which means every cited locator resolved
        # and every citation verified -- gate.show refuses otherwise.
        self.assertEqual(len(proposal["fingerprint"]), 64)
        self.assertTrue(proposal["claims"])


# ---------------------------------------------------------------------------
# stopping
# ---------------------------------------------------------------------------

class TestStopReasons(unittest.TestCase):
    def test_stop_reason_is_always_from_the_contract_set(self):
        self.assertEqual(
            loop_module.STOP_REASONS,
            ("supported", "insufficient_evidence", "step_budget",
             "time_budget", "tool_error"),
        )
        for name in ("premature-done", "fabricated-citation", "denied-tool",
                     "abstain", "tool-error", "messy-output"):
            manifest = run_with(name, step_budget=4)
            self.assertIn(manifest["stop_reason"], loop_module.STOP_REASONS, name)

    def test_step_budget_is_never_overrun(self):
        for budget in (1, 2, 3, 5):
            manifest = run_with("premature-done", step_budget=budget)
            self.assertEqual(manifest["steps_used"], budget)
            self.assertEqual(manifest["stop_reason"], "step_budget")

    def test_time_budget_stops_the_run(self):
        # Scripted readings: start at 0, one cheap step, then the clock jumps
        # past the budget. No sleeping, no real time.
        #
        # TWO readings per step, not one: the reading at the top of the
        # iteration serves both the budget check and the deadline handed to
        # the model, and a second is taken after the call returns so the step
        # can record how long that call actually took. Timing every call is
        # the point of C-009 -- a run where one call took 2904 seconds
        # recorded nothing at all about it.
        clock = FakeClock([0.0, 0.0, 0.1, 0.2, 0.5, 99.0])
        manifest = run_with(
            "premature-done", step_budget=12, time_budget_s=1.0, clock=clock
        )
        self.assertEqual(manifest["stop_reason"], "time_budget")
        self.assertEqual(manifest["steps_used"], 2)
        self.assertLess(manifest["steps_used"], manifest["step_budget"])

    def test_time_budget_is_checked_before_the_first_step(self):
        manifest = run_with(
            "premature-done", time_budget_s=0.0, clock=FakeClock([0.0])
        )
        self.assertEqual(manifest["stop_reason"], "time_budget")
        self.assertEqual(manifest["steps_used"], 0)

    def test_abstention_is_insufficient_evidence_and_partial(self):
        manifest = run_with("abstain", step_budget=6)
        self.assertEqual(manifest["stop_reason"], "insufficient_evidence")
        # Declining is not success: a 0 here would let an abstention be read
        # as a diagnosis (CONTRACT.md 5).
        self.assertEqual(manifest["exit_code"], policy.EXIT_PARTIAL)
        self.assertEqual(manifest["steps_used"], 2)

    def test_repeated_tool_errors_stop_the_run(self):
        manifest = run_with("tool-error", step_budget=6)
        self.assertEqual(manifest["stop_reason"], "tool_error")
        self.assertEqual(manifest["steps_used"], 2)
        self.assertEqual(manifest["evidence_count"], 0)

    def test_one_tool_error_is_survivable(self):
        manifest = run_with("tool-error", step_budget=6, max_tool_errors=99)
        # With a high tolerance the run survives both failures and reaches the
        # abstention on turn 3 instead of dying on turn 2.
        self.assertEqual(manifest["stop_reason"], "insufficient_evidence")
        self.assertEqual(manifest["steps_used"], 3)

    def test_a_wasted_step_costs_a_step_and_nothing_else(self):
        manifest = run_with("messy-output", step_budget=6)
        self.assertEqual(manifest["stop_reason"], "insufficient_evidence")
        self.assertEqual(manifest["steps_used"], 3)
        self.assertEqual(manifest["evidence_count"], 3)


# ---------------------------------------------------------------------------
# refusal inside the loop
# ---------------------------------------------------------------------------

class TestRefusalInsideTheLoop(unittest.TestCase):
    def setUp(self):
        self.manifest = run_with("denied-tool", step_budget=6)

    def test_the_denied_tool_is_recorded_as_not_allowed(self):
        first = self.manifest["tool_calls"][0]
        self.assertEqual(first["tool"], "run_shell")
        self.assertFalse(first["allowed"])

    def test_the_denied_tool_produced_no_evidence(self):
        # Three deploy records from the allowed call, and nothing from the
        # refused one.
        self.assertEqual(self.manifest["evidence_count"], 3)
        self.assertTrue(self.manifest["tool_calls"][1]["allowed"])
        self.assertEqual(self.manifest["tool_calls"][1]["tool"], "read_deploys")

    def test_the_run_exits_two(self):
        # CONTRACT.md 3.5: refused == 2. A refusal anywhere in the run shows up
        # in the exit code, even though the run carried on afterwards.
        self.assertEqual(self.manifest["exit_code"], policy.EXIT_REFUSED)

    def test_a_refusal_does_not_abort_the_investigation(self):
        self.assertEqual(self.manifest["steps_used"], 3)
        self.assertEqual(self.manifest["stop_reason"], "insufficient_evidence")


# ---------------------------------------------------------------------------
# the manifest
# ---------------------------------------------------------------------------

class TestManifestShape(unittest.TestCase):
    def test_keys_and_order_match_contract_2_5(self):
        manifest = run_with("abstain")
        self.assertEqual(tuple(manifest), loop_module.MANIFEST_KEYS)
        self.assertEqual(
            loop_module.MANIFEST_KEYS,
            ("run_id", "scenario_id", "started_at", "ended_at", "model_adapter",
             "runtime_model_calls", "steps_used", "step_budget", "stop_reason",
             "tool_calls", "evidence_count", "proposal_id", "exit_code"),
        )

    def test_types_are_what_a_reader_would_expect(self):
        manifest = run_with("abstain")
        self.assertIsInstance(manifest["run_id"], str)
        self.assertIsInstance(manifest["runtime_model_calls"], int)
        self.assertIsInstance(manifest["steps_used"], int)
        self.assertIsInstance(manifest["tool_calls"], list)
        self.assertIsInstance(manifest["evidence_count"], int)
        self.assertIn(manifest["model_adapter"], model_module.ADAPTERS)
        self.assertTrue(manifest["started_at"].endswith("Z"))
        self.assertTrue(manifest["ended_at"].endswith("Z"))

    def test_default_run_id_is_timestamp_shaped(self):
        manifest = run_with("abstain")
        # "2026-12-14T18-30-00Z-replay": colons swapped for dashes so the id is
        # usable as a folder name on every filesystem.
        self.assertEqual(manifest["run_id"], "2026-12-14T18-30-00Z-replay")
        self.assertNotIn(":", manifest["run_id"])

    def test_two_identical_runs_produce_identical_manifests(self):
        # Non-negotiable 5, and the thing that makes a cited number reproducible.
        first = run_with("abstain")
        second = run_with("abstain")
        self.assertEqual(first, second)


# ---------------------------------------------------------------------------
# the model seam
# ---------------------------------------------------------------------------

class TestModelSeam(unittest.TestCase):
    def setUp(self):
        model_module.reset_replay()
        self.addCleanup(model_module.reset_replay)

    def test_complete_returns_the_contract_shape(self):
        reply = model_module.complete(
            "anything", adapter="replay", transcript=transcript("abstain")
        )
        self.assertEqual(set(reply), {"text", "adapter", "calls"})
        self.assertIsInstance(reply["text"], str)

    def test_missing_key_falls_back_to_replay_and_records_it(self):
        # Non-negotiable 1: "A missing key degrades to the replay model
        # adapter; it never crashes."
        saved = os.environ.pop("ANTHROPIC_API_KEY", None)
        try:
            self.assertEqual(
                model_module.resolve_adapter("anthropic"),
                ("replay", "ANTHROPIC_API_KEY is not set"),
            )
            reply = model_module.complete(
                "anything", adapter="anthropic", transcript=transcript("abstain")
            )
            # It reports the adapter that actually ran, not the one requested.
            self.assertEqual(reply["adapter"], "replay")
            # And it does not claim a model call it never made.
            self.assertEqual(reply["calls"], 0)
            self.assertIn("ANTHROPIC_API_KEY", model_module.LAST_ERROR)
        finally:
            if saved is not None:
                os.environ["ANTHROPIC_API_KEY"] = saved

    def test_a_run_with_no_key_still_completes(self):
        saved = os.environ.pop("ANTHROPIC_API_KEY", None)
        try:
            manifest = run_with("abstain", adapter="anthropic")
        finally:
            if saved is not None:
                os.environ["ANTHROPIC_API_KEY"] = saved
        self.assertEqual(manifest["model_adapter"], "replay")
        self.assertEqual(manifest["runtime_model_calls"], 0)
        self.assertEqual(manifest["stop_reason"], "insufficient_evidence")

    def test_an_unknown_adapter_degrades_rather_than_dialling_out(self):
        adapter, reason = model_module.resolve_adapter("openai")
        self.assertEqual(adapter, "replay")
        self.assertIn("unknown adapter", reason)

    def test_replay_serves_turns_in_order_then_says_it_is_exhausted(self):
        path = transcript("abstain")
        first = model_module.complete("x", adapter="replay", transcript=path)
        second = model_module.complete("x", adapter="replay", transcript=path)
        third = model_module.complete("x", adapter="replay", transcript=path)
        self.assertIn("read_deploys", first["text"])
        self.assertIn("abstain", second["text"])
        # Exhausted: a well-formed, action-free reply instead of an exception.
        note = json.loads(third["text"]).get("note", "")
        self.assertIn("no further recorded model output", note)
        # The note is model-facing, so it must not name the transcript file --
        # transcripts are named after the scenario. The detail lives in
        # LAST_ERROR, which only operators see.
        self.assertNotIn(path, note)
        self.assertNotIn("abstain", note)
        self.assertIn(path, model_module.LAST_ERROR)

    def test_reset_rewinds_the_cursor(self):
        path = transcript("abstain")
        first = model_module.complete("x", adapter="replay", transcript=path)
        model_module.reset_replay()
        again = model_module.complete("x", adapter="replay", transcript=path)
        self.assertEqual(first["text"], again["text"])

    def test_replay_ignores_the_prompt(self):
        path = transcript("abstain")
        a = model_module.complete("prompt one", adapter="replay", transcript=path)
        model_module.reset_replay()
        b = model_module.complete("a completely different prompt",
                                  adapter="replay", transcript=path)
        self.assertEqual(a["text"], b["text"])

    def test_a_missing_transcript_never_raises(self):
        reply = model_module.complete(
            "x", adapter="replay", transcript=os.path.join(TRANSCRIPTS, "nope.json")
        )
        self.assertEqual(reply["adapter"], "replay")
        self.assertEqual(reply["calls"], 0)
        self.assertIn("note", json.loads(reply["text"]))

    def test_the_shipped_transcript_loads(self):
        path = os.path.join(SHIPPED_TRANSCRIPTS, "stale-cache-01.json")
        turns = model_module.load_transcript(path)
        self.assertEqual(len(turns), 6)
        for turn in turns:
            self.assertIsInstance(json.loads(turn), dict)


# ---------------------------------------------------------------------------
# the ollama adapter
# ---------------------------------------------------------------------------

#: A realistic /api/generate body, keys as the server actually returns them.
OLLAMA_OK = {
    "model": "qwen2.5:7b",
    "created_at": "2026-12-16T23:20:11.209843Z",
    "response": '{"thought": "look at deploys", "action": {"tool": "read_deploys"}}',
    "done": True,
    "done_reason": "stop",
    "total_duration": 4611686018,
    "eval_duration": 45496000,
    "prompt_eval_count": 34,
    "eval_count": 21,
}


class StubTransport(object):
    """Stands in for `model._http_post_json`.

    The whole point of routing every live call through one tiny function is
    that the suite can exercise the adapter -- parsing, classification, strict
    mode, the lot -- with no daemon running and no socket opened
    (non-negotiable 5).
    """

    def __init__(self, body=None, raises=None):
        self.body = body
        self.raises = raises
        self.calls = []

    def __call__(self, url, body, timeout):
        self.calls.append({"url": url, "body": body, "timeout": timeout})
        if self.raises is not None:
            raise self.raises
        return self.body if isinstance(self.body, str) else json.dumps(self.body)


class OllamaTestCase(unittest.TestCase):
    """Shared plumbing: install a stub transport, keep the environment clean."""

    def setUp(self):
        model_module.reset_replay()
        self.addCleanup(model_module.reset_replay)
        self._real_transport = model_module._http_post_json
        self.addCleanup(
            setattr, model_module, "_http_post_json", self._real_transport
        )
        # Any TRACECASE_OLLAMA_* already in the environment would make these
        # tests depend on the machine they run on. ANTHROPIC_API_KEY goes too:
        # without that, a test that exercises the anthropic adapter would make
        # a REAL network call on a developer machine that happens to have a
        # key set, which non-negotiable 5 forbids.
        self._saved_env = {}
        variables = list(model_module.OLLAMA_ENV.values()) + ["ANTHROPIC_API_KEY"]
        for variable in variables:
            if variable in os.environ:
                self._saved_env[variable] = os.environ.pop(variable)
        self.addCleanup(os.environ.update, self._saved_env)

    def install(self, **kwargs):
        stub = StubTransport(**kwargs)
        model_module._http_post_json = stub
        return stub


class TestOllamaHappyPath(OllamaTestCase):
    def test_a_good_response_is_parsed(self):
        stub = self.install(body=OLLAMA_OK)
        result = model_module.complete("prompt", adapter="ollama")

        self.assertEqual(result["adapter"], "ollama")
        # A real call counts as one; replay must stay 0 so an offline run can
        # never claim model usage it did not have.
        self.assertEqual(result["calls"], 1)
        self.assertEqual(result["text"], OLLAMA_OK["response"])
        self.assertEqual(result["model_requested"], "qwen2.5:7b")
        self.assertEqual(result["model_reported"], "qwen2.5:7b")
        self.assertEqual(result["finished_reason"], "stop")
        self.assertEqual(result["created_at"], OLLAMA_OK["created_at"])
        self.assertEqual(len(stub.calls), 1)

    def test_the_text_is_raw_and_unmodified(self):
        # Not stripped, not reformatted: the eval records what the model said.
        payload = dict(OLLAMA_OK, response="  \n leading and trailing  \n")
        self.install(body=payload)
        result = model_module.complete("prompt", adapter="ollama")
        self.assertEqual(result["text"], "  \n leading and trailing  \n")

    def test_token_counts_and_runtime_are_reported(self):
        self.install(body=OLLAMA_OK)
        result = model_module.complete("prompt", adapter="ollama")
        self.assertEqual(result["usage"]["prompt_tokens"], 34)
        self.assertEqual(result["usage"]["completion_tokens"], 21)
        self.assertEqual(result["usage"]["total_duration_ns"], 4611686018)
        self.assertIsInstance(result["runtime_s"], float)
        self.assertGreaterEqual(result["runtime_s"], 0.0)

    def test_every_provider_duration_is_surfaced(self):
        # Without load_duration a reader cannot tell a 55 s cold start from a
        # 7 s warm one -- the same call, varying eightfold for a reason that
        # has nothing to do with the agent.
        payload = dict(
            OLLAMA_OK,
            load_duration=51_000_000_000,
            prompt_eval_duration=900_000_000,
        )
        self.install(body=payload)
        usage = model_module.complete("p", adapter="ollama")["usage"]
        self.assertEqual(usage["load_duration_ns"], 51_000_000_000)
        self.assertEqual(usage["prompt_eval_duration_ns"], 900_000_000)
        self.assertEqual(usage["eval_duration_ns"], 45496000)
        self.assertEqual(usage["total_duration_ns"], 4611686018)
        self.assertEqual(usage["prompt_tokens"], 34)
        self.assertEqual(usage["completion_tokens"], 21)

    def test_durations_are_also_offered_in_seconds(self):
        payload = dict(OLLAMA_OK, load_duration=51_000_000_000)
        self.install(body=payload)
        timings = model_module.complete("p", adapter="ollama")["timings_s"]
        self.assertEqual(timings["load_duration"], 51.0)
        self.assertEqual(set(timings), set(model_module.OLLAMA_DURATION_FIELDS))

    def test_a_duration_the_provider_omits_stays_none(self):
        # "not reported" and "took no time" are different facts; a 0.0 would
        # make a cold load look instantaneous.
        payload = dict(OLLAMA_OK)
        payload.pop("total_duration", None)
        self.install(body=payload)
        result = model_module.complete("p", adapter="ollama")
        self.assertIsNone(result["usage"]["load_duration_ns"])
        self.assertIsNone(result["timings_s"]["load_duration"])
        self.assertIsNone(result["timings_s"]["total_duration"])

    def test_wall_clock_runtime_is_separate_from_provider_timings(self):
        # runtime_s is measured by us and includes connect and transfer, so
        # it is not interchangeable with total_duration.
        self.install(body=OLLAMA_OK)
        result = model_module.complete("p", adapter="ollama")
        self.assertIn("runtime_s", result)
        self.assertIn("total_duration_ns", result["usage"])
        self.assertIsInstance(result["runtime_s"], float)

    def test_the_recorded_parameters_are_the_parameters_sent(self):
        # The requirement that matters most for reproducibility: what the
        # result CLAIMS was used must be what went on the wire, not a second
        # description of it that can drift.
        stub = self.install(body=OLLAMA_OK)
        result = model_module.complete("prompt", adapter="ollama")
        sent = stub.calls[0]["body"]
        self.assertEqual(result["params"], sent["options"])
        self.assertEqual(result["request"]["model"], sent["model"])
        self.assertIs(sent["stream"], False)
        self.assertEqual(sent["prompt"], "prompt")

    def test_defaults_are_deterministic(self):
        stub = self.install(body=OLLAMA_OK)
        model_module.complete("prompt", adapter="ollama")
        options = stub.calls[0]["body"]["options"]
        # Greedy decoding and a fixed seed, or the evaluation is not
        # reproducible.
        self.assertEqual(options["temperature"], 0.0)
        self.assertEqual(options["seed"], 0)
        self.assertEqual(options["num_ctx"], 8192)
        self.assertEqual(options["num_predict"], 1024)


class TestOllamaConfig(OllamaTestCase):
    def test_defaults(self):
        config = model_module.ollama_config()
        self.assertEqual(config["host"], "http://localhost:11434")
        self.assertEqual(config["model"], "qwen2.5:7b")

    def test_environment_overrides_defaults(self):
        os.environ["TRACECASE_OLLAMA_MODEL"] = "llama3.1:8b"
        os.environ["TRACECASE_OLLAMA_NUM_CTX"] = "4096"
        os.environ["TRACECASE_OLLAMA_TEMPERATURE"] = "0.7"
        config = model_module.ollama_config()
        self.assertEqual(config["model"], "llama3.1:8b")
        self.assertEqual(config["num_ctx"], 4096)
        self.assertEqual(config["temperature"], 0.7)

    def test_arguments_override_the_environment(self):
        os.environ["TRACECASE_OLLAMA_MODEL"] = "llama3.1:8b"
        config = model_module.ollama_config(model="qwen2.5:14b")
        self.assertEqual(config["model"], "qwen2.5:14b")

    def test_none_overrides_are_ignored(self):
        # So a caller can pass optional arguments straight through.
        self.assertEqual(
            model_module.ollama_config(model=None)["model"], "qwen2.5:7b"
        )

    def test_a_malformed_environment_value_keeps_the_default(self):
        # Silently becoming a different number would be worse than ignoring it.
        os.environ["TRACECASE_OLLAMA_NUM_CTX"] = "not-a-number"
        config = model_module.ollama_config()
        self.assertEqual(config["num_ctx"], 8192)
        self.assertIn("TRACECASE_OLLAMA_NUM_CTX", model_module.LAST_ERROR)

    def test_host_override_reaches_the_url(self):
        stub = self.install(body=OLLAMA_OK)
        model_module.complete(
            "p", adapter="ollama", ollama_options={"host": "http://127.0.0.1:9999"}
        )
        self.assertEqual(
            stub.calls[0]["url"], "http://127.0.0.1:9999/api/generate"
        )

    def test_the_timeout_is_generous_and_configurable(self):
        stub = self.install(body=OLLAMA_OK)
        model_module.complete("p", adapter="ollama")
        # A 7B model on CPU can take tens of seconds; the anthropic timeout
        # would cut it off.
        self.assertEqual(stub.calls[0]["timeout"], 300.0)
        model_module.complete("p", adapter="ollama", timeout=12.5)
        self.assertEqual(stub.calls[1]["timeout"], 12.5)


class TestOllamaFailuresAreData(OllamaTestCase):
    """Every failure mode must be reportable, not swallowed."""

    def _refused(self):
        import urllib.error

        return urllib.error.URLError(ConnectionRefusedError(61, "Connection refused"))

    def test_connection_refused_under_strict_raises(self):
        self.install(raises=self._refused())
        with self.assertRaises(model_module.ModelUnavailable) as caught:
            model_module.complete("p", adapter="ollama", strict=True)
        failure = caught.exception.as_dict()
        self.assertEqual(failure["adapter"], "ollama")
        self.assertEqual(failure["kind"], "connection_refused")
        self.assertIsNotNone(failure["reason"])
        self.assertIsNotNone(failure["runtime_s"])

    def test_connection_refused_without_strict_falls_back_and_says_so(self):
        self.install(raises=self._refused())
        result = model_module.complete(
            "p", adapter="ollama", transcript=transcript("abstain")
        )
        # The adapter reported is the one that ACTUALLY served the call.
        self.assertEqual(result["adapter"], "replay")
        self.assertEqual(result["calls"], 0)
        self.assertIn("read_deploys", result["text"])
        # And the failure is still available as structured data.
        self.assertEqual(model_module.LAST_FAILURE["kind"], "connection_refused")
        self.assertEqual(model_module.LAST_FAILURE["adapter"], "ollama")

    def test_timeout_is_classified_as_a_timeout(self):
        import socket

        for error in (socket.timeout("timed out"), TimeoutError("timed out")):
            with self.subTest(error=type(error).__name__):
                self.install(raises=error)
                with self.assertRaises(model_module.ModelUnavailable) as caught:
                    model_module.complete("p", adapter="ollama", strict=True)
                self.assertEqual(caught.exception.kind, "timeout")

    def test_a_timeout_wrapped_in_urlerror_is_still_a_timeout(self):
        import socket
        import urllib.error

        self.install(raises=urllib.error.URLError(socket.timeout("timed out")))
        with self.assertRaises(model_module.ModelUnavailable) as caught:
            model_module.complete("p", adapter="ollama", strict=True)
        self.assertEqual(caught.exception.kind, "timeout")

    def test_a_malformed_body_is_reported_with_the_body(self):
        self.install(body="<html>502 Bad Gateway</html>")
        with self.assertRaises(model_module.ModelUnavailable) as caught:
            model_module.complete("p", adapter="ollama", strict=True)
        self.assertEqual(caught.exception.kind, "bad_json")
        # The body is the evidence, so it has to survive into the record.
        self.assertIn("502 Bad Gateway", caught.exception.detail)

    def test_a_json_body_that_is_not_an_object_is_malformed(self):
        self.install(body="[1, 2, 3]")
        with self.assertRaises(model_module.ModelUnavailable) as caught:
            model_module.complete("p", adapter="ollama", strict=True)
        self.assertEqual(caught.exception.kind, "bad_json")

    def test_an_empty_generation_is_a_failure_not_an_answer(self):
        for empty in ("", "   \n  "):
            with self.subTest(empty=repr(empty)):
                self.install(body=dict(OLLAMA_OK, response=empty, done_reason="length"))
                with self.assertRaises(model_module.ModelUnavailable) as caught:
                    model_module.complete("p", adapter="ollama", strict=True)
                self.assertEqual(caught.exception.kind, "empty_response")
                self.assertIn("length", caught.exception.detail)

    def test_an_http_error_is_classified(self):
        import urllib.error

        # fp is a real empty stream, not None.  With None, HTTPError.close()
        # raises KeyError('file') on Python 3.9 -- the tempfile closer it
        # reaches for was never created -- so the addCleanup below, added on
        # 2026-12-19 for resource hygiene, turned this test red on 3.9 while
        # leaving it green on 3.15.  Found 2026-12-20 by running the suite
        # under /usr/bin/python3, which the README claimed passed and no
        # longer did.  A stream costs nothing and closes the same way on
        # every version.
        error = urllib.error.HTTPError(
            "http://localhost:11434/api/generate", 500, "boom", {}, io.BytesIO(b"")
        )
        self.addCleanup(error.close)
        self.install(raises=error)
        with self.assertRaises(model_module.ModelUnavailable) as caught:
            model_module.complete("p", adapter="ollama", strict=True)
        self.assertEqual(caught.exception.kind, "http_error")
        self.assertIn("500", caught.exception.reason)

    def test_strict_also_refuses_a_missing_anthropic_key(self):
        saved = os.environ.pop("ANTHROPIC_API_KEY", None)
        try:
            with self.assertRaises(model_module.ModelUnavailable) as caught:
                model_module.complete("p", adapter="anthropic", strict=True)
            self.assertEqual(caught.exception.kind, "not_configured")
        finally:
            if saved is not None:
                os.environ["ANTHROPIC_API_KEY"] = saved

    def test_strict_does_not_affect_the_replay_adapter(self):
        # replay is not a live adapter; asking for it strictly is not an error.
        result = model_module.complete(
            "p", adapter="replay", strict=True, transcript=transcript("abstain")
        )
        self.assertEqual(result["adapter"], "replay")


class TestDefaultPathStaysOffline(OllamaTestCase):
    def test_a_replay_call_never_touches_the_transport(self):
        def explode(*args, **kwargs):
            raise AssertionError("the offline path opened the HTTP stack")

        model_module._http_post_json = explode
        result = model_module.complete(
            "p", adapter="replay", transcript=transcript("abstain")
        )
        self.assertEqual(result["adapter"], "replay")
        self.assertEqual(result["calls"], 0)

    def test_replay_still_returns_exactly_the_contract_keys(self):
        # CONTRACT.md 3.1. The ollama result is a superset; replay is not.
        result = model_module.complete(
            "p", adapter="replay", transcript=transcript("abstain")
        )
        self.assertEqual(set(result), {"text", "adapter", "calls"})

    def test_every_adapter_returns_the_three_contract_keys(self):
        self.install(body=OLLAMA_OK)
        for adapter in model_module.ADAPTERS:
            with self.subTest(adapter=adapter):
                result = model_module.complete(
                    "p", adapter=adapter, transcript=transcript("abstain")
                )
                self.assertTrue({"text", "adapter", "calls"}.issubset(result))
                self.assertIn(result["adapter"], model_module.ADAPTERS)


# ---------------------------------------------------------------------------
# the decision parser
# ---------------------------------------------------------------------------

class TestParseDecision(unittest.TestCase):
    def test_plain_json(self):
        self.assertEqual(
            loop_module.parse_decision('{"abstain": {"reason": "x"}}'),
            {"abstain": {"reason": "x"}},
        )

    def test_json_wrapped_in_prose_and_fences(self):
        text = 'Let me look.\n```json\n{"action": {"tool": "read_logs"}}\n```\nDone.'
        self.assertEqual(
            loop_module.parse_decision(text), {"action": {"tool": "read_logs"}}
        )

    def test_braces_inside_strings_do_not_confuse_it(self):
        text = 'note: {"thought": "the regex was ^\\\\{.*\\\\}$", "abstain": {"reason": "x"}}'
        parsed = loop_module.parse_decision(text)
        self.assertIn("abstain", parsed)

    def test_garbage_is_an_empty_decision_not_an_exception(self):
        for text in ("", "   ", None, "no json here", "{not: json}", "[1,2,3]", "{"):
            self.assertEqual(loop_module.parse_decision(text), {})


if __name__ == "__main__":
    unittest.main()


class TestSnapshottingAFolderOntoItself(unittest.TestCase):
    """`_snapshot_sources` no-ops when the source IS the run folder.

    WHY THIS EXISTS. On 2026-12-19 Claude told Ashwin the same-folder guard in
    `_snapshot_sources` was there for experiment B. Ashwin checked and it was
    not: the B runner reads `evidence/subsets/B/<scenario>` and writes
    `evidence/runs/dev-<scenario>-b1`, two different directories, so the guard
    never fires there and the snapshot genuinely copies.

    Looking for what DOES reach the branch turned up nothing. No caller in the
    project passes a `run_dir` equal to the output folder, and `git log -S` puts
    the guard in the very first commit with no test on it. It was defensive code
    for a case nobody had exercised.

    The case is reachable, though: `agent run --run-dir evidence/runs/<id>
    --run-id <same id>` is a plausible thing for a stranger to try when
    re-running an existing run in place. Without the guard that is
    `shutil.copy2(path, path)`, which raises SameFileError on a good day and
    truncates a file on a bad one -- and the file it would truncate is cited
    evidence. So the branch is pinned rather than removed.
    """

    def _bundle(self, root):
        """A minimal run folder with all three source directories."""
        contents = {
            "logs/api.log": '{"ts": "2026-11-23T09:00:00Z", "msg": "hello"}\n',
            "logs/worker.log": '{"ts": "2026-11-23T09:00:01Z", "msg": "worker"}\n',
            "traces/traces.json": '[{"trace_id": "t-1", "spans": []}]\n',
            "deploys/deploys.json": '[{"deploy_id": "dp-0001"}]\n',
        }
        for rel, text in contents.items():
            path = os.path.join(root, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as handle:
                handle.write(text)
        return contents

    def test_the_bytes_survive_a_snapshot_onto_itself(self):
        with tempfile.TemporaryDirectory() as tmp:
            contents = self._bundle(tmp)
            loop_module._snapshot_sources(tmp, tmp)
            for rel, expected in contents.items():
                with open(os.path.join(tmp, rel)) as handle:
                    self.assertEqual(
                        handle.read(), expected,
                        "%s was damaged by snapshotting a folder onto itself" % rel)

    def test_it_also_holds_when_the_two_paths_spell_the_same_folder(self):
        """`/x/y` and `/x/./y/` are the same directory; the guard uses abspath."""
        with tempfile.TemporaryDirectory() as tmp:
            contents = self._bundle(tmp)
            awkward = os.path.join(tmp, ".", "")
            loop_module._snapshot_sources(tmp, awkward)
            for rel, expected in contents.items():
                with open(os.path.join(tmp, rel)) as handle:
                    self.assertEqual(handle.read(), expected, rel)

    def test_a_genuine_copy_still_happens_between_different_folders(self):
        """The guard must not have turned the snapshot off everywhere.

        This is the experiment-B shape: read from one directory, write to
        another. It is the case Claude wrongly described as hitting the guard.
        """
        with tempfile.TemporaryDirectory() as tmp:
            source = os.path.join(tmp, "subsets", "B", "stale-cache-01")
            target = os.path.join(tmp, "runs", "dev-stale-cache-01-b1")
            os.makedirs(source)
            os.makedirs(target)
            contents = self._bundle(source)
            loop_module._snapshot_sources(source, target)
            for rel, expected in contents.items():
                copied = os.path.join(target, rel)
                self.assertTrue(os.path.isfile(copied),
                                "%s was not copied into the run folder" % rel)
                with open(copied) as handle:
                    self.assertEqual(handle.read(), expected, rel)

    def test_a_missing_source_directory_is_not_an_error(self):
        """A scenario need not emit all three."""
        with tempfile.TemporaryDirectory() as tmp:
            source = os.path.join(tmp, "in")
            target = os.path.join(tmp, "out")
            os.makedirs(os.path.join(source, "logs"))
            os.makedirs(target)
            with open(os.path.join(source, "logs", "api.log"), "w") as handle:
                handle.write("one line\n")
            loop_module._snapshot_sources(source, target)
            self.assertTrue(os.path.isfile(os.path.join(target, "logs", "api.log")))
            self.assertFalse(os.path.exists(os.path.join(target, "traces")))

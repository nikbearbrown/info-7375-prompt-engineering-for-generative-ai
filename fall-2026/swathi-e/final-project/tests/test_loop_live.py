# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md sections 3, 5, 8.9 and 8.15 and
# packet/ACTION-SURFACE.md sections 1, 3 and 4, before the loop is wired to live mode. FAKE runner only: no test
# calls claude.
"""The loop in live mode: owner flag and matching PASS pre-flight, LiveSource, budgets, labelled evidence.

Interface these tests expect from agent/loop.py (in addition to tests/test_loop.py):

    loop.run(config, clock=None, runner=None, settings_hashes=None)
        Live mode needs config["mode"] == "live", config["live"] is True (the owner's --live flag),
        config["preflight_summary_path"] and config["preflight_summary_sha256"]; responses_dir and
        responses_manifest_sha256 are not needed. runner and settings_hashes are passed to model.LiveSource
        (defaults: the real subprocess runner and the current settings files). Any LiveSource refusal
        (model.LiveRefused) becomes loop.RunRefused before the run directory is created.
        In live mode the loop does not block subprocess (NetworkGuard is for replay only); every model call is
        still authorized and counted by the policy (PLAN.md section 3).

The PASS record is synthetic (tests/test_model_live.py pass_record), written to a temporary folder. Every socket
and subprocess call fails these tests. SEEDED data only; standard library only.
"""

import datetime
import hashlib
import json
import pathlib
import subprocess
import tempfile
import unittest

from _support import (INPUTS, PROJECT_ROOT, SEEDED_EXPECTATIONS, load, loop_config, no_network_or_subprocess,
                      write_inputs_prefix)
from test_model_live import SETTINGS, FakeRunner, pass_record

loop, IMPORT_ERROR = load("loop")
model, _ = load("model")

MATCH_BWR = json.dumps({"classification": "match", "reasoning": "SEEDED", "case_numbers": ["SYN-BWR-0035"]})


class LiveLoopCase(unittest.TestCase):
    def setUp(self):
        if loop is None:
            self.fail(f"agent.loop is not importable: {IMPORT_ERROR}")
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name).resolve()
        self.runs_root = self.root / "runs"
        self.run_dir = self.runs_root / "SEEDED-LIVE-1"
        self.summary = self.root / "preflight" / "summary.json"
        self.summary.parent.mkdir()
        self.summary.write_text(json.dumps(pass_record(), indent=2) + "\n", encoding="utf-8")
        self.decoy = self.root / "notes" / "LABELS.csv"
        self.decoy.parent.mkdir()
        self.decoy.write_text("company,posting_title,label,legal_entity\nSEEDED decoy,x,Match,Y\n", encoding="utf-8")
        self.inputs = write_inputs_prefix(self.root / "inputs-3.csv", 3)

    def tearDown(self):
        self._tmp.cleanup()

    def config(self, **overrides):
        config = loop_config(self.runs_root, run_id="SEEDED-LIVE-1", inputs=self.inputs, mode="live", live=True,
                             preflight_summary_path=str(self.summary),
                             preflight_summary_sha256=hashlib.sha256(self.summary.read_bytes()).hexdigest())
        for key in ("responses_dir", "responses_manifest_sha256"):
            config.pop(key)
        config.update(overrides)
        return config

    def run_live(self, config=None, runner=None, settings=None):
        runner = runner or FakeRunner()
        with no_network_or_subprocess():
            summary = loop.run(config or self.config(), runner=runner,
                               settings_hashes=lambda: dict(settings or SETTINGS))
        return summary, runner

    def evidence(self, input_id):
        return json.loads((self.run_dir / "evidence" / f"{input_id}.json").read_text(encoding="utf-8"))


class LiveRefusalTests(LiveLoopCase):
    def assertRefused(self, config=None, runner=None, settings=None):
        runner = runner or FakeRunner()
        with self.assertRaises(loop.RunRefused):
            self.run_live(config, runner, settings)
        self.assertEqual(runner.classification_calls(), [])
        self.assertFalse(self.run_dir.exists())

    def test_live_needs_the_owner_flag(self):
        """PLAN.md 8.9: explicit --live flag."""
        self.assertRefused(self.config(live=False))
        config = self.config()
        config.pop("live")
        self.assertRefused(config)

    def test_live_needs_a_preflight_record(self):
        for key in ("preflight_summary_path", "preflight_summary_sha256"):
            with self.subTest(missing=key):
                config = self.config()
                config.pop(key)
                self.assertRefused(config)

    def test_live_refused_when_preflight_does_not_match(self):
        """PLAN.md 8.9: matching approved pre-flight version and settings."""
        self.assertRefused(self.config(preflight_summary_sha256="0" * 64))
        self.assertRefused(settings={**SETTINGS, "remote_settings_sha256": "2" * 64})
        self.assertRefused(runner=FakeRunner(version="2.1.309 (Claude Code)"))
        self.summary.write_text(json.dumps(pass_record(overall="FAIL")) + "\n", encoding="utf-8")
        self.assertRefused(self.config())


class LiveRunTests(LiveLoopCase):
    def test_live_run_records_actual_model_responses_with_date(self):
        """PLAN.md 5 and 8.15: actual model responses are identified as such, with their date."""
        today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
        summary, runner = self.run_live(runner=FakeRunner(text=MATCH_BWR))
        self.assertEqual((summary["stop_reason"], summary["processed"]), ("all_processed", ["001", "002", "003"]))
        for input_id in summary["processed"]:
            decide = self.evidence(input_id)["decide"]
            with self.subTest(input_id=input_id):
                self.assertEqual(decide["execution_mode"], "live")
                self.assertTrue(decide["provenance"].startswith("actual model response"))
                self.assertIn(today, decide["provenance"])
        state = json.loads((self.run_dir / "state" / "run-state.json").read_text(encoding="utf-8"))
        self.assertEqual(state["mode"], "live")

    def test_independent_check_still_applies_to_live_answers(self):
        """The same fake answer cites a Brightwater filing for every input: only 001 survives the check."""
        self.run_live(runner=FakeRunner(text=MATCH_BWR))
        first, second = self.evidence("001"), self.evidence("002")
        self.assertEqual((first["check"]["passed"], first["pre_gate_classification"]), (True, "match"))
        self.assertEqual((second["check"]["passed"], second["pre_gate_classification"]), (False, "ambiguous"))
        self.assertIn("NOT_RETRIEVED", [e["code"] for e in second["check"]["errors"]])

    def test_model_calls_are_counted_and_budgeted(self):
        """PLAN.md section 3: limits are enforced in code for live calls too."""
        summary, runner = self.run_live(self.config(limits={"model_calls_per_run": 2}), FakeRunner(text=MATCH_BWR))
        self.assertEqual((summary["stop_reason"], summary["processed"]), ("budget_exhausted", ["001", "002"]))
        self.assertEqual(len(runner.classification_calls()), 2)
        self.assertEqual(summary["usage"]["model_calls"]["total"], 2)

    def test_invalid_live_answer_is_retried_once(self):
        summary, runner = self.run_live(self.config(inputs_path=str(write_inputs_prefix(self.root / "in-1.csv", 1)),
                                                    inputs_sha256=hashlib.sha256(
                                                        (self.root / "in-1.csv").read_bytes()).hexdigest()),
                                        FakeRunner(text="not json"))
        self.assertEqual(len(runner.classification_calls()), 2)
        ev = self.evidence("001")
        self.assertEqual((ev["decide"]["attempts"], ev["pre_gate_reason"]), (2, "invalid_model_response"))

    def test_prompts_never_carry_labels_or_paths(self):
        """ACTION-SURFACE section 3: no reference labels, private notes or unnecessary data reach Claude."""
        _, runner = self.run_live(runner=FakeRunner(text=MATCH_BWR))
        prompts = [c["input"] for c in runner.classification_calls()]
        self.assertEqual(len(prompts), 3)
        expectations = json.loads(SEEDED_EXPECTATIONS.read_text(encoding="utf-8"))
        for prompt in prompts:
            for forbidden in ("label", "expected_entities", str(self.root), str(PROJECT_ROOT), str(self.decoy),
                              str(INPUTS.parent), "SEEDED decoy", expectations["note"]):
                with self.subTest(forbidden=forbidden[:40]):
                    self.assertNotIn(forbidden.casefold(), prompt.casefold())

    def test_live_runner_is_not_blocked_by_the_replay_guard(self):
        """NetworkGuard is for replay only; in live mode the runner (here a fake) is reached normally."""
        seen, stub = [], []

        class CheckingRunner(FakeRunner):
            def __call__(self, cmd, **kwargs):
                seen.append(subprocess.run is stub[0])  # still the test's stub, not NetworkGuard's blocker
                return super().__call__(cmd, **kwargs)

        runner = CheckingRunner(text=MATCH_BWR)
        with no_network_or_subprocess():
            stub.append(subprocess.run)
            loop.run(self.config(), runner=runner, settings_hashes=lambda: dict(SETTINGS))
        self.assertTrue(seen and all(seen))

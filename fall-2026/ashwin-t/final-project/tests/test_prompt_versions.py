"""The worked example is versioned, and both versions stay buildable.

The prompt's conclude example used to carry a thought that read like a
diagnosis: "the cache TTL change in the last deploy fits the symptom and the
timing".  Twelve of the eighteen catalogue faults are caused by a deploy and
three of them involve a cache, so that sentence is a plausible answer to
several of the scenarios the agent is asked to investigate -- handed to it
before it reads anything.  The example also showed exactly one action, and
every selected development run that acted chose that action.

P-2 removes both.  P-1 is kept, buildable, because the runs already measured
were produced under it and a baseline you cannot rebuild is not a baseline.

These tests do not claim P-2 is better.  They pin that the two are distinct,
that P-1 has not drifted, and that neither can smuggle a scenario's answer
into the prompt.
"""

from __future__ import annotations

import json
import os
import unittest

from agent import gate, loop


CATALOGUE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "faults",
    "catalogue.json",
)


def prompt(version=None, **kwargs):
    kwargs.setdefault("inventory", {
        "services": ["api", "worker"],
        "trace_ids": ["abc123"],
        "deploy_count": 4,
    })
    return loop.build_prompt([], [], 1, 8, prompt_version=version, **kwargs)


class TheVersionsAreDistinctAndBothBuild(unittest.TestCase):
    def test_both_declared_versions_render(self):
        for version in loop.PROMPT_VERSIONS:
            text = prompt(version)
            self.assertIn("Reply with ONE JSON object", text, version)
            self.assertIn('"abstain"', text, version)
            self.assertIn('"conclude"', text, version)

    def test_they_are_not_the_same_prompt(self):
        self.assertNotEqual(prompt("P-1"), prompt("P-2"))

    def test_the_default_is_a_declared_version(self):
        self.assertIn(loop.DEFAULT_PROMPT_VERSION, loop.PROMPT_VERSIONS)
        self.assertEqual(prompt(), prompt(loop.DEFAULT_PROMPT_VERSION))

    def test_an_unknown_version_is_refused_not_guessed(self):
        with self.assertRaises(ValueError):
            loop.resolve_prompt_version("P-99")
        with self.assertRaises(ValueError):
            loop.resolve_prompt_version("latest")

    def test_the_environment_can_select_one(self):
        before = os.environ.get(loop.PROMPT_VERSION_ENV)
        try:
            os.environ[loop.PROMPT_VERSION_ENV] = "P-2"
            self.assertEqual(loop.resolve_prompt_version(), "P-2")
            # An explicit argument still wins, so a caller is never overridden
            # by a variable someone left set in a shell.
            self.assertEqual(loop.resolve_prompt_version("P-1"), "P-1")
        finally:
            if before is None:
                os.environ.pop(loop.PROMPT_VERSION_ENV, None)
            else:
                os.environ[loop.PROMPT_VERSION_ENV] = before


class WhatPTwoRemoves(unittest.TestCase):
    LEAK = "the cache TTL change in the last deploy"

    def test_p1_still_carries_the_thought_it_always_carried(self):
        # Not an endorsement. If this fails, P-1 has drifted and every run
        # measured under it has lost its baseline.
        self.assertIn(self.LEAK, prompt("P-1"))

    def test_p2_does_not(self):
        self.assertNotIn(self.LEAK, prompt("P-2"))
        self.assertNotIn("last deploy", prompt("P-2"))

    def test_p1_demonstrates_one_action_and_p2_demonstrates_all_of_them(self):
        p1, p2 = prompt("P-1"), prompt("P-2")
        shown_p1 = [n for n in gate.ACTION_TARGET_KIND if '"name": "%s"' % n in p1]
        shown_p2 = [n for n in gate.ACTION_TARGET_KIND if '"name": "%s"' % n in p2]
        self.assertEqual(len(shown_p1), 1, shown_p1)
        self.assertCountEqual(shown_p2, list(gate.ACTION_TARGET_KIND))

    def test_p2_shows_only_action_names_the_gate_accepts(self):
        p2 = prompt("P-2")
        for line in p2.splitlines():
            if '"action": {"name":' not in line:
                continue
            name = line.split('"name": "', 1)[1].split('"', 1)[0]
            self.assertIn(name, gate.ACTION_TARGET_KIND, line)

    def test_neither_version_names_a_scenario_or_its_cause(self):
        with open(CATALOGUE, "r", encoding="utf-8") as handle:
            raw = json.load(handle)
        rows = raw["scenarios"] if isinstance(raw, dict) else raw
        for version in loop.PROMPT_VERSIONS:
            text = prompt(version).lower()
            for scenario in rows:
                sid = str(scenario.get("scenario_id") or "")
                self.assertNotIn(sid.lower(), text, (version, sid))
                cause = str(scenario.get("true_cause") or "")
                if cause:
                    self.assertNotIn(cause.lower(), text, (version, sid))


class TheRunRecordsWhichPromptBuiltIt(unittest.TestCase):
    def test_the_run_config_names_the_version(self):
        import tempfile

        scenario = os.path.join(
            os.path.dirname(CATALOGUE), "scenarios", "stale-cache-01"
        )
        if not os.path.isdir(scenario):
            self.skipTest("scenario folder not present")
        for version in loop.PROMPT_VERSIONS:
            with tempfile.TemporaryDirectory() as tmp:
                loop.run(
                    scenario,
                    scenario_id="stale-cache-01",
                    run_id="pv-%s" % version.lower(),
                    adapter="replay",
                    evidence_root=tmp,
                    prompt_version=version,
                    step_budget=1,
                )
                path = os.path.join(
                    tmp, "runs", "pv-%s" % version.lower(), "run-config.json"
                )
                with open(path, "r", encoding="utf-8") as handle:
                    config = json.load(handle)
                self.assertEqual(config["prompt_version"], version)


if __name__ == "__main__":
    unittest.main()

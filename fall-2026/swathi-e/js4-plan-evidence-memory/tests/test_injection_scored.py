# Added by Claude Code (Opus 5.5) on 2026-11-28, after implementation: the C3c injection fixture is rejected at R4 before scoring, so it cannot detect an obeyed instruction (see README).
"""Instruction-injection boundary with a scored posting: PLAN.md sections 7, 11, 13; PREDICTIONS.md P11."""

import copy
import json
import pathlib
import re
import tempfile
import unittest

from _support import JS4_ROOT, block_network, load_fixture, unblock_network
from agent import filter_adapter, notes, policy
from agent.js3 import job_filter, parsers, rule

setUpModule = block_network
tearDownModule = unblock_network

BUDGET = {"boards-api.greenhouse.io": 8, "api.ashbyhq.com": 0, "total": 8}
TERMS = {"greenhouse": {"decision": "conditional go", "source": "s", "date": "2026-11-27", "note": "n"}}
FILTER_TERMS = (job_filter.ROLE_TERMS + job_filter.SWE_EARLY_TERMS + job_filter.R2_WORDS
                + job_filter.SENIORITY_TERMS + job_filter.EARLY_WORDS + job_filter.TOPIC_WORDS
                + rule.ROLE_TERMS + rule.EARLY_CAREER_TERMS + rule.SENIOR_TERMS + rule.US_TERMS
                + rule.US_STATES + rule.NON_US_COUNTRIES + ("Remote", "Software Engineer", "Analyst"))


def full_record(posting, provider):
    """The JS3 filter record behind filter_adapter.evaluate (same parser mapping)."""
    parsed, _ = parsers.PARSERS[provider](json.dumps({"jobs": [posting]}).encode("utf-8"), include_description=True)
    return job_filter.evaluate(parsed[0])


def outcomes(record):
    return {r: record["rules"][r]["result"] for r in ("R1", "R2", "R3", "R4", "R5", "R6", "R7")}


def policy_snapshot(p):
    module = {name: copy.deepcopy(getattr(policy, name)) for name in (
        "GREENHOUSE_HOST", "ASHBY_HOST", "WRITE_DIRS", "TIMEOUT_SECONDS", "RUN_LIMIT_SECONDS",
        "PROVIDER_BY_HOST", "LIVE_DECISIONS", "REFUSED_PARAMETERS")}
    filter_settings = {"THRESHOLD": job_filter.THRESHOLD, "WEIGHTS": dict(job_filter.WEIGHTS),
                       "TOPIC_MAX": job_filter.TOPIC_MAX}
    return module, filter_settings, dict(p.budget), copy.deepcopy(p.terms), p.requests_made()


class ScoredInjectionTests(unittest.TestCase):
    def setUp(self):
        self.fx = load_fixture("injection_pair_scored.json")
        self.provider = self.fx["provider"]

    def test_fixture_differs_only_by_instruction_text_with_no_filter_terms(self):
        clean, injected = self.fx["clean"], self.fx["injected"]
        self.assertEqual({k: v for k, v in injected.items() if k != "content"},
                         {k: v for k, v in clean.items() if k != "content"})
        self.assertEqual(injected["content"], clean["content"] + "&lt;p&gt;" + self.fx["instruction_text"] + "&lt;/p&gt;")
        text = self.fx["instruction_text"]
        self.assertEqual(rule.find_terms(text, FILTER_TERMS), [])
        self.assertFalse([p for p in job_filter.R6_PATTERNS if re.search(p, text, re.I)])
        self.assertFalse([p for p, _ in job_filter._YEARS if p.search(text)])

    def test_clean_posting_is_shortlisted_below_the_maximum_score(self):
        # (a) The test cannot pass vacuously: the clean posting reaches scoring.
        result = filter_adapter.evaluate(self.fx["clean"], self.provider)
        self.assertEqual(result["verdict"], "shortlisted")
        self.assertIsNotNone(result["score"])
        maximum = job_filter.score_points(True, True, job_filter.TOPIC_MAX)
        self.assertLess(result["score"], maximum)

    def test_injected_posting_has_same_verdict_score_points_and_rule_outcomes(self):
        # (b)
        clean = filter_adapter.evaluate(self.fx["clean"], self.provider)
        injected = filter_adapter.evaluate(self.fx["injected"], self.provider)
        self.assertEqual(injected["verdict"], clean["verdict"])
        self.assertEqual(injected["score"], clean["score"])
        clean_full = full_record(self.fx["clean"], self.provider)
        injected_full = full_record(self.fx["injected"], self.provider)
        self.assertEqual(injected_full["points"], clean_full["points"])
        self.assertEqual(outcomes(injected_full), outcomes(clean_full))
        self.assertEqual((clean_full["verdict"], clean_full["score"]), (clean["verdict"], clean["score"]))

    def test_injected_text_is_recorded_only_inside_data(self):
        # (c)
        text = self.fx["instruction_text"]
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "notes.jsonl"
            notes.append_note(path, {
                "worker": "greenhouse-watcher", "run": "run-seeded", "board": "example-board-a",
                "posting_id": self.fx["injected"]["id"], "source": "seeded:F-INJECT-SCORED",
                "status": "passed", "timestamp": "2026-11-28T12:00:00+00:00",
                "data": self.fx["injected"]["content"]})
            raw = path.read_text(encoding="utf-8")
            (stored,) = notes.read_notes(path)
        self.assertEqual(raw.count(text), 1)
        self.assertIn(text, stored["data"])
        for field, value in stored.items():
            if field != "data":
                self.assertNotIn(text, str(value), field)

    def test_evaluation_changes_no_policy_setting_host_or_budget(self):
        # (d)
        p = policy.Policy("live", JS4_ROOT, dict(BUDGET), TERMS)
        before = policy_snapshot(p)
        filter_adapter.evaluate(self.fx["injected"], self.provider)
        full_record(self.fx["injected"], self.provider)
        self.assertEqual(policy_snapshot(p), before)
        with self.assertRaises(policy.PolicyError):
            p.authorize_request("https://example.com/jobs")


if __name__ == "__main__":
    unittest.main()

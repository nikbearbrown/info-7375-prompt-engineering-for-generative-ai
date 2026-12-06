"""js4.summary: one Claude call, this run's notes only, strict claim shape."""

import json
import unittest

from js4.notes import make_entry
from js4.summary import (BUDGET, NOT_RUN, OK, REJECTED, SummaryInvalid,
                         summarize, validate)
from tests.js4_fixtures import FakeRunner, budget, job, postings_by_id, trace

COUNTS = {"new": 42, "still_listed": 0, "reappeared": 0, "gone": 0}


def notes_data():
    return {"entries": [
        make_entry("R0", "A", 999, score=9, decision="kept"),       # old run
        make_entry("R0", "B", 999, status="judged", verdict="fit",
                   quoted_evidence=["OLD-RUN-QUOTE"]),
        make_entry("R1", "A", 1, score=6, decision="kept"),
        make_entry("R1", "B", 1, status="judged", verdict="fit",
                   quoted_evidence=["We train LLM models."]),
    ]}


def claims(*items):
    return json.dumps({"claims": list(items)})


def claim(pid=1, type="location", value="San Francisco, CA", text="t"):
    return {"posting_id": pid, "type": type, "value": value, "text": text}


class SummarizeTests(unittest.TestCase):

    def setUp(self):
        self.ps = postings_by_id([job(1), job(999, title="OLD-RUN-TITLE")])

    def run_summary(self, outputs, **budget_overrides):
        runner = FakeRunner(outputs)
        b = budget(**budget_overrides)
        result = summarize(notes_data(), "R1", COUNTS, self.ps, runner, b,
                           trace())
        return result, runner, b

    def test_one_call_and_claims_returned(self):
        result, runner, b = self.run_summary([claims(claim())])
        self.assertEqual(result["status"], OK)
        self.assertEqual(len(result["claims"]), 1)
        self.assertEqual(len(runner.prompts), 1)
        self.assertEqual(b.used["claude_calls"], 1)

    def test_prompt_reads_only_this_runs_notes(self):
        result, runner, _ = self.run_summary([claims()])
        prompt = runner.prompts[0]
        self.assertNotIn("999", prompt)
        self.assertNotIn("OLD-RUN", prompt)
        self.assertEqual(result["notes_read"], 2)
        self.assertIn("new: 42", prompt)

    def test_posting_text_is_in_untrusted_blocks(self):
        _, runner, _ = self.run_summary([claims()])
        p = runner.prompts[0]
        i = p.index("We train LLM models.")
        self.assertLess(p.rfind("<<<UNTRUSTED_POSTING_DATA", 0, i),
                        i)
        self.assertGreater(p.find("UNTRUSTED_POSTING_DATA>>>", i), i)

    def test_cli_failure_is_not_run(self):
        result, _, _ = self.run_summary([None])
        self.assertEqual((result["status"], result["claims"]), (NOT_RUN, []))

    def test_invalid_output_is_rejected_with_no_claims(self):
        result, _, _ = self.run_summary(["Here are claims: ..."])
        self.assertEqual((result["status"], result["claims"]), (REJECTED, []))

    def test_no_budget_means_no_call(self):
        result, runner, _ = self.run_summary([], max_claude_calls=0)
        self.assertEqual(result["status"], BUDGET)
        self.assertEqual(runner.prompts, [])


class ValidateTests(unittest.TestCase):

    def test_all_types_valid(self):
        raw = claims(claim(type="live", value=True),
                     claim(type="new", value=False),
                     claim(type="location"),
                     claim(type="sponsorship", value="visa sponsorship"),
                     claim(type="pay", value="$180,000"),
                     claim(pid=None, type="count",
                           value={"of": "new", "n": 42}))
        self.assertEqual(len(validate(raw)), 6)

    def test_empty_claims_valid(self):
        self.assertEqual(validate(claims()), [])

    def test_rejections(self):
        bad = [
            "nope",
            json.dumps({"claims": [], "extra": 1}),
            claims({"posting_id": 1, "type": "location", "value": "x"}),
            claims(claim(type="salary")),
            claims(claim(type="live", value="yes")),
            claims(claim(type="location", value=3)),
            claims(claim(pid="1")),
            claims(claim(pid=1, type="count", value={"of": "new", "n": 1})),
            claims(claim(pid=None, type="count", value=42)),
            claims(claim(pid=None, type="count",
                         value={"of": "new", "n": "42"})),
            claims(*[claim()] * 31),
        ]
        for raw in bad:
            with self.subTest(raw=raw[:60]), self.assertRaises(SummaryInvalid):
                validate(raw)


if __name__ == "__main__":
    unittest.main()

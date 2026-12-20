# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md sections 2, 3, 5 and 8.15 and
# packet/ACTION-SURFACE.md sections 1 and 3, before agent/model.py exists. Replay mode only (milestone 1).
"""Model step in replay mode: prompt contents, response schema, one retry, and no live call.

Interface these tests expect from agent/model.py:

    model.FIXTURE_PROVENANCE   "FIXTURE — not Claude output"
    model.ResponseInvalid, model.ReplayError   exceptions
    model.build_prompt(employer, posting_title, retrieval) -> str
        Uses only the employer name, posting title and, per candidate, its legal name, DBA names, filing
        counts by status and the keep-list fields of its Certified filings (ACTION-SURFACE section 3).
    model.parse_response(text) -> {"classification", "reasoning", "case_numbers"}
        Exactly these keys (as in the tools/preflight_isolation.py T4 schema); classification is "match",
        "no match" or "ambiguous"; reasoning a string; case_numbers a list of strings. A ```json fence is
        allowed. Anything else raises ResponseInvalid.
    model.ReplaySource(responses_dir, manifest_sha256)
        Refuses (ReplayError) unless responses_dir/MANIFEST.json has the given SHA-256.
        .get(input_id, attempt) -> {"text", "provenance"} from <input_id>-<attempt>.json, after checking the
        file's SHA-256 against the manifest; ReplayError if missing or changed.
    model.decide(source, input_id, employer, posting_title, retrieval, authorize_model_call) -> {
        "execution_mode": "replay", "provenance", "prompt_sha256", "attempts", "retry_count", "valid",
        "classification", "reasoning", "case_numbers", "errors"}
        authorize_model_call() is called before each attempt; anything it raises propagates. One initial call
        and at most one retry after an invalid response (PLAN section 3). If both are invalid: valid False,
        classification None, case_numbers [].

Responses come from fixtures/synthetic/responses/ and are FIXTURE responses, not Claude output.
Standard library only; every socket and subprocess call fails these tests.
"""

import hashlib
import json
import pathlib
import shutil
import tempfile
import unittest

from _support import FIXTURE_PROVENANCE, INPUT_IDS, MANIFEST, RESPONSES, load, no_network_or_subprocess

model, IMPORT_ERROR = load("model")

LABEL_MARKER = "SEEDED-LEAKED-REFERENCE-LABEL"
PII_MARKER = "seeded.contact@example.invalid"


def retrieval_for(employer_name, cases, dba=()):
    return {"search_terms": ["seeded"], "tool_calls": 1, "candidates_total": 1, "candidates_truncated": False,
            "candidates": [{"employer_name": employer_name, "dba_names": list(dba),
                            "filing_counts": {"Certified": len(cases), "Withdrawn": 1},
                            "certified_total": len(cases), "certified_truncated": False,
                            "certified_filings": [{"CASE_NUMBER": c, "CASE_STATUS": "Certified",
                                                   "DECISION_DATE": "2026-05-01", "JOB_TITLE": "Data Analyst",
                                                   "SOC_CODE": "15-2051", "SOC_TITLE": "Data Scientists",
                                                   "EMPLOYER_NAME": employer_name} for c in cases]}]}


class Authorizer:
    def __init__(self, allow=2):
        self.calls, self.allow = 0, allow

    def __call__(self):
        self.calls += 1
        if self.calls > self.allow:
            raise RuntimeError("SEEDED model-call budget refusal")


class ModelCase(unittest.TestCase):
    def setUp(self):
        if model is None:
            self.fail(f"agent.model is not importable: {IMPORT_ERROR}")
        self.source = model.ReplaySource(RESPONSES, MANIFEST["responses_manifest_sha256"])

    def decide(self, input_id, authorizer=None):
        authorizer = authorizer or Authorizer()
        ret = retrieval_for("SEEDED EMPLOYER INC", ["SYN-BWR-0035"])
        return model.decide(self.source, input_id, "Seeded Employer", "Data Analyst", ret, authorizer), authorizer


class ParseTests(ModelCase):
    def test_valid_and_fenced_responses(self):
        text = json.dumps({"classification": "no match", "reasoning": "r", "case_numbers": ["SYN-1"]})
        expected = {"classification": "no match", "reasoning": "r", "case_numbers": ["SYN-1"]}
        self.assertEqual(model.parse_response(text), expected)
        self.assertEqual(model.parse_response(f"```json\n{text}\n```"), expected)

    def test_invalid_responses_rejected(self):
        good = {"classification": "match", "reasoning": "r", "case_numbers": []}
        bad = ["", "not json", "[]", json.dumps({**good, "entity": "X"}), json.dumps({**good, "classification": "maybe"}),
               json.dumps({**good, "reasoning": 1}), json.dumps({**good, "case_numbers": "SYN-1"}),
               json.dumps({**good, "case_numbers": [1]}), json.dumps({"classification": "match"})]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(model.ResponseInvalid):
                model.parse_response(text)


class PromptTests(ModelCase):
    def test_prompt_contains_bounded_evidence(self):
        ret = retrieval_for("NORTHSTAR ANALYTICS INC", ["SYN-NSI-0003", "SYN-NSI-0002"], dba=["NORTHSTAR"])
        prompt = model.build_prompt("Northstar Analytics Inc.", "Data Analyst", ret)
        for needed in ("Northstar Analytics Inc.", "Data Analyst", "NORTHSTAR ANALYTICS INC", "SYN-NSI-0003",
                       "SYN-NSI-0002", "Withdrawn", "15-2051"):
            self.assertIn(needed, prompt)

    def test_prompt_never_carries_labels_or_unapproved_fields(self):
        """ACTION-SURFACE section 3: no reference labels or unnecessary source data reach Claude."""
        ret = retrieval_for("NORTHSTAR ANALYTICS INC", ["SYN-NSI-0003"])
        ret["reference_label"] = LABEL_MARKER
        ret["candidates"][0]["expected_entities"] = [LABEL_MARKER]
        ret["candidates"][0]["certified_filings"][0]["EMPLOYER_POC_EMAIL"] = PII_MARKER
        prompt = model.build_prompt("Northstar Analytics Inc.", "Data Analyst", ret)
        self.assertNotIn(LABEL_MARKER, prompt)
        self.assertNotIn(PII_MARKER, prompt)


class ReplayTests(ModelCase):
    def test_wrong_manifest_hash_refused(self):
        with self.assertRaises(model.ReplayError):
            model.ReplaySource(RESPONSES, "0" * 64)

    def test_changed_or_missing_response_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = pathlib.Path(tmp) / "responses"
            shutil.copytree(RESPONSES, copy)
            source = model.ReplaySource(copy, MANIFEST["responses_manifest_sha256"])
            self.assertEqual(source.get("001", 1)["provenance"], FIXTURE_PROVENANCE)
            path = copy / "008-1.json"
            path.write_text(path.read_text(encoding="utf-8").replace("SYN-QFS-0001", "SYN-QFS-0002"),
                            encoding="utf-8")
            with self.assertRaises(model.ReplayError):
                source.get("008", 1)
            (copy / "009-1.json").unlink()
            with self.assertRaises(model.ReplayError):
                source.get("009", 1)
            with self.assertRaises(model.ReplayError):
                source.get("001", 2)  # never saved

    def test_valid_first_response(self):
        result, auth = self.decide("001")
        self.assertEqual((result["valid"], result["classification"], result["attempts"], result["retry_count"]),
                         (True, "match", 1, 0))
        self.assertEqual(result["case_numbers"], ["SYN-BWR-0035", "SYN-BWR-0034"])
        self.assertEqual(auth.calls, 1)

    def test_one_retry_after_invalid_response(self):
        """PLAN section 3: at most one retry when the response is invalid JSON or fails the schema."""
        result, auth = self.decide("010")
        self.assertEqual((result["valid"], result["classification"], result["attempts"], result["retry_count"]),
                         (True, "match", 2, 1))
        self.assertEqual(auth.calls, 2)

    def test_still_invalid_after_retry_is_refused(self):
        """PLAN section 4: the model response remains invalid after the retry."""
        result, auth = self.decide("011")
        self.assertEqual((result["valid"], result["classification"], result["case_numbers"], result["attempts"]),
                         (False, None, [], 2))
        self.assertEqual(len(result["errors"]), 2)
        self.assertEqual(auth.calls, 2)

    def test_budget_refusal_stops_before_the_call(self):
        with self.assertRaises(RuntimeError):
            self.decide("010", Authorizer(allow=1))

    def test_replay_is_labelled_and_makes_no_live_call(self):
        """ACTION-SURFACE section 3: replay makes no external request; PLAN 5: replay is distinguished."""
        with no_network_or_subprocess():
            for input_id in INPUT_IDS:
                result, _ = self.decide(input_id)
                self.assertEqual(result["execution_mode"], "replay")
                self.assertEqual(result["provenance"], FIXTURE_PROVENANCE)

    def test_prompt_hash_recorded(self):
        result, _ = self.decide("001")
        ret = retrieval_for("SEEDED EMPLOYER INC", ["SYN-BWR-0035"])
        prompt = model.build_prompt("Seeded Employer", "Data Analyst", ret)
        self.assertEqual(result["prompt_sha256"], hashlib.sha256(prompt.encode("utf-8")).hexdigest())

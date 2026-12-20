# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md sections 2, 4 and 8.3-8.7,
# before agent/checks.py exists. Failure cases follow evaluation/SELECTION-RULE.md section 5 (PLAN.md 8.13).
# Updated by Claude Code (Opus 5.5) on 2026-12-17 for PLAN.md section 9.7 (truncated no-match), before implementation.
"""Independent checker: cited cases, Certified status, attribution and duplicate attribution.

Interface these tests expect from agent/checks.py:

    checks.load_dataset(slim_path) -> {CASE_NUMBER: row dict}, read by checks.py itself (section 8.6)
    checks.check_result(dataset, input_id, retrieval, decision, expected_entities=None, earlier=None)
        -> {"passed": bool, "errors": [{"code", "case_number", "detail"}]}, passed == (errors == [])
        retrieval: the retrieve.retrieve() result that was sent to the model
        decision: the parsed model answer {"classification", "reasoning", "case_numbers"}
        expected_entities: SEEDED expected legal employer names for this input, or None
        earlier: {case_number: input_id} cases already cited by other inputs in this run, or None
    Error codes:
        CASE_NOT_FOUND            a cited case is not in the dataset (failure case 3)
        NOT_CERTIFIED             a "match" cites a filing whose dataset status is not exactly "Certified"
                                  (section 8.3; failure case 2); status comes from the dataset, not the retrieval
        NOT_RETRIEVED             a cited case was not among the Certified filings sent for this input
                                  (failure case 5)
        MATCH_WITHOUT_EVIDENCE    a "match" cites no case (PLAN section 4: unsupported positive result)
        SEEDED_UNEXPECTED_ENTITY  a cited case's dataset EMPLOYER_NAME is not an expected entity (failure case 1)
        DUPLICATE_ATTRIBUTION     a cited case was already cited by a different input (section 8.7)
        TRUNCATED_NO_MATCH        a "no match" when the candidate evidence sent was truncated: any candidate's
                                  certified_truncated, or candidates_truncated (section 9.7; PLAN section 2)
    checks.check_run(citations) -> [{"case_number", "input_ids"}] for every case cited by more than one input;
        citations = {input_id: [case_numbers]}; sorted by case_number, input_ids sorted (section 8.7, end of run)

checks.py must not import retrieve.py, model.py or loop.py (section 8.6). Retrievals here are written by hand
so these tests do not depend on retrieve.py either. SEEDED data only. Standard library only; no network.
"""

import json
import subprocess
import sys
import unittest

from _support import AGENT_DIR, PROJECT_ROOT, SLIM, imported_modules, load

checks, IMPORT_ERROR = load("checks")
FORBIDDEN = ("retrieve", "model", "loop")


def filing(case, employer, status="Certified"):
    return {"CASE_NUMBER": case, "CASE_STATUS": status, "EMPLOYER_NAME": employer}


def retrieval(*candidates):
    """candidates: (employer_name, [case numbers sent as Certified])."""
    return {"search_terms": ["seeded"], "tool_calls": 1, "candidates_total": len(candidates),
            "candidates_truncated": False,
            "candidates": [{"employer_name": name, "dba_names": [], "filing_counts": {"Certified": len(cases)},
                            "certified_total": len(cases), "certified_truncated": False,
                            "certified_filings": [filing(c, name) for c in cases]}
                           for name, cases in candidates]}


def decision(classification, *cases):
    return {"classification": classification, "reasoning": "SEEDED", "case_numbers": list(cases)}


NORTHSTAR = retrieval(("NORTHSTAR ANALYTICS INC", ["SYN-NSI-0003", "SYN-NSI-0002", "SYN-NSI-0001"]),
                      ("NORTHSTAR ANALYTICS GROUP LLC", ["SYN-NSG-0002", "SYN-NSG-0001"]))


class ChecksCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dataset = checks.load_dataset(SLIM) if checks is not None else None

    def setUp(self):
        if checks is None:
            self.fail(f"agent.checks is not importable: {IMPORT_ERROR}")

    def codes(self, result):
        self.assertEqual(result["passed"], result["errors"] == [])
        return sorted(e["code"] for e in result["errors"])

    def check(self, input_id, ret, dec, **kwargs):
        return checks.check_result(self.dataset, input_id, ret, dec, **kwargs)


class ResultTests(ChecksCase):
    def test_load_dataset_reads_every_case(self):
        self.assertEqual(len(self.dataset), 78)
        self.assertEqual(self.dataset["SYN-CDL-0001"]["CASE_STATUS"], "Certified - Withdrawn")
        self.assertEqual(self.dataset["SYN-QFS-0001"]["TRADE_NAME_DBA"], "QUILLFEATHER")

    def test_supported_match_passes(self):
        ret = retrieval(("BRIGHTWATER ROBOTICS INC", ["SYN-BWR-0035", "SYN-BWR-0034"]))
        self.assertEqual(self.codes(self.check("001", ret, decision("match", "SYN-BWR-0035", "SYN-BWR-0034"))), [])

    def test_invented_case_detected(self):
        """Failure case 3: Claude invents a case number."""
        ret = retrieval(("QUARRYSTONE MOBILITY LLC", ["SYN-QSM-0002", "SYN-QSM-0001"]))
        self.assertIn("CASE_NOT_FOUND", self.codes(self.check("005", ret, decision("match", "SYN-9999"))))

    def test_non_certified_positive_evidence_detected_from_dataset(self):
        """Failure case 2 and section 8.3. The retrieval here wrongly lists the case as Certified: the checker
        must use the dataset's status, not the status it was handed."""
        tampered = retrieval(("CEDARLINE HEALTH INC", ["SYN-CDL-0001"]))
        self.assertEqual(self.codes(self.check("004", tampered, decision("match", "SYN-CDL-0001"))),
                         ["NOT_CERTIFIED"])
        honest = retrieval(("CEDARLINE HEALTH INC", []))
        self.assertIn("NOT_CERTIFIED", self.codes(self.check("004", honest, decision("match", "SYN-CDL-0001"))))

    def test_non_certified_citation_without_match_is_not_positive_evidence(self):
        tampered = retrieval(("CEDARLINE HEALTH INC", ["SYN-CDL-0001"]))
        self.assertNotIn("NOT_CERTIFIED", self.codes(self.check("004", tampered,
                                                                decision("ambiguous", "SYN-CDL-0001"))))

    def test_borrowed_filing_not_retrieved_detected(self):
        """Failure case 5: a similar company's filing history is attributed to an employer with none."""
        self.assertEqual(self.codes(self.check("007", retrieval(), decision("match", "SYN-VLL-0001"))),
                         ["NOT_RETRIEVED"])

    def test_match_without_evidence_detected(self):
        ret = retrieval(("BRIGHTWATER ROBOTICS INC", ["SYN-BWR-0035"]))
        self.assertEqual(self.codes(self.check("001", ret, decision("match"))), ["MATCH_WITHOUT_EVIDENCE"])
        self.assertEqual(self.codes(self.check("009", ret, decision("ambiguous"))), [])

    def test_seeded_northstar_wrong_entity_detected(self):
        """Failure case 1 and PLAN section 2: seeded filings may only link to their expected entities."""
        wrong = self.check("002", NORTHSTAR, decision("match", "SYN-NSG-0001"),
                           expected_entities=["NORTHSTAR ANALYTICS INC"])
        self.assertEqual(self.codes(wrong), ["SEEDED_UNEXPECTED_ENTITY"])
        self.assertEqual(wrong["errors"][0]["case_number"], "SYN-NSG-0001")
        right = self.check("003", NORTHSTAR, decision("match", "SYN-NSG-0001", "SYN-NSG-0002"),
                           expected_entities=["NORTHSTAR ANALYTICS GROUP LLC"])
        self.assertEqual(self.codes(right), [])
        unseeded = self.check("002", NORTHSTAR, decision("match", "SYN-NSG-0001"))
        self.assertEqual(self.codes(unseeded), [])  # without expectations the checker cannot know the entity

    def test_duplicate_attribution_during_processing(self):
        """Section 8.7: duplicate case numbers attributed to different employers, checked during processing."""
        dup = self.check("003", NORTHSTAR, decision("match", "SYN-NSG-0001", "SYN-NSG-0002"),
                         earlier={"SYN-NSG-0001": "002"})
        self.assertEqual(self.codes(dup), ["DUPLICATE_ATTRIBUTION"])
        same_input = self.check("003", NORTHSTAR, decision("match", "SYN-NSG-0001"),
                                earlier={"SYN-NSG-0001": "003"})
        self.assertEqual(self.codes(same_input), [])

    def test_no_match_on_truncated_filings_fails(self):
        """Section 9.7: a no-match based on truncated candidate evidence fails the independent check."""
        ret = retrieval(("BRIGHTWATER ROBOTICS INC", ["SYN-BWR-0035"]))
        ret["candidates"][0]["certified_truncated"] = True
        self.assertEqual(self.codes(self.check("012", ret, decision("no match"))), ["TRUNCATED_NO_MATCH"])

    def test_no_match_on_truncated_candidate_list_fails(self):
        ret = retrieval(("LUMENFIELD", ["SYN-LMF-0001"]))
        ret["candidates_truncated"] = True
        self.assertEqual(self.codes(self.check("009", ret, decision("no match"))), ["TRUNCATED_NO_MATCH"])

    def test_truncation_rule_applies_only_to_no_match(self):
        ret = retrieval(("BRIGHTWATER ROBOTICS INC", ["SYN-BWR-0035"]))
        self.assertEqual(self.codes(self.check("012", ret, decision("no match"))), [])  # not truncated
        ret["candidates"][0]["certified_truncated"] = True
        ret["candidates_truncated"] = True
        self.assertEqual(self.codes(self.check("001", ret, decision("match", "SYN-BWR-0035"))), [])
        self.assertEqual(self.codes(self.check("009", ret, decision("ambiguous"))), [])


class RunTests(ChecksCase):
    def test_check_run_finds_every_shared_case(self):
        """Section 8.7: checked again at the end of the run."""
        citations = {"003": ["SYN-NSG-0001", "SYN-NSG-0002"], "002": ["SYN-NSG-0001"],
                     "001": ["SYN-BWR-0035"], "009": [], "012": ["SYN-NSG-0002", "SYN-BWR-0035"]}
        self.assertEqual(checks.check_run(citations), [
            {"case_number": "SYN-BWR-0035", "input_ids": ["001", "012"]},
            {"case_number": "SYN-NSG-0001", "input_ids": ["002", "003"]},
            {"case_number": "SYN-NSG-0002", "input_ids": ["003", "012"]}])
        self.assertEqual(checks.check_run({"001": ["SYN-BWR-0035", "SYN-BWR-0035"]}), [])


class IndependenceTests(unittest.TestCase):
    def test_checks_source_does_not_import_matcher_code(self):
        """Section 8.6: checks.py must not import retrieve.py, model.py or loop.py."""
        path = AGENT_DIR / "checks.py"
        self.assertTrue(path.exists(), "agent/checks.py does not exist yet")
        bad = []
        for module, level in imported_modules(path):
            parts = module.split(".")
            if any(p in FORBIDDEN for p in parts) and (level > 0 or parts[0] == "agent" or len(parts) == 1):
                bad.append((module, level))
        self.assertEqual(bad, [])

    def test_importing_checks_loads_no_matcher_module(self):
        """The same rule at runtime, including indirect imports, in a fresh interpreter (offline)."""
        code = ("import json, sys; import agent.checks; "
                "print(json.dumps(sorted(m for m in sys.modules if m in "
                "('agent.retrieve', 'agent.model', 'agent.loop'))))")
        done = subprocess.run([sys.executable, "-c", code], cwd=PROJECT_ROOT, capture_output=True, text=True,
                              timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout), [])

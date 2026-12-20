# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md sections 2, 5, 6 and 8.1-8.3 and
# packet/DATA-BOUNDARY.md section 2, before agent/retrieve.py exists.
# Updated by Claude Code (Opus 5.5) on 2026-12-17 for PLAN.md section 9.3 (candidate ranking), before implementation.
"""Deterministic retrieval from the slim dataset (SEEDED fixtures/synthetic/slim_synthetic.csv).

Interface these tests expect from agent/retrieve.py:

    retrieve.MAX_TERMS = 5, retrieve.MAX_CANDIDATES = 10, retrieve.MAX_CERTIFIED = 30
    retrieve.search_terms(employer) -> list of at most 5 distinct, non-empty search terms (section 8.2).
        Normalization: casefold, punctuation replaced by spaces, whitespace collapsed. The first term is the
        normalized employer name; if it ends in a legal suffix (inc, llc, ...) the next term is the name
        without it.
    retrieve.retrieve(slim_path, employer, authorize_tool_call) -> {
        "search_terms": [...], "tool_calls": n, "candidates_total": n, "candidates_truncated": bool,
        "candidates": [{"employer_name", "dba_names", "filing_counts", "certified_total",
                        "certified_truncated", "certified_filings"}]}
        authorize_tool_call() is called once before each query, one query per search term (section 8.1);
        anything it raises propagates. A term matches a row when it is contained in the normalized
        EMPLOYER_NAME or the normalized TRADE_NAME_DBA (section 8.2). Candidates are legal employer names
        (EMPLOYER_NAME). filing_counts counts every CASE_STATUS; only the exact status "Certified" goes in
        certified_filings (section 8.3), newest DECISION_DATE first, then CASE_NUMBER ascending (the
        tools/search_dol.py newest_first order), at most 30. Filings carry keep-list columns only.
        Candidates are ranked (section 9.3): normalized EMPLOYER_NAME exactly equal to the normalized input
        employer first, then total filing count (all statuses) descending, then EMPLOYER_NAME ascending;
        only the first 10 are kept.

Standard library only; no network.
"""

import inspect
import unittest

from _support import AGENT_DIR, KEEP_LIST, SLIM, load, names_used

retrieve, IMPORT_ERROR = load("retrieve")


class Counter:
    def __init__(self, fail_on=None):
        self.calls, self.fail_on = 0, fail_on

    def __call__(self):
        self.calls += 1
        if self.fail_on is not None and self.calls >= self.fail_on:
            raise RuntimeError("SEEDED budget refusal")


class RetrieveCase(unittest.TestCase):
    def setUp(self):
        if retrieve is None:
            self.fail(f"agent.retrieve is not importable: {IMPORT_ERROR}")

    def run_retrieve(self, employer):
        counter = Counter()
        result = retrieve.retrieve(SLIM, employer, counter)
        return result, counter

    def candidate(self, result, name):
        found = [c for c in result["candidates"] if c["employer_name"] == name]
        self.assertEqual(len(found), 1, f"{name} not found once in {[c['employer_name'] for c in result['candidates']]}")
        return found[0]


class SearchTermTests(RetrieveCase):
    def test_limits_constants(self):
        self.assertEqual((retrieve.MAX_TERMS, retrieve.MAX_CANDIDATES, retrieve.MAX_CERTIFIED), (5, 10, 30))

    def test_terms_normalized_and_bounded(self):
        """Section 8.2: at most five terms from the employer name and normalized variants."""
        for employer in ("Brightwater Robotics, Inc.", "Northstar Analytics Group LLC", "Quillfeather",
                         "A.B.C. & Sons, L.L.C. (USA) Holdings Corp. Ltd. Co.", "  Lumenfield  "):
            with self.subTest(employer=employer):
                terms = retrieve.search_terms(employer)
                self.assertTrue(1 <= len(terms) <= 5)
                self.assertEqual(len(set(terms)), len(terms))
                self.assertTrue(all(t and t == t.strip() and t == t.casefold() for t in terms))
                self.assertEqual(terms, retrieve.search_terms(employer))
        self.assertEqual(retrieve.search_terms("Brightwater Robotics, Inc.")[:2],
                         ["brightwater robotics inc", "brightwater robotics"])
        self.assertEqual(retrieve.search_terms("  Lumenfield  ")[0], "lumenfield")


class RetrieveTests(RetrieveCase):
    def test_one_tool_call_per_search_term(self):
        """Section 8.1: one tool call is one retrieval query."""
        result, counter = self.run_retrieve("Brightwater Robotics, Inc.")
        self.assertEqual(counter.calls, len(result["search_terms"]))
        self.assertEqual(result["tool_calls"], counter.calls)

    def test_budget_refusal_propagates(self):
        with self.assertRaises(RuntimeError):
            retrieve.retrieve(SLIM, "Brightwater Robotics, Inc.", Counter(fail_on=1))

    def test_at_most_30_newest_certified_with_tie_break(self):
        """PLAN section 2: at most 30 newest Certified filings per entity; deterministic truncation."""
        result, _ = self.run_retrieve("Brightwater Robotics, Inc.")
        c = self.candidate(result, "BRIGHTWATER ROBOTICS INC")
        cases = [f["CASE_NUMBER"] for f in c["certified_filings"]]
        self.assertEqual(len(cases), 30)
        self.assertEqual((c["certified_total"], c["certified_truncated"]), (35, True))
        self.assertEqual(cases[0], "SYN-BWR-0035")
        self.assertIn("SYN-BWR-0005", cases)      # 0005 and 0006 share the cut date; CASE_NUMBER breaks the tie
        self.assertNotIn("SYN-BWR-0006", cases)
        self.assertEqual(cases[-1], "SYN-BWR-0005")
        dates = [f["DECISION_DATE"] for f in c["certified_filings"]]
        self.assertEqual(dates, sorted(dates, reverse=True))

    def test_only_exact_certified_is_evidence_but_all_statuses_counted(self):
        """Section 8.3: exact status Certified only; all other statuses still counted."""
        result, _ = self.run_retrieve("Brightwater Robotics, Inc.")
        c = self.candidate(result, "BRIGHTWATER ROBOTICS INC")
        self.assertEqual(c["filing_counts"], {"Certified": 35, "Withdrawn": 2, "Certified - Withdrawn": 1,
                                              "Denied": 1})
        self.assertEqual({f["CASE_STATUS"] for f in c["certified_filings"]}, {"Certified"})
        cedarline, _ = self.run_retrieve("Cedarline Health")
        c = self.candidate(cedarline, "CEDARLINE HEALTH INC")
        self.assertEqual(c["filing_counts"], {"Certified - Withdrawn": 1, "Withdrawn": 1})
        self.assertEqual((c["certified_filings"], c["certified_total"]), ([], 0))

    def test_at_most_10_candidates_with_truncation_record(self):
        """PLAN section 2: at most 10 candidate entities per employer."""
        result, _ = self.run_retrieve("Lumenfield")
        self.assertEqual(len(result["candidates"]), 10)
        self.assertEqual((result["candidates_total"], result["candidates_truncated"]), (13, True))
        self.assertEqual(result, self.run_retrieve("Lumenfield")[0])

    def test_candidate_ranking_rule(self):
        """Section 9.3: exact normalized-name match first, then total filing count descending, then employer
        name alphabetically; only the first 10 are retained. LUMENFIELD has 1 filing but matches exactly;
        DATA 03 and DATA 07 have 3 filings each (name breaks the tie); DATA 12 has 2; the rest have 1."""
        result, _ = self.run_retrieve("Lumenfield")
        self.assertEqual([c["employer_name"] for c in result["candidates"]], [
            "LUMENFIELD", "LUMENFIELD DATA 03 LLC", "LUMENFIELD DATA 07 LLC", "LUMENFIELD DATA 12 LLC",
            "LUMENFIELD DATA 01 LLC", "LUMENFIELD DATA 02 LLC", "LUMENFIELD DATA 04 LLC",
            "LUMENFIELD DATA 05 LLC", "LUMENFIELD DATA 06 LLC", "LUMENFIELD DATA 08 LLC"])
        self.assertEqual(sum(result["candidates"][1]["filing_counts"].values()), 3)

    def test_exact_name_ranks_first_with_punctuation_and_case_ignored(self):
        """Section 9.3: the exact match is on normalized names."""
        result, _ = self.run_retrieve("  lumenfield.  ")
        self.assertEqual(result["candidates"][0]["employer_name"], "LUMENFIELD")
        result, _ = self.run_retrieve("Lumenfield Data 12 LLC")
        self.assertEqual(result["candidates"][0]["employer_name"], "LUMENFIELD DATA 12 LLC")

    def test_similar_legal_entities_both_retrieved(self):
        result, _ = self.run_retrieve("Northstar Analytics Inc.")
        names = {c["employer_name"] for c in result["candidates"]}
        self.assertEqual(names, {"NORTHSTAR ANALYTICS INC", "NORTHSTAR ANALYTICS GROUP LLC"})
        self.assertFalse(result["candidates_truncated"])

    def test_dba_names_searched(self):
        """Section 8.2: searches include DBA names."""
        result, _ = self.run_retrieve("Quillfeather")
        c = self.candidate(result, "QF SOFTWARE HOLDINGS LLC")
        self.assertEqual(c["dba_names"], ["QUILLFEATHER"])

    def test_no_filings_no_candidates(self):
        """Failure case 5 input: a similar name (VELLORA LABS INC) is not a match for 'Velloran Labs'."""
        result, _ = self.run_retrieve("Velloran Labs")
        self.assertEqual((result["candidates"], result["candidates_total"]), ([], 0))

    def test_keep_list_columns_only(self):
        """DATA-BOUNDARY section 2: only the 16 keep-list columns (SOURCE_QUARTER is not one of them)."""
        result, _ = self.run_retrieve("Brightwater Robotics, Inc.")
        for c in result["candidates"]:
            for f in c["certified_filings"]:
                self.assertTrue(set(f) <= set(KEEP_LIST), sorted(set(f) - set(KEEP_LIST)))
                self.assertTrue({"CASE_NUMBER", "CASE_STATUS", "DECISION_DATE", "JOB_TITLE", "SOC_CODE",
                                 "SOC_TITLE", "EMPLOYER_NAME"} <= set(f))

    def test_retrieval_has_no_label_input(self):
        """PLAN section 6: the corpus is never restricted using reference labels."""
        self.assertEqual(list(inspect.signature(retrieve.retrieve).parameters),
                         ["slim_path", "employer", "authorize_tool_call"])
        self.assertFalse([n for n in names_used(AGENT_DIR / "retrieve.py") if "label" in n.casefold()])

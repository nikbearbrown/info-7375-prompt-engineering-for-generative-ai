# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md sections 2, 4, 8.3-8.7, 9.6 and 9.7 and
# tests/test_checks.py (commit 53609c5d).
"""Independent checker: verifies the model's cited evidence against the slim dataset itself.

Standard library only. This module reads the slim file on its own and never imports retrieve.py, model.py or
loop.py (PLAN.md section 8.6), so a retrieval or model bug cannot also hide in the check. Statuses and
employer names always come from the dataset, never from the retrieval it is handed.

Known limits (PLAN.md 9.4 and 9.6, Gap Account): occupational relevance is not checked, and without SEEDED
expectations the checker cannot always establish the correct legal entity.
"""

import collections
import csv

CERTIFIED = "Certified"
FIELDS = ("CASE_NUMBER", "CASE_STATUS", "DECISION_DATE", "JOB_TITLE", "SOC_CODE", "SOC_TITLE", "EMPLOYER_NAME",
          "TRADE_NAME_DBA")


def load_dataset(slim_path):
    """{CASE_NUMBER: row} with the fields the checks need, read directly from the slim CSV."""
    with open(slim_path, newline="", encoding="utf-8") as handle:
        return {row["CASE_NUMBER"]: {f: row[f] for f in FIELDS} for row in csv.DictReader(handle)}


def _error(code, case_number, detail):
    return {"code": code, "case_number": case_number, "detail": detail}


def check_result(dataset, input_id, retrieval, decision, expected_entities=None, earlier=None):
    """Check one parsed model answer; see tests/test_checks.py for the error codes."""
    classification, cases = decision["classification"], decision["case_numbers"]
    sent = {f["CASE_NUMBER"] for c in retrieval["candidates"] for f in c["certified_filings"]}
    errors = []
    if classification == "match" and not cases:
        errors.append(_error("MATCH_WITHOUT_EVIDENCE", None, "a match must cite at least one Certified filing"))
    for case in dict.fromkeys(cases):
        row = dataset.get(case)
        if row is None:
            errors.append(_error("CASE_NOT_FOUND", case, "cited case is not in the dataset"))
            continue
        if case not in sent:
            errors.append(_error("NOT_RETRIEVED", case,
                                 f"cited case (employer {row['EMPLOYER_NAME']}) was not among the filings sent"))
        if classification == "match" and row["CASE_STATUS"] != CERTIFIED:
            errors.append(_error("NOT_CERTIFIED", case,
                                 f"dataset status is {row['CASE_STATUS']!r}, not {CERTIFIED!r}"))
        if expected_entities is not None and row["EMPLOYER_NAME"] not in expected_entities:
            errors.append(_error("SEEDED_UNEXPECTED_ENTITY", case,
                                 f"filed by {row['EMPLOYER_NAME']}, expected one of {sorted(expected_entities)}"))
        if earlier and earlier.get(case) not in (None, input_id):
            errors.append(_error("DUPLICATE_ATTRIBUTION", case, f"already cited by input {earlier[case]}"))
    truncated = retrieval["candidates_truncated"] or any(c["certified_truncated"] for c in retrieval["candidates"])
    if classification == "no match" and truncated:
        errors.append(_error("TRUNCATED_NO_MATCH", None,
                             "no match based on truncated candidate evidence (PLAN.md 9.7)"))
    return {"passed": not errors, "errors": errors}


def check_run(citations):
    """End-of-run duplicate attributions: every case cited by more than one input (PLAN.md 8.7)."""
    by_case = collections.defaultdict(set)
    for input_id, cases in citations.items():
        for case in cases:
            by_case[case].add(input_id)
    return [{"case_number": case, "input_ids": sorted(ids)} for case, ids in sorted(by_case.items()) if len(ids) > 1]

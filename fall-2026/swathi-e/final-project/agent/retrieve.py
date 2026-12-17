# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md sections 2, 5, 6, 8.1-8.3 and 9.3,
# packet/DATA-BOUNDARY.md section 2 and tests/test_retrieve.py (commit 53609c5d). The newest-first order is the
# one in tools/search_dol.py (newest_first), used for hand labelling.
"""Deterministic candidate retrieval from the slim DOL dataset.

One search term = one retrieval query = one tool call (section 8.1): authorize_tool_call() is called, then the
slim file is scanned once for that term. A term matches a row when it is contained in the normalized
EMPLOYER_NAME or TRADE_NAME_DBA (section 8.2). Candidates are legal employer names (EMPLOYER_NAME), ranked by
exact normalized-name match, then total filing count descending, then name (section 9.3); at most 10 are
kept. Every status is counted; only the exact status "Certified" is evidence (section 8.3), newest 30 first.
"""

import collections
import csv
import re

MAX_TERMS = 5
MAX_CANDIDATES = 10
MAX_CERTIFIED = 30
CERTIFIED = "Certified"
KEEP_LIST = ("CASE_NUMBER", "CASE_STATUS", "RECEIVED_DATE", "DECISION_DATE", "VISA_CLASS", "JOB_TITLE",
             "SOC_CODE", "SOC_TITLE", "FULL_TIME_POSITION", "EMPLOYER_NAME", "TRADE_NAME_DBA",
             "EMPLOYER_CITY", "EMPLOYER_STATE", "NAICS_CODE", "WORKSITE_CITY", "WORKSITE_STATE")
# Trailing legal-form words, as tuples of normalized tokens ("L.L.C." normalizes to "l l c").
LEGAL_SUFFIXES = (("inc",), ("incorporated",), ("llc",), ("l", "l", "c"), ("corp",), ("corporation",),
                  ("co",), ("company",), ("ltd",), ("limited",), ("lp",), ("llp",), ("pllc",), ("pc",))
_NOT_WORD = re.compile(r"[\W_]+")


def normalize(text):
    """Casefold, replace punctuation with spaces, collapse whitespace."""
    return _NOT_WORD.sub(" ", (text or "").casefold()).strip()


def _strip_suffix(tokens):
    for suffix in LEGAL_SUFFIXES:
        if len(tokens) > len(suffix) and tuple(tokens[-len(suffix):]) == suffix:
            return tokens[:-len(suffix)]
    return None


def search_terms(employer):
    """At most MAX_TERMS distinct terms: the normalized name, then the name with trailing legal suffixes
    removed one at a time."""
    tokens = normalize(employer).split()
    terms = [" ".join(tokens)] if tokens else []
    while len(terms) < MAX_TERMS and (tokens := _strip_suffix(tokens)):
        term = " ".join(tokens)
        if term not in terms:
            terms.append(term)
    return terms


def _query(slim_path, term):
    """One scan of the slim file: keep-list fields of every row whose employer or DBA name contains term."""
    with open(slim_path, newline="", encoding="utf-8") as handle:
        return [{field: row[field] for field in KEEP_LIST} for row in csv.DictReader(handle)
                if term in normalize(row["EMPLOYER_NAME"]) or term in normalize(row["TRADE_NAME_DBA"])]


def newest_first(filings):
    """DECISION_DATE descending, blank dates last, then CASE_NUMBER ascending (tools/search_dol.py)."""
    dated = sorted((f for f in filings if f["DECISION_DATE"]), key=lambda f: f["CASE_NUMBER"])
    dated.sort(key=lambda f: f["DECISION_DATE"], reverse=True)
    undated = sorted((f for f in filings if not f["DECISION_DATE"]), key=lambda f: f["CASE_NUMBER"])
    return dated + undated


def _candidate(name, filings):
    certified = newest_first([f for f in filings if f["CASE_STATUS"] == CERTIFIED])
    return {"employer_name": name,
            "dba_names": sorted({f["TRADE_NAME_DBA"] for f in filings if f["TRADE_NAME_DBA"].strip()}),
            "filing_counts": dict(collections.Counter(f["CASE_STATUS"] for f in filings)),
            "certified_total": len(certified),
            "certified_truncated": len(certified) > MAX_CERTIFIED,
            "certified_filings": certified[:MAX_CERTIFIED]}


def retrieve(slim_path, employer, authorize_tool_call):
    """Search, group by legal employer, rank and truncate; see the module docstring."""
    terms = search_terms(employer)
    found = {}
    for term in terms:
        authorize_tool_call()
        for row in _query(slim_path, term):
            found.setdefault((row["CASE_NUMBER"], row["EMPLOYER_NAME"]), row)  # a row found by two terms counts once
    by_employer = collections.defaultdict(list)
    for row in found.values():
        by_employer[row["EMPLOYER_NAME"]].append(row)
    wanted = normalize(employer)
    ranked = sorted(by_employer.items(),
                    key=lambda item: (normalize(item[0]) != wanted, -len(item[1]), item[0]))
    return {"search_terms": terms, "tool_calls": len(terms), "candidates_total": len(ranked),
            "candidates_truncated": len(ranked) > MAX_CANDIDATES,
            "candidates": [_candidate(name, filings) for name, filings in ranked[:MAX_CANDIDATES]]}

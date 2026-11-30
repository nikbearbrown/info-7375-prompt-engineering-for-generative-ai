"""Plausible-but-WRONG versions of three checks, for tests/run_vs_wrong_stubs.
Not used by the pipeline.

1. check_live_wrong: treats a board that failed to fetch as "every id gone"
   (the JS2 failure: a failed fetch collapsed into a real-looking answer).
2. check_pay_wrong: "supported" if ANY claimed number appears in the posting
   (a summary with one right number and one invented number passes).
3. check_location_wrong: case-insensitive "contains any word" match - a
   paraphrase or a single shared word counts as grounding.
"""
from js4 import checks

# Bound at import so a stub patched over checks.<name> does not call itself.
_real_pay, _real_location = checks.check_pay, checks.check_location


def check_live_wrong(remembered, fetch_by_board, run):
    rows = []
    for board, id_ in remembered:
        ids = (fetch_by_board.get(board) or {}).get("ids", set())
        rows.append({"check": "live", "board": board, "id": id_, "result": "live" if id_ in ids else "gone",
                     "detail": ""})
    return rows


def check_pay_wrong(posting, summary):
    row = _real_pay(posting, summary)
    if row["result"] == "mismatch" and set(row["claim_values"]) & set(row["posting_values"]):
        row.update(result="supported", unmatched_claim_values=[])
    return row


def check_location_wrong(posting, claimed):
    row = _real_location(posting, claimed)
    text = " ".join(t for _, t in checks.segments(posting)).lower()
    if claimed.strip() and any(w.strip(",").lower() in text for w in claimed.split()):
        row["result"] = "supported"
    return row

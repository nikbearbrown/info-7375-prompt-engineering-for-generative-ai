"""Keyword baseline (CONTRACT.md section 7)."""
from citeline.baseline import keyword_answer
from citeline.contract import CATEGORIES


def test_answers_in_contract_format():
    a = keyword_answer("db: query took 31000 ms, statement timeout\n")
    assert set(a) == {"cause", "cited_lines", "reason"} and a["cause"] in CATEGORIES
    assert len(a["cited_lines"]) <= 5


def test_timeout_maps_to_db_slow():
    a = keyword_answer("GET /orders 200\ndb: canceling statement due to statement timeout\n")
    assert a["cause"] == "db_slow" and a["cited_lines"] == [2]


def test_no_keywords_means_abstain():
    a = keyword_answer("GET /orders 200\nGET /health 200\n")
    assert a == {"cause": "insufficient_evidence", "cited_lines": [], "reason": "no keyword matched"}

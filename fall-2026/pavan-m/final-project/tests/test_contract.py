"""Prompt contract (CONTRACT.md section 2)."""
import json
import pytest
from citeline.contract import parse_answer, ContractError


def ok(**kw):
    a = {"cause": "db_slow", "cited_lines": [3, 7], "reason": "Queries time out at the database."}
    a.update(kw)
    return json.dumps(a)


def test_valid_answer_parses():
    assert parse_answer(ok()) == {"cause": "db_slow", "cited_lines": [3, 7], "reason": "Queries time out at the database."}


def test_one_code_fence_is_tolerated():
    assert parse_answer("```json\n" + ok() + "\n```")["cause"] == "db_slow"


@pytest.mark.parametrize("text", [
    "not json",
    "The cause is db_slow.",
    json.dumps(["db_slow"]),
    ok(cause="network_issue"),                       # unknown category
    ok(cited_lines="3"),                             # not a list
    ok(cited_lines=[3, "7"]),                        # not whole numbers
    ok(cited_lines=[3.0]),
    ok(cited_lines=[True]),
    ok(cited_lines=[1, 2, 3, 4, 5, 6]),              # more than 5
    ok(cited_lines=[]),                              # empty for a real cause
    ok(reason=""),
    ok(reason="   "),
    json.dumps({"cause": "db_slow", "cited_lines": [3]}),                        # missing key
    json.dumps({"cause": "db_slow", "cited_lines": [3], "reason": "x", "fix": "restart"}),  # extra key
])
def test_contract_breaks_are_rejected(text):
    with pytest.raises(ContractError):
        parse_answer(text)


def test_abstain_may_cite_nothing():
    a = parse_answer(ok(cause="insufficient_evidence", cited_lines=[]))
    assert a["cause"] == "insufficient_evidence" and a["cited_lines"] == []

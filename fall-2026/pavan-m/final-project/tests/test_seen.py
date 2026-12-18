"""CONTRACT_V2 section 4: the seen check."""
from citeline.seen import check_seen


def answer(lines, cause="db_slow"):
    return {"cause": cause, "cited_lines": lines, "reason": "r"}


def test_all_cited_lines_seen_passes():
    assert check_seen(answer([12, 14]), {11, 12, 13, 14}) is True


def test_one_unseen_cited_line_fails():
    assert check_seen(answer([12, 30]), {12}) is False


def test_nothing_seen_but_lines_cited_fails():
    assert check_seen(answer([12]), set()) is False


def test_abstention_citing_nothing_passes():
    assert check_seen(answer([], "insufficient_evidence"), set()) is True


def test_seen_may_be_a_list():
    assert check_seen(answer([2]), [1, 2, 3]) is True

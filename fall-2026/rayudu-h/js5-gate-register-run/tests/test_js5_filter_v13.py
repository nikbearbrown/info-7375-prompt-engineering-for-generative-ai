"""FILTER.md v1.3 (Dec 16, Hemanth): R17 rejects from 4+ years. Postings are CONSTRUCTED."""
from conftest import posting
from js3 import audit, filterdoc, score
from test_js3_wrong_versions import FILLER


def _r(text, flt=None):
    return score.score(posting("v13", "Data Engineer", FILLER + f"<p>Python and SQL. {text}</p>"), flt or filterdoc.load())


def test_v13_rejects_four_years():
    r = _r("You have 4+ years of experience.", audit.versions()["1.3"])
    assert audit.versions()["1.3"]["filter_version"] == "1.3"
    assert r["decision"] == "rejected" and r["decided_by"] == "R17" and r["years_asked"] == 4


def test_v13_keeps_three_years_and_none():
    v13 = audit.versions()["1.3"]
    assert _r("You have 3+ years of experience.", v13)["decision"] == "kept"
    assert _r("We value curiosity.", v13)["decision"] == "kept"


def test_v12_is_rebuilt_exactly():
    assert _r("You have 4+ years of experience.", audit.versions()["1.2"])["decision"] == "kept"

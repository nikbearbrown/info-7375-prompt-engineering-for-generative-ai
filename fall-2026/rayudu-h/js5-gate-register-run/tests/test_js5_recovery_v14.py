"""The recovery from Hemanth's predicted failures (H3-H6), FILTER.md v1.4 and the gate. Postings are CONSTRUCTED."""
from conftest import posting
from js3 import audit, filterdoc, score
from js5 import gate
from test_js3_wrong_versions import FILLER


def _r(title, text, flt=None):
    return score.score(posting("v14", title, FILLER + f"<p>{text}</p>"), flt or filterdoc.load())


def test_h3_years_in_words_count():
    for t in ("You have four years of experience.", "Four or more years required.", "At least five years.",
              "four (4) years of experience", "Ten+ years building systems."):
        assert _r("Data Engineer", "Python and SQL. " + t)["decision"] == "rejected", t
    assert _r("Data Engineer", "Python and SQL. Three years of experience.")["decision"] == "kept"
    assert _r("Data Engineer", "Python and SQL. One of four teams; we value years of curiosity.")["decision"] == "kept"
    assert _r("Data Engineer", "Python and SQL. four years.", audit.versions()["1.3"])["decision"] == "kept"   # old: missed


def test_h4_toronto_ca_is_canada_but_dublin_ca_is_california():
    assert gate.location_check("Toronto, CA")[0] == "skip"
    assert gate.location_check("Vancouver, BC")[0] == "skip"
    assert gate.location_check("Dublin, CA")[0] == "pass"
    assert gate.location_check("San Francisco, CA")[0] == "pass"


def test_h5_appliedai_one_word_is_a_role_word():
    assert _r("AppliedAI Specialist", "Python and SQL. 2+ years.")["decision"] == "kept"
    assert _r("AppliedAI Specialist", "Python and SQL. 2+ years.", audit.versions()["1.3"])["decision"] == "rejected"


def test_h6_microsoft_stack_counts():
    t = "Azure Data Factory, Azure Synapse, Microsoft Fabric, C# and .NET. 1+ years."
    assert _r("Data Engineer", t)["decision"] == "kept"
    assert _r("Data Engineer", t, audit.versions()["1.3"])["decision"] == "rejected"


def test_h5_applied_ai_ranked_first():
    assert gate.APPLIED_AI.search("Applied AI Architect, Startups") and gate.APPLIED_AI.search("AppliedAI Engineer")
    assert not gate.APPLIED_AI.search("Software Engineer, Applied Science")

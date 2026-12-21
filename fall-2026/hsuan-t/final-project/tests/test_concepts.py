"""D25: Required concepts in step 6, met by any tool from data/concept_evidence.json. SEEDED
postings, written by hand. Aarav (fictional) has Kafka, Redis, Kubernetes, Jenkins, Fluent Bit,
Terraform, AWS, PostgreSQL and no ML or BI tool."""

import json
import re
from pathlib import Path

from conftest import GOOD_TEXT, extraction, posting

from agent.baseline import extract_by_rules
from agent.concepts import load
from agent.decide import decide, missing_concepts
from agent.extraction import problems

ROOT = Path(__file__).resolve().parents[1]


def _with(*quotes):
    return GOOD_TEXT + "".join(f"<p>{q}</p>" for q in quotes)


def _c(name, quote):
    return {"concept": name, "quote": quote}


def test_distributed_systems_is_met_by_kafka(resume_skills, aliases):
    assert missing_concepts([_c("distributed systems", "x")], resume_skills, aliases) == ()


def test_machine_learning_is_missing_for_aarav(resume_skills, aliases):
    assert missing_concepts([_c("machine learning", "x")], resume_skills, aliases) == ("concept: machine learning",)


def test_grafana_counts_for_monitoring_but_not_for_business_analytics(aliases):
    have = ["Grafana"]
    assert missing_concepts([_c("monitoring / observability dashboards", "x")], have, aliases) == ()
    assert missing_concepts([_c("business analytics / BI dashboards", "x")], have, aliases) == \
        ("concept: business analytics / BI dashboards",)


def test_an_unknown_concept_name_is_an_extraction_error():
    e = extraction(required_concepts=[_c("vibes", "x")])
    assert any("not in data/concept_evidence.json" in p for p in problems(e))


def test_a_concept_quote_not_in_the_posting_goes_to_isaac(profile, resume_skills, aliases):
    e = extraction(required_concepts=[_c("machine learning", "Deep understanding of machine learning")])
    v = decide(posting(content=GOOD_TEXT), e, profile, resume_skills, aliases)
    assert v.label == "needs_isaac" and v.step is None


def test_concepts_and_tools_together_reach_the_three_missing_line(profile, resume_skills, aliases):
    """Two missing tools alone pass (D9: 0-2); one missing concept on top makes 3 -> skip."""
    q_tools, q_ml = "Experience with Scala and Spark", "Deep understanding of machine learning"
    tools = [{"skill": "Scala", "alternatives": [], "quote": q_tools},
             {"skill": "Spark", "alternatives": [], "quote": q_tools}]
    text = _with(q_tools, q_ml)
    two = decide(posting(content=text), extraction(required_skills=tools), profile, resume_skills, aliases)
    assert two.label == "apply"
    three = decide(posting(content=text), extraction(required_skills=tools, required_concepts=[_c("machine learning", q_ml)]),
                   profile, resume_skills, aliases)
    assert three.label == "skip" and three.step == 6 and "concept: machine learning" in three.missing


def test_baseline_finds_a_say_phrase_in_a_required_line():
    p = posting(content="<h3>Requirements</h3><ul><li>Experience building distributed systems</li>"
                        "<li>Python</li></ul><h3>Nice to have</h3><ul><li>Machine learning</li></ul>")
    names = [c["concept"] for c in extract_by_rules(p)["required_concepts"]]
    assert names == ["distributed systems"]      # the preferred ML line is not required


def test_the_prompt_lists_exactly_the_table_names():
    """The prompt's closed list and the table must not drift apart, or Claude would answer with a
    name the code rejects (or never use a new one)."""
    prompt = (ROOT / "prompts" / "extract_system.md").read_text()
    block = prompt.split("required_concepts\n", 1)[1].split("- Report a concept", 1)[0]
    listed = set(re.findall(r"^  - (.+)$", block, re.M))
    assert listed == set(load())


def test_every_concept_has_say_phrases_and_tools():
    raw = json.loads((ROOT / "data" / "concept_evidence.json").read_text())
    assert all(v["say"] and v["tools"] for k, v in raw.items() if not k.startswith("_"))


def test_a_concept_whose_tool_is_already_required_is_not_counted_twice(profile, resume_skills, aliases):
    """D26 (Isaac): 'machine learning frameworks such as PyTorch' is one requirement, one missing."""
    q = "Experience with machine learning frameworks such as PyTorch"
    e = extraction(required_skills=[{"skill": "PyTorch", "alternatives": [], "quote": q}],
                   required_concepts=[_c("machine learning", q)])
    v = decide(posting(content=_with(q)), e, profile, resume_skills, aliases)
    assert v.label == "apply" and v.missing == ("PyTorch",)

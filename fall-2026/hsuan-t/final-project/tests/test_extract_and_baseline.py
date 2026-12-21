"""Tests for F4 (agent/extract.py), the location step (agent/location.py) and the rule-only
baseline (agent/baseline.py). All postings are SEEDED (hand-written); Claude is a fake `ask`, so
no test starts a real call.

Why these cases: the extractor must refuse anything that is not the GATE §2.1 shape (a broken
answer must never become a verdict); the location step must keep US jobs written without "US"
(the JS1-JS5 check cut them); the baseline must be fooled exactly where a reader without meaning
is fooled, or the D11 comparison would be unfair to it.
"""

import json

import pytest
from conftest import GOOD_EXTRACTION, GOOD_TEXT, extraction, posting

from agent.baseline import extract_by_rules
from agent.claude.reply import Reply
from agent.decide import decide
from agent.extract import extract, parse_reply, posting_text, user_message
from agent.extraction import ExtractionError
from agent.location import is_us_or_unknown
from agent.quote_check import bad_quotes


def fake_ask(text, stop="end_turn"):
    calls = []

    def ask(system, user):
        calls.append((system, user))
        return Reply(text, stop, {"via": "fake"})
    ask.calls = calls
    return ask


# ---- F4 extract ------------------------------------------------------------------------------

def test_a_good_reply_is_returned_and_the_prompt_is_sent():
    ask = fake_ask(json.dumps(GOOD_EXTRACTION))
    assert extract(posting(), ask) == GOOD_EXTRACTION
    system, user = ask.calls[0]
    assert "one JSON object" in system and "Posting text:" in user


def test_one_code_fence_around_the_json_is_removed():
    assert parse_reply("```json\n" + json.dumps(GOOD_EXTRACTION) + "\n```") == GOOD_EXTRACTION


@pytest.mark.parametrize("text", [
    "Sure! Here is the JSON: {}",                                         # prose
    json.dumps({**GOOD_EXTRACTION, "verdict": "apply"}),                  # an extra field: the model judging
    json.dumps({k: v for k, v in GOOD_EXTRACTION.items() if k != "salary_max"}),   # a field missing
    json.dumps({**GOOD_EXTRACTION, "years_required": {"years": "two", "quote": "x"}}),   # wrong type
    json.dumps({**GOOD_EXTRACTION, "no_sponsorship": {"value": "yes", "quote": "x"}}),
    "DONE",                                                               # a "done" answer is not an exit (GATE §3)
])
def test_anything_not_the_shape_is_an_extraction_error(text):
    with pytest.raises(ExtractionError):
        extract(posting(), fake_ask(text))


def test_a_reply_cut_off_by_max_tokens_is_refused_even_if_it_parses():
    with pytest.raises(ExtractionError, match="stopped early"):
        extract(posting(), fake_ask(json.dumps(GOOD_EXTRACTION), stop="max_tokens"))


def test_claude_reads_the_same_words_the_quote_check_checks():
    """Inline tags vanish without a space, so a natural quote of '<b>Python</b>, Go' passes."""
    content = "<h3>Requirements</h3><ul><li><b>Python</b>, Go and SQL</li></ul>"
    assert "Python, Go and SQL" in posting_text(content)
    e = extraction(role_kind={"value": "engineering", "quote": "Python, Go and SQL"},
                   required_skills=[], preferred_skills=[], years_required=None, salary_max=None)
    assert bad_quotes(e, content) == []


def test_the_user_message_has_title_and_location_but_quotes_come_from_the_text():
    m = user_message(posting(location=""))
    assert m.startswith("Title: Software Engineer, Payments\nLocation: (none written)")


# ---- location (step 2) -----------------------------------------------------------------------

@pytest.mark.parametrize("loc", ["New York, New York", "NYC, Sea, SF, Tor", "Austin, TX", "Remote (US & Canada)",
                                 "San Francisco, United States", "", "N/A", "Remote"])
def test_us_places_written_without_us_still_pass(loc):
    assert is_us_or_unknown(loc)


@pytest.mark.parametrize("loc", ["London, UK, United Kingdom", "Bengaluru, India", "Remote - Latin America",
                                 "Toronto, Canada", "Dublin, IE"])
def test_places_outside_the_us_fail(loc):
    assert not is_us_or_unknown(loc)


# ---- baseline (rule-only reader) -------------------------------------------------------------

def test_baseline_splits_required_and_preferred_by_heading_and_passes_the_quote_check(profile, resume_skills, aliases):
    p = posting()
    e = extract_by_rules(p)
    assert [s["skill"] for s in e["required_skills"]] == ["Python", "SQL", "PostgreSQL"]
    assert [s["skill"] for s in e["preferred_skills"]] == ["Go"]
    assert e["years_required"]["years"] == 2 and e["salary_max"]["amount"] == 160000
    assert bad_quotes(e, p.content) == []
    assert decide(p, e, profile, resume_skills, aliases).label == "apply"


def test_baseline_reads_no_sponsorship_from_a_phrase_and_one_of_as_alternatives():
    content = ("<h3>Minimum qualifications</h3><ul><li>Proficiency in Java or Go</li></ul>"
               "<p>Candidates must be authorized to work in the US without sponsorship.</p>")
    e = extract_by_rules(posting(content=content))
    assert e["required_skills"] == [{"skill": "Java", "alternatives": ["Go"], "quote": "Proficiency in Java or Go"}]
    assert e["no_sponsorship"]["value"] is True


def test_baseline_is_fooled_by_a_sales_job_with_engineer_in_the_title(profile, resume_skills, aliases):
    """The weakness D11 measures: no meaning, so a job that names a target role but is selling is
    kept. (Since D22 the strict title rule cuts 'Solutions Engineer' itself, so the fooling title
    now names a target role.)"""
    content = "<p>You will partner with Account Executives to close new business.</p>"
    p = posting(title="Platform Engineer, Customer Solutions", content=content)
    assert decide(p, extract_by_rules(p), profile, resume_skills, aliases).label == "apply"


def test_the_english_word_go_is_not_read_as_the_go_language():
    e = extract_by_rules(posting(content="<h3>Requirements</h3><ul><li>Ready to go the extra mile with Python</li></ul>"))
    assert [s["skill"] for s in e["required_skills"]] == ["Python"]


def test_the_board_pay_summary_in_k_is_read():
    e = extract_by_rules(posting(content="<p>Pay (from the board's compensation field): $207K – $285K • Offers Equity</p>"))
    assert e["salary_max"]["amount"] == 285000


def test_baseline_reads_a_new_grad_ceiling():
    """D21: the rule-only baseline must see the same ceiling the Claude line extracts, or the
    D11 comparison would be unfair to the baseline."""
    from tests.conftest import posting
    p = posting(content="<h3>Requirements</h3><ul><li>No more than 18 months of professional experience</li>"
                        "<li>Python</li></ul>")
    e = extract_by_rules(p)
    assert e["years_cap"]["years"] == 1.5

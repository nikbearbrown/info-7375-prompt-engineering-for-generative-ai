"""Contract tests for GATE §6: every quote Claude gives must be in the posting text, word for word.

Why: the rules (§4) trust the extraction. A made-up or bent quote would let the model decide in
disguise. So the check is independent of Claude (plain string comparison), and a posting with a
bad quote is never kept or cut silently: it goes to Isaac. SEEDED texts. Written before the check existed; xfail until F5 (2026-12-20).
"""

import pytest
from conftest import GOOD_TEXT, extraction, posting



def _bad(e, text):
    from agent.quote_check import bad_quotes
    return bad_quotes(e, text)


def test_quotes_copied_from_the_text_pass_despite_html_and_spacing():
    assert _bad(extraction(), GOOD_TEXT.replace("Experience with SQL", "Experience\n   with SQL")) == []


def test_curly_quotes_and_entities_are_forgiven():
    text = "<p>You&rsquo;ll write Python &amp; SQL.</p>"
    e = extraction(role_kind={"value": "engineering", "quote": "You'll write Python & SQL."},
                   required_skills=[], preferred_skills=[], years_required=None, salary_max=None)
    assert _bad(e, text) == []


def test_one_changed_word_fails():
    e = extraction(years_required={"years": 2, "quote": "2+ years of experience with Java"})   # text says Python
    assert _bad(e, GOOD_TEXT) == ["2+ years of experience with Java"]


def test_a_required_skill_with_an_empty_quote_fails():
    e = extraction(required_skills=[{"skill": "Kafka", "alternatives": [], "quote": ""}])
    assert _bad(e, GOOD_TEXT) != []


def test_null_fields_have_nothing_to_check():
    assert _bad(extraction(no_sponsorship=None, salary_max=None, years_required=None), GOOD_TEXT) == []


def test_a_bad_quote_sends_the_posting_to_isaac_never_apply_or_skip(profile, resume_skills, aliases):
    from agent.decide import decide
    invented = "We are unable to sponsor visas."            # not in GOOD_TEXT
    e = extraction(no_sponsorship={"value": True, "quote": invented})
    v = decide(posting(), e, profile, resume_skills, aliases)
    assert v.label == "needs_isaac" and invented in v.reason

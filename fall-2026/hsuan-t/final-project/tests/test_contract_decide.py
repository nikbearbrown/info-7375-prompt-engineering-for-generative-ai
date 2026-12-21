"""Contract tests for GATE §4: the code decides apply / skip with Isaac's D9 rule (and D19).

Why these cases: each one is built to fool a filter the way real postings do (JS5 lost points
for an evaluation set that never tried): an engineer-sounding title that is a sales job,
no-sponsorship said in other words, a Preferred skill that looks required, "one of" skill lists,
and a JD that writes no years. All postings and extractions are SEEDED (hand-written).
Written before agent/decide.py existed (R36); xfail until F6 made them pass (2026-12-20).
"""

import pytest
from conftest import GOOD_TEXT, extraction, posting



def _decide(p, e, profile, resume_skills, aliases):
    from agent.decide import decide
    return decide(p, e, profile, resume_skills, aliases)


def _with(*quotes):
    """Posting text that holds the given quotes, so the quote check (§6) passes and the rule decides."""
    return GOOD_TEXT + "".join(f"<p>{q}</p>" for q in quotes)


def test_a_posting_that_passes_every_step_is_apply(profile, resume_skills, aliases):
    v = _decide(posting(), extraction(), profile, resume_skills, aliases)
    assert (v.label, v.step) == ("apply", None)


# ---- step 1: title ---------------------------------------------------------------------------

def test_solutions_engineer_that_is_a_sales_job_is_skipped_at_step_1(profile, resume_skills, aliases):
    """Fools a title-word filter: 'Engineer' is in the title, but the job is selling."""
    q = "You will partner with Account Executives to close new business."
    e = extraction(role_kind={"value": "not_engineering", "quote": q})
    v = _decide(posting(title="Solutions Engineer", content=_with(q)), e, profile, resume_skills, aliases)
    assert (v.label, v.step) == ("skip", 1)


def test_a_title_word_the_profile_bans_is_skipped_even_with_no_years_written(profile, resume_skills, aliases):
    """D19: 'Senior' is in exclude_title_words, so it is a title cut, not a years guess."""
    v = _decide(posting(title="Senior Software Engineer"), extraction(years_required=None), profile, resume_skills, aliases)
    assert (v.label, v.step) == ("skip", 1)


def test_prefilter_spends_no_claude_call_on_a_banned_or_non_engineering_title(profile):
    from agent.decide import prefilter
    assert prefilter(posting(title="Staff Backend Engineer"), profile).step == 1
    assert prefilter(posting(title="Account Executive"), profile).step == 1
    assert prefilter(posting(title="Backend Engineer"), profile) is None


@pytest.mark.parametrize("title, cut", [
    ("Applied AI Engineer", True),            # AI is not in Aarav's target_roles (D22)
    ("Research Engineer, Post-Training", True),
    ("Network Engineer", True),
    ("Software Engineer, ChatGPT", False),    # names a target role, so Claude reads it
    ("Engineer, Site Reliability", False),    # word order is free, as JS3 rule 1b
    ("Platform Engineer", False),
])
def test_title_must_name_a_target_role(title, cut, profile):
    """D22 (Isaac): strict. Not written in target_roles -> cut at step 1."""
    from agent.decide import prefilter
    v = prefilter(posting(title=title), profile)
    assert (v is not None and v.step == 1) == cut


# ---- step 2: location ------------------------------------------------------------------------

@pytest.mark.parametrize("location", ["Remote - US", "", "Remote", "London, United Kingdom; San Francisco, CA, United States"])
def test_us_remote_empty_bare_remote_or_one_us_place_passes(location, profile, resume_skills, aliases):
    v = _decide(posting(location=location), extraction(), profile, resume_skills, aliases)
    assert v.label == "apply"


@pytest.mark.parametrize("location", ["London, United Kingdom", "Remote - Canada", "Bengaluru, India"])
def test_no_us_place_is_skipped_at_step_2(location, profile, resume_skills, aliases):
    v = _decide(posting(location=location), extraction(), profile, resume_skills, aliases)
    assert (v.label, v.step) == ("skip", 2)


# ---- step 3: sponsorship ---------------------------------------------------------------------

@pytest.mark.parametrize("q", [
    "Candidates must be able to work in the US without employer support now or in the future.",
    "This position requires an active TS/SCI security clearance.",   # [C1], kept in D19
])
def test_no_sponsorship_in_other_words_is_skipped_at_step_3(q, profile, resume_skills, aliases):
    e = extraction(no_sponsorship={"value": True, "quote": q})
    v = _decide(posting(content=_with(q)), e, profile, resume_skills, aliases)
    assert (v.label, v.step) == ("skip", 3)


# ---- step 4: salary --------------------------------------------------------------------------

def test_a_salary_below_the_minimum_is_skipped_at_step_4(profile, resume_skills, aliases):
    q = "Pay: $60,000 - $70,000 per year."
    e = extraction(salary_max={"amount": 70000, "quote": q})
    v = _decide(posting(content=_with(q)), e, profile, resume_skills, aliases)
    assert (v.label, v.step) == ("skip", 4)


def test_no_salary_passes(profile, resume_skills, aliases):
    assert _decide(posting(), extraction(salary_max=None), profile, resume_skills, aliases).label == "apply"


# ---- step 5: years ---------------------------------------------------------------------------

def test_no_years_written_passes(profile, resume_skills, aliases):
    """D19: no years -> pass, the title is never turned into years."""
    assert _decide(posting(title="Software Engineer, Founding Team"), extraction(years_required=None), profile, resume_skills, aliases).label == "apply"


@pytest.mark.parametrize("years, label", [(4, "apply"), (5, "skip")])
def test_four_years_passes_and_five_is_skipped(years, label, profile, resume_skills, aliases):
    q = f"{years}+ years of software engineering experience"
    e = extraction(years_required={"years": years, "quote": q})
    v = _decide(posting(content=_with(q)), e, profile, resume_skills, aliases)
    assert v.label == label and (v.step == 5 if label == "skip" else v.step is None)


@pytest.mark.parametrize("cap, label", [(1.5, "skip"), (1, "skip"), (2, "apply"), (None, "apply")])
def test_a_ceiling_below_two_years_is_skipped(cap, label, profile, resume_skills, aliases):
    """D21 (JS3 FILTER v2 A): a new-grad role capped below Aarav's 2 years is for less experienced people."""
    q = "no more than 18 months of professional experience"
    e = extraction(years_required=None, years_cap=None if cap is None else {"years": cap, "quote": q})
    v = _decide(posting(content=_with(q)), e, profile, resume_skills, aliases)
    assert v.label == label and (v.step == 5 if label == "skip" else v.step is None)


# ---- step 6: skills --------------------------------------------------------------------------

def _req(*names):
    return [{"skill": n, "alternatives": [], "quote": f"Experience with {n}"} for n in names]


def test_three_missing_required_skills_is_skipped_and_named(profile, resume_skills, aliases):
    req = _req("Python", "Scala", "Haskell", "Elixir")
    e = extraction(required_skills=req)
    v = _decide(posting(content=_with(*[r["quote"] for r in req])), e, profile, resume_skills, aliases)
    assert (v.label, v.step) == ("skip", 6)
    assert sorted(v.missing) == ["Elixir", "Haskell", "Scala"]


def test_two_missing_required_skills_still_passes(profile, resume_skills, aliases):
    req = _req("Python", "Scala", "Haskell")
    e = extraction(required_skills=req)
    assert _decide(posting(content=_with(*[r["quote"] for r in req])), e, profile, resume_skills, aliases).label == "apply"


def test_preferred_skills_are_never_counted(profile, resume_skills, aliases):
    """Fools a keyword counter: many unknown skills, but all of them Preferred."""
    pref = [{"skill": n, "quote": f"Experience with {n}"} for n in ("Scala", "Haskell", "Elixir", "OCaml")]
    e = extraction(preferred_skills=pref)
    assert _decide(posting(content=_with(*[p["quote"] for p in pref])), e, profile, resume_skills, aliases).label == "apply"


def test_one_of_java_go_or_python_is_met_by_any_one(profile, resume_skills, aliases):
    q = "Proficiency in one of Java, Go or Python"
    req = [{"skill": "Go", "alternatives": ["Java", "Python"], "quote": q}] + _req("Scala", "Haskell")
    e = extraction(required_skills=req)
    content = _with(q, "Experience with Scala", "Experience with Haskell")
    v = _decide(posting(content=content), e, profile, resume_skills, aliases)
    assert v.label == "apply"            # only Scala and Haskell missing: 2 < 3


def test_an_alias_counts_as_the_skill(profile, resume_skills, aliases):
    """'Postgres' on the JD, 'PostgreSQL' on the résumé (data/skill_aliases.json)."""
    req = _req("Postgres", "Scala", "Haskell")
    e = extraction(required_skills=req)
    assert _decide(posting(content=_with(*[r["quote"] for r in req])), e, profile, resume_skills, aliases).label == "apply"


# ---- order -----------------------------------------------------------------------------------

def test_the_first_failing_step_is_the_one_reported(profile, resume_skills, aliases):
    q = "We are unable to sponsor visas for this role."
    e = extraction(no_sponsorship={"value": True, "quote": q}, required_skills=_req("Scala", "Haskell", "Elixir"))
    content = _with(q, "Experience with Scala", "Experience with Haskell", "Experience with Elixir")
    v = _decide(posting(location="London, United Kingdom", content=content), e, profile, resume_skills, aliases)
    assert v.step == 2 and v.reason

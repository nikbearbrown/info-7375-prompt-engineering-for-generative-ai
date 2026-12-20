"""The fingerprint, including the gap it has on purpose at v1.0.

Two columns everywhere: each property is exercised against something it should accept
and something it should reject, because a check that has only ever passed has not been
shown to work.
"""

from __future__ import annotations

import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from approval import fingerprint as fp


def item(**over):
    base = {
        "identity": "lever:aaa",
        "board": "lever:spotify",
        "posting_id": "aaa",
        "title": "Backend Engineer",
        "location": "Stockholm",
        "job_family": "Platform",
        "url": "https://example.invalid/aaa",
        "score_total": 6,
        "filter_version": "F-v2",
        "scoring_scheme": "S-v5",
        "corpus_observed_at": "2026-11-11",
    }
    base.update(over)
    return base


# --- canonical form ------------------------------------------------------------

def test_dict_order_does_not_change_the_digest():
    a = item()
    b = {k: a[k] for k in reversed(list(a))}
    assert fp.fingerprint([a]) == fp.fingerprint([b])


def test_item_order_does_not_change_the_digest():
    one, two = item(identity="lever:aaa"), item(identity="lever:bbb")
    assert fp.fingerprint([one, two]) == fp.fingerprint([two, one])


def test_canonical_is_ascii_and_compact():
    text = fp.canonical([item(title="Café Engineer")])
    assert "\\u" in text, "non-ASCII must be escaped"
    assert ", " not in text and ": " not in text, "separators must be compact"
    assert not text.endswith("\n")


# --- what the digest covers ----------------------------------------------------

@pytest.mark.parametrize("field,changed", [
    ("title", "Frontend Engineer"),
    ("score_total", 9),
    ("url", "https://example.invalid/zzz"),
    ("job_family", "Engineering"),
    ("corpus_observed_at", "2026-12-13"),
])
def test_a_covered_field_changes_the_digest(field, changed):
    assert fp.fingerprint([item()]) != fp.fingerprint([item(**{field: changed})])


# `test_location_does_not_change_the_digest_at_v1_0` stood here.
#
# It pinned v1.0's deliberate gap and opened with
# `assert fp.FINGERPRINT_VERSION == "v1.0"`, whose message read: "this test pins
# v1.0's known gap and must be replaced by the v1.1 test, not edited to agree with the
# new behaviour". Amendment A1 raised the version and the test failed exactly as it
# was built to, so it was replaced rather than edited. Its successor is
# `test_location_is_still_outside_the_field_list_at_v1_1` at the end of this file,
# which pins the same gap at the new version.
#
# The replacement is recorded here instead of being a silent deletion, because a test
# written to refuse a quiet update should not be quietly updated.


# --- coverage: a new field cannot silently escape -------------------------------

def test_coverage_gaps_finds_an_unaccounted_field():
    assert fp.coverage_gaps([item(salary_band="L5")]) == ["salary_band"]


def test_coverage_gaps_is_empty_for_a_well_formed_item():
    assert fp.coverage_gaps([item()]) == []


def test_canonical_refuses_an_unaccounted_field():
    with pytest.raises(fp.ProposalShapeError) as exc:
        fp.canonical([item(salary_band="L5")])
    assert "salary_band" in str(exc.value)


def test_every_not_fingerprinted_field_has_a_written_reason():
    for field, reason in fp.NOT_FINGERPRINTED.items():
        assert len(reason) > 40, f"{field} has no real reason written down"


def test_the_real_proposal_has_no_coverage_gaps():
    path = ROOT / "proposal" / "proposal.json"
    if not path.exists():
        pytest.skip("proposal/proposal.json has not been built yet")
    items = json.loads(path.read_text())["items"]
    assert fp.coverage_gaps(items) == []


# --- the byte digest ------------------------------------------------------------

def test_byte_digest_notices_a_change_the_field_list_misses(tmp_path):
    before = {"items": [item()]}
    path = tmp_path / "proposal.json"
    path.write_text(json.dumps(before, indent=2) + "\n")
    first_bytes = fp.bytes_digest(path)
    first_fields = fp.fingerprint(before["items"])

    after = {"items": [item(location="New York, NY")]}
    path.write_text(json.dumps(after, indent=2) + "\n")

    assert fp.bytes_digest(path) != first_bytes, "byte digest must notice"
    assert fp.fingerprint(after["items"]) == first_fields, "field list must not"


def test_byte_digest_is_stable_when_nothing_changes(tmp_path):
    path = tmp_path / "proposal.json"
    path.write_text(json.dumps({"items": [item()]}, indent=2) + "\n")
    assert fp.bytes_digest(path) == fp.bytes_digest(path)


def test_short_is_eight_characters_and_the_full_digest_is_sixty_four():
    digest = fp.fingerprint([item()])
    assert len(digest) == 64
    assert len(fp.short(digest)) == 8


# --- amendment A1: the proposal's top-level fields ------------------------------

def _proposal(**over):
    base = {
        "proposed_by": "the agent built in JS1-JS4",
        "proposes": "that a person read these postings. Nothing else.",
        "scope_boards": ["ashby:ramp", "lever:spotify"],
        "corpus_observed_at": "2026-11-11T00:18Z",
        "source": "js4-plan-evidence-memory/evidence/decisions.json",
        "fingerprint_version": fp.FINGERPRINT_VERSION,
        "narrowed": False,
        "items": [item()],
    }
    base.update(over)
    return base


def test_coverage_gaps_finds_a_top_level_field_in_no_list():
    """The gap amendment A1 exists for.

    A read-only review on 2026-12-13 recomputed the digest and found that
    `"narrowed": false`, added by a later commit, had escaped coverage entirely with
    no test failure. This is that test.
    """
    proposal = _proposal(retention_days=30)
    assert fp.coverage_gaps(proposal["items"], proposal) == ["top-level:retention_days"]


def test_coverage_gaps_is_empty_for_a_well_formed_proposal():
    proposal = _proposal()
    assert fp.coverage_gaps(proposal["items"], proposal) == []


def test_canonical_refuses_an_unaccounted_top_level_field():
    proposal = _proposal(retention_days=30)
    with pytest.raises(fp.ProposalShapeError) as exc:
        fp.canonical(proposal["items"], proposal)
    assert "top-level:retention_days" in str(exc.value)


def test_narrowing_changes_the_field_list_digest():
    """Before A1 this was the whole problem: narrowing changed only the byte digest,
    so P4 could not tell a narrowed proposal from an un-narrowed one."""
    plain = _proposal(narrowed=False)
    narrowed = _proposal(narrowed=True)
    assert fp.fingerprint(plain["items"], plain) \
        != fp.fingerprint(narrowed["items"], narrowed)


def test_a_top_level_field_outside_the_meaning_does_not_change_the_digest():
    """The other column: the fields A1 declared as outside the fingerprint's meaning
    really are outside it, so an edit to the prose does not invalidate an approval."""
    a = _proposal()
    b = _proposal(proposed_by="someone else entirely")
    assert fp.fingerprint(a["items"], a) == fp.fingerprint(b["items"], b)


def test_calling_without_the_proposal_gives_a_different_digest():
    """A1's prediction named this as the most likely way for the amendment to be
    wrong: a caller that still passes items alone would silently keep v1.0 behaviour.
    The header of nulls makes the two cases distinguishable instead of equal."""
    proposal = _proposal()
    assert fp.fingerprint(proposal["items"]) \
        != fp.fingerprint(proposal["items"], proposal)


def test_location_is_still_outside_the_field_list_at_v1_1():
    """A1 deliberately did not close the location gap. Closing it in the same commit
    would destroy the one ordering claim in this folder that is checkable."""
    assert fp.FINGERPRINT_VERSION == "v1.1"
    assert "location" not in fp.FIELD_LIST
    assert "location" in fp.NOT_FINGERPRINTED
    a, b = _proposal(), _proposal(items=[item(location="New York, NY")])
    assert fp.fingerprint(a["items"], a) == fp.fingerprint(b["items"], b)


def test_every_top_level_field_outside_the_meaning_has_a_written_reason():
    for field, reason in fp.TOP_LEVEL_NOT_IN_MEANING.items():
        assert len(reason) > 30, f"{field} has no real reason written down"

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


def test_location_does_not_change_the_digest_at_v1_0():
    """The gap, pinned.

    This test asserts the defect rather than the fix, on purpose. APPROVAL.md §3.2
    declared the omission before any code existed and failure/PREDICTION.md predicted
    its consequence. If someone adds `location` to FIELD_LIST without raising
    FINGERPRINT_VERSION and recording the amendment, this test fails and says why.
    """
    assert fp.FINGERPRINT_VERSION == "v1.0", (
        "the fingerprint version changed; this test pins v1.0's known gap and must be "
        "replaced by the v1.1 test, not edited to agree with the new behaviour"
    )
    assert "location" not in fp.FIELD_LIST
    assert "location" in fp.NOT_FINGERPRINTED
    assert fp.fingerprint([item()]) == fp.fingerprint([item(location="New York, NY")])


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

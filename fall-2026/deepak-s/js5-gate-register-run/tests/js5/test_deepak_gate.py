"""Deepak's test, in his words (private log item 56, 2026-12-13):

    "I want to test what happens when I approve a proposal containing a specific job posting, then
    change that posting's title or other recorded data before the agent acts; the gate must detect
    the changed fingerprint, refuse the old approval, and require me to review and approve the
    updated proposal again."

The property is Deepak's. The code was written by Claude Code (claude-opus-5-5) from his words,
against GATE_API.md, before jobwatch/gate.py existed. It was committed failing (red).
"""
import pytest

from jobwatch import gate

APPROVER = "Deepak Kumaran T S"
CREATED, EXPIRES = "2026-12-13T20:00:00Z", "2026-12-15T20:00:00Z"
SCOPE = {"boards": ["greenhouse:stripe", "lever:palantir"], "collection_date": "2026-12-13"}


def _item(**over):
    base = dict(key="greenhouse:stripe:1001", title="Machine Learning Engineer", location="Seattle",
                url="https://stripe.com/jobs/search?gh_jid=1001", score=13, run_id="20261213T000000Z",
                raw_sha256="ab" * 32)
    base.update(over)
    return gate.make_item(**base)


def _other():
    return gate.make_item(key="lever:palantir:abc", title="Forward Deployed AI Engineer", location="New York, NY",
                          url="https://jobs.lever.co/palantir/abc", score=10, run_id="20261213T000000Z",
                          raw_sha256="cd" * 32)


def _lookups(items):
    return {it["key"]: {"status": 200, "at": "2026-12-13T20:30:00Z", "title": it["title"], "location": it["location"]}
            for it in items}


@pytest.mark.parametrize("field,new_value", [
    ("title", "Senior Machine Learning Engineer"),
    ("location", "Chicago"),
    ("url", "https://stripe.com/jobs/search?gh_jid=9999"),
    ("raw_sha256", "ef" * 32),
])
def test_changed_posting_refuses_old_approval_and_needs_a_new_one(field, new_value):
    old_items = [_item(), _other()]
    old = gate.build_proposal(old_items, scope=SCOPE, created_at=CREATED, expires_at=EXPIRES)
    rec = gate.approval_record(old, approver=APPROVER, at="2026-12-13T21:00:00Z", verdict="APPROVE", reason="read both")

    # the approval works for the proposal it was given for
    ok = gate.decide(old, approvals=[rec], lookups=_lookups(old_items), now="2026-12-13T22:00:00Z", approvers=[APPROVER])
    assert ok.verdict == "APPROVE"

    # one posting's recorded data changes before the agent acts
    new_items = [_item(**{field: new_value}), _other()]
    new = gate.build_proposal(new_items, scope=SCOPE, created_at=CREATED, expires_at=EXPIRES)
    assert gate.fingerprint(new) != gate.fingerprint(old)

    # the old approval is refused for the changed proposal
    v = gate.decide(new, approvals=[rec], lookups=_lookups(new_items), now="2026-12-13T22:00:00Z", approvers=[APPROVER])
    assert v.verdict == "REFUSE"
    assert any("fingerprint mismatch" in r for r in v.reasons)
    assert v.approved_keys == []

    # only a new review and approval of the updated proposal lets it through
    rec2 = gate.approval_record(new, approver=APPROVER, at="2026-12-13T22:10:00Z", verdict="APPROVE", reason="re-read")
    v2 = gate.decide(new, approvals=[rec, rec2], lookups=_lookups(new_items), now="2026-12-13T22:20:00Z",
                     approvers=[APPROVER])
    assert v2.verdict == "APPROVE"
    assert sorted(v2.approved_keys) == sorted(it["key"] for it in new_items)

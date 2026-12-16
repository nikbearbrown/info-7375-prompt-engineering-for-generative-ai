"""NARROW decision (the author, 2026-12-08): R1 fail closed, R9 negation, R10 missing Greenhouse text.

Written before the fixes. Fabricated production records exist only in temporary folders.
"""
import io
import json

import pytest

from js5 import approval as a
from js5 import approve, evidence, gate
from js5 import supervised_run as sr
from tests.conftest import (FRESH_NOW, SEEDED_APPROVE, SEEDED_BUILD, SEEDED_RUN, seeded_proposal, seeded_root,
                            syn, syn_snapshot)


@pytest.fixture
def prod(tmp_path):
    """A production proposal at the SEEDED clock, and a fabricated record with every string 'right'."""
    root = seeded_root(tmp_path)
    p = gate.run(evidence.load_snapshot(root), SEEDED_BUILD, spec_path=root / "APPROVAL.md").proposal
    assert p["approvers"] == [a.REAL_APPROVER]
    forged = a.make_test_record(p, approved_at=SEEDED_APPROVE)
    forged.pop("_comment")
    forged.update(reviewer=a.REAL_APPROVER, recorded_by=a.TTY_RECORDER, fixture=False)
    return root, p, forged


# ---------------------------------------------------------------- R1

def test_fabricated_production_record_fails_only_rule_16(prod):
    root, p, forged = prod
    v = a.validate(p, forged, now=SEEDED_RUN, root=root, spec_path=root / "APPROVAL.md", test_mode=False)
    assert v["effective"] == "refused_by_gate" and v["authorized"] is False
    assert v["failed"] == [16]                      # every other rule passes: only authenticity stops it
    assert "cannot be established" in v["rules"]["16"]["detail"]


def test_fabricated_record_cannot_write_the_shortlist(prod, tmp_path):
    root, p, forged = prod
    (tmp_path / "p.json").write_text(json.dumps(p))
    appr, out = tmp_path / "appr", tmp_path / "out"
    appr.mkdir()
    (appr / f"{p['fingerprint']}.json").write_text(json.dumps(forged))
    res = sr.run(tmp_path / "p.json", root=root, approvals_dir=appr, output_dir=out, now=SEEDED_RUN,
                 test_mode=False, spec_path=root / "APPROVAL.md")
    assert res["effective"] == "refused_by_gate" and 16 in res["audit_line"]["failed_rules"]
    assert not (out / "approved_shortlist.json").exists()
    assert [json.loads(x)["event"] for x in (out / "audit.jsonl").read_text().splitlines()] == ["not_executed"]


def test_even_a_cli_recorded_production_record_does_not_authorize(prod, tmp_path):
    """The TTY CLI path cannot prove a human either, so it is refused too (fail closed)."""
    root, p, _ = prod
    (tmp_path / "p.json").write_text(json.dumps(p))
    script = iter([a.REAL_APPROVER, p["fingerprint"][:12], "approve"] + [f for q in p["postings"] for f in q["flags"]])
    path = approve.run(tmp_path / "p.json", approvals_dir=tmp_path / "appr", read=lambda: next(script, None),
                       write=io.StringIO().write, isatty=lambda: True, clock=lambda: SEEDED_APPROVE,
                       test_mode=False, spec_path=root / "APPROVAL.md")
    v = a.validate(p, json.loads(path.read_text()), now=SEEDED_RUN, root=root, spec_path=root / "APPROVAL.md",
                   test_mode=False)
    assert v["failed"] == [16] and v["effective"] == "refused_by_gate"


def test_test_mode_demonstration_still_approves_and_is_labelled(tmp_path):
    root = seeded_root(tmp_path)
    p = seeded_proposal(root)
    v = a.validate(p, a.make_test_record(p, approved_at=SEEDED_APPROVE), now=SEEDED_RUN, root=root,
                   spec_path=root / "APPROVAL.md", test_mode=True)
    assert v["effective"] == "approve" and "not a human authorization" in v["rules"]["16"]["detail"]


def test_rule_16_text_does_not_claim_human_authentication():
    t = a.RULES[16].lower()
    assert "authentic" in t and "never" in t


def test_no_record_is_still_defer_in_production(prod):
    root, p, _ = prod
    v = a.validate(p, None, now=SEEDED_RUN, root=root, spec_path=root / "APPROVAL.md", test_mode=False)
    assert v["effective"] == "defer"


# ---------------------------------------------------------------- R9

@pytest.mark.parametrize("text,expected", [
    ("Active Secret clearance required.", "required"),
    ("Must hold TS/SCI.", "required"),
    ("Ability to obtain a clearance.", "required"),
    ("No security clearance required.", "none"),
    ("This role does not require a security clearance.", "none"),
    ("A security clearance is not required for this position.", "none"),
    ("Clearance not required.", "none"),
    ("Security clearance is a plus.", "ambiguous"),
    ("Security clearance preferred.", "ambiguous"),
    ("Some projects may require a security clearance.", "ambiguous"),
    ("Clearance is not required, but TS/SCI is a plus.", "ambiguous"),
    ("No clearance needed; however an active secret clearance is required for the on-site team.", "required"),
    ("Clear communication and cleared expectations.", "none"),
])
def test_clearance_classification(text, expected):
    assert gate.clearance_text(text) == expected


@pytest.mark.parametrize("text,expected", [
    ("We are unable to sponsor visas for this role.", "conflict"),
    ("Must be a U.S. citizen.", "conflict"),
    ("US citizenship is required.", "conflict"),
    ("Candidates must be authorized to work in the US without sponsorship.", "conflict"),
    ("Non-US citizens are welcome to apply.", "none"),
    ("US citizenship is not required.", "none"),
    ("This role does not require U.S. citizenship.", "none"),
    ("Sponsorship available; no sponsorship restrictions.", "none"),
    ("Sponsorship may not be available for this role.", "ambiguous"),
    ("Visa sponsorship is considered case by case.", "ambiguous"),
    ("Non-US citizens are welcome; however we cannot sponsor visas.", "conflict"),
    ("Bonus: sponsorship of conference talks", "none"),
])
def test_sponsorship_classification(text, expected):
    assert gate.sponsorship_text(text) == expected


def test_negated_requirement_is_not_a_skip_and_stays_unverified():
    r = gate.evaluate(syn(1, board="spotify", text="No security clearance required. Non-US citizens welcome."),
                      now=FRESH_NOW, started_at="2026-12-01T09:00:00Z", gone_titles=set())
    assert r["outcome"] == "propose"
    assert {"sponsorship_unverified", "clearance_unverified"} <= set(r["flags"])


def test_ambiguous_wording_flags_even_when_the_label_says_supported():
    r = gate.evaluate(syn(2, board="spotify", text="Security clearance preferred. Sponsorship may not be available.",
                          offers_sponsorship="supported", no_clearance="supported"),
                      now=FRESH_NOW, started_at="2026-12-01T09:00:00Z", gone_titles=set())
    assert r["outcome"] == "propose" and set(r["flags"]) == {"sponsorship_unverified", "clearance_unverified"}


# ---------------------------------------------------------------- R10

def test_greenhouse_without_text_is_never_treated_as_eligible():
    r = gate.evaluate(syn(3, board="stripe", text="", offers_sponsorship="supported", no_clearance="supported"),
                      now=FRESH_NOW, started_at="2026-12-01T09:00:00Z", gone_titles=set())
    assert r["outcome"] == "propose"
    assert set(r["flags"]) == {"sponsorship_unverified", "clearance_unverified"}
    assert "no posting text" in r["checks"]["E7"] and "no posting text" in r["checks"]["E8"]


def test_lever_text_with_supported_labels_has_no_text_flags():
    r = gate.evaluate(syn(4, board="spotify", text="A normal description.", offers_sponsorship="supported",
                          no_clearance="supported"),
                      now=FRESH_NOW, started_at="2026-12-01T09:00:00Z", gone_titles=set())
    assert r["outcome"] == "propose" and r["flags"] == [] and r["checks"]["E7"] == "pass"


def test_real_greenhouse_records_have_no_text_and_say_so():
    snap = evidence.load_snapshot()
    gh = [p for p in snap.postings if p["ats"] == "greenhouse"]
    assert len(gh) == 33 and all(p["text"] == "" and p["text_available"] is False for p in gh)


def test_proposal_records_unavailable_text_for_the_reviewer():
    p = gate.run(syn_snapshot([syn(5, board="stripe")]), FRESH_NOW).proposal
    assert p["postings"][0]["evidence"]["text_screen"].startswith("unavailable")

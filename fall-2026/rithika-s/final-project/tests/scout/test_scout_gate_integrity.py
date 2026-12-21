"""Gate integrity: the approver sees what is fingerprinted; automation cannot approve."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from arl.scout import Citation, ExitCode, Proposal, auto_decide, render_proposal
from arl.scout.cli import main, run_all
from arl.scout.gate import AUTO_APPROVER, FINGERPRINT_FIELDS, AutoApprovalError, proposal_payload


def make_proposal() -> Proposal:
    return Proposal(
        question="How many legs does a spider have?",
        final_query="spider leg",
        cited=[
            Citation(pid="fx-p06", snippet="Every spider has eight legs"),
            Citation(pid="fx-p08", snippet="Insects have six legs"),
        ],
        exit_code=ExitCode.EVIDENCE_SUFFICIENT,
        trace_sha256="b" * 64,
        created_at=datetime(2026, 12, 17, 9, 0, tzinfo=UTC),
    )


def test_rendered_gate_text_contains_every_fingerprinted_value() -> None:
    proposal = make_proposal()
    text = render_proposal(proposal)
    payload = proposal_payload(proposal)
    assert set(payload) == set(FINGERPRINT_FIELDS)
    for name in FINGERPRINT_FIELDS:
        if name == "cited":
            for c in payload["cited"]:
                assert c["pid"] in text and c["snippet"] in text
        else:
            assert str(payload[name]) in text, name


def test_auto_mode_refuses_to_approve() -> None:
    with pytest.raises(AutoApprovalError):
        auto_decide(make_proposal(), "approve")
    deferred = auto_decide(make_proposal(), "defer")
    assert deferred.decision == "defer"
    assert deferred.approver == AUTO_APPROVER == "auto (no human)"
    assert list(deferred.fields_shown) == list(FINGERPRINT_FIELDS)


def test_all_run_summary_lists_exactly_eight_rows(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = run_all(tmp_path / "runs_a", "auto-defer", print_fn=lambda _: None)
    assert len(rows) == 8
    assert all(r["gate"] == "defer" for r in rows)
    main(["--tier", "fixture", "--all", "--gate", "auto-defer", "--runs-root", str(tmp_path / "b")])
    summary = capsys.readouterr().out.split("=== summary ===")[1]
    assert len([ln for ln in summary.splitlines() if ln.startswith("fx-q")]) == 8

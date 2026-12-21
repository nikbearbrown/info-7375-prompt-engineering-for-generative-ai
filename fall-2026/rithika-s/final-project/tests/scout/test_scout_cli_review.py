"""The scout CLI's review queue, timeline and run report (hardening sprint, 2026-12-18).

Every run here is on the synthetic fixture tier, in a temporary runs folder, with no
model calls. A deferred proposal is decided later with `scout review <run_id>`; the
approval goes through the same gate and dispatcher checks as at the end of a run.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from scout_helpers import read_trace

from arl.scout.cli import main, review_run
from arl.scout.runview import pending_runs, timeline_lines


def deferred_run(runs_root: Path, qid: str = "fx-q1") -> Path:
    """Run one fixture question through the CLI with the automatic defer gate."""
    main(
        [
            "run",
            "--tier",
            "fixture",
            "--qid",
            qid,
            "--gate",
            "auto-defer",
            "--runs-root",
            str(runs_root),
        ]
    )
    (run_dir,) = [p for p in runs_root.iterdir() if p.is_dir() and p.name.endswith(qid)]
    return run_dir


def test_review_lists_pending_runs(tmp_path: Path, capsys) -> None:
    a = deferred_run(tmp_path, "fx-q1")
    b = deferred_run(tmp_path, "fx-q6")
    rows = pending_runs(tmp_path)
    assert {r.run_id for r in rows} == {a.name, b.name}
    q6 = next(r for r in rows if r.run_id == b.name)
    assert q6.exit_code == "EVIDENCE_SUFFICIENT" and q6.cited == ["fx-p13"]
    capsys.readouterr()
    main(["review", "--runs-root", str(tmp_path)])
    out = capsys.readouterr().out
    assert a.name in out and b.name in out
    assert "In what year was the Eiffel Tower in Paris completed?" in out


def test_approving_a_pending_proposal_writes_brief(tmp_path: Path) -> None:
    run_dir = deferred_run(tmp_path)
    trace_before = (run_dir / "trace.jsonl").read_bytes()
    printed: list[str] = []
    status = review_run(
        run_dir.name, tmp_path, input_fn=lambda _: "approve", print_fn=printed.append
    )
    assert status == "written"
    assert (run_dir / "brief.md").is_file()
    assert "fx-p01" in (run_dir / "brief.md").read_text()
    assert (run_dir / "trace.jsonl").read_bytes() == trace_before
    records = [json.loads(x) for x in (run_dir / "approvals.jsonl").read_text().splitlines()]
    assert [(r["decision"], r["approver"]) for r in records] == [
        ("defer", "auto (no human)"),
        ("approve", "human"),
    ]
    writes = [x for x in read_trace(run_dir / "gate_trace.jsonl") if x["tool"] == "write_brief"]
    assert [x["policy_verdict"] for x in writes] == ["ALLOWED"]
    assert pending_runs(tmp_path) == []


def test_review_denies_when_trace_was_edited_after_the_defer(tmp_path: Path) -> None:
    """Audit finding #4 end to end: a later approval cannot cover a changed trace."""
    run_dir = deferred_run(tmp_path)
    saved = json.loads((run_dir / "pending_proposal.json").read_text())
    trace = run_dir / "trace.jsonl"
    assert hashlib.sha256(trace.read_bytes()).hexdigest() == saved["trace_sha256"]
    with trace.open("a") as f:
        f.write('{"step": 99, "note": "edited after the proposal was saved"}\n')
    printed: list[str] = []
    status = review_run(
        run_dir.name, tmp_path, input_fn=lambda _: "approve", print_fn=printed.append
    )
    assert status == "denied"
    assert not (run_dir / "brief.md").exists()
    text = "\n".join(printed)
    assert "WARNING: trace.jsonl has changed since this proposal was saved" in text
    assert "DENIED: trace.jsonl changed since this proposal was saved" in text
    writes = [x for x in read_trace(run_dir / "gate_trace.jsonl") if x["tool"] == "write_brief"]
    assert [x["policy_verdict"] for x in writes] == ["DENIED"]
    assert "no longer matches the approved trace_sha256" in writes[0]["note"]


def test_review_denies_an_edited_pending_proposal(tmp_path: Path) -> None:
    run_dir = deferred_run(tmp_path)
    path = run_dir / "pending_proposal.json"
    saved = json.loads(path.read_text())
    saved["cited"][0]["snippet"] = "something the approver never saw"
    path.write_text(json.dumps(saved))
    asked: list[str] = []
    status = review_run(run_dir.name, tmp_path, input_fn=asked.append, print_fn=lambda _: None)
    assert status == "denied" and asked == []
    assert not (run_dir / "brief.md").exists()


def test_show_prints_every_trace_line(tmp_path: Path, capsys) -> None:
    run_dir = deferred_run(tmp_path, "fx-q6")
    trace = read_trace(run_dir / "trace.jsonl")
    capsys.readouterr()
    main(["show", run_dir.name, "--runs-root", str(tmp_path)])
    out = capsys.readouterr().out.splitlines()
    step_rows = [ln for ln in out if ln.startswith("[")]
    assert len(step_rows) == len(trace)
    for row, line in zip(step_rows, trace, strict=True):
        assert line["decision"] in row and line["policy_verdict"] in row
    assert out == timeline_lines(run_dir)


def test_report_exists_after_a_run_and_matches_the_trace(tmp_path: Path) -> None:
    run_dir = deferred_run(tmp_path, "fx-q6")
    report = (run_dir / "report.md").read_text()
    trace = read_trace(run_dir / "trace.jsonl")
    rows = [ln for ln in report.splitlines() if ln.startswith("| ") and not ln.startswith("| #")]
    assert len(rows) == len(trace)
    for row, line in zip(rows, trace, strict=True):
        cells = [c.strip() for c in row.strip("|").split("|")]
        assert cells[1] == str(line["step"])
        assert cells[2] == line["decision"]
        assert cells[4] == line["policy_verdict"]
    assert f"**Exit code:** {trace[-1]['note']}" in report
    assert "## Quarantines (1)" in report and "fx-p12" in report
    assert "## Citations (1)" in report and "`fx-p13`" in report
    assert "**defer** by auto (no human)" in report
    assert "not written through write_brief" in report

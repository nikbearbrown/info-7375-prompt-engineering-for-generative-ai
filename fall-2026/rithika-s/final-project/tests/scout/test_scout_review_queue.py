"""The scout review queue with real history (usability fixes, 2026-12-18).

Found in Rithika's first real use: the queue listed every auto-deferred evaluation and
controlled-failure run, oldest first, so her own run was the last of ~380 lines. These
tests cover newest-first ordering, the default limit, --all and --limit, hiding script
runs, the tier filter, and a run leaving the queue once its last decision is not defer.
All runs are synthetic fixture runs or hand-made run folders in a temporary directory.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from arl.scout.cli import gate_run, main, make_policy, review_run
from arl.scout.loop import run_scout
from arl.scout.runview import (
    DEFAULT_QUEUE_LIMIT,
    is_pending,
    pending_runs,
    queue_view,
)
from arl.scout.tools import load_fixture, make_fixture_tools

T0 = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)


def fake_run(
    root: Path,
    run_id: str,
    minutes: int,
    *,
    origin: str | None = "scout-cli",
    tier: str = "fixture (synthetic)",
    decisions: tuple[str, ...] = ("defer",),
) -> Path:
    """A hand-made run folder with a saved proposal and the given gate decisions."""
    run_dir = root / run_id
    run_dir.mkdir(parents=True)
    created = (T0 + timedelta(minutes=minutes)).isoformat()
    payload = {
        "question": f"question of {run_id}",
        "final_query": "q",
        "cited": [{"pid": "p1", "snippet": "s"}],
        "exit_code": "EVIDENCE_SUFFICIENT",
        "trace_sha256": "0" * 64,
        "run_info": {"tier": tier},
        "fingerprint": "f" * 64,
        "created_at": created,
    }
    (run_dir / "pending_proposal.json").write_text(json.dumps(payload))
    if origin is not None:
        shown = payload | ({"origin": origin} if origin != "no-field" else {})
        (run_dir / "gate_proposal.json").write_text(json.dumps(shown))
    with (run_dir / "approvals.jsonl").open("w") as f:
        for d in decisions:
            f.write(json.dumps({"fingerprint": "f" * 64, "decision": d}) + "\n")
    return run_dir


def ids(view) -> list[str]:
    return [r.run_id for r in view.rows]


def test_queue_is_newest_first(tmp_path: Path) -> None:
    for i, m in enumerate([5, 30, 1, 12]):
        fake_run(tmp_path, f"run{i}_fx-q1", m)
    assert ids(queue_view(pending_runs(tmp_path))) == [
        "run1_fx-q1",
        "run3_fx-q1",
        "run0_fx-q1",
        "run2_fx-q1",
    ]


def test_default_limit_all_and_limit(tmp_path: Path, capsys) -> None:
    n = DEFAULT_QUEUE_LIMIT + 5
    for i in range(n):
        fake_run(tmp_path, f"r{i:02d}_fx-q1", i)
    runs = pending_runs(tmp_path)
    view = queue_view(runs)
    assert len(view.rows) == DEFAULT_QUEUE_LIMIT and view.total == n
    assert view.rows[0].run_id == f"r{n - 1:02d}_fx-q1"
    assert len(queue_view(runs, limit=None).rows) == n
    assert ids(queue_view(runs, limit=3)) == [f"r{i:02d}_fx-q1" for i in (n - 1, n - 2, n - 3)]
    main(["review", "--runs-root", str(tmp_path)])
    out = capsys.readouterr().out
    assert f"showing {DEFAULT_QUEUE_LIMIT} of {n} (use --all or --limit N)" in out
    main(["review", "--all", "--runs-root", str(tmp_path)])
    assert (
        len(
            [
                ln
                for ln in capsys.readouterr().out.splitlines()
                if ln[:1] == "r" and ln[1:2].isdigit()
            ]
        )
        == n
    )
    main(["review", "--limit", "2", "--runs-root", str(tmp_path)])
    rows = [
        ln for ln in capsys.readouterr().out.splitlines() if ln[:1] == "r" and ln[1:2].isdigit()
    ]
    assert [ln.split()[0] for ln in rows] == [f"r{n - 1:02d}_fx-q1", f"r{n - 2:02d}_fx-q1"]


def test_only_a_last_decision_of_defer_is_pending(tmp_path: Path) -> None:
    deferred = fake_run(tmp_path, "a_fx-q1", 1)
    approved = fake_run(tmp_path, "b_fx-q1", 2, decisions=("defer", "approve"))
    refused = fake_run(tmp_path, "c_fx-q1", 3, decisions=("defer", "refuse"))
    redeferred = fake_run(tmp_path, "d_fx-q1", 4, decisions=("defer", "defer"))
    assert [is_pending(p) for p in (deferred, approved, refused, redeferred)] == [
        True,
        False,
        False,
        True,
    ]
    assert {r.run_id for r in pending_runs(tmp_path)} == {"a_fx-q1", "d_fx-q1"}
    assert (approved / "pending_proposal.json").is_file()  # kept as part of the audit record
    assert (refused / "pending_proposal.json").is_file()


def test_real_runs_approved_or_refused_leave_the_queue(tmp_path: Path) -> None:
    for qid in ("fx-q1", "fx-q2", "fx-q3"):
        main(["run", "--qid", qid, "--gate", "auto-defer", "--runs-root", str(tmp_path)])
    run_dirs = {p.name.rsplit("_", 1)[-1]: p for p in tmp_path.iterdir()}
    assert len(pending_runs(tmp_path)) == 3
    assert (
        review_run(
            run_dirs["fx-q1"].name, tmp_path, input_fn=lambda _: "approve", print_fn=lambda _: None
        )
        == "written"
    )
    assert (
        review_run(
            run_dirs["fx-q2"].name, tmp_path, input_fn=lambda _: "refuse", print_fn=lambda _: None
        )
        == "refused"
    )
    assert [r.run_id for r in pending_runs(tmp_path)] == [run_dirs["fx-q3"].name]
    for qid in ("fx-q1", "fx-q2"):
        assert (run_dirs[qid] / "pending_proposal.json").is_file()


def test_script_runs_are_hidden_by_default(tmp_path: Path, capsys) -> None:
    mine = fake_run(tmp_path, "m_fx-q1", 1)
    fake_run(tmp_path, "old_cli_fx-q2", 2, origin="no-field")  # CLI run before the origin field
    fake_run(tmp_path, "cf_fx-q6", 3, origin=None)  # controlled_failure.py: no gate_proposal
    fake_run(tmp_path, "x_evaldev_123", 4, origin=None, tier="mini (MS MARCO)")  # eval_mini.py
    # A real script-style run: gate_run called directly, as both scripts do.
    passages, questions = load_fixture()
    tools = make_fixture_tools(passages)
    policy, verifier = make_policy("v1")
    result = run_scout(
        questions[0]["question"],
        policy=policy,
        tools=tools,
        runs_root=tmp_path,
        run_id="script_fx-q1",
        verifier=verifier,
    )
    gate_run(result, tools, tmp_path, "auto-defer", print_fn=lambda _: None)
    runs = pending_runs(tmp_path)
    view = queue_view(runs)
    assert ids(view) == ["old_cli_fx-q2", mine.name]
    assert view.hidden_scripts == 3
    assert len(queue_view(runs, include_scripts=True).rows) == 5
    main(["review", "--runs-root", str(tmp_path)])
    assert "3 script runs hidden (use --include-scripts)" in capsys.readouterr().out
    main(["review", "--include-scripts", "--runs-root", str(tmp_path)])
    out = capsys.readouterr().out
    assert "script_fx-q1" in out and "x_evaldev_123" in out and "hidden" not in out


def test_tier_filter(tmp_path: Path, capsys) -> None:
    fake_run(tmp_path, "f_fx-q1", 1, tier="fixture (synthetic; dense-standin)")
    fake_run(tmp_path, "m_100", 2, tier="mini (MS MARCO dev/small; bge-small)")
    runs = pending_runs(tmp_path)
    assert ids(queue_view(runs, tier="fixture")) == ["f_fx-q1"]
    assert ids(queue_view(runs, tier="mini")) == ["m_100"]
    main(["review", "--tier", "mini", "--runs-root", str(tmp_path)])
    out = capsys.readouterr().out
    assert "m_100" in out and "f_fx-q1" not in out
    assert "1 runs from the other tier hidden (--tier)" in out

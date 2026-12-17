# Written by Claude Code (Opus 5.5) on 2026-12-17 for the milestone-2 tests, before review_cli.py, score.py and
# live mode exist. tests/_support.py is unchanged.
"""Build SEEDED replay runs with the committed loop (milestone 1) for the review CLI and scorer tests."""

import pathlib
import shutil
from unittest import mock

from _support import load, loop_config, no_network_or_subprocess, sha256_file, write_inputs_prefix

loop, _ = load("loop")
model, _ = load("model")
gate, _ = load("gate")


def sealed_run(runs_root, run_id="SEEDED-RUN-1"):
    """A completed (stopped, all_processed) replay run over the 12 SEEDED inputs; returns its run directory."""
    with no_network_or_subprocess():
        summary = loop.run(loop_config(runs_root, run_id=run_id))
    assert summary["stop_reason"] == "all_processed", summary
    return pathlib.Path(runs_root) / run_id


def paused_run(runs_root, scratch, run_id="SEEDED-RUN-P"):
    """A run paused after its first employer (owner PAUSE file); returns its run directory."""
    run_dir = pathlib.Path(runs_root) / run_id
    real_decide = model.decide

    def decide_then_pause(*args, **kwargs):
        result = real_decide(*args, **kwargs)
        (run_dir / "PAUSE").write_text("", encoding="utf-8")
        return result

    inputs = write_inputs_prefix(pathlib.Path(scratch) / "inputs-3.csv", 3)
    with no_network_or_subprocess(), mock.patch.object(model, "decide", decide_then_pause):
        summary = loop.run(loop_config(runs_root, run_id=run_id, inputs=inputs))
    assert summary["stop_reason"] == "paused", summary
    return run_dir


def copy_run(run_dir, new_root):
    """Copy a run directory (same run ID) so a test can change it in isolation."""
    target = pathlib.Path(new_root) / pathlib.Path(run_dir).name
    shutil.copytree(run_dir, target)
    return target


def tree_hashes(root):
    root = pathlib.Path(root)
    return {str(p.relative_to(root)): sha256_file(p) for p in sorted(root.rglob("*")) if p.is_file()}


def as_test_receipt(calls):
    """Wrap gate.record_decision: record the decision_source the caller asked for, then save the receipt with
    decision_source "test", so automated tests never create a "human" receipt (GATES.md section 8.6)."""
    real = gate.record_decision

    def wrapper(store, proposal, decision, role, entered_fingerprint, reason, decision_source):
        calls.append({"decision": decision, "role": role, "entered_fingerprint": entered_fingerprint,
                      "reason": reason, "decision_source": decision_source})
        return real(store, proposal, decision, role, entered_fingerprint, reason, "test")

    return wrapper

"""Trace writer unit tests (contract section 5). T15."""

from __future__ import annotations

from pathlib import Path

import pytest
from scout_helpers import CONTRACT_TRACE_FIELDS, read_trace

from arl.scout import TRACE_FIELDS, TraceWriter


def line(step: int) -> dict:
    return {
        "step": step,
        "decision": "search",
        "tool": "bm25_search",
        "args": {"query": "spider legs", "k": 3},
        "result_pids": ["fx-p06"],
        "policy_verdict": "ALLOWED",
        "budget_left": {"steps": 7, "tool_calls": 11, "passages_read": 20, "llm_calls": 0},
        "note": "",
    }


def test_t15_trace_fields_match_contract() -> None:
    assert set(TRACE_FIELDS) == CONTRACT_TRACE_FIELDS


def test_t15_trace_is_append_only(tmp_path: Path) -> None:
    """A second writer on the same file appends; it never truncates."""
    path = tmp_path / "trace.jsonl"
    TraceWriter(path).append(line(0))
    TraceWriter(path).append(line(1))
    assert [x["step"] for x in read_trace(path)] == [0, 1]


def test_t15_line_missing_a_field_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "trace.jsonl"
    bad = line(0)
    del bad["policy_verdict"]
    with pytest.raises(ValueError):
        TraceWriter(path).append(bad)
    assert not path.exists() or read_trace(path) == []

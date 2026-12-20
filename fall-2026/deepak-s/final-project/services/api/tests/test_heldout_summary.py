"""eval/heldout/summary.py: make heldout's one summary of the 56 frozen deterministic cases."""

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
KNOWN = ["H-PB-4", "H-PB-8"]


def load() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "heldout_summary", ROOT / "eval" / "heldout" / "summary.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["heldout_summary"] = mod
    spec.loader.exec_module(mod)
    return mod


S = load()
FROZEN: list[str] = S.frozen_ids(S.CASES_FILE.read_text(encoding="utf-8"))


def rows(fail: tuple[str, ...] = (), skip: tuple[str, ...] = ()) -> list[dict[str, Any]]:
    return [{"id": c, "pass": c not in fail} for c in FROZEN if c not in skip]


def tail(attempts: int = 0) -> dict[str, Any]:
    return {"mismatched": KNOWN, "known mismatches": KNOWN, "outbound attempts": attempts}


def test_the_frozen_file_has_56_cases_in_five_groups() -> None:
    assert len(FROZEN) == len(set(FROZEN)) == 56
    counts = {g: sum(S.group(c) == g for c in FROZEN) for g in S.GROUPS}
    assert counts == {"S0": 13, "TR": 14, "PB": 8, "IN": 11, "AG": 10}


def test_the_counted_result_passes_with_the_evidence_numbers() -> None:
    summary, ok = S.summarize(FROZEN, rows(fail=tuple(KNOWN)), tail())
    assert ok
    assert (summary["cases"], summary["matched"]) == (56, 54)
    assert summary["mismatched"] == KNOWN
    assert summary["groups"]["Publish and check refusals"] == {"cases": 8, "matched": 6}
    assert summary["groups"]["Local intent parser"] == {"cases": 11, "matched": 11}


def test_missing_intent_rows_fail() -> None:
    intents = tuple(c for c in FROZEN if c.startswith("H-IN-"))
    summary, ok = S.summarize(FROZEN, rows(fail=tuple(KNOWN), skip=intents), tail())
    assert not ok
    assert summary["missing"] == list(intents)


def test_an_unexpected_mismatch_fails() -> None:
    summary, ok = S.summarize(FROZEN, rows(fail=(*KNOWN, "H-IN-11")), tail())
    assert not ok
    assert summary["mismatched"] == [*KNOWN, "H-IN-11"]


def test_a_known_mismatch_that_now_matches_fails() -> None:
    _, ok = S.summarize(FROZEN, rows(fail=("H-PB-4",)), tail())
    assert not ok


def test_outbound_attempts_or_no_runner_row_fail() -> None:
    assert not S.summarize(FROZEN, rows(fail=tuple(KNOWN)), tail(attempts=1))[1]
    assert not S.summarize(FROZEN, rows(fail=tuple(KNOWN)), None)[1]


def test_a_repeated_or_unknown_row_fails() -> None:
    extra = [{"id": "H-AG-1", "pass": True}]
    summary, ok = S.summarize(FROZEN, rows(fail=tuple(KNOWN)) + extra, tail())
    assert not ok and summary["more than one row"] == ["H-AG-1"]
    extra = [{"id": "H-XX-1", "pass": True}]
    summary, ok = S.summarize(FROZEN, rows(fail=tuple(KNOWN)) + extra, tail())
    assert not ok and summary["not in the frozen list"] == ["H-XX-1"]


def test_read_rows_skips_log_lines_and_finds_the_runner_row() -> None:
    text = "\n".join(
        [
            json.dumps({"ts": "x", "level": "info", "msg": "job ran"}),
            json.dumps({"id": "H-S0-1", "pass": True, "expected": 1, "actual": 1}),
            "cd services/api && uv run ...",
            json.dumps(tail()),
        ]
    )
    found, last = S.read_rows(text)
    assert [r["id"] for r in found] == ["H-S0-1"]
    assert last == tail()

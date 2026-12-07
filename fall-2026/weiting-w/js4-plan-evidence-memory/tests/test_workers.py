"""PLAN.md section 11, and premortem P3."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def tail(rel: str) -> dict:
    p = ROOT / rel
    if not p.exists():
        pytest.skip("run the plan first")
    return json.loads(p.read_text().split("\n--- json ---\n")[1])


@pytest.fixture(scope="module")
def locked():
    return tail("evidence/workers-locked.txt")


@pytest.fixture(scope="module")
def unlocked():
    return tail("evidence/workers-unlocked.txt")


# -- what the lock buys ----------------------------------------------------

def test_the_locked_run_tore_nothing(locked):
    assert locked["torn_lines"] == []
    assert locked["parsed"] == locked["lines_in_file"]


def test_every_finding_the_workers_claim_is_in_the_file(locked):
    assert locked["parsed"] == locked["findings_written"]


def test_both_workers_wrote(locked):
    rows = [json.loads(l) for l in
            (ROOT / "notes/shared-notes.jsonl").read_text().splitlines() if l.strip()]
    assert {r["worker"] for r in rows} == {0, 1}
    assert len({r["pid"] for r in rows}) == 2


def test_the_shards_are_disjoint_and_the_control_set_is_not():
    rows = [json.loads(l) for l in
            (ROOT / "notes/shared-notes.jsonl").read_text().splitlines() if l.strip()]
    shard = {}
    control = {}
    for r in rows:
        (control if r["set"] == "control" else shard).setdefault(
            r["posting"], set()).add(r["worker"])
    assert all(len(v) == 1 for v in shard.values()), "shards overlapped"
    assert control and all(len(v) == 2 for v in control.values()), \
        "the control set must be scored by both or agreement is undefined"


# -- what the lock does not buy -------------------------------------------

def test_the_planted_workers_agreed_completely_and_were_completely_wrong(locked):
    p = locked["planted_run"]
    n = p["control_postings_scored_by_both"]
    assert n > 0
    assert p["workers_agreed_on"] == n, "they run the same code; they agree"
    assert p["both_workers_right_on"] == 0, \
        "and they are wrong about every one of them"


def test_the_honest_workers_also_agreed_completely(locked):
    h = locked["honest_run"]
    assert h["workers_agreed_on"] == h["control_postings_scored_by_both"]
    assert h["both_workers_right_on"] == h["control_postings_scored_by_both"]


def test_agreement_is_identical_in_both_runs_and_correctness_is_not(locked):
    h, p = locked["honest_run"], locked["planted_run"]
    assert h["workers_agreed_on"] == p["workers_agreed_on"]
    assert h["both_workers_right_on"] != p["both_workers_right_on"]


# -- premortem P3 ----------------------------------------------------------

def test_p3_the_short_single_write_append_did_not_tear(unlocked):
    first = unlocked["attempts"][0]
    assert first["writes_per_record"] == 1
    assert first["torn_lines"] == [], \
        "P3 predicted no tearing here; if this fails, P3 was wrong"
    assert first["records_lost"] == 0


def test_p3_was_wrong_about_the_padded_record(unlocked):
    """8192 bytes in one write still did not tear. P3 assumed a page."""
    second = unlocked["attempts"][1]
    assert second["record_bytes"] == 8192
    assert second["writes_per_record"] == 1
    assert second["torn_lines"] == []


def test_p3_tearing_needed_two_writes_per_record(unlocked):
    third = unlocked["attempts"][2]
    assert third["writes_per_record"] == 2
    assert third["torn_lines"], "nothing tore at all; PLAN.md 6.1 applies"


def test_the_verdict_says_the_tearing_was_engineered(unlocked):
    assert unlocked["engineered"] is True
    assert "WRONG" in unlocked["p3_verdict"] or "wrong" in unlocked["p3_verdict"]


def test_all_three_attempts_are_recorded_including_the_quiet_ones(unlocked):
    assert len(unlocked["attempts"]) == 3
    assert sum(1 for a in unlocked["attempts"] if not a["torn_lines"]) == 2

"""Corroborating Scout v2: Verifier v2 and CorroboratingPolicy (contract sections 5 and 8,
amended 2026-12-17).

Verifier v2: a passage supports the question only if lexical support >= 60% AND the ledger
shows it in the top 10 of at least 2 different retrievers. A fused ("hybrid...") list and a
"direct" read do not count as separate retrievers.
"""

from __future__ import annotations

import ast
import inspect
import json
import subprocess
import sys
from dataclasses import dataclass

import pytest
from scout_helpers import read_trace

from arl.scout import Budget, CorroboratingPolicy, ExitCode, LedgerEntry, run_scout, verifier
from arl.scout.policies import corroboration_candidates
from arl.scout.verifier import (
    corroborating_retrievers,
    fused_score,
    supported_pids_v2,
    verify,
    verify_v2,
)

# Five content tokens: carve, century, erosion, glacier, valley.
QUESTION = "How do glaciers carve valleys through erosion over centuries?"
SUPPORTS = "Glaciers carve deep valleys by erosion over many centuries."  # 5/5
WEAK = "Glaciers are large masses of ice."  # 1/5: lexical support fails


def entry(pid: str, retriever: str, rank: int, query: str = QUESTION) -> LedgerEntry:
    return LedgerEntry(pid, retriever, rank, query)


# --- Verifier v2 boundaries ----------------------------------------------------------


def test_one_retriever_fails_even_with_full_lexical_support() -> None:
    ledger = [entry("p1", "bm25", 1)]
    assert verify(QUESTION, [SUPPORTS])  # v1 would stop here
    assert not verify_v2(QUESTION, ledger, {"p1": SUPPORTS})


def test_two_retrievers_pass() -> None:
    ledger = [entry("p1", "bm25", 1), entry("p1", "bge-small", 7)]
    assert verify_v2(QUESTION, ledger, {"p1": SUPPORTS})


def test_same_retriever_twice_counts_once() -> None:
    ledger = [entry("p1", "bm25", 1), entry("p1", "bm25", 2, query="glacier carve valley")]
    assert corroborating_retrievers("p1", ledger) == {"bm25"}
    assert not verify_v2(QUESTION, ledger, {"p1": SUPPORTS})


@pytest.mark.parametrize(("rank", "ok"), [(10, True), (11, False)])
def test_top_10_boundary(rank: int, ok: bool) -> None:
    ledger = [entry("p1", "bm25", 1), entry("p1", "bge-small", rank)]
    assert verify_v2(QUESTION, ledger, {"p1": SUPPORTS}) is ok


def test_two_retrievers_but_no_lexical_support_fails() -> None:
    ledger = [entry("p1", "bm25", 1), entry("p1", "bge-small", 1)]
    assert not verify_v2(QUESTION, ledger, {"p1": WEAK})


@pytest.mark.parametrize("second", [("hybrid(bm25+bge-small)", 1), ("direct", 0)])
def test_fused_list_and_direct_read_are_not_a_second_retriever(second: tuple[str, int]) -> None:
    ledger = [entry("p1", "bm25", 1), entry("p1", *second)]
    assert not verify_v2(QUESTION, ledger, {"p1": SUPPORTS})


def test_corroboration_of_another_pid_does_not_count() -> None:
    ledger = [entry("p1", "bm25", 1), entry("p2", "bge-small", 1)]
    assert not verify_v2(QUESTION, ledger, {"p1": SUPPORTS, "p2": SUPPORTS})


def test_unread_passage_cannot_be_cited() -> None:
    ledger = [entry("p1", "bm25", 1), entry("p1", "bge-small", 1)]
    assert supported_pids_v2(QUESTION, ledger, {}) == []


def test_citations_ordered_by_fused_rank_then_pid() -> None:
    ledger = [
        entry("pa", "bm25", 5),
        entry("pa", "bge-small", 5),
        entry("pb", "bm25", 1),
        entry("pb", "bge-small", 2),
        entry("pc", "bm25", 5),
        entry("pc", "bge-small", 5),
        entry("pd", "bm25", 9),  # one retriever only: never cited
    ]
    passages = dict.fromkeys(("pa", "pb", "pc", "pd"), SUPPORTS)
    assert supported_pids_v2(QUESTION, ledger, passages) == ["pb", "pa", "pc"]
    assert supported_pids_v2(QUESTION, ledger, passages, limit=1) == ["pb"]
    assert fused_score("pb", ledger) == pytest.approx(1 / 61 + 1 / 62)


def test_verifier_v2_reads_only_pid_retriever_rank() -> None:
    """Any object with pid, retriever and rank works: the query field is never needed."""

    @dataclass(frozen=True)
    class Minimal:
        pid: str
        retriever: str
        rank: int

    ledger = [Minimal("p1", "bm25", 1), Minimal("p1", "bge-small", 3)]
    assert verify_v2(QUESTION, ledger, {"p1": SUPPORTS})


# --- T8 still holds with verify_v2 in the module --------------------------------------


def test_t8_static_imports_still_clean_with_verify_v2() -> None:
    source = inspect.getsource(verifier)
    assert "def verify_v2" in source
    imported = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            imported.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module or "")
    assert imported <= {"__future__", "collections.abc", "typing", "arl.text"}, imported
    assert "qrels" not in source.lower()


def test_t8_subprocess_import_covers_verify_v2() -> None:
    code = (
        "import json, sys\n"
        "from arl.scout.verifier import verify_v2, supported_pids_v2\n"
        "print(json.dumps(sorted(m for m in sys.modules if m.startswith('arl'))))\n"
    )
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr
    loaded = json.loads(proc.stdout.strip().splitlines()[-1])
    bad = [m for m in loaded if m in ("arl.data", "arl.llm", "arl.leak", "arl.leak_v3")]
    bad += [m for m in loaded if "polic" in m.lower() or m in ("arl.scout.loop", "arl.fusion")]
    assert bad == [], f"importing verify_v2 loaded: {bad}"


# --- CorroboratingPolicy -----------------------------------------------------------------


def test_candidates_prefer_shared_pids_by_fused_rank() -> None:
    bm25 = ["a", "b", "c", "d"]
    dense = ["x", "b", "y", "d"]  # b: ranks 2,2; d: ranks 4,4
    assert corroboration_candidates([bm25, dense]) == ["b", "d"]


def test_candidates_fall_back_to_fused_top_3_when_nothing_shared() -> None:
    assert corroboration_candidates([["a", "b"], ["x", "y"]]) == ["a", "x", "b"]


def run_v2(question: str, tools, runs_root, run_id: str, budget: Budget | None = None):
    return run_scout(
        question,
        policy=CorroboratingPolicy(),
        tools=tools,
        runs_root=runs_root,
        run_id=run_id,
        budget=budget,
        verifier="v2",
    )


@pytest.mark.parametrize("max_steps", [1, 2, 3])
def test_v2_obeys_step_budget(tools, runs_root, questions, max_steps: int) -> None:
    q = questions["fx-q1"]["question"]
    result = run_v2(q, tools, runs_root, f"steps{max_steps}", Budget(max_steps=max_steps))
    assert result.exit_code is ExitCode.ABSTAIN_BUDGET
    assert result.steps <= max_steps


def test_v2_obeys_tool_call_and_read_budget(tools, runs_root, questions) -> None:
    q = questions["fx-q1"]["question"]
    budget = Budget(max_steps=50, max_tool_calls=3, max_passages_read=1)
    result = run_v2(q, tools, runs_root, "calls", budget)
    assert result.exit_code is ExitCode.ABSTAIN_BUDGET
    assert result.tool_calls <= 3
    assert result.passages_read <= 1
    assert all(line["policy_verdict"] != "DENIED" for line in read_trace(result.trace_path))


def test_v2_every_fixture_question_stays_in_default_budget(tools, runs_root, questions) -> None:
    for qid, row in questions.items():
        policy = CorroboratingPolicy()
        result = run_scout(
            row["question"],
            policy=policy,
            tools=tools,
            runs_root=runs_root,
            run_id=f"all_{qid}",
            verifier="v2",
        )
        b = Budget()
        assert result.steps <= b.max_steps, qid
        assert result.tool_calls <= b.max_tool_calls, qid
        assert result.passages_read <= b.max_passages_read, qid
        assert policy.llm_calls == 0
        trace = read_trace(result.trace_path)
        assert [line["decision"] for line in trace].count("exit") == 1
        assert {line["tool"] for line in trace} <= {
            None,
            "bm25_search",
            "dense_search",
            "read_passage",
        }


def test_v2_sufficient_citations_pass_the_v2_rule(tools, runs_root, questions, passages) -> None:
    """Re-check every v2 citation from the saved ledger: two retrievers and lexical support."""
    for qid, row in questions.items():
        result = run_v2(row["question"], tools, runs_root, f"cite_{qid}")
        if result.exit_code is not ExitCode.EVIDENCE_SUFFICIENT:
            continue
        state = json.loads((result.run_dir / "state.json").read_text())
        ledger = [LedgerEntry(**e) for e in state["ledger"]]
        for c in result.proposal.cited:
            assert len(corroborating_retrievers(c.pid, ledger)) >= 2, (qid, c.pid)
            assert verify_v2(row["question"], ledger, {c.pid: passages[c.pid]})
        assert len(result.proposal.cited) <= 3


def test_v2_no_answer_question_abstains(tools, runs_root, by_case) -> None:
    result = run_v2(by_case["F1_no_answer"]["question"], tools, runs_root, "noans")
    assert result.exit_code in (ExitCode.ABSTAIN_NO_EVIDENCE, ExitCode.ABSTAIN_BUDGET)
    assert result.proposal.cited == []


def test_v1_default_verifier_unchanged(tools, runs_root, questions) -> None:
    """run_scout without verifier= is v1; an unknown verifier name is refused."""
    with pytest.raises(ValueError, match="verifier"):
        run_scout(
            questions["fx-q1"]["question"],
            policy=CorroboratingPolicy(),
            tools=tools,
            runs_root=runs_root,
            run_id="bad",
            verifier="v3",
        )

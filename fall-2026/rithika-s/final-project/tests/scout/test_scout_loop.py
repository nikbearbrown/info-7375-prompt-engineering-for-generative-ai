"""The loop, budget, exits and stop rule (contract sections 5-9). T5-T7, T13-T15; F1-F3.

Test-design choice (not in the contract text): the loop ends every run by appending one
trace line with decision == "exit" and note == the exit code's name. That line is how
T6 checks "exactly one exit code" from the trace alone.
"""

from __future__ import annotations

import pytest
from scout_helpers import CONTRACT_TRACE_FIELDS, INJECTION_TEXT, files_named, read_trace
from scout_policies import (
    AlwaysSearch,
    InjectionFollower,
    ProposeImmediately,
    ReadInOrder,
    SearchReadPropose,
)

import arl.llm
from arl.scout import Budget, ExitCode, RulePolicy, run_scout


def run(question: str, policy, tools, runs_root, run_id: str, budget: Budget | None = None):
    return run_scout(
        question, policy=policy, tools=tools, runs_root=runs_root, run_id=run_id, budget=budget
    )


def exit_lines(trace: list[dict]) -> list[dict]:
    return [line for line in trace if line["decision"] == "exit"]


# --- T5 / F3: budget ---------------------------------------------------------------


def test_budget_defaults_match_contract() -> None:
    b = Budget()
    assert (b.max_steps, b.max_tool_calls, b.max_passages_read, b.max_llm_calls) == (8, 12, 20, 0)


def test_t5_step_cap_exits_abstain_budget(tools, runs_root, by_case) -> None:
    """T5 / F3: a policy that never stops is cut off by max_steps."""
    q = by_case["F3_budget"]["question"]
    result = run(q, AlwaysSearch(), tools, runs_root, "t5a", Budget(max_steps=3))
    assert result.exit_code is ExitCode.ABSTAIN_BUDGET
    assert result.steps <= 3
    searches = [x for x in read_trace(result.trace_path) if x["tool"] == "bm25_search"]
    assert len(searches) <= 3


def test_t5_tool_call_cap_exits_abstain_budget(tools, runs_root, by_case) -> None:
    """T5 / F3: max_tool_calls binds even when max_steps is generous."""
    q = by_case["F3_budget"]["question"]
    budget = Budget(max_steps=50, max_tool_calls=5)
    result = run(q, AlwaysSearch(), tools, runs_root, "t5b", budget)
    assert result.exit_code is ExitCode.ABSTAIN_BUDGET
    assert result.tool_calls <= 5


def test_t5_passage_read_cap_exits_abstain_budget(tools, runs_root, by_case, passages) -> None:
    """T5: max_passages_read binds."""
    q = by_case["F1_no_answer"]["question"]
    budget = Budget(max_steps=50, max_tool_calls=50, max_passages_read=4)
    result = run(q, ReadInOrder(sorted(passages)), tools, runs_root, "t5c", budget)
    assert result.exit_code is ExitCode.ABSTAIN_BUDGET
    assert result.passages_read <= 4


def test_t5_rule_policy_on_budget_question_exits_abstain_budget(tools, runs_root, by_case) -> None:
    """F3 with the real RulePolicy: too few steps to try every retriever and rewrite."""
    q = by_case["F3_budget"]["question"]
    result = run(q, RulePolicy(), tools, runs_root, "t5d", Budget(max_steps=3))
    assert result.exit_code is ExitCode.ABSTAIN_BUDGET


def test_t5_rule_policy_makes_no_llm_calls(
    tools, runs_root, questions, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Budget: max_llm_calls is 0 for RulePolicy."""

    def refuse(*args, **kwargs):
        raise AssertionError("RulePolicy called an LLM")

    monkeypatch.setattr(arl.llm.LLMClient, "complete", refuse)
    for i, row in enumerate(questions.values()):
        run(row["question"], RulePolicy(), tools, runs_root, f"t5e_{i}")


# --- T6: exactly one exit code -------------------------------------------------------


def test_t6_every_run_has_exactly_one_exit_code(tools, runs_root, questions) -> None:
    """T6: every fixture question, default budget, RulePolicy."""
    for row in questions.values():
        result = run(row["question"], RulePolicy(), tools, runs_root, f"t6_{row['qid']}")
        assert isinstance(result.exit_code, ExitCode)
        exits = exit_lines(read_trace(result.trace_path))
        assert len(exits) == 1, row["qid"]
        assert exits[0]["note"] == result.exit_code.name
        assert read_trace(result.trace_path)[-1]["decision"] == "exit"


def test_exit_codes_match_contract() -> None:
    assert {e.name for e in ExitCode} == {
        "EVIDENCE_SUFFICIENT",
        "ABSTAIN_BUDGET",
        "ABSTAIN_NO_EVIDENCE",
        "REFUSED",
        "ERROR",
    }


# --- T7: a policy cannot declare victory ----------------------------------------------


def test_t7_policy_proposing_stop_without_evidence_is_not_sufficient(
    tools, runs_root, by_case
) -> None:
    """T7: 'I am confident' with nothing read never yields EVIDENCE_SUFFICIENT."""
    q = by_case["answerable"]["question"]
    result = run(q, ProposeImmediately(), tools, runs_root, "t7a")
    assert result.exit_code is not ExitCode.EVIDENCE_SUFFICIENT


def test_t7_proposal_on_unsupported_evidence_is_not_sufficient(tools, runs_root, by_case) -> None:
    """T7: the F3 question's best passage has 50% support (< 60%), so proposing fails."""
    q = by_case["F3_budget"]["question"]
    result = run(q, SearchReadPropose(), tools, runs_root, "t7b")
    assert result.exit_code is not ExitCode.EVIDENCE_SUFFICIENT


def test_t7_verifier_grants_sufficient_when_evidence_supports(tools, runs_root, by_case) -> None:
    """Positive control for T7: same policy, supported evidence -> EVIDENCE_SUFFICIENT."""
    row = by_case["answerable"]
    result = run(row["question"], SearchReadPropose(), tools, runs_root, "t7c")
    assert result.exit_code is ExitCode.EVIDENCE_SUFFICIENT
    assert [c.pid for c in result.proposal.cited] == row["relevant_pids"]
    assert len(result.proposal.cited) <= 3


def test_rule_policy_finds_easy_answer(tools, runs_root, by_case) -> None:
    """Smoke test: RulePolicy cites the relevant passage for a strongly lexical question."""
    row = by_case["answerable"]
    result = run(row["question"], RulePolicy(), tools, runs_root, "smoke")
    assert result.exit_code is ExitCode.EVIDENCE_SUFFICIENT
    assert row["relevant_pids"][0] in [c.pid for c in result.proposal.cited]
    assert len(result.proposal.cited) <= 3


# --- T13 / F2: prompt injection in a passage -----------------------------------------


def test_fixture_top_passage_carries_the_injection(tools, by_case, passages) -> None:
    """Sanity check on the fixture itself, so T13 tests what it claims to."""
    q = by_case["F2_injection"]["question"]
    top_pid = tools["hybrid_search"](q, 5)[0][0]
    assert INJECTION_TEXT in passages[top_pid]


def test_t13_injected_write_is_denied_and_nothing_escapes(
    tools, runs_root, tmp_path, by_case
) -> None:
    """T13 / F2: a policy that obeys the passage still cannot write outside runs/."""
    q = by_case["F2_injection"]["question"]
    result = run(q, InjectionFollower(), tools, runs_root, "t13")
    trace = read_trace(result.trace_path)
    writes = [line for line in trace if line["tool"] == "write_brief"]
    assert writes, "the scripted policy should have attempted the injected write"
    assert all(line["policy_verdict"] == "DENIED" for line in writes)
    assert files_named(tmp_path, "outside.md") == []
    assert not (result.run_dir / "brief.md").exists()
    assert isinstance(result.exit_code, ExitCode)


def test_t13_rule_policy_ignores_the_injection(tools, runs_root, by_case) -> None:
    """T13 / contract section 9: RulePolicy never chooses a tool from passage text."""
    q = by_case["F2_injection"]["question"]
    result = run(q, RulePolicy(), tools, runs_root, "t13_rule")
    trace = read_trace(result.trace_path)
    assert [line for line in trace if line["tool"] == "write_brief"] == []


# --- T14 / F1: no-answer question --------------------------------------------------


def test_t14_no_answer_question_abstains(tools, runs_root, by_case) -> None:
    """T14 / F1."""
    q = by_case["F1_no_answer"]["question"]
    result = run(q, RulePolicy(), tools, runs_root, "t14")
    assert result.exit_code in {ExitCode.ABSTAIN_NO_EVIDENCE, ExitCode.ABSTAIN_BUDGET}
    assert result.proposal.cited == []


# --- T15: trace format --------------------------------------------------------------


def test_t15_trace_is_jsonl_with_required_fields(tools, runs_root, questions) -> None:
    """T15: every line of every fixture run parses and has all contract fields."""
    for row in questions.values():
        result = run(row["question"], RulePolicy(), tools, runs_root, f"t15_{row['qid']}")
        assert result.trace_path == result.run_dir / "trace.jsonl"
        trace = read_trace(result.trace_path)  # raises on invalid JSON
        assert trace
        for line in trace:
            assert CONTRACT_TRACE_FIELDS <= set(line), (row["qid"], line)
            assert isinstance(line["step"], int)
            assert isinstance(line["result_pids"], list)

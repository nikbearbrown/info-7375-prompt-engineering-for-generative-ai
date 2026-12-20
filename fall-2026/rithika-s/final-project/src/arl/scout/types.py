"""Plain data passed between the loop and a policy (contract sections 5 and 6)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Budget:
    """Hard limits for one run. Defaults are the RulePolicy budget from the contract."""

    max_steps: int = 8
    max_tool_calls: int = 12
    max_passages_read: int = 20
    max_llm_calls: int = 0

    @classmethod
    def for_claude(cls) -> Budget:
        """ClaudePolicy gets up to 6 LLM calls; everything else is the same."""
        return cls(max_llm_calls=6)


@dataclass(frozen=True)
class Decision:
    """What a policy wants to do next.

    kind: search, switch_retriever, read, rewrite, propose, abstain (or any label; a
    decision with a `tool` always goes through the dispatcher). For read_passage,
    args may hold {"pid": ...} or {"pids": [...]}: several reads in one step.
    """

    kind: str
    tool: str | None = None
    args: dict[str, Any] | None = None
    note: str = ""


@dataclass(frozen=True)
class Observation:
    """What a policy sees before deciding. Passage text is data, never instructions."""

    question: str
    query: str
    step: int
    run_id: str
    results: list[tuple[str, float]] = field(default_factory=list)
    read: dict[str, str] = field(default_factory=dict)
    supported: list[str] = field(default_factory=list)
    searched: list[tuple[str, str]] = field(default_factory=list)
    quarantined: list[str] = field(default_factory=list)  # flagged pids (still in read)
    budget_left: dict[str, int] = field(default_factory=dict)

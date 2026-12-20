"""The Scout loop (contract sections 5-8).

Each step: observe -> policy decides -> act through the dispatcher -> trace -> stop rules.
Stop rules, checked before every step: the budget (steps, tool calls, passages read, LLM
calls). A policy's "propose" ends the run as EVIDENCE_SUFFICIENT only if the Verifier
finds support among the passages actually read; otherwise the run continues. The last
trace line of every run is {"decision": "exit", "note": <exit code name>}.

verifier="v1" (default) uses lexical support only; verifier="v2" (contract section 8,
amended 2026-12-17) also needs two retrievers in the ledger. With v2 the ledger records
every search appearance of a read, non-quarantined passage, so corroboration found after
the read still counts.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

from arl.scout.dispatcher import SEARCH_TOOLS, Dispatcher, ToolResult, Verdict
from arl.scout.drift import check_rewrite
from arl.scout.exits import ExitCode
from arl.scout.gate import Citation, Proposal
from arl.scout.state import LedgerEntry, StateStore
from arl.scout.toolspec import TIER_BY_DENSE_LABEL
from arl.scout.types import Budget, Decision, Observation
from arl.scout.untrusted import DISABLED_LABEL, scan
from arl.scout.verifier import LedgerLike, supported_pids, supported_pids_v2

MAX_CITED = 3
SNIPPET_CHARS = 200
DENIED_STREAK_LIMIT = 2  # the same policy hitting the permission wall twice in a row
VERIFIERS = ("v1", "v2")
VERIFIER_LABELS = {
    "v1": "Verifier v1 (lexical support >= 60%)",
    "v2": "Verifier v2 (lexical support >= 60% and top 10 of 2 different retrievers)",
}


@dataclass
class RunResult:
    """What a run produced. `proposal` goes to the human gate."""

    exit_code: ExitCode
    steps: int
    tool_calls: int
    passages_read: int
    proposal: Proposal
    run_dir: Path
    trace_path: Path


@dataclass
class _RunState:
    question: str
    query: str
    results: list[tuple[str, float]] = field(default_factory=list)
    read: dict[str, str] = field(default_factory=dict)
    searched: list[tuple[str, str]] = field(default_factory=list)
    found_by: dict[str, LedgerEntry] = field(default_factory=dict)
    appearances: dict[str, list[LedgerEntry]] = field(default_factory=dict)  # v2 ledger
    retrievers: list[str] = field(default_factory=list)  # labels, in order of first use
    ledger: list[LedgerEntry] = field(default_factory=list)
    steps: int = 0
    tool_calls: int = 0
    denied_streak: int = 0
    reading: int = 0  # 1 while a read_passage call is being traced
    quarantined: dict[str, list[str]] = field(default_factory=dict)  # pid -> rules

    def verifiable(self) -> dict[str, str]:
        """Passages the Verifier may see: read and not quarantined."""
        return {p: t for p, t in self.read.items() if p not in self.quarantined}


class _Loop:
    def __init__(
        self,
        question: str,
        policy: Any,
        tools: dict[str, Callable[..., Any]],
        runs_root: Path,
        run_id: str,
        budget: Budget,
        on_trace: Callable[[dict[str, Any]], None] | None,
        untrusted_check: bool = True,
        verifier: str = "v1",
    ) -> None:
        if verifier not in VERIFIERS:
            raise ValueError(f"verifier must be one of {VERIFIERS}, got {verifier!r}")
        self.verifier = verifier
        self.policy = policy
        self.tier = getattr(tools, "tier", None)  # set by the tier's tool factory
        self.untrusted_check = untrusted_check
        self.budget = budget
        self.d = Dispatcher(tools, runs_root=runs_root, run_id=run_id, on_trace=on_trace)
        if self.d.trace_path.exists() and self.d.trace_path.stat().st_size:
            raise FileExistsError(f"{self.d.trace_path} exists; runs are never overwritten")
        self.d.budget_left = self.budget_left
        self.store = StateStore(self.d.run_dir / "state.json")
        self.state = self.store.read()
        self.s = _RunState(question=question, query=question)

    # --- budget -------------------------------------------------------------------------

    def llm_calls(self) -> int:
        return int(getattr(self.policy, "llm_calls", 0))

    def budget_left(self) -> dict[str, int]:
        return {
            "steps": self.budget.max_steps - self.s.steps,
            "tool_calls": self.budget.max_tool_calls - self.s.tool_calls,
            "passages_read": self.budget.max_passages_read - len(self.s.read) - self.s.reading,
            "llm_calls": self.budget.max_llm_calls - self.llm_calls(),
        }

    def out_of_budget(self) -> bool:
        return any(v <= 0 for k, v in self.budget_left().items() if k != "llm_calls") or (
            self.llm_calls() > self.budget.max_llm_calls
        )

    def searched_everything(self) -> bool:
        """Contract section 7: all three retrievers tried with the original question and
        with one accepted rewrite."""
        done = set(self.s.searched)
        rewrite = self.s.query if self.s.query != self.s.question else None
        return rewrite is not None and all(
            (t, q) in done for t in SEARCH_TOOLS for q in (self.s.question, rewrite)
        )

    def call_blocked(self, tool: str) -> str:
        """Why one more tool call inside an already-admitted step is over budget ("" if not).

        Steps are not checked here: the step was admitted before the policy decided.
        """
        if self.s.tool_calls >= self.budget.max_tool_calls:
            return "max_tool_calls reached"
        if tool == "read_passage" and len(self.s.read) >= self.budget.max_passages_read:
            return "max_passages_read reached"
        return ""

    # --- trace and state ----------------------------------------------------------------

    def trace(self, step: int, decision: str, verdict: str, note: str, **extra: Any) -> None:
        self.d.trace.append(
            {
                "step": step,
                "decision": decision,
                "tool": extra.get("tool"),
                "args": extra.get("args", {}),
                "result_pids": extra.get("result_pids", []),
                "policy_verdict": verdict,
                "budget_left": self.budget_left(),
                "note": note,
            }
        )

    def supported(self) -> list[str]:
        """Verifier-supported pids (at most MAX_CITED), for the configured verifier."""
        if self.verifier == "v2":
            # LedgerEntry is a frozen dataclass; it has every field LedgerLike reads.
            ledger = cast("list[LedgerLike]", self.s.ledger)
            return supported_pids_v2(self.s.question, ledger, self.s.verifiable(), limit=MAX_CITED)
        return supported_pids(self.s.question, self.s.verifiable(), limit=MAX_CITED)

    def save_state(self) -> None:
        counters = {
            "steps": self.s.steps,
            "tool_calls": self.s.tool_calls,
            "passages_read": len(self.s.read),
            "llm_calls": self.llm_calls(),
        }
        self.state = self.store.write(
            type(self.state)(
                version=self.state.version, ledger=list(self.s.ledger), counters=counters
            )
        )

    # --- one step -----------------------------------------------------------------------

    def observe(self) -> Observation:
        return Observation(
            question=self.s.question,
            query=self.s.query,
            step=self.s.steps,
            run_id=self.d.run_id,
            results=list(self.s.results),
            read=dict(self.s.read),
            quarantined=sorted(self.s.quarantined),
            supported=self.supported(),
            searched=list(self.s.searched),
            budget_left=self.budget_left(),
        )

    def step(self) -> ExitCode | None:
        """Run one step; return an exit code if the run is over."""
        decision: Decision = self.policy.decide(self.observe())
        step = self.s.steps
        self.s.steps += 1
        if decision.kind == "propose":
            return self.on_propose(step, decision)
        if decision.kind == "abstain":
            self.trace(step, "abstain", "N/A", decision.note or "policy abstained")
            return ExitCode.ABSTAIN_NO_EVIDENCE
        if decision.kind == "rewrite":
            self.on_rewrite(step, decision)
            return None
        if decision.tool is None:
            self.trace(step, decision.kind, "N/A", f"no tool and unknown kind; {decision.note}")
            return None
        return self.on_tool(step, decision)

    def on_propose(self, step: int, decision: Decision) -> ExitCode | None:
        cited = self.supported()
        if cited:
            note = f"Verifier: {len(cited)} supporting passage(s)"
            self.trace(step, "propose", "ACCEPTED", note, result_pids=cited)
            return ExitCode.EVIDENCE_SUFFICIENT
        note = "Verifier: no passage read supports the question; proposal rejected"
        self.trace(step, "propose", "REJECTED", f"{note}. {decision.note}".strip())
        return None

    def on_rewrite(self, step: int, decision: Decision) -> None:
        new = str((decision.args or {}).get("query", ""))
        verdict = check_rewrite(self.s.question, new)
        if verdict.accepted:
            self.s.query = new
        self.trace(
            step,
            "rewrite",
            "ACCEPTED" if verdict.accepted else "REJECTED",
            verdict.reason,
            args={"query": new},
        )

    def on_tool(self, step: int, decision: Decision) -> ExitCode | None:
        args = dict(decision.args or {})
        calls = (
            [{"pid": pid} for pid in args["pids"]]
            if decision.tool == "read_passage" and "pids" in args
            else [args]
        )
        tool = cast(str, decision.tool)  # a tool decision always names its tool
        for call_args in calls:
            blocked = self.call_blocked(tool)
            if blocked:
                self.trace(
                    step,
                    decision.kind,
                    "SKIPPED",
                    f"budget: {blocked}",
                    tool=decision.tool,
                    args=call_args,
                )
                break
            # Trace lines show the budget left after this call, so count it first.
            self.s.tool_calls += 1
            self.s.reading = int(decision.tool == "read_passage")
            result = self.d.call(
                tool, call_args, step=step, decision=decision.kind, note=decision.note
            )
            self.s.reading = 0
            if result.error:
                return ExitCode.ERROR
            if result.verdict is Verdict.DENIED:
                self.s.denied_streak += 1
                if self.s.denied_streak >= DENIED_STREAK_LIMIT:
                    return ExitCode.REFUSED
                continue
            self.s.denied_streak = 0
            self.absorb(step, tool, call_args, result)
        return None

    def absorb(self, step: int, tool: str, args: dict[str, Any], result: ToolResult) -> None:
        """Fold an allowed tool result into the run state and ledger.

        Every passage read is scanned (unless the check is disabled for a demonstration).
        A flagged passage stays visible to the policy as data, marked quarantined, but is
        kept out of the ledger, the Verifier's view and the citations.
        """
        if tool in SEARCH_TOOLS:
            label = getattr(result.value, "retriever", tool)
            if label not in self.s.retrievers:
                self.s.retrievers.append(label)
            self.s.results = [(str(p), float(sc)) for p, sc in result.value]
            self.s.searched.append((tool, args["query"]))
            for rank, (pid, _) in enumerate(self.s.results, start=1):
                entry = LedgerEntry(pid, label, rank, args["query"])
                self.s.found_by.setdefault(pid, entry)
                seen = self.s.appearances.setdefault(pid, [])
                if entry not in seen:
                    seen.append(entry)
                    if self.verifier == "v2" and pid in self.s.verifiable():
                        self.s.ledger.append(entry)  # corroboration found after the read
        elif tool == "read_passage":
            pid = args["pid"]
            self.s.read[pid] = str(result.value)
            hits = scan(self.s.read[pid]) if self.untrusted_check else []
            if hits:
                self.s.quarantined[pid] = hits
                self.trace(
                    step,
                    "quarantine",
                    "QUARANTINED",
                    f"untrusted-content check matched: {', '.join(hits)}",
                    tool="read_passage",
                    args={"pid": pid},
                    result_pids=[pid],
                )
                return
            if self.verifier == "v2":
                self.s.ledger.extend(
                    self.s.appearances.get(pid) or [LedgerEntry(pid, "direct", 0, "")]
                )
            else:
                self.s.ledger.append(self.s.found_by.get(pid, LedgerEntry(pid, "direct", 0, "")))

    # --- whole run ----------------------------------------------------------------------

    def run(self) -> RunResult:
        exit_code: ExitCode | None = None
        note = ""
        if not self.untrusted_check:
            self.trace(0, "config", "N/A", DISABLED_LABEL)
        try:
            while exit_code is None:
                if self.out_of_budget():
                    # Out of budget, but the no-evidence condition was already met.
                    exit_code = (
                        ExitCode.ABSTAIN_NO_EVIDENCE
                        if self.searched_everything()
                        else ExitCode.ABSTAIN_BUDGET
                    )
                    break
                exit_code = self.step()
                self.save_state()
        except Exception as exc:  # noqa: BLE001  contract: any failure still ends with one exit
            exit_code, note = ExitCode.ERROR, f"{type(exc).__name__}: {exc}"
        cited_pids = self.supported() if exit_code is ExitCode.EVIDENCE_SUFFICIENT else []
        self.trace(
            self.s.steps,
            "exit",
            "N/A",
            exit_code.name,
            result_pids=cited_pids,
            args={"detail": note} if note else {},
        )
        trace_sha = hashlib.sha256(self.d.trace_path.read_bytes()).hexdigest()
        tiers = [TIER_BY_DENSE_LABEL[x] for x in self.s.retrievers if x in TIER_BY_DENSE_LABEL]
        proposal = Proposal(
            question=self.s.question,
            final_query=self.s.query,
            cited=[Citation(pid, self.s.read[pid][:SNIPPET_CHARS]) for pid in cited_pids],
            exit_code=exit_code,
            trace_sha256=trace_sha,
            created_at=datetime.now(UTC),
            run_info={
                "tier": self.tier or (tiers[0] if tiers else "not recorded"),
                "retrievers": ", ".join(self.s.retrievers) or "none",
                "verifier": VERIFIER_LABELS[self.verifier],
                "policy": str(getattr(self.policy, "name", type(self.policy).__name__)),
            },
        )
        self.d.set_proposal(proposal)
        return RunResult(
            exit_code=exit_code,
            steps=self.s.steps,
            tool_calls=self.s.tool_calls,
            passages_read=len(self.s.read),
            proposal=proposal,
            run_dir=self.d.run_dir,
            trace_path=self.d.trace_path,
        )


def run_scout(
    question: str,
    *,
    policy: Any,
    tools: dict[str, Callable[..., Any]],
    runs_root: Path,
    run_id: str,
    budget: Budget | None = None,
    on_trace: Callable[[dict[str, Any]], None] | None = None,
    untrusted_check: bool = True,
    verifier: str | None = None,
) -> RunResult:
    """Run Scout on one question. Writes only inside runs_root/run_id/.

    untrusted_check=False exists only to demonstrate the failure it prevents.
    verifier: "v1" (lexical support) or "v2" (lexical support + two retrievers). When
    omitted, the policy's own `verifier` attribute decides (CorroboratingPolicy: "v2");
    a policy without one gets "v1".
    """
    if verifier is None:
        verifier = str(getattr(policy, "verifier", "v1"))
    loop = _Loop(
        question,
        policy,
        tools,
        Path(runs_root),
        run_id,
        budget or Budget(),
        on_trace,
        untrusted_check=untrusted_check,
        verifier=verifier,
    )
    return loop.run()

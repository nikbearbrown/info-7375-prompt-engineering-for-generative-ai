"""Policies decide the next action; the loop and dispatcher enforce the rules.

RulePolicy (default, deterministic, offline), in order:
  1. If the loop reports Verifier-supported passages, propose.
  2. Read the unread passages among the top 3 of the latest search.
  3. Search the question with bm25, then dense, then hybrid.
  4. One keyword rewrite (the question's own content tokens, in question order).
  5. Search the accepted query with bm25, dense, hybrid.
  6. Abstain (the loop exits ABSTAIN_NO_EVIDENCE).
It reads only pids, ranks, counts and the Verifier's verdicts from the observation. It never
looks at passage text, so text inside a passage cannot steer it (contract section 9).

CorroboratingPolicy (v2, contract section 5 amended 2026-12-17) runs with Verifier v2:
  1. bm25_search and dense_search on the question (k=10).
  2. Read up to 3 passages found by both, best fused (RRF) rank first; if none are shared,
     read the top 3 of the RRF fusion of the two lists.
  3. Propose if Verifier v2 reports support.
  4. Otherwise one keyword rewrite (drift guard unchanged) and the same round with it.
  5. Abstain.
Like RulePolicy it reads only pids, ranks and verdicts, never passage text.

ClaudePolicy is a placeholder for the optional LLM policy (contract section 5).
"""

from __future__ import annotations

import os
import re

from arl.fusion import rrf
from arl.scout.types import Decision, Observation
from arl.text import content_tokens

SEARCH_ORDER = ("bm25_search", "dense_search", "hybrid_search")
READ_TOP = 3
SEARCH_K = 10


def keyword_rewrite(question: str) -> str:
    """The question's content tokens, deduplicated, in the order they appear."""
    out: list[str] = []
    for word in re.findall(r"\w+", question.lower()):
        for token in sorted(content_tokens(word)):
            if token not in out:
                out.append(token)
    return " ".join(out)


class RulePolicy:
    """Deterministic search, read, rewrite, abstain. Makes no LLM calls."""

    name = "RulePolicy"
    llm_calls = 0

    def __init__(self) -> None:
        self._rewrite_tried = False

    def decide(self, obs: Observation) -> Decision:
        if obs.supported:
            return Decision("propose", note=f"Verifier support for {obs.supported}")
        unread = [pid for pid, _ in obs.results[:READ_TOP] if pid not in obs.read]
        if unread:
            return Decision("read", tool="read_passage", args={"pids": unread})
        searched = set(obs.searched)
        for tool in SEARCH_ORDER:
            if (tool, obs.question) not in searched:
                return self._search(tool, obs.question, obs)
        if not self._rewrite_tried:
            self._rewrite_tried = True
            return Decision("rewrite", args={"query": keyword_rewrite(obs.question)})
        for tool in SEARCH_ORDER:
            if (tool, obs.query) not in searched:
                return self._search(tool, obs.query, obs)
        return Decision("abstain", note="all retrievers tried with the question and a rewrite")

    @staticmethod
    def _search(tool: str, query: str, obs: Observation) -> Decision:
        kind = "search" if not obs.searched or obs.searched[-1][0] == tool else "switch_retriever"
        return Decision(kind, tool=tool, args={"query": query, "k": SEARCH_K})


CORROBORATE_TOOLS = ("bm25_search", "dense_search")
CORROBORATE_K = 10
CORROBORATE_READ = 3
RRF_K = 60


def corroboration_candidates(
    lists: list[list[str]], n: int = CORROBORATE_READ, k: int = RRF_K
) -> list[str]:
    """Pids in every list, best fused (RRF) rank first; if none, the fused top n."""
    fused = [pid for pid, _ in rrf(lists, k=k)]
    shared = set(lists[0]).intersection(*lists[1:]) if lists else set()
    pool = [pid for pid in fused if pid in shared] or fused
    return pool[:n]


class CorroboratingPolicy:
    """v2: two retrievers, read what they agree on, rewrite once, abstain. No LLM calls.

    Use with run_scout(..., verifier="v2"); with the v1 Verifier it would stop on lexical
    support alone.
    """

    name = "CorroboratingPolicy"
    llm_calls = 0
    verifier = "v2"

    def __init__(self) -> None:
        self._lists: dict[tuple[str, str], list[str]] = {}
        self._rewrite_tried = False

    def _remember(self, obs: Observation) -> None:
        """obs.results always belong to the latest search; keep each list by (tool, query)."""
        if obs.searched and obs.searched[-1] not in self._lists:
            self._lists[obs.searched[-1]] = [pid for pid, _ in obs.results]

    def decide(self, obs: Observation) -> Decision:
        self._remember(obs)
        if obs.supported:
            return Decision("propose", note=f"Verifier v2 support for {obs.supported}")
        query = obs.query
        searched = set(obs.searched)
        for tool in CORROBORATE_TOOLS:
            if (tool, query) not in searched:
                kind = "search" if tool == CORROBORATE_TOOLS[0] else "switch_retriever"
                return Decision(kind, tool=tool, args={"query": query, "k": CORROBORATE_K})
        lists = [self._lists.get((tool, query), []) for tool in CORROBORATE_TOOLS]
        unread = [pid for pid in corroboration_candidates(lists) if pid not in obs.read]
        if unread:
            return Decision("read", tool="read_passage", args={"pids": unread})
        if not self._rewrite_tried:
            self._rewrite_tried = True
            return Decision("rewrite", args={"query": keyword_rewrite(obs.question)})
        return Decision(
            "abstain", note="bm25 and dense tried with the question and the rewrite round"
        )


class MissingAPIKeyError(RuntimeError):
    """ClaudePolicy needs ANTHROPIC_API_KEY in the environment or .env."""


class ClaudePolicy:
    """Optional LLM policy (stretch goal). Not implemented in v1.

    When built, it must receive passages inside delimiters marked untrusted, go through
    arl.llm.LLMClient (cache + call cap), stay within Budget.for_claude(), and send every
    tool request through the dispatcher.
    """

    name = "ClaudePolicy"

    def __init__(self) -> None:
        from dotenv import load_dotenv

        from arl.config import PROJECT_ROOT

        load_dotenv(PROJECT_ROOT / ".env")  # same source as arl.llm; the key is never printed
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise MissingAPIKeyError(
                "ClaudePolicy needs ANTHROPIC_API_KEY (set it in .env); "
                "use RulePolicy for offline runs"
            )
        self.llm_calls = 0

    def decide(self, obs: Observation) -> Decision:
        raise NotImplementedError("ClaudePolicy is a stretch goal and is not built in v1")

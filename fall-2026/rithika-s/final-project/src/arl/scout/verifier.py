"""The Verifier: the only component that can grant EVIDENCE_SUFFICIENT (contract section 8).

It is deliberately small and isolated. It imports only arl.text, never a policy, the loop,
a model client or any relevance-label loader, and it never calls a model. Inside the loop
it judges evidence by lexical support alone:

    a passage supports a question if it contains at least 60% of the question's content
    tokens (arl.text.content_tokens).

Verifier v2 (contract section 8, amended 2026-12-17) adds corroboration: lexical support
AND the evidence ledger shows the passage in the top 10 of at least 2 different
retrievers. It reads only ledger entries (pid, retriever, rank) and passage text. The v1
functions above verify_v2 are unchanged.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Protocol

from arl.text import content_tokens

SUPPORT_THRESHOLD = 0.6
_EPS = 1e-9  # so 3/5 >= 0.6 holds whatever the float rounding


def support_fraction(question: str, passage: str) -> float:
    """Share of the question's content tokens that appear in the passage (0.0 if none)."""
    q = content_tokens(question)
    if not q:
        return 0.0
    return len(q & content_tokens(passage)) / len(q)


def lexical_support(question: str, passage: str, threshold: float = SUPPORT_THRESHOLD) -> bool:
    """True if the passage holds at least `threshold` of the question's content tokens.

    A question with no content tokens is never supported (there is nothing to check).
    """
    if not content_tokens(question):
        return False
    return support_fraction(question, passage) + _EPS >= threshold


def verify(
    question: str, ledger_passages: Iterable[str], threshold: float = SUPPORT_THRESHOLD
) -> bool:
    """True if at least one passage read so far supports the question."""
    return any(lexical_support(question, p, threshold) for p in ledger_passages)


def supported_pids(
    question: str, read: dict[str, str], threshold: float = SUPPORT_THRESHOLD, limit: int = 3
) -> list[str]:
    """Up to `limit` supporting pids, highest support first, then in reading order."""
    order = {pid: i for i, pid in enumerate(read)}
    ok = [pid for pid, text in read.items() if lexical_support(question, text, threshold)]
    ok.sort(key=lambda pid: (-support_fraction(question, read[pid]), order[pid]))
    return ok[:limit]


# --- Verifier v2: lexical support + corroboration by two retrievers ------------------------

CORROBORATION_MIN_RETRIEVERS = 2
CORROBORATION_TOP_K = 10
FUSED_LABEL_PREFIX = "hybrid"  # built from the other retrievers, so not a separate witness
RRF_K = 60


class LedgerLike(Protocol):
    """The only ledger fields the Verifier reads (arl.scout.state.LedgerEntry fits)."""

    pid: str
    retriever: str
    rank: int


def _independent(entry: LedgerLike, top_k: int) -> bool:
    """An entry counts as a witness: a real search rank within top_k, not a fused list."""
    return 1 <= entry.rank <= top_k and not entry.retriever.startswith(FUSED_LABEL_PREFIX)


def corroborating_retrievers(
    pid: str, ledger: Iterable[LedgerLike], top_k: int = CORROBORATION_TOP_K
) -> set[str]:
    """Retrievers that ranked `pid` in their top_k, according to the ledger."""
    return {e.retriever for e in ledger if e.pid == pid and _independent(e, top_k)}


def supports_v2(
    question: str,
    pid: str,
    text: str,
    ledger: Iterable[LedgerLike],
    threshold: float = SUPPORT_THRESHOLD,
    min_retrievers: int = CORROBORATION_MIN_RETRIEVERS,
    top_k: int = CORROBORATION_TOP_K,
) -> bool:
    """Lexical support AND at least `min_retrievers` different retrievers in the ledger."""
    return lexical_support(question, text, threshold) and (
        len(corroborating_retrievers(pid, ledger, top_k)) >= min_retrievers
    )


def verify_v2(
    question: str,
    ledger: Iterable[LedgerLike],
    passages: dict[str, str],
    threshold: float = SUPPORT_THRESHOLD,
    min_retrievers: int = CORROBORATION_MIN_RETRIEVERS,
    top_k: int = CORROBORATION_TOP_K,
) -> bool:
    """True if at least one passage read so far passes the v2 rule.

    `passages` are the passages read (pid -> text); `ledger` the evidence ledger.
    """
    entries = list(ledger)
    return any(
        supports_v2(question, pid, text, entries, threshold, min_retrievers, top_k)
        for pid, text in passages.items()
    )


def fused_score(pid: str, ledger: Iterable[LedgerLike], k: int = RRF_K) -> float:
    """RRF over each independent retriever's best rank for `pid` in the ledger."""
    best: dict[str, int] = {}
    for e in ledger:
        if e.pid == pid and _independent(e, 10**9):
            best[e.retriever] = min(e.rank, best.get(e.retriever, e.rank))
    return sum(1.0 / (k + r) for r in best.values())


def supported_pids_v2(
    question: str,
    ledger: Iterable[LedgerLike],
    passages: dict[str, str],
    threshold: float = SUPPORT_THRESHOLD,
    limit: int = 3,
    min_retrievers: int = CORROBORATION_MIN_RETRIEVERS,
    top_k: int = CORROBORATION_TOP_K,
) -> list[str]:
    """Up to `limit` pids passing the v2 rule, best fused rank first, ties by pid."""
    entries = list(ledger)
    ok = [
        pid
        for pid, text in passages.items()
        if supports_v2(question, pid, text, entries, threshold, min_retrievers, top_k)
    ]
    ok.sort(key=lambda pid: (-fused_score(pid, entries), pid))
    return ok[:limit]

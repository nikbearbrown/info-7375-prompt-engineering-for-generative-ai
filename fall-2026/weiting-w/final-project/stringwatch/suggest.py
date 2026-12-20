"""Fix suggesters and the verifier (CONTRACT.md sections 4 and 7).

A suggester proposes; the verifier decides. `verify_fix` is the only place a
suggested name can become a `fix` in a finding, and it accepts a name only if the
project's index defines it for that kind.
"""

from __future__ import annotations

from .index import Index

MAX_EDITS = 2


def distance(a: str, b: str) -> int:
    """Case-insensitive edit distance where swapping two adjacent letters costs 1."""
    a, b = a.casefold(), b.casefold()
    prev2: list[int] = []
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                cur[j] = min(cur[j], prev2[j - 2] + 1)
        prev2, prev = prev, cur
    return prev[len(b)]


def suggest_rule(kind: str, name: str, index: Index) -> str | None:
    """The single closest defined name within MAX_EDITS, or None on a tie or no match."""
    scored = sorted((distance(name, cand), cand) for cand in index.names[kind])
    scored = [(d, c) for d, c in scored if d <= MAX_EDITS]
    if not scored:
        return None
    best = scored[0][0]
    winners = [c for d, c in scored if d == best]
    return winners[0] if len(winners) == 1 else None


def verify_fix(kind: str, fix: str | None, index: Index) -> tuple[str | None, str | None]:
    """Return (accepted_fix, rejection_reason). The model never decides a name exists."""
    if fix is None:
        return None, None
    if not isinstance(fix, str) or not index.defines(kind, fix):
        return None, f"suggested fix {fix!r} is not a defined {kind} in this project"
    return fix, None

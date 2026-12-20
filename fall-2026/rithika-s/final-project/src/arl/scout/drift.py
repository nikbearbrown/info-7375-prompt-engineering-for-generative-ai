"""Drift guard for query rewrites (contract section 10).

A rewrite is accepted only if it keeps at least 50% of the question's content tokens and
adds at most 4 new content tokens. This stops a rewrite from wandering off the question
(for example, replacing it with words from a guessed answer).
"""

from __future__ import annotations

from dataclasses import dataclass

from arl.text import content_tokens

DRIFT_MIN_KEEP = 0.5
DRIFT_MAX_NEW = 4


@dataclass(frozen=True)
class DriftResult:
    """Verdict on one rewrite, with the numbers behind it."""

    accepted: bool
    kept_fraction: float
    new_tokens: list[str]
    reason: str


def check_rewrite(question: str, rewrite: str) -> DriftResult:
    """Apply the drift guard to `rewrite` of `question`."""
    q = content_tokens(question)
    r = content_tokens(rewrite)
    kept = len(q & r)
    new = sorted(r - q)
    kept_fraction = kept / len(q) if q else 0.0
    keeps_enough = bool(q) and 2 * kept >= len(q)  # integer form of kept/len(q) >= 0.5
    adds_few = len(new) <= DRIFT_MAX_NEW
    if keeps_enough and adds_few:
        reason = f"accepted: kept {kept}/{len(q)}, {len(new)} new"
    else:
        parts = []
        if not keeps_enough:
            parts.append(f"kept {kept}/{len(q)} < {DRIFT_MIN_KEEP:.0%}")
        if not adds_few:
            parts.append(f"{len(new)} new tokens > {DRIFT_MAX_NEW}")
        reason = "drift: " + "; ".join(parts)
    return DriftResult(keeps_enough and adds_few, kept_fraction, new, reason)

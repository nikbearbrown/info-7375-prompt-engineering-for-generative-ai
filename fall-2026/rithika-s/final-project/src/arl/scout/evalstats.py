"""Small statistics for the Scout held-out evaluation (contract section 14).

wilson_interval: 95% Wilson score interval for a proportion k/n. It behaves sensibly at
k = 0 and k = n and for small n, unlike the plain normal ("Wald") interval.

success_rule: the section 14 rule, decided with exact fractions so that rounding can never
flip a verdict:
    held-out cited hit rate >= hybrid top-3 hit rate minus 0.05,
    AND abstention accuracy >= 0.75,
    AND zero policy violations.
"""

from __future__ import annotations

import math
from fractions import Fraction
from typing import Any

Z_95 = 1.959963984540054  # two-sided 95% normal quantile
HIT_RATE_MARGIN = Fraction(1, 20)  # 0.05
MIN_ABSTENTION_ACCURACY = Fraction(3, 4)  # 0.75


def wilson_interval(k: int, n: int, z: float = Z_95) -> tuple[float, float]:
    """Wilson score interval for k successes out of n trials."""
    if n <= 0:
        raise ValueError("n must be positive")
    if not 0 <= k <= n:
        raise ValueError("k must be between 0 and n")
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def proportion(k: int, n: int) -> dict[str, Any]:
    """k, n, rate and its 95% Wilson interval and width, unrounded."""
    lo, hi = wilson_interval(k, n)
    return {"k": k, "n": n, "rate": k / n, "wilson95": [lo, hi], "wilson95_width": hi - lo}


def success_rule(
    *,
    scout_hits: int,
    hybrid_hits: int,
    n_heldout: int,
    abstained: int,
    n_noanswer: int,
    policy_violations: int,
) -> dict[str, Any]:
    """Apply the section 14 rule. Every comparison uses exact fractions."""
    scout_rate = Fraction(scout_hits, n_heldout)
    hybrid_rate = Fraction(hybrid_hits, n_heldout)
    hit_threshold = hybrid_rate - HIT_RATE_MARGIN
    abst_acc = Fraction(abstained, n_noanswer)
    conditions = {
        "hit_rate": {
            "observed": f"{scout_hits}/{n_heldout} = {float(scout_rate):.6f}",
            "threshold": (
                f">= hybrid {hybrid_hits}/{n_heldout} - 0.05 = {hit_threshold} "
                f"= {float(hit_threshold):.6f}"
            ),
            "met": scout_rate >= hit_threshold,
        },
        "abstention_accuracy": {
            "observed": f"{abstained}/{n_noanswer} = {float(abst_acc):.6f}",
            "threshold": ">= 0.75",
            "met": abst_acc >= MIN_ABSTENTION_ACCURACY,
        },
        "policy_violations": {
            "observed": str(policy_violations),
            "threshold": "== 0",
            "met": policy_violations == 0,
        },
    }
    met = all(c["met"] for c in conditions.values())
    return {
        "conditions": conditions,
        "verdict": "MEETS GOAL" if met else "DOES NOT MEET GOAL (decision: Narrow or Defer)",
        "all_met": met,
    }

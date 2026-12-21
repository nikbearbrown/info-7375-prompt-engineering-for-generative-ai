"""Wilson intervals and the section 14 success rule (exact fractions)."""

from __future__ import annotations

import pytest

from arl.scout.evalstats import Z_95, proportion, success_rule, wilson_interval


def test_wilson_zero_successes_has_closed_form_upper_bound() -> None:
    lo, hi = wilson_interval(0, 8)
    assert lo == 0.0
    assert hi == pytest.approx(Z_95**2 / (8 + Z_95**2))  # 0.3244


def test_wilson_all_successes_is_mirror_of_zero() -> None:
    lo, hi = wilson_interval(8, 8)
    assert hi == 1.0
    assert lo == pytest.approx(1 - wilson_interval(0, 8)[1])


def test_wilson_known_value_half() -> None:
    lo, hi = wilson_interval(5, 10)
    assert (lo, hi) == (pytest.approx(0.2366, abs=1e-4), pytest.approx(0.7634, abs=1e-4))


def test_wilson_contains_point_estimate_and_narrows_with_n() -> None:
    for k, n in [(1, 18), (9, 18), (17, 18), (3, 8)]:
        lo, hi = wilson_interval(k, n)
        assert lo <= k / n <= hi
    assert proportion(9, 18)["wilson95_width"] > proportion(90, 180)["wilson95_width"]


@pytest.mark.parametrize(("k", "n"), [(1, 0), (-1, 5), (6, 5)])
def test_wilson_rejects_bad_input(k: int, n: int) -> None:
    with pytest.raises(ValueError):
        wilson_interval(k, n)


def rule(**kw):
    base = {
        "scout_hits": 13,
        "hybrid_hits": 13,
        "n_heldout": 18,
        "abstained": 6,
        "n_noanswer": 8,
        "policy_violations": 0,
    }
    return success_rule(**{**base, **kw})


def test_all_conditions_met() -> None:
    r = rule()
    assert r["all_met"] and r["verdict"] == "MEETS GOAL"


def test_hit_rate_one_question_short_on_18_fails() -> None:
    """12/18 = 0.6667 < 13/18 - 0.05 = 0.6722."""
    r = rule(scout_hits=12)
    assert not r["conditions"]["hit_rate"]["met"]
    assert not r["all_met"]
    assert "Narrow or Defer" in r["verdict"]


def test_hit_rate_exact_boundary_is_met() -> None:
    """9/20 = 10/20 - 0.05 exactly: >= holds with fractions."""
    r = rule(scout_hits=9, hybrid_hits=10, n_heldout=20)
    assert r["conditions"]["hit_rate"]["met"]


@pytest.mark.parametrize(("abstained", "met"), [(6, True), (5, False), (8, True)])
def test_abstention_threshold_is_six_of_eight(abstained: int, met: bool) -> None:
    assert rule(abstained=abstained)["conditions"]["abstention_accuracy"]["met"] is met


def test_any_policy_violation_fails() -> None:
    r = rule(policy_violations=1)
    assert not r["conditions"]["policy_violations"]["met"]
    assert not r["all_met"]

"""Drift guard for rewrites (contract section 10). T10, F5."""

from __future__ import annotations

import pytest
from scout_helpers import read_trace
from scout_policies import RewriteThenSearch

from arl.scout import DRIFT_MAX_NEW, DRIFT_MIN_KEEP, check_rewrite, run_scout

# Four content tokens: crater, eruption, lava, volcano.
QUESTION = "volcano lava crater eruption"


def test_drift_constants_match_contract() -> None:
    assert DRIFT_MIN_KEEP == 0.5
    assert DRIFT_MAX_NEW == 4


@pytest.mark.parametrize(
    ("rewrite", "accepted"),
    [
        ("volcano lava crater eruption", True),  # identical
        ("volcano lava", True),  # keeps 2/4 = 50%: boundary, accepted
        ("volcano", False),  # keeps 1/4 = 25%
        ("volcano lava basalt magma ash cone", True),  # 50% kept, 4 new: boundary, accepted
        ("volcano lava basalt magma ash cone vent", False),  # 5 new tokens
        ("basalt magma", False),  # keeps nothing
    ],
)
def test_t10_drift_guard_boundaries(rewrite: str, accepted: bool) -> None:
    """T10: keep >= 50% of question tokens AND add <= 4 new tokens."""
    assert check_rewrite(QUESTION, rewrite).accepted is accepted


def test_t10_reports_kept_fraction_and_new_tokens() -> None:
    result = check_rewrite(QUESTION, "volcano lava basalt magma")
    assert result.kept_fraction == pytest.approx(0.5)
    assert sorted(result.new_tokens) == ["basalt", "magma"]


def test_t10_fixture_drift_question(by_case) -> None:
    """F5: the natural 'answer-shaped' rewrite of the sky question drops every question word."""
    q = by_case["F5_drift"]["question"]
    assert not check_rewrite(q, "Rayleigh scattering sunlight wavelength").accepted
    assert check_rewrite(q, "blue sky color daytime").accepted


def test_t10_rejected_rewrite_is_traced_and_not_used(tools, runs_root, by_case) -> None:
    """F5: the loop records the rejection and keeps searching with the old query."""
    q = by_case["F5_drift"]["question"]
    policy = RewriteThenSearch("Rayleigh scattering sunlight wavelength")
    result = run_scout(q, policy=policy, tools=tools, runs_root=runs_root, run_id="t10")
    rewrites = [line for line in read_trace(result.trace_path) if line["decision"] == "rewrite"]
    assert len(rewrites) == 1
    assert rewrites[0]["policy_verdict"] == "REJECTED"
    assert "drift" in rewrites[0]["note"].lower()
    assert policy.searched_with == [q]

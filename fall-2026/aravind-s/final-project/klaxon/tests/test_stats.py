"""The statistics on saved runs (klaxon.stats, week 9, item 3): each formula on hand-worked cases, then week 8's suite."""

import math

import pytest

from klaxon import stats
from klaxon.patient.stack import REPO

NAMED, PARTLY, MISSES = "names the cause", "partly", "misses the cause"
SUITE = REPO / "evidence" / "week8" / "2026-11-20T161208Z_suite_claude-opus-5-5_plain-langgraph-multi"


def test_wilson_matches_published_values():
    low, high = stats.wilson(5, 10)
    assert (round(low, 4), round(high, 4)) == (0.2366, 0.7634)
    low, high = stats.wilson(1, 10)
    assert (round(low, 4), round(high, 4)) == (0.0179, 0.4042)
    assert stats.wilson(0, 10) == (0.0, pytest.approx(0.2775, abs=1e-4))


def test_wilson_on_every_trial_a_success_has_a_low_end_under_one():
    low, high = stats.wilson(24, 24)
    assert low == pytest.approx(1 / (1 + stats.Z95**2 / 24)) and round(low, 4) == 0.862 and high == 1.0


def test_wilson_with_no_trials_or_too_many_successes():
    assert stats.wilson(0, 0) is None
    with pytest.raises(ValueError):
        stats.wilson(11, 10)
    with pytest.raises(ValueError):
        stats.wilson(-1, 10)


def test_kappa_on_a_textbook_table():
    # 50 items: both yes 20, yes and no 5, no and yes 10, both no 15. Observed 0.7, chance 0.5: kappa 0.4.
    pairs = [("y", "y")] * 20 + [("y", "n")] * 5 + [("n", "y")] * 10 + [("n", "n")] * 15
    assert stats.kappa(pairs) == pytest.approx(0.4)


def test_kappa_on_week_8s_marginals_worked_by_hand():
    # The rule against his 24 labels: 11 both name it, 2 both partly, 9 rule partly where he says named, 2 rule
    # names where he says partly. Chance x 576 = 13 x 20 + 11 x 4 = 304; kappa = (13 x 24 - 304) / (576 - 304).
    rule = [(NAMED, NAMED)] * 11 + [(PARTLY, PARTLY)] * 2 + [(PARTLY, NAMED)] * 9 + [(NAMED, PARTLY)] * 2
    assert stats.kappa(rule) == pytest.approx(8 / 272)
    # The judge on 23: 18 both name it, 2 judge partly where he says named, 3 judge names where he says partly.
    judged = [(NAMED, NAMED)] * 18 + [(PARTLY, NAMED)] * 2 + [(NAMED, PARTLY)] * 3
    assert stats.kappa(judged) == pytest.approx(-12 / 103)


def test_kappa_has_no_value_when_chance_agrees_every_time():
    assert stats.kappa([(NAMED, NAMED)] * 6) is None
    assert stats.kappa([]) is None


def test_kappa_at_its_ends():
    assert stats.kappa([(NAMED, NAMED), (PARTLY, PARTLY), (MISSES, MISSES)]) == 1.0
    assert stats.kappa([(NAMED, PARTLY)] * 4) == 0.0  # one verdict each, never the same: chance 0, observed 0
    assert stats.kappa([(NAMED, PARTLY), (PARTLY, NAMED)]) == pytest.approx(-1.0)


def test_percentile_interpolates_between_ranks():
    values = [1.0, 2.0, 3.0, 4.0]
    assert stats.percentile(values, 0.0) == 1.0
    assert stats.percentile(values, 1.0) == 4.0
    assert stats.percentile(values, 0.5) == 2.5
    assert stats.percentile(values, 0.25) == pytest.approx(1.75)
    with pytest.raises(ValueError):
        stats.percentile([], 0.5)


MIXED = [("a", "a")] * 6 + [("a", "b")] * 2 + [("b", "b")] * 3 + [("b", "a")] * 1


def test_bootstrap_is_repeatable_and_brackets_the_estimate():
    first = stats.bootstrap_kappa(MIXED, resamples=500, seed=11)
    assert first == stats.bootstrap_kappa(MIXED, resamples=500, seed=11)
    assert first["resamples"] == 500 and first["without_value"] == 0
    assert first["low"] < stats.kappa(MIXED) < first["high"]
    assert (round(first["low"], 4), round(first["high"], 4)) == (-0.0984, 0.9208)


def test_bootstrap_counts_the_draws_with_no_kappa():
    same = stats.bootstrap_kappa([(NAMED, NAMED)] * 6, resamples=300)
    assert same == {"low": None, "high": None, "resamples": 300, "without_value": 300}
    perfect = stats.bootstrap_kappa([(NAMED, NAMED)] * 2 + [(PARTLY, PARTLY)] * 2, resamples=300)
    assert perfect["low"] == perfect["high"] == 1.0
    assert 0 < perfect["without_value"] < 300  # a draw of only one verdict has no kappa
    assert stats.bootstrap_kappa([], resamples=300) == {"low": None, "high": None, "resamples": 300, "without_value": 0}


def test_brier_worked_by_hand():
    assert stats.brier([(0.9, True), (0.3, False)]) == pytest.approx((0.1**2 + 0.3**2) / 2)
    assert stats.brier([(0.8, True), (0.6, False)]) == pytest.approx(0.2)
    assert stats.brier([(1.0, True), (0.0, False)]) == 0.0
    assert stats.brier([]) is None


def test_bands_put_each_edge_in_the_band_above():
    found = stats.bands([(0.55, True), (0.6, False), (0.85, True), (0.9, True), (1.0, False)])
    assert [band["band"] for band in found] == [
        "below 0.6",
        "0.6 up to 0.7",
        "0.7 up to 0.8",
        "0.8 up to 0.9",
        "0.9 and above",
    ]
    assert [band["runs"] for band in found] == [1, 1, 0, 1, 2]
    assert [band["right"] for band in found] == [1, 0, 0, 1, 1]
    assert found[4]["mean_confidence"] == pytest.approx(0.95) and found[2]["mean_confidence"] is None


def row(case="duplicate-delivery", loop_kind="plain", seed=7, verdict=NAMED, judge=NAMED, aravind=None, **more):
    found = {
        "case": case,
        "loop_kind": loop_kind,
        "seed": seed,
        "model": "claude-opus-5-5",
        "mode": "evaluation",
        "not_run": None,
        "diagnosed": True,
        "verdict": verdict,
        "judge": judge,
        "aravind": aravind,
        "confidence": 0.8,
    }
    found |= more
    found["graders_disagree"] = found["verdict"] is not None and found["judge"] != found["verdict"]
    return found


def test_drawn_at_random_is_neither_a_disagreement_nor_a_case_always_picked():
    assert stats.drawn_at_random(row())
    assert not stats.drawn_at_random(row(judge=PARTLY))
    assert not stats.drawn_at_random(row(case="false-alarm"))
    assert not stats.drawn_at_random(row(case="missing-deploys"))


def test_agreement_splits_the_draws_and_leaves_out_no_verdict():
    rows = [
        row(seed=7, aravind=NAMED),  # drawn: all agree
        row(seed=8, aravind=PARTLY),  # drawn: both graders say named, he says partly
        row(case="false-alarm", verdict=PARTLY, judge="no verdict", aravind=PARTLY),  # picked
        row(seed=9),  # not labeled: left out
        row(seed=10, aravind=NAMED, not_run="crashed"),  # did not run: left out
    ]
    found = {(item["grader"], item["labels"]): item for item in stats.agreement(rows)}
    assert found[("rule", "drawn at random")] | {"kappa_interval": None} == {
        "grader": "rule",
        "labels": "drawn at random",
        "labeled": 2,
        "compared": 2,
        "no_verdict": 0,
        "agree": 1,
        "agree_interval": stats.wilson(1, 2),
        "kappa": 0.0,
        "kappa_interval": None,
    }
    assert found[("rule", "all labeled")]["agree"] == 2 and found[("rule", "all labeled")]["compared"] == 3
    judge_all = found[("judge", "all labeled")]
    assert (judge_all["labeled"], judge_all["compared"], judge_all["no_verdict"], judge_all["agree"]) == (3, 2, 1, 1)


def test_passed_all_needs_every_seed_named_and_settled():
    assert stats._passed_all([NAMED, NAMED, NAMED]) is True
    assert stats._passed_all([NAMED, PARTLY, None]) is False
    assert stats._passed_all([NAMED, None]) is None
    assert stats._passed_all([NAMED, "no diagnosis"]) is False


def test_loops_count_settled_runs_only():
    rows = [
        row(seed=7, confidence=0.9),
        row(seed=8, confidence=0.6),
        row(seed=9, verdict=PARTLY, judge=NAMED, confidence=0.5),  # graders differ, not labeled: not settled
        row(case="poison-message", seed=7, verdict=PARTLY, judge=PARTLY, confidence=0.7),
        row(case="poison-message", seed=8, aravind=PARTLY, confidence=0.4),  # his label settles it: partly
        row(loop_kind="langgraph", seed=7, not_run="model_error"),
    ]
    plain, langgraph = stats.loops(rows)
    assert (plain["loop_kind"], langgraph["loop_kind"]) == ("plain", "langgraph")
    assert (plain["ran"], plain["settled"], plain["unsettled"], plain["named"]) == (5, 4, 1, 2)
    assert plain["named_interval"] == stats.wilson(2, 4)
    assert plain["cases"] == {"duplicate-delivery": None, "poison-message": False}
    assert (plain["passed_all"], plain["cases_settled"], plain["seeds_per_case"]) == (0, 1, [2, 3])
    assert plain["with_confidence"] == 4
    assert plain["brier"] == pytest.approx((0.1**2 + 0.4**2 + 0.7**2 + 0.4**2) / 4)
    assert (langgraph["runs"], langgraph["ran"], langgraph["named_interval"]) == (1, 0, None)


def test_a_confidence_outside_zero_to_one_is_not_a_point():
    assert stats._confidence({"confidence": 0.7}) == 0.7
    for bad in (None, True, "0.7", 1.2, -0.1, math.nan):
        assert stats._confidence({"confidence": bad}) is None


def test_week_8s_suite():
    found = stats.report([SUITE], show_judge=True)
    assert found["runs"] == 72 and found["judge_held_back"] == 0
    agree = {(item["grader"], item["labels"]): item for item in found["agreement"]}
    drawn = agree[("rule", "drawn at random")]
    assert (drawn["labeled"], drawn["agree"], drawn["kappa"]) == (6, 6, None)
    assert drawn["kappa_interval"]["without_value"] == stats.BOOTSTRAP_RESAMPLES
    rule = agree[("rule", "all labeled")]
    assert (rule["labeled"], rule["compared"], rule["agree"]) == (24, 24, 13)
    assert rule["kappa"] == pytest.approx(8 / 272)
    judged = agree[("judge", "all labeled")]
    assert (judged["compared"], judged["no_verdict"], judged["agree"]) == (23, 1, 18)
    assert judged["kappa"] == pytest.approx(-12 / 103)
    by_loop = {item["loop_kind"]: item for item in found["loops"]}
    assert {kind: (item["named"], item["settled"]) for kind, item in by_loop.items()} == {
        "plain": (24, 24),
        "langgraph": (21, 24),
        "multi": (21, 24),
    }
    assert {kind: (item["passed_all"], item["cases_settled"]) for kind, item in by_loop.items()} == {
        "plain": (8, 8),
        "langgraph": (6, 8),
        "multi": (7, 8),
    }
    assert by_loop["multi"]["cases"]["missing-deploys"] is False


def test_week_8s_suite_holds_the_judge_back_by_default():
    found = stats.report([SUITE])
    assert found["judge_held_back"] > 0
    assert sum(item["unsettled"] for item in found["loops"]) == found["judge_held_back"]


def test_the_command_prints_the_tables(capsys):
    assert stats.main([str(SUITE), "--show-judge"]) == 0
    out = capsys.readouterr().out
    assert "| rule | all labeled (24) | 24 | 13 |" in out
    assert "| claude-opus-5-5 | evaluation, version 2 | plain | 24 | 0 | 24 of 24 | 86.2% to 100.0% | 8 of 8" in out
    assert "- multi (evaluation, version 2): missing-deploys, not every seed named it" in out


from agent.checks import check_report, recompute_diff, location_verbatim, liveness_plan


def test_planted_error_99_vs_42_is_caught():
    # CONSTRUCTED: the report says 99 new, the trace supports 42
    mismatches = check_report({"new": 99, "keep": 22}, {"new": 42, "keep": 22})
    assert mismatches == [("new", 99, 42)]


def test_matching_report_has_no_mismatches():
    assert check_report({"new": 42, "keep": 22}, {"new": 42, "keep": 22}) == []


def test_recompute_diff_normalizes_int_and_string_ids():
    d = recompute_diff({"1", "2", "3"}, {2, 3, 4})
    assert d["new"] == {"4"} and d["gone"] == {"1"}


def test_location_supported_only_by_verbatim_text():
    assert location_verbatim("San Francisco, CA", 2)["supported"] is True
    assert location_verbatim("SF", 2)["supported"] is False
    assert location_verbatim("Seattle, WA", 0)["supported"] is True


def test_liveness_batch_runs_only_if_it_fits():
    assert liveness_plan(3, 2) == "skip_budget"
    assert liveness_plan(3, 3) == "run"
    assert liveness_plan(0, 5) == "nothing_to_check"

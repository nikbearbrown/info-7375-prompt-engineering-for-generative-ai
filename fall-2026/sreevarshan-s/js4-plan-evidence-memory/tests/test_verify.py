import ast
import json
from pathlib import Path

import pytest

from js4 import verify as v
from js4.verify import plant_error, verify_claims, write_report


def results():
    rows = [("spotify", "a", "Data Engineer", "live"), ("spotify", "b", "Senior ML Engineer", "live"),
            ("stripe", "1", "Data Scientist", "gone"), ("databricks", "2", "Staff Engineer", "live"),
            ("stripe", "3", "ML Engineer", "gone"), ("stripe", "4", "Analytics Engineer", "error")]
    return {"run": {}, "results": [{"board": b, "id": i, "title": t, "status": s} for b, i, t, s in rows]}


def good_summary():
    return {"run_label": "run_1", "total_postings": 6, "live_count": 3, "gone_count": 2,
            "top_5_by_score": [{"board": "spotify", "id": "a", "title": "Data Engineer", "score": 100},
                               {"board": "spotify", "id": "b", "title": "Senior ML Engineer", "score": 100},
                               {"board": "databricks", "id": "2", "title": "Staff Engineer", "score": 60}],
            "seniority_flags": {}, "generated_at": "x"}


@pytest.fixture
def files(tmp_path):
    def make(summary=None, trace=None):
        s = tmp_path / "summary.json"
        s.write_text(json.dumps(summary or good_summary()))
        l = tmp_path / "liveness_results.json"
        l.write_text(json.dumps(results()))
        t = tmp_path / "trace.jsonl"
        lines = trace if trace is not None else [{"action": "start"},
                                                 {"action": "write_summary", "run_label": "run_1"}]
        t.write_text("".join(json.dumps(a) + "\n" for a in lines))
        return s, l, t
    return make


def by_claim(report, prefix):
    return next(c for c in report if c["claim"].startswith(prefix))


def test_correct_summary_passes_every_check(files):
    report = verify_claims(*files())
    assert [c["result"] for c in report] == ["pass"] * 4


def test_planted_error_is_caught(files, tmp_path):
    s, l, t = files()
    planted = plant_error(s, tmp_path / "summary_with_error.json")
    assert planted["live_count"] == 13
    assert planted["PLANTED_ERROR"]["original_value"] == 3
    report = verify_claims(tmp_path / "summary_with_error.json", l, t)
    c = by_claim(report, "live_count")
    assert (c["result"], c["expected"], c["actual"]) == ("fail", 3, 13)
    # the planted error is the only failure
    assert [x["result"] for x in report].count("fail") == 1


def test_planted_error_caught_without_its_label(files, tmp_path):
    """verify must find the error from the numbers, not by reading the PLANTED_ERROR label."""
    s, l, t = files()
    planted = plant_error(s, tmp_path / "p.json")
    del planted["PLANTED_ERROR"]
    (tmp_path / "p.json").write_text(json.dumps(planted))
    assert by_claim(verify_claims(tmp_path / "p.json", l, t), "live_count")["result"] == "fail"


def test_plant_error_does_not_touch_the_clean_summary(files, tmp_path):
    s, _, _ = files()
    before = s.read_bytes()
    plant_error(s, tmp_path / "p.json")
    assert s.read_bytes() == before


def test_gone_count_mismatch_is_caught(files):
    bad = good_summary()
    bad["gone_count"] = 3      # the error posting is not gone
    c = by_claim(verify_claims(*files(bad)), "gone_count")
    assert (c["result"], c["expected"], c["actual"]) == ("fail", 2, 3)


@pytest.mark.parametrize("entry", [
    {"board": "spotify", "id": "zzz", "title": "Invented Engineer", "score": 100},   # not in liveness
    {"board": "stripe", "id": "1", "title": "Data Scientist", "score": 100},         # gone, not live
    {"board": "stripe", "id": "4", "title": "Analytics Engineer", "score": 100},     # error, not live
    {"board": "spotify", "id": "a", "title": "Data Engineer (edited)", "score": 100},  # title differs
    {"board": "stripe", "id": "a", "title": "Data Engineer", "score": 100},          # wrong board
])
def test_top_5_entry_not_live_in_liveness_fails(files, entry):
    bad = good_summary()
    bad["top_5_by_score"].append(entry)
    c = by_claim(verify_claims(*files(bad)), "every top_5")
    assert c["result"] == "fail"
    assert "3 of 4 live" in c["actual"]


def test_empty_top_5_fails(files):
    bad = good_summary()
    bad["top_5_by_score"] = []
    assert by_claim(verify_claims(*files(bad)), "every top_5")["result"] == "fail"


def test_returns_pass_or_fail_per_check(files):
    report = verify_claims(*files())
    assert len(report) == 4
    for c in report:
        assert set(c) == {"claim", "expected", "actual", "result", "check_type"}
        assert c["result"] in ("pass", "fail")


def test_check_type_is_cross_check_not_self_check(files):
    bad = good_summary()
    bad["live_count"] = 99
    for c in verify_claims(*files(bad)):
        assert c["check_type"] == "cross_check"
        assert c["check_type"] != "self_check"


def test_verify_does_not_reuse_the_generator():
    """A cross check must not import the code that produced the summary."""
    tree = ast.parse(Path(v.__file__).read_text())
    imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imported |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
    assert not {m for m in imported if m.startswith("js4")}


@pytest.mark.parametrize("trace", [[], [{"action": "start"}],
                                   [{"action": "write_summary", "run_label": "run_9"}]])
def test_missing_or_mismatched_trace_fails(files, trace):
    assert by_claim(verify_claims(*files(trace=trace)), "trace")["result"] == "fail"


def test_report_marks_planted_error_caught(files, tmp_path):
    s, l, t = files()
    planted_summary = plant_error(s, tmp_path / "p.json")
    text = write_report(verify_claims(s, l, t), verify_claims(tmp_path / "p.json", l, t), planted_summary,
                        tmp_path / "verification_report.md")
    assert "| planted_error | live_count | 3 | 13 | caught |" in text
    assert (tmp_path / "verification_report.md").read_text() == text


def test_report_marks_planted_error_missed_when_not_caught(files, tmp_path):
    s, l, t = files()
    clean = verify_claims(s, l, t)
    text = write_report(clean, clean, {"PLANTED_ERROR": {"field": "live_count", "original_value": 3,
                                                         "planted_value": 13}}, tmp_path / "r.md")
    assert "| planted_error | live_count | 3 | 13 | missed |" in text

"""CONTRACT_V2 sections 2-3: the read-only log tools and their permission policy."""
import json

import pytest

from citeline.tools_v2 import LogTools, ToolError, MAX_READ, MAX_MATCHES, MAX_CALLS

LOG = [f"10:00:{i:02d}.000 {'api' if i % 2 else 'gateway'}: INFO line {i}" for i in range(1, 61)]
LOG[11] = "10:00:12.000 api: ERROR db query canceled: canceling statement due to statement timeout"
SECRET = "THE-ANSWER-KEY-SECRET"


@pytest.fixture
def incidents(tmp_path):
    d = tmp_path / "incidents" / "dev-99"
    d.mkdir(parents=True)
    (d / "log.txt").write_text("\n".join(LOG) + "\n")
    (d / "answer.json").write_text(json.dumps({"cause": "db_slow", "note": SECRET}))
    (d / "meta.json").write_text(json.dumps({"note": SECRET}))
    return tmp_path / "incidents"


def test_limits_match_the_contract():
    assert (MAX_READ, MAX_MATCHES, MAX_CALLS) == (40, 20, 10)


def test_incident_info_gives_count_and_services_but_no_line_text(incidents):
    info = LogTools(incidents, "dev-99").incident_info()
    assert info["lines"] == 60 and info["services"] == ["api", "gateway"]
    assert "line 1" not in json.dumps(info)


def test_incident_info_marks_nothing_as_seen(incidents):
    t = LogTools(incidents, "dev-99")
    t.incident_info()
    assert t.seen == set()


def test_read_lines_returns_numbered_lines_and_marks_them_seen(incidents):
    t = LogTools(incidents, "dev-99")
    out = t.read_lines(11, 13)
    assert [r["line"] for r in out] == [11, 12, 13]
    assert out[1]["text"] == LOG[11]
    assert t.seen == {11, 12, 13}


def test_read_lines_is_clipped_to_the_log(incidents):
    t = LogTools(incidents, "dev-99")
    assert [r["line"] for r in t.read_lines(58, 70)] == [58, 59, 60]


def test_read_lines_refuses_more_than_40_lines(incidents):
    with pytest.raises(ToolError):
        LogTools(incidents, "dev-99").read_lines(1, 41)


@pytest.mark.parametrize("start,end", [(0, 5), (10, 9), (-3, 2)])
def test_read_lines_refuses_bad_ranges(incidents, start, end):
    with pytest.raises(ToolError):
        LogTools(incidents, "dev-99").read_lines(start, end)


def test_grep_returns_matches_with_line_numbers_and_marks_them_seen(incidents):
    t = LogTools(incidents, "dev-99")
    out = t.grep_log("statement timeout")
    assert out["matches"] == [{"line": 12, "text": LOG[11]}] and out["truncated"] is False
    assert t.seen == {12}


def test_grep_caps_matches_at_20(incidents):
    t = LogTools(incidents, "dev-99")
    out = t.grep_log("INFO")
    assert len(out["matches"]) == 20 and out["truncated"] is True
    assert len(t.seen) == 20


def test_grep_refuses_invalid_and_overlong_patterns(incidents):
    t = LogTools(incidents, "dev-99")
    with pytest.raises(ToolError):
        t.grep_log("([unclosed")
    with pytest.raises(ToolError):
        t.grep_log("a" * 201)


def test_eleventh_call_is_refused(incidents):
    t = LogTools(incidents, "dev-99")
    for _ in range(MAX_CALLS):
        t.incident_info()
    with pytest.raises(ToolError, match="limit"):
        t.read_lines(1, 2)
    assert t.seen == set()


def test_refused_calls_count_toward_the_cap(incidents):
    t = LogTools(incidents, "dev-99")
    for _ in range(MAX_CALLS):
        with pytest.raises(ToolError):
            t.read_lines(5, 1)
    with pytest.raises(ToolError, match="limit"):
        t.incident_info()


@pytest.mark.parametrize("bad", ["../dev-99", "dev-99/../dev-99", "/etc/passwd", "DEV-99", "dev-9", "", "dev-99 "])
def test_bad_incident_ids_are_refused(incidents, bad):
    with pytest.raises(ToolError):
        LogTools(incidents, bad)


def test_missing_incident_is_refused(incidents):
    with pytest.raises(ToolError):
        LogTools(incidents, "dev-98")


def test_answer_key_is_never_reachable_through_the_tools(incidents):
    t = LogTools(incidents, "dev-99")
    seen_text = json.dumps([t.incident_info(), t.read_lines(1, 40), t.read_lines(41, 60), t.grep_log("SECRET|answer|cause")])
    assert SECRET not in seen_text


def test_seen_record_lists_exactly_what_was_returned(incidents):
    t = LogTools(incidents, "dev-99")
    t.read_lines(3, 4)
    t.grep_log("statement timeout")
    with pytest.raises(ToolError):
        t.read_lines(9, 1)
    rec = json.loads(t.seen_record())
    assert rec == {"incident": "dev-99", "calls": 3, "refused": 1, "seen": [3, 4, 12]}

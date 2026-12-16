"""Runner pieces added after the core: model wrapper (with a fake subprocess), data loading, scoring."""
import json
import subprocess
import pytest
from citeline.model import call_claude, ModelError
from citeline.data import load_incidents
from citeline.report import score


class P:
    def __init__(self, stdout, code=0):
        self.stdout, self.returncode, self.stderr = stdout, code, ""


def test_model_returns_result_and_keeps_envelope():
    env = {"result": '{"cause": "db_slow"}', "is_error": False, "num_turns": 1, "permission_denials": []}
    text, meta = call_claude("x", run=lambda *a, **k: P(json.dumps(env)))
    assert text == '{"cause": "db_slow"}' and meta["num_turns"] == 1 and meta["permission_denials"] == []


def test_model_error_is_raised_not_hidden():
    with pytest.raises(ModelError):
        call_claude("x", run=lambda *a, **k: P(json.dumps({"is_error": True, "subtype": "error"}), 1))
    with pytest.raises(ModelError):
        call_claude("x", run=lambda *a, **k: P("not json", 1))

    def slow(*a, **k):
        raise subprocess.TimeoutExpired("claude", 1)
    with pytest.raises(ModelError):
        call_claude("x", run=slow)


def test_load_incidents_by_split(tmp_path):
    for iid, split in [("dev-01", "dev"), ("ho-01", "heldout"), ("abl-01", "heldout")]:
        (tmp_path / iid).mkdir()
        (tmp_path / iid / "log.txt").write_text("a\n")
        (tmp_path / iid / "answer.json").write_text(json.dumps({"cause": "db_slow", "split": split}))
    assert [i["id"] for i in load_incidents(tmp_path, split="heldout")] == ["abl-01", "ho-01"]
    assert [i["id"] for i in load_incidents(tmp_path, ids=["dev-01"])] == ["dev-01"]


def test_score_keeps_the_three_checks_separate():
    keys = {"a": {"cause": "db_slow", "kind": "hard"}, "b": {"cause": "insufficient_evidence", "kind": "ablated"}}
    run = lambda ans, chk: {"answer": {"cause": ans}, "contract_broken": False, "check": chk}   # noqa: E731
    summary = {"stop_reason": "completed", "calls": 3, "review": {},
               "incidents": {"a": [run("db_slow", {"grounding": True, "support": False, "cause": True, "abstention": None, "passed": False}),
                                   run("db_slow", {"grounding": True, "support": True, "cause": True, "abstention": None, "passed": True})],
                             "b": [run("db_slow", {"grounding": True, "support": None, "cause": False, "abstention": False, "passed": False})]}}
    sc = score(summary, keys)
    assert sc["cause_correct"] == {"hits": 2, "of": 2}
    assert sc["citation_support"] == {"hits": 1, "of": 2}
    assert sc["abstention"] == {"hits": 0, "of": 1}
    assert sc["runs_passed"] == {"hits": 1, "of": 3}
    assert sc["support_when_cause_right"] == {"hits": 1, "of": 2}

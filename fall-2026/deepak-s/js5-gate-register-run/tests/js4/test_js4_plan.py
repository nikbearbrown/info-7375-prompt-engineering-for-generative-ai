"""PLAN.md stays checkable: plan_check passes on the committed plan, fails on broken copies, and the
code's Policy grants cover every read and write the plan-graph names. Written by Claude Code
(claude-opus-5-5), 2026-12-06."""
import importlib.util
import json
import re

import pytest

from js4kit import ROOT

spec = importlib.util.spec_from_file_location("plan_check", ROOT / "scripts" / "plan_check.py")
plan_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plan_check)
PLAN = (ROOT / "PLAN.md").read_text(encoding="utf-8")


def graph():
    return json.loads(re.search(r"```json plan-graph\n(.*?)\n```", PLAN, re.S).group(1))


@pytest.fixture
def at_root(monkeypatch):
    monkeypatch.chdir(ROOT)


def test_plan_check_passes_on_the_committed_plan(at_root, capsys):
    assert plan_check.main("PLAN.md") == 0
    out = capsys.readouterr().out
    assert "acyclic" in out and "executable: yes" in out


@pytest.mark.parametrize("old,new,expect", [
    ('"edges": [\n', '"edges": [\n    {"from": "S10", "to": "S1", "hands": "x", "cond": "x"},\n', "CYCLE"),
    ('"S6": {"reads": ["data/postings-R.jsonl",', '"S6": {"reads": ["runs/R/js4/report.json", "data/postings-R.jsonl",',
     "no ancestor step writes"),
    ('"max_requests": 20, "max_seconds": 120, "request_timeout', '"max_requests": 25, "max_seconds": 120, "request_timeout',
     "config files say 20"),
    ('"liveness_retries": 0}', '"liveness_retries": 1}', "config files say 0"),
    ('"S9": {"reads": ["runs/R/js4/claims.jsonl"', '"S9": {"reads": ["secrets/x", "runs/R/js4/claims.jsonl"', "no ancestor"),
])
def test_plan_check_fails_on_broken_copies(at_root, tmp_path, capsys, old, new, expect):
    assert PLAN.count(old) >= 1
    p = tmp_path / "PLAN.md"
    p.write_text(PLAN.replace(old, new, 1))
    assert plan_check.main(str(p)) == 1
    assert expect in capsys.readouterr().out


def test_step_policies_cover_the_plan_graph():
    from jobwatch.js4steps import STEP_POLICY

    g = graph()
    for step, pol in STEP_POLICY.items():
        st = g["steps"][step]
        for r in st["reads"]:
            assert r.split("/")[0] in pol["read_dirs"], (step, r)
        for w in st["writes"]:
            if w.startswith("runs/R/") or w == "state/seen.json":  # run dir via run_id; state via the armed commit
                continue
            assert w in pol["write_dirs"], (step, w)
        for w in pol["write_dirs"]:
            assert w in g["permissions"]["write_dirs"], (step, w)


@pytest.mark.parametrize("name", ["budgets.json", "js4_budgets.json"])
def test_budget_files_carry_a_dated_decision(name):
    doc = json.loads((ROOT / "config" / name).read_text())
    for k in ("decided_by", "decided_on", "decision_ref"):
        assert doc.get(k), k
    assert doc["decided_by"] == "Deepak Kumaran T S"

"""Claim-to-evidence graph checks (Phase F)."""
import copy
import json
import shutil

import pytest

from js5 import evidence_graph as eg
from tests.conftest import REPO


def test_real_graph_has_no_problems_and_expected_counts():
    g = eg.build(REPO)
    assert g["problems"] == []
    assert g["counts"]["unsupported"] == 1 and g["counts"]["inconclusive"] >= 1


def test_intentional_unsupported_example_is_removed_from_final_report():
    g = eg.build(REPO)
    u = next(c for c in g["claims"] if c["id"] == "U1")
    assert u["status"] == "unsupported" and u["intentional_unsupported_example"] and not u["in_final_report"]
    md = eg.render(g)
    final = md.split("## Final report claims")[1].split("## Removed from the final report")[0]
    removed = md.split("## Removed from the final report")[1]
    assert "| U1 |" not in final and "**U1**" in removed


def test_committed_report_is_current():
    if eg.git_commit_tree(REPO, "aa6a603") is None:
        pytest.skip("no readable .git (submission ZIP): C08 is inconclusive there, so the committed report differs")
    g = eg.build(REPO)
    assert (REPO / "EVIDENCE_GRAPH.md").read_text(encoding="utf-8") == eg.render(g)


@pytest.fixture
def sandbox(tmp_path):
    """Copy only the files the claims point at, so links can be broken."""
    data = json.loads((REPO / eg.CLAIMS).read_text())
    for c in data["claims"]:
        for e in c["evidence"]:
            src = REPO / e["file"]
            if e["type"] in ("git_commit",) or not src.exists():
                continue
            dst = tmp_path / e["file"]
            dst.parent.mkdir(parents=True, exist_ok=True)
            if src.is_dir():
                shutil.copytree(src, dst, dirs_exist_ok=True)
            else:
                shutil.copy2(src, dst)
    (tmp_path / "evidence").mkdir(exist_ok=True)
    return tmp_path, data


def write(root, data):
    (root / eg.CLAIMS).write_text(json.dumps(data))


def test_without_git_the_commit_claim_is_inconclusive_not_an_error(sandbox):
    root, data = sandbox
    write(root, data)
    g = eg.build(root)
    assert g["problems"] == []
    assert next(c for c in g["claims"] if c["id"] == "C08")["status"] == "inconclusive"


def test_dangling_file_link_is_reported(sandbox):
    root, data = sandbox
    d = copy.deepcopy(data)
    d["claims"][0]["evidence"][0]["file"] = "output/runs/NOPE/summary.json"
    write(root, d)
    g = eg.build(root)
    assert any("C01" in p and "dangling" in p for p in g["problems"])
    assert g["claims"][0]["status"] == "unsupported"


def test_dangling_record_pointer_and_missing_test_are_reported(sandbox):
    root, data = sandbox
    d = copy.deepcopy(data)
    d["claims"][0]["evidence"][0]["record"] = "/counts/nope"
    d["claims"][2]["evidence"][1]["record"] = "test_that_does_not_exist"
    write(root, d)
    probs = eg.build(root)["problems"]
    assert any(p.startswith("C01") for p in probs) and any(p.startswith("C03") and "no test" in p for p in probs)


def test_wrong_value_is_reported(sandbox):
    root, data = sandbox
    d = copy.deepcopy(data)
    d["claims"][0]["evidence"][1]["expect"] = 50.0
    write(root, d)
    assert any("C01" in p and "expected" in p for p in eg.build(root)["problems"])


def test_claim_without_evidence_must_be_a_labelled_example(sandbox):
    root, data = sandbox
    d = copy.deepcopy(data)
    d["claims"].append({"id": "X1", "claim": "The gate is perfect.", "expected_status": "supported", "evidence": []})
    write(root, d)
    probs = eg.build(root)["problems"]
    assert any("X1" in p and "not labelled" in p for p in probs)


def test_missing_evidence_fields_are_reported(sandbox):
    root, data = sandbox
    d = copy.deepcopy(data)
    del d["claims"][4]["evidence"][0]["observed_at"]
    write(root, d)
    assert any("C05" in p and "observed_at" in p for p in eg.build(root)["problems"])


def test_path_absent_link_breaks_when_the_file_appears(sandbox):
    root, data = sandbox
    (root / "output").mkdir(exist_ok=True)
    (root / "output/approved_shortlist.json").write_text("{}")
    write(root, data)
    assert any("C02" in p for p in eg.build(root)["problems"])


def test_git_reader_sees_the_prediction_commit_before_the_trigger():
    paths = eg.git_commit_tree(REPO, "aa6a603")
    if paths is None:
        pytest.skip("no readable .git here (expected in the submission ZIP)")
    assert "CONTROLLED_FAILURE.md" in paths and "js5/controlled_failure.py" not in paths

"""Evaluation runner and independent skip-rate check (APPROVAL.md 7, 8)."""
import json
import re
from pathlib import Path

import pytest

from js5 import check_skip_report as chk
from js5 import evaluate

REPO = Path(__file__).resolve().parents[1]
CASES = json.loads((REPO / "eval/cases.json").read_text(encoding="utf-8"))
NOW = "2026-12-07T12:00:00Z"


@pytest.fixture(scope="module")
def out(tmp_path_factory):
    d = tmp_path_factory.mktemp("eval")
    assert evaluate.main(["--now", NOW, "--out", str(d)]) == 0
    return d


def _spec_rows():
    text = (REPO / "APPROVAL.md").read_text(encoding="utf-8")
    sec = text.split("### 7.1")[1].split("### 7.2")[0]
    rows = {}
    for line in sec.splitlines():
        m = re.match(r"\| (N\d+b?|P\d) \|", line)
        if m:
            last = line.rstrip(" |").split(" | ")[-1]
            outcome = last.split()[0].rstrip(";")
            reason = re.search(r"`([a-z_]+)`", last)
            rows[m.group(1)] = (outcome, reason.group(1) if reason and outcome != "propose" else None)
    return rows


def test_cases_file_matches_the_spec_table():
    spec = _spec_rows()
    mine = {c["case"]: (c["expected"]["outcome"], c["expected"]["reason"]) for c in CASES["posting_cases"]}
    assert len(spec) == 22 and spec == mine


def test_evaluation_set_counts_and_skip_rate(out):
    s = json.loads((out / "eval_summary.json").read_text(encoding="utf-8"))
    e = s["evaluation_set"]
    assert e["counts"] == {"propose": 2, "skip": 17, "defer": 1, "escalate": 2}
    assert e["skip_rate_percent"] == 77.3 and e["skip_rate_check"] == "PASS"
    assert e["matched"] == 22 and e["mismatched"] == []
    # 10 = 9 refusal cases + N22e, the realistic forgery, refused by rule 16 since C22 (fail closed)
    assert s["mechanism_cases"]["matched"] == s["mechanism_cases"]["total"] == 10


def test_real_clock_run_proposes_nothing(out):
    s = json.loads((out / "eval_summary.json").read_text(encoding="utf-8"))["real_snapshot_real_clock"]
    assert s["counts"] == {"propose": 0, "skip": 40, "defer": 6, "escalate": 1}
    assert s["proposal_written"] is False and s["warnings"] == ["nothing proposed"]


def test_categories_cover_the_required_kinds():
    cats = {c["category"] for c in CASES["posting_cases"]} | {c["category"] for c in CASES["mechanism_cases"]}
    for need in ("removed", "seniority", "internship", "coop", "location_conflict", "unknown_work_authorization",
                 "sponsorship_conflict", "clearance_requirement", "keyword_only", "same_title_live_and_removed",
                 "incorrect_source_label", "queue_overflow", "tampered_approval"):
        assert need in cats, need


def test_independent_check_agrees(out):
    problems, _ = chk.check(out)
    assert problems == []


def test_independent_check_does_not_import_js5():
    import ast
    tree = ast.parse((REPO / "js5/check_skip_report.py").read_text(encoding="utf-8"))
    mods = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    mods |= {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert not any(m.startswith("js5") for m in mods), mods


def test_independent_check_catches_a_tampered_raw_record(out, tmp_path):
    d = tmp_path / "t"
    d.mkdir()
    for f in out.iterdir():
        (d / f.name).write_bytes(f.read_bytes())
    rows = (d / "eval_records.jsonl").read_text(encoding="utf-8").splitlines()
    r = json.loads(rows[0])
    r["observed"]["outcome"] = "propose"
    rows[0] = json.dumps(r)
    (d / "eval_records.jsonl").write_text("\n".join(rows) + "\n", encoding="utf-8")
    problems, _ = chk.check(d)
    assert any("evaluation_set: counts recounted" in p for p in problems)


def test_independent_check_catches_a_tampered_summary(out, tmp_path):
    d = tmp_path / "t"
    d.mkdir()
    for f in out.iterdir():
        (d / f.name).write_bytes(f.read_bytes())
    s = json.loads((d / "eval_summary.json").read_text(encoding="utf-8"))
    s["real_snapshot_real_clock"]["skip_rate_percent"] = 50.0
    (d / "eval_summary.json").write_text(json.dumps(s), encoding="utf-8")
    problems, _ = chk.check(d)
    assert any("skip_rate_percent recounted 85.1" in p for p in problems)


def test_independent_check_catches_a_gate_outcome_that_disagrees(out, tmp_path):
    d = tmp_path / "t"
    d.mkdir()
    for f in out.iterdir():
        (d / f.name).write_bytes(f.read_bytes())
    rows = [json.loads(x) for x in (d / "real_clock_records.jsonl").read_text(encoding="utf-8").splitlines()]
    a = next(r for r in rows if r["outcome"] == "defer")
    b = next(r for r in rows if r["outcome"] == "skip")
    a["outcome"], b["outcome"] = "skip", "defer"          # counts unchanged, per-posting wrong
    (d / "real_clock_records.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    problems, _ = chk.check(d)
    assert any("re-derived" in p for p in problems)
    assert not any("counts recounted" in p for p in problems)


def test_report_lists_findings_and_counterexamples(out):
    text = (out / "EVAL_REPORT.md").read_text(encoding="utf-8")
    for s in ("## 4. False-positive and false-negative findings", "## 5. Counterexamples", "FP-1", "FN-1", "C1",
              "SEEDED", "## 6. Evidence references"):
        assert s in text

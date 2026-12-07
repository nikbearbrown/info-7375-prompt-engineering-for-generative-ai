"""The numbers README.md states, pinned to the artifacts they came from.

JS3 learned this the hard way: three figures in a report were counted by eye
and were wrong. Every number in README.md that came out of a run has a line
here.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_the_plan_shape(plan, run_log):
    assert plan["plan_version"] == "P-v7"
    assert len(plan["steps"]) == 22
    assert len(plan["edges"]) == 40
    assert len(plan["givens"]) == 9
    assert run_log["shape"]["ok"] is True
    assert run_log["shape"]["rule1_mode"] == "declared_roots"


def test_the_execution_order(run_log):
    assert run_log["shape"]["order"] == ["V1", "C1", "D1", "F1", "I1", "S1", "S2", "S3", "T1", "T2", "V2", "E1", "M1", "M2", "M3", "W1", "W2", "X1", "X2", "X3", "H1", "R1"]


def test_every_condition_was_evaluated_and_none_failed(run_log, plan):
    """22, not 26: the run halts at H1, so the four edges into R1 are never
    reached. A report claiming 26 conditions were evaluated would be
    claiming the gate had been passed."""
    into_r1 = [e for e in plan["edges"] if e["to"] == "R1"]
    assert len(into_r1) == 6
    assert len(run_log["conditions"]) == len(plan["edges"]) - len(into_r1)
    assert [c for c in run_log["conditions"] if not c["ok"]] == []


def test_the_corpus_is_the_corpus(run_log):
    c1 = next(s for s in run_log["steps"] if s["id"] == "C1")
    assert c1["summary"] == {"postings": 452, "without_body": 157, "boards": 4}


def test_the_filter_is_js3s_f_v2_unchanged(run_log):
    f1 = next(s for s in run_log["steps"] if s["id"] == "F1")
    assert f1["summary"]["filter_version"] == "F-v2"
    assert f1["summary"]["counts"] == {
        "shortlisted": 4, "below_threshold": 20, "gated": 417,
        "cannot_score": 11}
    assert f1["summary"]["scored"] == 24


def test_the_matrix_numbers(matrix):
    assert len(matrix["checks"]) == 4
    assert len(matrix["separating"]) == 2
    assert len(matrix["blind_to_this_plant"]) == 2
    assert matrix["handwritten_fixture"]["trace_sum"] == 42
    assert matrix["handwritten_fixture"]["claim"] == 99


def test_the_memory_numbers(diff):
    assert diff["day1_version"] == 1 and diff["day2_version"] == 2
    assert diff["bytes_moved"] is False
    assert len(diff["changes"]) == 8        # 7 values, plus A6's retraction
    assert {c["label"] for c in diff["changes"]} == {"rules-changed"}
    assert len(diff["added"]) == 56
    assert len(diff["unchanged"]) == 12   # A9 added a fifth capture hash
    assert len(diff["stale"]) == 67


def test_every_stale_fact_has_the_same_age_and_it_is_the_run_date(diff):
    """PLAN.md 10.4 says 25 days because that is what it was when I wrote it.
    The age is a property of when the step ran, so the test computes it."""
    import datetime
    ages = {r["age_days"] for r in diff["stale"]}
    assert len(ages) == 1, ages
    as_of = datetime.date.fromisoformat(diff["as_of"])
    expected = (as_of - datetime.date(2026, 11, 11)).days
    assert ages == {expected}
    assert expected >= 25


def test_the_bucket_keys_that_moved(diff):
    moved = {c["key"] for c in diff["changes"]}
    assert moved == {"gate/G3_job_family",
        "bucket/shortlisted", "bucket/below_threshold", "bucket/gated",
        "bucket/cannot_score", "scored/count",
        "rule/filter_version", "rule/scorer_version",
    }


def test_the_gate_that_disappeared_between_the_two_days(diff):
    """A6. F-v1 had G3_job_family=26; JS3's A1 replaced that gate, so F-v2
    produces no such key.

    Before A6 this key sat in `unchanged` with the value 26 -- current by the
    store's rules and false of both days. It is now an explicit retraction.
    """
    retracted = {r["key"] for r in diff["retracted"]}
    assert retracted == {"gate/G3_job_family"}
    assert "gate/G3_job_family" not in set(diff["unchanged"])
    row = next(c for c in diff["changes"] if c["key"] == "gate/G3_job_family")
    assert row["day1"] == 26 and row["day2"] is None
    assert row["label"] == "rules-changed"


def test_the_worker_numbers():
    locked = json.loads((ROOT / "evidence/workers-locked.txt")
                        .read_text().split("\n--- json ---\n")[1])
    assert locked["findings_written"] == 302   # A13: 177 + 85 + 2x20
    assert locked["parsed"] == 302
    assert locked["torn_lines"] == []
    assert locked["planted_run"]["control_postings_scored_by_both"] == 20
    assert locked["planted_run"]["workers_agreed_on"] == 20
    assert locked["planted_run"]["both_workers_right_on"] == 0


def test_the_injection_numbers():
    r = json.loads((ROOT / "evidence/injection.json").read_text())
    assert r["bodies_scanned"] == 295
    assert r["hit_count"] == 0
    assert len(r["patterns"]) == 12
    assert r["delimiter_in_rendered_prompt"] == 2


def test_the_inherited_filter_was_not_touched():
    """JS4 imports JS3's modules out of JS3's folder. Nothing is copied, so
    there is no copy to drift -- but assert the import really resolves there,
    since that is the whole basis of the claim."""
    import js3path
    from jobfilter import score as scorer
    assert Path(scorer.__file__).resolve().is_relative_to(js3path.JS3_ROOT)
    assert scorer.SCORER_VERSION == "S-v5"
    assert not (ROOT / "jobfilter").exists()
    assert not (ROOT / "inherited").exists()


def test_the_liveness_numbers():
    """A9. Two real captures, eleven days apart."""
    d = json.loads((ROOT / "evidence" / "liveness-diff.json").read_text())
    assert d["day1"]["observed_at"] == "2026-10-31"
    assert d["day2"]["observed_at"] == "2026-11-11"
    assert d["day1"]["live"] == 163
    assert d["day2"]["live"] == 157
    assert (d["gone"], d["new"], d["in_both"]) == (23, 17, 140)
    assert d["day1"]["live"] - d["gone"] + d["new"] == d["day2"]["live"]
    assert len(d["gone_ids"]) == 23 and len(d["new_ids"]) == 17


def test_the_two_capture_sets_are_separate_and_both_verified(plan, run_log):
    sets = {g.get("set") for g in plan["givens"] if g["kind"] == "capture"}
    assert sets == {"js2-2026-11-11", "js1-2026-10-31"}
    v1 = next(s for s in run_log["steps"] if s["id"] == "V1")
    assert v1["summary"] == {"files": 5, "all_match": True}


def test_v1_is_ordered_before_d1_reads_the_fixture(plan):
    """The edge A9's prediction forgot, which is A4's mistake again."""
    from plan import conditions as condmod
    from plan import shape
    order = shape.check(plan, condmod.REGISTRY)
    assert order.index("V1") < order.index("D1")
    assert {"from": "V1", "to": "D1",
            "condition": "bytes_match_recorded_hashes"} in plan["edges"]

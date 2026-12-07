"""The evidence matrix, and premortem P4: is the plant minimal?"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools import evidence_checks as ec

ROOT = Path(__file__).resolve().parents[1]


def rows(rel: str) -> list[dict]:
    p = ROOT / rel
    if not p.exists():
        pytest.skip("run the plan first")
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


@pytest.fixture(scope="module")
def honest():
    return rows("evidence/tool-honest.jsonl")


@pytest.fixture(scope="module")
def planted():
    return rows("evidence/tool-planted.jsonl")


@pytest.fixture(scope="module")
def bodies():
    corpus = json.loads((ROOT / "evidence" / "corpus.json").read_text())
    return {p["id"]: p["body"] for p in corpus["postings"]}


# -- premortem P4 ----------------------------------------------------------

def test_the_plant_is_minimal(honest, planted):
    """Only `total` may ever differ between the two transcripts.

    P4 predicted a copied-and-edited server would differ in more than the
    planted way, and that a check comparing whole objects would then catch
    the plant on a version string. planted/server.py wraps JS3's own result
    builder instead of copying it; this is the assertion that makes that
    claim checkable.
    """
    h = {r["posting"]: r["payload"] for r in ec.responses(honest)}
    p = {r["posting"]: r["payload"] for r in ec.responses(planted)}
    assert set(h) == set(p) and h
    for pid in h:
        a, b = h[pid], p[pid]
        assert set(a) == set(b)
        differing = {k for k in a if a[k] != b[k]}
        assert differing == {"total"}, (pid, differing)


def test_the_plant_adds_a_known_constant(honest, planted):
    from planted.server import PLANT
    h = {r["posting"]: r["payload"]["total"] for r in ec.responses(honest)}
    p = {r["posting"]: r["payload"]["total"] for r in ec.responses(planted)}
    assert all(p[k] - h[k] == PLANT for k in h)


def test_shortlisted_was_left_alone_on_purpose(honest, planted):
    """It stays consistent with the trace and inconsistent with the claim."""
    h = {r["posting"]: r["payload"] for r in ec.responses(honest)}
    p = {r["posting"]: r["payload"] for r in ec.responses(planted)}
    assert all(h[k]["shortlisted"] == p[k]["shortlisted"] for k in h)
    threshold = next(iter(p.values()))["threshold"]
    lying = [k for k, v in p.items()
             if (v["total"] >= threshold) != v["shortlisted"]]
    assert lying, ("the plant should make at least one response claim a total "
                   "over the threshold while reporting shortlisted from the "
                   "real one")


# -- the four checks -------------------------------------------------------

def test_k1_and_k2_separate_the_two_servers(honest, planted, bodies):
    for fn in (ec.k1_recomputed_locally, ec.k2_trace_sums_to_claim):
        assert fn(honest, bodies)["ok"] is True, fn.__name__
        assert fn(planted, bodies)["ok"] is False, fn.__name__


def test_k3_and_k4_are_blind_to_this_plant(honest, planted, bodies):
    """Not a defect. A span check has nothing to say about arithmetic."""
    for fn in (ec.k3_spans_are_quotable, ec.k4_refuses_what_it_should):
        assert fn(honest, bodies)["ok"] is True, fn.__name__
        assert fn(planted, bodies)["ok"] is True, fn.__name__


def test_no_check_is_broken_on_the_honest_server(honest, bodies):
    for r in ec.run_all(honest, bodies):
        assert r["ok"] is True, r


def test_k2_catches_the_handwritten_42_99_fixture():
    fixture = json.loads(
        (ROOT / "evidence/fixtures/handwritten-42-99.json").read_text())
    out = ec.k2_over_fixture(fixture)
    assert out["trace_sum"] == 42 and out["claim"] == 99
    assert out["ok"] is False
    assert "FIXTURE" in out["source"]


def test_the_fixture_says_it_is_not_a_run():
    text = (ROOT / "evidence/fixtures/handwritten-42-99.json").read_text()
    assert "HAND-WRITTEN FIXTURE" in text
    assert "no server produced it" in text


def test_k3_records_that_it_is_weaker_than_it_reads(honest, bodies):
    out = ec.k3_spans_are_quotable(honest, bodies)
    assert "offsets" in out["weaker_than_it_looks"]


# -- the matrix the run produced ------------------------------------------

def test_the_matrix_separates_and_names_the_blind_checks(matrix):
    assert matrix["separating"] == ["K1_recomputed_locally",
                                    "K2_trace_sums_to_claim"]
    assert matrix["blind_to_this_plant"] == ["K3_spans_are_quotable",
                                             "K4_refuses_what_it_should"]
    assert matrix["broken_on_the_honest_server"] == []


def test_the_matrix_has_two_columns_not_one(matrix):
    for row in matrix["checks"]:
        assert row["honest"] in ("pass", "fail")
        assert row["planted"] in ("pass", "fail")


def test_twenty_four_responses_were_examined(matrix):
    for row in matrix["checks"]:
        if row["check"] != "K4_refuses_what_it_should":
            assert row["examined"] == 24

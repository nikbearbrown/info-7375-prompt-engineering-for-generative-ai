"""JS4: graph, budgets, permissions, and the seeded input check (PLAN.md §§2–6, §11a).

Written from PLAN.md before any jsmemory code existed.
"""
import hashlib
import json

import pytest

from js4_support import PLAN_SHA256, ROOT, SNAP, URLS, make_base
from jsloop.policy import PolicyDenied
from jsmemory import budget, graph, policy, seeded


# ---- §11a executable v2 graph -----------------------------------------------------------------

def test_graph_is_acyclic_and_has_a_topological_order():
    order = graph.topological_order(graph.EDGES)
    assert set(order) == set(graph.NODES)
    pos = {n: i for i, n in enumerate(order)}
    assert all(pos[a] < pos[b] for a, b in graph.EDGES)


def test_recovery_is_unrolled_not_a_back_edge():
    # R2: a stale S7 goes to S6′ then S7′; nothing returns to S6.
    assert ("S7", "S6") not in graph.EDGES
    assert ("S7", "S6'") in graph.EDGES and ("S6'", "S7'") in graph.EDGES
    assert not any(b == "S6" and a in ("S7", "S7'", "S6'") for a, b in graph.EDGES)


def test_all_board_barrier_precedes_any_memory_proposal():
    # R1 counterexample: J0 needs every board's S5 before either watcher's S6.
    order = graph.topological_order(graph.EDGES)
    pos = {n: i for i, n in enumerate(order)}
    assert pos["S5"] < pos["J0"] < pos["S6"]
    preds_of_s6 = {a for a, b in graph.EDGES if b == "S6"}
    assert preds_of_s6 == {"J0"}
    assert pos["S7'"] < pos["J1"] < pos["S8"]


def test_topological_order_rejects_a_cycle():
    with pytest.raises(graph.CycleError):
        graph.topological_order([("A", "B"), ("B", "C"), ("C", "A")])


# ---- §6 budgets ---------------------------------------------------------------------------------

def test_production_budget_matches_plan():
    b = budget.JS4_BUDGET
    assert (b.max_boards, b.max_requests, b.max_seconds, b.request_timeout, b.finalize_reserve) == \
        (3, 4, 45.0, 8.0, 2.0)
    assert b.min_seconds_to_start_request == 10.0


def test_exit_codes_match_plan():
    assert budget.EXIT_CODES == {"finished": 0, "incomplete": 10, "budget-exhausted": 11,
                                 "error": 12, "refused": 13}


# ---- §2 permissions -------------------------------------------------------------------------

@pytest.mark.parametrize("board", sorted(URLS))
def test_the_three_exact_urls_are_allowed(board):
    assert policy.check_request("GET", URLS[board]).name == board


@pytest.mark.parametrize("url", [
    "https://boards-api.greenhouse.io/v1/boards/js2-deliberate-missing-board/jobs?content=true",
    "https://boards-api.greenhouse.io/v1/boards/klaviyo/jobs/7855793003",   # per-posting GET: not planned
    "https://boards-api.greenhouse.io/v1/boards/klaviyo/jobs",              # query differs
    "https://example.com/jobs",
])
def test_other_urls_are_refused(url):
    with pytest.raises(PolicyDenied):
        policy.check_request("GET", url)


def test_post_is_refused():
    with pytest.raises(PolicyDenied):
        policy.check_request("POST", URLS["klaviyo"])


def test_selection_and_watchers_match_plan():
    assert policy.SELECTION == ("klaviyo", "duolingo", "patchmypc")
    assert policy.WATCHERS == {"W-GH": ("klaviyo", "duolingo"), "W-LV": ("patchmypc",)}


def test_write_roots_and_state_approval(tmp_path):
    ws = policy.Workspace(make_base(tmp_path))
    ws.check_write("runs/js4/x.json")
    ws.check_write("evidence/js4/x.body")
    with pytest.raises(PolicyDenied):
        ws.check_write("state/js4/postings.json")                       # needs approval
    ws.check_write("state/js4/postings.json", approve_state_write=True)
    for bad in ("runs/js2/x.json", "state/js2/seen_ids.json", "evidence/js2/x.body",
                "runs/js4-evil/x.json", "runs/js4/../js3/x.json", "PLAN.md"):
        with pytest.raises(PolicyDenied):
            ws.check_write(bad, approve_state_write=True)


def test_read_roots(tmp_path):
    ws = policy.Workspace(make_base(tmp_path))
    ws.check_read(SNAP["klaviyo"])
    ws.check_read("runs/js2/2026-11-10T06-33-08Z_normal.json")
    ws.check_read("resumes/aarav-patel.json")
    for bad in ("evidence/js2/2026-11-10T06-32-42Z_klaviyo.body",      # a different JS2 body
                "private/anything", "../outside.txt"):
        with pytest.raises(PolicyDenied):
            ws.check_read(bad)


# ---- §11a seeded input check ----------------------------------------------------------------

def test_pinned_hashes_equal_the_plan_table():
    assert {b: sha for b, _ats, _path, sha in seeded.SEEDED} == PLAN_SHA256
    assert {b: path for b, _ats, path, _sha in seeded.SEEDED} == SNAP


def test_repository_snapshot_matches_the_pins():
    for board, rel in SNAP.items():
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() == PLAN_SHA256[board]


def test_verify_passes_on_exact_copies(tmp_path):
    ws = policy.Workspace(make_base(tmp_path))
    results = seeded.verify(ws)
    assert [r["board"] for r in results] == ["klaviyo", "duolingo", "patchmypc"]
    assert all(r["ok"] for r in results), results
    assert {r["board"]: r["sha256"] for r in results} == PLAN_SHA256


def test_verify_fails_a_tampered_body_with_the_same_length(tmp_path):
    base = make_base(tmp_path)
    path = base / SNAP["duolingo"]
    raw = bytearray(path.read_bytes())
    raw[-3] = ord("X") if raw[-3] != ord("X") else ord("Y")
    path.write_bytes(bytes(raw))
    results = {r["board"]: r for r in seeded.verify(policy.Workspace(base))}
    assert results["klaviyo"]["ok"] and results["patchmypc"]["ok"]
    assert not results["duolingo"]["ok"] and "sha256" in results["duolingo"]["error"]


def test_verify_fails_a_byte_count_that_disagrees_with_the_js2_trace(tmp_path):
    base = make_base(tmp_path)
    trace_path = base / "runs/js2/2026-11-10T06-33-08Z_normal.json"
    trace = json.loads(trace_path.read_text())
    trace["boards"][2]["raw_bytes"] += 1
    trace_path.write_text(json.dumps(trace))
    results = {r["board"]: r for r in seeded.verify(policy.Workspace(base))}
    assert not results["patchmypc"]["ok"] and "raw_bytes" in results["patchmypc"]["error"]

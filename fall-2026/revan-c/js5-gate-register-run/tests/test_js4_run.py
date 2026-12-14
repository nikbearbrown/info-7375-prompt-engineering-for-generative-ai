"""JS4: the two invocations end to end, with a fake network (PLAN.md §§3–5, §8, §11a).

Written from PLAN.md before any jsmemory code existed. Day-2 bodies are CONSTRUCTED from the seeded
snapshot (one Klaviyo posting removed, one added); no test touches the network.
"""
import hashlib
import json
import threading

import pytest

from js4_support import (CONSTRUCTED_NEW_ID, DROPPED, PLAN_SHA256, URLS, FakeClock, FakeFetcher,
                         day2_bodies, make_base, now_seq)
from jsloop.fetch import FetchResult
from jsmemory import notes, run

STATE = "state/js4/postings.json"


def _day1(base, **kw):
    kw.setdefault("approve_state_write", True)
    return run.run_day("day1-seeded", base=base, now=now_seq("2026-11-28T23:00:"), run_id="day1", **kw)


def _day2(base, fetcher, **kw):
    kw.setdefault("approve_state_write", True)
    return run.run_day("day2-live", base=base, fetcher=fetcher, now=now_seq("2026-11-29T12:00:"),
                       run_id="day2", **kw)


def _state(base):
    return json.loads((base / STATE).read_text())


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else "absent"


@pytest.fixture
def base(tmp_path):
    return make_base(tmp_path)


@pytest.fixture
def after_day1(base):
    t = _day1(base)
    assert t["status"] == "finished", t.get("stop_reason")
    return base


# ---- day 1 (seeded) ---------------------------------------------------------------------------

def test_day1_finishes_with_two_versions_and_no_requests(base):
    t = _day1(base)
    assert (t["status"], t["exit_code"], t["requests_made"]) == ("finished", 0, 0)
    assert t["mode"] == "seeded"
    assert all(b["mode"] == "seeded" for b in t["boards"])
    assert {b["board"]: b["sha256"] for b in t["boards"]} == PLAN_SHA256
    assert _state(base)["version"] == 2                       # one accepted write per watcher
    assert len(_state(base)["records"]) == 149 + 61 + 5
    assert (base / "runs/js4/day1_trace.json").exists()


def test_day1_records_are_labeled_seeded_with_sources(base):
    _day1(base)
    for key, rec in _state(base)["records"].items():
        assert key == f"{rec['board']}:{rec['id']}"
        assert rec["status"] == "present_at_fetch" and rec["observed_at"] == "2026-11-10T06:33:08+00:00"
        for src in rec["status_sources"]:
            assert src["mode"] == "seeded" and len(src["sha256"]) == 64 and src["path"] and src["check"]
        for fact in rec["facts"]:
            assert fact["verdict"] == "supported" and fact["check"]
            assert fact["source"]["mode"] == "seeded" and len(fact["source"]["sha256"]) == 64
            assert fact["field_path"]


def test_day1_trace_shows_steps_in_graph_order(base):
    t = _day1(base)
    steps = [s for s in t["steps"] if s in ("S0", "S1", "S3", "S4", "S5", "J0", "S6", "S7", "J1", "S8", "S9")]
    assert steps.index("J0") < steps.index("S6")
    assert steps.index("S5") < steps.index("J0")
    assert "S2" not in t["steps"]


def test_day1_summary_was_checked(base):
    t = _day1(base)
    assert t["summary_check"]["ok"] is True
    assert t["notes_check"] is None


def test_day1_cannot_be_rerun_over_a_baseline(after_day1):
    before = _sha(after_day1 / STATE)
    t = _day1(after_day1)
    assert t["status"] == "error" and t["exit_code"] == 12
    assert _sha(after_day1 / STATE) == before


def test_without_approval_nothing_is_written_and_it_is_not_finished(base):
    t = _day1(base, approve_state_write=False)
    assert t["status"] == "incomplete" and t["state_updated"] is False
    assert "S6" not in t["steps"] and not (base / STATE).exists()


def test_tampered_seeded_body_stops_before_memory(base):
    p = base / "evidence/js2/2026-11-10T06-33-08Z_patchmypc.body"
    p.write_bytes(p.read_bytes().replace(b"Patch", b"Pitch", 1))
    t = _day1(base)
    assert t["status"] == "incomplete" and "S6" not in t["steps"]
    assert not (base / STATE).exists()


# ---- day 2 (live, faked) -----------------------------------------------------------------------

def test_day2_requires_a_finished_day1_baseline(base):
    fetcher = FakeFetcher(day2_bodies())
    t = _day2(base, fetcher)
    assert t["status"] == "error" and t["exit_code"] == 12
    assert fetcher.calls == []


def test_day2_diff_and_fresh_is_not_true(after_day1):
    fetcher = FakeFetcher(day2_bodies())
    before = _state(after_day1)
    dropped_key = f"{DROPPED[0]}:{DROPPED[1]}"
    assert before["records"][dropped_key]["status"] == "present_at_fetch"   # memory says "live"

    t = _day2(after_day1, fetcher)
    assert t["status"] == "finished", t.get("stop_reason")
    assert fetcher.calls == [URLS["klaviyo"], URLS["duolingo"], URLS["patchmypc"]]
    assert t["requests_made"] == 3

    d = t["diff"]["klaviyo"]
    assert d["gone"] == [DROPPED[1]] and d["new"] == [str(CONSTRUCTED_NEW_ID)]
    assert len(d["retained"]) == 148
    assert t["diff"]["duolingo"]["new"] == [] and t["diff"]["duolingo"]["gone"] == []

    fnt = t["fresh_not_true"]
    assert [(f["board"], f["id"]) for f in fnt] == [DROPPED]
    assert fnt[0]["memory_said"] == "present_at_fetch" and fnt[0]["source_says"] == "absent"

    after = _state(after_day1)
    assert after["version"] == 4
    gone = after["records"][dropped_key]
    assert gone["status"] == "gone_from_listing"
    assert {s["mode"] for s in gone["status_sources"]} == {"seeded", "live"}
    assert all(len(s["sha256"]) == 64 for s in gone["status_sources"])
    new = after["records"][f"klaviyo:{CONSTRUCTED_NEW_ID}"]
    assert new["status"] == "present_at_fetch" and new["status_sources"][0]["mode"] == "live"


def test_day2_saves_raw_bytes_before_parsing_with_hashes(after_day1):
    bodies = day2_bodies()
    t = _day2(after_day1, FakeFetcher(bodies))
    for b in t["boards"]:
        saved = (after_day1 / b["raw_path"]).read_bytes()
        assert saved == bodies[b["board"]]
        assert b["raw_path"].startswith("evidence/js4/")
        assert hashlib.sha256(saved).hexdigest() == b["sha256"]


def test_r1_counterexample_failed_board_means_no_partial_day(after_day1):
    """PLAN.md §10a counterexample: Greenhouse succeeds, Lever fails -> incomplete, memory untouched."""
    before = _sha(after_day1 / STATE)
    bodies = day2_bodies()
    bodies["patchmypc"] = FetchResult(503, b"unavailable", "HTTP 503")
    t = _day2(after_day1, FakeFetcher(bodies))
    assert (t["status"], t["exit_code"]) == ("incomplete", 10)
    assert "S6" not in t["steps"] and "S7" not in t["steps"]
    assert _sha(after_day1 / STATE) == before
    lever = [b for b in t["boards"] if b["board"] == "patchmypc"][0]
    assert lever["postings"] == "unknown" and lever["http_status"] == 503
    assert t["state_updated"] is False


def test_empty_list_is_a_failure_not_zero_new(after_day1):
    bodies = day2_bodies()
    bodies["duolingo"] = json.dumps({"jobs": [], "meta": {"total": 0}}).encode()
    t = _day2(after_day1, FakeFetcher(bodies))
    assert t["status"] == "incomplete" and "S6" not in t["steps"]


def test_budget_exhausted_before_a_late_request(after_day1):
    clock = FakeClock()
    fetcher = FakeFetcher(day2_bodies(), clock=clock, seconds_per_request=18.0)
    before = _sha(after_day1 / STATE)
    t = _day2(after_day1, fetcher, clock=clock)
    # 0 -> 18 -> 36 s; at 36 s only 9 s remain, under the 10 s needed to start a request.
    assert (t["status"], t["exit_code"]) == ("budget-exhausted", 11)
    assert len(fetcher.calls) == 2
    assert [b["outcome"] for b in t["boards"]][-1] == "unattempted"
    assert _sha(after_day1 / STATE) == before


def test_contradicted_claim_refuses_before_memory(after_day1, monkeypatch):
    from jsmemory import claims

    real = claims.produce_title

    def wrong_title(board, ats, rec):
        c = real(board, ats, rec)
        if board == "duolingo":
            c["value"] = c["value"] + " (misread)"
        return c
    monkeypatch.setattr(claims, "produce_title", wrong_title)
    before = _sha(after_day1 / STATE)
    t = _day2(after_day1, FakeFetcher(day2_bodies()))
    assert (t["status"], t["exit_code"]) == ("refused", 13)
    assert "S6" not in t["steps"] and _sha(after_day1 / STATE) == before


def test_forced_interleaving_inside_a_real_run(after_day1):
    """Premortem inside run_day: both watchers read before W-GH writes; W-LV is rejected once, then recovers."""
    gh_committed = threading.Event()
    lv_read = threading.Event()

    def after_read(watcher, snapshot):
        if watcher == "W-GH":
            assert lv_read.wait(5)
        else:
            lv_read.set()

    def before_commit(watcher, attempt):
        if watcher == "W-LV" and attempt == 1:
            assert gh_committed.wait(5)

    def after_commit(watcher, result):
        if watcher == "W-GH" and result["outcome"] == "accepted":
            gh_committed.set()

    hooks = {"after_read": after_read, "before_commit": before_commit, "after_commit": after_commit}
    t = _day2(after_day1, FakeFetcher(day2_bodies()), hooks=hooks)
    assert t["status"] == "finished", t.get("stop_reason")
    rej = t["memory"]["rejections"]
    assert len(rej) == 1 and rej[0]["watcher"] == "W-LV"
    assert rej[0]["expected_version"] == 2 and rej[0]["actual_version"] == 3
    assert rej[0]["state_sha256_before"] == rej[0]["state_sha256_after"]
    assert "S6'" in t["steps"] and "S7'" in t["steps"]
    assert _state(after_day1)["version"] == 4


def test_storage_failure_after_first_write_is_error_with_partial_version(after_day1):
    def before_commit(watcher, attempt):
        if watcher == "W-LV":
            raise OSError("disk full (injected)")

    def after_read(watcher, snapshot):
        pass

    t = _day2(after_day1, FakeFetcher(day2_bodies()),
              hooks={"before_commit": before_commit, "after_read": after_read, "serial": True})
    assert (t["status"], t["exit_code"]) == ("error", 12)
    assert t["state_version_after"] == 3 and t["diff"] is None


def test_notes_after_two_days_match_state(after_day1):
    _day2(after_day1, FakeFetcher(day2_bodies()))
    got = notes.read_notes(after_day1 / "state/js4/notes.jsonl")
    assert [n["state_version"] for n in got] == [1, 2, 3, 4]
    assert notes.check_consistency(got, _state(after_day1)["version"]) is None

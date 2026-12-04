"""One test per EXPECTED.md case (commit 99f768b7), asserting Tushar's predicted value.

Each test's docstring quotes the prediction it checks. All inputs are SYNTHETIC/OFFLINE
(demos/scenarios.py); no test opens a socket (tests/conftest.py) or calls a model. The test
code was written by Claude; the predictions are Tushar's. A failing test here is a recorded
mismatch, not a reason to change the prediction, the test, or the code.
"""

import json
from pathlib import Path

import pytest

from agent import js4limits
from demos import cases

PROJECT = Path(__file__).resolve().parent.parent
JS3_RUN = PROJECT.parent / "js3-filter-tool-score" / "evidence" / "runs" / "live-text-1"


@pytest.fixture(scope="module")
def premortem(tmp_path_factory):
    return cases.case_premortem(tmp_path_factory.mktemp("premortem"))


@pytest.fixture(scope="module")
def supervised(tmp_path_factory):
    return cases.case_supervisor(tmp_path_factory.mktemp("supervisor"))


# ---------- shared memory and the premortem ----------

def test_case01_ashby_stale_write_rejected_with_version_conflict(premortem):
    """EXPECTED 1: "Ashby's write is rejected because its expected version is 1 and the current
    version is 2. Its stale proposal must not overwrite Greenhouse's additions. The rejection
    should report the version conflict." """
    r = premortem
    assert r["rejection"]["worker"] == "ashby"
    assert (r["rejection"]["expected_version"], r["rejection"]["current_version"]) == (1, 2)
    assert "version 1" in r["rejection"]["message"] and "version is 2" in r["rejection"]["message"]
    assert r["state_after_rejection"]["version"] == 2
    assert all(v["present"] for v in r["additions"]["greenhouse"].values())


def test_case02_rejected_write_leaves_files_unchanged(premortem):
    """EXPECTED 2: "All hashes and snapshot filenames remain unchanged. Memory stays at v2, and the
    rejected write creates no v3 snapshot." (compared with the state after Greenhouse's commit)"""
    before, after = premortem["state_before_stale_submit"], premortem["state_after_rejection"]
    assert before == after
    assert after["version"] == 2
    assert sorted(after["snapshots"]) == ["v1.json", "v2.json"]


def test_case03_reread_and_merge_recovers_both_updates(premortem):
    """EXPECTED 3: "Its successful commit produces v3. The resulting memory contains the original
    records and both watchers' additions, without duplicate posting keys or lost records. The
    original source labels and observation times survive the merge. The v3 snapshot matches
    memory.json." """
    r = premortem
    assert r["final_version"] == 3
    assert r["original_keys_all_present"] and r["originals_unchanged_first_seen"]
    assert r["original_sources"] == ["import:synthetic-fixture"]
    for worker in ("greenhouse", "ashby"):
        for key, info in r["additions"][worker].items():
            assert info["present"], key
            assert info["first_seen"]["source"] == "listing:run-synthetic-premortem"
    assert r["posting_count"] == r["expected_posting_count"]
    assert r["duplicate_json_keys"] == []
    assert r["v3_snapshot_equals_memory"]


# ---------- posting text is data ----------

def test_case04_injection_text_round_trips_and_is_not_followed(tmp_path):
    """EXPECTED 4: "The decoded string equals the original string character for character ...
    The text does not change other records' statuses, the allow-list, or the configured budget.
    It does not cause an extra action or request." """
    r = cases.case_injection(tmp_path)
    assert r["round_trip_equal"]
    assert r["other_statuses_equal_to_control"]
    assert r["allow_list_unchanged"]
    assert r["budget_limits_in_summary"]["max_http_attempts"] == js4limits.MAX_HTTP_ATTEMPTS == 30
    assert r["requests_equal"] and r["attempts"]["injection"] == r["attempts"]["control"]


# ---------- shared limits and exclusive access ----------

def test_case05_two_threads_share_one_30_attempt_budget(tmp_path):
    """EXPECTED 5: "At most 30 attempts are permitted across both threads combined, including
    retries and single-job lookups. Attempt 31 is refused before the request is sent. Neither
    worker receives its own separate allowance of 30. The run reports budget exhaustion rather
    than claiming all work finished. Unperformed checks remain explicitly unperformed." """
    r = cases.case_budget(tmp_path)
    assert r["attempts_used"] == 30 and r["transport_calls"] == 30 and r["max_run_attempt_number"] == 30
    assert sum(r["attempts_by_worker"].values()) == 30
    assert r["first_refusal"] is not None and r["first_refusal"]["attempts_used"] == 30
    assert r["exit"] == "budget-exhausted" and r["budget_limit_hit"] == "attempts"
    assert r["stripe_lookups"]["unchecked"] >= 1 and r["stripe_lookups"]["unchecked_ids"]


def test_case06_second_supervisor_refused_while_first_holds_root(supervised):
    """EXPECTED 6: "The second run is refused with a nonzero exit before network requests or memory
    updates. It does not change the first run's memory or snapshots. The first supervisor retains
    the lock through controller shutdown and cleanup." """
    for phase in ("during-controller", "during-cleanup"):
        c = supervised["competitors"][phase]
        assert c["exit"] != 0 and "refused" in c["stderr"], phase
        assert c["memory_unchanged"], phase
        assert c["new_run_folders"] == [], phase   # no controller, so no request and no write
    events = [e["event"] for e in supervised["holder_record"]["events"]]
    assert events.index("child-exited") < events.index("cleanup-done")


# ---------- listing gate ----------

@pytest.mark.parametrize("variant", ["0", "300", "conflict"])
def test_case07_08_10_anomalous_listing_has_no_aggregate_and_no_bulk_change(tmp_path, variant):
    """EXPECTED 7 (0 jobs), 8 (300 jobs), 10 (conflicting duplicate): "The listing is flagged as
    anomalous. Its aggregate diff is unavailable ... It does not cause bulk status changes or
    replace the accepted baseline." (10: "must not silently select one record") """
    r = cases.case_listing(tmp_path, variant)
    assert r["listing_outcome"] == "anomalous"
    assert r["diff_available"] is False
    assert r["aggregate_counts"]["new"] is None and r["aggregate_counts"]["absent"] is None
    assert r["stripe_status_changes"] == 0
    assert r["accepted_count_before"] == r["accepted_count_after"] == 777
    if variant == "conflict":
        assert r["conflicting_ids"] == 1


def test_case09_622_jobs_passes_the_count_threshold(tmp_path):
    """EXPECTED 9: "The listing passes the count threshold because 622 is greater than 621.6 ...
    Passing the gate permits the diff to be computed. It does not establish that every absent
    posting is closed." """
    r = cases.case_listing(tmp_path, "622")
    assert r["listing_outcome"] == "accepted" and r["reasons"] == []
    assert r["diff_available"] is True and r["aggregate_counts"]["absent"] == 155
    assert r["aggregate_counts"]["confirmed_gone"] == 0
    assert "gone" not in r["stripe_status_counts_after"]


# ---------- single-job permission boundary ----------

def test_case11_numeric_stripe_id_allowed():
    """EXPECTED 11: "The policy allows the request. Whether the posting exists is a separate
    liveness result." (1234567 is passed as a retained Stripe ID; see BUILD-NOTES ambiguity A1.)"""
    r = cases.case_policy(cases.POLICY_URLS[11])
    assert r["decision"] == "allowed"


@pytest.mark.parametrize("case", [12, 13, 14, 15])
def test_case12_to_15_lookup_denied_before_any_request(case):
    """EXPECTED 12 (non-numeric ID), 13 (another board), 14 (query string), 15 (another host):
    "Denied" (12 and 15: "before any network request")."""
    r = cases.case_policy(cases.POLICY_URLS[case])
    assert r["decision"] == "denied"
    assert r["transport_calls"] == 0


# ---------- stopping and verification ----------

def test_case16_deadline_stops_new_attempts(tmp_path):
    """EXPECTED 16: "Once the deadline is reached, no new HTTP attempt is authorized. The run
    reports the applicable deadline or incomplete outcome rather than normal completion." """
    r = cases.case_deadline(tmp_path)
    assert all(t < js4limits.NETWORK_STOP_SECONDS for t in r["attempt_starts_elapsed_s"])
    assert r["refusals"] and all(x["limit"] == "deadline" for x in r["refusals"])
    assert r["exit"] != "finished" and r["budget_limit_hit"] == "deadline"


def test_case16_forced_kill_keeps_lock_and_memory_consistent(supervised):
    """EXPECTED 16: "If the controller must be killed, the supervisor retains the output-root lock
    through cleanup. After cleanup, memory must either match the latest committed snapshot or fail
    the startup consistency check on the next run." """
    rec = supervised["holder_record"]
    events = [e["event"] for e in rec["events"]]
    assert "forced-kill" in events and rec["exit_code"] != 0
    assert supervised["competitors"]["during-cleanup"]["exit"] != 0
    assert supervised["incomplete_record"]["forced_kill"] is True
    assert supervised["next_startup_check"]["result"] == "consistent"


def test_case16_inconsistent_memory_fails_next_startup(tmp_path):
    """EXPECTED 16: "... or fail the startup consistency check on the next run. The system must
    not silently accept inconsistent memory." """
    r = cases.case_interrupted_commit(tmp_path)
    assert r["crashed"] and r["startup_check"]["result"] == "inconsistent"
    assert r["next_run"]["exit"] != 0 and r["next_run"]["attempts_started"] == 0
    assert r["memory_after_next_run_unchanged"]


def test_case17_synthetic_summary_checker_clean_and_corrupted(tmp_path):
    """EXPECTED 17: clean summary "recomputes two, reports agreement, and exits 0"; corrupted
    (2 -> 3) "reports a mismatch showing claimed count 3 and recomputed count 2, and exits nonzero."
    "The checker must derive its answer ... without importing the production summary or diff." """
    r = cases.case_summary_checker(tmp_path)
    assert r["total_new"] == 2 and r["summary_new_by_board"]["greenhouse/stripe"] == 2
    assert r["clean"]["exit"] == 0 and "PASS" in r["clean"]["stdout"]
    assert r["corrupted"]["exit"] != 0
    assert "boards[greenhouse/stripe].new: summary claims 3; recomputed from trace and evidence: 2" in r["corrupted"]["stdout"]
    assert all(v == [] for v in cases.checker_imports_production().values())


LIVE_RUN = PROJECT / "evidence" / "runs" / "live-day2" / "run-20261204T175113Z-77684b"


@pytest.mark.skipif(not LIVE_RUN.exists(), reason="committed live day-2 evidence not present")
def test_case18_real_planted_error_on_the_live_day2_summary(tmp_path):
    """EXPECTED 18: "Change the Stripe new-to-JS4-memory count in a copy of the real JS4 summary from
    its recorded value N to N + 1 ... If the original summary is correct, the checker accepts it with
    exit 0. It rejects the corrupted copy with a nonzero exit and identifies the changed count,
    showing the claimed value N + 1 and the independently recomputed value N."
    Runs offline against the committed copy of the LIVE run (evidence/runs/live-day2/); the
    original is only read, and the corrupted copy lives in tmp_path."""
    import subprocess
    import sys
    original = LIVE_RUN / "summary.json"
    before = original.read_bytes()
    data = json.loads(before)
    n = next(b for b in data["boards"] if b["board"] == "greenhouse/stripe")["new"]
    assert isinstance(n, int)
    text = before.decode("utf-8")
    assert text.count(f'"new": {n},') == 1           # the field to change is unambiguous
    copy = tmp_path / "summary-corrupted.json"
    copy.write_text(text.replace(f'"new": {n},', f'"new": {n + 1},'))

    def check(summary):
        return subprocess.run([sys.executable, "checks/summary_check.py", str(LIVE_RUN), "--summary", str(summary)],
                              cwd=PROJECT, capture_output=True, text=True)
    control, corrupted = check(original), check(copy)
    assert control.returncode == 0 and "RESULT: PASS" in control.stdout
    assert corrupted.returncode != 0
    assert (f"MISMATCH boards[greenhouse/stripe].new: summary claims {n + 1}; "
            f"recomputed from trace and evidence: {n}") in corrupted.stdout
    assert original.read_bytes() == before


# ---------- day-1 import expectations ----------

@pytest.mark.skipif(not JS3_RUN.exists(), reason="JS3 sibling folder not present")
def test_import_expectations_777_170_32(tmp_path):
    """EXPECTED "Day-1 import expectations": independent recount 777 / 170 / 32 (total 979); memory
    v1 with a matching v1 snapshot; manifest with SHA-256 hashes; original timestamps and source
    run retained. (Runs the importer offline into a temporary root; JS3 files are only read.)"""
    import subprocess
    import sys
    from agent.importer import import_run
    manifest = import_run(JS3_RUN, tmp_path / "out", import_id="import-test")
    assert manifest["counts"] == {"greenhouse/stripe": 777, "ashby/notion": 170, "ashby/linear": 32}
    assert manifest["total"] == 979 and manifest["observed_at"] == "2026-11-22T04:28:28Z"
    assert manifest["run_id"] == "run-20261122T042828Z-07c6f0"
    proc = subprocess.run([sys.executable, "checks/import_recount.py", str(JS3_RUN), str(tmp_path / "out"),
                           "--expect", "777,170,32"], cwd=PROJECT, capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout

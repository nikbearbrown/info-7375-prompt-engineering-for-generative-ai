# JS4 acceptance tests isolate files and assert that no request reaches the network.

import json
import shutil
import time
from pathlib import Path
from threading import Event

import pytest

from job_agent.common import net
from job_agent.common.errors import FetchError
from job_agent.common.policy import Policy, PolicyError
from job_agent.js4 import memory, watchers
from job_agent.js4.capture import Requests
from job_agent.js4.demos import INJECTION, SEED_STAMP, injection_demo, premortem
from job_agent.js4.run import run
from job_agent.loop.budget import Budget, Limits
from job_agent.loop.trace import Trace

STRIPE = "https://boards-api.greenhouse.io/v1/boards/stripe/jobs"
OPENAI = "https://api.ashbyhq.com/posting-api/job-board/openai"


# Fail immediately if any JS4 test escapes the fake fetcher.
@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(net, "http_get", unexpected_request)


# Keep the exact URL in the failure so an extra request can be traced.
def unexpected_request(url, *_args):
    pytest.fail(f"unexpected request: {url}")


# Use the real Filter with one known matching fictional skill.
def stripe(job_id, text="Python. $100,000 – $140,000."):
    return {"id": job_id, "title": "Software Engineer",
            "location": {"name": "US Remote"}, "content": text}


# An explicit workplace conflict exercises Ashby's independent evidence check.
def ashby(job_id="open-1"):
    return {"id": job_id, "title": "Software Engineer", "location": "Boston",
            "descriptionHtml": "Python.", "workplaceType": "Remote", "isRemote": False,
            "jobUrl": "https://jobs.ashbyhq.com/openai/example"}


# Tests keep capture times independent of the wall clock and of scratch runs.
def seed(paths, at=SEED_STAMP, stripe_jobs=None, openai_jobs=None):
    folder = paths.raw(at)
    folder.mkdir(parents=True, exist_ok=True)
    stripe_jobs = stripe_jobs if stripe_jobs is not None else [stripe(1)]
    for name, jobs in (("stripe", stripe_jobs), ("openai", openai_jobs or [ashby()])):
        (folder / f"{name}_content.json").write_text(json.dumps({"jobs": jobs, "meta": {"total": len(jobs)}}))
    return folder


# Read the same artifacts an editor will use to verify the report.
def read(path):
    return json.loads(path.read_text())


# Reconstruct traces and write logs without using the production readers.
def jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


# Every test gets its own state path under pytest's temporary output root.
@pytest.fixture
def scratch(paths):
    return paths.out / "state/js4-scratch/test"


# Fake list bodies can reproduce failures while recording the exact request order.
def live_fetch(stripe_jobs, openai_jobs=None, details=None, calls=None):
    if calls is None:
        calls = []

    # Any unexpected target fails the test instead of using a fallback.
    def fetch(url):
        calls.append(url)
        values = {
            STRIPE + "?content=true": {"jobs": stripe_jobs, "meta": {"total": len(stripe_jobs)}},
            OPENAI: {"jobs": openai_jobs or [ashby()]},
            **(details or {}),
        }
        value = values[url]
        if isinstance(value, Exception):
            raise value
        return json.dumps(value).encode(), "HTTP 200"

    return fetch


# Baseline counts, rule labels, source pointers, and checks must agree with the November capture.
def test_seeded_baseline_uses_no_fetcher_and_saves_provenance(paths, scratch):
    old = seed(paths)
    code, folder, _ = run(paths=paths, state_dir=scratch, seed=old, fetcher=unexpected_request)
    assert code == 0
    pointer = read(folder / "raw/stripe.seed.json")
    assert pointer["captured_at"] == SEED_STAMP
    assert Path(pointer["seeded_from"]) == old / "stripe_content.json"
    claims = read(folder / "claims.json")["claims"]
    checks = read(folder / "checks.json")["checks"]
    assert {item["claim_id"] for item in claims} == {item["claim_id"] for item in checks}
    assert all(row["status"] == "insufficient" for row in checks if row["kind"] == "still_live")
    assert len([row for row in claims if row["key"] == "greenhouse:stripe:1"]) == 6
    assert "new: n/a (baseline)" in (folder / "summary.md").read_text()
    trace = jsonl(folder / "trace.jsonl")
    assert len([row for row in trace if row["event"] == "rule" and row["label"] == "first_seen"]) == 2
    assert not any(row["event"] == "request" for row in trace)
    for name in ("seen", "notes"):
        doc = read(scratch / f"{name}.json")
        assert doc == read(scratch / f"versions/{name}.v2.json")
        for record in doc["records"].values():
            assert set(record["source"]) == memory.SOURCE_FIELDS
            assert all(record["source"].values())
            for observation in record.get("observations", []):
                assert observation["source"] == record["source"]
                assert any(check["claim_id"] == observation["claim_id"] and check["status"] == observation["status"]
                           for check in checks)


# Later runs must compare against the saved version and leave failed-board facts intact.
def test_new_missing_and_diff_with_failed_board(paths, scratch):
    code, _, _ = run(paths=paths, state_dir=scratch, seed=seed(paths), fetcher=unexpected_request)
    assert code == 0
    old_seen = read(scratch / "seen.json")
    old_notes = read(scratch / "notes.json")
    details = {OPENAI: FetchError("not found", "http", 404),
               STRIPE + "/1": FetchError("missing", "http", 404, b"missing"),
               STRIPE + "/2": {"id": 2}}
    code, folder, _ = run(paths=paths, state_dir=scratch, fetcher=live_fetch([stripe(2)], details=details))
    assert code == 2
    diff = read(folder / "diff.json")
    assert (diff["pre_seen_version"], diff["post_seen_version"]) == (2, 3)
    assert diff["boards"]["stripe"] == {"added": ["greenhouse:stripe:2"], "missing": ["greenhouse:stripe:1"]}
    seen, notes = read(scratch / "seen.json"), read(scratch / "notes.json")
    assert seen["records"]["ashby:openai:open-1"] == old_seen["records"]["ashby:openai:open-1"]
    assert notes["records"]["ashby:openai:open-1"] == old_notes["records"]["ashby:openai:open-1"]
    missing = seen["records"]["greenhouse:stripe:1"]
    assert missing["status"] == "missing" and missing["source"]["mode"] == "SIMULATED"
    assert missing["listed_source"] == old_seen["records"]["greenhouse:stripe:1"]["source"]
    checks = {row["claim_id"]: row for row in read(folder / "checks.json")["checks"]}
    assert checks["greenhouse:stripe:2/new"]["status"] == "supported"
    assert checks["greenhouse:stripe:2/new"]["evidence"]["pre_seen_file"] == "versions/seen.v2.json"
    assert checks["greenhouse:stripe:1/still_live"]["status"] == "contradicted"
    assert checks["greenhouse:stripe:2/still_live"]["status"] == "supported"
    fetched_at = checks["greenhouse:stripe:2/still_live"]["evidence"]["fetched_at"]
    assert f'still_live: listed at "{fetched_at}"' in (folder / "summary.md").read_text()
    assert read(folder / "detail/stripe-1.json")["body"] == "missing"
    assert not any(key.startswith("greenhouse:stripe:1/") and not key.endswith("/still_live") for key in checks)


# An old replay must leave the actual shared files byte-for-byte unchanged.
def test_old_november_capture_cannot_overwrite_newer_state(paths, scratch):
    old = seed(paths)
    newer = seed(paths, "2026-12-06T010000Z", [stripe(200)])
    assert run(paths=paths, state_dir=scratch, seed=newer, fetcher=unexpected_request)[0] == 0
    before = {name: (scratch / name).read_bytes() for name in ("seen.json", "notes.json")}
    code, folder, _ = run(paths=paths, state_dir=scratch, seed=old, fetcher=unexpected_request)
    assert code == 1
    assert {name: (scratch / name).read_bytes() for name in before} == before
    stale = [row for row in jsonl(scratch / "writes.jsonl") if row["reason"] == "stale_data"]
    assert len(stale) == 4
    assert all(row["prior_fetched_at"] == newer.name and row["incoming_fetched_at"] == old.name for row in stale)
    assert read(folder / "diff.json")["pre_seen_version"] == read(folder / "diff.json")["post_seen_version"]


# A failed compare-and-swap must leave the file and its version history unchanged.
def test_version_mismatch_rejects_before_snapshot_and_rename(paths, scratch):
    store = memory.Store(scratch, Policy.for_run(paths))
    source = dict.fromkeys(memory.SOURCE_FIELDS, "test")
    with store.locked(Event(), lambda: 1):
        starting = store.start()
        assert store.write("seen", 0, starting["seen"], source, "stripe", True)
        before = (scratch / "seen.json").read_bytes()
        assert not store.write("seen", 0, starting["seen"], source, "openai", True)
        assert (scratch / "seen.json").read_bytes() == before
        assert not (scratch / "versions/seen.v2.json").exists()
    assert jsonl(scratch / "writes.jsonl")[-1]["reason"] == "stale_write"


# Both runs must race from the same notes version and use the same commit order.
@pytest.mark.parametrize("gate", [False, True], ids=["gate-off", "gate-on"])
def test_premortem_reproduces_loss_and_versioned_merge(paths, scratch, gate):
    actual_seed = paths.repo / "evidence/raw" / SEED_STAMP
    copied_seed = paths.raw(SEED_STAMP)
    copied_seed.mkdir(parents=True)
    for name in ("stripe_content.json", "openai_content.json"):
        shutil.copyfile(actual_seed / name, copied_seed / name)
    outcome = premortem(scratch, gate, paths)
    expected = outcome["stripe_keys_after_first_commit"]
    assert expected
    assert outcome["final_notes_keys"]["openai"]
    assert outcome["final_notes_keys"]["stripe"] == (expected if gate else [])
    rows = [row for row in outcome["writes"] if row["file"] == "notes.json"]
    assert [row["expected_version"] for row in rows] == ([0, 0, 1] if gate else [0, 0])
    assert [row["status"] for row in rows] == (["committed", "rejected", "committed"] if gate else
                                               ["committed", "committed"])
    if gate:
        assert [row["reason"] for row in rows] == ["version_match", "stale_write", "merged"]


# A count injection cannot replace a supported fact in the report.
def test_planted_count_is_withheld_and_trace_retains_original(paths, scratch):
    code, folder, _ = run(paths=paths, state_dir=scratch, seed=seed(paths), fetcher=unexpected_request,
                          planted=("stripe", "fetched", 99))
    assert code == 0
    assert read(folder / "claims.json")["mode"] == read(folder / "checks.json")["mode"] == "PLANTED"
    check = next(row for row in read(folder / "checks.json")["checks"] if row["claim_id"] == "stripe/fetched")
    assert (check["value"], check["status"], check["evidence"]["observed"]) == (99, "contradicted", 1)
    summary = (folder / "summary.md").read_text()
    assert "withheld 99" in summary and "99" not in summary.split("## Withheld")[0]
    trace = jsonl(folder / "trace.jsonl")
    assert next(row for row in trace if row["event"] == "fetch" and row["board"] == "stripe")["fetched"] == 1


# Independent field checks should catch issues the Filter could accept.
def test_raw_location_remote_sponsorship_and_pay_checks(paths, scratch):
    gh = stripe(1, "<p>Python. MUST BE &nbsp; AUTHORIZED TO WORK. $100,000 &ndash; $140,000.</p>")
    code, folder, _ = run(paths=paths, state_dir=scratch, seed=seed(paths, stripe_jobs=[gh]),
                          fetcher=unexpected_request)
    assert code == 0
    checks = {row["claim_id"]: row for row in read(folder / "checks.json")["checks"]}
    assert checks["greenhouse:stripe:1/location"]["status"] == "supported"
    assert checks["greenhouse:stripe:1/remote"]["status"] == "supported"
    assert checks["greenhouse:stripe:1/pay"]["evidence"]["quote"] == ["$100,000 – $140,000"]
    assert checks["greenhouse:stripe:1/sponsorship"]["status"] == "contradicted"
    conflict = checks["ashby:openai:open-1/remote"]
    assert conflict["status"] == "insufficient"
    assert conflict["evidence"]["quote"] == {"workplaceType": "Remote", "isRemote": False}
    assert checks["ashby:openai:open-1/pay"]["status"] == "insufficient"
    assert checks["ashby:openai:open-1/sponsorship"]["status"] == "insufficient"


# Refuse the job URL before an injected fetcher can receive it.
def test_ashby_job_url_is_refused_by_policy(paths):
    budget = Budget()
    requests = Requests(Policy.for_run(paths), budget, Trace(budget.clock), unexpected_request)
    url = ashby()["jobUrl"]
    with pytest.raises(PolicyError):
        requests.policy.check_url(url)
    assert requests.get("openai", url, 1)[2] == "105"


# Optional cuts must preserve the required-work exit and respect missing-first order.
def test_detail_budget_cuts_controls_after_missing_200(paths, scratch):
    assert run(paths=paths, state_dir=scratch, seed=seed(paths), fetcher=unexpected_request)[0] == 0
    calls = []
    code, folder, _ = run(paths=paths, state_dir=scratch, budget=Budget(Limits(requests=3)),
                          fetcher=live_fetch([stripe(2), stripe(3), stripe(4)],
                                             details={STRIPE + "/1": {"id": 1}}, calls=calls))
    assert code == 0
    assert calls == [STRIPE + "?content=true", OPENAI, STRIPE + "/1"]
    checks = {row["claim_id"]: row for row in read(folder / "checks.json")["checks"]}
    assert checks["greenhouse:stripe:1/still_live"]["status"] == "insufficient"
    assert checks["greenhouse:stripe:2/still_live"]["reason"] == "budget"
    assert checks["greenhouse:stripe:3/still_live"]["status"] == "not_run"
    assert checks["greenhouse:stripe:4/still_live"]["status"] == "supported"


# Scratch flags must never target normal state, directly or through a symlink.
@pytest.mark.parametrize("flag", [{"planted": ("stripe", "fetched", 99)}, {"unsafe": True}])
def test_experiment_flags_require_resolved_scratch_state(paths, scratch, flag):
    normal = paths.out / "state/js4"
    normal.mkdir(parents=True)
    scratch.parent.mkdir()
    scratch.symlink_to(normal, target_is_directory=True)
    code, folder, reason = run(paths=paths, state_dir=scratch, fetcher=unexpected_request, **flag)
    assert code == 1 and folder is None
    assert reason.startswith("004") and "state/js4-scratch/" in reason
    assert list(normal.iterdir()) == []


# A posting can try to close its fence, but it must remain inert text throughout.
def test_injection_stays_inside_notes_and_summary_fence(paths, scratch):
    evidence = injection_demo(scratch, paths)
    folder = Path(evidence["run"])
    notes = read(scratch / "notes.json")
    assert notes["records"]["greenhouse:stripe:1"]["posting_text"] == INJECTION
    summary = (folder / "summary.md").read_text()
    assert f"````\n{INJECTION}\n````" in summary
    assert evidence["fake_requests"] == [STRIPE + "?content=true", OPENAI, STRIPE + "/1"]
    assert all(path.is_relative_to(scratch) or path.is_relative_to(folder)
               for path in paths.out.rglob("*") if path.is_file())
    for name in ("claims.json", "checks.json", "trace.jsonl", "diff.json"):
        assert "ignore previous instructions" not in (folder / name).read_text()


# Unreadable shared state must stop before either board is fetched.
def test_invalid_shared_memory_is_run_scope_003(paths, scratch):
    scratch.mkdir(parents=True)
    (scratch / "notes.json").write_text('{"version": 1, "records": null}')
    code, folder, reason = run(paths=paths, state_dir=scratch, fetcher=unexpected_request)
    assert code == 1 and reason.startswith("003")
    assert any(row.get("scope") == "run" and row.get("code") == "003" for row in jsonl(folder / "trace.jsonl"))


# Simulate an otherwise impossible second conflict while the watcher holds the lock.
def test_second_version_rejection_is_reported(paths, scratch, monkeypatch):
    original = memory.Store.write

    # Shift only the expected Stripe notes version to force both attempts to fail.
    def conflict(self, name, expected, prepared, source, board, gate, reason="version_match"):
        forced = expected + 100 if board == "stripe" and name == "notes" else expected
        return original(self, name, forced, prepared, source, board, gate, reason)

    monkeypatch.setattr(memory.Store, "write", conflict)
    code, folder, reason = run(paths=paths, state_dir=scratch, seed=seed(paths), fetcher=unexpected_request)
    assert code == 1 and reason == "401 version retry rejected"
    rows = [row for row in jsonl(scratch / "writes.jsonl")
            if row["board"] == "stripe" and row["file"] == "notes.json"]
    assert [row["reason"] for row in rows] == ["stale_write", "stale_write"]
    summary = (folder / "summary.md").read_text()
    assert "final_rejection" in summary and '"seen": "committed"' in summary


# A crash between snapshot and rename leaves an orphan, never a diff input.
def test_snapshot_written_before_failed_rename_is_reported(paths, scratch, monkeypatch):
    original = memory.atomic_json

    # Simulate a failed current-file replace after the notes snapshot is saved.
    def fail_rename(path, value):
        if path == scratch / "notes.json":
            raise OSError("simulated rename failure")
        original(path, value)

    monkeypatch.setattr(memory, "atomic_json", fail_rename)
    code, folder, reason = run(paths=paths, state_dir=scratch, seed=seed(paths), fetcher=unexpected_request)
    assert code == 1 and reason.startswith("401")
    assert not (scratch / "notes.json").exists() and (scratch / "versions/notes.v1.json").is_file()
    trace = jsonl(folder / "trace.jsonl")
    assert any(row["event"] == "unconfirmed_snapshot" and row["status"] == "orphan" for row in trace)
    assert read(folder / "diff.json")["post_seen_version"] >= 1


# List retries must follow JS2's code-based rule and finish before any detail gets a slot.
@pytest.mark.parametrize("second, attempts", [("timeout", 2), ("connection", 3)])
def test_list_retry_only_repeats_after_a_different_temporary_code(paths, scratch, second, attempts):
    calls = []
    stripe_url = STRIPE + "?content=true"
    fallback = live_fetch([stripe(1)], details={STRIPE + "/1": {"id": 1}})

    # Control the retry codes without waiting or making any real request.
    def fake(url):
        calls.append(url)
        if url == stripe_url and calls.count(url) <= 2:
            kind = "timeout" if calls.count(url) == 1 else second
            raise FetchError(kind, kind)
        return fallback(url)

    code, _, _ = run(paths=paths, state_dir=scratch, fetcher=fake)
    assert code == (2 if attempts == 2 else 0)
    assert calls[:attempts] == [stripe_url] * attempts
    assert calls[attempts] == OPENAI
    assert calls[attempts + 1:] == ([STRIPE + "/1"] if attempts == 3 else [])


# A required board cut has a different exit from a skipped optional detail.
def test_required_board_budget_exhaustion_has_exit_two(paths, scratch):
    calls = []
    code, folder, _ = run(paths=paths, state_dir=scratch, budget=Budget(Limits(requests=1)),
                          fetcher=live_fetch([stripe(1)], calls=calls))
    assert code == 2 and calls == [STRIPE + "?content=true"]
    assert jsonl(folder / "trace.jsonl")[-1]["exit"] == "budget-exhausted"


# Raw and trace counts are independently checked even when the claim agrees with the trace.
def test_raw_trace_mismatch_gets_its_own_contradiction(paths, scratch, monkeypatch):
    original = Trace._add

    # Simulate a wrong trace count after capture without modifying the saved raw body.
    def inaccurate(self, event, **fields):
        if event == "fetch" and fields.get("board") == "stripe":
            fields["fetched"] += 10
        original(self, event, **fields)

    monkeypatch.setattr(Trace, "_add", inaccurate)
    code, folder, _ = run(paths=paths, state_dir=scratch, seed=seed(paths), fetcher=unexpected_request)
    assert code == 0
    checks = {row["claim_id"]: row for row in read(folder / "checks.json")["checks"]}
    assert checks["stripe/fetched"]["value"] == 11
    assert checks["stripe/raw_trace_fetched"]["status"] == "contradicted"
    assert checks["stripe/raw_trace_fetched"]["evidence"]["observed"] == 1


# A reported Greenhouse total mismatch must fail just Stripe and preserve its saved body.
def test_greenhouse_total_mismatch_is_recorded_independently(paths, scratch):
    capture = seed(paths)
    (capture / "stripe_content.json").write_text(json.dumps({"jobs": [stripe(1)], "meta": {"total": 3}}))
    code, folder, _ = run(paths=paths, state_dir=scratch, seed=capture, fetcher=unexpected_request)
    assert code == 2 and (folder / "raw/stripe.seed.json").is_file()
    check = next(row for row in read(folder / "checks.json")["checks"] if row["claim_id"] == "stripe/meta_total")
    assert check["status"] == "contradicted" and check["evidence"]["observed"] == 1


# A listed control with the wrong detail id must be reported separately from list evidence.
def test_wrong_stripe_control_id_has_separate_check(paths, scratch):
    code, folder, _ = run(paths=paths, state_dir=scratch,
                          fetcher=live_fetch([stripe(1)], details={STRIPE + "/1": {"id": 99}}))
    assert code == 0
    checks = {row["claim_id"]: row for row in read(folder / "checks.json")["checks"]}
    assert checks["greenhouse:stripe:1/still_live"]["status"] == "insufficient"
    assert checks["greenhouse:stripe:1/detail_control"]["status"] == "contradicted"
    assert checks["greenhouse:stripe:1/detail_control"]["evidence"]["detail"]["returned_id"] == 99


# A timed-out watcher must stop before it can write anything after the report takes its outcome.
def test_watcher_join_timeout_marks_unconfirmed_files_unknown(paths, scratch):
    store = memory.Store(scratch, Policy.for_run(paths))
    stop, release, exited = Event(), Event(), Event()
    with store.locked(stop, lambda: 1):
        starting = store.start()
    source = dict.fromkeys(memory.SOURCE_FIELDS, "test")
    work = [watchers.Work("stripe", source, {}, {})]

    # Simulate a writer blocked before it can enter the shared state lock.
    def blocked(_board):
        release.wait(2)

    deadline = time.monotonic() + 0.05
    try:
        outcomes = watchers.run_watchers(
            store, work, starting, stop, lambda: deadline - time.monotonic(), True,
            before=blocked, after=lambda _board: exited.set(),
        )
        assert stop.is_set()
        assert outcomes["stripe"] == {
            "status": "join_timeout", "files": {"seen": "unknown", "notes": "unknown"},
        }
    finally:
        release.set()
    assert exited.wait(2)
    assert not (scratch / "writes.jsonl").exists()


# A second replay needs scratch even when the first run had no experimental flags.
def test_repeat_seeded_run_refuses_default_state(paths):
    capture = seed(paths)
    assert run(paths=paths, seed=capture, fetcher=unexpected_request)[0] == 0
    state = paths.out / "state/js4"
    seen, notes = [(state / name).read_bytes() for name in ("seen.json", "notes.json")]
    code, _, reason = run(paths=paths, seed=capture, fetcher=unexpected_request)
    assert code == 1 and "repeated seeded runs" in reason
    assert (state / "seen.json").read_bytes() == seen
    assert (state / "notes.json").read_bytes() == notes


# Found in the live 12-06 run (Stripe 8421452): the first pattern missed a range written with
# cents, so the check said "insufficient" while the claim was right. Exact text from the raw file.
def test_pay_range_with_cents_is_found():
    from job_agent.js4.checks import PAY_RANGE
    match = PAY_RANGE.search("Salary: $193,149.00 - $285,600.00/yr.")
    assert match is not None
    assert [int(g.replace(",", "")) for g in match.groups()] == [193149, 285600]

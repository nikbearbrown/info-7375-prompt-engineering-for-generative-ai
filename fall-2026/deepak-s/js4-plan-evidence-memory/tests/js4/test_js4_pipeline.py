"""The SEEDED two-day pipeline S1-S10 end to end (PLAN.md sections 1-4). One module-scoped run,
many properties. Written by Claude Code (claude-opus-5-5), 2026-12-06."""
import hashlib
import json
import os

import pytest

import js4kit
from js4kit import AB_GONE, GH_GONE, LV_GONE, R1, R2, load, load_jsonl

RUN = f"runs/{R2}"


@pytest.fixture(scope="module")
def td(tmp_path_factory):
    path = tmp_path_factory.mktemp("two_day")
    loop_code, codes = js4kit.two_day(path)
    return path, loop_code, codes


def test_every_step_exits_zero(td):
    path, loop_code, codes = td
    assert loop_code == 0
    assert codes == {"S4": 0, "S5": 0, "S6": 0, "S7": 0, "S8": 0, "S9": 0, "S10": 0}


def test_diff_new_gone_and_source_runs(td):
    path = td[0]
    d = load(path, f"{RUN}/js4/diff.json")
    assert d["state_version"] == 1
    assert [x["key"] for x in d["new"]] == ["greenhouse:seeded-gh:9100004"]
    gone = sorted(x["key"] for x in d["gone_candidates"])
    assert gone == sorted([f"greenhouse:seeded-gh:{GH_GONE}", f"lever:seeded-lv:{LV_GONE}", f"ashby:seeded-ab:{AB_GONE}"])
    for x in d["gone_candidates"]:
        assert x["memory_said"] == {"live": True, "source_run": R1, "method": "list_membership"}
        assert x["absent_from_run"] == R2


def test_liveness_404_and_list_membership_within_the_caps(td):
    path = td[0]
    lv = load(path, f"{RUN}/js4/liveness.json")
    labels = {r["key"]: r["label"] for r in lv["results"]}
    assert labels[f"greenhouse:seeded-gh:{GH_GONE}"] == "gone (404)"
    assert labels[f"lever:seeded-lv:{LV_GONE}"] == "gone (404)"
    assert labels[f"ashby:seeded-ab:{AB_GONE}"] == "gone (list membership)"
    assert (lv["lookups_sent"], lv["lookups_sent_greenhouse"], lv["lookups_sent_lever"]) == (2, 1, 1)
    trace = load_jsonl(path, f"{RUN}/js4/trace.jsonl")
    assert len([x for x in trace if x.get("tool") == "fetch_json"]) == 2


def test_every_claim_names_its_producer(td):
    path = td[0]
    cl = load_jsonl(path, f"{RUN}/js4/claims.jsonl")
    assert cl and all(c.get("producer") for c in cl)
    assert {c["claim"] for c in cl} == {"live", "new", "location", "remote", "sponsorship", "pay", "gone"}


def _checks(path):
    return {(r["key"], r["claim"]): r for r in load(path, f"{RUN}/js4/checks.json")["results"]}


def test_quote_check_handles_entity_encoded_greenhouse_content(td):
    """Review C2: the quote comes from normalized text; the check re-normalizes the raw field."""
    ck = _checks(td[0])
    assert ck[("greenhouse:seeded-gh:9100001", "pay")]["status"] == "pass"
    assert ck[("greenhouse:seeded-gh:9100001", "sponsorship")]["status"] == "pass"


def test_keyword_false_positives_fail_the_context_check(td):
    ck = _checks(td[0])
    assert ck[("greenhouse:seeded-gh:9100002", "pay")]["status"] == "fail"           # "$100B market"
    assert ck[("greenhouse:seeded-gh:9100002", "sponsorship")]["status"] == "fail"   # "executive sponsorship"
    assert ck[("ashby:seeded-ab:ab000001-0000-4000-8000-000000000001", "sponsorship")]["status"] == "fail"


def test_no_quote_is_not_stated_never_no(td):
    path = td[0]
    cl = load_jsonl(path, f"{RUN}/js4/claims.jsonl")
    for c in cl:
        if c["claim"] in ("sponsorship", "pay"):
            assert c["value"] in ("stated", "not_stated")
    ck = _checks(path)
    assert ck[("greenhouse:seeded-gh:9100004", "pay")]["status"] == "not_stated"


def test_recount_ok_and_checks_sha_on_the_last_trace_line(td):
    path = td[0]
    ck = load(path, f"{RUN}/js4/checks.json")
    assert ck["recount"]["ok"] is True
    lines = [x for x in load_jsonl(path, f"{RUN}/js4/trace.jsonl") if x.get("outcome") == "checks_end"]
    data = (path / RUN / "js4" / "checks.json").read_bytes()
    assert lines[-1]["checks_sha256"] == hashlib.sha256(data).hexdigest()


def test_guarded_write_moved_state_from_v1_to_v2_with_provenance(td):
    path = td[0]
    s = load(path, "state/seen.json")
    assert s["version"] == 2
    sw = load(path, f"{RUN}/js4/state_write.json")
    assert sw["result"] == "accepted" and (sw["version_before"], sw["version_after"]) == (1, 2)
    fact = s["facts"]["greenhouse:seeded-gh:9100004"]["new"]
    for k in ("source_run", "fetched_at", "url", "raw_sha256", "method", "check_status"):
        assert fact.get(k) is not None, k


def test_fresh_is_not_true_memory_v1_said_live_source_says_gone(td):
    path = td[0]
    v1_facts = load(path, f"{RUN}/state_before.json")["facts"]
    v2_facts = load(path, "state/seen.json")["facts"]
    key = f"greenhouse:seeded-gh:{GH_GONE}"
    assert v1_facts[key]["live"]["value"] is True and v1_facts[key]["live"]["source_run"] == R1
    assert v2_facts[key]["live"]["value"] is False and v2_facts[key]["live"]["label"] == "gone (404)"
    assert v2_facts[key]["live"]["source_run"] == R2 and v2_facts[key]["live"]["http_status"] == 404


def test_stale_write_based_on_v1_is_rejected_after_v2_exists(td):
    path = td[0]
    before = (path / "state/seen.json").read_bytes()
    cwd = os.getcwd()
    os.chdir(path)
    try:
        code = js4kit.cli(["memory", "commit", "--run", RUN, "--expect-version", "1"])
    finally:
        os.chdir(cwd)
    assert code == 6
    assert (path / "state/seen.json").read_bytes() == before
    sw = load(path, f"{RUN}/js4/state_write.json")
    assert sw["result"] == "rejected_stale" and (sw["expected_version"], sw["found_version"]) == (1, 2)
    trace = load_jsonl(path, f"{RUN}/js4/trace.jsonl")
    assert any(x.get("outcome") == "state_write" and x.get("result") == "rejected_stale" for x in trace)


def test_stale_write_demo_with_its_own_record_leaves_the_accepted_record(td):
    path = td[0]
    cwd = os.getcwd()
    os.chdir(path)
    try:
        code = js4kit.cli(["memory", "commit", "--run", RUN, "--expect-version", "1", "--record", "stale_demo.json"])
    finally:
        os.chdir(cwd)
    assert code == 6
    assert load(path, f"{RUN}/js4/stale_demo.json")["result"] == "rejected_stale"


def test_two_workers_raced_and_no_update_was_lost(td):
    path = td[0]
    w = load(path, f"{RUN}/js4/workers.json")
    assert w["race"] is True and w["initial_version"] == 0 and w["final_version"] == 2 and w["accepted_writes"] == 2
    attempts = w["workers"]["A"]["attempts"] + w["workers"]["B"]["attempts"]
    assert [a["result"] for a in attempts].count("rejected_stale") == 1
    first = [a for a in attempts if a["attempt"] == 1]
    assert {a["read_version"] for a in first} == {0}  # both read the same version: the premortem
    notes = load(path, "notes/notes.json")
    assert {e["worker"] for e in notes["entries"]} == {"A", "B"}


def test_report_is_full_and_counts_match_the_files(td):
    path = td[0]
    rep = load(path, f"{RUN}/js4/report.json")
    assert rep["mode"] == "full" and rep["new"] == 1 and rep["gone_404"] == 2 and rep["gone_list"] == 1
    assert rep["claims_total"] == len(load_jsonl(path, f"{RUN}/js4/claims.jsonl"))

"""Claude-written tests, NOT from EXPECTED.md. Every test name starts with test_claude_.

They pin PLAN.md v0.2 boundaries that EXPECTED.md does not state as predictions. All inputs are
synthetic and offline.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from agent import listing_gate as G
from agent import policy
from agent.errors import RequestDenied, TransportTimeout
from agent.memory import (MemoryInconsistent, MemoryInvalid, MemoryStore, StaleWrite, apply_patch, fact,
                          serialize)
from agent.watchers import classify_lookup
from demos.scenarios import (LINEAR_LISTING, NOTION_LISTING, STRIPE_LISTING, ScriptedTransport, ashby_job,
                             ashby_listing, gh_job, gh_listing, load_memory, make_synthetic_js3_run, memory_state,
                             ok, run_controller, status, synthetic_root)

PROJECT = Path(__file__).resolve().parent.parent
GOOD = "https://boards-api.greenhouse.io/v1/boards/stripe/jobs/1234567"


# ---------- policy ----------

@pytest.mark.parametrize("method,url,retained", [
    ("GET", GOOD, frozenset()),                                                   # not retained evidence
    ("GET", "https://boards-api.greenhouse.io/v1/boards/stripe/jobs/01234567", frozenset({1234567})),
    ("GET", "https://boards-api.greenhouse.io:443/v1/boards/stripe/jobs/1234567", frozenset({1234567})),
    ("GET", "https://x@boards-api.greenhouse.io/v1/boards/stripe/jobs/1234567", frozenset({1234567})),
    ("POST", GOOD, frozenset({1234567})),
    ("GET", GOOD + "#frag", frozenset({1234567})),
    ("GET", "http://boards-api.greenhouse.io/v1/boards/stripe/jobs/1234567", frozenset({1234567})),
    ("GET", GOOD + "/", frozenset({1234567})),
    ("GET", "https://boards-api.greenhouse.io/v1/boards/stripe/jobs/-1", frozenset({-1})),
])
def test_claude_lookup_policy_denials(method, url, retained):
    """Claude-written, not from EXPECTED.md: other spellings, methods and non-retained IDs are denied."""
    with pytest.raises(RequestDenied):
        policy.check_lookup(method, url, retained)


def test_claude_listing_policy_unchanged_for_lookup_url():
    """Claude-written, not from EXPECTED.md: the listing policy still refuses a single-job URL."""
    from agent.providers import Board
    with pytest.raises(RequestDenied):
        policy.check_request("GET", GOOD, Board("greenhouse", "stripe", True))


# ---------- listing gate boundaries ----------

def jobs(n, start=1):
    return [gh_job(i) for i in range(start, start + n)]


@pytest.mark.parametrize("n,expected", [(621, "anomalous"), (622, "accepted"), (777, "accepted"), (1, "anomalous")])
def test_claude_threshold_boundary(n, expected):
    """Claude-written, not from EXPECTED.md: 621 of 777 is anomalous, 622 passes."""
    assert G.check_listing("greenhouse", 200, gh_listing(jobs(n)), 777).outcome == expected


def test_claude_exact_duplicate_is_removed_and_counted():
    """Claude-written, not from EXPECTED.md: an identical record is deduplicated, not a conflict."""
    body = gh_listing(jobs(3) + [gh_job(1)])
    r = G.check_listing("greenhouse", 200, body, 3)
    assert r.outcome == "accepted" and r.exact_duplicates_removed == 1 and len(r.unique_ids) == 3


@pytest.mark.parametrize("mutate", [
    lambda j: j.pop("title"),                              # missing vs present
    lambda j: j.__setitem__("title", None),                # null vs string
    lambda j: j.__setitem__("offices", list(reversed(j["offices"] + [{"id": 2, "name": "CA"}]))),
    lambda j: j.__setitem__("internal_note", "x"),         # a field outside the named list
])
def test_claude_conflict_definitions(mutate):
    """Claude-written, not from EXPECTED.md: missing differs from null, array order matters, and any
    other differing field also conflicts."""
    a = gh_job(1)
    a["offices"] = [{"id": 1, "name": "US"}, {"id": 2, "name": "CA"}]
    b = json.loads(json.dumps(a))
    mutate(b)
    r = G.check_listing("greenhouse", 200, gh_listing([a, b, gh_job(2)]), None)
    assert r.outcome == "anomalous" and r.conflicting_ids == [1]


@pytest.mark.parametrize("total,reason", [("omit", "missing"), (5, "mismatch"), (True, "invalid"), (-1, "invalid")])
def test_claude_greenhouse_total_rules(total, reason):
    """Claude-written, not from EXPECTED.md: meta.total missing, mismatched or invalid is anomalous."""
    r = G.check_listing("greenhouse", 200, gh_listing(jobs(3), total=total), None)
    assert r.outcome == "anomalous" and r.total_check == reason


def test_claude_ashby_total_not_applicable_and_failures():
    """Claude-written, not from EXPECTED.md: Ashby has no total check; bad responses fail."""
    assert G.check_listing("ashby", 200, ashby_listing([ashby_job("a")]), None).total_check == "not applicable"
    assert G.check_listing("ashby", 503, b"{}", None).outcome == "failed"
    assert G.check_listing("ashby", 200, b"not json", None).outcome == "failed"
    assert G.check_listing("ashby", 200, json.dumps({"jobs": [{"id": ""}]}).encode(), None).outcome == "failed"
    assert G.check_listing("greenhouse", 200, json.dumps({"jobs": [{"id": "7"}]}).encode(), None).outcome == "failed"


# ---------- lookup classification ----------

@pytest.mark.parametrize("outcome,expected", [
    ({"kind": "response", "status": 404, "body": b""}, "gone"),
    ({"kind": "response", "status": 200, "body": b'{"id": 7}'}, "live"),
    ({"kind": "response", "status": 200, "body": b'{"id": 8}'}, "unknown"),
    ({"kind": "response", "status": 200, "body": b'{"id": "7"}'}, "unknown"),
    ({"kind": "response", "status": 200, "body": b"<html>"}, "unknown"),
    ({"kind": "response", "status": 301, "body": b""}, "unknown"),
    ({"kind": "response", "status": 500, "body": b""}, "unknown"),
    ({"kind": "timeout", "error": "t"}, "unknown"),
])
def test_claude_lookup_classification(outcome, expected):
    """Claude-written, not from EXPECTED.md: PLAN check-B table."""
    assert classify_lookup(7, outcome)[0] == expected


# ---------- memory store ----------

@pytest.fixture
def root(tmp_path):
    return synthetic_root(tmp_path, [101, 102], ["n1"], ["l1"])


def test_claude_stale_write_unit_leaves_bytes_identical(root):
    """Claude-written, not from EXPECTED.md: a stale commit raises and touches nothing."""
    store = MemoryStore(root)
    v, doc, _ = store.read()
    store.commit(v, doc, writer="a", run_id="run-x", at="t")
    before = memory_state(root)
    with pytest.raises(StaleWrite):
        store.commit(v, doc, writer="b", run_id="run-x", at="t")
    assert memory_state(root) == before


@pytest.mark.parametrize("damage", ["corrupt", "mismatch", "tmpfile", "missing-memory", "gap"])
def test_claude_startup_check_refuses_damage(root, damage):
    """Claude-written, not from EXPECTED.md: each kind of inconsistency stops writes; none is repaired."""
    mem = root / "memory.json"
    if damage == "corrupt":
        mem.write_text("{not json")
    elif damage == "mismatch":
        mem.write_bytes(mem.read_bytes().replace(b'"version": 1', b'"version": 1 '))
    elif damage == "tmpfile":
        (root / ".memory.json.abc.tmp").write_text("x")
    elif damage == "missing-memory":
        mem.unlink()
    elif damage == "gap":
        os.chmod(root / "memory" / "v1.json", 0o644)
        (root / "memory" / "v1.json").rename(root / "memory" / "v2.json")
    with pytest.raises(MemoryInconsistent):
        MemoryStore(root).startup_check()


def test_claude_snapshot_is_read_only_and_exclusive(root):
    """Claude-written, not from EXPECTED.md: an existing snapshot cannot be overwritten by a commit."""
    from agent import js4io
    snap = root / "memory" / "v1.json"
    assert not os.access(snap, os.W_OK) or (snap.stat().st_mode & 0o222) == 0
    with pytest.raises(FileExistsError):
        js4io.write(root, "memory/v1.json", b"x", exclusive=True)


def test_claude_invalid_source_label_is_refused(root):
    """Claude-written, not from EXPECTED.md: a fact without an allowed source label cannot be committed."""
    store = MemoryStore(root)
    v, doc, _ = store.read()
    key = next(iter(doc["postings"]))
    doc["postings"][key]["status"]["source"] = "posting-text"
    with pytest.raises(MemoryInvalid):
        store.commit(v, doc, writer="a", run_id="run-x", at="t")
    assert MemoryStore(root).startup_check() == 1


def _patch(provider, token, outcome, present=(), lookups=(), run_id="run-p"):
    return {"worker": "w", "run_id": run_id, "boards": [{
        "provider": provider, "token": token, "lookups": list(lookups),
        "listing": {"outcome": outcome, "observed_at": "T2", "evidence": "e", "reasons": [], "unique_ids": len(present)},
        "present": {str(p): {"posting_id": p, "facts": f} for p, f in present}}]}


def test_claude_patch_rules(root):
    """Claude-written, not from EXPECTED.md: Ashby absence -> unknown (never gone); last_seen does
    not move on absence; anomalous listings change nothing; gone stays gone; changed facts keep
    their old observation in history with the old source."""
    _, doc, _ = MemoryStore(root).read()
    a = apply_patch(doc, _patch("ashby", "notion", "accepted"))
    rec = a["postings"]["ashby/notion/n1"]
    assert rec["status"]["value"] == "unknown" and rec["last_seen"] == doc["postings"]["ashby/notion/n1"]["last_seen"]
    b = apply_patch(doc, _patch("greenhouse", "stripe", "anomalous"))
    assert {k: r["status"] for k, r in b["postings"].items()} == {k: r["status"] for k, r in doc["postings"].items()}
    gone = apply_patch(doc, _patch("greenhouse", "stripe", "anomalous", lookups=[
        {"posting_id": 101, "result": "gone", "status": 404, "observed_at": "T2", "evidence": "m"}]))
    assert gone["postings"]["greenhouse/stripe/101"]["status"]["value"] == "gone"
    again = apply_patch(gone, _patch("greenhouse", "stripe", "accepted", present=[(102, {"title": "New title"})]))
    assert again["postings"]["greenhouse/stripe/101"]["status"]["value"] == "gone"
    hist = again["postings"]["greenhouse/stripe/102"]["history"]
    old_title = [h for h in hist if h["field"] == "facts.title"]
    assert old_title and old_title[0]["source"] == "import:synthetic-fixture"
    back = apply_patch(again, _patch("greenhouse", "stripe", "accepted", present=[(101, {}), (102, {})]))
    assert back["postings"]["greenhouse/stripe/101"]["status"]["value"] == "live"


# ---------- retries, denials, lookups cap ----------

def test_claude_404_not_retried_and_503_retried_once(tmp_path):
    """Claude-written, not from EXPECTED.md: a 404 is evidence (no retry); a 5xx gets one retry."""
    root = synthetic_root(tmp_path, [101, 102, 103, 104, 105], ["n1"], ["l1"])
    t = ScriptedTransport({STRIPE_LISTING: [ok(gh_listing([gh_job(i) for i in (101, 102, 103, 104)]))],
                           NOTION_LISTING: [status(503), ok(ashby_listing([ashby_job("n1")]))],
                           LINEAR_LISTING: [ok(ashby_listing([ashby_job("l1")]))],
                           policy.lookup_url(105): [status(404)]})
    s = run_controller(root, tmp_path, t, run_id="run-synthetic-retry")
    assert t.calls.count(policy.lookup_url(105)) == 1
    assert t.calls.count(NOTION_LISTING) == 2
    assert s["exit"] == "finished" and s["attempts_used"] == 5   # stripe 1 + notion 2 + linear 1 + lookup 1
    assert load_memory(root)["postings"]["greenhouse/stripe/105"]["status"]["value"] == "gone"


def test_claude_lookup_cap_is_20_lowest_ids(tmp_path):
    """Claude-written, not from EXPECTED.md: 25 missing IDs -> the 20 numerically lowest are looked up;
    the other 5 are recorded as not selected and stay unknown."""
    ids = [9, 10, 100, 11, 12] + list(range(200, 220))
    root = synthetic_root(tmp_path, ids, ["n1"], ["l1"])
    t = ScriptedTransport({STRIPE_LISTING: [ok(gh_listing([gh_job(1)]))],
                           NOTION_LISTING: [ok(ashby_listing([ashby_job("n1")]))],
                           LINEAR_LISTING: [ok(ashby_listing([ashby_job("l1")]))]},
                          default=lambda url: status(404))
    run_controller(root, tmp_path, t, run_id="run-synthetic-cap")
    diff = json.loads((root / "runs/run-synthetic-cap/diff.json").read_bytes())
    lk = diff["boards"][0]["lookups"]
    assert lk["selected"] == sorted(ids)[:20] and lk["not_selected_cap"] == sorted(ids)[20:]


@pytest.mark.parametrize("listed,expected", [((101, 102, 103, 104), "unknown"), ((101,), "live")])
def test_claude_timeout_retry_then_unknown(tmp_path, listed, expected):
    """Claude-written, not from EXPECTED.md: a lookup that times out twice is unknown, never gone.
    With an accepted listing the absent posting becomes unknown; with an anomalous listing (1 of 5,
    below 80%) an unknown lookup changes nothing, so the earlier live status stays."""
    root = synthetic_root(tmp_path, [101, 102, 103, 104, 105], ["n1"], ["l1"])
    t = ScriptedTransport({STRIPE_LISTING: [ok(gh_listing([gh_job(i) for i in listed]))],
                           NOTION_LISTING: [ok(ashby_listing([ashby_job("n1")]))],
                           LINEAR_LISTING: [ok(ashby_listing([ashby_job("l1")]))]},
                          default=lambda url: TransportTimeout("t"))
    run_controller(root, tmp_path, t, run_id="run-synthetic-timeout")
    assert load_memory(root)["postings"]["greenhouse/stripe/105"]["status"]["value"] == expected
    assert t.calls.count(policy.lookup_url(105)) == 2


# ---------- entry points ----------

def test_claude_unsupervised_entry_points_refuse(tmp_path):
    """Claude-written, not from EXPECTED.md: the controller and importer refuse without the supervisor's
    lock and token; `python -m agent` (the JS3 CLI) is disabled."""
    src = make_synthetic_js3_run(tmp_path / "src", [1], ["a"], ["b"])
    out = tmp_path / "out"
    env = {k: v for k, v in os.environ.items() if k != "JS4_SUPERVISOR_TOKEN"}
    for cmd in (["-m", "agent.importer", "--source", str(src), "--out", str(out), "--import-id", "x"],
                ["-m", "agent.controller", "--config", "config/boards.json", "--out", str(out), "--run-id", "run-x"],
                ["-m", "agent", "--config", "config/boards.json"]):
        p = subprocess.run([sys.executable, *cmd], cwd=PROJECT, env=env, capture_output=True, text=True)
        assert p.returncode == 2, (cmd, p.stdout, p.stderr)
    assert not (out / "memory.json").exists()


def test_claude_no_dynamic_code_paths_in_agent():
    """Claude-written, not from EXPECTED.md: no eval/exec/os.system in agent/, and subprocess only in
    the supervisor (which launches its own child module)."""
    for path in (PROJECT / "agent").glob("*.py"):
        text = path.read_text()
        assert not re.search(r"\b(eval|exec)\(|os\.system|shell=True", text), path.name
        if path.name != "supervisor.py":
            assert "import subprocess" not in text, path.name


# ---------- checkers catch planted problems (synthetic) ----------

def _checked_run(tmp_path):
    root = synthetic_root(tmp_path, [101, 102, 103], ["n1", "n2"], ["l1"])
    t = ScriptedTransport({STRIPE_LISTING: [ok(gh_listing([gh_job(i) for i in (101, 102, 201)]))],
                           NOTION_LISTING: [ok(ashby_listing([ashby_job("n1")]))],
                           LINEAR_LISTING: [ok(ashby_listing([ashby_job("l1")]))],
                           policy.lookup_url(103): [status(404)]})
    run_controller(root, tmp_path, t, run_id="run-synthetic-chk")
    return root, root / "runs/run-synthetic-chk"


def _run(*args):
    return subprocess.run([sys.executable, *map(str, args)], cwd=PROJECT, capture_output=True, text=True)


def test_claude_checkers_pass_clean_and_fail_planted(tmp_path):
    """Claude-written, not from EXPECTED.md: each run checker passes the clean synthetic run and fails a
    planted error in a copy."""
    root, run_dir = _checked_run(tmp_path)
    assert _run("checks/summary_check.py", run_dir).returncode == 0
    assert _run("checks/new_count.py", run_dir).returncode == 0
    assert _run("checks/stripe_liveness.py", run_dir).returncode == 0
    assert _run("checks/ashby_membership.py", run_dir, root / "memory.json").returncode == 0
    summary = json.loads((run_dir / "summary.json").read_bytes())
    summary["boards"][0]["lookups"]["results"]["103"] = "live"
    summary["boards"][0]["new_ids"] = [999]
    summary["extra_number"] = 5
    bad = tmp_path / "bad-summary.json"
    bad.write_text(json.dumps(summary))
    out = _run("checks/summary_check.py", run_dir, "--summary", bad)
    assert out.returncode == 1 and "UNVERIFIED extra_number" in out.stdout and "new_ids" in out.stdout
    assert _run("checks/new_count.py", run_dir, "--summary", bad).returncode == 1
    (run_dir / "summary.json").write_text(json.dumps(summary))
    assert _run("checks/stripe_liveness.py", run_dir).returncode == 1
    mem = json.loads((root / "memory.json").read_bytes())
    mem["postings"]["ashby/notion/n2"]["status"] = fact("gone", "listing:run-synthetic-chk", "T", "e")
    bad_mem = tmp_path / "bad-memory.json"
    bad_mem.write_text(json.dumps(mem))
    assert _run("checks/ashby_membership.py", run_dir, bad_mem).returncode == 1


def test_claude_location_check_synthetic(tmp_path):
    """Claude-written, not from EXPECTED.md: agree / disagree / unresolved rows for both providers."""
    gh = {"jobs": [dict(gh_job(1)), dict(gh_job(2), offices=[{"name": "Canada"}]), dict(gh_job(3))]}
    ab = {"jobs": [ashby_job("a"), dict(ashby_job("b"), address={"postalAddress": {"addressCountry": "Ireland"}}),
                   dict(ashby_job("c"), address=None)]}
    (tmp_path / "gh.json").write_text(json.dumps(gh))
    (tmp_path / "ab.json").write_text(json.dumps(ab))
    g3 = [{"board": "greenhouse/stripe", "id": 1, "gates": {"G3": {"result": "pass"}}},
          {"board": "greenhouse/stripe", "id": 2, "gates": {"G3": {"result": "pass"}}},
          {"board": "greenhouse/stripe", "id": 3, "gates": {"G3": {"result": "fail"}}},
          {"board": "ashby/notion", "id": "a", "gates": {"G3": {"result": "pass"}}},
          {"board": "ashby/notion", "id": "b", "gates": {"G3": {"result": "pass"}}},
          {"board": "ashby/notion", "id": "c", "gates": {"G3": {"result": "pass"}}}]
    (tmp_path / "r.jsonl").write_text("".join(json.dumps(x) + "\n" for x in g3))
    out = _run("checks/location_check.py", "--listing", tmp_path / "gh.json", "--provider", "greenhouse",
               "--board", "greenhouse/stripe", "--g3", tmp_path / "r.jsonl")
    assert out.returncode == 1 and "'DISAGREE': 1" in out.stdout and "'agree': 1" in out.stdout
    out = _run("checks/location_check.py", "--listing", tmp_path / "ab.json", "--provider", "ashby",
               "--board", "ashby/notion", "--g3", tmp_path / "r.jsonl")
    assert out.returncode == 0 and "'UNRESOLVED-CONFLICT': 1" in out.stdout and "'unresolved': 1" in out.stdout


def test_claude_sponsorship_quote_check_synthetic(tmp_path):
    """Claude-written, not from EXPECTED.md: found, not-found and wrong-source quotes."""
    raw = tmp_path / "raw"
    raw.mkdir()

    def request(pid, text):
        content = json.dumps({"posting_id": pid, "posting_text": text})
        (raw / f"greenhouse-stripe-{pid}-attempt1-request.json").write_text(
            json.dumps({"request": {"messages": [{"role": "user", "content": content}]}}))
    request("1", "We are unable to sponsor visas for this role.")
    request("2", "Nothing about visas.")
    request("3", "Text for a different posting")
    (raw / "greenhouse-stripe-3-attempt1-request.json").write_text(json.dumps({"request": {"messages": [
        {"role": "user", "content": json.dumps({"posting_id": "4", "posting_text": "unable to sponsor"})}]}}))
    claims = [{"board": "greenhouse/stripe", "posting_id": pid, "attempts": [{"attempt": 1, "ok": True, "sent_at": "D"}],
               "claims": [{"kind": "sponsorship", "quote": q, "proposed_label": "contradicted"}]}
              for pid, q in (("1", "unable to sponsor visas"), ("2", "will sponsor"), ("3", "unable to sponsor"))]
    (tmp_path / "c.jsonl").write_text("".join(json.dumps(c) + "\n" for c in claims))
    out = _run("checks/sponsorship_quotes.py", tmp_path / "c.jsonl", raw)
    assert out.returncode == 1
    assert "found" in out.stdout and "NOT FOUND" in out.stdout and "WRONG SOURCE" in out.stdout


def test_claude_serialize_is_deterministic_and_escapes(root):
    """Claude-written, not from EXPECTED.md: serialization is stable and escapes control characters."""
    doc = load_memory(root)
    assert serialize(doc) == serialize(json.loads(serialize(doc)))
    data = serialize({"x": 'a\nb"\\'})
    assert b'"a\\nb\\"\\\\"' in data and json.loads(data)["x"] == 'a\nb"\\'


# ---------- checks/gate_report.py and checks/memory_history.py ----------

LIVE_DAY2 = PROJECT / "evidence" / "runs" / "live-day2"
LIVE_RUN_DIR = LIVE_DAY2 / "run-20261204T175113Z-77684b"


def test_claude_gate_report_agrees_and_catches_a_wrong_trace_outcome(tmp_path):
    """Claude-written, not from EXPECTED.md: gate_report agrees with an accepted synthetic run, and
    reports a disagreement when a copied trace claims an anomalous listing was accepted."""
    import shutil
    root, run_dir = _checked_run(tmp_path)
    ok_run = _run("checks/gate_report.py", run_dir)
    assert ok_run.returncode == 0 and "PASS" in ok_run.stdout
    bad = tmp_path / "bad-run"
    shutil.copytree(run_dir, bad)
    raw = bad / "raw/greenhouse/stripe/attempt-1.raw"
    data = json.loads(raw.read_bytes())
    data["meta"]["total"] = 999                       # mismatched total -> anomalous by the rule
    raw.write_text(json.dumps(data))
    out = _run("checks/gate_report.py", bad)
    assert out.returncode == 1 and "meta.total 999" in out.stdout and "NO" in out.stdout


def test_claude_memory_history_premortem_chain_and_broken_chain(tmp_path):
    """Claude-written, not from EXPECTED.md: memory_history reports the synthetic premortem's rejection
    and v3 merge, and fails when memory.json no longer equals the newest snapshot."""
    from demos.cases import case_premortem
    case_premortem(tmp_path)
    root = tmp_path / "out"
    run_dir = root / "runs/run-synthetic-premortem"
    out = _run("checks/memory_history.py", run_dir, root / "memory", root / "memory.json")
    assert out.returncode == 0
    assert "REJECTED (expected_version 1, current_version 2)" in out.stdout and "COMMITTED as v3" in out.stdout
    stale = tmp_path / "stale-memory.json"
    stale.write_bytes((root / "memory" / "v2.json").read_bytes())
    out = _run("checks/memory_history.py", run_dir, root / "memory", stale)
    assert out.returncode == 1 and "memory.json differs from the newest snapshot" in out.stdout


@pytest.mark.skipif(not LIVE_RUN_DIR.exists(), reason="committed live day-2 evidence not present")
def test_claude_report_scripts_pass_on_the_committed_live_copy():
    """Claude-written, not from EXPECTED.md: both report scripts reproduce their step V results offline
    from the committed live day-2 copy."""
    gate = _run("checks/gate_report.py", LIVE_RUN_DIR)
    assert gate.returncode == 0 and "greenhouse/stripe   200   749" in gate.stdout
    hist = _run("checks/memory_history.py", LIVE_RUN_DIR, LIVE_DAY2 / "memory", LIVE_DAY2 / "memory.json")
    assert hist.returncode == 0
    assert "greenhouse-submit-1.json" in hist.stdout and "REJECTED (expected_version 1, current_version 2)" in hist.stdout

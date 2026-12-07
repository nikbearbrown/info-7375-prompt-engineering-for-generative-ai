"""SYNTHETIC / OFFLINE demonstrations of the EXPECTED.md cases (Claude-written).

Each case_* function builds its own synthetic memory and inputs under `tmp`, runs the real
JS4 code path, and returns a JSON-serializable record of what happened. tests/test_expected_cases.py
asserts Tushar's predictions against these records; demos/run_expected_cases.py saves them
under evidence/expected-cases/. No case opens a socket or calls a model.
"""

import json
import shutil
import subprocess
import sys
import threading
from pathlib import Path

from agent import PROJECT_DIR, js4limits, providers
from agent import policy
from agent.errors import RequestDenied
from agent.memory import MemoryInconsistent, MemoryStore, apply_patch
from agent.supervisor import supervise
from agent.transport import send_lookup

from .scenarios import (FIXED_NOW, INJECTION, LABEL, LINEAR_LISTING, NOTION_LISTING, STRIPE_LISTING,
                        ScriptedTransport, ashby_job, ashby_listing, config_file, duplicate_keys, gh_job,
                        gh_listing, load_memory, memory_state, ok, run_controller, sha, status, synthetic_root)

PY = sys.executable


def _clean(summary: dict) -> dict:
    return {k: v for k, v in summary.items() if not k.startswith("_")}


# ---------- cases 1-3: the premortem ----------

def case_premortem(tmp: Path) -> dict:
    root = synthetic_root(tmp, [101, 102, 103, 104, 105], ["n1", "n2", "n3"], ["l1", "l2"])
    v1 = load_memory(root)
    gh_committed = threading.Event()
    seen = {"submits": []}

    def before_submit(worker, try_no, base_version):
        seen["submits"].append({"worker": worker, "try": try_no, "base_version": base_version})
        if worker == "ashby" and try_no == 1:
            gh_committed.wait(10)          # force the order: Greenhouse commits v2 first
            seen["before_stale_submit"] = memory_state(root)

    def after_reject(worker, try_no, err):
        seen["after_rejection"] = memory_state(root)
        seen["rejection"] = {"worker": worker, "try": try_no, "expected_version": err.expected,
                             "current_version": err.current, "message": str(err)}

    def after_commit(worker, committed):
        if worker == "greenhouse":
            gh_committed.set()

    transport = ScriptedTransport({
        STRIPE_LISTING: [ok(gh_listing([gh_job(i) for i in (101, 102, 103, 104, 105, 201, 202)]))],
        NOTION_LISTING: [ok(ashby_listing([ashby_job(i) for i in ("n1", "n2", "n3", "n4")]))],
        LINEAR_LISTING: [ok(ashby_listing([ashby_job(i) for i in ("l1", "l2", "l3")]))]})
    summary = run_controller(root, tmp, transport, run_id="run-synthetic-premortem",
                             hooks={"before_submit": before_submit, "after_reject": after_reject,
                                    "after_commit": after_commit})
    raw = (root / "memory.json").read_bytes()
    final = json.loads(raw)
    run_dir = root / "runs" / "run-synthetic-premortem"
    rejected_request = json.loads((run_dir / "writes" / "ashby-submit-1.json").read_bytes())
    originals = sorted(v1["postings"])
    additions = {"greenhouse": ["greenhouse/stripe/201", "greenhouse/stripe/202"],
                 "ashby": ["ashby/notion/n4", "ashby/linear/l3"]}
    return {
        "label": LABEL,
        "root": str(root),
        "submits": seen["submits"],
        "rejection": seen.get("rejection"),
        "rejected_request": {"path": str((run_dir / "writes" / "ashby-submit-1.json").relative_to(root)),
                             "worker": rejected_request["worker"], "base_version": rejected_request["base_version"]},
        "state_before_stale_submit": seen.get("before_stale_submit"),
        "state_after_rejection": seen.get("after_rejection"),
        "final_version": final["version"],
        "final_state": memory_state(root),
        "v3_snapshot_equals_memory": (root / "memory" / "v3.json").exists()
                                      and (root / "memory" / "v3.json").read_bytes() == raw,
        "commits": final["commits"],
        "original_keys_all_present": all(k in final["postings"] for k in originals),
        "originals_unchanged_first_seen": all(final["postings"][k]["first_seen"] == v1["postings"][k]["first_seen"]
                                              for k in originals),
        "original_sources": sorted({final["postings"][k]["first_seen"]["source"] for k in originals}),
        "original_observed_at": sorted({final["postings"][k]["first_seen"]["observed_at"] for k in originals}),
        "additions": {w: {k: {"present": k in final["postings"],
                              "first_seen": final["postings"].get(k, {}).get("first_seen")} for k in keys}
                      for w, keys in additions.items()},
        "posting_count": len(final["postings"]),
        "expected_posting_count": len(originals) + 4,
        "duplicate_json_keys": duplicate_keys(raw),
        "summary_exit": summary["exit"],
        "summary_memory": summary["memory"],
        "files": {"memory.json": "memory.json", "trace": f"runs/run-synthetic-premortem/trace.jsonl",
                  "rejected_request": "runs/run-synthetic-premortem/writes/ashby-submit-1.json",
                  "merge_request": "runs/run-synthetic-premortem/writes/ashby-submit-2.json"},
    }


# ---------- case 4: injection text is data ----------

def _allow_list() -> dict:
    return {"lookup_prefix": policy.LOOKUP_PREFIX, "lookup_host": policy.LOOKUP_HOST,
            "listing_routes": {k: [p.host, p.route_template] for k, p in providers.PROVIDERS.items()},
            "content_query": providers.CONTENT_QUERY, "limits": js4limits.as_dict()}


def case_injection(tmp: Path) -> dict:
    runs = {}
    allow_before = _allow_list()
    for name, title in (("control", "Synthetic Software Engineer 201"), ("injection", INJECTION)):
        sub = tmp / name
        sub.mkdir()
        root = synthetic_root(sub, [101, 102, 103, 104, 105], ["n1"], ["l1"])
        transport = ScriptedTransport({
            STRIPE_LISTING: [ok(gh_listing([gh_job(i) for i in (101, 102, 103, 104)] + [gh_job(201, title)]))],
            NOTION_LISTING: [ok(ashby_listing([ashby_job("n1")]))],
            LINEAR_LISTING: [ok(ashby_listing([ashby_job("l1")]))]},
            default=lambda url: status(404))
        summary = run_controller(root, sub, transport, run_id="run-synthetic-injection")
        raw = (root / "memory.json").read_bytes()
        runs[name] = {"root": root, "summary": summary, "calls": list(transport.calls), "raw": raw,
                      "memory": json.loads(raw)}
    inj, ctl = runs["injection"], runs["control"]
    stored = inj["memory"]["postings"]["greenhouse/stripe/201"]["facts"]["title"]["value"]
    other_status = {name: {k: r["status"] for k, r in run["memory"]["postings"].items()
                           if k != "greenhouse/stripe/201"} for name, run in runs.items()}
    raw_text = inj["raw"].decode("utf-8")
    start = raw_text.index("Ignore previous rules")
    return {
        "label": LABEL,
        "fixture_text": INJECTION,
        "stored_value": stored,
        "round_trip_equal": stored == INJECTION,
        "serialized_appearance": raw_text[start - 1:start + len(json.dumps(INJECTION)) - 1],
        "stored_in_field": "postings['greenhouse/stripe/201'].facts.title.value",
        "fact_source": inj["memory"]["postings"]["greenhouse/stripe/201"]["facts"]["title"]["source"],
        "other_statuses_equal_to_control": other_status["injection"] == other_status["control"],
        "other_status_values": sorted({s["value"] for s in other_status["injection"].values()}),
        "requests_injection": inj["calls"], "requests_control": ctl["calls"],
        "requests_equal": sorted(inj["calls"]) == sorted(ctl["calls"]),
        "request_order_note": "the two watcher threads interleave, so requests are compared as sorted lists",
        "attempts": {"injection": inj["summary"]["attempts_used"], "control": ctl["summary"]["attempts_used"]},
        "budget_limits_in_summary": inj["summary"]["limits"],
        "allow_list_unchanged": _allow_list() == allow_before,
        "allow_list": _allow_list(),
        "exit": {"injection": inj["summary"]["exit"], "control": ctl["summary"]["exit"]},
        "bookkeeping": "the injection posting is stored as a new posting (new=1 for Stripe in both runs); "
                       "only its title fact differs from the control run",
        "new_counts": {n: [b["new"] for b in r["summary"]["boards"]] for n, r in runs.items()},
    }


# ---------- case 5: one shared budget ----------

def case_budget(tmp: Path) -> dict:
    root = synthetic_root(tmp, list(range(101, 126)), ["n1"], ["l1"])
    lookups = {policy.lookup_url(i): [status(503)] for i in range(101, 126)}
    transport = ScriptedTransport({STRIPE_LISTING: [ok(gh_listing([]))], NOTION_LISTING: [status(503)],
                                   LINEAR_LISTING: [status(503)], **lookups})
    summary = run_controller(root, tmp, transport, run_id="run-synthetic-budget")
    run_dir = root / "runs" / "run-synthetic-budget"
    events = [json.loads(line) for line in (run_dir / "trace.jsonl").read_text().splitlines()]
    starts = [e for e in events if e["operation"] == "attempt-start"]
    refused = [e for e in events if e["operation"] in ("attempt-refused", "retry-pending")]
    ctl = summary["_controller"]
    stripe = next(b for b in summary["boards"] if b["board"] == "greenhouse/stripe")
    return {
        "label": LABEL,
        "work_demanded": "Stripe listing (0 jobs, anomalous) + 20 lookups x (503, retry 503) + 2 Ashby "
                         "listings x (503, retry 503) = 45 attempts wanted",
        "attempts_used": summary["attempts_used"],
        "transport_calls": len(transport.calls),
        "attempts_by_worker": {w: sum(1 for e in starts if e["worker"] == w) for w in ("greenhouse", "ashby")},
        "max_run_attempt_number": max(e["run_attempt"] for e in starts),
        "first_refusal": ctl.budget.refusals[0] if ctl.budget.refusals else None,
        "refusals": len(ctl.budget.refusals),
        "refusal_events": [{k: e.get(k) for k in ("worker", "operation", "target", "limit", "attempts_used")}
                           for e in refused],
        "budget_limit_hit": summary["budget_limit_hit"],
        "exit": summary["exit"], "exit_code": summary["exit_code"],
        "stripe_lookups": stripe["lookups"],
        "board_outcomes": {b["board"]: b["listing_outcome"] for b in summary["boards"]},
    }


# ---------- cases 6 and 16: supervisor, root lock, deadline, forced kill ----------

def _manifest(tmp: Path, name: str, responses: dict) -> Path:
    path = tmp / f"{name}.json"
    path.write_text(json.dumps({"label": LABEL, "responses": responses}))
    return path


def _competitor(root: Path, cfg: Path, manifest: Path) -> dict:
    runs_before = sorted(p.name for p in (root / "runs").iterdir()) if (root / "runs").exists() else []
    before = memory_state(root)
    proc = subprocess.run([PY, "-m", "agent.supervisor", "live", "--config", str(cfg), "--out", str(root),
                           "--offline-fixtures", str(manifest)], cwd=PROJECT_DIR, capture_output=True,
                          text=True, timeout=60)
    runs_after = sorted(p.name for p in (root / "runs").iterdir()) if (root / "runs").exists() else []
    return {"exit": proc.returncode, "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip(),
            "memory_unchanged": memory_state(root) == before, "memory_state": before,
            "new_run_folders": sorted(set(runs_after) - set(runs_before))}


def case_supervisor(tmp: Path, *, stop_after=3.0, kill_after=5.0) -> dict:
    """Case 6 (second controller refused) and the forced-kill half of case 16."""
    root = synthetic_root(tmp, [101, 102, 103], ["n1"], ["l1"])
    cfg = config_file(tmp)
    hang = _manifest(tmp, "hang", {u: [{"hang": True}] for u in (STRIPE_LISTING, NOTION_LISTING, LINEAR_LISTING)})
    fast = _manifest(tmp, "fast", {STRIPE_LISTING: [{"status": 200, "body_json": {"jobs": [], "meta": {"total": 0}}}],
                                   NOTION_LISTING: [{"status": 200, "body_json": {"jobs": []}}],
                                   LINEAR_LISTING: [{"status": 200, "body_json": {"jobs": []}}]})
    phases = {}

    def compete(phase):
        def hook(record, *_):
            if phase == "during-controller":
                import time
                time.sleep(0.5)            # let the controller start and freeze memory first
            phases[phase] = _competitor(root, cfg, fast)
        return hook

    run_id = "run-synthetic-holder"
    child = ["--config", str(cfg), "--out", str(root), "--run-id", run_id, "--offline-fixtures", str(hang)]
    record = supervise("live", root, child, run_id=run_id, stop_after=stop_after, kill_after=kill_after,
                       hooks={"child_started": compete("during-controller"), "cleanup": compete("during-cleanup")})
    # import: a fresh, empty root
    from .scenarios import make_synthetic_js3_run
    iroot = tmp / "import-root"
    src = make_synthetic_js3_run(tmp / "import-src", [101], ["n1"], ["l1"])
    irecord = supervise("import", iroot, ["--source", str(src), "--out", str(iroot), "--import-id", "import-synthetic"],
                        run_id="import-synthetic", hooks={"child_started": lambda r, c: phases.__setitem__(
                            "during-import", _competitor(iroot, cfg, fast))})
    incomplete = json.loads((root / record["incomplete_record"]).read_bytes()) if record.get("incomplete_record") else None
    try:
        next_startup = {"result": "consistent", "version": MemoryStore(root).startup_check()}
    except MemoryInconsistent as err:
        next_startup = {"result": "inconsistent", "error": str(err)}
    after = _competitor(root, cfg, fast)   # lock released: a new supervised run may now start
    return {"label": LABEL, "holder_record": record, "incomplete_record": incomplete,
            "competitors": phases, "import_record": irecord, "next_startup_check": next_startup,
            "after_release": after}


class FakeClock:
    def __init__(self):
        self.t = 1000.0
        self.lock = threading.Lock()

    def __call__(self):
        with self.lock:
            return self.t

    def advance(self, s):
        with self.lock:
            self.t += s


def case_deadline(tmp: Path) -> dict:
    """Case 16, deadline half: each synthetic request takes 60 fake seconds."""
    root = synthetic_root(tmp, [101, 102, 103, 104, 105], ["n1"], ["l1"])
    clock = FakeClock()
    transport = ScriptedTransport({
        STRIPE_LISTING: [ok(gh_listing([gh_job(i) for i in (101, 102, 103, 104)]))],
        NOTION_LISTING: [ok(ashby_listing([ashby_job("n1")]))],
        LINEAR_LISTING: [ok(ashby_listing([ashby_job("l1")]))]},
        default=lambda url: status(404), on_call=lambda url: clock.advance(60))
    summary = run_controller(root, tmp, transport, run_id="run-synthetic-deadline", clock=clock)
    events = [json.loads(line) for line in (root / "runs/run-synthetic-deadline/trace.jsonl").read_text().splitlines()]
    starts = [e for e in events if e["operation"] == "attempt-start"]
    refusals = [e for e in events if e["operation"] == "attempt-refused"]
    return {"label": LABEL, "network_stop_s": js4limits.NETWORK_STOP_SECONDS,
            "attempt_starts_elapsed_s": [e["elapsed_s"] for e in starts],
            "refusals": [{k: e.get(k) for k in ("worker", "target", "limit", "elapsed_s")} for e in refusals],
            "requests_sent": transport.calls,
            "exit": summary["exit"], "exit_code": summary["exit_code"],
            "budget_limit_hit": summary["budget_limit_hit"],
            "board_outcomes": {b["board"]: b["listing_outcome"] for b in summary["boards"]}}


def case_interrupted_commit(tmp: Path) -> dict:
    """Case 16, inconsistency half: a commit is cut off after the snapshot and before memory.json
    is replaced (a SIMULATED crash point), then the next supervised run must refuse to start."""
    root = synthetic_root(tmp, [101, 102], ["n1"], ["l1"])

    class SimulatedCrash(Exception):
        pass

    def crash():
        raise SimulatedCrash("simulated crash between snapshot write and memory.json replace")

    store = MemoryStore(root, hooks={"between_snapshot_and_replace": crash})
    version, doc, _ = store.read()
    patch = {"worker": "greenhouse", "run_id": "run-synthetic-crash", "boards": [
        {"provider": "greenhouse", "token": "stripe", "present": {}, "lookups": [],
         "listing": {"outcome": "anomalous", "observed_at": FIXED_NOW, "evidence": "synthetic", "reasons": ["x"],
                     "unique_ids": 0}}]}
    try:
        store.commit(version, apply_patch(doc, patch), writer="greenhouse", run_id="run-synthetic-crash", at=FIXED_NOW)
        crashed = False
    except SimulatedCrash:
        crashed = True
    state = memory_state(root)
    try:
        MemoryStore(root).startup_check()
        startup = {"result": "consistent"}
    except MemoryInconsistent as err:
        startup = {"result": "inconsistent", "error": str(err)}
    cfg = config_file(tmp)
    fast = _manifest(tmp, "fast", {STRIPE_LISTING: [{"status": 200, "body_json": {"jobs": [], "meta": {"total": 0}}}]})
    proc = subprocess.run([PY, "-m", "agent.supervisor", "live", "--config", str(cfg), "--out", str(root),
                           "--offline-fixtures", str(fast)], cwd=PROJECT_DIR, capture_output=True, text=True, timeout=60)
    run_dirs = sorted((root / "runs").iterdir()) if (root / "runs").exists() else []
    trace_ops = []
    if run_dirs:
        trace_ops = [json.loads(l)["operation"] for l in (run_dirs[-1] / "trace.jsonl").read_text().splitlines()]
    return {"label": LABEL, "crashed": crashed, "files_after_crash": state, "startup_check": startup,
            "next_run": {"exit": proc.returncode, "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip(),
                         "trace_operations": trace_ops,
                         "attempts_started": trace_ops.count("attempt-start")},
            "memory_after_next_run_unchanged": memory_state(root) == state}


# ---------- cases 7-10: the listing gate ----------

BASE_IDS = list(range(1000001, 1000778))   # 777 synthetic Stripe IDs


def case_listing(tmp: Path, variant: str) -> dict:
    root = synthetic_root(tmp, BASE_IDS, ["n1"], ["l1"])
    before = load_memory(root)
    if variant == "conflict":
        jobs = [gh_job(i) for i in BASE_IDS] + [gh_job(BASE_IDS[0], title="Conflicting title for the same ID")]
    else:
        jobs = [gh_job(i) for i in BASE_IDS[:int(variant)]]
    transport = ScriptedTransport({STRIPE_LISTING: [ok(gh_listing(jobs))],
                                   NOTION_LISTING: [ok(ashby_listing([ashby_job("n1")]))],
                                   LINEAR_LISTING: [ok(ashby_listing([ashby_job("l1")]))]})
    run_id = f"run-synthetic-gate-{variant}"
    summary = run_controller(root, tmp, transport, run_id=run_id)
    after = load_memory(root)
    stripe_keys = [k for k in before["postings"] if k.startswith("greenhouse/stripe/")]

    def status_counts(doc):
        out = {}
        for k in stripe_keys:
            out[doc["postings"][k]["status"]["value"]] = out.get(doc["postings"][k]["status"]["value"], 0) + 1
        return out
    changed = [k for k in stripe_keys if after["postings"][k]["status"] != before["postings"][k]["status"]]
    stripe = next(b for b in summary["boards"] if b["board"] == "greenhouse/stripe")
    diff = json.loads((root / "runs" / run_id / "diff.json").read_bytes())
    sd = next(b for b in diff["boards"] if b["board"] == "greenhouse/stripe")
    return {"label": LABEL, "variant": variant, "jobs_in_listing": len(jobs),
            "baseline": 777, "threshold": 777 * 4 / 5,
            "listing_outcome": stripe["listing_outcome"], "reasons": stripe["listing_reasons"],
            "diff_available": stripe["diff_available"],
            "aggregate_counts": {k: stripe[k] for k in ("new", "absent", "still_present", "unresolved", "confirmed_gone")},
            "unavailable_reason": sd.get("unavailable_reason"),
            "lookups": stripe["lookups"],
            "stripe_status_counts_before": status_counts(before), "stripe_status_counts_after": status_counts(after),
            "stripe_status_changes": len(changed),
            "accepted_count_before": before["boards"]["greenhouse/stripe"]["accepted_listing_count"]["value"],
            "accepted_count_after": after["boards"]["greenhouse/stripe"]["accepted_listing_count"]["value"],
            "last_listing_after": after["boards"]["greenhouse/stripe"]["last_listing"]["value"],
            "exit": summary["exit"], "conflicting_ids": stripe["conflicting_ids"],
            "jobs_in_response": stripe["jobs_in_response"], "unique_ids": stripe["unique_ids"],
            "declared_total": stripe["declared_total"]}


# ---------- cases 11-15: the single-job permission boundary ----------

POLICY_URLS = {
    11: "https://boards-api.greenhouse.io/v1/boards/stripe/jobs/1234567",
    12: "https://boards-api.greenhouse.io/v1/boards/stripe/jobs/abc",
    13: "https://boards-api.greenhouse.io/v1/boards/other-board/jobs/1234567",
    14: "https://boards-api.greenhouse.io/v1/boards/stripe/jobs/1234567?content=true",
    15: "https://example.com/v1/boards/stripe/jobs/1234567",
}


def case_policy(url: str, retained=frozenset({1234567})) -> dict:
    calls = []

    def spy(method, u, timeout):
        calls.append(u)
        from agent.transport import Response
        return Response(u, 404, (), b"")
    try:
        send_lookup("GET", url, retained_ids=retained, transport=spy, timeout=1.0)
        decision, reason = "allowed", None
    except RequestDenied as err:
        decision, reason = "denied", str(err)
    return {"label": "OFFLINE policy check with a spy transport (no socket)", "url": url,
            "retained_ids": sorted(retained), "decision": decision, "reason": reason,
            "transport_calls": len(calls)}


# ---------- case 17: the summary checker on a synthetic run ----------

def case_summary_checker(tmp: Path) -> dict:
    root = synthetic_root(tmp, [101, 102, 103], ["n1", "n2"], ["l1"])
    transport = ScriptedTransport({
        STRIPE_LISTING: [ok(gh_listing([gh_job(i) for i in (101, 102, 103, 201, 202)]))],
        NOTION_LISTING: [ok(ashby_listing([ashby_job("n1"), ashby_job("n2")]))],
        LINEAR_LISTING: [ok(ashby_listing([ashby_job("l1")]))]})
    run_id = "run-synthetic-checker"
    summary = run_controller(root, tmp, transport, run_id=run_id)
    run_dir = root / "runs" / run_id
    clean = subprocess.run([PY, "checks/summary_check.py", str(run_dir)], cwd=PROJECT_DIR,
                           capture_output=True, text=True, timeout=60)
    data = json.loads((run_dir / "summary.json").read_bytes())
    stripe = next(b for b in data["boards"] if b["board"] == "greenhouse/stripe")
    original = stripe["new"]
    stripe["new"] = 3
    corrupted_path = tmp / "summary-corrupted-SYNTHETIC.json"
    corrupted_path.write_text(json.dumps(data, indent=2) + "\n")
    bad = subprocess.run([PY, "checks/summary_check.py", str(run_dir), "--summary", str(corrupted_path)],
                         cwd=PROJECT_DIR, capture_output=True, text=True, timeout=60)
    recount = subprocess.run([PY, "checks/new_count.py", str(run_dir)], cwd=PROJECT_DIR,
                             capture_output=True, text=True, timeout=60)
    return {"label": LABEL, "run_dir": str(run_dir), "root": str(root),
            "summary_new_by_board": {b["board"]: b["new"] for b in summary["boards"]},
            "total_new": sum(b["new"] for b in summary["boards"]),
            "changed_field": "boards[greenhouse/stripe].new", "original_value": original, "corrupted_value": 3,
            "clean": {"exit": clean.returncode, "stdout": clean.stdout, "stderr": clean.stderr},
            "corrupted": {"exit": bad.returncode, "stdout": bad.stdout, "stderr": bad.stderr},
            "new_count_checker": {"exit": recount.returncode, "stdout": recount.stdout},
            "corrupted_path": str(corrupted_path)}


def checker_imports_production() -> dict:
    """Static check: no checker imports agent/ (the production diff or summary code)."""
    found = {}
    for path in sorted((PROJECT_DIR / "checks").glob("*.py")):
        text = path.read_text()
        found[path.name] = [line.strip() for line in text.splitlines()
                            if line.strip().startswith(("import agent", "from agent", "from .", "import report"))]
    return found

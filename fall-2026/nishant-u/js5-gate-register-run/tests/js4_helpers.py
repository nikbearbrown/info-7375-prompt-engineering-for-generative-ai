"""Shared fakes for the JS4 tests. CONSTRUCTED: every posting, id and body here is made up.

The tests are written from PLAN.md v2 (with its 2026-11-29 amendment), EVIDENCE-MATRIX.md and
PREMORTEM.md, before any JS4 implementation. They define the contract agent4 must meet:

  agent4.memory   validate(obj); snapshot(memory_path, run_dir); propose(run_dir, changes, run_id);
                  commit(memory_path, proposal, checks, run_id); EdgeFailed
  agent4.diff     parse_board(system, board, http_status, body); diff(boards, snapshot)
  agent4.revise   status_changes(diff_result, checks, run_id)
  agent4.liveness outcome(http_status); candidates(gone_from_list, snapshot, limit);
                  check_all(candidates, client, budget, run_id, worker)
  agent4.budget   Budget(config, clock); BudgetRefused; plan_budgets(plan_path);
                  load(config_path, plan_path); ConfigMismatch
  agent4.policy   Policy(root, run_id); PolicyRefused
  agent4.claims   normalise(text); quote_found(evidence, system, job); verify(claim, system, job);
                  admit(claims)
  agent4.verify   recount_new(raw_files, snapshot); check_new(diff_new, recount);
                  numbers_from_trace(trace); check_report(report, numbers, trace)
  agent4.run      exit_status(...); run(root, run_id, client, clock, config)
  agent4.notes    append_note(path, entry, expected_version); record_posting(...); read(path); StaleNote

Modules are imported lazily, so before agent4 exists every test fails on its own.
No test touches the network: every HTTP response comes from a fake client.
"""
import html
import importlib
import json
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

GH_LIST = "https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true"
GH_JOB = "https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{id}"
ASHBY_LIST = "https://api.ashbyhq.com/posting-api/job-board/poshmark"

# PLAN.md v2, "Budgets (per run)".
CONFIG = {
    "boards": 3,
    "requests": 10,
    "seconds": 60,
    "per_job_checks": 6,
    "retries": 1,
    "retry_wait_seconds": 2,
    "request_timeout_seconds": 20,
    "workers": {
        "W-GH": {"lists": 2, "per_job_checks": 6, "retries": 1},
        "W-ASHBY": {"lists": 1, "per_job_checks": 0, "retries": 0},
    },
}

RUN = "2026-11-29-1"


def mod(name):
    return importlib.import_module(f"agent4.{name}")


def tmp(testcase):
    d = tempfile.TemporaryDirectory()
    testcase.addCleanup(d.cleanup)
    return Path(d.name)


def key(system, board, job_id):
    return f"{system}:{board}:{job_id}"


def record(status="live", last_checked=None, board="faire", system="greenhouse"):
    source = ASHBY_LIST if system == "ashby" else GH_LIST.format(board=board)
    return {"source": source, "first_seen": "2026-11-10-1", "last_seen": "2026-11-10-1",
            "last_checked": last_checked, "status": status,
            "filter_verdict": None, "filter_version": None, "facts": []}


def write_memory(root, version, postings):
    path = Path(root) / "memory" / "memory.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"version": version, "postings": postings}, indent=2), encoding="utf-8")
    return path


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def gh_job(job_id, location="New York City, NY", content="<p>Constructed posting text.</p>",
           title=None):
    # Greenhouse sends content escaped; the saved responses are escaped twice.
    return {"id": job_id, "title": title or f"Constructed job {job_id}", "location": {"name": location},
            "content": html.escape(html.escape(content))}


def gh_body(ids, **kw):
    jobs = [gh_job(i, **kw) for i in ids]
    return json.dumps({"jobs": jobs, "meta": {"total": len(jobs)}}).encode("utf-8")


def ashby_job(job_id, location="US California - Remote", is_remote=True, workplace="Remote",
              text="Constructed posting text."):
    return {"id": job_id, "title": f"Constructed job {job_id}", "location": location,
            "secondaryLocations": [], "isRemote": is_remote, "workplaceType": workplace,
            "descriptionPlain": text, "descriptionHtml": f"<p>{text}</p>"}


def ashby_body(ids):
    return json.dumps({"jobs": [ashby_job(i) for i in ids], "apiVersion": "1"}).encode("utf-8")


def fact(**over):
    f = {"claim": "pay", "value": {"min": 1, "max": 2, "currency": "USD"},
         "source": GH_LIST.format(board="faire"), "run_id": RUN,
         "observed_at": "2026-11-29T22:00:00+00:00", "kind": "verbatim"}
    f.update(over)
    return f


def check(job_key, status, run_id=RUN, outcome=None):
    return {"key": job_key, "run_id": run_id, "http_status": status, "outcome": outcome}


class FakeClient:
    """Returns scripted statuses per URL, in order. A status of "timeout" raises TimeoutError."""

    def __init__(self, script):
        self.script = {url: list(v) for url, v in script.items()}
        self.calls = []

    def __call__(self, url, timeout):
        self.calls.append(url)
        status = self.script[url].pop(0)
        if status == "timeout":
            raise TimeoutError("constructed timeout")
        return status, b"{}"

"""S6: two workers, one shared notes file (PLAN.md section 8, PREMORTEM.md).

state/notes.json, through the same VersionedStore as memory (version, stale
writes rejected, flock around read/compare/replace). Layout:

    {"schema": "js4-notes-1",
     "notes": {"<board>:<id>": {"A": {...}, "B": {...}}}}

Worker A - js3.filter_v110 (JS3 FILTER.md v1.1.0): a RECORD. Deterministic;
           anyone can recompute it from the posting text.
Worker B - js3.shortlist.judge (JS3 shortlist-v1, claude-opus-5-5): a
           JUDGMENT. [key] With no ANTHROPIC_API_KEY it writes
           status "blocked_on_key" and makes no call.

Each worker writes ONLY its own slot. On a stale-write rejection the worker
does something different from what failed: re-read the newer version,
re-apply only its own slot entries, write once more
(budgets.MAX_NOTES_STALE_RETRIES). A further rejection raises
NotesWriteFailed - reported, never swallowed.

    python3 -m js4.notes worker --who A|B --run logs/run_<stamp>.json [--root DIR]
        [--store real|naive] [--sync none|start|after_read --barrier DIR]
"""
import argparse
import copy
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from js4 import boundary, budgets, deps, postings
from js4.permissions import WritePolicy, check_url
from js4.store import StaleWrite, VersionedStore

ROOT = deps.ROOT
SLOTS = ("A", "B")


class NotesWriteFailed(Exception):
    def __init__(self, worker, rejections, last):
        super().__init__(f"worker {worker}: {rejections} stale-write rejection(s), giving up: {last}")
        self.worker, self.rejections = worker, rejections


def notes_store(root=ROOT, impl=VersionedStore):
    return impl(Path(root) / "state" / "notes.json", WritePolicy(root))


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _key(p):
    return f"{p['board']}:{p['id']}"


def worker_a_entries(ps, src):
    fv = deps.js3("filter_v110")
    out = []
    for p in ps:
        r = fv.classify(p)
        out.append((_key(p), {"kind": "record", "conclusion": r["bucket"], "reasons": r["reasons"],
                              "matched_skills": [m["skill"] for m in r["matched_skills"]],
                              "source": {"worker": "A", "run": src["run"], "at": _now(),
                                         "code": "js3.filter_v110", "filter_version": fv.VERSION}}))
    return out


def worker_b_entries(ps, src, env=None, client=None, transcript_dir=None):
    env = os.environ if env is None else env
    sl = deps.js3("shortlist")
    base = {"kind": "judgment", "prompt_version": sl.PROMPT_VERSION, "requested_model": sl.MODEL}
    if not env.get("ANTHROPIC_API_KEY") and client is None:
        return [(_key(p), {**base, "status": "blocked_on_key", "conclusion": None,
                           "source": {"worker": "B", "run": src["run"], "at": _now(), "code": "js3.shortlist.judge",
                                      "calls_made": 0}}) for p in ps]
    check_url("https://api.anthropic.com/v1/messages")
    client = client or sl.get_client()
    resume = json.loads(deps.RESUME_PATH.read_text())
    tdir = Path(transcript_dir or ROOT / "logs" / "shortlist" / "transcripts")
    out, calls = [], 0
    for p in ps:
        if calls >= budgets.MAX_JUDGMENT_CALLS_PER_RUN:
            out.append((_key(p), {**base, "status": "budget_exhausted", "conclusion": None,
                                  "source": {"worker": "B", "run": src["run"], "at": _now()}}))
            continue
        try:                                   # JS4 boundary: JS3's prompt is never sent with a forged delimiter
            boundary.prompt_for(p, resume)
        except boundary.DelimiterForgery as e:
            out.append((_key(p), {**base, "status": "refused_delimiter_forgery", "conclusion": None,
                                  "error": str(e), "source": {"worker": "B", "run": src["run"], "at": _now(),
                                                              "code": "js4.boundary", "calls_made": 0}}))
            continue
        r = sl.judge(boundary.sanitize_posting(p), resume, client, transcript_dir=tdir)
        calls += 1
        out.append((_key(p), {**base, "status": r["status"], "conclusion": r["verdict"], "error": r["error"],
                              "claims": r["claims"], "served_model": r["served_model"],
                              "source": {"worker": "B", "run": src["run"], "at": r["at"],
                                         "code": "js3.shortlist.judge", "transcript": r.get("transcript")}}))
    return out


def apply_own(data, worker, entries):
    assert worker in SLOTS
    n = copy.deepcopy((data or {}).get("notes", {}))
    for k, e in entries:
        n.setdefault(k, {})[worker] = e
    return {"schema": "js4-notes-1", "notes": n}


def write_notes(store, worker, entries, retries=budgets.MAX_NOTES_STALE_RETRIES, _after_read=None):
    entries = list(entries)
    attempts = rejections = 0
    while True:
        attempts += 1
        v, data = store.read()
        if _after_read:
            _after_read()
        new = apply_own(data, worker, entries)
        try:
            written = store.write(new, expected_version=v, writer=f"worker-{worker}")
            return {"worker": worker, "attempts": attempts, "rejections": rejections, "version": written,
                    "entries": len(entries)}
        except StaleWrite as e:
            rejections += 1
            if rejections > retries:
                raise NotesWriteFailed(worker, rejections, e) from e


def _wait(path, timeout=30):
    end = time.monotonic() + timeout
    while not path.exists():
        if time.monotonic() > end:
            raise TimeoutError(f"barrier {path} never opened")
        time.sleep(0.0005)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    w = sub.add_parser("worker")
    w.add_argument("--who", choices=SLOTS, required=True)
    w.add_argument("--run", required=True)
    w.add_argument("--root", default=str(ROOT))
    w.add_argument("--store", choices=("real", "naive"), default="real")
    w.add_argument("--sync", choices=("none", "start", "after_read"), default="none")
    w.add_argument("--barrier")
    a = ap.parse_args(argv)

    run = Path(a.run).resolve()
    rep, ps, _, _ = postings.load_run(run, ROOT)
    fv = deps.js3("filter_v110")
    targets = [p for p in ps if fv.classify(p)["bucket"] == "relevant"]
    src = {"run": run.stem.removeprefix("run_"), "at": rep["started_at"]}
    entries = worker_a_entries(targets, src) if a.who == "A" else worker_b_entries(targets, src)

    if a.store == "naive":
        from js4.wrong_stub_store import NoLockStore
        st, retries = notes_store(a.root, NoLockStore), 0
    else:
        st, retries = notes_store(a.root), budgets.MAX_NOTES_STALE_RETRIES
    barrier = Path(a.barrier) if a.barrier else None
    hook = None
    if a.sync == "start":
        (barrier / f"ready_{a.who}").touch()
        _wait(barrier / "go")
    elif a.sync == "after_read":
        fired = []

        def hook():
            if not fired:
                fired.append(1)
                (barrier / f"ready_{a.who}").touch()
                _wait(barrier / "go")
    try:
        out = write_notes(st, a.who, entries, retries=retries, _after_read=hook)
    except (NotesWriteFailed, StaleWrite) as e:
        print(json.dumps({"worker": a.who, "result": "REJECTED", "error": str(e)}))
        return 3
    print(json.dumps({**out, "result": "written"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

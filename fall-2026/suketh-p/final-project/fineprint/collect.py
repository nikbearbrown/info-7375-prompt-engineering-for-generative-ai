"""The capture command (DESIGN.md 5.2 and 5.5; plan Task 4).

  python3 -B -m fineprint collect --run-id ID --approve ID:MAX

One run asks each capture board for its public job list once, inside the student's approval (the
run ID and the most requests the run may send) and the budgets below, and keeps what came back:

  runs/<ID>/raw/<ats>-<slug>.body.gz   each 200 body, gzipped; saved and hashed before it is read
  runs/<ID>/trace.json                 one event per board, in the shape jobwatch.corpus.load reads
  runs/<ID>/results.md                 the same, for a person

A board that does not answer with a usable job list (a 404 or 403, a redirect, which is never
followed, a timeout, a dropped connection, or a 200 whose body is not the board's job list) is
recorded as failed with its reason. The other boards are still asked, and nothing is retried. A
200 body that cannot be read keeps its saved raw file, so the failure can be checked.

Run exits (JS5's, jobwatch/loop.py at 41098bdf). When two apply, the earlier one here wins:
  error             no approval names this run, its folder already exists, no board was usable,
                    or a required write failed
  budget-exhausted  the request limit or the run's time limit stopped the run before every board
  incomplete        some board was usable and some board failed
  finished          every board was usable

Budgets (Claude Code's call, stated in the capture request): 10 s per request, 1 s between
requests, 180 s per run, and the approval's request limit. They are read when a run starts.

Claude Code's call where the plan is silent: a board that answers 200 with an empty job list is
usable, with 0 postings (it answered; it has no openings)."""

import datetime as dt
import gzip
import hashlib
import json
import os

from fineprint.policy import RUN_ID, NetworkPolicy
from jobwatch import ats, net
from jobwatch.errors import InputError, PolicyDenied

REQUEST_SECONDS = 10.0
WAIT_SECONDS = 1.0
RUN_SECONDS = 180.0
TRACE_SCHEMA = "fineprint-capture-trace/1"
ENTRY_FIELDS = ("status", "outcome", "count", "raw", "sha256", "reason")


def utc_now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def raw_path(board):
    """Where a board's body is saved, relative to the run folder."""
    return f"raw/{board.ats}-{board.slug}.body.gz"


def _json(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _said(error, policy):
    """An error's message without the project's absolute path (it would carry a user name)."""
    return str(error).replace(str(policy.root), "<project>")


class _Run:
    """What one run has done so far: one entry per board, and the trace's events."""

    def __init__(self, run_id, boards, approval, clock, wall):
        self.run_id, self.boards, self.approval = run_id, boards, approval
        self.clock, self.wall = clock, wall
        self.started, self.started_at = clock(), wall()
        self.deadline = self.started + RUN_SECONDS
        self.folder = None                      # "runs/<run_id>", once this run has created it
        self.events = []
        self.entries = {b.name: {"board": b.name, "url": b.url, "status": None, "outcome": "not requested",
                                 "count": None, "raw": None, "sha256": None, "reason": None} for b in boards}

    def add(self, event):
        self.events.append({"seq": len(self.events) + 1, **event})

    def not_requested(self, boards, reason):
        at = self.wall()
        for board in boards:
            self.entries[board.name]["reason"] = reason
            self.add({"event": "not-requested", "board": board.name, "url": board.url, "at": at, "reason": reason})

    def result(self, exit_, reason, requests):
        for entry in self.entries.values():
            if entry["outcome"] == "not requested" and entry["reason"] is None:
                entry["reason"] = reason
        return {"run_id": self.run_id, "exit": exit_, "reason": reason,
                "approval": None if self.approval is None else str(self.approval),
                "started_at": self.started_at, "ended_at": self.wall(),
                "budget": {"request_seconds": REQUEST_SECONDS, "wait_seconds": WAIT_SECONDS,
                           "run_seconds": RUN_SECONDS, "max_requests": getattr(self.approval, "max_requests", None)},
                "used": {"requests": requests, "seconds": round(self.clock() - self.started, 3)},
                "folder": self.folder,
                "boards": [self.entries[b.name] for b in self.boards]}

    def trace(self, result):
        end = {"seq": len(self.events) + 1, "event": "exit", "at": result["ended_at"],
               "exit": result["exit"], "reason": result["reason"]}
        return {"schema": TRACE_SCHEMA, "run_id": self.run_id, "approval": result["approval"],
                "budget": result["budget"], "exit": result["exit"], "reason": result["reason"],
                "started_at": result["started_at"], "ended_at": result["ended_at"], "used": result["used"],
                "events": self.events + [end]}


def _setup_problem(run_id, boards):
    if not isinstance(run_id, str) or not RUN_ID.fullmatch(run_id):
        return f"invalid run ID {run_id!r}: use letters, digits, '.', '_' or '-'; nothing was requested"
    if not boards:
        return "no boards to collect; nothing was requested"
    names = [b.name for b in boards]
    twice = sorted({n for n in names if names.count(n) > 1})
    if twice:
        return f"{', '.join(twice)} listed twice; each board is requested once; nothing was requested"
    return None


def _write(policy, run_rel, name, data):
    """Write runs/<id>/<name> through the policy, whole or not at all (a temporary file, then a rename)."""
    target = policy.check_write(f"{run_rel}/{name}")
    temp = policy.check_write(f"{run_rel}/{name}.partial")
    target.parent.mkdir(exist_ok=True)
    temp.write_bytes(data)
    os.replace(temp, target)


def _keep_body(run, policy, run_rel, board, body, event):
    """Save and hash a 200 body, then read it. Returns a reason when the run must stop."""
    raw = raw_path(board)
    try:
        _write(policy, run_rel, raw, gzip.compress(body, mtime=0))
    except (OSError, PolicyDenied) as error:
        event.update(reason="the body could not be saved", detail=_said(error, policy))
        return f"required write failed: {run_rel}/{raw}: {_said(error, policy)}"
    event.update(raw=raw, sha256=hashlib.sha256(body).hexdigest())
    try:
        postings = ats.parse(board.ats, body)
    except (InputError, ValueError, RecursionError) as error:
        event.update(reason="unusable payload", detail=str(error))
    else:
        event.update(outcome="usable", count=len(postings))
    return None


def _request(run, policy, run_rel, board, get):
    """One GET, recorded. Returns a reason when the run must stop, otherwise None."""
    start = run.clock()
    deadline = min(start + REQUEST_SECONDS, run.deadline)
    event = {"event": "request", "board": board.name, "url": board.url, "at": run.wall(), "status": None,
             "outcome": "failed", "count": None, "raw": None, "sha256": None, "bytes": None, "reason": None}
    stop = None
    try:
        response = get(board.url, deadline)
    except net.Timeout:
        event["reason"] = "timeout"
        if deadline < start + REQUEST_SECONDS:
            event["detail"] = "the run's time limit ended this request"
    except net.ConnectionFailed as error:
        event.update(reason="connection failed", detail=str(error))
    else:
        event.update(status=response.status, bytes=len(response.body), content_type=response.content_type)
        if response.status != 200:
            event["reason"] = f"HTTP {response.status}"
            if response.location:
                event["location"] = response.location      # recorded, never followed
        else:
            stop = _keep_body(run, policy, run_rel, board, response.body, event)
    event["elapsed_s"] = round(run.clock() - start, 3)
    run.entries[board.name].update({field: event[field] for field in ENTRY_FIELDS})
    run.add(event)
    return stop


def _exit(run, stopped, failure):
    entries = list(run.entries.values())
    failed = [e["board"] for e in entries if e["outcome"] == "failed"]
    if failure:
        return "error", failure
    if not any(e["outcome"] == "usable" for e in entries):
        return "error", "no board was usable" + (f"; {stopped}" if stopped else "")
    if stopped:
        return "budget-exhausted", stopped
    if failed:
        return "incomplete", f"not every board was usable; failed: {', '.join(failed)}"
    return "finished", "every board was usable"


def _finish(run, policy, run_rel, exit_, reason):
    result = run.result(exit_, reason, policy.requests_used)
    try:
        _write(policy, run_rel, "trace.json", _json(run.trace(result)))
        _write(policy, run_rel, "results.md", results_md(result).encode("utf-8"))
    except (OSError, PolicyDenied) as error:
        result = run.result("error", f"required write failed: {_said(error, policy)}", policy.requests_used)
    return result


def collect(run_id, boards, root, approval, *, get, clock, sleep, wall):
    """One capture run over `boards` (fineprint.boards.Board). `get(url, deadline)` stands for
    jobwatch.net.https_get, with `deadline` a clock() value. Returns the run's result; an expected
    failure is an exit, never an exception."""
    boards = tuple(boards)
    run = _Run(run_id, boards, approval, clock, wall)
    problem = _setup_problem(run_id, boards)
    if problem:
        return run.result("error", problem, 0)
    policy = NetworkPolicy(root, run_id, [b.url for b in boards], approval)
    try:
        policy.check_approval()
    except PolicyDenied as error:
        return run.result("error", f"{error}; nothing was requested", 0)
    run_rel = f"runs/{run_id}"
    try:
        folder = policy.check_write(run_rel)
        if folder.exists():
            return run.result("error", f"{run_rel} already exists; a run never replaces another run's evidence", 0)
        folder.mkdir(parents=True)
    except (OSError, PolicyDenied) as error:
        return run.result("error", f"could not create {run_rel}: {_said(error, policy)}", 0)
    run.folder = run_rel

    stopped = failure = None
    for index, board in enumerate(boards):
        try:
            policy.check_request("GET", board.url)
        except PolicyDenied as error:
            if error.rule == "limit":
                stopped = f"the request limit ({approval.max_requests}, from the approval) was reached"
            else:
                failure = str(error)
            run.not_requested(boards[index:], stopped or failure)
            break
        wait = WAIT_SECONDS if policy.requests_used else 0.0
        if clock() + wait >= run.deadline:
            stopped = f"the run's time limit ({RUN_SECONDS:g} s) was reached"
            run.not_requested(boards[index:], stopped)
            break
        if wait:
            sleep(wait)
        policy.count_request()
        failure = _request(run, policy, run_rel, board, get)
        if failure:
            run.not_requested(boards[index + 1:], failure)
            break
    exit_, reason = _exit(run, stopped, failure)
    return _finish(run, policy, run_rel, exit_, reason)


# The results page ---------------------------------------------------------------------------

def _cell(value):
    return "" if value is None else str(value).replace("|", "\\|").replace("\n", " ")


def results_md(result):
    used, budget = result["used"], result["budget"]
    limit = "no request limit (no approval)" if budget["max_requests"] is None else \
        f"at most {budget['max_requests']} requests (the approval's limit)"
    lines = [f"# Capture run {result['run_id']}", "",
             "Written by `python3 -B -m fineprint collect` (`fineprint/collect.py`); nothing here is typed by hand.", "",
             f"- Exit: **{result['exit']}**: {result['reason']}.",
             f"- Approval: `{result['approval']}` (run ID and request limit).",
             f"- Started {result['started_at']}, ended {result['ended_at']}: {used['requests']} requests "
             f"sent in {used['seconds']:g} s.",
             f"- Budgets: {budget['request_seconds']:g} s per request, {budget['wait_seconds']:g} s between "
             f"requests, {budget['run_seconds']:g} s per run, {limit}.", "",
             "| Board | Endpoint | HTTP | Outcome | Postings | Saved body (gzip) | SHA-256 of the body | Reason |",
             "|---|---|---|---|---|---|---|---|"]
    for e in result["boards"]:
        raw = f"`{e['raw']}`" if e["raw"] else ""
        digest = f"`{e['sha256']}`" if e["sha256"] else ""
        lines.append(f"| {_cell(e['board'])} | `{_cell(e['url'])}` | {_cell(e['status'])} | {_cell(e['outcome'])} "
                     f"| {_cell(e['count'])} | {raw} | {digest} | {_cell(e['reason'])} |")
    lines += ["", "Each body was saved and hashed before it was read. `trace.json` holds every request with its "
                  "time; `jobwatch.corpus.load` checks each saved body against it before reading the postings."]
    return "\n".join(lines) + "\n"

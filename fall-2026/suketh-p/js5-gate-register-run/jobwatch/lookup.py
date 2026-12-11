"""Own-URL lookups (JS5): read one Greenhouse posting at its own public address.

The rule is the student's change to the JS2 permission policy, approved on 2026-12-10 in
request R2 (approvals/APPROVALS.md): HTTPS GET only, and only
https://boards-api.greenhouse.io/v1/boards/{anthropic|databricks}/jobs/{numeric id}, with no
query string; one request per second; five seconds each; one attempt each; no redirects
followed; at most the approved number of requests in one run. Linear (Ashby) is left out:
its public posting API has no address for a single posting.

  python3 -m jobwatch.lookup plan --run-id ID --capture runs/CAPTURE \
      --memory replay/state/state.json --per-board 15 --seed 20261210
  python3 -m jobwatch.lookup plan-batch --run-id ID --queue proposals/queue-CAPTURE.json --batch N
  python3 -m jobwatch.lookup run --run-id ID --approve ID:MAX_REQUESTS

`plan` is offline. It reads the memory file and a saved capture and writes runs/ID/plan.json:
for each of the two boards, the postings the memory listed at its latest capture that are
missing from the capture, up to --per-board of them, plus one posting listed in both as a
control. The pick is the keys with the smallest SHA-256 of "<seed>:<board>:<key>" (Claude
Code's way of choosing "at random with a seed" so that anyone can recompute it).

`plan-batch` is offline too (added for R5 and R6): one request per Greenhouse posting in batch N
of the queue that jobwatch/propose.py writes, in queue order; a Linear posting is left out.

`run` is the only part that touches the network. It reads only runs/ID/plan.json, checks
every address against the rule above and the approval before the first request, and writes
only inside runs/ID/."""

import argparse
import datetime as dt
import gzip
import hashlib
import json
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from jobwatch import corpus, net
from jobwatch.errors import PolicyDenied
from jobwatch.files import Files
from jobwatch.policy import Policy

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PLAN_SCHEMA = "jobwatch-lookup-plan/1"
TRACE_SCHEMA = "jobwatch-lookup-trace/1"
LOOKUP_BOARDS = ("greenhouse/anthropic", "greenhouse/databricks")
RULE = ("GET https://boards-api.greenhouse.io/v1/boards/{anthropic|databricks}/jobs/{numeric id}; "
        "no query string; one request per second; 5 s each; one attempt; no redirects followed")
SELECTION = "the keys with the smallest SHA-256 of '<seed>:<board>:<key>', listed in key order"
INTERVAL_SECONDS = 1.0
REQUEST_SECONDS = 5.0
EXIT_CODES = {"finished": 0, "refused": 1, "incomplete": 3}

_URL = re.compile(r"^https://boards-api\.greenhouse\.io/v1/boards/(anthropic|databricks)/jobs/([0-9]+)$")
_COUNT = re.compile(r"^[0-9]+$")


@dataclass(frozen=True)
class LookupApproval:
    """The student's approval of one lookup run: its run ID and the most requests it may make.
    On the command line: --approve RUN_ID:MAX_REQUESTS. In tests it is a simulated fixture."""

    run_id: str
    max_requests: int

    @classmethod
    def parse(cls, text):
        run_id, separator, count = text.partition(":")
        if not separator or not run_id.strip() or not _COUNT.match(count) or int(count) <= 0:
            raise ValueError("an approval must look like RUN_ID:MAX_REQUESTS, with a count above 0")
        return cls(run_id, int(count))

    def __str__(self):
        return f"{self.run_id}:{self.max_requests}"


def check_lookup_url(url):
    """(board, key) for one allowed address; PolicyDenied("lookup-pattern") for anything else."""
    match = _URL.match(url) if isinstance(url, str) else None
    if match is None:
        raise PolicyDenied("lookup-pattern", f"{url!r} is not one Anthropic or Databricks posting's own address")
    return f"greenhouse/{match.group(1)}", match.group(2)


def lookup_url(board, key):
    url = f"https://boards-api.greenhouse.io/v1/boards/{board.split('/', 1)[-1]}/jobs/{key}"
    check_lookup_url(url)
    return url


# Planning (offline) ------------------------------------------------------------------------

def remembered_on_latest_capture(memory, board):
    """(capture time, keys) for the memory's 'listed' facts at its latest capture of the board."""
    listed = [f for f in memory.get("facts", []) if f.get("board") == board and f.get("fact_type") == "listed"]
    if not listed:
        return None, set()
    latest = max(f["captured_at"] for f in listed)
    return latest, {str(f["posting_key"]) for f in listed if f["captured_at"] == latest}


def _rank(seed, board, key):
    return hashlib.sha256(f"{seed}:{board}:{key}".encode("utf-8")).hexdigest()


def _key_order(key):
    return (int(key), key) if key.isdigit() else (float("inf"), key)


def seeded_pick(seed, board, keys, count):
    ranked = sorted(keys, key=lambda k: (_rank(seed, board, k), k))
    return sorted(ranked[:count], key=_key_order)


def make_plan(*, run_id, memory, today_keys, per_board, seed, inputs):
    items = []
    for board in LOOKUP_BOARDS:
        listed_at, remembered = remembered_on_latest_capture(memory, board)
        today = {str(k) for k in today_keys.get(board, ())}
        for role, keys, count in (("remembered-missing", remembered - today, per_board),
                                  ("control", remembered & today, 1)):
            for key in seeded_pick(seed, board, keys, count):
                items.append({"board": board, "key": key, "role": role, "url": lookup_url(board, key),
                              "remembered_listed_at": listed_at})
    return {"schema": PLAN_SCHEMA, "run_id": run_id, "rule": RULE, "selection": SELECTION, "seed": seed,
            "per_board": per_board, "max_requests": len(items), "inputs": inputs, "items": items}


def _inside_root(root, rel):
    path = Path(rel)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"{rel}: give a path inside the project folder, without '..'")
    full = (root / path).resolve()
    if full != root and root not in full.parents:
        raise ValueError(f"{rel} resolves outside the project folder")
    return full


def plan_command(root, args):
    if (root / "runs" / args.run_id / "plan.json").exists():
        raise ValueError(f"runs/{args.run_id}/plan.json exists; a plan is never replaced (use a new run ID)")
    capture_dir = _inside_root(root, args.capture)
    memory_path = _inside_root(root, args.memory)
    memory_bytes = memory_path.read_bytes()
    memory = json.loads(memory_bytes)
    postings, boards = corpus.load(capture_dir)
    usable = {b["board"] for b in boards if b.get("count") is not None}
    for board in LOOKUP_BOARDS:
        if board not in usable:
            raise ValueError(f"the capture has no usable list for {board}; every remembered posting "
                             "would look missing, so no plan is made")
    today = {}
    for posting in postings:
        today.setdefault(posting.board, set()).add(posting.key)
    inputs = {
        "memory": {"path": args.memory, "sha256": hashlib.sha256(memory_bytes).hexdigest(),
                   "schema": memory.get("schema"), "revision": memory.get("revision")},
        "capture": {"run": args.capture,
                    "boards": [{k: b.get(k) for k in ("board", "count", "captured_at", "raw", "sha256", "failure")}
                               for b in boards]},
    }
    plan = make_plan(run_id=args.run_id, memory=memory, today_keys=today, per_board=args.per_board,
                     seed=args.seed, inputs=inputs)
    files = Files(Policy(root, args.run_id, ()))
    files.write_bytes(f"runs/{args.run_id}/plan.json", (json.dumps(plan, indent=1) + "\n").encode("utf-8"))
    counts = {}
    for item in plan["items"]:
        counts[(item["board"], item["role"])] = counts.get((item["board"], item["role"]), 0) + 1
    print(f"plan {args.run_id}: {plan['max_requests']} lookups planned (seed {args.seed}, up to {args.per_board} per board)")
    for (board, role), n in sorted(counts.items()):
        print(f"  {board:24} {role:20} {n}")
    print(f"  written: runs/{args.run_id}/plan.json")
    return 0


def plan_batch_command(root, args):
    """R5 and R6: one request per Greenhouse posting in one batch of the queue (jobwatch/propose.py)."""
    if (root / "runs" / args.run_id / "plan.json").exists():
        raise ValueError(f"runs/{args.run_id}/plan.json exists; a plan is never replaced (use a new run ID)")
    queue_bytes = _inside_root(root, args.queue).read_bytes()
    queue = json.loads(queue_bytes)
    size, entries = queue["batch_size"], queue["items"]
    batch = entries[(args.batch - 1) * size:args.batch * size] if args.batch >= 1 else []
    if not batch:
        raise ValueError(f"the queue has no batch {args.batch}")
    items = [{"board": e["board"], "key": str(e["key"]), "role": "shortlisted", "url": lookup_url(e["board"], e["key"]),
              "remembered_listed_at": None} for e in batch if e["board"] in LOOKUP_BOARDS]
    plan = {"schema": PLAN_SCHEMA, "run_id": args.run_id, "rule": RULE,
            "selection": f"the Greenhouse postings of batch {args.batch} in the queue, in queue order",
            "max_requests": len(items),
            "inputs": {"queue": {"path": args.queue, "sha256": hashlib.sha256(queue_bytes).hexdigest()},
                       "batch": args.batch},
            "items": items}
    files = Files(Policy(root, args.run_id, ()))
    files.write_bytes(f"runs/{args.run_id}/plan.json", (json.dumps(plan, indent=1) + "\n").encode("utf-8"))
    print(f"plan {args.run_id}: {len(items)} lookups planned (batch {args.batch} of {args.queue})")
    print(f"  left out (no single-posting address): {len(batch) - len(items)}")
    print(f"  written: runs/{args.run_id}/plan.json")
    return 0


# The live run --------------------------------------------------------------------------------

def _refused(run_id, reason):
    return {"run_id": run_id, "status": "refused", "reason": reason, "items": []}


def _approval_problem(approval, run_id, plan):
    if not isinstance(approval, LookupApproval):
        return "no approval was given for this run (--approve RUN_ID:MAX_REQUESTS)"
    if approval.run_id != run_id:
        return f"the approval names run {approval.run_id!r}, not this run ({run_id!r})"
    if len(plan.get("items", [])) > approval.max_requests:
        return f"the plan has {len(plan['items'])} lookups; the approval allows at most {approval.max_requests}"
    return None


def _checked_urls(plan):
    urls = []
    for index, item in enumerate(plan.get("items", [])):
        board, key = check_lookup_url(item.get("url"))
        if (board, key) != (item.get("board"), str(item.get("key"))):
            raise PolicyDenied("lookup-pattern", f"items[{index}]: {item.get('url')!r} is not the address of "
                                                 f"{item.get('board')} {item.get('key')}")
        urls.append(item["url"])
    if len(set(urls)) != len(urls):
        raise PolicyDenied("lookup-pattern", "the plan names one address twice; each posting gets one attempt")
    return urls


def _classify(item, response):
    if response.status == 200:
        try:
            data = json.loads(response.body)
        except ValueError:
            return {"outcome": "unverified: the 200 answer is not JSON"}
        if not isinstance(data, dict) or str(data.get("id")) != item["key"]:
            got = data.get("id") if isinstance(data, dict) else None
            return {"outcome": f"unverified: the answer names posting {got!r}, not {item['key']}"}
        location = data.get("location")
        return {"outcome": "open", "title": data.get("title"),
                "location": location.get("name") if isinstance(location, dict) else None,
                "updated_at": data.get("updated_at"), "absolute_url": data.get("absolute_url")}
    if response.status == 404:
        return {"outcome": "not found"}
    if 300 <= response.status < 400:
        return {"outcome": "redirect not followed"}
    return {"outcome": f"HTTP {response.status}"}


def run(*, root, run_id, approval, fetch, clock, sleep, wall,
        interval=INTERVAL_SECONDS, request_seconds=REQUEST_SECONDS):
    if (Path(root) / "PAUSE").exists():           # REGISTER.md: PAUSE pauses collection too
        return _refused(run_id, "the project is paused (a PAUSE file is present); no request was made")
    reader = Files(Policy(root, run_id, ()))       # Policy resolves the root itself
    try:
        if reader.exists(f"runs/{run_id}/trace.json"):
            return _refused(run_id, "this run ID has already run; an approval is single-use")
        plan = json.loads(reader.read_bytes(f"runs/{run_id}/plan.json"))
    except (PolicyDenied, OSError, ValueError) as error:
        return _refused(run_id, f"the plan could not be read: {error}")
    problem = _approval_problem(approval, run_id, plan)
    if problem:
        return _refused(run_id, problem)
    try:
        urls = _checked_urls(plan)
    except PolicyDenied as error:
        return _refused(run_id, str(error))

    policy = Policy(root, run_id, urls)
    files = Files(policy)
    started_at, items, last_start, stopped = wall(), [], None, None
    for item in plan["items"]:
        if stopped:
            record = {k: item[k] for k in ("board", "key", "role", "url", "remembered_listed_at")}
            record.update(requested_at=None, status=None, outcome=f"not requested: stopped after {stopped}")
            items.append(record)
            continue
        if last_start is not None:
            wait = interval - (clock() - last_start)
            if wait > 0:
                sleep(wait)
        policy.check_request("GET", item["url"])
        last_start = clock()
        record = {k: item[k] for k in ("board", "key", "role", "url", "remembered_listed_at")}
        record["requested_at"] = wall()
        try:
            response = fetch(item["url"], last_start + request_seconds)
        except (net.Timeout, net.ConnectionFailed) as error:
            record.update(status=None, outcome="no response", reason=str(error))
            items.append(record)
            continue
        raw = f"raw/{item['board'].replace('/', '-')}-{item['key']}.body.gz"
        files.write_bytes(f"runs/{run_id}/{raw}", gzip.compress(response.body, mtime=0))
        record.update(status=response.status, raw=raw, sha256=hashlib.sha256(response.body).hexdigest(),
                      bytes=len(response.body), content_type=response.content_type, location_header=response.location)
        record.update(_classify(item, response))
        items.append(record)
        if response.status == 429:
            stopped = "HTTP 429"      # the board asked us to slow down: no further request in this run

    status = "finished" if all(i.get("status") is not None for i in items) else "incomplete"
    trace = {"schema": TRACE_SCHEMA, "run_id": run_id, "kind": "LIVE", "rule": RULE,
             "approval": str(approval), "plan_sha256": hashlib.sha256(
                 reader.read_bytes(f"runs/{run_id}/plan.json")).hexdigest(),
             "budget": {"max_requests": approval.max_requests, "interval_seconds": interval,
                        "request_seconds": request_seconds, "attempts_per_posting": 1},
             "used": {"requests": len(items)}, "started_at": started_at, "finished_at": wall(),
             "status": status, "items": items}
    files.write_bytes(f"runs/{run_id}/trace.json", (json.dumps(trace, indent=1) + "\n").encode("utf-8"))
    files.write_bytes(f"runs/{run_id}/results.md", _results_md(trace).encode("utf-8"))
    return {"run_id": run_id, "status": status, "reason": None, "items": items, "trace": trace}


def _cell(value):
    return "" if value is None else str(value).replace("|", "\\|").replace("\n", " ")


def _results_md(trace):
    lines = [f"# Lookup run `{trace['run_id']}` (LIVE)", "",
             f"Rule: {trace['rule']}.", f"Approval: `{trace['approval']}`. Requests made: {trace['used']['requests']}. "
             f"Started {trace['started_at']}, finished {trace['finished_at']} (UTC). Status: {trace['status']}.", "",
             "| # | Board | Key | Role | Memory listed it as of | HTTP | Outcome | Title | SHA-256 (first 12) |",
             "| ---: | --- | --- | --- | --- | ---: | --- | --- | --- |"]
    for n, i in enumerate(trace["items"], 1):
        lines.append(f"| {n} | {i['board']} | {i['key']} | {i['role']} | {_cell(i['remembered_listed_at'])} "
                     f"| {_cell(i.get('status'))} | {_cell(i['outcome'])} | {_cell(i.get('title'))} "
                     f"| {_cell((i.get('sha256') or '')[:12])} |")
    return "\n".join(lines) + "\n"


# Command line --------------------------------------------------------------------------------

def _parser():
    parser = argparse.ArgumentParser(prog="python3 -m jobwatch.lookup",
                                     description="JS5: read single postings at their own Greenhouse address.")
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan", help="offline: choose the postings to look up; write runs/ID/plan.json")
    plan.add_argument("--run-id", required=True)
    plan.add_argument("--capture", required=True, help="a saved capture, for example runs/2026-12-10-live-1")
    plan.add_argument("--memory", required=True, help="the memory file, for example replay/state/state.json")
    plan.add_argument("--per-board", type=int, required=True)
    plan.add_argument("--seed", type=int, required=True)
    batch = commands.add_parser("plan-batch", help="offline: plan one batch of the queue; write runs/ID/plan.json")
    batch.add_argument("--run-id", required=True)
    batch.add_argument("--queue", required=True, help="the queue, for example proposals/queue-2026-12-11-live-1.json")
    batch.add_argument("--batch", type=int, required=True)
    live = commands.add_parser("run", help="LIVE: make the planned lookups, under the student's approval")
    live.add_argument("--run-id", required=True)
    live.add_argument("--approve", required=True, metavar="RUN_ID:MAX_REQUESTS")
    return parser


def _utc_now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main(argv=None, *, root=None, fetch=None, clock=None, sleep=None, wall=None):
    args = _parser().parse_args(argv)
    root = Path(root).resolve() if root is not None else PROJECT_ROOT
    if args.command in ("plan", "plan-batch"):
        try:
            return (plan_command if args.command == "plan" else plan_batch_command)(root, args)
        except (ValueError, OSError, KeyError, corpus.CorpusError, PolicyDenied) as error:
            print(f"refused: {error}")
            return EXIT_CODES["refused"]
    try:
        approval = LookupApproval.parse(args.approve)
    except ValueError as error:
        print(f"refused: {error}")
        return EXIT_CODES["refused"]
    result = run(root=root, run_id=args.run_id, approval=approval, fetch=fetch or net.https_get,
                 clock=clock or time.monotonic, sleep=sleep or time.sleep, wall=wall or _utc_now)
    print(f"lookup run {args.run_id}: {result['status']}" + (f" — {result['reason']}" if result["reason"] else ""))
    outcomes = {}
    for item in result["items"]:
        outcomes[(item["board"], item["role"], item["outcome"])] = outcomes.get(
            (item["board"], item["role"], item["outcome"]), 0) + 1
    for (board, role, outcome), n in sorted(outcomes.items()):
        print(f"  {board:24} {role:20} {outcome:28} {n}")
    if result["status"] != "refused":
        print(f"  evidence: runs/{args.run_id}/ (trace.json, results.md, raw/)")
    return EXIT_CODES[result["status"]]


if __name__ == "__main__":
    sys.exit(main())

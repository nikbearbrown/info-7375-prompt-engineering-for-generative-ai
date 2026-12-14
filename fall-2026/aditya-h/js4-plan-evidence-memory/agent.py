"""Job-Search Agent 4: PLAN.md v2 as code. S0 load, S1 replay day 1, two workers (S2-S8) in parallel,
S9 summary from named slots, S10 final summary-vs-trace check.

Usage: python3 agent.py run [--no-claude] [--race]     # day-2 live run (S1 replays day 1 first if no memory)
       python3 agent.py replay                          # S1 only
"""
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import pathlib
import sys
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checks  # noqa: E402
import diff  # noqa: E402
import extract  # noqa: E402
import filter as F  # noqa: E402
import memory  # noqa: E402
from evidence import claims as evidence_claims  # noqa: E402
from jobwatch2 import ats, net  # noqa: E402
from jobwatch2.policy import Policy  # noqa: E402

BUDGETS = {"requests": 15, "boards": 10, "collect_seconds": 120, "claude_calls": 80, "claude_seconds": 900,
           "cas_attempts": 2}  # PLAN.md v2 §5 (Aditya, 2026-12-06)
MEM = HERE / "memory" / "state.json"
DAY1 = HERE.parent / "js3-filter-tool-score" / "runs" / "20261201T003105Z-daac8f"
DAY1_SHA = {  # PLAN.md v2 §1a, from the 2026-11-30 git versions (commit 7744f7a8)
    "record.json": "dbcf18c5c5453b02fe442adf63fd198dd34693d7560394e581f030ede2333b07",
    "raw/greenhouse__stripe.attempt1.json": "193d3efdc031e83633a841c3f3d79e3a02f71b3bc69d1deedfd8cc3a2c18e06b",
    "raw/greenhouse__anthropic.attempt1.json": "ffacb3058c056d4ac264c05bf23585a4f2dc44bfd517fec3ef54550517e068ae",
    "raw/ashby__openai.attempt1.json": "a4ef39d7e63c385bb110088620540429d50ed228005dcc612198621a72b68bb8",
    "raw/ashby__notion.attempt1.json": "aee47226adec506f9d6fda8e565d77165d9055d00115f1aec9644613d9f02d88",
    "raw/lever__palantir.attempt1.json": "4be0c90b3004d1499d65e865eef02a8d2b1c8f6a3afe93d6dd5dc68edb74e211",
}
WORKERS = {"A": ["greenhouse/stripe", "greenhouse/anthropic"],
           "B": ["ashby/openai", "ashby/notion", "lever/palantir"]}


def sha256(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


class Trace:
    def __init__(self, path):
        self.path, self.lock, self.t0 = pathlib.Path(path), threading.Lock(), time.monotonic()
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def __call__(self, step, worker=None, **kw):
        with self.lock, self.path.open("a") as f:
            f.write(json.dumps({"t": round(time.monotonic() - self.t0, 3), "step": step, "worker": worker, **kw},
                               ensure_ascii=False) + "\n")

    def lines(self):
        return [json.loads(l) for l in self.path.read_text().splitlines()]


# ---------------- S1 replay day 1 ----------------
def replay(trace=None):
    for rel, want in DAY1_SHA.items():
        got = sha256(DAY1 / rel)
        if got != want:
            raise SystemExit(f"refused: replay source changed: {rel} sha256 {got[:16]}… != {want[:16]}…")
    rec = json.loads((DAY1 / "record.json").read_text())
    ts = "2026-12-01T00:31:05Z"  # the day-1 run's UTC start (folder name); 2026-11-30 19:31 EST
    postings = {}
    for b in rec["boards"]:
        for p in ats.parse(b["ats"], (DAY1 / b["raw_path"]).read_bytes()):
            postings[f"{b['key']}:{p['id']}"] = {
                "status": "live", "first_seen": ts, "first_seen_label": "first seen by us (replayed from a saved run)",
                "last_seen": ts, "last_checked_run": DAY1.name, "seeded": True, "reappeared": False,
                "source": {"run": f"js3/{DAY1.name}", "file": b["raw_path"], "sha256": DAY1_SHA[b["raw_path"]]}}
    expected = sum(b["fetched"] for b in rec["boards"])
    assert len(postings) == expected, (len(postings), expected)
    new = memory.write_cas(MEM, {"postings": postings, "notes": [], "replayed_from": f"js3/{DAY1.name}"}, 0)
    if trace:
        trace("S1-replay", postings=len(postings), version=new["version"], source=DAY1.name)
    return new


# ---------------- S2 collect (shared request budget) ----------------
class Budget:
    def __init__(self):
        self.lock = threading.Lock()
        self.requests = self.claude = 0

    def take(self, kind):
        with self.lock:
            if kind == "request" and self.requests >= BUDGETS["requests"]:
                return False
            if kind == "claude" and self.claude >= BUDGETS["claude_calls"]:
                return False
            if kind == "request":
                self.requests += 1
            else:
                self.claude += 1
            return True


def board_url(board):
    a, slug = board.split("/")
    return ats.url(a, slug)  # the copied JS3 collector already asks Greenhouse for ?content=true


def collect(board, run_dir, policy, budget, trace, worker, t0):
    a, slug = board.split("/")
    url = board_url(board)
    d = policy.request("GET", url)
    trace("S2-plan", worker, board=board, url=url, decision="allow" if d.allowed else "deny", reason=d.reason)
    if not d.allowed:
        raise PermissionError(d.reason)
    status = body = err = None
    for attempt in (1, 2):
        if time.monotonic() - t0 > BUDGETS["collect_seconds"] or not budget.take("request"):
            return None, "budget-exhausted"
        d = policy.request("GET", url, retry=attempt > 1)
        if not d.allowed:
            return None, d.reason
        policy.record_request("GET", url)
        try:
            status, body = net.http_get(url, 20)
            err = None
        except (TimeoutError, ConnectionError, OSError) as e:
            status, body, err = None, None, f"{type(e).__name__}: {e}"
        trace("S2-request", worker, board=board, attempt=attempt, http_status=status, error=err)
        transient = err is not None or (status is not None and (status >= 500 or status == 429))
        if transient and attempt == 1:  # JS2's one retry for transient network errors (PLAN §4 exception)
            time.sleep(2)
            continue
        break
    if err or status != 200:
        return None, err or f"HTTP {status}"
    raw = run_dir / "raw" / f"{board.replace('/', '__')}.json"
    raw.parent.mkdir(parents=True, exist_ok=True)
    raw.write_bytes(body)
    try:
        posts = ats.parse(a, body)
    except ats.ShapeError as e:
        return None, f"bad shape: {e}"
    posts = [{**p, "key": board, "id": f"{board}:{p['id']}"} for p in posts]
    trace("S2-observation", worker, board=board, fetched=len(posts), raw=str(raw.relative_to(run_dir)), sha256=sha256(raw))
    return {"posts": posts, "raw": str(raw.relative_to(run_dir)), "sha": sha256(raw)}, None


# ---------------- one worker: S2-S8 ----------------
def worker(name, boards, snapshot, run_dir, run_id, budget, trace, use_claude, barrier=None, plant_error=False,
           stop=None):
    """Runs S2-S8 for this worker's boards. Any exception (e.g. a policy refusal) sets the run-wide `stop`
    and breaks the barrier, so the other worker neither hangs nor writes (PLAN §4: refusal stops the run)."""
    try:
        return _worker(name, boards, snapshot, run_dir, run_id, budget, trace, use_claude, barrier, plant_error, stop)
    except BaseException as e:
        if stop is not None:
            stop.set()
        if barrier is not None:
            barrier.abort()
        trace("run-error", name, error=f"{type(e).__name__}: {e}")
        raise


def _worker(name, boards, snapshot, run_dir, run_id, budget, trace, use_claude, barrier, plant_error, stop):
    policy = Policy(HERE)
    t0 = time.monotonic()
    changes = {"boards": boards, "postings": {}, "notes": []}
    report = {"worker": name, "boards": {}, "shortlist": [], "claims": [], "checks": []}
    todays = {}
    for board in boards:
        got, reason = collect(board, run_dir, policy, budget, trace, name, t0)
        remembered = {k: v for k, v in snapshot["postings"].items() if k.startswith(board + ":")}
        if got is None:
            a = diff.assess(board, remembered, None, run_id, None, None, reason=reason)
        else:
            todays[board] = got
            a = diff.assess(board, remembered, got["posts"], run_id, got["raw"], got["sha"])
        changes["postings"].update(a["postings"])
        counts = {k: len(a[k]) for k in ("new", "gone", "reappeared", "unknown")}
        trace("S3S4-diff", name, board=board, ok=got is not None, suspect=a["suspect"], baseline=a["baseline"],
              remembered=len(remembered), fetched=len(got["posts"]) if got else None, reason=a["reason"], **counts)
        report["boards"][board] = {**counts, "ok": got is not None, "suspect": a["suspect"], "reason": a["reason"],
                                   "fetched": len(got["posts"]) if got else None, "new_ids": a["new"],
                                   "gone_ids": a["gone"]}
        changes["notes"].append(memory.note(name, run_id, board, f"{board}: {counts}", kind="board-summary"))
    # S5 filter on new postings
    newposts = [p for b, g in todays.items() for p in g["posts"] if p["id"] in set(report["boards"][b]["new_ids"])]
    kept = F.run_filter(newposts)["kept"]
    P = {p["id"]: p for p in newposts}
    report["shortlist"] = [k["id"] for k in kept]
    trace("S5-filter", name, new=len(newposts), shortlisted=len(kept), filter=F.FILTER_VERSION)
    # S6 extract (Claude) + S7 checks
    todays_ids = {p["id"] for g in todays.values() for p in g["posts"]}
    for k in kept:
        p = P[k["id"]]
        report["checks"].append({"posting_id": p["id"], **checks.liveness(p["id"], todays_ids)})
        report["checks"].append({"posting_id": p["id"], **checks.location(p, claimed_us=k["us"])})
        if not use_claude:
            continue
        if not budget.take("claude"):
            report["claims"].append({"posting_id": p["id"], "status": "not extracted (budget)"})
            continue
        e = extract.extract(p)
        report["claims"].append(e)
        trace("S6-extract", name, posting_id=p["id"], status=e["status"], model=e.get("model"))
        if e["status"] != "valid":
            continue
        for field, c in e["claims"].items():
            if c["status"] == "not stated":
                r = checks.not_stated(p, field)
            elif field == "pay":
                r = checks.pay(p, c)
            else:
                r = checks.quote_in_source(p, c["quote"])
            if c["status"] == "unverified":
                r = {**r, "status": "unverified", "detail": "quote sits in suspicious (instruction-like) text"}
            report["checks"].append({"posting_id": p["id"], "claim": field, "value": c["value"], **r})
            if c["status"] == "unverified" or r["status"] == "fail":
                changes["notes"].append(memory.note(name, run_id, p["id"], c.get("quote") or "", kind=f"flag:{field}"))
    for c in report["checks"]:
        trace("S7-check", name, **{k: v for k, v in c.items() if k in ("posting_id", "check", "claim", "status")})
    # S7: this worker's summary slots, recomputed from the trace, must match what it reports
    claimed = slots_from_report(report)
    if plant_error:
        claimed = {**claimed, f"new_{name}": 99}
    recomputed = slots_from_trace(trace.lines(), name)
    s7 = checks.summary_vs_trace(checks.render_summary(claimed), recomputed)
    # Independent recount (added after the TA review): new/gone recomputed from the S0 snapshot + the saved
    # raw file by recount.py, which shares no code with diff.assess. The trace check above is consistency only.
    import recount
    for board, got in todays.items():
        b = report["boards"][board]
        try:
            rc = recount.board_counts(board, snapshot, run_dir / got["raw"])
        except (OSError, ValueError, KeyError) as e:  # a missing/unreadable saved file fails the check, never passes it
            s7 = {**s7, "status": "fail", "mismatches": s7["mismatches"] + [{"board": board, "recount_error": str(e)}]}
            continue
        if b["suspect"]:
            continue
        ok = (rc["new"], rc["gone"]) == (b["new"], b["gone"]) and not (set(b["new_ids"]) & set(snapshot["postings"]))
        trace("S7-independent-recount", name, board=board, new=rc["new"], gone=rc["gone"], agree=ok)
        if not ok:
            s7 = {**s7, "status": "fail", "mismatches": s7["mismatches"] + [{"board": board, "recount": rc, "report": b}]}
    trace("S7-summary-vs-trace", name, status=s7["status"], mismatches=s7["mismatches"], unslotted=s7["unslotted"])
    report["s7"] = s7
    if barrier:
        try:
            barrier.wait()  # both workers reach S8 together: their compare-and-swap writes really race
        except threading.BrokenBarrierError:
            pass
    if stop is not None and stop.is_set():
        report["s8"] = {"outcome": "not written: run stopped (another worker hit a run error)"}
        trace("S8-write", name, outcome=report["s8"]["outcome"])
        return report
    if s7["status"] != "pass":
        report["s8"] = {"outcome": "not written: S7 failed"}
        trace("S8-write", name, outcome="not written: S7 failed")
        return report
    res = memory.commit(MEM, snapshot, changes, attempts=BUDGETS["cas_attempts"],
                        log=lambda ev: trace("S8-stale-write-rejected", name, **ev))
    report["s8"] = res
    trace("S8-write", name, outcome=res["outcome"], version=res["version"], events=res["events"])
    return report


def slots_from_report(r):
    w = r["worker"]
    return {f"boards_ok_{w}": sum(b["ok"] for b in r["boards"].values()),
            f"new_{w}": sum(b["new"] for b in r["boards"].values()),
            f"gone_{w}": sum(b["gone"] for b in r["boards"].values()),
            f"unknown_{w}": sum(b["unknown"] for b in r["boards"].values()),
            f"shortlisted_{w}": len(r["shortlist"])}


def slots_from_trace(lines, w):
    d = [l for l in lines if l["step"] == "S3S4-diff" and l["worker"] == w]
    f = [l for l in lines if l["step"] == "S5-filter" and l["worker"] == w]
    return {f"boards_ok_{w}": sum(l["ok"] for l in d), f"new_{w}": sum(l["new"] for l in d),
            f"gone_{w}": sum(l["gone"] for l in d), f"unknown_{w}": sum(l["unknown"] for l in d),
            f"shortlisted_{w}": sum(l["shortlisted"] for l in f)}


def run(use_claude=True, race=True, plant=None):
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = HERE / "runs" / stamp
    trace = Trace(run_dir / "trace.jsonl")
    snapshot = memory.load(MEM) or replay(trace)
    trace("S0-load", version=snapshot["version"], postings=len(snapshot["postings"]))
    budget = Budget()
    barrier = threading.Barrier(2, timeout=1200) if race else None
    stop = threading.Event()
    with cf.ThreadPoolExecutor(2) as ex:
        futs = {w: ex.submit(worker, w, b, snapshot, run_dir, stamp, budget, trace, use_claude, barrier, plant == w,
                             stop) for w, b in WORKERS.items()}
        reports = {w: f.result() for w, f in futs.items()}
    # S9 joint summary from named slots; S10 final check against the trace
    slots = {}
    for w, r in reports.items():
        slots.update(slots_from_report(r))
    md = checks.render_summary(slots, header=f"# Job-Search Agent 4 — run {stamp}")
    final = checks.summary_vs_trace(md, {k: v for w in reports for k, v in slots_from_trace(trace.lines(), w).items()})
    trace("S10-final-check", status=final["status"], mismatches=final["mismatches"])
    (run_dir / "reports.json").write_text(json.dumps(reports, indent=1, ensure_ascii=False, default=str))
    out = run_dir / ("summary.md" if final["status"] == "pass" else "summary.FAILED-CHECK.md")
    out.write_text(md if final["status"] == "pass" else "# FAILED CHECK — not published\n\n" + json.dumps(final, indent=1))
    end = memory.load(MEM)
    trace("end", memory_version=end["version"], requests=budget.requests, claude_calls=budget.claude)
    print(f"run {stamp}: memory v{snapshot['version']} -> v{end['version']}; requests {budget.requests}, "
          f"claude calls {budget.claude}; S10 {final['status']}")
    for w, r in reports.items():
        print(f"  worker {w}: S7 {r['s7']['status']}, S8 {r['s8'].get('outcome')} {r['s8'].get('events', '')}")
        for b, x in r["boards"].items():
            print(f"    {b}: ok={x['ok']} fetched={x['fetched']} new={x['new']} gone={x['gone']} "
                  f"unknown={x['unknown']} reappeared={x['reappeared']}")
    return run_dir


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "replay":
        print(replay()["version"])
    else:
        run(use_claude="--no-claude" not in sys.argv, race="--no-race" not in sys.argv)

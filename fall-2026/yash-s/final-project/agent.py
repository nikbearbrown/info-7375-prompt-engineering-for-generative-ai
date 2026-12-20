"""The agent loop: observe, decide, propose, compare, record, stop (CONTRACT.md sections 1, 9-11).

ADAPTED by Claude Code on 2026-12-17 from JS5 run_js5.py and js5_worker.py (commit 8a946392) and the fetch-and-retry
step of JS4 watcher.py (s2_fetch, commit ec1850c4). JS4's memory, lookups and S12 checks are not carried over
(see "Not carried over" below).

    python3 -B agent.py --offline [--run-id ID]     SIMULATED (C10.4): the saved listings in fixtures/listings/,
                                                    no network; everything is written under simulated/
    python3 -B agent.py --live --run-id ID          LIVE: refused unless (1) config/live-approval.json records
                                                    Yash's approval of this run ID, and (2) the held-out set has
                                                    been unsealed (EVALUATION-DESIGN.md 3.3: no agent outcome
                                                    for a held-out posting before unsealing)

One run, in order. Before every step the pause is read again (fail-closed, C11.4):
  1. preflight  not paused; a new run ID (a run never writes into an earlier run's evidence); for --live, (1) and (2)
  2. observe    one listing per board: HTTPS GET through policy.check_request (C11.5), at most 14 requests in the
                whole run (C10.2), at most 3 attempts per board, retrying only a timeout, a 429 or a 5xx. Every
                response body is saved create-only with its SHA-256 in runs/<run-id>/<board>/
  3. decide     every listed posting gets one outcome: propose, skip or escalate (proposal.classify, JS3 v1.2 rules)
  4. propose    proposals/prop-<run-id>.json, create-only (proposal.assemble). A proposal approves nothing
  5. compare    C9.3: entries whose content differs in this run's listings become needs_re_review (Gate.mark_changed)
  6. record     runs/<run-id>/timeline.jsonl is appended as the run goes; run-start.json and run-end.json
Exits: 0 finished (a proposal was written); 1 stopped (paused between steps, a board failed, or the request budget
was used up: NO proposal, and the reason is in run-end.json); 2 refused before starting (nothing written).
A board that does not answer 200 with a non-empty listing stops the run (`board_fetch_failed`). The run never
makes a proposal from partial or missing data (EVALUATION-DESIGN.md section 4, D1).

The agent never decides, approves, refuses or revokes: it has no call to the gate's submit() or revoke()
(tests/test_gate_regressions.py checks this). It calls no model API (N3) and sends nothing but GET requests (N2).

Not carried over from JS4/JS5, and why: JS4's shared memory and its diff of new and removed postings, the
single-posting lookups during a run, and the S12 checks. The gate's liveness check (A9) and verification
(gate_cli.py verify) do the lookups now, with their evidence in liveness/. REUSE-MAP.md lists the plan as it was.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

import gate as GATE
import liveness as LIVE
import pause as PAUSE
import policy
import proposal as PROP
import reasons as REASONS
import review_card as CARD

HERE = Path(__file__).resolve().parent
BOARDS = ("anthropic", "openai")                     # C1.2
MAX_REQUESTS = 14                                    # C10.2
MAX_ATTEMPTS = 3
RETRY = {None, 429, 500, 502, 503, 504}
SAFE_RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,100}$")
ATS = {"anthropic": "greenhouse", "openai": "ashby"}


class Refused(Exception):
    pass


class Stopped(Exception):
    def __init__(self, reason, detail):
        super().__init__(f"{reason}: {detail}")
        self.reason, self.detail = reason, detail


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)


def iso(dt):
    return GATE.iso(dt)


# ------------------------------------------------------------------ preflight checks for a live run
def live_approval_problem(root, run_id):
    """None if config/live-approval.json approves this run ID (written by Yash only), else why not."""
    try:
        rec = json.loads((Path(root) / "config" / "live-approval.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "there is no readable config/live-approval.json"
    if rec.get("run_id") != run_id:
        return f"config/live-approval.json approves run {rec.get('run_id')!r}, not {run_id!r}"
    if rec.get("approved_by") not in REASONS.allowed_approvers(root):
        return "config/live-approval.json is not signed by an approver on config/approvers.json"
    if REASONS.reason_problem(rec.get("reason")):
        return "config/live-approval.json needs a reason of at least 20 characters"
    return None


def heldout_unsealed_problem(root):
    """None only if the held-out key map and labels are committed in evaluation/heldout/ and match their seals."""
    folder = Path(root) / "evaluation" / "heldout"
    for name, seal in (("key_map.json", "key_map.sha256"), ("labels.csv", "labels.sha256")):
        f, s = folder / name, folder / seal
        if not f.exists() or not s.exists():
            return (f"the held-out set is not unsealed (evaluation/heldout/{name} or {seal} is missing); a live run "
                    f"would compute agent outcomes for held-out postings (EVALUATION-DESIGN.md 3.3)")
        if hashlib.sha256(f.read_bytes()).hexdigest() != s.read_text(encoding="utf-8").split()[0]:
            return f"evaluation/heldout/{name} does not match its seal"
    return None


# ------------------------------------------------------------------ one run
class Run:
    def __init__(self, root, run_id, mode, transport, clock=utc_now, sleep=time.sleep):
        self.root = Path(root)
        self.mode = mode
        self.store = self.root / "simulated" if mode == "offline" else self.root
        self.run_id = run_id
        self.dir = self.store / "runs" / run_id
        self.transport, self.clock, self.sleep = transport, clock, sleep
        self.requests = 0

    def rel(self, path):
        return str(Path(path).relative_to(self.store))

    def log(self, step, event, **fields):
        rec = dict({"at": iso(self.clock()), "step": step, "event": event}, **fields)
        fd = os.open(self.dir / "timeline.jsonl", os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            os.write(fd, (json.dumps(rec, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8"))
        finally:
            os.close(fd)

    def write_new(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "xb") as f:                     # create-only: evidence is never overwritten
            f.write(data)
        return hashlib.sha256(data).hexdigest()

    def check_pause(self, step):
        state, why = PAUSE.state(self.root)
        if state != "running":
            raise Stopped("paused", f"before {step}: {why}")

    # -------------------------------------------------------------- 2. observe
    def observe(self, board):
        url = LIVE.LISTING_URLS[board]
        last = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            if self.requests >= MAX_REQUESTS:
                raise Stopped("budget_exhausted", f"{board}: the run's {MAX_REQUESTS} requests are used up")
            policy.check_request("GET", url)
            self.requests += 1
            try:
                r = self.transport(url)
            except policy.PolicyViolation:
                raise
            except Exception as e:                                       # any transport failure counts as no answer
                r = {"status": None, "error": f"{type(e).__name__}: {e}"}
            status, body = r.get("status"), r.get("body") or b""
            name = f"raw-{ATS[board]}-{board}-attempt{attempt}-{'http' + str(status) if isinstance(status, int) else 'noanswer'}.json"
            sha = self.write_new(self.dir / board / name, body) if body else None
            self.log("observe", "response", board=board, attempt=attempt, url=url, http_status=status,
                     error=r.get("error"), raw_file=self.rel(self.dir / board / name) if body else None,
                     sha256=sha, bytes=len(body), requests_used=self.requests)
            if status == 200:
                try:
                    doc = json.loads(body)
                    jobs = doc["jobs"]
                    if not isinstance(jobs, list) or not jobs:
                        raise ValueError("the listing has no postings")
                except (ValueError, KeyError, TypeError) as e:
                    raise Stopped("board_fetch_failed", f"{board}: HTTP 200, but {e}")
                return doc, self.rel(self.dir / board / name), sha
            last = f"HTTP {status}" if isinstance(status, int) else (r.get("error") or "no answer")
            if status not in RETRY:
                break
            if attempt < MAX_ATTEMPTS and self.mode == "live":
                self.sleep(2 ** attempt)
        raise Stopped("board_fetch_failed", f"{board}: {last}")

    # -------------------------------------------------------------- the whole loop
    def execute(self):
        started = self.clock()
        self.dir.mkdir(parents=True)
        start = {"record": "run_start", "run_id": self.run_id, "mode": self.mode,
                 "data_label": "SIMULATED" if self.mode == "offline" else "LIVE", "boards": list(BOARDS),
                 "started_at": iso(started), "max_requests": MAX_REQUESTS, "persona": PROP.PERSONA}
        if self.mode == "offline":
            start["fixtures"] = "fixtures/listings/ (HISTORICAL public postings observed 2026-12-12, replayed now)"
        self.write_new(self.dir / "run-start.json", GATE.json_bytes(start))
        self.log("preflight", "passed", mode=self.mode)
        end = {"record": "run_end", "run_id": self.run_id, "proposal": None, "marked_needs_re_review": []}
        try:
            observed, sources = {}, {}
            for board in BOARDS:
                self.check_pause(f"observe {board}")
                doc, raw_rel, raw_sha = self.observe(board)
                observed[board] = (doc, raw_rel, raw_sha)
                sources[board] = {"listing_url": LIVE.LISTING_URLS[board], "http_status": 200, "raw_file": raw_rel,
                                  "raw_sha256": raw_sha, "listed": len(doc["jobs"])}
            self.check_pause("decide")
            rules, resolutions = PROP.load_rules(HERE), PROP.load_resolutions(self.root)
            outcomes = []
            for board, (doc, raw_rel, raw_sha) in observed.items():
                for i, job in enumerate(doc["jobs"]):
                    outcomes.append(PROP.classify(job, board, i, doc, raw_rel, raw_sha, self.run_id, rules, resolutions))
            self.log("decide", "classified", postings=len(outcomes),
                     outcomes={k: sum(1 for o in outcomes if o["outcome"] == k) for k in ("propose", "skip", "escalate")})
            self.check_pause("propose")
            observed_at = started
            scope = {"boards": list(BOARDS), "persona": PROP.PERSONA, "observation_date": iso(observed_at)[:10]}
            prop = PROP.assemble(scope, self.run_id, iso(observed_at), sources, outcomes, iso(self.clock()),
                                 "SIMULATED" if self.mode == "offline" else "LIVE")
            path, fingerprint = PROP.write_proposal(self.store, prop)
            end["proposal"] = {"file": self.rel(path), "fingerprint": fingerprint, "counts": prop["counts"]}
            self.log("propose", "written", proposal=self.rel(path), fingerprint=fingerprint, counts=prop["counts"])
            self.check_pause("compare")
            current = {f"{b}:{j['id']}": CARD.posting_content(j, b)[0]
                       for b, (doc, _, _) in observed.items() for j in doc["jobs"]}
            gate = GATE.Gate(self.root, simulated=self.mode == "offline", transport=None, clock=self.clock)
            end["marked_needs_re_review"] = gate.mark_changed(current, f"runs/{self.run_id}/")
            self.log("compare", "done", marked_needs_re_review=end["marked_needs_re_review"])
            end.update(status="finished", reason=None)
        except Stopped as e:
            end.update(status="stopped", reason=e.reason, detail=e.detail)
            self.log("stop", e.reason, detail=e.detail)
        except PAUSE.Paused as e:
            end.update(status="stopped", reason="paused", detail=str(e))
            self.log("stop", "paused", detail=str(e))
        end.update(ended_at=iso(self.clock()), requests_used=self.requests)
        self.write_new(self.dir / "run-end.json", GATE.json_bytes(end))
        return end


def start_run(root, mode, run_id=None, transport=None, clock=utc_now, sleep=time.sleep):
    """Preflight (raises Refused, nothing written), then one run. Returns run-end's record."""
    root = Path(root)
    state, why = PAUSE.state(root)
    if state != "running":
        raise Refused(f"paused: {why}")
    run_id = run_id or f"{mode}-{clock().strftime('%Y%m%dT%H%M%SZ')}"
    if not SAFE_RUN_ID.match(run_id):
        raise Refused(f"run ID {run_id!r}: letters, digits, '.', '_' and '-' only")
    if mode == "live":
        for problem in (live_approval_problem(root, run_id), heldout_unsealed_problem(root)):
            if problem:
                raise Refused(problem)
        transport = transport or LIVE.live_get()
    else:
        transport = transport or LIVE.fixture_get(root / "fixtures" / "listings")
    run = Run(root, run_id, mode, transport, clock, sleep)
    if run.dir.exists():
        raise Refused(f"run {run_id} already exists: every run has its own ID and evidence")
    return run.execute()


def main(argv=None):
    ap = argparse.ArgumentParser(description="The agent loop (one run).")
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--offline", action="store_true", help="SIMULATED: saved listings, no network")
    group.add_argument("--live", action="store_true", help="LIVE: needs config/live-approval.json and the unsealed held-out set")
    ap.add_argument("--run-id")
    a = ap.parse_args(argv)
    if a.live and not a.run_id:
        ap.error("--live needs --run-id (the ID that config/live-approval.json approves)")
    try:
        end = start_run(HERE, "live" if a.live else "offline", a.run_id)
    except Refused as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    store = "simulated/" if a.offline else ""
    print(f"{end['status'].upper()}  run {end['run_id']}  requests {end['requests_used']} of {MAX_REQUESTS}")
    if end["status"] != "finished":
        print(f"stopped: {end['reason']}: {end.get('detail')}  (no proposal was made)")
        return 1
    p = end["proposal"]
    print(f"proposal: {store}{p['file']}  fingerprint {p['fingerprint'][:12]}")
    print(f"counts: {json.dumps(p['counts'])}")
    if end["marked_needs_re_review"]:
        print(f"marked needs_re_review (content changed, C9.3): {', '.join(end['marked_needs_re_review'])}")
    print("Nothing was approved. Review the proposal in the review page: python3 -B server.py"
          + (" --offline" if a.offline else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())

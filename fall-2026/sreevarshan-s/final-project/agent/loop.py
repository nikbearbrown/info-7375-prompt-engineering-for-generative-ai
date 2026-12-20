"""Bounded agent loop: observe -> decide -> act -> record, until a stop condition holds.

    python3 -m agent.loop            offline: liveness from the bundled file, 0 HTTP requests
    python3 -m agent.loop --live     the real run's liveness check sends GETs (only on the author's yes)

The queue holds at most MAX_ITERATIONS = 3 runs, one per iteration:
  1. real               liveness (bundled file, or live GETs with --live) -> gate at the real UTC clock
                        (production) -> proposal if any -> supervised run in production mode, which
                        looks for approvals/<fingerprint>.json and acts only if every rule, 16 included, passes
  2. eval_seeded        evaluation, test mode: bundled evidence at a SEEDED clock, a TEST approval record;
                        expected: the supervised run writes a TEST shortlist (effective approve)
  3. eval_changed       evaluation, test mode: the same approval after one posting's title is changed;
                        expected: refused_by_gate (rule 1), nothing written

Stop conditions (checked every iteration, never "the model said done"):
  STOP file present -> incomplete; request or time budget used up -> budget_exhausted;
  queue empty -> finished; a tool raised -> error; MAX_ITERATIONS reached with work left -> incomplete.

Budget for the whole loop: MAX_REQUESTS = 100 HTTP requests, TIME_LIMIT_SECONDS = 120.

Permission policy, enforced in code by Policy: files are written only under output/; HTTP is GET only,
https, to boards-api.greenhouse.io and api.lever.co only, no redirects, no credentials or auth headers
(no login). The loop never writes approvals/ and never creates an approval record for production.

State: output/loop_state.json. Trace: every observation, decision and result in output/loop_trace.jsonl.
"""
from __future__ import annotations

import copy
import http.client
import json
import os
import ssl
import sys
import time
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, urlparse

from agent import approval, evidence, gate
from agent import supervised_run as sr

REPO = Path(__file__).resolve().parents[1]
MAX_ITERATIONS = 3
MAX_REQUESTS = 100
TIME_LIMIT_SECONDS = 120
HTTP_TIMEOUT_SECONDS = 5
MAX_BODY_BYTES = 2_000_000
ALLOWED_HOSTS = {"boards-api.greenhouse.io", "api.lever.co"}
ALLOWED_METHODS = {"GET"}
FORBIDDEN_HEADERS = {"authorization", "cookie", "proxy-authorization"}
GREENHOUSE_BOARDS = {"databricks", "stripe"}
LEVER_SITE = "spotify"
STOP_FILE = "STOP"
QUEUE = ("real", "eval_seeded", "eval_changed")
SEEDED_BUILD = "2026-12-01T12:00:00Z"     # 43 h after the bundled liveness run: SEEDED clock, not an observation
SEEDED_APPROVE = "2026-12-01T12:30:00Z"
SEEDED_RUN = "2026-12-01T13:00:00Z"
EXIT_CODES = {"finished": 0, "incomplete": 1, "error": 2, "budget_exhausted": 3}


class PolicyViolation(Exception):
    """An action the permission policy forbids. Raised before anything is written or sent."""


class BudgetExhausted(Exception):
    pass


# ---------------------------------------------------------------- policy and budget

@dataclass
class Policy:
    output_root: Path

    def check_write(self, path: Path) -> Path:
        target = Path(path).resolve()
        root = Path(self.output_root).resolve()
        if not target.is_relative_to(root):
            raise PolicyViolation(f"write to {path} refused: only {root} is writable")
        return target

    def check_request(self, method: str, url: str, headers: dict | None = None) -> None:
        if method.upper() not in ALLOWED_METHODS:
            raise PolicyViolation(f"{method} refused: only GET is allowed")
        u = urlparse(url)
        if u.scheme != "https" or u.hostname not in ALLOWED_HOSTS or u.port not in (None, 443):
            raise PolicyViolation(f"request to {url!r} refused: https to {sorted(ALLOWED_HOSTS)} only")
        if u.username or u.password:
            raise PolicyViolation("credentials in a URL are refused (no login)")
        bad = sorted(h for h in (headers or {}) if h.lower() in FORBIDDEN_HEADERS)
        if bad:
            raise PolicyViolation(f"headers {bad} refused (no login)")


@dataclass
class Budget:
    max_requests: int = MAX_REQUESTS
    time_limit: float = TIME_LIMIT_SECONDS
    clock: object = time.monotonic
    requests_made: int = 0
    started: float = field(default=None)

    def __post_init__(self):
        if self.started is None:
            self.started = self.clock()

    def elapsed(self) -> float:
        return self.clock() - self.started

    def exhausted(self) -> str | None:
        if self.requests_made >= self.max_requests:
            return f"request budget used: {self.requests_made}/{self.max_requests}"
        if self.elapsed() >= self.time_limit:
            return f"time budget used: {self.elapsed():.1f}s/{self.time_limit}s"
        return None

    def spend_request(self) -> None:
        why = self.exhausted()
        if why is None and self.elapsed() + HTTP_TIMEOUT_SECONDS > self.time_limit:
            why = f"time budget would be exceeded by one more request ({self.elapsed():.1f}s used)"
        if why:
            raise BudgetExhausted(why)
        self.requests_made += 1


# ---------------------------------------------------------------- tools

class FileWriter:
    """The loop's only way to write files; every path goes through the policy first."""

    def __init__(self, policy: Policy):
        self.policy = policy

    def write_json(self, path: Path, obj) -> Path:
        target = self.policy.check_write(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(target.name + ".tmp")
        tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, target)
        return target

    def append_jsonl(self, path: Path, obj) -> Path:
        target = self.policy.check_write(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(obj, sort_keys=True, ensure_ascii=False) + "\n")
        return target


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def ssl_context() -> tuple[ssl.SSLContext, str]:
    """TLS context that verifies certificates. Uses certifi's CA bundle when installed, because some Python
    installs (python.org builds without 'Install Certificates', for example) have no usable system bundle,
    which made the 2026-12-18 live run fail with CERTIFICATE_VERIFY_FAILED. Verification is never turned off."""
    try:
        import certifi
    except ImportError:
        return ssl.create_default_context(), "system default (certifi not installed)"
    return ssl.create_default_context(cafile=certifi.where()), f"certifi {certifi.where()}"


def http_get(url: str, timeout: float) -> tuple[int, bytes]:
    """Real read-only GET. Used only with --live."""
    req = urllib.request.Request(url, method="GET",
                                 headers={"User-Agent": "final-project-liveness/0.1", "Accept": "application/json"})
    ctx, _ = ssl_context()
    try:
        with urllib.request.build_opener(_NoRedirect, urllib.request.HTTPSHandler(context=ctx)).open(
                req, timeout=timeout) as resp:
            return resp.status, resp.read(MAX_BODY_BYTES)
    except HTTPError as exc:
        return exc.code, b""


def check_url(p: dict) -> str:
    pid = quote(p["id"], safe="")
    if p["ats"] == "greenhouse" and p["board"] in GREENHOUSE_BOARDS:
        return f"https://boards-api.greenhouse.io/v1/boards/{p['board']}/jobs/{pid}"
    if p["ats"] == "lever" and p["board"] == LEVER_SITE:
        return f"https://api.lever.co/v0/postings/{LEVER_SITE}/{pid}"
    raise PolicyViolation(f"board {p['board']!r} / ats {p['ats']!r} has no allowed endpoint")


class LivenessTool:
    """Read-only liveness check (rules adapted from eng_job_5 js5/refresh_liveness.py): one GET per posting;
    200 naming the same id -> live, 404 -> gone, anything else -> error. Every request is policy-checked and
    charged to the loop budget first. A budget stop raises BudgetExhausted; partial results are not used."""

    def __init__(self, policy: Policy, budget: Budget, get=http_get, now=None):
        self.policy, self.budget, self.get = policy, budget, get
        self.now = now or (lambda: datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))

    def check(self, items: list[dict]) -> dict:
        started, results = self.now(), []
        for p in items:
            url = check_url(p)
            self.policy.check_request("GET", url)
            self.budget.spend_request()
            try:
                code, body = self.get(url, HTTP_TIMEOUT_SECONDS)
            except (OSError, http.client.HTTPException) as exc:
                code, body, status = None, b"", "error"
                detail = f"{type(exc).__name__}: {exc}"
            else:
                status, detail = "error", f"HTTP {code}"
                if code == 404:
                    status, detail = "gone", ""
                elif code == 200:
                    try:
                        same = str(json.loads(body).get("id")) == p["id"]
                    except (ValueError, AttributeError, TypeError):
                        same = False
                    status, detail = ("live", "") if same else ("error", "HTTP 200 but body does not name this id")
            results.append({**p, "status": status, "http_code": code, "checked_at": self.now(), "detail": detail})
        return {"run": {"started_at": started, "finished_at": self.now(), "requests_made": self.budget.requests_made,
                        "source": "agent.loop LivenessTool (live GETs)", "python": sys.executable,
                        "python_version": sys.version.split()[0], "ca_bundle": ssl_context()[1]},
                "results": results}


class GateRunner:
    """Load evidence and run the gate. Writes nothing itself."""

    def __init__(self, root: Path):
        self.root = Path(root)

    def run(self, now: str, *, liveness_rel: str = evidence.LIVENESS, test_mode: bool) -> gate.GateResult:
        snap = evidence.load_snapshot(self.root, liveness_rel)
        return gate.run(snap, now, test_mode=test_mode, spec_path=self.root / "APPROVAL.md")


# ---------------------------------------------------------------- the loop

def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Loop:
    def __init__(self, *, root: Path = REPO, output_root: Path | None = None, approvals_dir: Path | None = None,
                 live: bool = False, get=http_get, budget: Budget | None = None, utc_now=_utc_now,
                 max_iterations: int = MAX_ITERATIONS, queue=QUEUE):
        self.root = Path(root)
        self.output_root = Path(output_root) if output_root else self.root / "output"
        self.approvals_dir = Path(approvals_dir) if approvals_dir else self.root / "approvals"
        self.live, self.utc_now, self.max_iterations = live, utc_now, max_iterations
        self.policy = Policy(self.output_root)
        self.budget = budget or Budget()
        self.writer = FileWriter(self.policy)
        self.liveness = LivenessTool(self.policy, self.budget, get=get, now=utc_now)
        self.gate = GateRunner(self.root)
        self.queue = list(queue)
        self.loop_id = utc_now().replace("-", "").replace(":", "")
        self.run_dir = self.output_root / "loop" / self.loop_id
        self.state_path = self.output_root / "loop_state.json"
        self.trace_path = self.output_root / "loop_trace.jsonl"
        self.done: list[dict] = []
        self.iteration = 0

    # record
    def record(self, kind: str, **data) -> None:
        self.writer.append_jsonl(self.trace_path, {
            "loop_id": self.loop_id, "iteration": self.iteration, "kind": kind, "time": self.utc_now(),
            "requests_made": self.budget.requests_made, "elapsed_seconds": round(self.budget.elapsed(), 3), **data})

    def save_state(self, status: str | None, reason: str | None = None) -> None:
        self.writer.write_json(self.state_path, {
            "loop_id": self.loop_id, "status": status, "reason": reason, "live": self.live,
            "iteration": self.iteration, "max_iterations": self.max_iterations,
            "queue_remaining": self.queue, "runs_done": self.done,
            "budget": {"requests_made": self.budget.requests_made, "max_requests": self.budget.max_requests,
                       "elapsed_seconds": round(self.budget.elapsed(), 3),
                       "time_limit_seconds": self.budget.time_limit}})

    # observe
    def observe(self) -> dict:
        obs = {"stop_file": (self.root / STOP_FILE).exists(), "budget": self.budget.exhausted(),
               "queue": list(self.queue), "iteration": self.iteration}
        self.record("observation", **obs)
        return obs

    # decide
    def decide(self, obs: dict) -> tuple[str, str | None]:
        if obs["stop_file"]:
            return "stop", "incomplete:STOP file present"
        if obs["budget"]:
            return "stop", f"budget_exhausted:{obs['budget']}"
        if not obs["queue"]:
            return "stop", "finished:queue empty"
        if obs["iteration"] >= self.max_iterations:
            return "stop", f"incomplete:max iterations ({self.max_iterations}) reached"
        return obs["queue"][0], None

    # act
    def act(self, name: str) -> dict:
        return {"real": self._real, "eval_seeded": self._eval_seeded, "eval_changed": self._eval_changed}[name]()

    def run(self) -> dict:
        self.save_state("running")
        status, reason = "error", "loop ended without a decision"
        while True:
            obs = self.observe()
            action, stop = self.decide(obs)
            self.record("decision", action=action, stop=stop)
            if action == "stop":
                status, reason = stop.split(":", 1)
                break
            self.iteration += 1
            try:
                result = self.act(action)
            except BudgetExhausted as exc:
                self.record("result", action=action, error=f"BudgetExhausted: {exc}")
                status, reason = "budget_exhausted", str(exc)
                break
            except Exception as exc:   # explicit error: stop, never continue past a failing tool
                self.record("result", action=action, error=f"{type(exc).__name__}: {exc}")
                status, reason = "error", f"{action}: {type(exc).__name__}: {exc}"
                break
            self.queue.pop(0)
            self.done.append({"run": action, **result})
            self.record("result", action=action, result=result)
            self.save_state("running")
        self.save_state(status, reason)
        self.record("stop", status=status, reason=reason)
        return {"status": status, "reason": reason, "runs_done": self.done, "loop_id": self.loop_id,
                "requests_made": self.budget.requests_made}

    # ------------------------------------------------------------ the three runs

    def _real(self) -> dict:
        now = self.utc_now()
        d = self.run_dir / "real"
        liveness_rel = evidence.LIVENESS
        if self.live:
            items = [{k: str(r[k]) for k in ("id", "board", "ats", "title", "url")}
                     for r in json.loads((self.root / evidence.LIVENESS).read_text(encoding="utf-8"))["results"]]
            report = self.liveness.check(items)
            path = self.writer.write_json(d / "liveness_results.json", report)
            liveness_rel = path.relative_to(self.root.resolve()).as_posix()
        res = self.gate.run(now, liveness_rel=liveness_rel, test_mode=False)
        self.writer.write_json(d / "summary.json", res.summary)
        prop_path = d / "proposal.json"
        if res.proposal:
            self.writer.write_json(prop_path, res.proposal)
        self.policy.check_write(self.output_root / "audit.jsonl")
        sup = sr.run(prop_path, root=self.root, approvals_dir=self.approvals_dir, output_dir=self.output_root,
                     test_mode=False, spec_path=self.root / "APPROVAL.md", label="agent.loop real")
        return {"mode": "production", "clock": now, "liveness": liveness_rel, "counts": res.summary["counts"],
                "evidence_fresh": res.summary["evidence_fresh"],
                "proposal_fingerprint": res.proposal["fingerprint"] if res.proposal else None,
                "supervised": {"effective": sup["effective"], "reason": sup["reason"],
                               "failed_rules": sup["audit_line"]["failed_rules"],
                               "written": sup["audit_line"]["written"]}}

    def _seeded(self, name: str, change_title: bool) -> dict:
        d = self.run_dir / name
        approvals, out = d / "approvals", d / "output"
        for p in (approvals, out):
            self.policy.check_write(p)
        res = self.gate.run(SEEDED_BUILD, test_mode=True)
        if not res.proposal:
            raise RuntimeError("seeded evaluation expected a proposal and got none")
        proposal = res.proposal
        record = approval.make_test_record(proposal, approved_at=SEEDED_APPROVE)
        self.writer.write_json(approvals / f"{proposal['fingerprint']}.json", record)
        if change_title:   # the shortlist changes after approval; the stored fingerprint is kept
            proposal = copy.deepcopy(proposal)
            proposal["postings"][0]["title"] += " (changed after approval)"
        prop_path = self.writer.write_json(d / "proposal.json", proposal)
        sup = sr.run(prop_path, root=self.root, approvals_dir=approvals, output_dir=out, now=SEEDED_RUN,
                     test_mode=True, spec_path=self.root / "APPROVAL.md", label=f"agent.loop {name}")
        expected = "refused_by_gate" if change_title else "approve"
        return {"mode": "test (SEEDED clock, TEST record)", "expected": expected, "observed": sup["effective"],
                "as_expected": sup["effective"] == expected, "failed_rules": sup["audit_line"]["failed_rules"],
                "written": sup["audit_line"]["written"]}

    def _eval_seeded(self) -> dict:
        return self._seeded("eval_seeded", change_title=False)

    def _eval_changed(self) -> dict:
        return self._seeded("eval_changed", change_title=True)


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python3 -m agent.loop")
    ap.add_argument("--live", action="store_true", help="send the real run's liveness GETs (author's yes only)")
    args = ap.parse_args(argv)
    res = Loop(live=args.live).run()
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return EXIT_CODES[res["status"]]


if __name__ == "__main__":
    sys.exit(main())

"""The run (PLAN.md v2 P1-P10, with the 2026-11-29 amendment). Two workers share one Budget,
one memory.json and one notes file. Each worker writes its step outputs to runs/<run_id>/<worker>/;
check outputs go to runs/<run_id>/checks/; the shared trace is runs/<run_id>/trace.jsonl."""
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from agent3 import filter as flt
from agent4 import budget as budget_mod
from agent4 import claims as claims_mod
from agent4 import diff as diff_mod
from agent4 import liveness, memory, notes, revise, verify
from agent4.http import NotInReplay
from agent4.policy import Policy, PolicyRefused

GH_LIST = "https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true"
ASHBY_LIST = "https://api.ashbyhq.com/posting-api/job-board/{board}"
WORKERS = {"W-GH": [("greenhouse", "faire"), ("greenhouse", "instacart")],
           "W-ASHBY": [("ashby", "poshmark")]}
FILTER_VERSION = 2


def board_url(system, board):
    return GH_LIST.format(board=board) if system == "greenhouse" else ASHBY_LIST.format(board=board)


def exit_reason(boards, p4_within_budget=True, p10_passed=True, deferred=False, halted_edge=None, unchecked=0):
    """None when complete; otherwise the first reason the run is not complete."""
    if halted_edge:
        return f"halted at edge {halted_edge}"
    bad = [f"{b.get('system')}:{b.get('board')}" for b in boards
           if b.get("outcome") != "parsed" or (b.get("count") or 0) < 1]
    if not boards or bad:
        return f"board(s) not parsed with at least one posting: {bad}"
    if deferred:
        return f"deferred: {deferred}" if isinstance(deferred, str) else "deferred"
    if unchecked:  # amendment 2026-11-29
        return f"deferred checks: {unchecked} unchecked"
    if not p4_within_budget:
        return "P4 stopped by the budget"
    if not p10_passed:
        return "report withheld by P10"
    return None


def exit_status(boards, p4_within_budget=True, p10_passed=True, deferred=False, halted_edge=None, unchecked=0):
    if halted_edge:
        return "halted"
    reason = exit_reason(boards, p4_within_budget, p10_passed, deferred, halted_edge, unchecked)
    return "complete" if reason is None else "incomplete"


def _utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _sha(data):
    return hashlib.sha256(data).hexdigest()


class Halt(Exception):
    def __init__(self, edge, step, reason):
        super().__init__(f"{edge} at {step}: {reason}")
        self.edge, self.step, self.reason = edge, step, reason


class Run:
    def __init__(self, root, run_id, client, clock, config, label="", mode="live", memory_path=None,
                 notes_path=None, now=_utc_now, sleep=time.sleep, constructed=(), config_info=None):
        self.root = Path(root).resolve()
        self.run_id = run_id
        self.client = client
        self.config = config
        self.label, self.mode = label, mode
        self.policy = Policy(self.root, run_id)
        self.budget = budget_mod.Budget(config, clock)
        self.run_dir = self.root / "runs" / run_id
        self.memory_path = Path(memory_path) if memory_path else self.root / "memory" / "memory.json"
        self.notes_path = Path(notes_path) if notes_path else self.root / "notes" / "notes.jsonl"
        self.now, self.sleep = now, sleep
        self.constructed = set(constructed)
        self.config_info = config_info or {"file": None, "sha256": None}
        self.trace = []
        self.boards = []          # every planned board, in order: {"worker","system","board","outcome","count",...}
        self.p4 = []
        self.claims = []
        self.dropped = []
        self.commits = []
        self.diffs = {}
        self.deferred = None
        self.halt = None
        self.p4_within_budget = True
        self._skills = None
        self.memory_before = None
        self._listed_keys = []

    @property
    def skills(self):
        if self._skills is None:
            resume = json.loads((self.root / "data" / "resume.example.json").read_text(encoding="utf-8"))
            self._skills = flt.shipped_skills(resume)
        return self._skills

    # --- files -------------------------------------------------------------------------------
    def _path(self, *parts):
        path = self.run_dir.joinpath(*parts)
        return self.policy.authorize_write(path)

    def _write_json(self, obj, *parts):
        path = self._path(*parts)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        return path

    def t(self, event):
        event = {"step": len(self.trace) + 1, **event}
        self.trace.append(event)
        path = self._path("trace.jsonl")
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")

    def observed_at(self, url):
        fa = getattr(self.client, "fetched_at", None)
        return (fa(url) if fa else None) or self.now()

    # --- one request with the error policy --------------------------------------------------
    def _get(self, worker, url, kind):
        """kind None means the request was already counted (a reserved retry)."""
        self.policy.authorize_fetch(url)
        if kind is not None:
            self.budget.request(worker, kind)
        kind = kind or "retry"
        try:
            status, body = self.client(url, self.budget.timeout_for())
            transient = None
        except NotInReplay:
            self.t({"event": "request", "worker": worker, "kind": kind, "url": url, "http_status": None,
                    "note": "not in replay"})
            raise
        except (TimeoutError, ConnectionError, OSError) as exc:
            status, body, transient = None, b"", type(exc).__name__
        self.t({"event": "request", "worker": worker, "kind": kind, "url": url, "http_status": status,
                "transient": transient})
        return status, body

    # --- P1 to P7 ------------------------------------------------------------------------------
    def prepare(self, worker):
        wdir = self.run_dir / worker
        state = {"worker": worker, "wdir": wdir}
        # P1
        try:
            snap = memory.snapshot(self.memory_path, self.policy.authorize_write(wdir))
        except memory.EdgeFailed as exc:
            raise Halt(exc.edge, "P1", exc.reason)
        if self.memory_before is None:
            self.memory_before = snap["version"]
        state["snapshot"] = snap
        self.t({"event": "snapshot", "worker": worker, "version": snap["version"]})
        # P2
        parsed, raw_files = [], []
        for n, (system, board) in enumerate(WORKERS[worker], 1):
            url = board_url(system, board)
            entry = {"worker": worker, "system": system, "board": board, "url": url, "outcome": "failed",
                     "count": None, "http_status": None, "reason": None}
            self.boards.append(entry)
            if self.deferred:
                entry.update(outcome="not-attempted", reason=f"deferred: {self.deferred}")
                continue
            attempt, status, body = 1, None, b""
            try:
                status, body = self._get(worker, url, "list")
                if status is None or 500 <= status <= 599:
                    try:
                        self.budget.request(worker, "retry")  # reserve the retry before waiting
                    except budget_mod.BudgetRefused as exc:
                        entry["retry_refused"] = str(exc)
                    else:
                        self.sleep(self.config["retry_wait_seconds"])
                        attempt = 2
                        status, body = self._get(worker, url, None)
            except budget_mod.BudgetRefused as exc:
                self.deferred = str(exc)
                entry.update(outcome="not-attempted", reason=f"budget: {exc}")
                continue
            except NotInReplay:
                entry["reason"] = "not in replay"
                continue
            except PolicyRefused as exc:
                entry["reason"] = f"refused: {exc}"
                continue
            fetched_at = self.observed_at(url)
            stem = f"{n:02d}-{system}-{board}"
            self._path(worker, "raw").mkdir(parents=True, exist_ok=True)
            body_path = self._path(worker, "raw", f"{stem}.body")
            body_path.write_bytes(body)
            meta = {"url": url, "http_status": status, "bytes": len(body), "sha256": _sha(body),
                    "fetched_at": fetched_at, "attempt": attempt, "mode": self.mode}
            self._write_json(meta, worker, "raw", f"{stem}.meta.json")
            if _sha(body_path.read_bytes()) != meta["sha256"]:  # P2 -> P3
                raise Halt("P2->P3", "P2", f"{stem}: saved body sha256 differs from its meta")
            result = diff_mod.parse_board(system, board, status, body)
            entry.update(outcome=result["outcome"], count=result["count"], http_status=status,
                         reason=result["reason"], fetched_at=fetched_at, sha256=meta["sha256"])
            self.t({"event": "board", "worker": worker, "board": f"{system}:{board}", "http_status": status,
                    "outcome": result["outcome"], "count": result["count"]})
            result["fetched_at"], result["url"] = fetched_at, url
            parsed.append(result)
            raw_files.append({"system": system, "board": board, "http_status": status, "path": body_path})
        state["boards"], state["raw_files"] = parsed, raw_files
        self._listed_keys += [set(b["ids"]) for b in parsed]
        # P3
        d = diff_mod.diff(parsed, snap)
        listed = {f"{b['system']}:{b['board']}": b["ids"] for b in parsed if b["outcome"] == "parsed"}
        snap_bytes = (wdir / "snapshot.json").read_bytes()
        self._write_json({**d, "listed": listed, "inputs": {
            "snapshot_sha256": _sha(snap_bytes),
            "raw_sha256": {str(r["path"].name): _sha(r["path"].read_bytes()) for r in raw_files}}}, worker, "diff.json")
        for name in ("new", "reappeared", "gone_from_list"):
            for k in d[name]:
                self.t({"event": name, "worker": worker, "key": k})
        state["diff"] = d
        self.diffs[worker] = {name: len(d[name]) for name in d}
        ok_prefixes = {f"{b['system']}:{b['board']}:" for b in parsed if b["outcome"] == "parsed"}
        # P4 (Greenhouse workers only)
        checks = []
        limit = self.config["workers"][worker]["per_job_checks"]
        if limit:
            cands = liveness.candidates(d["gone_from_list"], snap, limit=limit)
            if any(not any(k.startswith(p) for p in ok_prefixes) for k in cands):  # P3 -> P4
                raise Halt("P3->P4", "P4", "a candidate comes from a board that did not parse")
            all_gh = liveness.candidates(d["gone_from_list"], snap, limit=10 ** 9)
            if not self.deferred:
                checks = liveness.check_all(cands, self.client, self.budget, self.run_id, worker=worker,
                                            policy=self.policy, sleep=self.sleep, now=self.now, trace=self.t)
            else:
                checks = [{"key": k, "run_id": self.run_id, "outcome": "unchecked", "http_status": None,
                           "reason": f"deferred: {self.deferred}"} for k in cands]
            for k in all_gh[len(cands):]:
                checks.append({"key": k, "run_id": self.run_id, "outcome": "unchecked", "http_status": None,
                               "reason": f"beyond the {limit} per-job checks"})
            for c in checks:
                if c.get("budget_refused"):
                    self.p4_within_budget = False
                self.t({"event": "check", "worker": worker, "key": c["key"], "http_status": c.get("http_status"),
                        "outcome": c["outcome"]})
            self._write_json(checks, worker, "checks.json")
            self.p4 += checks
        state["checks"] = checks
        # P5
        jobs = {}
        for b in parsed:
            for k, job in b["jobs"].items():
                jobs[k] = (b["system"], b["board"], job, b["url"], b["fetched_at"])
        verdicts, produced = [], []
        for k in d["new"] + d["reappeared"]:
            if k not in jobs:  # P3 -> P5
                raise Halt("P3->P5", "P5", f"{k} is not in this run's parsed list")
            system, board, job, url, obs = jobs[k]
            posting = flt.make_posting(system, board, job, board_status="ok", source=url)
            for field in ("title", "location", "text"):
                if not posting[field]:
                    raise Halt("P3->P5", "P5", f"{k}: missing {field}")
            v = flt.evaluate(posting, self.skills, version=FILTER_VERSION)
            verdicts.append({"key": k, "verdict": v["verdict"], "rule": v["rule"], "reason": v["reason"]})
            if v["verdict"] == "accept":
                produced += claims_mod.produce(system, job, k, k in d["new"], obs, self.run_id)
                self._note(lambda ver, s=system, b=board, j=job, u=url: notes.record_posting(
                    self.notes_path, s, b, j, self.run_id, ver, constructed=k in self.constructed, source=u))
        kept, dropped = claims_mod.admit(produced)
        self.dropped += dropped
        self._write_json({"verdicts": verdicts, "claims": kept, "dropped": dropped}, worker, "claims.json")
        state["verdicts"] = {v["key"]: v for v in verdicts}
        # P6
        snap_saved = json.loads((wdir / "snapshot.json").read_text(encoding="utf-8"))
        recount = verify.recount_new(raw_files, snap_saved)
        new_check = verify.check_new(d["new"], recount)
        self._write_json({"diff_new": len(d["new"]), "recount": len(recount), **new_check}, "checks", f"new-recount-{worker}.json")
        listed_raw = set().union(*verify.listed_from_raw(raw_files).values()) if raw_files else set()
        results = []
        for c in kept:
            system, board, job, url, obs = jobs[c["key"]]
            if c["type"] == "new":
                v = ({"verdict": "verified", "rule": "NEW-recount", "reason": "in the independent recount"}
                     if c["key"] in recount and c["key"] in d["new"] else
                     {"verdict": "unverified", "rule": "NEW-recount", "reason": new_check["reason"]})
            elif c["type"] == "live":
                v = ({"verdict": "verified", "rule": "LIVE-listed", "reason": "listed in a saved raw body"}
                     if c["key"] in listed_raw else
                     {"verdict": "unverified", "rule": "LIVE-listed", "reason": "not in any saved raw body"})
            else:
                v = claims_mod.verify(c, system, job)
            r = {**c, **v, "worker": worker, "source": url}
            if c["key"] in self.constructed:
                r["constructed"] = True
            results.append(r)
            self.t({"event": "claim", "worker": worker, "key": c["key"], "type": c["type"], "verdict": v["verdict"]})
        self._write_json({"new_check": new_check, "claims": results}, worker, "verify.json")
        self._write_json(results, "checks", f"claims-{worker}.json")
        self.claims += results
        state["results"] = results
        if self.deferred:
            state["skip_commit"] = True
            return state
        # P7
        changes = {}
        for b in parsed:
            if b["outcome"] != "parsed":
                continue
            for k in b["ids"]:
                if k in d["new"]:
                    v = state["verdicts"][k]
                    changes[k] = {"source": b["url"], "first_seen": b["fetched_at"], "last_seen": b["fetched_at"],
                                  "last_checked": None, "status": "live", "title": b["jobs"][k].get("title"),
                                  "filter_verdict": v["verdict"], "filter_version": FILTER_VERSION, "facts": []}
                    if k in self.constructed:  # amendment 2026-11-29
                        changes[k]["constructed"] = True
                else:
                    changes[k] = {"last_seen": b["fetched_at"]}
                if k in state["verdicts"]:
                    changes[k].update(filter_verdict=state["verdicts"][k]["verdict"], filter_version=FILTER_VERSION)
        for ch in revise.status_changes(d, checks, self.run_id):
            changes.setdefault(ch["key"], {}).update(ch["record"])
        for r in results:
            changes[r["key"]].setdefault("facts", []).append({
                "claim": r["type"], "value": r["value"], "verdict": r["verdict"], "rule": r["rule"],
                "reason": r["reason"], "evidence": r["evidence"], "source": r["source"], "run_id": self.run_id,
                "observed_at": r["observed_at"], "kind": "verbatim" if r["evidence"]["kind"] == "quote" else "derived"})
        change_list = [{"key": k, "record": rec} for k, rec in sorted(changes.items())]
        proposal = memory.propose(self.policy.authorize_write(wdir), change_list, self.run_id)
        if proposal["expected_version"] != snap_saved["version"]:  # P1 -> P7, P7 -> P8
            raise Halt("P7->P8", "P7", "expected_version differs from the saved snapshot")
        state["proposal"] = proposal
        state["change_summary"] = _summarise(change_list)
        return state

    def _constructed_seen(self):
        """Constructed keys that were listed by a board parsed in this run."""
        return {k for k in self.constructed if any(k in ids for ids in self._listed_keys)}

    def _note(self, write):
        write(notes.version(self.notes_path))  # read the version right before appending

    # --- P8 ------------------------------------------------------------------------------------
    def commit(self, state):
        worker = state["worker"]
        if state.get("skip_commit"):
            rec = {"worker": worker, "status": "skipped", "reason": f"deferred: {self.deferred}"}
            self.commits.append(rec)
            self._write_json(rec, worker, "commit.json")
            return
        self.policy.authorize_write(self.memory_path)
        result = memory.commit(self.memory_path, state["proposal"], state["checks"], self.run_id)
        rec = {"worker": worker, **result, "expected_version": state["proposal"]["expected_version"],
               "changes": state["change_summary"], "proposal": f"runs/{self.run_id}/{worker}/proposal.json"}
        self.commits.append(rec)
        self._write_json(rec, worker, "commit.json")
        self.t({"event": "commit", "worker": worker, "status": result["status"], "version": result.get("version"),
                "expected_version": state["proposal"]["expected_version"]})
        if result["status"] == "stale":
            self._write_json(rec, "checks", f"stale-write-{worker}.json")
            raise Halt("P7->P8", "P8", f"{worker}: {result['reason']}")
        if result["status"] == "rejected":
            raise Halt("P7->P8", "P8", f"{worker}: rejected: {result['reason']}")
        self._note(lambda ver: notes.append_note(self.notes_path, {
            "kind": "worker_summary", "text": f"{worker} committed memory version {result['version']}",
            "provenance": {"worker": worker, "run_id": self.run_id}}, ver))

    # --- whole run -----------------------------------------------------------------------------
    def execute(self, workers=("W-GH", "W-ASHBY"), interleave=False):
        try:
            if interleave:
                states = [self.prepare(w) for w in workers]
                for s in states:
                    self.commit(s)
            else:
                for w in workers:
                    self.commit(self.prepare(w))
        except Halt as h:
            self.halt = h
        return self.report()

    def report(self):
        # P6 numbers (from the trace) -> P9 display -> P10 check
        numbers = verify.numbers_from_trace(self.trace)
        self._write_json(numbers, "checks", "numbers.json")
        mem_after = None
        try:
            mem_after = json.loads(self.memory_path.read_text(encoding="utf-8"))["version"]
        except (OSError, ValueError, KeyError, TypeError):
            pass
        planned = self.boards
        unchecked = sum(1 for c in self.p4 if c.get("outcome") == "unchecked")
        edge = self.halt.edge if self.halt else None
        status = exit_status(planned, self.p4_within_budget, True, self.deferred or False, edge, unchecked)
        reason = (self.halt.reason if self.halt else
                  exit_reason(planned, self.p4_within_budget, True, self.deferred or False, edge, unchecked))
        report = {
            "run_id": self.run_id, "label": self.label, "mode": self.mode, "exit": status, "exit_reason": reason,
            "p4_unchecked": unchecked, "constructed_postings": sorted(self._constructed_seen()),
            "failed_edge": self.halt.edge if self.halt else None,
            "step_reached": self.halt.step if self.halt else "P10",
            "halt_reason": self.halt.reason if self.halt else None,
            "deferred": self.deferred, "boards": planned, "diff": self.diffs,
            "p4": self.p4, "claims": self.claims, "dropped_claims": self.dropped,
            "memory": {"path": str(self.memory_path.relative_to(self.root)) if self.memory_path.is_relative_to(self.root) else str(self.memory_path),
                       "before": self.memory_before, "after": mem_after, "commits": self.commits},
            "budget": {"config_file": self.config_info.get("file"), "config_sha256": self.config_info.get("sha256"),
                       "values": self.config, **self.budget.summary()},
            "numbers": dict(numbers), "withheld": False,
        }
        self._write_json(report, "report.json")
        # P10: recount from the trace file on disk, never from the report's numbers
        trace_path = self.run_dir / "trace.jsonl"
        trace = ([json.loads(line) for line in trace_path.read_text(encoding="utf-8").splitlines()]
                 if trace_path.exists() else [])
        saved_numbers = json.loads((self.run_dir / "checks" / "numbers.json").read_text(encoding="utf-8"))
        saved_report = json.loads((self.run_dir / "report.json").read_text(encoding="utf-8"))
        p10 = verify.check_report(saved_report, saved_numbers, trace)
        self._write_json(p10, "checks", "p10.json")
        if p10["withheld"]:
            report["withheld"] = True
            if report["exit"] != "halted":
                report["exit"] = "incomplete"
                report["exit_reason"] = "report withheld by P10"
        report["p10"] = p10
        self._write_json(report, "report.json")
        self._path("report.md").write_text(render_md(report), encoding="utf-8", newline="\n")
        return report


def _summarise(change_list):
    out = {"records": len(change_list), "new_records": 0, "status": {}, "facts": 0}
    for ch in change_list:
        rec = ch["record"]
        if "first_seen" in rec:
            out["new_records"] += 1
        if "status" in rec and "first_seen" not in rec:
            out["status"][rec["status"]] = out["status"].get(rec["status"], 0) + 1
        out["facts"] += len(rec.get("facts", []))
    return out


def render_md(r):
    lines = [f"# Run {r['run_id']}", "", f"- Label: {r['label']}", f"- Mode: {r['mode']}",
             f"- Exit: **{r['exit']}**" + (f" (failed edge {r['failed_edge']} at {r['step_reached']}: {r['halt_reason']})" if r["failed_edge"] else ""),
             f"- Exit reason: {r.get('exit_reason')}",
             f"- Constructed postings: {r.get('constructed_postings') or 'none'}",
             f"- Report withheld by P10: {r['withheld']}",
             f"- Memory version: {r['memory']['before']} -> {r['memory']['after']}", "", "## Boards", "",
             "| worker | board | HTTP | outcome | count |", "|---|---|---|---|---|"]
    for b in r["boards"]:
        lines.append(f"| {b['worker']} | {b['system']}:{b['board']} | {b.get('http_status')} | {b['outcome']} | {b.get('count')} |")
    lines += ["", "## Diff", "", "| worker | new | reappeared | gone_from_list |", "|---|---|---|---|"]
    for w, d in r["diff"].items():
        lines.append(f"| {w} | {d['new']} | {d['reappeared']} | {d['gone_from_list']} |")
    lines += ["", "## P4 per-job checks", "", "| key | HTTP | outcome | reason |", "|---|---|---|---|"]
    for c in r["p4"]:
        lines.append(f"| {c['key']} | {c.get('http_status')} | {c['outcome']} | {c.get('reason') or ''} |")
    lines += ["", "## Claims", "", "| key | type | value | verdict | rule |", "|---|---|---|---|---|"]
    for c in r["claims"]:
        lines.append(f"| {c['key']} | {c['type']} | {json.dumps(c['value'], ensure_ascii=False)} | {c['verdict']} | {c['rule']} |")
    lines += ["", "## Commits", ""]
    for c in r["memory"]["commits"]:
        lines.append(f"- {c['worker']}: {c['status']} (expected {c.get('expected_version')}, version {c.get('version', c.get('current_version'))})")
    lines += ["", "## Numbers (P6, displayed by P9)", "", "```json", json.dumps(r["numbers"], indent=2, sort_keys=True), "```", ""]
    return "\n".join(lines)


def run(root, run_id, client, clock=time.monotonic, config=None, workers=("W-GH", "W-ASHBY"), interleave=False, **kw):
    root = Path(root)
    info = kw.pop("config_info", None)
    if config is None:
        cfg_path = root / "config" / "budgets.json"
        config = budget_mod.load(cfg_path, root / "PLAN.md")
        info = {"file": "config/budgets.json", "sha256": _sha(cfg_path.read_bytes())}
    r = Run(root, run_id, client, clock, config, config_info=info, **kw)
    return r.execute(workers=workers, interleave=interleave)

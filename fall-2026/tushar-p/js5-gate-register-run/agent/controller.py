"""The JS4 run controller (PLAN.md v0.2 sections 4, 6 and 8, steps S, G, A and the report).

One process: it checks memory consistency, freezes the pre-run memory, and runs two watcher
threads (Greenhouse, Ashby) that share ONE budget, ONE memory store (one writer lock) and
ONE serialized trace. It then writes diff.json and summary.json for the run.

It never takes the output-root OS lock itself: the parent supervisor holds that lock for the
child's whole life. Run as a program, it refuses to start unless a supervisor launched it
(supervisor.require_supervisor), and every memory commit re-checks that the lock is held.

Exits (inherited JS3 F15 codes): finished 0, error 2, incomplete 3, budget-exhausted 4.
Precedence: error > budget-exhausted > incomplete > finished. "incomplete" covers a failed,
anomalous or unattempted listing, an unresolved memory write, or a watcher that had not
finished when the controller stopped waiting.
"""

import argparse
import json
import os
import secrets
import signal
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from . import PROJECT_DIR, js4io, js4limits as L, report
from .config import load_config
from .errors import ConfigError
from .fsio import FileGate
from .js4trace import Trace, utc_now
from .memory import MemoryInconsistent, MemoryStore, sha256
from .watchers import Watcher

FINISHED, ERROR, INCOMPLETE, BUDGET_EXHAUSTED = "finished", "error", "incomplete", "budget-exhausted"
EXIT_CODES = {FINISHED: 0, ERROR: 2, INCOMPLETE: 3, BUDGET_EXHAUSTED: 4}
MODE_LIVE = "live"
DEFAULT_OUT = PROJECT_DIR / "out"


def new_run_id() -> str:
    return datetime.now(timezone.utc).strftime("run-%Y%m%dT%H%M%SZ-") + secrets.token_hex(3)


class Context:
    pass


class Controller:
    def __init__(self, out_root, config_path, *, transport, run_id=None, mode=MODE_LIVE,
                 clock=time.monotonic, sleep=time.sleep, now=utc_now,
                 network_seconds=L.NETWORK_STOP_SECONDS, wait_seconds=None, hooks=None, guard=None,
                 stop_event=None):
        from .sharedbudget import SharedBudget
        self.root = js4io.resolve_root(out_root)
        self.config_path = Path(config_path)
        self.run_id = run_id or new_run_id()
        self.mode = mode
        self.clock, self.now = clock, now
        self.stop_event = stop_event or threading.Event()
        self.budget = SharedBudget(clock, sleep, network_seconds=network_seconds, stop_event=self.stop_event)
        # How long the main thread waits for the watchers: up to the run limit minus a margin
        # for writing the report (the supervisor enforces the hard deadline).
        self.wait_seconds = wait_seconds if wait_seconds is not None else network_seconds + L.FINALIZE_RESERVE_SECONDS - 2
        self.hooks = hooks or {}
        self.store = MemoryStore(self.root, guard=guard, hooks=self.hooks.get("memory"))
        self.transport = transport
        self.started_at = now()

    def run(self) -> dict:
        run_rel = f"runs/{self.run_id}"
        run_dir = self.root / run_rel
        if os.path.lexists(run_dir):
            return {"exit": ERROR, "exit_code": 2, "error": f"run folder {run_dir} already exists"}
        js4io.dest_path(self.root, f"{run_rel}/trace.jsonl")
        trace = Trace(run_dir / "trace.jsonl", self.budget.elapsed, self.now)
        trace.event("run-start", run_id=self.run_id, mode=self.mode, limits=L.as_dict(),
                    network_stop_s=round(self.budget.network_deadline - self.budget.start, 3))
        fatal, workers, pre, pre_doc = None, [], None, None
        try:
            cfg = load_config(FileGate(self.root, self.run_id, config_path=self.config_path), self.config_path)
            trace.event("config", status="valid", boards=[b.key for b in cfg.boards])
            version = self.store.startup_check()
            pre_version, pre_doc, raw = self.store.read()
            data = raw if raw is not None else b"null\n"
            path = js4io.write(self.root, f"{run_rel}/pre-run-memory.json", data, exclusive=True, readonly=True)
            pre = {"version": pre_version, "sha256": sha256(data), "path": js4io.rel(self.root, path),
                   "frozen_at": self.now()}
            trace.event("memory-freeze", version=pre_version, sha256=pre["sha256"], path=pre["path"],
                        startup_check="consistent", checked_version=version)
        except (ConfigError, MemoryInconsistent, OSError, ValueError) as err:
            fatal = {"stage": "startup", "message": f"{type(err).__name__}: {err}"}
            trace.event("startup-stop", error=fatal["message"], next="exit error before any network request")
        board_results = []
        unfinished = []
        if fatal is None:
            ctx = Context()
            ctx.root, ctx.run_id, ctx.trace, ctx.budget = self.root, self.run_id, trace, self.budget
            ctx.transport, ctx.store, ctx.now, ctx.hooks = self.transport, self.store, self.now, self.hooks
            ctx.pre_version, ctx.pre_doc = pre_version, pre_doc
            ctx.mode_label = self.mode
            groups = {"greenhouse": [b for b in cfg.boards if b.provider == "greenhouse"],
                      "ashby": [b for b in cfg.boards if b.provider == "ashby"]}
            workers = [Watcher(name, boards, ctx) for name, boards in groups.items() if boards]
            threads = [threading.Thread(target=w.run, name=f"watcher-{w.name}", daemon=True) for w in workers]
            for t in threads:
                t.start()
            deadline = self.clock() + self.wait_seconds
            for w in workers:
                w.done.wait(timeout=max(0.0, deadline - self.clock()))
            unfinished = [w.name for w in workers if not w.done.is_set()]
            if unfinished:
                self.stop_event.set()
                trace.event("watchers-unfinished", workers=unfinished,
                            next="finalize without them; their boards are incomplete")
            errors = [f"{w.name}: {w.error}" for w in workers if w.error]
            if errors:
                fatal = {"stage": "worker", "message": "; ".join(errors)}
            for w in workers:
                for board in w.boards:
                    r = w.board_results.get(board.key)
                    if r is None:
                        r = {"board": board.key, "provider": board.provider, "token": board.token,
                             "worker": w.name, "listing_outcome": "not-finished", "gate": None,
                             "lookups": None, "fetch": None, "_gate_obj": None}
                    board_results.append(r)
        return self._finalize(trace, run_rel, fatal, workers, board_results, pre, pre_doc, unfinished)

    def _finalize(self, trace, run_rel, fatal, workers, board_results, pre, pre_doc, unfinished) -> dict:
        any_incomplete = (bool(unfinished)
                          or any(r["listing_outcome"] != "accepted" for r in board_results)
                          or any(w.write["status"] == "unresolved" for w in workers))
        if fatal:
            exit_name = ERROR
        elif self.budget.limit_hit:
            exit_name = BUDGET_EXHAUSTED
        elif any_incomplete:
            exit_name = INCOMPLETE
        else:
            exit_name = FINISHED
        try:
            final_version = self.store._current_version()
        except Exception:
            final_version = None
        final = trace.event("finalize", exit=exit_name, exit_code=EXIT_CODES[exit_name],
                            attempts_used=self.budget.attempts_used, budget_limit_hit=self.budget.limit_hit,
                            final_memory_version=final_version)
        summary, diff = report.build(
            run_id=self.run_id, mode=self.mode, started_at=self.started_at, exit_name=exit_name,
            exit_code=EXIT_CODES[exit_name], budget=self.budget, elapsed_s=final["elapsed_s"], pre=pre,
            board_results=[r for r in board_results], pre_doc=pre_doc or {"postings": {}}, workers=workers,
            final_version=final_version, fatal=fatal, threads_unfinished=unfinished)
        summary["trace"] = f"{run_rel}/trace.jsonl"
        summary["diff"] = f"{run_rel}/diff.json"
        js4io.write(self.root, f"{run_rel}/diff.json",
                    (json.dumps(diff, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
        js4io.write(self.root, f"{run_rel}/summary.json",
                    (json.dumps(summary, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
        trace.event("summary-written", path=f"{run_rel}/summary.json", diff=f"{run_rel}/diff.json")
        summary["_path"] = f"{run_rel}/summary.json"
        return summary


# ---------- program entry (only under a supervisor) ----------

def main(argv=None) -> int:
    from .offline import OfflineTransport
    from .supervisor import SupervisorMissing, lock_guard, require_supervisor
    from .transport import UrllibTransport

    p = argparse.ArgumentParser(prog="python -m agent.controller",
                                description="JS4 controller. Launched only by `python -m agent.supervisor live`.")
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--run-id", required=True)
    p.add_argument("--network-seconds", type=float, default=L.NETWORK_STOP_SECONDS)
    p.add_argument("--offline-fixtures", type=Path, default=None,
                   help="SYNTHETIC offline mode: answer requests from this fixture manifest; no sockets")
    args = p.parse_args(argv)
    try:
        root = js4io.resolve_root(args.out)
        require_supervisor(root)
    except (SupervisorMissing, js4io.OutsideRoot) as err:
        print(f"error: {err}", file=sys.stderr)
        return EXIT_CODES[ERROR]
    if args.network_seconds > L.NETWORK_STOP_SECONDS or args.network_seconds <= 0:
        print("error: --network-seconds must be in (0, 115]", file=sys.stderr)
        return EXIT_CODES[ERROR]
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    if args.offline_fixtures is not None:
        transport, mode = OfflineTransport(args.offline_fixtures), "offline-fixture (SYNTHETIC)"
    else:
        transport, mode = UrllibTransport(), MODE_LIVE
    ctl = Controller(root, args.config, transport=transport, run_id=args.run_id, mode=mode,
                     network_seconds=args.network_seconds, guard=lock_guard(root), stop_event=stop)
    summary = ctl.run()
    print(f"{summary['exit']} (exit {summary['exit_code']}): run {ctl.run_id}; "
          f"attempts {summary.get('attempts_used')}; summary: {summary.get('_path', 'not written')}")
    sys.stdout.flush()
    return summary["exit_code"]


if __name__ == "__main__":
    sys.exit(main())

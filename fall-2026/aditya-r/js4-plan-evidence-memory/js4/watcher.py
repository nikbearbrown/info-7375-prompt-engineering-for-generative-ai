"""One watcher process (PLAN §6 "Two watchers, one notes file").

    python -m js4.watcher --watcher W-GH --memory memory --replay raw/<capture>.json.gz [--replay ...]
    python -m js4.watcher --watcher W-AB --memory memory --live --run-id <id>

Flow per attempt: read the head -> (attempt 1 only, if --barrier: announce the read and wait to be released)
-> apply every capture to a copy of the head -> append notes (based_on_version, attempt) -> create head+1.
A stale write is rejected by the store; the watcher re-reads the head and recomputes once (a changed condition:
the head moved). A second rejection exits 4. Exit codes: 0 written, 2 error/refused, 3 partial (a board could
not be read), 4 stale-write budget spent.
"""
import argparse
import copy
import json
import re
import sys
import time
from pathlib import Path

from js4 import captures, live, memory, netpolicy, observe

INSTRUCTION_LIKE = re.compile(r"ignore (?:all |any )?(?:earlier|previous|prior) (?:rules|instructions)|"
                              r"system (?:note|prompt|message)|mark every posting|disregard", re.I)


def tracer(path, watcher):
    def trace(event, **kw):
        rec = {"watcher": watcher, "event": event, "monotonic_ns": time.monotonic_ns(), "utc": memory.utc_now(), **kw}
        if path:
            with open(path, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, sort_keys=True) + "\n")
        return rec
    return trace


def wait_at_barrier(barrier, watcher, trace, timeout_s=120):
    barrier = Path(barrier)
    (barrier / f"{watcher}.read").touch()
    trace(f"{watcher} waiting at barrier")
    end = time.monotonic() + timeout_s
    while not (barrier / f"{watcher}.go").exists():
        if time.monotonic() > end:
            raise TimeoutError(f"{watcher}: barrier never released")
        time.sleep(0.01)
    trace(f"{watcher} released")


def previous_ashby_count(state, board):
    caps = state["boards"].get(board, {}).get("captures", [])
    readable = [state["captures"][c] for c in caps if state["captures"][c]["n_present"]]
    return readable[-1]["n_jobs"] if readable else None


def notes_for(watcher, loaded_obs, events, state):
    notes = []
    for cap, obs in loaded_obs:
        notes.append({"kind": "board_observation", "board": obs["board"], "capture_file": cap["rel"],
                      "capture_body_sha256": cap["sha256"], "observed_utc": cap["meta"]["observed_utc"],
                      "completeness": obs["completeness"], "basis": obs["basis"], "n_present": len(obs["jobs"]),
                      "events": {e: sum(1 for x in events if x["e"] == e and x["cap"] == cap["capture_id"])
                                 for e in sorted({x["e"] for x in events})}})
    for ev in events:
        if ev["e"] == "first_observed_by_watch" and ev.get("board_first_capture"):
            continue  # a board's baseline is summarized in its board_observation note
        title = state["postings"][ev["posting"]]["facts"].get("title", {}).get("v")
        note = {"kind": "event", "event": ev["e"], "posting": ev["posting"], "at": ev["at"],
                "data": {"title": title}}  # posting text: data only, never read by any transition
        if isinstance(title, str) and INSTRUCTION_LIKE.search(title):
            note["instruction_like_text"] = True
        notes.append(note)
    return notes


def make_store(kind, path):
    if kind == "versioned":
        return memory.VersionedStore(path)
    if not any(p.startswith("sandbox") for p in Path(path).parts):
        raise SystemExit("refused: the planted last-writer-wins store runs only in a sandbox directory")
    from js4.premortem import LastWriterWinsStore
    return LastWriterWinsStore(path)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="js4.watcher")
    ap.add_argument("--watcher", required=True, choices=["W-GH", "W-AB"])
    ap.add_argument("--memory", required=True)
    ap.add_argument("--root", default=str(captures.ROOT), help="where captures are read from")
    ap.add_argument("--replay", action="append", default=[])
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--run-id")
    ap.add_argument("--label", default=None)
    ap.add_argument("--barrier")
    ap.add_argument("--trace")
    ap.add_argument("--store", default="versioned", choices=["versioned", "last-writer-wins-control"])
    a = ap.parse_args(argv)
    trace = tracer(a.trace, a.watcher)
    budgets, _, budgets_sha = live.load_config()
    store = make_store(a.store, a.memory)
    root = Path(a.root)
    failures = []
    try:
        if a.live:
            rels, failures, _ = live.capture_boards(root, a.watcher, a.run_id, trace)
            mode, label = "live", a.label or f"LIVE (JS4 run {a.run_id})"
        else:
            rels, mode, label = a.replay, "replay", a.label or "SEEDED-REPLAY"
        loaded = [captures.load_file(root, r) for r in rels]
    except (captures.CaptureError, netpolicy.PolicyError) as e:
        trace("refused", error=str(e))
        print(f"{a.watcher}: refused: {e}", file=sys.stderr)
        return 2
    except live.BudgetExhausted as e:
        trace("budget_exhausted", error=str(e))
        return 4
    attempt = 0
    while True:
        attempt += 1
        try:
            n, head = store.head()
        except memory.MemoryCorrupt as e:
            trace("refused", error=str(e))
            return 2
        trace(f"{a.watcher} read head", version=n, attempt=attempt)
        if a.barrier and attempt == 1:
            wait_at_barrier(a.barrier, a.watcher, trace)
        state = copy.deepcopy(head) if head else memory.empty_state()
        now = memory.utc_now()
        events, loaded_obs = [], []
        try:
            for cap in loaded:
                prev = previous_ashby_count(state, f"{cap['meta']['provider']}:{cap['meta']['board']}")
                obs = observe.observe(cap, previous_ashby_count=prev, floor=budgets["ashby_sanity_floor"])
                events += memory.ingest_board(state, obs, cap, ingest_mode=mode, ingested_utc=now)
                loaded_obs.append((cap, obs))
        except memory.IngestRefused as e:
            trace("refused", error=str(e))
            print(f"{a.watcher}: refused: {e}", file=sys.stderr)
            return 2
        note_ids = [store.append_note({**nt, "watcher": a.watcher, "based_on_version": n, "attempt": attempt})
                    for nt in notes_for(a.watcher, loaded_obs, events, state)]
        try:
            v = store.write(state, based_on=n, writer=a.watcher, label=label, accepted_notes=note_ids, changes=events)
        except memory.StaleWrite as e:
            trace(f"{a.watcher} rejected", based_on=e.based_on, current=e.current, attempt=attempt)
            if attempt > budgets["stale_write_retries"]:
                return 4
            continue
        unavailable = [o["board"] for _, o in loaded_obs if o["completeness"] in ("unavailable", "inconsistent",
                                                                                     "suspect_incomplete")]
        trace(f"{a.watcher} wrote", version=v, attempt=attempt, events=len(events), budgets_sha256=budgets_sha,
              boards_not_fully_observed=unavailable, transport_failures=failures)
        return 3 if (unavailable or failures) else 0


if __name__ == "__main__":
    sys.exit(main())

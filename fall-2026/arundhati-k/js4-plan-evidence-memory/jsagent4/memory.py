"""S6 memory: the seen-postings state, versioned, with compare-and-set writes.

state.json = {"version": n, "written_by": ..., "written_at": ..., "postings": {id: record}}
Every fact in a record is labelled with where it came from:
  {"first_seen": {"date", "source"}, "last_listed": {"date", "source"},
   "listed": {"value", "as_of", "source"},          <- from a board listing (S2). NOT a liveness confirmation.
   "live_confirmed": {"value", "as_of", "source"},  <- ONLY from a C-LIVE request (S4); absent until one ran.
   "checks": {"as_of", "source", "verdicts": {check: verdict}},  <- the S4 results behind today's update
   "title", "location"}
Sources are strings like "listing 2026-11-25 (SEEDED data/raw/2026-11-25)" or "GET ... -> 404; live now = False".
PLAN s3 (S4 -> S6): an unknown or failed check is never stored as confirmed live.
PLAN s2: before the first run, ensure() creates state.json at version 0.

A write must say which version it read (`expected`). If the file on disk has moved on, the write is
REJECTED (StaleWrite), logged to rejections.jsonl, and nothing is changed. Every accepted version is
also kept as versions/v<n>.json so the history can be shown.
"""
import copy
import fcntl
import json
import os
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


class StaleWrite(Exception):
    pass


def empty():
    return {"version": 0, "written_by": None, "written_at": None, "postings": {}}


def ensure(state_dir):
    """PLAN s2: if no memory file exists, create one at version 0 (kept as versions/v0.json). Returns the state."""
    state_dir = Path(state_dir)
    with _lock(state_dir):
        p = state_dir / "state.json"
        if p.exists():
            return json.loads(p.read_text())
        s = empty()
        s["written_by"], s["written_at"] = "init (empty memory, PLAN s2)", _now()
        (state_dir / "versions").mkdir(exist_ok=True)
        (state_dir / "versions" / "v0.json").write_text(json.dumps(s, indent=1, sort_keys=True))
        p.write_text(json.dumps(s, indent=1, sort_keys=True))
        return s


def load(state_dir):
    p = Path(state_dir) / "state.json"
    return json.loads(p.read_text()) if p.exists() else empty()


@contextmanager
def _lock(state_dir):
    Path(state_dir).mkdir(parents=True, exist_ok=True)
    with open(Path(state_dir) / ".lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write(state_dir, new_state, expected, writer, cas=True):
    """Compare-and-set. cas=False exists ONLY to demonstrate the failure CAS prevents (lost update)."""
    state_dir = Path(state_dir)
    with _lock(state_dir):
        on_disk = load(state_dir)["version"]
        if cas and on_disk != expected:
            rec = {"at": _now(), "writer": writer, "read_version": expected, "disk_version": on_disk,
                   "outcome": "rejected: stale write"}
            with open(state_dir / "rejections.jsonl", "a") as f:
                f.write(json.dumps(rec) + "\n")
            raise StaleWrite(f"{writer} read v{expected} but disk is v{on_disk}; write rejected")
        s = copy.deepcopy(new_state)
        s["version"] = on_disk + 1
        s["written_by"], s["written_at"] = writer, _now()
        (state_dir / "versions").mkdir(exist_ok=True)
        (state_dir / "versions" / f"v{s['version']}.json").write_text(json.dumps(s, indent=1, sort_keys=True))
        tmp = state_dir / "state.json.tmp"
        tmp.write_text(json.dumps(s, indent=1, sort_keys=True))
        os.replace(tmp, state_dir / "state.json")
        return s


def apply_board_status(state, board_report, date):
    """Return a NEW state with each board's last successful and last failed run (PLAN s4 rule added 2026-11-30).
    This is what lets the next run know a board's memory has a hole in it."""
    s = copy.deepcopy(state)
    boards = s.setdefault("boards", {})
    for b, r in board_report.items():
        rec = boards.setdefault(b, {"last_success": None, "last_failure": None})
        rec["last_success" if r.get("status") == "ok" else "last_failure"] = date
    return s


def gap(state, board):
    """If the board's most recent run failed (no success since), return the gap; else None."""
    rec = state.get("boards", {}).get(board)
    if not rec or not rec.get("last_failure"):
        return None
    if rec.get("last_success") and rec["last_success"] >= rec["last_failure"]:
        return None
    return {"board": board, "failed_on": rec["last_failure"], "last_success": rec.get("last_success")}


def apply_listing(state, postings, date, source, checks_by_posting=None, checks_source=None, gaps=None):
    """Return a NEW state (not written) after seeing today's listing. Postings missing today are not deleted:
    their last_listed stays old, which is exactly how memory can still say 'listed' for something gone.
    Only the postings passed in are touched: a board that failed today passes none, so its postings keep their
    old facts (PLAN s2: a failed board is not zero postings and does not mark anything gone)."""
    s = copy.deepcopy(state)
    for p in postings:
        if p["id"] not in s["postings"]:
            fs = {"date": date, "source": source}
            g = (gaps or {}).get(p.get("board"))
            if g:  # PLAN s4 (2026-11-30): first seen only because the board failed before; not a real first sighting
                fs["after_gap"] = g
            s["postings"][p["id"]] = {"first_seen": fs}
        r = s["postings"][p["id"]]
        r["title"], r["location"] = p["title"], p["location"]
        r["last_listed"] = {"date": date, "source": source}
        r["listed"] = {"value": bool(p.get("listed", True)), "as_of": date, "source": source}
        if checks_by_posting is not None:  # PLAN s3 (S4 -> S6): the check results behind this update
            r["checks"] = {"as_of": date, "source": checks_source,
                           "verdicts": checks_by_posting.get(p["id"], {})}
    return s


def apply_live_checks(state, live_results, date):
    """Set 'live_confirmed' only from a C-LIVE result, labelled with the request that decided it.
    'unknown' (request failed / budget) is skipped: it is not stored as live or as gone."""
    s = copy.deepcopy(state)
    for r in live_results:
        if r["verdict"] == "unknown" or r["posting"] not in s["postings"]:
            continue
        now_live = "live now = True" in r["detail"]
        s["postings"][r["posting"]]["live_confirmed"] = {"value": now_live, "as_of": date, "source": r["detail"]}
    return s


def commit(state_dir, read_state, new_state, writer, cas=True):
    """S6 (PLAN s2 clarification + s4 stale-write rule): ONE compare-and-set write against the version read before S4.
    On a stale write: reject, re-read the latest version, REPORT the conflict, and write nothing (no automatic
    overwrite and no automatic retry; a fresh run must re-read). Returns an outcome dict."""
    try:
        s = write(state_dir, new_state, read_state["version"], writer, cas=cas)
        return {"writer": writer, "outcome": "written", "read_version": read_state["version"],
                "version": s["version"]}
    except StaleWrite as e:
        latest = load(state_dir)
        return {"writer": writer, "outcome": "rejected: stale write (nothing written)", "detail": str(e),
                "read_version": read_state["version"], "latest_version": latest["version"],
                "latest_written_by": latest.get("written_by"), "latest_written_at": latest.get("written_at")}


def fresh_not_true(state, live_results):
    """Postings memory says are listed whose new liveness check says gone ("fresh is not true")."""
    out = []
    for r in live_results:
        rec = state["postings"].get(r["posting"])
        if rec and rec.get("listed", {}).get("value") and "live now = False" in r["detail"]:
            out.append({"posting": r["posting"], "memory_says": rec["listed"], "check_says": r["detail"]})
    return out

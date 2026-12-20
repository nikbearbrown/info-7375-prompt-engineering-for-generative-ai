"""One JS4 run over the Scale AI board (PLAN.md steps 0-9).

    python3 -m js4.run --mode seeded --raw out/raw/<ts>_scaleai_a1.json \
        [--fetched-at <ts>] [--no-claude]
    python3 -m js4.run --mode live [--no-claude]

Steps: 0 preflight, 1 read memory, 2 get postings, 3 compare, 4 Worker A,
5 Worker B, 6 summary, 7 evidence checks, 8 write memory, 9 report.
Every file read/write and network request goes through agent.policy, except
CORPUS.sha256, which is read directly and read-only, the way js3/corpus.py
reads it (PLAN.md section 7, 2026-12-06).

Exit codes: 0 finished, 1 partial, 2 budget_exhausted, 3 refused/error.
"""

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from agent import fetch as agent_fetch
from agent import policy
from js3 import corpus as js3_corpus
from js4 import checks, injection, notes, summary, workers
from js4.budget import Budget, BudgetExhausted, load_limits
from js4.claude import run_claude_cli
from js4.compare import (GONE, LISTED, ChronologyError, MemoryShapeError,
                         compare, parse_time)
from js4.postings import RawInvalid, by_id, parse_raw
from js4.store import StaleWrite, Store, StoreError
from js4.trace import Trace

BOARD = "scaleai"
SEEN_PATH = Path("out") / "state" / "seen.json"
RUNS_DIR = Path("out") / "runs"
RAW_DIR = Path("out") / "raw"
CONFIG_DIR = Path("config")
NO_CLAUDE = "not judged (--no-claude)"
GIT_STATUS = ("status", "--porcelain", "config/")
GIT_HEAD = ("rev-parse", "HEAD")
EXIT = {"finished": 0, "partial": 1, "budget_exhausted": 2, "refused": 3,
        "error": 3}


class RunStop(Exception):
    """Stop the run. status is refused | error | budget_exhausted."""

    def __init__(self, status, reason, **detail):
        self.status, self.reason, self.detail = status, reason, detail
        super().__init__(f"{status}: {reason}")


# --- injectable process runners ---------------------------------------------

def default_git(args, root):
    """Fixed argument lists only, never a shell. Returns (code, stdout)."""
    if tuple(args) not in (GIT_STATUS, GIT_HEAD):
        raise ValueError(f"git {args!r} is not an allowed command")
    try:
        r = subprocess.run(["git", *args], cwd=root, capture_output=True,
                           text=True, timeout=30, check=False)
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        return 1, str(exc)
    return r.returncode, r.stdout


def default_fetcher(timeout):
    def fetch(url):
        return checks.default_fetcher(url, timeout)
    return fetch


def utc_compact(dt):
    return dt.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


# --- step 0 -----------------------------------------------------------------

def preflight(root, git, trace):
    code, out = git(GIT_STATUS, root)
    if code != 0:
        raise RunStop("refused", "cannot verify config/ with git status",
                      output=out.strip())
    if out.strip():
        raise RunStop("refused", "config/ has uncommitted changes",
                      files=out.strip().splitlines())
    code, head = git(GIT_HEAD, root)
    if code != 0:
        raise RunStop("refused", "git rev-parse HEAD failed",
                      output=head.strip())
    config_dir = policy.check_read(CONFIG_DIR, root)
    hashes = {}
    for path in sorted(config_dir.glob("*.json")):
        rel = CONFIG_DIR / path.name
        raw = policy.read_bytes(rel, root)
        try:
            json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RunStop("error", f"{rel} does not parse: {exc}") from None
        hashes[str(rel)] = sha256_bytes(raw)
    trace.log("preflight", git_head=head.strip(), config_sha256=hashes,
              config_clean=True)
    return head.strip(), hashes


# --- step 2 -----------------------------------------------------------------

def seeded_fetched_at(raw_path):
    stem = Path(raw_path).name.split("_", 1)[0]
    parse_time(stem)                         # raises ValueError if not a time
    return stem


def get_seeded(root, raw_arg, trace):
    resolved = policy.check_read(raw_arg, root)
    rel = resolved.relative_to(Path(root).resolve()).as_posix()
    if js3_corpus.board_from_filename(rel) != BOARD:
        raise RunStop("refused", f"{rel} is not a {BOARD} raw file")
    # CORPUS.sha256 read directly (read-only), as js3/corpus.py does:
    # it is outside the policy's read areas. PLAN.md section 7.
    manifest = dict(js3_corpus.read_manifest(root))
    if rel not in manifest:
        raise RunStop("refused", f"{rel} is not listed in CORPUS.sha256")
    raw = policy.read_bytes(rel, root)
    actual = sha256_bytes(raw)
    if actual != manifest[rel]:
        raise RunStop("refused", f"{rel} SHA-256 does not match "
                      f"CORPUS.sha256", expected=manifest[rel], actual=actual)
    trace.log("raw", mode="seeded", path=rel, sha256=actual,
              corpus_match=True, network=False)
    return rel, raw, actual


def get_live(root, run_id, fetcher, budget, trace, wallclock):
    url = agent_fetch.board_url(BOARD)
    try:
        budget.take_request()
        policy.check_request("GET", url)
        raw = fetcher(url)
    except BudgetExhausted as exc:
        raise RunStop("budget_exhausted", f"before fetch: {exc}") from None
    except policy.PolicyRefusal as exc:
        raise RunStop("error", f"policy refused fetch: {exc}") from None
    except Exception as exc:      # network error, non-200, refused redirect
        trace.log("fetch_failed", url=url, error=f"{type(exc).__name__}: "
                  f"{exc}", status=getattr(exc, "code", None))
        raise RunStop("error", f"fetch failed: {type(exc).__name__}: {exc}",
                      http_status=getattr(exc, "code", None)) from None
    fetched_at = utc_compact(wallclock())
    rel = (RAW_DIR / f"{run_id}_{BOARD}.json").as_posix()
    policy.write_new(rel, raw, root)
    sha = sha256_bytes(raw)
    trace.log("raw", mode="live", url=url, path=rel, sha256=sha,
              http_status=200, fetched_at=fetched_at)
    return rel, raw, sha, fetched_at


# --- step 8 -----------------------------------------------------------------

def previously_failed(memory):
    return {(f["posting_id"], f["content_sha256"])
            for f in (memory or {}).get("failed_checks", [])
            if f.get("prompt_version") == workers.PROMPT_VERSION
            and f.get("posting_id") is not None}


def next_memory(memory, parts, postings, source, fetched_at, run_info,
                b_entries, evidence, labels, summary_prompt_version):
    """Pure: the memory to write at v+1.

    Step-3 facts are always written, each with its source. Claude-derived
    facts are written only when their check passed. Failed checks are
    recorded with the content hash and prompt version.
    """
    memory = json.loads(json.dumps(memory or {}))          # deep copy
    entries = memory.setdefault("postings", {})
    run_id = source["run_id"]
    for pid in parts["new"] + parts["still_listed"] + parts["reappeared"]:
        p = postings[pid]
        entry = entries.setdefault(str(pid), {
            "first_seen_run": run_id, "first_seen_at": fetched_at,
            "first_source": source})
        if pid in parts["reappeared"]:
            entry["reappeared_run"] = run_id
            entry.pop("gone_since_run", None)
        entry.update(status=LISTED, last_seen_run=run_id,
                     last_seen_at=fetched_at, title=p["title"],
                     location=p["location"],
                     content_sha256=p["content_sha256"], source=source)
        if pid in labels:
            entry["label"] = {"run_id": run_id, "text": labels[pid]}
        else:
            entry.pop("label", None)
    for pid in parts["gone"]:
        entry = entries[str(pid)]
        if entry["status"] == LISTED:
            entry.update(status=GONE, gone_since_run=run_id, source=source)

    failed = memory.setdefault("failed_checks", [])
    b_results = {e["posting_id"]: e["result"]
                 for e in evidence.get("worker_b_entries", [])}
    for e in b_entries:
        if e.get("status") != workers.JUDGED:
            continue
        pid = e["posting_id"]
        if b_results.get(pid) == checks.PASS and str(pid) in entries:
            entries[str(pid)]["worker_b"] = {
                "run_id": run_id, "verdict": e["verdict"],
                "quoted_evidence": e["quoted_evidence"],
                "prompt_version": e["prompt_version"], "check": "C7 pass"}
        else:
            failed.append({"run_id": run_id, "posting_id": pid,
                           "content_sha256": e["content_sha256"],
                           "prompt_version": e["prompt_version"],
                           "check": "C7", "source": "worker_b"})
    for c in evidence.get("claims", []):
        pid = c["posting_id"]
        if c["result"] == checks.PASS and pid is not None \
                and str(pid) in entries:
            entries[str(pid)].setdefault("claude_facts", []).append({
                "run_id": run_id, "type": c["type"], "value": c["value"],
                "check": c["check"], "prompt_version": summary_prompt_version})
        elif c["result"] == checks.FAIL:
            p = postings.get(pid) if pid is not None else None
            failed.append({"run_id": run_id, "posting_id": pid,
                           "content_sha256": p["content_sha256"] if p
                           else None,
                           "prompt_version": summary_prompt_version,
                           "check": c["check"], "claim_type": c["type"],
                           "source": "summary"})
    memory.update(board=BOARD, last_fetched_at=fetched_at,
                  last_run_id=run_id, last_mode=source["mode"])
    memory.setdefault("runs", []).append(run_info)
    return memory


# --- step 9 -----------------------------------------------------------------

def _ids(ids, titles, limit=None):
    shown = ids if limit is None else ids[:limit]
    lines = [f"- {pid}: {titles[pid]}" if titles.get(pid)
             else f"- {pid}" for pid in shown]
    if limit is not None and len(ids) > limit:
        lines.append(f"- ... and {len(ids) - limit} more (see trace)")
    return lines or ["- (none)"]


def render_report(s):
    mode = s.get("mode", "?")
    banner = ("SEEDED RUN: replay of a saved response, no network. Not a "
              "live check of the board." if mode == "seeded"
              else "LIVE RUN")
    out = [f"# JS4 run {s['run_id']}", "", f"**{banner}**", "",
           f"Status: **{s['status']}**", ""]
    attention = list(s.get("attention", []))
    if s.get("stop"):
        attention.insert(0, f"Stopped: {s['stop']}")
    if attention:
        out += ["## Needs your attention", "", *[f"- {a}" for a in attention],
                ""]
    out += ["This is the agent's own report. Claims from Claude are listed "
            "with their evidence check result; only passed claims were "
            "written to memory.", ""]
    if "git_head" in s:
        out += ["## Preflight", "", f"- git HEAD: {s['git_head']}",
                *[f"- {k}: {v}" for k, v in s["config_sha256"].items()], ""]
    if "raw_path" in s:
        out += ["## Input", "", f"- raw: {s['raw_path']}",
                f"- raw SHA-256: {s['raw_sha256']}",
                f"- fetched_at: {s['fetched_at']}", ""]
    if "memory_version" in s:
        out += [f"Memory read at version {s['memory_version']} "
                f"(SHA-256 {s['memory_sha256']}).", ""]
    titles = {pid: p["title"] for pid, p in s.get("postings", {}).items()}
    titles.update(s.get("gone_titles", {}))
    if "counts" in s:
        out += ["## Counts (from the trace)", "",
                *[f"- {k}: {v}" for k, v in s["counts"].items()], ""]
    if "parts" in s:
        for name in ("new", "reappeared", "gone"):
            out += [f"## {name.capitalize()} ({len(s['parts'][name])})", "",
                    *_ids(s["parts"][name], titles, limit=50), ""]
    if s.get("flags"):
        out += ["## Injection tripwire (flag only; nothing was acted on)", "",
                *[f"- {pid}: matched {', '.join(p)}"
                  for pid, p in sorted(s["flags"].items())], ""]
    if "a_entries" in s:
        kept = [e for e in s["a_entries"] if e["decision"] == "kept"]
        out += [f"## Worker A (filter v1.1): {len(kept)} kept of "
                f"{len(s['a_entries'])}", "",
                *[f"- {e['posting_id']}: score {e['score']} "
                  f"({e['reasons']})" for e in kept[:50]], ""]
    if "b" in s:
        b = s["b"]
        out += [f"## Worker B (Claude judgment, a judgment not a record): "
                f"{b['status']}", ""]
        c7 = {e["posting_id"]: e["result"]
              for e in s.get("evidence", {}).get("worker_b_entries", [])}
        for e in b["entries"]:
            out.append(f"- {e['posting_id']}: {e['status']} "
                       f"{e.get('verdict') or ''} (C7 quotes: "
                       f"{c7.get(e['posting_id'], 'n/a')})")
        labels = sorted(b["labels"].items())
        out += [f"- {pid}: {label}" for pid, label in labels[:50]]
        if len(labels) > 50:
            out.append(f"- ... and {len(labels) - 50} more labeled postings")
        out.append("")
    if "summary" in s:
        out += [f"## Summary claims ({s['summary']['status']})", ""]
        for c in s.get("evidence", {}).get("claims", []):
            mark = {"pass": "PASS", "fail": "FAILED",
                    "not-checked": "NOT CHECKED"}[c["result"]]
            out.append(f"- [{mark}] {c['check']} {c['type']} "
                       f"posting {c['posting_id']}: {c['text']} "
                       f"({c['detail']})")
        out.append("")
    if s.get("paths"):
        out += ["## Files", "", *[f"- {k}: {v}" for k, v in
                                  s["paths"].items()], ""]
    return "\n".join(out)


# --- the run ----------------------------------------------------------------

def execute(mode, raw_arg=None, fetched_at_arg=None, no_claude=False,
            root=policy.ROOT, runner=None, fetcher=None, git=None,
            clock=None, now=None, wallclock=None):
    """Run once. Returns the state dict (status, paths, ...).

    wallclock() gives the UTC time used for the run id and the live
    fetched_at; `now` fixes the run id only. Both are for tests.
    """
    wallclock = wallclock or (lambda: datetime.now(timezone.utc))
    started = now or wallclock()
    run_id = f"{utc_compact(started)}-{mode}"
    run_dir = RUNS_DIR / run_id
    s = {"run_id": run_id, "mode": mode, "status": "finished",
         "attention": [], "paths": {}}
    trace = Trace(run_dir / "trace.jsonl", root)
    s["paths"]["trace"] = (run_dir / "trace.jsonl").as_posix()
    trace.log("start", run_id=run_id, mode=mode, no_claude=no_claude,
              argv_raw=raw_arg, fetched_at_arg=fetched_at_arg)
    try:
        _steps(s, trace, mode, raw_arg, fetched_at_arg, no_claude, root,
               runner or run_claude_cli, fetcher, git or default_git, clock,
               wallclock)
    except RunStop as stop:
        s["status"], s["stop"] = stop.status, stop.reason
        if stop.detail:
            s["attention"].append(f"detail: {json.dumps(stop.detail)}")
        trace.log("stop", status=stop.status, reason=stop.reason,
                  **stop.detail)
    report = run_dir / "report.md"
    policy.write_new(report, render_report(s).encode("utf-8"), root)
    s["paths"]["report"] = report.as_posix()
    trace.log("end", status=s["status"], paths=s["paths"])
    trace.close()
    return s


def _steps(s, trace, mode, raw_arg, fetched_at_arg, no_claude, root, runner,
           fetcher, git, clock, wallclock):
    run_id, run_dir = s["run_id"], RUNS_DIR / s["run_id"]
    if mode not in ("live", "seeded"):
        raise RunStop("error", f"unknown mode {mode!r}")
    if mode == "seeded" and not raw_arg:
        raise RunStop("error", "--mode seeded needs --raw")
    if mode == "live" and (raw_arg or fetched_at_arg):
        raise RunStop("error", "--raw/--fetched-at are for seeded mode only")

    # 0 preflight
    s["git_head"], s["config_sha256"] = preflight(root, git, trace)
    limits = load_limits(root)
    budget = Budget(limits, clock) if clock else Budget(limits)
    patterns = injection.load_patterns(root)
    filt = workers.load_filter(root)
    target = workers.load_target(root)

    # 1 read memory
    seen = Store(SEEN_PATH, root)
    try:
        memory, version, mem_sha = seen.read()
    except StoreError as exc:
        raise RunStop("error", f"memory unreadable: {exc}") from None
    s["memory_version"], s["memory_sha256"] = version, mem_sha
    trace.log("memory_read", path=str(SEEN_PATH), version=version,
              sha256=mem_sha)

    # 2 get postings
    if mode == "seeded":
        try:
            fetched_at = fetched_at_arg or seeded_fetched_at(raw_arg)
            parse_time(fetched_at)
        except ValueError as exc:
            raise RunStop("error", f"bad --fetched-at: {exc}") from None
        rel, raw, raw_sha = get_seeded(root, raw_arg, trace)
    else:
        rel, raw, raw_sha, fetched_at = get_live(
            root, run_id, fetcher or default_fetcher(
                limits["max_request_seconds"]), budget, trace, wallclock)
    s.update(raw_path=rel, raw_sha256=raw_sha, fetched_at=fetched_at)
    s["paths"]["raw"] = rel
    try:
        plist = parse_raw(raw, BOARD)
    except RawInvalid as exc:
        raise RunStop("error", f"malformed_response: {exc}") from None
    postings = by_id(plist)
    s["postings"] = postings
    listed_before = [k for k, v in ((memory or {}).get("postings") or {})
                     .items() if v.get("status") == LISTED]
    if not postings and listed_before:
        raise RunStop("error", "empty_after_nonempty: memory has "
                      f"{len(listed_before)} listed postings and this "
                      "response has 0; new jobs unknown")

    # 3 compare
    try:
        parts = compare(list(postings), memory, fetched_at)
    except ChronologyError as exc:
        raise RunStop("refused", str(exc),
                      this_fetched_at=fetched_at,
                      memory_last_fetched_at=memory.get("last_fetched_at")
                      ) from None
    except MemoryShapeError as exc:
        raise RunStop("error", f"memory unreadable: {exc}") from None
    s["parts"] = parts
    flags = injection.flag_postings(plist, patterns)
    s["flags"] = flags
    trace.log("compare", **{k: v for k, v in parts.items()})
    trace.log("injection_flags", flags={str(k): v for k, v in flags.items()},
              acted_on=False)
    candidates = parts["new"] + parts["reappeared"]
    mem_postings = (memory or {}).get("postings", {})
    newly_gone = [i for i in parts["gone"]
                  if mem_postings[str(i)]["status"] == LISTED]
    s["gone_titles"] = {i: mem_postings[str(i)].get("title")
                        for i in parts["gone"]}

    # 4 Worker A
    notes_store = Store(notes.NOTES_PATH, root)
    a_entries = workers.worker_a(postings, candidates, run_id, filt)
    s["a_entries"] = a_entries
    _write_notes(s, notes_store, run_id, "A", a_entries, budget, trace)

    # 5 Worker B
    if no_claude:
        b = {"entries": [], "status": "skipped (--no-claude)",
             "selected": [], "labels": {pid: NO_CLAUDE for pid in candidates}}
    else:
        b = workers.worker_b(postings, candidates, run_id, target, runner,
                             budget, trace, previously_failed(memory))
    s["b"] = b
    if b["entries"]:
        _write_notes(s, notes_store, run_id, "B", b["entries"], budget, trace)
    if b["status"] == "partial":
        s["status"] = "partial"
        s["attention"].append("Worker B stopped partway; verdicts so far "
                              "kept, the rest labeled")
    if b["status"] == "refused":
        s["status"] = "partial"
        s["attention"].append("claude -p failed at the start: steps 5 and 6 "
                              "refused")

    counts = {
        "raw_postings": len(postings),
        "memory_postings_before": len(mem_postings),
        "new": len(parts["new"]),
        "still_listed": len(parts["still_listed"]),
        "reappeared": len(parts["reappeared"]),
        "gone": len(parts["gone"]),
        "newly_gone": len(newly_gone),
        "worker_a_scored": len(a_entries),
        "worker_a_kept": sum(e["decision"] == "kept" for e in a_entries),
        "worker_b_judged": sum(e["status"] == workers.JUDGED
                               for e in b["entries"]),
        "worker_b_rejected": sum(e["status"] == workers.REJECTED
                                 for e in b["entries"]),
        "not_judged_budget": sum(v == workers.NOT_JUDGED_BUDGET
                                 for v in b["labels"].values()),
        "injection_flagged": len(flags),
    }
    s["counts"] = counts
    trace.log("counts", **counts)

    # 6 summary
    if no_claude or b["status"] == "refused":
        summ = {"status": "skipped", "claims": [],
                "prompt_version": summary.PROMPT_VERSION}
    else:
        notes_data = notes_store.read()[0]
        summ = summary.summarize(notes_data, run_id, counts, postings, runner,
                                 budget, trace)
        if summ["status"] != summary.OK:
            s["status"] = "partial"
            s["attention"].append(f"summary {summ['status']}: "
                                  f"{summ.get('error', '')}")
    s["summary"] = summ
    summary_path = run_dir / "summary.json"
    policy.write_new(summary_path, (json.dumps(summ, indent=2,
                     ensure_ascii=False) + "\n").encode("utf-8"), root)
    s["paths"]["summary"] = summary_path.as_posix()

    # 7 evidence checks
    evidence = checks.run_checks(
        summ["claims"], run_id=run_id, mode=mode, postings=postings,
        memory_postings=mem_postings, counts=counts,
        b_entries=b["entries"], budget=budget, trace=trace,
        fetcher=fetcher or default_fetcher(limits["max_request_seconds"]))
    s["evidence"] = evidence
    s["paths"]["evidence"] = checks.write_evidence(
        evidence, run_dir, root).relative_to(Path(root).resolve()).as_posix()
    failed = [c for c in evidence["claims"] if c["result"] == checks.FAIL]
    if failed:
        s["attention"].append(f"{len(failed)} claim(s) FAILED their check; "
                              f"not written to memory as facts")

    # 8 write memory
    source = {"raw_sha256": raw_sha, "run_id": run_id, "mode": mode}
    run_info = {"run_id": run_id, "mode": mode, "fetched_at": fetched_at,
                "raw_path": rel, "raw_sha256": raw_sha,
                "status": s["status"]}
    new_memory = next_memory(memory, parts, postings, source, fetched_at,
                             run_info, b["entries"], evidence, b["labels"],
                             summ["prompt_version"])
    try:
        new_version, new_sha = seen.write(new_memory, version, mem_sha)
    except StaleWrite as exc:
        trace.log("memory_stale", **exc.as_dict())
        raise RunStop("error", f"memory changed during the run: {exc}; "
                      f"not retried") from None
    trace.log("memory_write", path=str(SEEN_PATH), from_version=version,
              version=new_version, sha256=new_sha,
              archived=(str(seen.archive_path(version)) if version else None))
    s["paths"]["state"] = f"{SEEN_PATH.as_posix()} (version {new_version})"
    if version:
        s["paths"]["state_archived"] = seen.archive_path(version).as_posix()


def _write_notes(s, store, run_id, worker, entries, budget, trace):
    if not entries:
        return
    try:
        budget.take_notes_write(worker)
        result = notes.write_batch(store, run_id, worker, entries, trace)
    except BudgetExhausted as exc:
        raise RunStop("budget_exhausted", str(exc)) from None
    except notes.NotesStopped as exc:
        raise RunStop("error", f"notes write stale twice: {exc}") from None
    except StoreError as exc:
        raise RunStop("error", f"notes store unreadable: {exc}") from None
    s["paths"][f"notes_{worker}"] = (f"{notes.NOTES_PATH.as_posix()} "
                                     f"(version {result['version']})")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python3 -m js4.run")
    parser.add_argument("--mode", choices=("live", "seeded"), required=True)
    parser.add_argument("--raw", help="seeded: saved raw file under out/raw/")
    parser.add_argument("--fetched-at",
                        help="seeded: fetch time (default: from file name)")
    parser.add_argument("--no-claude", action="store_true",
                        help="skip Worker B and the summary (no claude -p)")
    args = parser.parse_args(argv)
    s = execute(args.mode, args.raw, args.fetched_at, args.no_claude)
    print(f"run {s['run_id']}: {s['status']}"
          + (f" ({s['stop']})" if s.get("stop") else ""))
    for key in ("trace", "raw", "summary", "evidence", "report", "notes_A",
                "notes_B", "state", "state_archived"):
        if key in s["paths"]:
            print(f"{key}: {s['paths'][key]}")
    if "state" not in s["paths"]:
        print("state: not written")
    return EXIT[s["status"]]


if __name__ == "__main__":
    sys.exit(main())

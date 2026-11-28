"""Run script for JS4 steps S0-S7 (PLAN.md v2.3 sections 2-11): replay, planted and stale-write modes.

Live mode is refused in step C5. Replay reads the saved JS3 responses from commit
c2e624e by path, verifies each sha256 against the JS3 trace, and keeps the bytes
in memory only; sockets are blocked for the whole run. Reports go to
evidence/runs/<run-id>/ as report.json and report.md.

Usage (from the JS4 folder):
    python3 -m agent.run replay --run-id ID --collected YYYY-MM-DD --boards a,b,c [--initialize]
    python3 -m agent.run planted --run-id ID --fixture fixtures/planted_summary_42_vs_99.json
    python3 -m agent.run stale-write-demo --run-id ID
    python3 -m agent.run live ...   (refused: "live mode not enabled in C5")
"""

import argparse
import collections
import datetime
import hashlib
import json
import pathlib
import re
import socket
import subprocess
import sys

from agent import filter_adapter, gate, memory, notes, policy, replay
from agent.checks import location, quote, reconcile
from agent.formats import check_date, utc_now

JS4_ROOT = pathlib.Path(__file__).resolve().parent.parent
JS3_DIR = "fall-2026/swathi-e/js3-filter-tool-score"
JS3_RUNS = {"2026-11-17": "runs/2026-11-17T21-47-06-167440-0500",
            "2026-11-19": "runs/2026-11-19T17-31-47-142253-0500"}
BOARDS = {"databricks": "greenhouse", "stripe": "greenhouse", "plaid": "ashby"}
WORKERS = {"greenhouse": "greenhouse-watcher", "ashby": "ashby-watcher"}
REPLAY_BUDGET = {policy.GREENHOUSE_HOST: 0, policy.ASHBY_HOST: 0, "total": 0}
DESCRIPTION_FIELD = {"greenhouse": "content", "ashby": "descriptionHtml"}
K2_CLAIMS = ("role match", "asks 0-1 years", "no sponsorship restriction")  # EVIDENCE-MATRIX.md C4-C6
K3_CLAIM = "in the US"  # EVIDENCE-MATRIX.md C3
QUOTE_LIMIT = 120
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


class RunRefused(Exception):
    """An integrity failure before any board was processed (run status "refused")."""


class NetworkGuard:
    """Blocks every socket connection for the whole run and counts the attempts."""

    TARGETS = ((socket.socket, "connect"), (socket.socket, "connect_ex"), (socket.socket, "sendto"),
               (socket, "create_connection"), (socket, "getaddrinfo"))

    def __init__(self):
        self.attempts = 0
        self._saved = []

    def _blocked(self, *args, **kwargs):
        self.attempts += 1
        raise policy.PolicyError("network access is blocked in this mode")

    def __enter__(self):
        for owner, name in self.TARGETS:
            self._saved.append((owner, name, getattr(owner, name)))
            setattr(owner, name, self._blocked)
        return self

    def __exit__(self, *exc):
        while self._saved:
            owner, name, original = self._saved.pop()
            setattr(owner, name, original)
        return False


def short(text, limit=QUOTE_LIMIT):
    """A short, email-free excerpt for evidence files."""
    if text is None:
        return None
    text = _EMAIL.sub("[email removed]", " ".join(text.split()))
    return text if len(text) <= limit else text[:limit - 1] + "…"


def read_source(path):
    """Read `path` (relative to the JS3 folder) from the JS3 source commit."""
    completed = subprocess.run(["git", "-C", str(JS4_ROOT), "show", f"{replay.SOURCE_COMMIT}:{JS3_DIR}/{path}"],
                               capture_output=True, check=False)
    if completed.returncode != 0:
        raise RunRefused(f"missing JS3 object {replay.SOURCE_COMMIT}:{JS3_DIR}/{path}")
    return completed.stdout


def trace_records(collected):
    """{board: {"raw_file", "sha256", "postings_count"}} from the JS3 trace of that collection."""
    if collected not in JS3_RUNS:
        raise RunRefused(f"no saved JS3 collection for {collected}")
    trace = json.loads(read_source(f"{JS3_RUNS[collected]}/trace.json"))
    records = {}
    for entry in trace["trace"]:
        if entry.get("action") == "request" and entry.get("board") in BOARDS:
            records[entry["board"]] = {"raw_file": entry["raw_file"], "sha256": entry["sha256"],
                                       "postings_count": trace["boards"][entry["board"]]["postings_count"]}
    return records


class Writer:
    """Every write goes through Policy.check_write (state/, notes/, evidence/ only)."""

    def __init__(self, pol):
        self.policy = pol

    def path(self, relative):
        target = self.policy.check_write(JS4_ROOT / relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        return target

    def text(self, relative, content):
        self.path(relative).write_text(content, encoding="utf-8")


def k2_checks(board, provider, jobs_by_id, evaluations):
    """K2 on the claims that carry a quote (EVIDENCE-MATRIX.md C4-C6)."""
    rows = []
    for posting_id, evaluation in evaluations.items():
        for claim in evaluation["claims"]:
            if claim["claim"] not in K2_CLAIMS:
                continue
            field = "title" if claim["section"] == "title" else DESCRIPTION_FIELD[provider]
            row = {"board": board, "posting_id": posting_id, "check": "K2", "claim": claim["claim"],
                   "label": claim["label"], "source_field": field}
            try:
                outcome = quote.check_claim({"posting_id": posting_id, "source_field": field,
                                             "rule": claim["claim"], "quote": claim["quote"]}, jobs_by_id)
                row.update(outcome=outcome["outcome"], result=outcome["result"])
            except quote.ClaimError as exc:  # R4: recorded, never a crash
                row.update(outcome=None, result="failed", reason=str(exc))
            if row["outcome"] == quote.ABSENT:
                row["quote"] = short(claim["quote"])
            rows.append(row)
    return rows


def k3_checks(board, provider, jobs_by_id, evaluations):
    rows = []
    for posting_id, evaluation in evaluations.items():
        claim = next(c for c in evaluation["claims"] if c["claim"] == K3_CLAIM)
        claim_us = {"supported": True, "contradicted": False}.get(claim["label"])
        recomputed = location.recompute_us(jobs_by_id[posting_id], provider)
        result = location.compare(claim_us, recomputed)
        rows.append({"board": board, "posting_id": posting_id, "check": "K3", "claim": K3_CLAIM,
                     "claim_label": claim["label"], "claim_us": claim_us, "recomputed_us": recomputed["us"],
                     "result": result["result"], "filter_location": short(claim["quote"]),
                     "evidence": recomputed["evidence"]})
    return rows


def k3_summary(rows):
    counts = collections.Counter(r["result"] for r in rows)
    last_parts = collections.Counter()
    for r in rows:
        if r["evidence"]["field"] == "offices[].location":
            for v in r["evidence"]["values"]:
                if v["class"] == location.NOT_US:
                    last_parts[v["value"].split(",")[-1].strip()] += 1
    return {"agree": counts["passed"], "disagree": counts["failed"], "insufficient": counts["insufficient"],
            "total": len(rows), "not_us_last_parts": dict(last_parts.most_common()),
            "disagreements": [{k: r[k] for k in ("posting_id", "claim_label", "claim_us", "recomputed_us",
                                                  "filter_location", "evidence")}
                              for r in rows if r["result"] == "failed"]}


def _k2_kind(row):
    if row.get("reason"):
        return "claim error"
    return row["outcome"] or "insufficient"


def k2_summary(rows):
    outcomes = collections.Counter(_k2_kind(r) for r in rows)
    return {"claims": len(rows), "quotes_checked": sum(1 for r in rows if r["outcome"] is not None),
            "exact": outcomes["exact"], "normalized": outcomes["normalized"], "absent": outcomes["absent"],
            "insufficient": outcomes["insufficient"], "claim_errors": outcomes["claim error"],
            "absent_quotes": [{k: r.get(k) for k in ("posting_id", "claim", "source_field", "quote", "reason")}
                              for r in rows if r["outcome"] == quote.ABSENT or r.get("reason")]}


def per_posting_verification(k2_rows, k3_rows):
    """One K2 and one K3 result per posting for memory: K2 failed if any quote failed, passed if any passed,
    otherwise insufficient."""
    k2 = collections.defaultdict(list)
    for r in k2_rows:
        k2[(r["board"], r["posting_id"])].append(r["result"])
    results = []
    for (board, posting_id), values in k2.items():
        value = "failed" if "failed" in values else "passed" if "passed" in values else "insufficient"
        results.append({"board": board, "posting_id": posting_id, "check": "K2", "result": value})
    results += [{"board": r["board"], "posting_id": r["posting_id"], "check": "K3", "result": r["result"]}
                for r in k3_rows]
    return results


def previous_complete_count(store, board):
    """Postings listed for `board` in the latest committed complete response, or None."""
    if store is None or not store.state_path.exists():
        return None
    postings = store.read()["state"]["postings"].get(board)
    if not postings:
        return None
    return sum(1 for p in postings.values() if p["availability"] == memory.LISTED)


def replay_boards(boards, collected, store):
    """S1 + G1 for replayed boards. Returns {board: {...}} with raw bytes kept in memory only."""
    records = trace_records(collected)
    out = {}
    for board in boards:
        provider, record = BOARDS[board], records[board]
        path = f"{JS3_DIR}/{record['raw_file']}"
        try:
            raw = replay.load_blob(replay.SOURCE_COMMIT, path, record["sha256"])
            hash_match = True
        except replay.ReplayError as exc:
            raw, hash_match, error = None, False, str(exc)
        status = gate.board_status("replay", {"hash_match": hash_match}, raw, provider,
                                   previous_complete_count(store, board))
        out[board] = {"provider": provider, "raw": raw, "path": f"{replay.SOURCE_COMMIT}:{path}",
                      "expected_sha256": record["sha256"], "sha256_match": hash_match,
                      "js3_trace_count": record["postings_count"], "gate": status,
                      "error": None if hash_match else error}
    return out


def board_report(board, info, label):
    g = info["gate"]
    return {"board": board, "provider": info["provider"], "label": label, "source": info["path"],
            "expected_sha256": info["expected_sha256"], "raw_sha256": g["raw_sha256"],
            "sha256_match": info["sha256_match"], "status": g["status"], "reason": g["reason"],
            "count_from_raw": g["count"], "js3_trace_count": info["js3_trace_count"]}


def run_replay(args, guard):
    check_date(args.collected)
    replay_date = datetime.date.today().isoformat()
    label = replay.replay_label(args.collected, replay_date)
    boards = [b.strip() for b in args.boards.split(",") if b.strip()]
    unknown = [b for b in boards if b not in BOARDS]
    pol = policy.Policy("replay", JS4_ROOT, REPLAY_BUDGET, {})
    writer = Writer(pol)
    store = memory.VersionedStore(writer.path("state/state.json").parent)
    notes_path = writer.path("notes/notes.jsonl")

    # S0: setup validation (refused before any board is processed)
    if unknown:
        raise RunRefused(f"unknown board(s): {unknown}")
    if args.initialize:
        if store.state_path.exists():
            raise RunRefused("--initialize given but state/state.json already exists")
        store.initialize(args.run_id)
    current = store.read()  # raises SchemaError / UninitializedError
    version_before = current["version"]

    # S1 + G1
    fetched = replay_boards(boards, args.collected, store)
    report_boards = [board_report(b, fetched[b], label) for b in boards]

    # S2 filter; S3 checks (complete boards only)
    k2_rows, k3_rows, summary_counts, raw_by_board, ids_by_board, verdicts = [], [], {}, {}, {}, {}
    for board in boards:
        info = fetched[board]
        if info["gate"]["status"] != gate.COMPLETE:
            continue
        provider = info["provider"]
        jobs = json.loads(info["raw"])["jobs"]
        jobs_by_id = {str(j["id"]): j for j in jobs}
        evaluations = {str(j["id"]): filter_adapter.evaluate(j, provider) for j in jobs}
        summary_counts[board] = len(evaluations)  # the S2 producer's count, written to the summary
        verdicts[board] = dict(collections.Counter(e["verdict"] for e in evaluations.values()))
        ids_by_board[board] = list(evaluations)
        raw_by_board[board] = info["raw"]
        k2_rows += k2_checks(board, provider, jobs_by_id, evaluations)
        k3_rows += k3_checks(board, provider, jobs_by_id, evaluations)
    providers = {b: BOARDS[b] for b in raw_by_board}
    k4_summary = reconcile.reconcile_counts(raw_by_board, providers, summary_counts)
    k4_trace = reconcile.reconcile_counts(raw_by_board, providers,
                                          {b: fetched[b]["js3_trace_count"] for b in raw_by_board})

    k4_diff = None
    if args.compare_with:
        k4_diff = {}
        earlier = replay_boards(boards, args.compare_with, None)
        for board in boards:
            first, second = earlier[board], fetched[board]
            k4_diff[board] = {"first_date": args.compare_with, "second_date": args.collected,
                              "first_sha256_match": first["sha256_match"],
                              "raw": reconcile.set_diff(first["raw"], second["raw"], BOARDS[board],
                                                        first["gate"]["status"], second["gate"]["status"])}

    # S4 + S5
    check_results = per_posting_verification(k2_rows, k3_rows)
    board_results = {b: {"status": fetched[b]["gate"]["status"], "ids": ids_by_board.get(b, []),
                         "source_ref": f"{fetched[b]['path']} ({label})", "observed_on": args.collected}
                     for b in boards}
    proposal = memory.prepare_proposal(current, board_results, check_results, args.run_id)
    committed = store.commit(proposal, "run.py (S5)", args.run_id)

    if k4_diff is not None:
        for board in boards:
            changes = [c for c in proposal["changes"] if c["board"] == board]
            memory_diff = {"new": {c["posting_id"] for c in changes if c["new"]},
                           "first_only": {c["posting_id"] for c in changes
                                          if c["availability"] == memory.PREVIOUSLY_LISTED},
                           "both": {c["posting_id"] for c in changes
                                    if c["availability"] == memory.LISTED and not c["new"]}}
            raw = k4_diff[board]["raw"]
            k4_diff[board]["memory"] = {k: sorted(v) for k, v in memory_diff.items()}
            k4_diff[board]["comparison"] = reconcile.compare_diff(memory_diff, raw)
            if raw.get("compared"):
                k4_diff[board]["raw"] = {"compared": True, **{k: sorted(raw[k]) for k in ("both", "new", "first_only")}}
            k4_diff[board]["absent_wording"] = sorted({c["availability"] for c in changes
                                                       if c["availability"] == memory.PREVIOUSLY_LISTED})
            k4_diff[board]["absent_observed_on"] = args.collected

    # S6 notes: one note per failed claim check (no posting text)
    note_count = 0
    for r in k2_rows + k3_rows:
        if r["result"] == "failed":
            notes.append_note(notes_path, {"worker": WORKERS[BOARDS[r["board"]]], "run": args.run_id,
                                           "board": r["board"], "posting_id": r["posting_id"],
                                           "source": label, "status": f"{r['check']} failed ({r['claim']})",
                                           "timestamp": utc_now()})
            note_count += 1

    # S7 report
    all_checks = k2_rows + k3_rows + [k4_summary, k4_trace]
    if k4_diff:
        all_checks += [d["comparison"] for d in k4_diff.values()]
    status = gate.run_status({b: fetched[b]["gate"]["status"] for b in boards}, all_checks)
    unresolved = [{k: r.get(k) for k in ("board", "posting_id", "check", "claim", "result")}
                  for r in gate.unresolved_claims(all_checks)]
    report = {
        "run_id": args.run_id, "mode": "replay", "label": label, "executed_at": utc_now(),
        "source_commit": replay.SOURCE_COMMIT, "boards": report_boards,
        "requests": {"requests_made": pol.requests_made(), "blocked_network_attempts": guard.attempts},
        "summary_counts": summary_counts,
        "filter_verdicts": verdicts,
        "k2": {b: k2_summary([r for r in k2_rows if r["board"] == b]) for b in summary_counts},
        "k3": {b: k3_summary([r for r in k3_rows if r["board"] == b]) for b in summary_counts},
        "k4_counts_vs_summary": k4_summary, "k4_counts_vs_js3_trace": k4_trace, "k4_diff": k4_diff,
        "memory": {"version_before": version_before, "version_after": committed["version"],
                   "sha256_after": committed["sha256"], "history_lines": len(store.history()),
                   "boards_changed": sorted({c["board"] for c in proposal["changes"]}),
                   "changes": len(proposal["changes"]), "not_observed": len(proposal["not_observed"])},
        "notes_written": note_count, "status": status, "unresolved_claims": unresolved,
    }
    return report, writer


def run_planted(args, guard):
    pol = policy.Policy("replay", JS4_ROOT, REPLAY_BUDGET, {})
    writer = Writer(pol)
    fixture_path = (JS4_ROOT / args.fixture).resolve()
    data = fixture_path.read_bytes()
    fx = json.loads(data)
    if fx.get("label") != "PLANTED":
        raise RunRefused(f"{args.fixture} is not labelled PLANTED")
    label = f"planted error ({fx['fixture_id']})"
    board, provider = fx["board"], fx["provider"]
    raw = json.dumps(fx["raw"]).encode("utf-8")
    g = gate.board_status("replay", {"hash_match": True}, raw, provider, None)
    k4 = reconcile.reconcile_counts({board: raw}, {board: provider}, fx["summary"])
    status = gate.run_status({board: g["status"]}, [k4])
    report = {
        "run_id": args.run_id, "mode": "planted", "label": label, "executed_at": utc_now(),
        "fixture": args.fixture, "fixture_sha256": hashlib.sha256(data).hexdigest(),
        "boards": [{"board": board, "provider": provider, "label": label, "status": g["status"],
                    "reason": g["reason"], "count_from_raw": g["count"], "raw_sha256": g["raw_sha256"],
                    "sha256_match": "not applicable (fixture read from the JS4 folder; no recorded hash)"}],
        "requests": {"requests_made": pol.requests_made(), "blocked_network_attempts": guard.attempts},
        "summary_counts": fx["summary"], "k4_counts_vs_summary": k4,
        "k2": "not run (planted fixture has IDs and titles only, no posting content)",
        "k3": "not run (planted fixture has no location fields)",
        "memory": "not written (planted mode never writes state/)", "notes_written": 0,
        "status": status, "unresolved_claims": gate.unresolved_claims([k4]),
    }
    return report, writer


def run_stale_write_demo(args, guard):
    pol = policy.Policy("replay", JS4_ROOT, REPLAY_BUDGET, {})
    writer = Writer(pol)
    store = memory.VersionedStore(writer.path("state/state.json").parent)
    current = store.read()
    stale = {**current, "version": current["version"] - 1}
    proposal = memory.prepare_proposal(stale, {}, [], args.run_id)
    before = hashlib.sha256(store.state_path.read_bytes()).hexdigest()
    history_before = store.history_path.read_bytes()
    lines_before = (store.rejections_path.read_text(encoding="utf-8").splitlines()
                    if store.rejections_path.exists() else [])
    try:
        store.commit(proposal, "stale-write-demo", args.run_id)
        outcome, record = "accepted (unexpected)", None
    except memory.StaleWriteError as exc:
        outcome, record = "rejected", exc.record
    after = hashlib.sha256(store.state_path.read_bytes()).hexdigest()
    lines_after = store.rejections_path.read_text(encoding="utf-8").splitlines()
    report = {
        "run_id": args.run_id, "mode": "stale-write-demo", "executed_at": utc_now(),
        "label": "demonstration against the real state; no posting data",
        "requests": {"requests_made": pol.requests_made(), "blocked_network_attempts": guard.attempts},
        "current_version": current["version"], "expected_version_used": proposal["expected_version"],
        "outcome": outcome, "error_record": record,
        "state_sha256_before": before, "state_sha256_after": after, "state_unchanged": before == after,
        "history_unchanged": store.history_path.read_bytes() == history_before,
        "rejection_lines_added": lines_after[len(lines_before):],
        "status": "complete" if outcome == "rejected" and before == after else "failed",
    }
    return report, writer


def markdown(report):
    lines = [f"# JS4 run {report['run_id']} ({report['mode']})", "",
             f"- **Label:** {report['label']}", f"- **Executed at:** {report['executed_at']}",
             f"- **Run status:** {report['status']['status'] if isinstance(report['status'], dict) else report['status']}",
             f"- **Requests:** {report['requests']['requests_made']['total']} made; "
             f"{report['requests']['blocked_network_attempts']} blocked network attempts", ""]
    if report.get("boards"):
        lines += ["## Boards", "", "| Board | Status | Count from raw | JS3 trace count | sha256 match | Reason |",
                  "|---|---|---|---|---|---|"]
        for b in report["boards"]:
            lines.append(f"| {b['board']} | {b['status']} | {b.get('count_from_raw')} | {b.get('js3_trace_count', '—')} "
                         f"| {b['sha256_match']} | {b.get('reason') or ''} |")
        lines.append("")
    if isinstance(report.get("k2"), dict) and report["k2"]:
        lines += ["## K2 quote verification", "", "| Board | Claims | Quotes checked | Exact | Normalized | Absent | Insufficient |",
                  "|---|---|---|---|---|---|---|"]
        for board, s in report["k2"].items():
            lines.append(f"| {board} | {s['claims']} | {s['quotes_checked']} | {s['exact']} | {s['normalized']} "
                         f"| {s['absent']} | {s['insufficient']} |")
        absent = [(b, a) for b, s in report["k2"].items() for a in s["absent_quotes"]]
        lines += ["", f"Absent or failed quotes: {len(absent)}"]
        lines += [f"- {b} {a['posting_id']} ({a['claim']}, field `{a['source_field']}`): {a.get('quote') or a.get('reason')}"
                  for b, a in absent]
        lines.append("")
    elif "k2" in report:
        lines += ["## K2", "", str(report["k2"]), ""]
    if isinstance(report.get("k3"), dict) and report["k3"]:
        lines += ["## K3 location recomputation", "", "| Board | Agree | Disagree | Insufficient | Total |",
                  "|---|---|---|---|---|"]
        for board, s in report["k3"].items():
            lines.append(f"| {board} | {s['agree']} | {s['disagree']} | {s['insufficient']} | {s['total']} |")
        for board, s in report["k3"].items():
            for d in s["disagreements"]:
                values = "; ".join(v["value"] for v in d["evidence"]["values"])
                lines.append(f"- {board} {d['posting_id']}: filter {d['claim_label']} ({d['filter_location']}); "
                             f"recomputed {d['recomputed_us']} from {d['evidence']['field']}: {values}")
            if s["not_us_last_parts"]:
                lines.append(f"- {board}: last parts classified not US: {s['not_us_last_parts']}")
        lines.append("")
    elif "k3" in report:
        lines += ["## K3", "", str(report["k3"]), ""]
    if report.get("k4_counts_vs_summary"):
        lines += ["## K4 reconciliation", ""]
        for key in ("k4_counts_vs_summary", "k4_counts_vs_js3_trace"):
            if report.get(key):
                r = report[key]
                lines.append(f"- {key}: {r['result']}; mismatches: {r['mismatches']}")
        for board, d in (report.get("k4_diff") or {}).items():
            raw, mem = d["raw"], d["memory"]
            lines.append(f"- {board} diff {d['first_date']} -> {d['second_date']}: raw first-only {raw.get('first_only')}, "
                         f"raw new {raw.get('new')}; memory first-only {mem['first_only']}, memory new {mem['new']}; "
                         f"comparison {d['comparison']['result']}")
            for wording in d["absent_wording"]:
                lines.append(f"- Wording for {board}'s absent postings (observed on {d['absent_observed_on']}): \"{wording}\"")
        lines.append("")
    if isinstance(report.get("memory"), dict):
        m = report["memory"]
        lines += ["## Memory", "", f"- Version {m['version_before']} -> {m['version_after']}; sha256 {m['sha256_after']}",
                  f"- History lines: {m['history_lines']}; boards changed: {', '.join(m['boards_changed']) or 'none'}; "
                  f"changes: {m['changes']}; not observed: {m['not_observed']}", ""]
    elif "memory" in report:
        lines += ["## Memory", "", str(report["memory"]), ""]
    if report["mode"] == "stale-write-demo":
        lines += ["## Stale write", "", f"- Current version {report['current_version']}; expected version used "
                  f"{report['expected_version_used']}; outcome: {report['outcome']}",
                  f"- state.json sha256 before: {report['state_sha256_before']}",
                  f"- state.json sha256 after: {report['state_sha256_after']} (unchanged: {report['state_unchanged']})",
                  f"- History unchanged: {report['history_unchanged']}",
                  *[f"- Rejection line: `{line}`" for line in report["rejection_lines_added"]], ""]
    if "unresolved_claims" in report:
        lines += [f"Unresolved (failed or insufficient) claims: {len(report['unresolved_claims'])}; "
                  "every one is listed in report.json.", ""]
    return "\n".join(lines)


def _json_default(value):
    if isinstance(value, set):
        return sorted(value)
    raise TypeError(f"not JSON serializable: {type(value).__name__}")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python3 -m agent.run")
    sub = parser.add_subparsers(dest="mode", required=True)
    rp = sub.add_parser("replay")
    rp.add_argument("--run-id", required=True)
    rp.add_argument("--collected", required=True)
    rp.add_argument("--boards", required=True)
    rp.add_argument("--initialize", action="store_true")
    rp.add_argument("--compare-with")
    pl = sub.add_parser("planted")
    pl.add_argument("--run-id", required=True)
    pl.add_argument("--fixture", required=True)
    sw = sub.add_parser("stale-write-demo")
    sw.add_argument("--run-id", required=True)
    sub.add_parser("live")
    args = parser.parse_args(argv)

    if args.mode == "live":
        print("live mode not enabled in C5", file=sys.stderr)
        return 2
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.run_id):
        print("run id may contain only letters, digits, '-' and '_'", file=sys.stderr)
        return 2
    runner = {"replay": run_replay, "planted": run_planted, "stale-write-demo": run_stale_write_demo}[args.mode]
    with NetworkGuard() as guard:
        try:
            report, writer = runner(args, guard)
        except (RunRefused, memory.StateError, policy.PolicyError) as exc:
            print(f"run refused: {type(exc).__name__}: {exc}", file=sys.stderr)
            return 4
        report["requests"]["blocked_network_attempts"] = guard.attempts
        out = f"evidence/runs/{args.run_id}"
        writer.text(f"{out}/report.json", json.dumps(report, indent=2, ensure_ascii=False, default=_json_default) + "\n")
        writer.text(f"{out}/report.md", markdown(report) + "\n")
    status = report["status"]["status"] if isinstance(report["status"], dict) else report["status"]
    print(f"{args.run_id}: {status}; report in {out}/report.md")
    return 0 if status in ("complete", "partial") else 4


if __name__ == "__main__":
    sys.exit(main())

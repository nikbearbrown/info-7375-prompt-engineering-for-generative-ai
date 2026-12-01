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
import urllib.error
import urllib.request

from agent import filter_adapter, gate, liveness, memory, notes, policy, replay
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


class _NoGuard:
    """Used only for a live run with --go: sockets are open, and every request goes through Policy.fetch."""

    attempts = 0

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class Writer:
    """Every write goes through Policy.check_write (state/, notes/, evidence/ only)."""

    def __init__(self, pol):
        self.policy = pol

    def path(self, relative):
        target = self.policy.check_write(self.policy.js4_root / relative)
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


# ---------------------------------------------------------------- live mode (Greenhouse only; step C7)

LIVE_BOARDS = ("databricks", "stripe")
LIVE_BUDGET = {policy.GREENHOUSE_HOST: 8, policy.ASHBY_HOST: 0, "total": 8}
LIVE_DAY1 = "2026-11-17"
TERMS_GATE_SHA256 = "aa5236b75818e7d5274e9e1e46c0bd113a126a19d64783c4b47315fff649b6dc"  # committed in b48cc1a9
_GH_DECISION = "**CONDITIONAL GO** for live read-only requests in JS4"
_GH_BUDGET = re.compile(r"At most (\d+) HTTPS GET requests to `boards-api\.greenhouse\.io`")
_ASHBY_DECISION = "**NO-GO** for live requests to `api.ashbyhq.com` in JS4."
_REVIEW_DATE = re.compile(r"\*\*Review finalized:\*\* (\d{4}-\d{2}-\d{2})")


def listing_url(board):
    return f"https://{policy.GREENHOUSE_HOST}/v1/boards/{board}/jobs?content=true"


def _line_with(text, needle):
    return next((line.strip() for line in text.splitlines() if needle in line), None)


def check_terms_gate(root):
    """S0: TERMS-GATE.md must be the committed version and show a Greenhouse conditional go with budget 8."""
    path = pathlib.Path(root) / "TERMS-GATE.md"
    if not path.exists():
        raise RunRefused("TERMS-GATE.md is missing")
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != TERMS_GATE_SHA256:
        raise RunRefused(f"TERMS-GATE.md differs from the committed version (sha256 {digest})")
    text = data.decode("utf-8")
    greenhouse, _, ashby = text.partition("## 2. Ashby")
    decision = _line_with(greenhouse, _GH_DECISION)
    budget_match = _GH_BUDGET.search(greenhouse)
    ashby_decision = _line_with(ashby, _ASHBY_DECISION)
    review = _REVIEW_DATE.search(text)
    if not decision or not budget_match or not ashby_decision or not review:
        raise RunRefused("TERMS-GATE.md does not show a Greenhouse conditional go, its budget and the Ashby no-go")
    budget = int(budget_match.group(1))
    if budget != 8 or budget != LIVE_BUDGET[policy.GREENHOUSE_HOST]:
        raise RunRefused(f"TERMS-GATE.md Greenhouse budget is {budget}, not 8")
    return {"sha256": digest, "greenhouse_decision_line": decision,
            "greenhouse_budget_line": _line_with(greenhouse, budget_match.group(0)), "greenhouse_budget": budget,
            "ashby_decision_line": ashby_decision, "review_date": review.group(1)}


def _terms_records(gate_record):
    source = f"TERMS-GATE.md (sha256 {gate_record['sha256']})"
    return {"greenhouse": {"decision": "conditional go", "source": source, "date": gate_record["review_date"],
                           "note": gate_record["greenhouse_budget_line"]},
            "ashby": {"decision": "no-go", "source": source, "date": gate_record["review_date"],
                      "note": gate_record["ashby_decision_line"]}}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect could lead to a host the policy never authorized, so none is followed."""

    def redirect_request(self, *args, **kwargs):
        return None


def urllib_transport(url, timeout):
    """GET `url` with no login and no redirects; returns (status, body bytes)."""
    opener = urllib.request.build_opener(_NoRedirect)
    request = urllib.request.Request(url, method="GET", headers={"Accept": "application/json",
                                                                 "User-Agent": "js4-course-agent"})
    try:
        with opener.open(request, timeout=timeout) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


def _day1_raw_from_replay(board):
    record = trace_records(LIVE_DAY1)[board]
    return replay.load_blob(replay.SOURCE_COMMIT, f"{JS3_DIR}/{record['raw_file']}", record["sha256"])


def _json_or_none(body):
    try:
        return json.loads(body) if body is not None else None
    except ValueError:
        return None


def live_setup(args, root):
    """S0 for live mode: boards, terms gate, budget and memory; no network."""
    boards = [b.strip() for b in args.boards.split(",") if b.strip()]
    if any(BOARDS.get(b) == "ashby" for b in boards):
        raise RunRefused("live Ashby requests are refused in JS4 (TERMS-GATE.md: no-go)")
    unknown = [b for b in boards if b not in LIVE_BOARDS]
    if unknown or not boards:
        raise RunRefused(f"live mode covers only {', '.join(LIVE_BOARDS)}; got {boards}")
    gate_record = check_terms_gate(root)
    store = memory.VersionedStore(pathlib.Path(root) / "state")
    current = store.read()
    day1 = {b: sorted(pid for pid, rec in current["state"]["postings"].get(b, {}).items()
                      if rec["availability"] == memory.LISTED and rec.get("last_observed") == LIVE_DAY1)
            for b in boards}
    return boards, gate_record, store, current, day1


def dry_run_plan(boards, gate_record, current, day1, guard):
    n = len(boards)
    lines = [
        "JS4 live mode: DRY RUN (no transport; sockets blocked; no file written)",
        f"S0 terms gate: TERMS-GATE.md sha256 {gate_record['sha256']} (equals the committed version)",
        f"  Greenhouse decision: {gate_record['greenhouse_decision_line']}",
        f"  Greenhouse budget: {gate_record['greenhouse_budget_line']}",
        f"  Ashby decision: {gate_record['ashby_decision_line']}",
        f"S0 memory: state version {current['version']}; postings listed on {LIVE_DAY1}: "
        + ", ".join(f"{b} {len(day1[b])}" for b in boards) + "; plaid is not touched",
        f"Requests: HTTPS GET to {policy.GREENHOUSE_HOST} only; no login; no redirects followed; no questions or "
        f"pay_transparency parameter; timeout min({policy.TIMEOUT_SECONDS}, time remaining); requests allowed while "
        f"elapsed <= {policy.RUN_LIMIT_SECONDS:.1f} s",
        "Planned listing requests, in this order:",
        *[f"  {i}. listing {b}: {listing_url(b)}" for i, b in enumerate(boards, 1)],
        "After the listings arrive, only for a board whose listing is complete:",
        f"  controls (max {n}, 1 per board, all before any lookup): the lowest posting ID (numeric order) in that "
        f"board's live listing; GET https://{policy.GREENHOUSE_HOST}/v1/boards/{{board}}/jobs/{{id}}; passes only for "
        "HTTP 200 with the same ID and title as the listing",
        f"  lookups (max {2 * n}, 2 per board, only after that board's control passed): the 2 lowest posting IDs "
        f"(numeric order) listed on {LIVE_DAY1} and absent from the complete live listing; same per-job URL",
        f"Budget: {n} listings + {n} controls + {2 * n} lookups = {4 * n} <= {LIVE_BUDGET['total']} "
        f"({policy.GREENHOUSE_HOST} {LIVE_BUDGET[policy.GREENHOUSE_HOST]}, {policy.ASHBY_HOST} "
        f"{LIVE_BUDGET[policy.ASHBY_HOST]}, total {LIVE_BUDGET['total']})",
        "  Retries: at most 1 per request, transient errors only (timeout, connection reset, HTTP 5xx), counted in the "
        "budget; a retry takes the lowest-priority unused slot (the last lookup first, then a control), and a retry "
        "with no slot left is recorded as \"not retried (budget)\", so the total stays <= 8",
        f"Network during this dry run: 0 requests made; {guard.attempts} blocked attempts",
    ]
    return "\n".join(lines)


def run_live(args, guard, root=JS4_ROOT, transport=None, clock=None, day1_loader=None, out=None):
    """S0-S7 for a Greenhouse live run, or the request plan only with --dry-run."""
    out = out or sys.stdout
    boards, gate_record, store, current, day1 = live_setup(args, root)
    if args.dry_run:
        print(dry_run_plan(boards, gate_record, current, day1, guard), file=out)
        return None, None
    if not args.go:
        raise RunRefused("a live run needs --go (my explicit go-ahead at that time, TERMS-GATE.md)")
    transport = transport or urllib_transport
    day1_loader = day1_loader or _day1_raw_from_replay
    pol = policy.Policy("live", root, LIVE_BUDGET, _terms_records(gate_record), clock=clock)
    writer = Writer(pol)
    raw_dir = f"evidence/live-raw/{args.run_id}"
    run_started = utc_now()
    responses = []

    def fetch(kind, board, url):
        """Authorized GET; the raw body is kept only under evidence/live-raw/."""
        requested_at = utc_now()
        status, body = pol.fetch(url, transport)
        entry = {"seq": len(responses) + 1, "kind": kind, "board": board, "url": url,
                 "requested_at": requested_at, "label": f"live ({requested_at})", "http_status": status,
                 "bytes": None if body is None else len(body),
                 "sha256": None if body is None else hashlib.sha256(body).hexdigest(), "raw_file": None}
        if body is not None:
            name = f"{raw_dir}/{entry['seq']:03d}-{kind}-{board}" + (f"-{url.rsplit('/', 1)[-1]}" if kind != "listing" else "") + ".json"
            writer.path(name).write_bytes(body)
            entry["raw_file"] = name
        responses.append(entry)
        return status, body

    # S1 + G1: listings first (PLAN.md section 9 priority)
    fetched = {}
    for board in boards:
        prev = previous_complete_count(store, board)
        try:
            status, body = fetch("listing", board, listing_url(board))
        except (policy.BudgetExceeded, policy.RunTimeExceeded) as exc:
            refusal = (liveness.NOT_RUN_TIME_LIMIT if isinstance(exc, policy.RunTimeExceeded)
                       else liveness.NOT_RUN_BUDGET)
            g = gate.board_status("live", {"not_run": refusal}, None, "greenhouse", prev)
            fetched[board] = {"raw": None, "gate": g, "label": f"live ({run_started}; listing not sent)"}
            continue
        g = gate.board_status("live", {"http_status": status}, body, "greenhouse", prev)
        responses[-1]["posting_count"] = g["count"]
        fetched[board] = {"raw": body, "gate": g, "label": responses[-1]["label"]}
    complete = [b for b in boards if fetched[b]["gate"]["status"] == gate.COMPLETE]

    # S3L: controls for every complete board, then lookups
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    liveness_results = {}
    for board in complete:
        jobs = json.loads(fetched[board]["raw"])["jobs"]
        listing = [{"id": j["id"], "title": j["title"]} for j in jobs]
        control_id = liveness.choose_control([e["id"] for e in listing])
        entry = next(e for e in listing if liveness.greenhouse_id(e["id"]) == control_id)
        lookup_ids = liveness.choose_lookups(day1[board], [e["id"] for e in listing])
        try:
            status, body = fetch("control", board, liveness.job_url(board, control_id))
            control = {**liveness.interpret_control(entry, status, _json_or_none(body)), "date": today}
        except (policy.BudgetExceeded, policy.RunTimeExceeded) as exc:
            control = {"posting_id": control_id, "http_status": None, "date": today,
                       "result": liveness.NOT_RUN_TIME_LIMIT if isinstance(exc, policy.RunTimeExceeded)
                       else liveness.NOT_RUN_BUDGET, "reason": "control request refused"}
        liveness_results[board] = {"board": board, "control": control, "lookup_ids": lookup_ids, "lookups": []}
    for board in complete:
        result = liveness_results[board]
        control = result["control"]
        if control["result"] == "passed":
            result["lookups"] = [liveness.lookup(board, i, control,
                                                 lambda url, b=board: fetch("lookup", b, url), today)
                                 for i in result["lookup_ids"]]
        else:
            reason = (liveness.NOT_RUN_CONTROL_FAILED if control["result"] == "failed"
                      else liveness.NOT_RUN_CONTROL_NOT_RUN)
            result["lookups"] = [{"posting_id": i, "http_status": None, "date": today,
                                  "control_result": control["result"], "result": reason, "phrase": None}
                                 for i in result["lookup_ids"]]

    # S2 + S3 on complete boards
    k2_rows, k3_rows, summary_counts, raw_by_board, ids_by_board, verdicts, k4_diff = [], [], {}, {}, {}, {}, {}
    for board in complete:
        jobs = json.loads(fetched[board]["raw"])["jobs"]
        jobs_by_id = {str(j["id"]): j for j in jobs}
        evaluations = {str(j["id"]): filter_adapter.evaluate(j, "greenhouse") for j in jobs}
        summary_counts[board] = len(evaluations)
        ids_by_board[board] = list(evaluations)
        verdicts[board] = dict(collections.Counter(e["verdict"] for e in evaluations.values()))
        raw_by_board[board] = fetched[board]["raw"]
        k2_rows += k2_checks(board, "greenhouse", jobs_by_id, evaluations)
        k3_rows += k3_checks(board, "greenhouse", jobs_by_id, evaluations)
    k4_summary = reconcile.reconcile_counts(raw_by_board, {b: "greenhouse" for b in raw_by_board}, summary_counts)

    # S4 + S5: Databricks and Stripe compare with their November 17 observation; Plaid untouched
    check_results = per_posting_verification(k2_rows, k3_rows)
    for result in liveness_results.values():
        check_results += [{"board": result["board"], "posting_id": str(r["posting_id"]), "check": "K1",
                           "result": r["result"]} for r in result["lookups"]]
    board_results = {b: {"status": fetched[b]["gate"]["status"], "ids": ids_by_board.get(b, []),
                         "source_ref": f"{listing_url(b)} ({fetched[b]['label']})", "observed_on": today}
                     for b in boards}
    proposal = memory.prepare_proposal(current, board_results, check_results, args.run_id)
    committed = store.commit(proposal, "run.py (S5, live)", args.run_id)
    for board in boards:
        day2 = fetched[board]
        complete_now = day2["gate"]["status"] == gate.COMPLETE
        raw = reconcile.set_diff(day1_loader(board) if complete_now else None, day2["raw"], "greenhouse",
                                 "complete", day2["gate"]["status"])
        changes = [c for c in proposal["changes"] if c["board"] == board]
        memory_diff = {"new": {c["posting_id"] for c in changes if c["new"]},
                       "first_only": {c["posting_id"] for c in changes if c["availability"] == memory.PREVIOUSLY_LISTED},
                       "both": {c["posting_id"] for c in changes if c["availability"] == memory.LISTED and not c["new"]}}
        comparison = reconcile.compare_diff(memory_diff, raw)
        k4_diff[board] = {"first_date": LIVE_DAY1, "second_date": today, "comparison": comparison,
                          "raw": {"compared": raw["compared"], **({k: sorted(raw[k]) for k in ("both", "new", "first_only")}
                                                                if raw["compared"] else {"reason": raw["reason"]})},
                          "memory": {k: sorted(v) for k, v in memory_diff.items()}}

    # S6 notes: failed checks and completed lookups (no posting text)
    note_count = 0
    notes_path = writer.path("notes/notes.jsonl")
    note_rows = [r for r in k2_rows + k3_rows if r["result"] == "failed"]
    note_rows += [{"board": res["board"], "posting_id": str(r["posting_id"]), "check": "K1", "claim": r.get("phrase") or r["result"]}
                  for res in liveness_results.values() for r in res["lookups"] if r.get("http_status") is not None]
    for r in note_rows:
        notes.append_note(notes_path, {"worker": "greenhouse-watcher", "run": args.run_id, "board": r["board"],
                                       "posting_id": r["posting_id"], "source": fetched[r["board"]]["label"],
                                       "status": f"{r['check']}: {r['claim']}", "timestamp": utc_now()})
        note_count += 1

    # S7
    all_checks = k2_rows + k3_rows + [k4_summary] + [d["comparison"] for d in k4_diff.values()]
    all_checks += [{"board": res["board"], "posting_id": str(r["posting_id"]), "check": "K1", "claim": "listed",
                    "result": r["result"] if r["result"] in ("passed", "failed", "insufficient") else "insufficient"}
                   for res in liveness_results.values() for r in res["lookups"]]
    status = gate.run_status({b: fetched[b]["gate"]["status"] for b in boards}, all_checks)
    report = {
        "run_id": args.run_id, "mode": "live", "label": f"live ({run_started})", "executed_at": run_started,
        "terms_gate": gate_record, "budget": LIVE_BUDGET,
        "boards": [{"board": b, "provider": "greenhouse", "label": fetched[b]["label"], "source": listing_url(b),
                    "status": fetched[b]["gate"]["status"], "reason": fetched[b]["gate"]["reason"],
                    "count_from_raw": fetched[b]["gate"]["count"], "raw_sha256": fetched[b]["gate"]["raw_sha256"],
                    "sha256_match": "not applicable (live response)"} for b in boards],
        "responses": responses, "retry_notes": pol.retry_notes(),
        "requests": {"requests_made": pol.requests_made(), "blocked_network_attempts": guard.attempts},
        "liveness": list(liveness_results.values()), "summary_counts": summary_counts, "filter_verdicts": verdicts,
        "k2": {b: k2_summary([r for r in k2_rows if r["board"] == b]) for b in summary_counts},
        "k3": {b: k3_summary([r for r in k3_rows if r["board"] == b]) for b in summary_counts},
        "k4_counts_vs_summary": k4_summary, "k4_diff": k4_diff,
        "memory": {"version_before": current["version"], "version_after": committed["version"],
                   "sha256_after": committed["sha256"], "history_lines": len(store.history()),
                   "boards_changed": sorted({c["board"] for c in proposal["changes"]}),
                   "changes": len(proposal["changes"]), "not_observed": len(proposal["not_observed"])},
        "notes_written": note_count, "status": status,
        "unresolved_claims": [{k: r.get(k) for k in ("board", "posting_id", "check", "claim", "result")}
                              for r in gate.unresolved_claims(all_checks)],
    }
    return report, writer


def live_markdown(report):
    head = {k: v for k, v in report.items() if k not in ("memory", "k4_counts_vs_summary", "k4_diff")}
    lines = [markdown(head).rstrip(), "",
             "## Responses (raw bodies kept only under evidence/live-raw/, never committed)", "",
             "| # | Kind | Board | Requested at | HTTP | Bytes | Postings | sha256 |", "|---|---|---|---|---|---|---|---|"]
    for r in report["responses"]:
        lines.append(f"| {r['seq']} | {r['kind']} | {r['board']} | {r['requested_at']} | {r['http_status']} "
                     f"| {r['bytes']} | {r.get('posting_count', '')} | {r['sha256']} |")
    lines += ["", f"Retry notes: {report['retry_notes'] or 'none'}", "", "## Liveness (K1)", ""]
    for res in report["liveness"]:
        c = res["control"]
        lines.append(f"- {res['board']} control {c['posting_id']}: {c['result']} (HTTP {c['http_status']})")
        for r in res["lookups"]:
            lines.append(f"  - lookup {r['posting_id']}: {r['result']} (HTTP {r['http_status']})"
                         + (f": \"{r['phrase']}\"" if r.get("phrase") else ""))
    lines += ["", "## K4 and memory", "", f"- counts vs summary: {report['k4_counts_vs_summary']['result']}; "
              f"mismatches: {report['k4_counts_vs_summary']['mismatches']}"]
    for board, d in report["k4_diff"].items():
        lines.append(f"- {board} diff {d['first_date']} -> {d['second_date']}: comparison {d['comparison']['result']}; "
                     f"raw new {len(d['raw'].get('new', []))}, raw first-only {len(d['raw'].get('first_only', []))}")
    m = report["memory"]
    lines += [f"- Memory version {m['version_before']} -> {m['version_after']}; boards changed: "
              f"{', '.join(m['boards_changed']) or 'none'}", ""]
    return "\n".join(lines)


# ---------------------------------------------------------------- two workers (step C8, after PREMORTEM.md)

DEMO_LABEL = "demonstration; no posting data"


def _demo_proposal(view, run_id, timestamp):
    """No posting change: commit() records only a board_runs entry {run_id, worker, board_statuses}."""
    return {"expected_version": view["version"], "run_id": run_id, "changes": [], "not_observed": [],
            "board_statuses": {"demonstration": DEMO_LABEL, "timestamp": timestamp}}


def _demo_entries(state, run_id, worker):
    return [e for e in state["board_runs"] if e.get("run_id") == run_id and e.get("worker") == worker]


def run_two_worker_demo(args, guard):
    """PREMORTEM.md section 5 order against the real state and notes: A reads, B reads, A commits, B commits."""
    pol = policy.Policy("replay", JS4_ROOT, REPLAY_BUDGET, {})
    writer = Writer(pol)
    store = memory.VersionedStore(writer.path("state/state.json").parent)
    notes_path = writer.path("notes/notes.jsonl")

    a_view = store.read()
    b_view = store.read()
    postings_before = json.dumps(a_view["state"]["postings"], sort_keys=True)
    sha_before_a = hashlib.sha256(store.state_path.read_bytes()).hexdigest()
    rejections_before = (store.rejections_path.read_text(encoding="utf-8").splitlines()
                         if store.rejections_path.exists() else [])
    a_result = store.commit(_demo_proposal(a_view, args.run_id, utc_now()), "worker-A", args.run_id)
    sha_after_a = hashlib.sha256(store.state_path.read_bytes()).hexdigest()
    try:
        store.commit(_demo_proposal(b_view, args.run_id, utc_now()), "worker-B", args.run_id)
        b_outcome, b_record = "accepted (protection failed)", None
    except memory.StaleWriteError as exc:
        b_outcome, b_record = "rejected", exc.record
    sha_after_b = hashlib.sha256(store.state_path.read_bytes()).hexdigest()
    rejections_after = store.rejections_path.read_text(encoding="utf-8").splitlines()
    final = store.read()
    a_present = bool(_demo_entries(final["state"], args.run_id, "worker-A"))
    b_absent = not _demo_entries(final["state"], args.run_id, "worker-B")
    postings_unchanged = json.dumps(final["state"]["postings"], sort_keys=True) == postings_before

    notes_before = notes_path.read_bytes() if notes_path.exists() else b""
    for worker in ("worker-A", "worker-B"):
        notes.append_note(notes_path, {"worker": worker, "run": args.run_id, "board": "none (demonstration)",
                                       "posting_id": "none (demonstration)", "source": DEMO_LABEL,
                                       "status": DEMO_LABEL, "timestamp": utc_now()})
    notes_after = notes_path.read_bytes()
    earlier_after = notes_after[:len(notes_before)]
    new_lines = notes_after[len(notes_before):].decode("utf-8").splitlines()

    memory_ok = (b_outcome == "rejected" and a_result["version"] == a_view["version"] + 1
                 and sha_after_b == sha_after_a and len(rejections_after) == len(rejections_before) + 1
                 and a_present and b_absent and postings_unchanged)
    notes_ok = earlier_after == notes_before and len(new_lines) == 2
    report = {
        "run_id": args.run_id, "mode": "two-worker-demo", "label": DEMO_LABEL, "executed_at": utc_now(),
        "requests": {"requests_made": pol.requests_made(), "blocked_network_attempts": guard.attempts},
        "memory": {"version_before": a_view["version"], "a_read_version": a_view["version"],
                   "b_read_version": b_view["version"], "version_after_a": a_result["version"],
                   "b_expected_version": b_record["expected_version"] if b_record else b_view["version"],
                   "b_actual_version": b_record["actual_version"] if b_record else None,
                   "b_outcome": b_outcome, "state_sha256_before_a": sha_before_a,
                   "state_sha256_after_a": sha_after_a, "state_sha256_after_b_attempt": sha_after_b,
                   "rejection_lines_added": rejections_after[len(rejections_before):],
                   "a_record_present": a_present, "b_record_absent": b_absent,
                   "postings_unchanged": postings_unchanged,
                   "a_record": _demo_entries(final["state"], args.run_id, "worker-A")},
        "notes": {"lines_before": len(notes_before.decode("utf-8").splitlines()),
                  "lines_after": len(notes_after.decode("utf-8").splitlines()),
                  "earlier_lines_sha256_before": hashlib.sha256(notes_before).hexdigest(),
                  "earlier_lines_sha256_after": hashlib.sha256(earlier_after).hexdigest(),
                  "new_lines": new_lines},
        "status": "complete" if memory_ok and notes_ok else "failed",
    }
    return report, writer


def two_worker_markdown(report):
    m, n = report["memory"], report["notes"]
    return "\n".join([
        f"# JS4 run {report['run_id']} (two-worker-demo)", "",
        f"- **Label:** {report['label']}", f"- **Executed at:** {report['executed_at']}",
        f"- **Status:** {report['status']}",
        f"- **Requests:** {report['requests']['requests_made']['total']} made; "
        f"{report['requests']['blocked_network_attempts']} blocked network attempts", "",
        "## Memory (order: A reads, B reads, A commits, B commits with the old version)", "",
        f"- A and B both read version {m['a_read_version']}; A's commit made version {m['version_after_a']}",
        f"- B expected version {m['b_expected_version']}, actual version {m['b_actual_version']}: {m['b_outcome']}",
        f"- state.json sha256 before A: {m['state_sha256_before_a']}",
        f"- state.json sha256 after A: {m['state_sha256_after_a']}",
        f"- state.json sha256 after B's attempt: {m['state_sha256_after_b_attempt']}",
        *[f"- Rejection line: `{line}`" for line in m["rejection_lines_added"]],
        f"- A's demonstration record present: {m['a_record_present']}; B's absent: {m['b_record_absent']}; "
        f"postings unchanged: {m['postings_unchanged']}", "",
        "## Notes (A then B, one shared file)", "",
        f"- Lines before: {n['lines_before']}; after: {n['lines_after']}",
        f"- sha256 of the earlier lines before: {n['earlier_lines_sha256_before']}",
        f"- sha256 of the earlier lines after: {n['earlier_lines_sha256_after']}",
        *[f"- New line: `{line}`" for line in n["new_lines"]], ""])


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
    tw = sub.add_parser("two-worker-demo")
    tw.add_argument("--run-id", required=True)
    lv = sub.add_parser("live")
    lv.add_argument("--run-id", required=True)
    lv.add_argument("--boards", default=",".join(LIVE_BOARDS))
    lv.add_argument("--dry-run", action="store_true")
    lv.add_argument("--go", action="store_true")
    args = parser.parse_args(argv)

    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.run_id):
        print("run id may contain only letters, digits, '-' and '_'", file=sys.stderr)
        return 2
    runner = {"replay": run_replay, "planted": run_planted, "stale-write-demo": run_stale_write_demo,
              "live": run_live, "two-worker-demo": run_two_worker_demo}[args.mode]
    live_requests = args.mode == "live" and not args.dry_run
    with (_NoGuard() if live_requests else NetworkGuard()) as guard:
        try:
            report, writer = runner(args, guard)
        except (RunRefused, memory.StateError, policy.PolicyError) as exc:
            print(f"run refused: {type(exc).__name__}: {exc}", file=sys.stderr)
            return 4
        if report is None:  # live dry run: plan printed, nothing written
            return 0
        report["requests"]["blocked_network_attempts"] = guard.attempts
        out = f"evidence/runs/{args.run_id}"
        writer.text(f"{out}/report.json", json.dumps(report, indent=2, ensure_ascii=False, default=_json_default) + "\n")
        render = {"live": live_markdown, "two-worker-demo": two_worker_markdown}.get(args.mode, markdown)
        writer.text(f"{out}/report.md", render(report) + "\n")
    status = report["status"]["status"] if isinstance(report["status"], dict) else report["status"]
    print(f"{args.run_id}: {status}; report in {out}/report.md")
    return 0 if status in ("complete", "partial") else 4


if __name__ == "__main__":
    sys.exit(main())

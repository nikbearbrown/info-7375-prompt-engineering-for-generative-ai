"""S1-S6 in one invocation (PLAN.md sections 2-5). S7 (approve, commit) is a separate command (approve.py).

Exit codes: 0 awaiting approval (complete, audit passed) · 1 partial: a board failed or was frozen; if at least
one board is usable the run still offers an approvable proposal that keeps the failed board's records unchanged
(Ashwin's decision A7, MY-DECISIONS.md, 2026-12-06), otherwise nothing to approve · 3 run-fatal (invalid
config/state/notes) · 4 final audit failed (report.md not published, nothing approvable).
"""
from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path

from . import checks as chk
from . import compare, render, schema
from .audit import run_audit
from .canon import doc_hash, file_hash, pretty_bytes, utc_now, write_json
from .config import HOST, ConfigError, check_filter, load_boards, load_budgets
from .net import Coordinator, live_transport
from .store import StoreError, VersionedStore
from .watcher import collect, notes_store, submit

HISTORICAL = "historical/js1-klaviyo-2026-10-31/memory.json"


def memory_store(root: Path) -> VersionedStore:
    return VersionedStore(root / "state/memory.json", schema.validate_memory)


def historical_store(root: Path) -> VersionedStore:
    return VersionedStore(root / HISTORICAL, schema.validate_memory)


def run(root: Path, mode: str = "live", transport=None, run_id: str = None, after_read=None,
        namespace: str = None, clock=None, sleep=None, source_times: dict = None) -> int:
    root = Path(root)
    namespace = namespace or mode
    run_id = run_id or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ") + f"-{mode}"
    run_dir = root / "runs" / run_id
    from .pause import paused
    if paused(root):                                  # REGISTER.md R2: a paused agent makes no request at all
        p = paused(root)
        print(f"refused: paused since {p['paused_utc']} by {p['by']} ({p['reason']}); `resume` first (R2)")
        return 5
    if run_dir.exists():
        raise SystemExit(f"run folder {run_dir} already exists")
    run_dir.mkdir(parents=True)

    def finish(status: dict, code: int) -> int:
        status.update(exit_code=code, finished_utc=utc_now())
        write_json(run_dir / "status.json", status)
        print(json.dumps({k: status[k] for k in ("status", "exit_code") if k in status}))
        for line in status.get("summary", []):
            print(line)
        return code

    # ---- S1: validate inputs and load snapshots ----------------------------------------------------------
    try:
        if source_times and mode == "live":
            raise ConfigError("source_times replays original observation times; it is allowed in seeded mode only")
        boards = load_boards(root)
        budgets = load_budgets(root)
        flt = check_filter(root)
        mstore = memory_store(root)
        baseline, base_rev, base_hash = mstore.read()
        baseline = baseline or schema.empty(namespace)
        if baseline["namespace"] != namespace:
            raise StoreError(f"memory namespace {baseline['namespace']!r} is not {namespace!r}")
        nstore = notes_store(root)
        ndoc, nrev, nhash = nstore.read()
        if ndoc and ndoc["namespace"] != namespace:
            raise StoreError(f"notes namespace {ndoc['namespace']!r} is not {namespace!r}")
        hstore = historical_store(root)
        hist_doc, _, hist_hash = hstore.read() if hstore.path.exists() else (None, 0, None)
    except (ConfigError, StoreError, KeyError, ValueError) as exc:
        return finish({"status": "run-fatal", "why": str(exc)}, 3)

    (run_dir / "baseline-memory.json").write_bytes(pretty_bytes(baseline))
    code_files = sorted(Path(__file__).resolve().parent.glob("*.py"))
    manifest = {
        "run_id": run_id, "mode": mode, "namespace": namespace, "started_utc": utc_now(),
        "boards": [f"greenhouse/{b}" for b in boards],
        "allow_list": {"host": HOST, "paths": ["/v1/boards/{board}/jobs?content=true", "/v1/boards/{board}/jobs/{id}"]},
        "budgets": budgets,
        "inputs": {f: file_hash(root / f) for f in ("config/boards.json", "config/budgets.json",
                                                     "config/filter.json", "FILTER.md")},
        "filter": flt,
        "baseline": {"revision": base_rev, "hash": base_hash, "snapshot": "baseline-memory.json",
                     "snapshot_doc_hash": doc_hash(baseline)},
        "notes_at_start": {"revision": nrev, "hash": nhash},
        "historical": {"path": HISTORICAL, "doc_hash": hist_hash} if hist_doc else None,
        "code_sha256": {p.name: file_hash(p) for p in code_files},
        "runtime_model_calls": 0,
        "source_times": dict(source_times or {}) or None,
    }
    write_json(run_dir / "manifest.json", manifest)

    # ---- S2: two watchers, one notes file ------------------------------------------------------------------
    kw = {}
    if clock:
        kw["clock"] = clock
    if sleep:
        kw["sleep"] = sleep
    coord = Coordinator(budgets, boards, run_dir, transport or live_transport, mode, **kw)
    coord.source_times = dict(source_times or {})  # SEEDED replays only: the original observation times
    coord.log({"event": "start", "run_id": run_id, "mode": mode, "baseline_revision": base_rev})
    results = {}

    def worker(board):
        try:
            got = collect(coord, board)
            sub = submit(nstore, namespace, board, got["board_note"], got["posting_notes"],
                         rebases=budgets["worker_rebases"], after_read=after_read, log=coord.log)
            results[board] = {"collected": got["board_note"]["status"], "notes": sub}
        except Exception as exc:  # a crashed watcher is recorded, never silently lost
            coord.log({"event": "watcher-error", "board": board, "error": f"{type(exc).__name__}: {exc}"})
            results[board] = {"collected": None, "notes": {"result": "watcher-error", "error": str(exc)}}

    threads = [threading.Thread(target=worker, args=(b,), name=f"watcher-{b}") for b in boards]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    # ---- S3: compare ---------------------------------------------------------------------------------------
    try:
        notes_doc, nrev2, nhash2 = nstore.read()
    except StoreError as exc:
        return finish({"status": "run-fatal", "why": f"notes unreadable after the watchers: {exc}"}, 3)
    (run_dir / "notes-snapshot.json").write_bytes(pretty_bytes(notes_doc))
    snap = json.loads((run_dir / "baseline-memory.json").read_text())
    if doc_hash(snap) != manifest["baseline"]["snapshot_doc_hash"]:
        return finish({"status": "run-fatal", "why": "baseline snapshot changed during the run"}, 3)
    compared = compare.build(run_dir, notes_doc, snap, boards, run_id, budgets["anomaly_drop_fraction"],
                             filter_config=root / "config/filter.json")
    for board, r in results.items():
        if r["notes"]["result"] != "committed":
            compared["boards"][f"greenhouse/{board}"].update(usable=False, why=["notes write gave up after a rebase"])
    write_json(run_dir / "claims.json", compared["claims"])
    write_json(run_dir / "decisions.json", compared["decisions"])
    write_json(run_dir / "proposed-diff.json", {"baseline_revision": base_rev, "boards": compared["boards"],
                                                 "diff": compared["diff"], "notes_revision": nrev2})

    # ---- S4: checks ----------------------------------------------------------------------------------------
    checks = {c["claim_id"]: chk.check_claim(c, run_dir, snap) for c in compared["claims"]}
    liveness = []
    for board, pid in chk.liveness_sample(compared["claims"], compared,          # F2: kept postings first
                                          limit=min(chk.REVIEW_LIMIT, budgets["liveness"]["initial"])):
        lv = chk.per_job(coord, board, pid, "liveness")
        liveness.append(lv)
        cid = f"{board}-{pid}-listed"
        if cid in checks:
            checks[cid].update(result=lv["result"], liveness=lv,
                               catches="a list response that still shows a posting the source no longer lists",
                               residual="same provider; a 200 means listed, not that anyone is hiring")
    absence, hist_summary = [], None
    gone = sorted(((int(k.rsplit("/", 1)[1]), k) for bk, d in compared["diff"].items() for k in d["not_observed"]))
    for _, key in gone[: budgets["historical"]["initial"]]:
        rec = snap["postings"][key]
        a = chk.per_job(coord, rec["board"], rec["id"], "historical")
        a.update(memory_label="this memory", memory_status=rec["status"],
                 seen_utc=(rec["last_observed"] or rec["first_observed"])["observed_utc"])
        absence.append(a)
    kl = compared["boards"].get("greenhouse/klaviyo", {})
    if hist_doc and kl.get("usable"):
        from . import rawread
        raw_ids = rawread.ids_in((run_dir / kl["source_raw"]).read_bytes())
        hist_ids = sorted((int(p["id"]) for p in hist_doc["postings"].values()))
        missing = [i for i in hist_ids if str(i) not in raw_ids]
        left = budgets["historical"]["initial"] - len(absence)
        for i in missing[: max(0, left)]:
            rec = hist_doc["postings"][f"greenhouse/klaviyo/{i}"]
            a = chk.per_job(coord, "klaviyo", str(i), "historical")
            a.update(memory_label="the historical memory", memory_status=rec["status"],
                     seen_utc=rec["first_observed"]["observed_utc"])
            absence.append(a)
        hist_summary = {"seen_utc": next(iter(hist_doc["postings"].values()))["first_observed"]["observed_utc"],
                        "remembered": len(hist_ids), "missing": len(missing),
                        "rechecked": len([a for a in absence if a["memory_label"] == "the historical memory"]),
                        "klaviyo_raw": kl["source_raw"]}
    write_json(run_dir / "checks.json", {"claims": checks, "_liveness": liveness, "_absence": absence,
                                         "_historical": hist_summary})
    write_json(run_dir / "evidence-results.json",
               {"by_kind_and_result": _tally(checks), "liveness": [(l["id"], l["result"]) for l in liveness],
                "absence": [(a["id"], a["memory_label"], a["result"]) for a in absence]})

    # ---- S5: render candidate ------------------------------------------------------------------------------
    usable = all(b["usable"] for b in compared["boards"].values())
    any_usable = any(b["usable"] for b in compared["boards"].values())
    refused = [e for e in _trace(run_dir) if e.get("event") == "budget-refused" and e.get("category") == "collection"]
    complete = usable and not refused
    text = render.report(manifest, compared, compared["claims"], checks, absence, hist_summary,
                         baseline_boards=snap["boards"])
    (run_dir / "report-candidate.md").write_text(text, encoding="utf-8")
    proposal = render.propose(snap, compared, manifest, liveness, absence)
    write_json(run_dir / "proposed-memory-candidate.json", proposal)

    # ---- S6: audit the rendered output ---------------------------------------------------------------------
    audit = run_audit(run_dir, text, proposal, hist_doc)
    write_json(run_dir / "final-audit.json", audit)
    summary = [f"  {bk}: usable={b['usable']} {'; '.join(b['why'])}" for bk, b in compared["boards"].items()]
    summary.append(f"  attempts {coord.total}/{budgets['max_attempts']}; audit passed={audit['passed']} "
                   f"({len(audit['failures'])} failures); run folder runs/{run_id}")
    status = {"status": None, "run_id": run_id, "mode": mode, "boards": compared["boards"],
              "watchers": results, "usage": coord.usage(), "audit_passed": audit["passed"], "summary": summary}
    if not audit["passed"]:
        status["status"] = "audit-failed"
        return finish(status, 4)
    if not any_usable:
        status["status"] = "partial-nothing-to-approve"
        return finish(status, 1)
    report_bytes = text.encode("utf-8")
    (run_dir / "report.md").write_bytes(report_bytes)
    write_json(run_dir / "proposed-memory.json", proposal)
    from .canon import bytes_hash
    write_json(run_dir / "hashes.json", {"report_sha256": bytes_hash(report_bytes), "proposal_hash": doc_hash(proposal),
                                         "baseline_revision": base_rev, "baseline_hash": base_hash})
    status["status"] = "awaiting-approval" if complete else "partial-awaiting-approval"
    return finish(status, 0 if complete else 1)


def _trace(run_dir: Path) -> list:
    p = run_dir / "trace.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def _tally(checks: dict) -> dict:
    out = {}
    for c in checks.values():
        out.setdefault(c["kind"], {}).setdefault(c["result"], 0)
        out[c["kind"]][c["result"]] += 1
    return out

#!/usr/bin/env python3
"""Job-Search Agent 5: the gate, the register and the supervised run. Python 3.9+ standard library only (ran on 3.9.6).

  python3 -I js5.py propose --mode live   --label <label>
  python3 -I js5.py propose --mode replay --label <label>     # saved JS4 day-2 data (2026-11-30), REPLAYED
  python3 -I js5.py decide  --proposal <P-id> --outcome approve|refuse|defer|escalate --approver "<name>"
                            [--confirm <12 hex>] [--reason "..."] [--to OGS|TA] --how "<verbatim words>" --recorded-by "<who typed the command>"
  python3 -I js5.py revoke  --decision <D-id> --by "<name>" --reason "..."
  python3 -I js5.py execute --decision <D-id> --label <label>
  python3 -I js5.py eval    --label <label>                   # the locked evaluation set (eval/EVAL_SET.json)
"""
from __future__ import annotations

import argparse
import glob
import gzip
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(1, str(ROOT))   # tests/ (the eval runs the gate tests by name); -I drops the script dir

from jsa import boards, net  # noqa: E402
from js5 import canon, evalset, execute as ex, fresh, gate, proposal as prop  # noqa: E402
from js5.policy import write_path  # noqa: E402

REPLAY_RUN = ROOT.parent / "js4-plan-evidence-memory/runs/2026-11-30T10-28-55Z-day2-live-p1"
REPLAY_LABEL = "REPLAYED from JS4 day-2 LIVE run 2026-11-30T10-28-55Z (saved board lists; liveness = presence on the cached list)"


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def load_cfg() -> dict:
    j = lambda p: json.loads((ROOT / p).read_text())
    return {"filter": j("config/filter.json"), "claim_rules": j("config/claim-rules.json"), "skip_rules": j("config/skip-rules.json")}


def new_run(label: str, now: datetime) -> tuple[str, Path]:
    run_id = f"{now.strftime('%Y-%m-%dT%H-%M-%SZ')}-{label}"
    d = write_path(ROOT, f"runs/{run_id}/x").parent
    d.mkdir(parents=True, exist_ok=False)
    return run_id, d


def cmd_propose(a) -> int:
    now = utcnow()
    cfg = load_cfg()
    run_id, run_dir = new_run(a.label, now)
    plan = json.loads((ROOT / "config/boards.json").read_text())["boards"]
    evaluated, infos, trace = [], [], []
    for b in plan:
        ats, slug = b["ats"], b["slug"]
        if a.mode == "live":
            url = boards.board_url(ats, slug, content=(ats == "greenhouse"))
            t0 = utcnow()
            status, body = net.fetch(url, 60)
            raw_name = f"{ats}__{slug}__{status}.json.gz"
            (run_dir / "raw").mkdir(exist_ok=True)
            with gzip.open(run_dir / "raw" / raw_name, "wb") as f:
                f.write(body)
            trace.append({"url": url, "http_status": status, "bytes": len(body), "fetched_at": gate.fmt_utc(t0),
                          "sha256": canon.sha256_bytes(body), "raw": f"raw/{raw_name}"})
        else:
            hits = glob.glob(str(REPLAY_RUN / "*" / "raw" / f"{ats}__{slug}__a1__*.json.gz"))
            if not hits:
                infos.append({"board": f"{ats}/{slug}", "http_status": None, "postings": None, "error": "not in the replayed run"})
                continue
            status = int(Path(hits[0]).name.split("__")[-1].split(".")[0])
            body = gzip.open(hits[0]).read()
            trace.append({"replayed": os.path.relpath(hits[0], ROOT), "http_status": status, "sha256": canon.sha256_bytes(body)})
        rows, info = prop.evaluate_board(ats, slug, status, body, "live", cfg)
        info["fetched_at"] = trace[-1].get("fetched_at", "2026-11-30T10:28:55Z (JS4 run id; REPLAYED)")
        evaluated += rows
        infos.append(info)
    with open(run_dir / "evaluated.jsonl", "w") as f:
        for e in evaluated:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    (run_dir / "trace.json").write_text(json.dumps(trace, indent=1) + "\n")
    label = REPLAY_LABEL if a.mode == "replay" else f"LIVE fetch {trace[0]['fetched_at']}"
    p = prop.build(evaluated, infos, data_label=label, created_at=now, scope_hashes=ex.scope_hashes(ROOT),
                   budget=cfg["skip_rules"]["budget_items_per_review"], run_id=run_id)
    pj = write_path(ROOT, f"proposals/{p['proposal_id']}.json")
    pj.parent.mkdir(exist_ok=True)
    pj.write_text(json.dumps(p, indent=1, ensure_ascii=False) + "\n")
    (pj.parent / f"{p['proposal_id']}.review.md").write_text(prop.review_md(p))
    c = p["counts"]
    print(f"[propose] {a.mode} run {run_id}\n[propose] {p['proposal_id']}  (the confirm code is on the review sheet only)")
    print(f"[propose] evaluated {c['evaluated']} skip {c['skip']} defer {c['defer']} escalate {c['escalate']} keep {c['keep']}"
          f" -> {len(p['items'])} for review, {len(p['queued'])} queued")
    print(f"[propose] review sheet: proposals/{p['proposal_id']}.review.md")
    return 0


def load_proposal(pid: str) -> dict:
    return json.loads((ROOT / "proposals" / f"{pid}.json").read_text())


def cmd_decide(a) -> int:
    p = load_proposal(a.proposal)
    if canon.fingerprint(p) != p["fingerprint"]:
        print("[decide] REFUSED: the stored proposal does not match its own fingerprint"); return 2
    d = gate.make_decision(proposal_id=p["proposal_id"], fingerprint=p["fingerprint"], outcome=a.outcome, approver=a.approver,
                           decided_at=utcnow(), confirm=a.confirm or "", how=a.how, reason=a.reason or "",
                           escalate_to=a.to, recorded_by=a.recorded_by)
    path = write_path(ROOT, f"decisions/{d['decision_id']}.json")
    path.parent.mkdir(exist_ok=True)
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    with os.fdopen(fd, "w") as f:
        json.dump(d, f, indent=1, ensure_ascii=False)
    print(f"[decide] {d['decision_id']}: {d['outcome']} by {d['approver']!r} (recorded; the gate checks it at execute)")
    return 0


def cmd_revoke(a) -> int:
    d = json.loads((ROOT / "decisions" / f"{a.decision}.json").read_text())
    path = write_path(ROOT, f"decisions/{a.decision}.revoked.json")
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    with os.fdopen(fd, "w") as f:
        json.dump({"decision_id": a.decision, "proposal_id": d["proposal_id"], "revoked_by": a.by, "authority": "owner (REGISTER.md §3)",
                   "reason": a.reason, "at": gate.fmt_utc(utcnow()), "in_flight": "none: a write happens only inside execute"}, f, indent=1)
    print(f"[revoke] {a.decision} revoked by {a.by!r}")
    return 0


def cmd_execute(a) -> int:
    now = utcnow()
    dpath = ROOT / "decisions" / f"{a.decision}.json"
    d = json.loads(dpath.read_text()) if dpath.exists() else None
    p = load_proposal(d["proposal_id"]) if d else load_proposal(a.proposal)
    run_id, run_dir = new_run(a.label, now)
    r = ex.execute(ROOT, d, p, now, net.fetch, run_dir)
    print(f"[execute] run {run_id}: {r['outcome'].upper()}")
    for why in r.get("reasons", []):
        print(f"  - {why}")
    for c in r.get("changes", [])[:40]:
        print(f"  changed {c['board']} {c['id']} {c['field']}: {str(c['approved'])[:60]} -> {str(c['now'])[:60]}")
    if len(r.get("changes", [])) > 40:
        print(f"  … {len(r['changes']) - 40} more in runs/{run_id}/execute.json")
    if r["outcome"] == "written":
        print(f"[execute] wrote {r['shortlist']}")
    return 0 if r["outcome"] == "written" else 3


def cmd_check(a) -> int:
    """Re-run the effect-boundary fresh check on a stored proposal WITHOUT a decision and WITHOUT any write
    (review finding 4: the F1 case re-run under the final gate). Reports which changes hit approved items."""
    now = utcnow()
    p = load_proposal(a.proposal)
    run_id, run_dir = new_run(a.label, now)
    now_p, changes, log = ex.fresh_proposal(ROOT, p, net.fetch)
    approved_ids = {(it["board"], it["id"]) for it in p["items"]}
    listed = p["items"] + p["queued"]
    unbound = [k for k in fresh.DATA_FIELDS if any(k not in it for it in listed)]   # fields this proposal never carried
    changes_old = [c for c in changes if c["field"] not in unbound]
    on_items = [c for c in changes_old if (c["board"], c["id"]) in approved_ids]
    res = {"at": gate.fmt_utc(now), "proposal_id": p["proposal_id"], "stored_fingerprint": p["fingerprint"],
           "fresh_fingerprint": canon.fingerprint(now_p), "would_bind": canon.fingerprint(now_p) == p["fingerprint"],
           "data_fields": list(fresh.DATA_FIELDS), "requests": log, "changes": changes,
           "fields_added_since_this_proposal": unbound,
           "changes_on_fields_this_proposal_bound": changes_old,
           "changes_on_approved_items": on_items, "write": "none (check only; no decision is read or consumed)"}
    (run_dir / "check.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
    print(f"[check] run {run_id}: fingerprint {'MATCHES' if res['would_bind'] else 'DIFFERS'}; "
          f"{len(changes_old)} changed fields it bound ({len(changes)} incl. fields added since: {unbound}), "
          f"{len(on_items)} on the {len(approved_ids)} approved items; {len(log)} requests")
    return 0


def cmd_eval(a) -> int:
    now = utcnow()
    run_id, run_dir = new_run(a.label, now)
    res = evalset.run(ROOT, load_cfg(), net.fetch, now, set_path=a.set)
    (run_dir / "eval-result.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
    (run_dir / "eval-report.md").write_text(evalset.report_md(res, run_id))
    print(evalset.report_md(res, run_id))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="js5.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("propose"); s.add_argument("--mode", choices=("live", "replay"), required=True); s.add_argument("--label", required=True)
    s = sub.add_parser("decide"); s.add_argument("--proposal", required=True)
    s.add_argument("--outcome", choices=gate.OUTCOMES, required=True); s.add_argument("--approver", required=True)
    s.add_argument("--confirm"); s.add_argument("--reason"); s.add_argument("--to", choices=gate.ESCALATE_TO)
    s.add_argument("--how", required=True); s.add_argument("--recorded-by", required=True)
    s = sub.add_parser("revoke"); s.add_argument("--decision", required=True); s.add_argument("--by", required=True); s.add_argument("--reason", required=True)
    s = sub.add_parser("execute"); s.add_argument("--decision", required=True); s.add_argument("--proposal"); s.add_argument("--label", required=True)
    s = sub.add_parser("check"); s.add_argument("--proposal", required=True); s.add_argument("--label", required=True)
    s = sub.add_parser("eval"); s.add_argument("--label", required=True); s.add_argument("--set", default="eval/EVAL_SET.json")
    a = ap.parse_args(argv)
    return {"propose": cmd_propose, "decide": cmd_decide, "revoke": cmd_revoke, "execute": cmd_execute, "check": cmd_check, "eval": cmd_eval}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())

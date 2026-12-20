"""SponsorScout command line. See README.md for the exact order of commands.

  python -m sponsorscout extract-lca
  python -m sponsorscout g0      --run RUN --persona fixtures/persona-jack-spencer.json
  python -m sponsorscout fetch   --run RUN --companies out/inputs/dev_companies.json
  python -m sponsorscout decide  --run RUN
  python -m sponsorscout verdict --run RUN [--heldout]
  python -m sponsorscout replay  --run RUN
  python -m sponsorscout approvals --run RUN      (read-only: every board's G1 status)
  python -m sponsorscout scan    [--run RUN]
"""
import argparse
import os
import sys
from pathlib import Path

from sponsorscout import gates, lca, llm, mask, stages, util
from sponsorscout.budget import StopRun
from sponsorscout.http import LiveTransport
from sponsorscout.run import Run

OUT = util.ROOT / "out"
EXIT = {"done": 0, "stopped-by-me": 0, "g0-stopped": 3, "permission-denied": 4, "budget-requests": 5,
        "budget-llm": 5, "budget-time": 5, "upstream-errors": 6, "canary-failed": 7, "evidence-mismatch": 8,
        "labels-missing": 9, "replay-mismatch": 10}


def _run(run_id) -> Run:
    if not run_id or "/" in run_id or "\\" in run_id or run_id.startswith("."):
        raise SystemExit(f"bad run id {run_id!r}")
    return Run(OUT / "runs" / run_id, OUT, util.Clock())


def cmd_extract(a):
    raw = util.ROOT / "data" / "raw"
    sources = [raw / n for n in lca.SOURCES]
    missing = [s.name for s in sources if not s.exists()]
    if missing:
        print(f"missing DOL file(s) in data/raw/: {missing} (download them in a browser; see data/PROVENANCE.md)")
        return 2
    m = lca.build_extract(sources, OUT / "extract" / "lca_extract.csv", OUT)
    print(f"extract: {m['rows']} rows, newest decision {m['newest_decision_date']}, sha256 {m['extract_sha256'][:16]}…")
    return 0


def cmd_g0(a):
    run = _run(a.run)
    try:
        return EXIT[gates.g0(run, a.persona, gates.TerminalIO(), util.Clock().now().date())]
    except StopRun as e:
        print(f"stopped: {e}")
        return EXIT[e.reason]


def cmd_fetch(a):
    run = _run(a.run)
    companies = util.read_json(a.companies)["companies"]
    known = util.read_json(a.known)["known"] if a.known else {}
    extract = OUT / "extract" / "lca_extract.csv"
    if not extract.exists():
        print("no LCA extract: run `python -m sponsorscout extract-lca` first")
        return 2
    rows = lca.load_rows(extract)
    idx = lca.index_by_name(rows)
    snap = {"newest_decision_date": lca.newest_date(rows), "extract_sha256": util.sha256_file(extract),
            "rows": {c["company_name"]: lca.rows_for(c["company_name"], idx) for c in companies}}
    canary = util.read_json(util.ROOT / "config" / "canary.json")
    reason = stages.stage_fetch(run, companies, known, snap, LiveTransport(), llm.live_runner, canary,
                                {"max_requests": a.max_requests})
    print(f"stage 1 stop: {reason}")
    return EXIT[reason]


def cmd_decide(a):
    reason = stages.stage_decide(_run(a.run), gates.TerminalIO())
    print(f"stage 2 stop: {reason}")
    return EXIT[reason]


def cmd_verdict(a):
    reason = stages.stage_verdict(_run(a.run), LiveTransport(), llm.live_runner,
                                  sec_user_agent=os.environ.get("SEC_USER_AGENT") or None, heldout=a.heldout)
    print(f"stage 3 stop: {reason}")
    return EXIT[reason]


def cmd_replay(a):
    rep = stages.replay(_run(a.run))
    print(f"replay {rep['run_id']}: {rep['reason']} ({rep['recomputed']} verdicts recomputed)")
    for p in rep["problems"][:20]:
        print(f"  - {p}")
    return EXIT[rep["reason"]]


def cmd_approvals(a):
    run = _run(a.run)
    if not run.exists("proposals.json"):
        print(f"run {run.run_id}: no proposals yet (stage 1 has not run)")
        return 2
    rows = gates.approvals_report(run)
    for r in rows:
        what = f"{r['status']:7} {r['decision'] or '-':7}"
        print(f"{what} {r['company']} | {r['board_url']}" + (f" | {r['why']}" if r["status"] == "INVALID" else ""))
    counts = {s: sum(r["status"] == s for r in rows) for s in ("valid", "INVALID", "pending")}
    print(f"{len(rows)} board(s): {counts['valid']} valid, {counts['INVALID']} invalid, {counts['pending']} pending")
    return 0


def cmd_scan(a):
    targets = [OUT / "state", OUT / "extract"]
    targets += [OUT / "runs" / a.run] if a.run else [p for p in (OUT / "runs").glob("*") if p.is_dir()]
    hits = mask.scan_paths([t for t in targets if t.exists()])
    for f, h in hits[:20]:
        print(f"contact-detail pattern in {f}: {h[:3]}…")
    print("scan: clean" if not hits else f"scan: {len(hits)} hit(s): build fails")
    return 0 if not hits else 1


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="sponsorscout")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("extract-lca").set_defaults(f=cmd_extract)
    p = sub.add_parser("g0"); p.add_argument("--run", required=True); p.add_argument("--persona", required=True)
    p.set_defaults(f=cmd_g0)
    p = sub.add_parser("fetch"); p.add_argument("--run", required=True); p.add_argument("--companies", required=True)
    p.add_argument("--known"); p.add_argument("--max-requests", type=int); p.set_defaults(f=cmd_fetch)
    p = sub.add_parser("decide"); p.add_argument("--run", required=True); p.set_defaults(f=cmd_decide)
    p = sub.add_parser("verdict"); p.add_argument("--run", required=True); p.add_argument("--heldout", action="store_true")
    p.set_defaults(f=cmd_verdict)
    p = sub.add_parser("replay"); p.add_argument("--run", required=True); p.set_defaults(f=cmd_replay)
    p = sub.add_parser("approvals"); p.add_argument("--run", required=True); p.set_defaults(f=cmd_approvals)
    p = sub.add_parser("scan"); p.add_argument("--run"); p.set_defaults(f=cmd_scan)
    a = ap.parse_args(argv)
    return a.f(a)


if __name__ == "__main__":
    sys.exit(main())

"""The actual offline run: gate + supervised run on the bundled data at the real clock (APPROVAL.md 8.4).

    python3 -m js5.offline_run [--liveness REL_PATH]

Production mode, real UTC clock (there is no --now option). Steps:
  1. load the bundled evidence (or a refreshed liveness file given with --liveness);
  2. run the gate; write output/runs/<stamp>/gate_records.jsonl, summary.json, REPORT.md;
  3. if the gate proposed anything, write output/runs/<stamp>/proposal.json (approver: the author);
  4. run the supervised run in production mode: it looks for approvals/<fingerprint>.json and
     appends one line to output/audit.jsonl. With no proposal it records defer, "no proposal file";
  5. write output/runs/<stamp>/trace.json (clock, commands, input and output hashes, audit line).

This is a real observation of what the code does with the Nov-30 evidence on the date it runs.
It never creates an approval record and makes no network request.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from js5 import evidence, gate
from js5 import supervised_run as sr

REPO = Path(__file__).resolve().parents[1]
RUNS = REPO / "output" / "runs"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def report_md(summary: dict, records: list[dict], proposal: dict | None, audit_line: dict, liveness_rel: str) -> str:
    c = summary["counts"]
    lines = [
        "# Offline run (real clock, production mode)", "",
        f"- Clock (real UTC): `{summary['clock']}`",
        f"- Evidence: `{liveness_rel}`, liveness run started `{summary['evidence_started_at']}`; "
        f"fresh: **{summary['evidence_fresh']}** (limit 72 h)",
        f"- Evaluated {summary['evaluated_count']}: propose {c['propose']}, skip {c['skip']}, "
        f"defer {c['defer']}, escalate {c['escalate']}",
        f"- Strict skip rate {summary['skip_rate_percent']}% ({summary['skip_rate_check']}, threshold 50%)",
        f"- Proposal: {'written, fingerprint `' + proposal['fingerprint'] + '`' if proposal else 'none (nothing proposed)'}",
        f"- Supervised run: **{audit_line['effective_outcome']}**, reason: {audit_line['reason']}; "
        f"written: {audit_line['written'] or 'nothing'}",
        f"- Warnings: {', '.join(summary['warnings']) or 'none'}", "",
        "Nothing here is an approval. A posting that is not skipped is not an eligibility claim.", "",
        "## Reasons", "", "| reason | count |", "|---|---|",
        *[f"| `{k}` | {v} |" for k, v in summary["reasons"].items()], "",
        "## Postings not skipped", "", "| board:id | title | outcome | reason | flags |", "|---|---|---|---|---|",
        *[f"| {r['board']}:{r['id']} | {r['title'].strip()} | {r['outcome']} | `{r['reason']}` | "
          f"{', '.join(r['flags']) or '-'} |" for r in records if r["outcome"] != "skip"], "",
    ]
    if not summary["evidence_fresh"]:
        lines += ["## Responsible deferral", "",
                  "The liveness evidence is older than 72 hours, so no posting can be proposed and no approval "
                  "can be valid. The question for the author: approve a live liveness refresh "
                  "(`python3 -m js5.refresh_liveness --live`, 47 GET requests to boards-api.greenhouse.io and "
                  "api.lever.co), then rerun `python3 -m js5.offline_run --liveness <refreshed file>`.", ""]
    return "\n".join(lines)


def run(*, liveness_rel: str = evidence.LIVENESS, root: Path = REPO, runs_dir: Path = RUNS,
        approvals_dir: Path = sr.PRODUCTION_APPROVALS, output_dir: Path = sr.PRODUCTION_OUTPUT,
        clock=sr.utc_now) -> Path:
    production = {Path(approvals_dir).resolve(), Path(output_dir).resolve()} & \
        {sr.PRODUCTION_APPROVALS.resolve(), sr.PRODUCTION_OUTPUT.resolve()}
    if production and clock is not sr.utc_now:
        raise ValueError("the production folders are only used with the real clock (R14)")
    now = clock()
    run_dir = Path(runs_dir) / now.replace("-", "").replace(":", "")
    if run_dir.exists():
        raise FileExistsError(f"{run_dir} exists")
    run_dir.mkdir(parents=True)
    snap = evidence.load_snapshot(root, liveness_rel)
    res = gate.run(snap, now, test_mode=False, spec_path=Path(root) / "APPROVAL.md")
    (run_dir / "gate_records.jsonl").write_text(
        "".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n" for r in res.records), encoding="utf-8")
    (run_dir / "summary.json").write_text(json.dumps(res.summary, indent=2) + "\n", encoding="utf-8")
    prop_path = run_dir / "proposal.json"
    if res.proposal:
        prop_path.write_text(json.dumps(res.proposal, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    sup = sr.run(prop_path, root=Path(root), approvals_dir=approvals_dir, output_dir=output_dir,
                 now=None if production else now,
                 test_mode=False, spec_path=Path(root) / "APPROVAL.md", label="offline_run")
    (run_dir / "REPORT.md").write_text(report_md(res.summary, res.records, res.proposal, sup["audit_line"],
                                                 liveness_rel), encoding="utf-8")
    trace = {
        "kind": "REAL OFFLINE RUN (production mode, real clock, bundled evidence); not a simulation",
        "clock": now, "command": "python3 -m js5.offline_run" + (
            f" --liveness {liveness_rel}" if liveness_rel != evidence.LIVENESS else ""),
        "spec_sha256": _sha(Path(root) / "APPROVAL.md"), "inputs": snap.files,
        "steps": [
            {"step": "gate", "evaluated": res.summary["evaluated_count"], "counts": res.summary["counts"],
             "proposal_fingerprint": res.proposal["fingerprint"] if res.proposal else None},
            {"step": "supervised_run", "approvals_dir": str(Path(approvals_dir).relative_to(root))
             if Path(approvals_dir).is_relative_to(root) else str(approvals_dir),
             "effective": sup["effective"], "reason": sup["reason"]},
        ],
        "audit_line": sup["audit_line"],
        "outputs": {p.name: _sha(p) for p in sorted(run_dir.iterdir())},
        "network_requests": 0, "approval_records_created": 0,
    }
    (run_dir / "trace.json").write_text(json.dumps(trace, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return run_dir


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python3 -m js5.offline_run")
    ap.add_argument("--liveness", default=evidence.LIVENESS, help="liveness file, relative to the repository")
    args = ap.parse_args(argv)
    d = run(liveness_rel=args.liveness)
    print((d / "REPORT.md").read_text(encoding="utf-8"))
    print(f"run folder: {d.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

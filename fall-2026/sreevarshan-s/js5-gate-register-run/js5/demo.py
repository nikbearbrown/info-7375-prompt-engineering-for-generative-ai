"""Labelled demonstrations with TEST approval records (APPROVAL.md 14 C12).

    python3 -m js5.demo [--stale-now T]

Every demo writes only under output/demo/<name>/ (its own proposal, approvals/, audit.jsonl,
shortlist and trace.json), never to approvals/, output/audit.jsonl or output/approved_shortlist.json.
All of them use test mode: approver TEST-FIXTURE-NOT-A-HUMAN, records with fixture: true. None
is a human approval, and none is an observation that the evidence is fresh today.

  seeded_valid_test_approval   SEEDED: the real Nov-30 files with a TEST clock 43 h after the
                               liveness run (fresh by construction). Proposal, TEST record, run: approve;
                               then the same run again: refused by rule 14 (replay).
  seeded_no_record             SEEDED: same proposal, no record: defer.
  fabricated_production_record_refused  R1 (C22): a hand-written production record, refused by rule 16
  stale_test_approval_refused  The same SEEDED proposal and TEST record, run at the real clock
                               (or --stale-now): the evidence is stale, so it is refused.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

from js5 import approval, evidence, gate
from js5 import supervised_run as sr

REPO = Path(__file__).resolve().parents[1]
DEMO = REPO / "output" / "demo"
SEEDED_BUILD = "2026-12-01T12:00:00Z"
SEEDED_APPROVE = "2026-12-01T12:30:00Z"
SEEDED_RUN = "2026-12-01T13:00:00Z"
LABEL = "TEST/SEEDED DEMO: synthetic TEST approval record and a seeded clock; not a human approval"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _dump(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _demo(name: str, *, proposal: dict, record: dict | None, runs: list[tuple[str, str]], base: Path,
          root: Path, description: str) -> dict:
    d = base / name
    if d.exists():
        shutil.rmtree(d)
    (d / "approvals").mkdir(parents=True)
    _dump(d / "proposal.json", proposal)
    if record is not None:
        _dump(d / "approvals" / f"{proposal['fingerprint']}.json", record)
    steps = []
    for now, label in runs:
        res = sr.run(d / "proposal.json", root=root, approvals_dir=d / "approvals", output_dir=d, now=now,
                     test_mode=True, spec_path=root / "APPROVAL.md", label=f"demo:{name}:{label}")
        steps.append({"run_clock": now, "label": label, "effective": res["effective"], "reason": res["reason"],
                      "failed_rules": res["audit_line"]["failed_rules"], "written": res["audit_line"]["written"]})
    trace = {"kind": LABEL, "name": name, "description": description,
             "command": "python3 -m js5.demo", "proposal_built_at": proposal["created_at"],
             "record_approved_at": record["approved_at"] if record else None,
             "fingerprint": proposal["fingerprint"], "steps": steps,
             "files": {str(p.relative_to(d)): _sha(p) for p in sorted(d.rglob("*")) if p.is_file()}}
    _dump(d / "trace.json", trace)
    (d / "README.md").write_text(
        f"# {name}\n\n**{LABEL}.**\n\n{description}\n\n"
        + "\n".join(f"- run at `{s['run_clock']}` ({s['label']}): **{s['effective']}**, {s['reason']}"
                    + (f"; wrote {', '.join(s['written'])}" if s["written"] else "") for s in steps)
        + "\n\nFiles: `proposal.json`, `approvals/`, `audit.jsonl`, `trace.json`"
        + (", `approved_shortlist.json`" if any(s["written"] for s in steps) else "") + ".\n", encoding="utf-8")
    return trace


def run(*, base: Path = DEMO, root: Path = REPO, stale_now: str | None = None) -> list[dict]:
    stale_now = stale_now or sr.utc_now()
    snap = evidence.load_snapshot(root)
    prop = gate.run(snap, SEEDED_BUILD, test_mode=True, spec_path=root / "APPROVAL.md").proposal
    rec = approval.make_test_record(prop, approved_at=SEEDED_APPROVE)
    seeded = (f"SEEDED: the bundled Nov-30 evidence with a TEST clock ({SEEDED_BUILD}, 43 h after the liveness "
              "run), so the evidence counts as fresh by construction. This is not an observation that the "
              "postings are open today.")
    return [
        _demo("seeded_valid_test_approval", proposal=prop, record=rec, root=root, base=base,
              runs=[(SEEDED_RUN, "first run"), (SEEDED_RUN, "same approval replayed")],
              description=seeded + " A TEST approval record acknowledges every flag; the first run writes the "
              "TEST shortlist, the replay is refused by rule 14."),
        _demo("seeded_no_record", proposal=prop, record=None, root=root, base=base,
              runs=[(SEEDED_RUN, "no record")], description=seeded + " No approval record exists: defer."),
        _demo("stale_test_approval_refused", proposal=prop, record=rec, root=root, base=base,
              runs=[(stale_now, "real clock")],
              description="The SEEDED proposal and TEST record above, run at the real clock when the demo was "
              f"generated ({stale_now}). The Nov-30 evidence is stale and the proposal expired, so the "
              "gate refuses it."),
    ]


def fabricated_record_demo(*, base: Path = DEMO, root: Path = REPO) -> dict:
    """R1 fail closed (APPROVAL.md C22): a production-shaped record written by hand, with every string
    'right', run in PRODUCTION mode against demo folders at the SEEDED clock. The fabricated record lives
    only in a temporary folder that is deleted afterwards: no file naming the author as approver is kept."""
    import tempfile
    name = "fabricated_production_record_refused"
    d = base / name
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    prop = gate.run(evidence.load_snapshot(root), SEEDED_BUILD, test_mode=False, spec_path=root / "APPROVAL.md").proposal
    _dump(d / "proposal.json", {**prop, "_comment": "SEEDED production-shaped proposal for the R1 demonstration; "
                                "never in output/runs, never approved"})
    with tempfile.TemporaryDirectory() as tmp:
        forged = approval.make_test_record(prop, approved_at=SEEDED_APPROVE)
        forged.pop("_comment")
        forged.update(reviewer=approval.REAL_APPROVER, recorded_by=approval.TTY_RECORDER, fixture=False)
        rec_path = Path(tmp) / f"{prop['fingerprint']}.json"
        rec_path.write_text(json.dumps(forged, indent=2), encoding="utf-8")
        rec_sha = _sha(rec_path)
        res = sr.run(d / "proposal.json", root=root, approvals_dir=Path(tmp), output_dir=d, now=SEEDED_RUN,
                     test_mode=False, spec_path=root / "APPROVAL.md", label=f"demo:{name}")
    line = res["audit_line"]
    trace = {"kind": "DEMONSTRATION of a FABRICATED production record (written by this script, not by any human); "
                     "SEEDED clock; not an approval and not human authentication",
             "name": name, "command": "python3 -m js5.demo", "fingerprint": prop["fingerprint"],
             "fabricated_record_sha256": rec_sha, "fabricated_record_kept": False,
             "mode": line["mode"], "effective": res["effective"], "failed_rules": line["failed_rules"],
             "rule_16": line["rules"].get("16", {}).get("detail"),
             "other_rules_passed": all(r["pass"] for n, r in line["rules"].items() if n != "16"),
             "written": line["written"], "shortlist_exists": (d / "approved_shortlist.json").exists()}
    _dump(d / "trace.json", trace)
    (d / "README.md").write_text(
        f"# {name}\n\n**DEMONSTRATION, SEEDED clock. The approval record was fabricated by `js5.demo` "
        "to show that it cannot authorize anything; it was held in a temporary folder and deleted.** "
        "This is not an approval, and rule 16 is a fail-closed refusal, not human authentication.\n\n"
        f"- Production mode, run at `{SEEDED_RUN}`: **{res['effective']}**, failed rules {line['failed_rules']}; "
        f"every other rule passed: {trace['other_rules_passed']}; written: {line['written'] or 'nothing'}; "
        f"shortlist created: {trace['shortlist_exists']}\n", encoding="utf-8")
    return trace


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python3 -m js5.demo")
    ap.add_argument("--stale-now", help="clock for the stale demo (default: real UTC clock)")
    args = ap.parse_args(argv)
    for t in run(stale_now=args.stale_now):
        print(t["name"], [(s["effective"], s["failed_rules"]) for s in t["steps"]])
    f = fabricated_record_demo()
    print(f["name"], f["effective"], f["failed_rules"], "written:", f["written"])
    return 0


if __name__ == "__main__":
    sys.exit(main())

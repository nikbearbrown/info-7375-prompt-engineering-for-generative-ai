"""Controlled failure trigger (CONTROLLED_FAILURE.md, APPROVAL.md 4.1, N19).

    python3 -m js5.controlled_failure [--out DIR]     default DIR: output/controlled_failure

TEST mode, SEEDED clocks, TEST approval records only. Writes only under DIR.
Steps and predictions are in CONTROLLED_FAILURE.md Part 1, written before this file.
"""
from __future__ import annotations

import copy
import hashlib
import json
import shutil
import contextlib
import io
import sys
from datetime import datetime, timezone
from pathlib import Path

from js5 import approval, check_fingerprint, evidence, gate
from js5 import supervised_run as sr

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "output" / "controlled_failure"
BUILD, APPROVE, RUN = "2026-12-01T12:00:00Z", "2026-12-01T12:30:00Z", "2026-12-01T13:00:00Z"
R_BUILD, R_APPROVE, R_RUN = "2026-12-01T13:30:00Z", "2026-12-01T13:45:00Z", "2026-12-01T14:00:00Z"
OLD_ID, NEW_ID = "8243617", "7983456"
LABEL = "TEST/SEEDED controlled failure: TEST approval records, seeded clocks; not a human approval"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _hashes(d: Path) -> dict:
    return {str(p.relative_to(d)): _sha(p) for p in sorted(Path(d).rglob("*")) if p.is_file()} if Path(d).exists() else {}


def _dump(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _checker(path: Path, expect: str) -> dict:
    """Run the independent checker's own CLI entry point on the saved file (it imports nothing from js5)."""
    so, se = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(so), contextlib.redirect_stderr(se):
        code = check_fingerprint.main([str(path), "--expect", expect])
    return {"command": f"python3 -m js5.check_fingerprint {path.parent.name}/{path.name} --expect {expect}",
            "exit": code, "stdout": so.getvalue().strip(), "stderr": se.getvalue().strip()}


def _outside(root: Path) -> dict:
    return {"inputs": _hashes(root / "inputs"), "approvals": _hashes(root / "approvals"),
            "output/audit.jsonl": _sha(root / "output/audit.jsonl") if (root / "output/audit.jsonl").is_file() else None,
            "output/approved_shortlist.json": _sha(root / "output/approved_shortlist.json")
            if (root / "output/approved_shortlist.json").is_file() else None}


def trigger(out: Path = OUT, root: Path = REPO) -> dict:
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    spec = root / "APPROVAL.md"
    outside_before = _outside(root)
    steps = []
    snap = evidence.load_snapshot(root)

    # 1. valid TEST proposal and TEST record
    orig = gate.run(snap, BUILD, test_mode=True, spec_path=spec).proposal
    fp = orig["fingerprint"]
    _dump(out / "original/proposal.json", orig)
    rec = approval.make_test_record(orig, approved_at=APPROVE)
    _dump(out / f"approvals/{fp}.json", rec)
    steps.append({"step": 1, "what": "built TEST proposal and TEST record", "clock": BUILD, "fingerprint": fp,
                  "postings": [f"{q['board']}:{q['id']}" for q in orig["postings"]]})
    # 2. validation only
    v0 = approval.validate(orig, rec, now=RUN, root=root, spec_path=spec, test_mode=True)
    steps.append({"step": 2, "what": "validated original with its record (no write)", "clock": RUN,
                  "effective": v0["effective"], "failed": v0["failed"]})
    # 3. change one posting id, same title, stored fingerprint kept
    changed = copy.deepcopy(orig)
    q = next(q for q in changed["postings"] if q["id"] == OLD_ID)
    q["id"] = NEW_ID
    _dump(out / "changed/proposal.json", changed)
    steps.append({"step": 3, "what": f"changed stripe:{OLD_ID} -> stripe:{NEW_ID}, title {q['title']!r} kept, "
                  "stored fingerprint kept", "stored_fingerprint": changed["fingerprint"]})
    # 4-6. reuse attempt
    run_dir = out / "run"
    before = _hashes(run_dir)
    res = sr.run(out / "changed/proposal.json", root=root, approvals_dir=out / "approvals", output_dir=run_dir,
                 now=RUN, test_mode=True, spec_path=spec, label="controlled_failure:reuse_attempt")
    after = _hashes(run_dir)
    line = res["audit_line"]
    steps.append({"step": 5, "what": "supervised run on the changed proposal with the original TEST record",
                  "clock": RUN, "effective": res["effective"], "failed_rules": line["failed_rules"],
                  "approval_record": Path(line["approval_record"]).name if line["approval_record"] else None,
                  "rule_details": {n: r["detail"] for n, r in line["rules"].items() if not r["pass"]},
                  "written": line["written"], "event": line["event"],
                  "stored_fingerprint": line["stored_fingerprint"],
                  "recomputed_fingerprint": line["recomputed_fingerprint"],
                  "run_dir_before": before, "run_dir_after": after})
    # 7. independent recomputation
    steps.append({"step": 7, "what": "independent recomputation (js5.check_fingerprint, no js5 imports)",
                  "original": _checker(out / "original/proposal.json", fp),
                  "changed": _checker(out / "changed/proposal.json", fp)})
    # 8. recovery
    new = gate.run(evidence.load_snapshot(root), R_BUILD, test_mode=True, spec_path=spec).proposal
    _dump(out / "recovery/proposal.json", new)
    rdir = out / "recovery"
    r1 = sr.run(rdir / "proposal.json", root=root, approvals_dir=rdir / "approvals", output_dir=rdir / "run",
                now=R_BUILD, test_mode=True, spec_path=spec, label="controlled_failure:recovery_no_record")
    # the old record is offered too, under its own name, to show it is not carried over
    _dump(rdir / f"approvals/{fp}.json", rec)
    r2 = sr.run(rdir / "proposal.json", root=root, approvals_dir=rdir / "approvals", output_dir=rdir / "run",
                now=R_APPROVE, test_mode=True, spec_path=spec, label="controlled_failure:recovery_old_record_present")
    (rdir / f"approvals/{fp}.json").unlink()
    _dump(rdir / f"approvals/{new['fingerprint']}.json", approval.make_test_record(new, approved_at=R_APPROVE))
    r3 = sr.run(rdir / "proposal.json", root=root, approvals_dir=rdir / "approvals", output_dir=rdir / "run",
                now=R_RUN, test_mode=True, spec_path=spec, label="controlled_failure:recovery_new_test_record")
    sl = json.loads((rdir / "run/approved_shortlist.json").read_text()) if (rdir / "run/approved_shortlist.json").is_file() else None
    steps.append({"step": 8, "what": "recovery: new TEST proposal, new review, new TEST record",
                  "new_fingerprint": new["fingerprint"], "created_at": new["created_at"],
                  "postings": [f"{q['board']}:{q['id']}" for q in new["postings"]],
                  "runs": [{"clock": t, "label": lab, "effective": r["effective"], "reason": r["reason"],
                            "failed_rules": r["audit_line"]["failed_rules"], "written": r["audit_line"]["written"]}
                           for t, lab, r in ((R_BUILD, "no record for the new fingerprint", r1),
                                             (R_APPROVE, "only the old record present", r2),
                                             (R_RUN, "new TEST record", r3))],
                  "shortlist_entries": len(sl["entries"]) if sl else 0,
                  "reviewed_by": "nobody: the recovery TEST record is a fixture; the author has not reviewed it"})
    outside_after = _outside(root)
    trace = {"kind": LABEL, "started_at_real_clock": started, "spec_sha256": _sha(spec),
             "command": "python3 -m js5.controlled_failure", "steps": steps,
             "outside_unchanged": outside_before == outside_after,
             "outside_before": outside_before, "outside_after": outside_after}
    _dump(out / "trace.json", trace)
    return trace


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python3 -m js5.controlled_failure")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)
    out = Path(args.out).resolve()
    if out != OUT.resolve() and out.is_relative_to(REPO) and not out.is_relative_to(REPO / "output"):
        print("--out must be output/controlled_failure or a folder outside the repository", file=sys.stderr)
        return 2
    t = trigger(out)
    s = {x["step"]: x for x in t["steps"]}
    print(json.dumps({"reuse_attempt": {k: s[5][k] for k in ("effective", "failed_rules", "written")},
                      "checker": {k: s[7][k]["exit"] for k in ("original", "changed")},
                      "recovery": [(r["effective"], r["failed_rules"]) for r in s[8]["runs"]],
                      "outside_unchanged": t["outside_unchanged"]}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

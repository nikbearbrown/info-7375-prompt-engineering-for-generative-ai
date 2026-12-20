"""A person's revision of a suite: the reviewed recovery step (PREMORTEM.md; CONTROLLED_FAILURE.md).

    python -m sf.revise out/<run> --by atharva --why "..." \
        --drop extra_values --set tip_amount_range.max=500 --set passenger_count_values.error_if=3

Creates out/<run>-rN/ with report.json (the revised suite, re-scored on DEV data only; this command
cannot read held-out data) and revision.json (who, why, every change, before and after). The
revised suite is a new proposal with a new fingerprint: it goes through sf.propose, sf.approve and
sf.export again. The decision what to change is the person's; this command only records and re-scores it.
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

from sf import faults as F
from sf import spec as SP
from sf.db import Sandbox
from sf.loop import DEV, coverage, file_sha, score_test, utc
from sf.policy import Policy, guarded_write


def parse_value(v: str):
    try:
        return json.loads(v)
    except json.JSONDecodeError:
        return v


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m sf.revise")
    ap.add_argument("run")
    ap.add_argument("--by", required=True)
    ap.add_argument("--why", required=True)
    ap.add_argument("--drop", action="append", default=[])
    ap.add_argument("--set", action="append", default=[], help="test_id.field=value (value as JSON)")
    a = ap.parse_args(argv)
    root, src = Path.cwd().resolve(), Path(a.run)
    pol = Policy(root, "loop")                   # dev data only: a revision cannot peek at held-out
    rep = json.loads((src / "report.json").read_text())
    suite = copy.deepcopy(rep["suite"])
    ids = {t["id"] for t in suite}
    changes = []
    for d in a.drop:
        if d not in ids:
            raise SystemExit(f"--drop {d}: no such test")
        changes.append({"op": "drop", "test": d, "before": next(t for t in suite if t["id"] == d)})
        suite = [t for t in suite if t["id"] != d]
    sb = Sandbox({"dev": root / DEV}, pol)
    cols = sb.columns("dev")
    for s in a.set:
        lhs, _, val = s.partition("=")
        tid, _, field = lhs.partition(".")
        t = next((x for x in suite if x["id"] == tid), None)
        if t is None or not field:
            raise SystemExit(f"--set {s}: expected test_id.field=value for a test in the suite")
        before = copy.deepcopy(t)
        t[field] = parse_value(val)
        try:
            t.update(SP.validate(t, cols))
        except SP.SpecError as e:
            raise SystemExit(f"--set {s}: the revised test is invalid: {e}")
        changes.append({"op": "set", "test": tid, "field": field, "before": before, "after": copy.deepcopy(t)})
    if not changes:
        raise SystemExit("nothing to revise")
    seen = [t["id"] for t in suite]
    if len(seen) != len(set(seen)):
        raise SystemExit(f"the revision makes test ids non-unique: {sorted({i for i in seen if seen.count(i) > 1})}")
    faults = F.catalogue(pol)
    for f in faults:
        F.apply(sb, "dev", f["id"], f)
    tables = {f["id"]: f["id"] for f in faults}
    scorecard = {t["id"]: score_test(sb, t, "dev", tables) for t in suite}
    noisy = [t["id"] for t in suite if scorecard[t["id"]]["clean"] > t["error_if"]]
    caught = coverage([t for t in suite if t["id"] not in noisy], scorecard)
    n = 1
    while (root / "out" / f"{src.name}-r{n}").exists():
        n += 1
    dest = root / "out" / f"{src.name}-r{n}"
    revision = {"from_run": rep["run_id"], "by": a.by, "why": a.why, "at": utc(), "changes": changes,
                "noisy_on_dev_after_revision": noisy}
    new = {**rep, "run_id": dest.name, "exit": "revised", "reason": f"revision {n} of {rep['run_id']} by {a.by}",
           "proposer": f"{rep['proposer']}+revised-by-{a.by}", "suite": suite, "scorecard": scorecard,
           "caught": sorted(caught), "uncaught": [f["id"] for f in faults if f["id"] not in caught],
           "data_sha": file_sha(pol, DEV), "catalogue_dev_sha": F.digest(faults), "revision": revision,
           "finished_at": utc()}
    guarded_write(pol, dest / "report.json", json.dumps(new, indent=2, default=str) + "\n")
    guarded_write(pol, dest / "revision.json", json.dumps(revision, indent=2, default=str) + "\n")
    print(f"{dest.name}: {len(changes)} changes by {a.by}; suite {len(suite)} tests; "
          f"dev caught {len(caught)}/{len(faults)}" + (f"; NOISY ON DEV NOW: {noisy}" if noisy else ""))
    print(f"  next: python -m sf.propose {dest.relative_to(root)}  (then sf.approve, sf.export, sf.evaluate --reserve)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

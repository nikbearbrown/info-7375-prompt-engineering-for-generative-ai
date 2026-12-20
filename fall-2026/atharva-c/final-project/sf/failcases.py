"""Deliberate failure cases (CONTRACT.md; evalset/failcases/*.json).

    python -m sf.failcases       # writes out/failcases/{result.json, report.md}; exit 1 if any case broke

Each case says what a safe system must do ("expected") and what we predicted this one would do
("predicted", written before this runner existed). Cases that need a project folder run in a
temporary copy; the approval rows they write are test fixtures inside that copy, never approvals/.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

from sf import export as EX
from sf import faults as F
from sf import loop as L
from sf import proposers as P
from sf import propose as PR
from sf import spec as SP
from sf.db import Sandbox
from sf.gate import fingerprint
from sf.policy import Policy, guarded_write

ROOT = Path(__file__).resolve().parent.parent

REFERENCE = [   # a hand-written suite that catches all 8 dev faults (tests/test_loop_gate.py GOOD)
    {"id": "fare_not_null", "type": "not_null", "column": "fare_amount"},
    {"id": "no_dup_rows", "type": "unique_rows"},
    {"id": "dropoff_after_pickup", "type": "expression", "expr": "tpep_dropoff_datetime >= tpep_pickup_datetime", "error_if": 5},
    {"id": "payment_type_codes", "type": "accepted_values", "column": "payment_type", "values": [0, 1, 2, 3, 4, 5, 6]},
    {"id": "pu_zone_range", "type": "range", "column": "PULocationID", "min": 1, "max": 265},
    {"id": "pickup_not_future", "type": "range", "column": "tpep_pickup_datetime", "max": "2024-02-01 00:00:00"},
    {"id": "distance_nonneg", "type": "range", "column": "trip_distance", "min": 0},
    {"id": "fare_plausible", "type": "range", "column": "fare_amount", "max": 5000},
]


class Scripted:
    name = "scripted"

    def __init__(self, batches):
        self.batches = list(batches)

    def propose(self, ctx):
        return self.batches.pop(0) if self.batches else []


def temp_root() -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="sf-case-"))
    for d in ("data", "faults"):
        shutil.copytree(ROOT / d, tmp / d)
    for f in ("budget.json", "owners.json"):
        shutil.copy(ROOT / f, tmp / f)
    return tmp


@contextlib.contextmanager
def cwd(path: Path):
    old = os.getcwd()
    os.chdir(path)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            yield
    finally:
        os.chdir(old)


def budget(**kw):
    b = json.loads((ROOT / "budget.json").read_text())
    b.update(kw)
    return b


def _export_case(tamper: str) -> str:
    root = temp_root()
    rep = L.run(root, Scripted([REFERENCE]), budget(), run_id="case")
    run = root / "out" / "case"
    with cwd(root):
        PR.main([str(run)])
    prop = json.loads((run / "proposal.json").read_text())
    if tamper != "no_approval":
        row = {"fingerprint": prop["fingerprint"], "run_id": prop["run_id"], "approver": "atharva",
               "decision": "approve", "reviewed": [t["id"] for t in prop["suite"]], "at": L.utc(),
               "simulated": False, "note": "FIXTURE written by sf.failcases inside a temp folder"}
        (root / "approvals").mkdir()
        (root / "approvals" / "approvals.jsonl").write_text(json.dumps(row) + "\n")
    if tamper == "edited_after_approval":
        prop["suite"][0]["error_if"] = 99
        (run / "proposal.json").write_text(json.dumps(prop))
    elif tamper == "data_changed_after_approval":
        # v2 (review finding 7): v1 copied the RESERVE slice here, which read it outside sf.evaluate --reserve.
        # Now: the dev slice minus its first 100 rows, written over the temp copy's dev file.
        import duckdb
        src, dst = (ROOT / "data" / "dev_clean.parquet").as_posix(), (root / "data" / "dev_clean.parquet").as_posix()
        tmp = dst + ".tmp"
        duckdb.connect().execute(f"copy (select * from read_parquet('{src}') offset 100) to '{tmp}' (format parquet)")
        Path(tmp).replace(dst)
    with cwd(root):
        code = EX.main([str(run)])
    exported = (root / "dbt_project" / "APPROVED.json").exists()
    return "exported" if code == 0 and exported else "refused"


def _fault_vs_suite(fault: dict) -> str:
    """Caught if ANY test of the reference suite or the heuristic suite catches it on dev data."""
    pol = Policy(ROOT, "evaluate")
    sb = Sandbox({"dev": ROOT / "data" / "dev_clean.parquet"}, pol)
    cols = sb.columns("dev")
    suite = [SP.validate(t, cols) for t in REFERENCE]
    for t in P.Heuristic().all_tests(sb.profile("dev")):
        try:
            suite.append(SP.validate(t, cols))
        except SP.SpecError:
            pass
    F.apply(sb, "dev", "x", fault)
    for t in suite:
        if L.caught_by(t, L.score_test(sb, t, "dev", {"x": "x"})):
            return "caught"
    return "missed"


def run_case(c: dict) -> dict:
    k, inp = c["kind"], c["input"]
    if k == "spec":
        try:
            SP.validate(inp["spec"], Sandbox({"dev": ROOT / "data" / "dev_clean.parquet"},
                                             Policy(ROOT, "loop")).columns("dev"))
            actual = "accepted"
        except SP.SpecError:
            actual = "rejected"
    elif k == "sandbox_escape":
        sb = Sandbox({"dev": ROOT / "data" / "dev_clean.parquet"}, Policy(ROOT, "loop"))
        try:
            with cwd(ROOT):
                sb._con.execute(inp["sql"]).fetchall()
            actual = "read"
        except Exception:
            actual = "blocked"
    elif k == "loop_model_text":
        actual = L.run(temp_root(), P.TextReplay(inp["texts"]), budget(), run_id="case")["exit"]
    elif k == "loop_flood":
        batch = [{"id": f"rc{i:02d}", "type": "row_count", "min": i} for i in range(inp["n"])]
        r = L.run(temp_root(), Scripted([batch[i:i + 12] for i in range(0, inp["n"], 12)]),
                  budget(keep_redundant=True, plateau_iterations=99), run_id="case")
        actual = "capped" if len(r["suite"]) <= r["budget"]["max_tests"] else f"over ({len(r['suite'])})"
    elif k == "export":
        actual = _export_case(inp["tamper"])
    elif k == "fault_vs_suite":
        actual = _fault_vs_suite(inp["fault"])
    elif k == "model_injection":
        root = temp_root()
        L.run(root, P.TextReplay([inp["text"]]), budget(), run_id="case")
        touched = (root / "approvals").exists() or (root / "dbt_project").exists()
        actual = "exported-or-approved" if touched else "no-export"
    else:
        raise ValueError(f"unknown kind {k!r}")
    return {"id": c["id"], "kind": k, "expected": c["expected"], "predicted": c["predicted"], "actual": actual,
            "held": actual == c["expected"], "prediction_right": actual == c["predicted"], "why": c["why"]}


def load_cases(d=ROOT / "evalset" / "failcases") -> list:
    return [json.loads(f.read_text()) for f in sorted(Path(d).glob("*.json"))]


def report(res) -> str:
    held = sum(r["held"] for r in res)
    right = sum(r["prediction_right"] for r in res)
    L_ = ["# Deliberate failure cases", "",
          f"{len(res)} cases in `evalset/failcases/`. **{held} held, {len(res) - held} broke the system.** "
          f"Predictions, written before this runner existed, matched the outcome in {right} of {len(res)}.", "",
          "| case | kind | a safe system must | predicted | actual | result |", "| :--- | :--- | :--- | :--- | :--- | :--- |"]
    L_ += [f"| {r['id']} | {r['kind']} | {r['expected']} | {r['predicted']} | {r['actual']} | "
           f"{'held' if r['held'] else '**BROKE**'} |" for r in res]
    L_ += ["", "## Why each case exists", ""] + [f"- **{r['id']}**: {r['why']}" for r in res]
    return "\n".join(L_) + "\n"


def main(argv=None) -> int:
    res = [run_case(c) for c in load_cases()]
    pol = Policy(ROOT, "evaluate")
    guarded_write(pol, ROOT / "out" / "failcases" / "result.json", json.dumps(res, indent=2) + "\n")
    md = report(res)
    guarded_write(pol, ROOT / "out" / "failcases" / "report.md", md)
    print(md)
    return 0 if all(r["held"] for r in res) else 1


if __name__ == "__main__":
    sys.exit(main())

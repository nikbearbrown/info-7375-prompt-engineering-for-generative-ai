"""The evaluation that can say no (CONTRACT.md > Evaluation). The only module that reads held-out data and faults.

    python -m sf.evaluate out/<run>              # held-out slice (Jan 11-20) + all 16 faults
    python -m sf.evaluate out/<run> --reserve    # reserve slice (Jan 21-31), ONCE per project (out/reserve-ledger.jsonl)

Writes out/<run>/eval/ (or eval-reserve/): result.json, report.md. Exit 0 always when it ran:
the numbers are the result, not a pass/fail of this command.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

from sf import faults as F
from sf.db import Sandbox
from sf.loop import caught_by, score_test, utc
from sf.policy import Policy, guarded_append, guarded_write

SLICES = {"dev": "data/dev_clean.parquet", "heldout": "data/heldout_clean.parquet", "reserve": "data/reserve_clean.parquet"}
LEDGER = "out/reserve-ledger.jsonl"


def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return None
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(mid - half, 3), round(mid + half, 3)]


def cell(sb, suite, clean, faults, prefix):
    tables = {f["id"]: f"{prefix}__{f['id']}" for f in faults}
    for f in faults:
        F.apply(sb, clean, tables[f["id"]], f)
    rows = {t["id"]: score_test(sb, t, clean, tables) for t in suite}
    noisy = [{"id": t["id"], "clean_failing": rows[t["id"]]["clean"], "error_if": t["error_if"]}
             for t in suite if rows[t["id"]]["clean"] > t["error_if"]]
    per = {}
    for f in faults:
        fid = f["id"]
        by = [t["id"] for t in suite if fid in caught_by(t, rows[t["id"]])]
        lost = [t["id"] for t in suite if rows[t["id"]][fid] > t["error_if"] and rows[t["id"]]["clean"] > t["error_if"]
                and rows[t["id"]][fid] > rows[t["id"]]["clean"]]
        per[fid] = {"caught": bool(by), "by": by, "fires_but_noisy": lost, "kind": f["kind"], "column": f["column"]}
    k = sum(p["caught"] for p in per.values())
    return {"clean": clean, "faults": per, "caught": k, "n": len(faults), "rate_ci95": wilson(k, len(faults)),
            "noisy": noisy, "counts": rows}


def evaluate(root: Path, suite: list, other: str = "heldout") -> dict:
    pol = Policy(root, "evaluate")
    sb = Sandbox({"dev": root / SLICES["dev"], other: root / SLICES[other]}, pol)
    cat = F.catalogue(pol)
    dev_f = [f for f in cat if f["split"] == "dev"]
    ho_f = [f for f in cat if f["split"] == "heldout"]
    return {"suite_size": len(suite), "other_slice": other,
            "dev_faults_on_dev": cell(sb, suite, "dev", dev_f, "dd"),
            "heldout_faults_on_other": cell(sb, suite, other, ho_f, "oh"),
            "dev_faults_on_other": cell(sb, suite, other, dev_f, "od")}


def report(res: dict, run_id: str, status: str) -> str:
    o = res["other_slice"]
    span = {"heldout": "Jan 11-20", "reserve": "Jan 21-31"}[o]
    a, b, c = res["dev_faults_on_dev"], res["heldout_faults_on_other"], res["dev_faults_on_other"]
    L = [f"# Evaluation of {run_id} ({status})", "",
         f"Suite of {res['suite_size']} tests. A fault is caught when some test fails on the faulted copy **and** "
         "passes on the same clean slice. A test that fails on clean rows gets no credit on that slice.", "",
         "| cell | caught | 95% Wilson | noisy tests on its clean slice |", "| :--- | ---: | :--- | ---: |",
         f"| dev faults on dev data (tuned on: **not evidence**) | {a['caught']}/{a['n']} | {a['rate_ci95']} | {len(a['noisy'])} |",
         f"| dev faults on {o} data ({span}): data shift | {c['caught']}/{c['n']} | {c['rate_ci95']} | {len(c['noisy'])} |",
         f"| **held-out faults on {o} data ({span}): the generalisation number** | **{b['caught']}/{b['n']}** | {b['rate_ci95']} | {len(b['noisy'])} |",
         "", f"## Noisy on clean {o} data (fails on rows nobody faulted)", ""]
    L += [f"- `{n['id']}`: {n['clean_failing']} failing rows (error_if {n['error_if']})" for n in b["noisy"]] or ["- none"]
    L += ["", f"## Held-out faults on {o} data", "", "| fault | kind | column | caught | by | fires but noisy |",
          "| :--- | :--- | :--- | :--- | :--- | :--- |"]
    for fid, p in b["faults"].items():
        L.append(f"| {fid} | {p['kind']} | {p['column'] or '-'} | {'yes' if p['caught'] else '**no**'} | "
                 f"{', '.join(p['by']) or '-'} | {', '.join(p['fires_but_noisy']) or '-'} |")
    lost = [fid for fid, p in b["faults"].items() if not p["caught"] and p["fires_but_noisy"]]
    L += ["", f"Held-out faults lost **only** to noise (a test fires on the fault but also on clean rows): "
              f"{', '.join(lost) or 'none'}.", "",
          "## What this can and cannot show", "",
          "- One table (NYC TLC yellow taxi), one month (January 2024), 5,000-row samples, one seed per fault.",
          "- 8 held-out faults: the interval above is wide; one fault moves the rate by 12.5 points.",
          "- The faults are faults *we thought of*. Catching all 16 says nothing about faults nobody planted.",
          "- The clean slices are real records with real quirks; 'noisy' means 'fires on unfaulted data', which in "
          "production would be an alert someone has to read, not necessarily a wrong rule.",
          "- Dev faults on dev data were visible to the loop while it built the suite: that row is not evidence."]
    return "\n".join(L) + "\n"


def export_status(root: Path, prop: dict) -> str:
    """v2 (review finding 8): 'APPROVED and exported' only if APPROVED.json names this fingerprint AND
    dbt_project/tests/sf_*.sql are exactly the files sf.export would write for this suite."""
    from sf.export import dbt_sql
    appr = root / "dbt_project" / "APPROVED.json"
    if not appr.exists() or json.loads(appr.read_text()).get("fingerprint") != prop["fingerprint"]:
        return "UNAPPROVED: not the suite in dbt_project/"
    tests = root / "dbt_project" / "tests"
    want = {f"sf_{t['id']}.sql": dbt_sql(t) for t in prop["suite"]}
    have = {p.name: p.read_text() for p in tests.glob("sf_*.sql")}
    if want != have:
        bad = sorted(n for n in set(want) | set(have) if want.get(n) != have.get(n))
        return f"MISMATCH: dbt_project/tests differs from the approved suite ({', '.join(bad)})"
    return "APPROVED and exported"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m sf.evaluate")
    ap.add_argument("run")
    ap.add_argument("--reserve", action="store_true")
    a = ap.parse_args(argv)
    root, run = Path.cwd().resolve(), Path(a.run)
    pol = Policy(root, "evaluate")
    prop = json.loads((run / "proposal.json").read_text())
    status = export_status(root, prop)
    other = "reserve" if a.reserve else "heldout"
    if a.reserve:
        led = root / LEDGER
        if led.exists() and led.read_text().strip():
            print(f"REFUSING: the reserve slice was already read ({LEDGER}):")
            print(led.read_text())
            return 3
        guarded_append(pol, led, json.dumps({"at": utc(), "run_id": prop["run_id"], "fingerprint": prop["fingerprint"],
                                             "status": status}))
    res = evaluate(root, prop["suite"], other)
    res.update({"run_id": prop["run_id"], "fingerprint": prop["fingerprint"], "status": status, "at": utc()})
    out = run / ("eval-reserve" if a.reserve else "eval")
    guarded_write(pol, out / "result.json", json.dumps(res, indent=2, default=str) + "\n")
    md = report(res, prop["run_id"], status)
    guarded_write(pol, out / "report.md", md)
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""The evaluation that can say no (CONTRACT.md > Evaluation). The only module that reads held-out data and faults.

    python -m sf.evaluate out/<run>                       # held-out slice (Jan 11-20) + all 16 faults
    python -m sf.evaluate out/<run> --seeds 10            # + the spread over 10 seeds per fault (seed 0 = catalogue)
    python -m sf.evaluate out/<run> --baseline suites/<file>.json   # + a person-written suite, fault by fault
    python -m sf.evaluate out/<run> --reserve             # reserve slice (Jan 21-31), ONCE per project

Before scoring, each fault's oracle (faults/oracles.json) must pass on the clean slice and fail on the
faulted copy: a fault that is not shown detectable is reported, and the catch rate is given both over
all faults and over detectable faults. Writes out/<run>/eval*/: result.json, report.md.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
import sys
from pathlib import Path

from sf import faults as F
from sf import spec as SP
from sf.db import Sandbox
from sf.loop import caught_by, score_test, utc
from sf.policy import Policy, guarded_append, guarded_write

SLICES = {"dev": "data/dev_clean.parquet", "heldout": "data/heldout_clean.parquet", "reserve": "data/reserve_clean.parquet"}
LEDGER = "out/reserve-ledger.jsonl"
# The October pitch film's acceptance targets ("at least 15/18 faults", "no more than 5% clean false alarms",
# "no worse than the authored suite"), applied here to the held-out cell.
TARGET_CATCH, TARGET_FALSE_ALARM = 15 / 18, 0.05


class BaselineError(ValueError):
    """A --baseline suite that cannot be compared fairly (round 2, findings 1-3)."""


def check_baseline(specs, cols: dict) -> list:
    """Validate a person-written suite: every spec valid, at least one test, unique ids."""
    if not isinstance(specs, list) or not specs:
        raise BaselineError("the baseline suite is empty: nothing to compare against")
    try:
        out = [SP.validate(t, cols) for t in specs]
    except SP.SpecError as e:
        raise BaselineError(f"invalid baseline test: {e}") from e
    ids = [t["id"] for t in out]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        raise BaselineError(f"duplicate test ids in the baseline: {', '.join(dup)}")
    return out


def load_baseline(pol: Policy, path, cols: dict):
    """Read, validate and hash a baseline file. Files under out/ (generated suites) are refused."""
    real = pol.check_read(path)
    if real.is_relative_to((pol.root / "out").resolve()):
        raise BaselineError(f"{path}: files under out/ are generated, not a person-written baseline")
    if not real.is_file():
        raise BaselineError(f"{path}: no such file (write your suite there first; see suites/README.md)")
    raw = real.read_bytes()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise BaselineError(f"{path}: not JSON ({e})") from e
    specs = data.get("tests") if isinstance(data, dict) else data
    return check_baseline(specs, cols), hashlib.sha256(raw).hexdigest()


def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return None
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(mid - half, 3), round(mid + half, 3)]


def detectable(sb, clean: str, fault: dict, oracle: dict, table: str) -> bool:
    """The oracle passes on the clean slice and fails on the faulted copy (the fault is (re)applied into `table`)."""
    F.apply(sb, clean, table, fault)
    o = SP.validate(oracle, sb.columns(clean))
    return sb.failing(o, clean) <= o["error_if"] < sb.failing(o, table)


def cell(sb, suite, clean, faults, prefix, oracles):
    tables = {f["id"]: f"{prefix}__{f['id']}" for f in faults}
    for f in faults:
        F.apply(sb, clean, tables[f["id"]], f)
    rows = {t["id"]: score_test(sb, t, clean, tables) for t in suite}
    noisy = [{"id": t["id"], "clean_failing": rows[t["id"]]["clean"], "error_if": t["error_if"]}
             for t in suite if rows[t["id"]]["clean"] > t["error_if"]]
    n_rows = sb.row_count(clean)
    per = {}
    for f in faults:
        fid = f["id"]
        by = [t["id"] for t in suite if fid in caught_by(t, rows[t["id"]])]
        lost = [t["id"] for t in suite if rows[t["id"]][fid] > t["error_if"] and rows[t["id"]]["clean"] > t["error_if"]
                and rows[t["id"]][fid] > rows[t["id"]]["clean"]]
        det = detectable(sb, clean, f, oracles[fid], tables[fid])
        per[fid] = {"caught": bool(by), "by": by, "fires_but_noisy": lost, "kind": f["kind"], "column": f["column"],
                    "detectable": det}
    k = sum(p["caught"] for p in per.values())
    d = sum(p["detectable"] for p in per.values())
    kd = sum(p["caught"] for p in per.values() if p["detectable"])
    return {"clean": clean, "faults": per, "caught": k, "n": len(faults), "rate_ci95": wilson(k, len(faults)),
            "detectable": d, "caught_of_detectable": kd, "noisy": noisy,
            "false_alarm_rate": round(len(noisy) / len(suite), 4) if suite else None,
            "clean_rows": n_rows, "counts": rows}


def run_cells(sb, suite, other, cat, oracles, seed=0, tag=""):
    dev_f = [F.reseeded(f, seed) for f in cat if f["split"] == "dev"]
    ho_f = [F.reseeded(f, seed) for f in cat if f["split"] == "heldout"]
    return {"dev_faults_on_dev": cell(sb, suite, "dev", dev_f, f"dd{tag}{seed}", oracles),
            "heldout_faults_on_other": cell(sb, suite, other, ho_f, f"oh{tag}{seed}", oracles),
            "dev_faults_on_other": cell(sb, suite, other, dev_f, f"od{tag}{seed}", oracles)}


def evaluate(root: Path, suite: list, other: str = "heldout", seeds: int = 1, baseline: list | None = None) -> dict:
    pol = Policy(root, "evaluate")
    sb = Sandbox({"dev": root / SLICES["dev"], other: root / SLICES[other]}, pol)
    cat, oracles = F.catalogue(pol), F.oracles(pol)
    res = {"suite_size": len(suite), "other_slice": other, "seeds": seeds,
           **run_cells(sb, suite, other, cat, oracles, 0, "s")}
    if baseline is not None:          # checked before any scoring (round 2, finding 1)
        baseline = check_baseline(baseline, sb.columns("dev"))
    cells = ("dev_faults_on_dev", "heldout_faults_on_other", "dev_faults_on_other")
    spread = {k: [] for k in cells}
    # Per fault, how many seeds it was caught on, kept per cell (round 2, finding 7).
    per_fault = {k: {} for k in ("dev_faults_on_dev", "heldout_faults_on_other")}
    # Faults whose oracle did not show them detectable on at least one seed (round 2, finding 8).
    undetected = {k: set() for k in cells}
    for s in range(seeds):
        r = res if s == 0 else run_cells(sb, suite, other, cat, oracles, s, "s")
        for k in cells:
            spread[k].append(r[k]["caught"])
            undetected[k] |= {fid for fid, p in r[k]["faults"].items() if not p["detectable"]}
        for k in per_fault:
            for fid, p in r[k]["faults"].items():
                per_fault[k][fid] = per_fault[k].get(fid, 0) + int(p["caught"])
    res["seed_spread"] = spread
    res["per_fault_catch_count"] = per_fault
    res["not_detectable_on_some_seed"] = {k: sorted(v) for k, v in undetected.items()}
    if baseline is not None:
        res["baseline"] = {"suite_size": len(baseline), **run_cells(sb, baseline, other, cat, oracles, 0, "b")}
    return res


def _cellrow(name, c, size):
    return (f"| {name} | {c['caught']}/{c['n']} | {c['caught_of_detectable']}/{c['detectable']} | {c['rate_ci95']} | "
            f"{len(c['noisy'])}/{size} |")


def report(res: dict, run_id: str, status: str) -> str:
    o = res["other_slice"]
    span = {"heldout": "Jan 11-20", "reserve": "Jan 21-31"}[o]
    a, b, c = res["dev_faults_on_dev"], res["heldout_faults_on_other"], res["dev_faults_on_other"]
    n = res["suite_size"]
    need = math.ceil(TARGET_CATCH * b["n"] - 1e-9)
    noisy = len(b["noisy"])
    if n:
        fa = (f"**{noisy / n:.1%} ({noisy}/{n} tests), "
              f"{'met' if noisy <= TARGET_FALSE_ALARM * n + 1e-9 else 'NOT met'}**.")
    else:
        fa = "**not measured (no tests in the suite)**."
    L = [f"# Evaluation of {run_id} ({status})", "",
         f"Suite of {n} tests{' (no tests: nothing can be caught)' if not n else ''}. A fault is **caught** when some test fails on the faulted copy **and** "
         "passes on the same clean slice; a test that fails on clean rows gets no credit on that slice. "
         "Before scoring, each fault's oracle (`faults/oracles.json`) must pass on the clean slice and fail on the "
         "faulted copy, or the fault is **not shown detectable**.", "",
         "| cell | caught | caught of detectable | 95% Wilson (all) | false alarms: noisy tests / suite |",
         "| :--- | ---: | ---: | :--- | ---: |",
         _cellrow("dev faults on dev data (tuned on: **not evidence**)", a, n),
         _cellrow(f"dev faults on {o} data ({span}): data shift", c, n),
         _cellrow(f"**held-out faults on {o} data ({span}): the generalisation number**", b, n), "",
         f"False-alarm denominator: the number of tests in the suite; a test is a false alarm on a slice when it fails "
         f"on that slice's clean rows ({b['clean_rows']} rows here). Under this denominator, adding tests that never fail "
         "lowers it, so the rate is only meaningful next to the noisy tests named below.", "",
         "## Pitch targets (from the October film), held-out cell", "",
         f"- Catch at least 15/18 of faults ({TARGET_CATCH:.1%}; at least {need}/{b['n']} here): "
         f"**{b['caught']}/{b['n']} = {b['caught'] / b['n']:.1%}, {'met' if b['caught'] >= need else 'NOT met'}**.",
         f"- At most 5% clean false alarms: {fa}"]
    if "baseline" in res:
        bb = res["baseline"]["heldout_faults_on_other"]
        src = (f"; file `{res.get('baseline_file')}`, sha256 `{res['baseline_sha256'][:12]}`"
               if res.get("baseline_sha256") else "")
        L.append(f"- No worse than the person-written baseline: generated {b['caught']}/{b['n']} vs baseline "
                 f"{bb['caught']}/{bb['n']}: **{'met' if b['caught'] >= bb['caught'] else 'NOT met'}** "
                 f"(baseline of {res['baseline']['suite_size']} test(s){src}; caught counts only).")
    else:
        L.append("- No worse than the person-written suite: **not measured** (no `--baseline` given).")
    sp = res["seed_spread"]
    if res["seeds"] > 1:
        L += ["", f"## Seed spread ({res['seeds']} seeds per fault; seed 0 = the catalogue)", "",
              "| cell | caught per seed | min | median | max |", "| :--- | :--- | ---: | ---: | ---: |"]
        for k, name in (("dev_faults_on_dev", "dev faults on dev"), ("dev_faults_on_other", f"dev faults on {o}"),
                        ("heldout_faults_on_other", f"held-out faults on {o}")):
            v = sp[k]
            L.append(f"| {name} | {', '.join(map(str, v))} | {min(v)} | {statistics.median(v)} | {max(v)} |")
        pf = res["per_fault_catch_count"]
        L += ["", "Per fault, how many seeds it was caught on:", "",
              "- dev faults on dev (not evidence): " +
              ", ".join(f"{fid} {k}/{res['seeds']}" for fid, k in pf["dev_faults_on_dev"].items()) + ".",
              f"- held-out faults on {o}: " +
              ", ".join(f"{fid} {k}/{res['seeds']}" for fid, k in pf["heldout_faults_on_other"].items()) + "."]
    nd = res.get("not_detectable_on_some_seed", {})
    bad = sorted({fid for v in nd.values() for fid in v})
    L += ["", f"Detectable on every seed ({res['seeds']}): "
              f"{'yes, all faults in every cell' if not bad else '**no**: ' + ', '.join(bad)}."]
    L += ["", f"## Noisy on clean {o} data (fails on rows nobody faulted)", ""]
    L += [f"- `{n['id']}`: {n['clean_failing']} failing rows of {b['clean_rows']} (error_if {n['error_if']})"
          for n in b["noisy"]] or ["- none"]
    L += ["", f"## Held-out faults on {o} data, fault by fault", "",
          "| fault | kind | column | detectable | caught | by | fires but noisy |" +
          (" baseline caught |" if "baseline" in res else ""),
          "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |" + (" :--- |" if "baseline" in res else "")]
    for fid, p in b["faults"].items():
        row = (f"| {fid} | {p['kind']} | {p['column'] or '-'} | {'yes' if p['detectable'] else '**no**'} | "
               f"{'yes' if p['caught'] else '**no**'} | {', '.join(p['by']) or '-'} | {', '.join(p['fires_but_noisy']) or '-'} |")
        if "baseline" in res:
            bp = res["baseline"]["heldout_faults_on_other"]["faults"][fid]
            row += f" {'yes (' + ', '.join(bp['by']) + ')' if bp['caught'] else 'no'} |"
        L.append(row)
    lost = [fid for fid, p in b["faults"].items() if not p["caught"] and p["fires_but_noisy"]]
    L += ["", f"Held-out faults lost **only** to noise: {', '.join(lost) or 'none'}. "
              "For one clean row, its faulted row and the check that fails, run `python -m sf.explain out/<run>`.", "",
          "## What this can and cannot show", "",
          "- One table (NYC TLC yellow taxi), one month (January 2024), 5,000-row samples.",
          f"- {'One seed per fault' if res['seeds'] == 1 else str(res['seeds']) + ' seeds per fault (which rows are changed, not which faults)'}; "
          "8 held-out faults, so one fault moves the rate by 12.5 points and the interval is wide.",
          "- The faults are faults *we thought of*; the oracles only prove each one *can* be caught by a simple check.",
          "- The clean slices are real records with real quirks: a 'false alarm' is a test firing on unfaulted data, which "
          "in production is an alert someone must read, not necessarily a wrong rule.",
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
    ap.add_argument("--seeds", type=int, default=1, help="seeds per fault for the spread (1-50; seed 0 = catalogue)")
    ap.add_argument("--baseline", help="a JSON file with a person-written suite: a list of specs, or {\"tests\": [...]}")
    a = ap.parse_args(argv)
    if not 1 <= a.seeds <= 50:
        ap.error("--seeds must be between 1 and 50")
    root, run = Path.cwd().resolve(), Path(a.run)
    pol = Policy(root, "evaluate")
    prop = json.loads((run / "proposal.json").read_text())
    status = export_status(root, prop)
    baseline = sha = None
    if a.baseline:                    # validated in full before the reserve ledger is touched (round 2, finding 1)
        cols = Sandbox({"dev": root / SLICES["dev"]}, pol).columns("dev")
        try:
            baseline, sha = load_baseline(pol, a.baseline, cols)
        except BaselineError as e:
            ap.error(str(e))
    other = "reserve" if a.reserve else "heldout"
    if a.reserve:
        led = root / LEDGER
        if led.exists() and led.read_text().strip():
            print(f"REFUSING: the reserve slice was already read ({LEDGER}):")
            print(led.read_text())
            return 3
        guarded_append(pol, led, json.dumps({"at": utc(), "run_id": prop["run_id"], "fingerprint": prop["fingerprint"],
                                             "status": status, "seeds": a.seeds, "baseline": a.baseline,
                                             "baseline_sha256": sha}))
    res = evaluate(root, prop["suite"], other, seeds=a.seeds, baseline=baseline)
    res.update({"run_id": prop["run_id"], "fingerprint": prop["fingerprint"], "status": status, "at": utc(),
                "baseline_file": a.baseline, "baseline_sha256": sha})
    out = run / ("eval-reserve" if a.reserve else "eval")
    guarded_write(pol, out / "result.json", json.dumps(res, indent=2, default=str) + "\n")
    md = report(res, prop["run_id"], status)
    guarded_write(pol, out / "report.md", md)
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())

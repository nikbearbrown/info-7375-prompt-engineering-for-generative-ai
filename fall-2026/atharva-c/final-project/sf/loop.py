"""The agent loop: observe, decide, check, act, record, stop (CONTRACT.md > The loop).

    python -m sf.loop --proposer heuristic
    python -m sf.loop --proposer claude [--model sonnet]
    python -m sf.loop --proposer replay --from out/<claude-run>

Writes out/<run>/: trace.jsonl, state.json (after every iteration), report.json, model/ (claude only).
Exit codes: complete 0, plateau 1, budget-exhausted 2, error 3, paused 4.
"""

from __future__ import annotations

import argparse

import duckdb
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from sf import faults as F
from sf import proposers as P
from sf import spec as SP
from sf.db import Sandbox
from sf.policy import Policy, PolicyViolation, guarded_append, guarded_write

EXIT_CODES = {"complete": 0, "plateau": 1, "budget-exhausted": 2, "error": 3, "paused": 4}
DEV = "data/dev_clean.parquet"


class Stop(Exception):
    """Internal: one of the designed exits; args = (status, reason)."""


def utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def file_sha(policy: Policy, rel: str) -> str:
    return hashlib.sha256(policy.check_read(rel).read_bytes()).hexdigest()


def score_test(sb: Sandbox, spec: dict, clean: str, fault_tables: dict) -> dict:
    row = {"clean": sb.failing(spec, clean)}
    for fid, table in fault_tables.items():
        row[fid] = sb.failing(spec, table)
    return row


def caught_by(spec: dict, row: dict) -> set:
    """Faults this test catches: it fails on the faulted copy and passes on the clean slice."""
    e = spec["error_if"]
    if row["clean"] > e:
        return set()
    return {f for f, n in row.items() if f != "clean" and n > e}


def coverage(suite: list, scorecard: dict) -> set:
    out = set()
    for t in suite:
        out |= caught_by(t, scorecard[t["id"]])
    return out


def run(root, proposer, budget: dict, run_id: str | None = None, clock=time.monotonic) -> dict:
    root = Path(root).resolve()
    pol = Policy(root, role="loop")
    run_id = run_id or f"run-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%SZ')}-{proposer.name}"
    run_dir = root / "out" / run_id
    t0 = clock()

    def log(event, **kw):
        guarded_append(pol, run_dir / "trace.jsonl",
                       json.dumps({"t": round(clock() - t0, 3), "at": utc(), "event": event, **kw}, default=str))

    def save(rel, text):
        guarded_write(pol, run_dir / rel, text)

    st = {"run_id": run_id, "proposer": proposer.name, "iterations": 0, "model_calls": 0, "invalid": 0,
          "suite": [], "scorecard": {}, "rejected": [], "no_gain": 0, "budget": budget}
    exit_, reason = None, None
    log("start", proposer=proposer.name, budget=budget)
    try:
        if (root / "PAUSE").exists():
            raise Stop(("paused", "PAUSE file present before the first iteration"))
        sb = Sandbox({"dev": root / DEV}, pol)
        faults = F.catalogue(pol)
        for f in faults:
            F.apply(sb, "dev", f["id"], f)
        fault_tables = {f["id"]: f["id"] for f in faults}
        fault_info = {f["id"]: {"id": f["id"], "kind": f["kind"], "column": f["column"]} for f in faults}
        profile = sb.profile("dev")
        cols = sb.columns("dev")
        st["data_sha"] = file_sha(pol, DEV)
        st["catalogue_dev_sha"] = F.digest(faults)
        save("profile.json", json.dumps(profile, indent=2, default=str))
        rejected_last = []
        while True:
            # ---- stop checks before spending anything ----
            if (root / "PAUSE").exists():
                raise Stop(("paused", f"PAUSE file present after iteration {st['iterations']}"))
            if st["iterations"] >= budget["max_iterations"]:
                raise Stop(("budget-exhausted", f"max_iterations {budget['max_iterations']} reached"))
            if clock() - t0 >= budget["max_seconds"]:
                raise Stop(("budget-exhausted", f"max_seconds {budget['max_seconds']} reached"))
            if len(st["suite"]) >= budget["max_tests"]:
                raise Stop(("budget-exhausted", f"max_tests {budget['max_tests']} reached"))
            if getattr(proposer, "uses_model", False) and st["model_calls"] >= budget["max_model_calls"]:
                raise Stop(("budget-exhausted", f"max_model_calls {budget['max_model_calls']} reached"))
            st["iterations"] += 1
            it = st["iterations"]
            covered = coverage(st["suite"], st["scorecard"])
            uncaught = [fault_info[f] for f in fault_tables if f not in covered]
            log("observe", iteration=it, suite=len(st["suite"]), uncaught=[u["id"] for u in uncaught])

            ctx = {"iteration": it, "profile": profile, "suite": st["suite"], "scorecard": st["scorecard"],
                   "uncaught": uncaught, "rejected_last": rejected_last}
            try:
                if getattr(proposer, "uses_model", False):
                    st["model_calls"] += 1
                proposals = proposer.propose(ctx)
            except (P.ModelOutputError, P.ProposerError) as e:
                log("decide", iteration=it, error=str(e))
                raise Stop(("error", f"proposer failed at iteration {it}: {e}"))
            if len(proposals) > budget["max_new_tests"]:
                log("truncated", iteration=it, proposed=len(proposals), kept=budget["max_new_tests"])
                proposals = proposals[:budget["max_new_tests"]]
            log("decide", iteration=it, proposed=len(proposals))

            rejected_last, gained = [], set()
            ids = {t["id"] for t in st["suite"]}
            for raw in proposals:
                rid = raw.get("id") if isinstance(raw, dict) else None
                try:
                    s = SP.validate(raw, cols)
                except SP.SpecError as e:
                    st["invalid"] += 1
                    rejected_last.append({"id": rid, "why": "invalid", "detail": str(e)})
                    log("rejected-invalid", iteration=it, id=rid, detail=str(e))
                    continue
                if s["id"] in ids:
                    rejected_last.append({"id": s["id"], "why": "duplicate-id"})
                    log("rejected-duplicate", iteration=it, id=s["id"])
                    continue
                try:
                    row = score_test(sb, s, "dev", fault_tables)
                except duckdb.Error as e:                  # review finding 3: valid tokens, wrong types
                    st["invalid"] += 1
                    detail = f"DuckDB rejected it: {str(e).splitlines()[0][:200]}"
                    rejected_last.append({"id": s["id"], "why": "invalid", "detail": detail})
                    log("rejected-invalid", iteration=it, id=s["id"], detail=detail)
                    continue
                log("act", iteration=it, id=s["id"], sql=SP.compile_sql(s, "dev"), counts=row)
                new = caught_by(s, row) - covered - gained
                if row["clean"] > s["error_if"]:
                    why = "noisy"
                elif len(st["suite"]) >= budget["max_tests"]:
                    why = "suite-full"
                elif not new and not budget.get("keep_redundant"):
                    why = "redundant"
                else:
                    why = None
                if why:
                    rejected_last.append({"id": s["id"], "why": why, "clean_failing": row["clean"]})
                    log("record", iteration=it, id=s["id"], kept=False, why=why)
                    continue
                st["suite"].append(s)
                st["scorecard"][s["id"]] = row
                ids.add(s["id"])
                gained |= new
                log("record", iteration=it, id=s["id"], kept=True, new_catches=sorted(new))
            st["rejected"] += [dict(r, iteration=it) for r in rejected_last]
            st["no_gain"] = 0 if gained else st["no_gain"] + 1
            save("state.json", json.dumps(st, indent=2, default=str))
            if st["invalid"] >= budget["max_invalid"]:
                raise Stop(("error", f"{st['invalid']} invalid specs (max_invalid {budget['max_invalid']})"))
            if not [f for f in fault_tables if f not in coverage(st["suite"], st["scorecard"])]:
                raise Stop(("complete", f"all {len(fault_tables)} dev faults caught, no test noisy on dev"))
            if st["no_gain"] >= budget["plateau_iterations"]:
                raise Stop(("plateau", f"{st['no_gain']} iterations without a new catch"))
    except Stop as s:
        exit_, reason = s.args[0]
    except PolicyViolation as e:
        exit_, reason = "error", f"policy violation: {e}"
    covered = coverage(st["suite"], st["scorecard"]) if st["suite"] else set()
    all_dev = [f["id"] for f in F.catalogue(pol)]
    report = {"run_id": run_id, "exit": exit_, "reason": reason, "proposer": proposer.name,
              "source": getattr(proposer, "source", None), "finished_at": utc(),
              "iterations": st["iterations"], "model_calls": st["model_calls"], "invalid": st["invalid"],
              "suite": st["suite"], "scorecard": st["scorecard"], "rejected": st["rejected"],
              "caught": sorted(covered), "uncaught": [f for f in all_dev if f not in covered],
              "data_sha": st.get("data_sha"), "catalogue_dev_sha": st.get("catalogue_dev_sha"), "budget": budget}
    save("report.json", json.dumps(report, indent=2, default=str))
    save("state.json", json.dumps(st, indent=2, default=str))
    log("exit", status=exit_, reason=reason)
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m sf.loop")
    ap.add_argument("--proposer", choices=["heuristic", "claude", "replay"], default="heuristic")
    ap.add_argument("--model", default="sonnet", help="claude only: model alias passed to `claude -p --model`")
    ap.add_argument("--from", dest="src", help="replay only: the claude run folder to replay")
    ap.add_argument("--run-id")
    a = ap.parse_args(argv)
    root = Path.cwd()
    budget = json.loads(Policy(root, "loop").check_read("budget.json").read_text())
    run_id = a.run_id or f"run-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%SZ')}-{a.proposer}"
    if a.proposer == "heuristic":
        prop = P.Heuristic(max_new=budget["max_new_tests"])
    elif a.proposer == "replay":
        if not a.src:
            ap.error("--proposer replay needs --from out/<claude-run>")
        prop = P.Replay(a.src)
    else:
        pol = Policy(root, "loop")
        prop = P.ClaudeCLI(lambda rel, text: guarded_write(pol, root / "out" / run_id / rel, text),
                           model=a.model, timeout=budget["model_timeout_seconds"], max_new=budget["max_new_tests"])
    r = run(root, prop, budget, run_id=run_id)
    print(f"{r['run_id']}: {r['exit']} | {r['reason']}")
    print(f"  iterations {r['iterations']}, model calls {r['model_calls']}, invalid specs {r['invalid']}")
    print(f"  suite {len(r['suite'])} tests; dev faults caught {len(r['caught'])}/{len(r['caught']) + len(r['uncaught'])}"
          + (f"; uncaught {r['uncaught']}" if r["uncaught"] else ""))
    rej = {}
    for x in r["rejected"]:
        rej[x["why"]] = rej.get(x["why"], 0) + 1
    print(f"  rejected {rej or 'none'}")
    print(f"  next: python -m sf.propose out/{r['run_id']}")
    return EXIT_CODES[r["exit"]]


if __name__ == "__main__":
    sys.exit(main())

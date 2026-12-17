"""The four MCP tools, as plain functions (CONTRACT.md > MCP server).

Dev data only. Every read goes through Policy(root, "mcp"); every write lands under out/.
Approve, export, revise and held-out or reserve evaluation are deliberately not here:
an agent can draft and score a suite, and only a person can approve or ship one.
Each function returns a JSON-safe dict; bad input returns {"error": "..."} instead of raising.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from sf import explain as X
from sf import faults as F
from sf import gate as G
from sf import loop as L
from sf import spec as SP
from sf.db import Sandbox
from sf.policy import Policy, PolicyViolation, guarded_write
from sf.proposers import Heuristic

DEV = "data/dev_clean.parquet"
NAME_RE = re.compile(r"^[a-z0-9-]{1,40}$")
NOTE = "dev only: these counts were measured on the dev slice the loop also sees, so they are not evidence of generalisation"


def _safe(obj) -> dict:
    return json.loads(json.dumps(obj, default=str))


def _err(msg: str) -> dict:
    return {"error": msg}


def _dev(root) -> tuple[Policy, Sandbox, list]:
    pol = Policy(Path(root).resolve(), "mcp")
    sb = Sandbox({"dev": pol.root / DEV}, pol)
    faults = [f for f in F.catalogue(pol) if f["split"] == "dev"]
    return pol, sb, faults


def list_faults(root) -> dict:
    pol = Policy(Path(root).resolve(), "mcp")
    faults = [f for f in F.catalogue(pol) if f["split"] == "dev"]
    return {"faults": [{"id": f["id"], "kind": f["kind"], "column": f.get("column"), "why": f.get("why")}
                       for f in faults],
            "note": "dev faults only; the held-out faults are never shown to an agent"}


def score_suite(root, suite_json: str) -> dict:
    try:
        data = json.loads(suite_json)
    except (TypeError, ValueError) as e:
        return _err(f"suite_json is not valid JSON: {e}")
    tests = data.get("tests") if isinstance(data, dict) else data
    if not isinstance(tests, list) or not tests:
        return _err("the suite must be a non-empty list of test specs, or {\"tests\": [...]}")
    try:
        pol, sb, faults = _dev(root)
        cols = sb.columns("dev")
        suite = [SP.validate(t, cols) for t in tests]
    except SP.SpecError as e:
        return _err(f"invalid test: {e}")
    except PolicyViolation as e:
        return _err(str(e))
    ids = [t["id"] for t in suite]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        return _err(f"duplicate test ids: {', '.join(dupes)}")
    tables = {}
    for f in faults:
        tables[f["id"]] = f"m_{f['id']}"
        F.apply(sb, "dev", tables[f["id"]], f)
    out, caught = {}, set()
    for t in suite:
        row = L.score_test(sb, t, "dev", tables)
        c = sorted(L.caught_by(t, row))
        caught |= set(c)
        out[t["id"]] = {"clean_failing": row["clean"], "error_if": t["error_if"],
                        "noisy": row["clean"] > t["error_if"], "catches": c,
                        "sql": SP.compile_sql(t, "trips", sandbox=False)}
    return _safe({"tests": out, "dev_faults_caught": len(caught), "dev_faults_total": len(faults),
                  "caught": sorted(caught), "uncaught": sorted(set(tables) - caught),
                  "noisy_tests": [i for i, r in out.items() if r["noisy"]], "clean_rows": sb.row_count("dev"),
                  "note": NOTE})


def explain_fault(root, fault_id: str) -> dict:
    try:
        pol, sb, faults = _dev(root)
    except PolicyViolation as e:
        return _err(str(e))
    f = next((x for x in faults if x["id"] == fault_id), None)
    if f is None:
        return _err(f"{fault_id!r} is not a dev fault (dev faults: {', '.join(x['id'] for x in faults)}); "
                    "held-out faults are not available through MCP")
    orc = F.oracles(pol)[fault_id]
    ex = X.explain_fault(sb, "dev", f, orc, [])
    ex.pop("suite_catches", None)
    o = ex["oracle"]
    ex["detectable"] = bool(o["passes_clean"] and o["fails_faulted"])
    ex["column_changed"] = (ex.get("changed") or [f.get("column")])[0]
    return _safe(ex)


def propose_suite(root, run_name: str) -> dict:
    if not isinstance(run_name, str) or not NAME_RE.match(run_name):
        return _err("run_name must match [a-z0-9-]{1,40}")
    root = Path(root).resolve()
    pol = Policy(root, "mcp")
    run_id = f"mcp-{run_name}"
    if (root / "out" / run_id).exists():
        return _err(f"out/{run_id} already exists; choose another run_name")
    budget = json.loads(pol.check_read("budget.json").read_text())
    rep = L.run(root, Heuristic(max_new=budget["max_new_tests"]), budget, run_id=run_id)
    try:
        prop = G.build_proposal(rep, L.utc())
    except ValueError as e:
        return _err(f"no proposal: {e}")
    run = root / "out" / run_id
    from sf.propose import render
    guarded_write(pol, run / "proposal.json", json.dumps(prop, indent=2, ensure_ascii=False) + "\n")
    guarded_write(pol, run / "proposal.md", render(prop))
    return _safe({"run": f"out/{run_id}", "exit": rep["exit"], "reason": rep["reason"],
                  "suite_size": len(prop["suite"]), "dev_faults_caught": len(rep["caught"]),
                  "uncaught": rep["uncaught"], "fingerprint": prop["fingerprint"],
                  "next_for_a_person": f"python -m sf.approve out/{run_id} --approver <name in owners.json>",
                  "note": "an agent cannot approve or export; a person reviews the proposal at the gate"})

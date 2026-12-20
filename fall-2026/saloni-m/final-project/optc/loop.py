"""The agent loop (CONTRACT.md C3): observe -> decide -> act -> record -> stop?

    python3 -m optc.loop --snapshot eval/evidence-snapshot-2026-12-20.json --set dev --label dev
    python3 -m optc.loop --live --set all --label live          # public GETs, within the budget

Each run writes out/runs/<id>/{run.json, trace.jsonl, decisions.jsonl} and a proposal for the gate
at out/proposals/<id>.json. Stop reasons are designed: done, budget-requests, budget-seconds,
errors, paused, runway-halt.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from . import common, rules as R, tools
from .memory import EvidenceStore


def paused() -> bool:
    return (common.CONFIG / "PAUSED").exists()


class Trace:
    def __init__(self, run_dir: Path):
        self.path = run_dir / "trace.jsonl"
        self.n = 0

    def __call__(self, step: str, **kw):
        self.n += 1
        tools.write_text(self.path, json.dumps({"n": self.n, "at": common.iso(), "step": step, **kw}) + "\n", append=True)


def run(candidates, *, persona, rules, employers, sponsor_lookup, fetch, as_of, budget, run_dir,
        memory: EvidenceStore | None = None) -> dict:
    run_dir = Path(run_dir)
    trace = Trace(run_dir)
    t0 = time.monotonic()
    requests = errors_in_row = 0
    decisions: list[dict] = []
    stop = None

    rw = R.runway(persona, as_of)
    trace("start", as_of=as_of, n_candidates=len(candidates), runway=rw, budget=budget, rules_version=rules.get("version"))
    if rw["status"] != "ok":
        stop = "runway-halt"
    for c in ([] if stop else candidates):
        # stop checks come first, every iteration
        if paused():
            stop = "paused"
            break
        if time.monotonic() - t0 > budget["max_seconds"]:
            stop = "budget-seconds"
            break
        # observe
        e = memory.get(c["uid"], as_of, rules["freshness_days"]) if memory else None
        if e is not None:
            trace("observe", uid=c["uid"], via="memory", checked_at=e["checked_at"])
        else:
            if requests >= budget["max_requests"]:
                stop = "budget-requests"
                break
            requests += 1
            try:
                got = fetch(c["board"], c["job_id"])
                e, n_req = got if isinstance(got, tuple) else (got, 1)
                requests += n_req - 1
                errors_in_row = 0
                trace("observe", uid=c["uid"], via="tool:fetch_posting", http_status=e.get("http_status"))
                if memory is not None:
                    memory.put(e)
            except Exception as ex:                       # a tool error is recorded, never hidden
                errors_in_row += 1
                e = None
                trace("observe", uid=c["uid"], via="tool:fetch_posting", error=f"{type(ex).__name__}: {ex}")
        e = tools.refresh_facts(e)               # current extractor, applied to the saved sentences
        # decide
        emp = employers.get(c["board"]) or {"csv_name": None, "hiring_lag_days": None}
        sponsor = sponsor_lookup(emp["csv_name"]) if emp.get("csv_name") else None
        if emp.get("hiring_lag_days") is None:
            d = {"decision": "blocked", "reason": "no-employer-entry", "fragile": False, "sources": {}}
        else:
            d = R.decide(e, persona=persona, employer=emp, sponsor=sponsor, rules=rules, as_of=as_of)
        item = {"uid": c["uid"], "company": c["board"], "title": (e or {}).get("title") or c.get("title") or f"(no title: API {(e or {}).get('http_status')})",
                "url": (e or {}).get("absolute_url") or c.get("url"), "evidence": e, **d}
        # act: the only action is writing the agent's own record
        tools.write_text(run_dir / "decisions.jsonl", json.dumps(item, sort_keys=True) + "\n", append=True)
        decisions.append(item)
        trace("decide+act", uid=c["uid"], decision=d["decision"], reason=d["reason"], fragile=d.get("fragile"))
        if errors_in_row >= budget["max_consecutive_errors"]:
            stop = "errors"
            break
    stop = stop or "done"
    result = {"run_dir": str(run_dir), "stop_reason": stop, "requests": requests,
              "seconds": round(time.monotonic() - t0, 3), "runway": rw, "as_of": as_of,
              "rules_version": rules.get("version"), "n_decided": len(decisions), "n_candidates": len(candidates)}
    trace("stop", **{k: v for k, v in result.items() if k != "run_dir"})
    tools.write_text(run_dir / "run.json", common.dumps(result))
    result["decisions"] = decisions
    return result


def make_proposal(result: dict, persona: dict, label: str, overrides: dict) -> Path:
    pid = f"P-{common.stamp()}-{label}"
    prop = {"proposal_id": pid, "created_at": common.iso(), "as_of": result["as_of"],
            "persona_id": persona["persona_id"], "rules_version": result["rules_version"],
            "rules_overrides": overrides, "runway": result["runway"], "stop_reason": result["stop_reason"],
            "run_dir": str(Path(result["run_dir"]).relative_to(common.OUT.parent)) if common.OUT.parent in Path(result["run_dir"]).parents else result["run_dir"],
            "items": result["decisions"]}
    p = common.OUT / "proposals" / f"{pid}.json"
    tools.write_text(p, common.dumps(prop))
    return p


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--live", action="store_true", help="fetch from the Greenhouse API (public GETs)")
    src.add_argument("--snapshot", help="read evidence from a saved snapshot instead of the network")
    ap.add_argument("--candidates", default=str(common.EVAL / "candidates.json"))
    ap.add_argument("--set", choices=["dev", "heldout", "all"], default="all")
    ap.add_argument("--as-of", help="YYYY-MM-DD (default: today UTC, or the snapshot's date)")
    ap.add_argument("--label", default="run")
    ap.add_argument("--override", action="append", default=[],
                    help="rules override KEY=json, e.g. experience_rule=false (recorded in the proposal)")
    a = ap.parse_args(argv)

    persona = tools.read_json(common.CONFIG / "persona.json")
    rules = tools.read_json(common.CONFIG / "rules.json")
    overrides = {}
    for o in a.override:
        k, v = o.split("=", 1)
        overrides[k] = json.loads(v)
    rules = {**rules, **overrides}
    employers = tools.read_json(common.CONFIG / "employers.json")["employers"]
    budget = tools.read_json(common.CONFIG / "budgets.json")
    cands = tools.read_json(a.candidates)["candidates"]
    if a.set != "all":
        cands = [c for c in cands if c.get("split") == a.set]

    memory = None
    if a.snapshot:
        snap = tools.read_json(a.snapshot)
        as_of = a.as_of or min(e["checked_at"] for e in snap.values())[:10]

        def fetch(board, job_id):
            return snap[f"greenhouse:{board}:{job_id}"]
    else:
        as_of = a.as_of or common.utcnow().date().isoformat()
        def fetch(board, job_id):
            return tools.observe(board, job_id, page_check=bool(rules.get("page_check")))
        memory = EvidenceStore(common.OUT / "state" / "evidence.json")

    run_dir = common.OUT / "runs" / f"{common.stamp()}-{a.label}"
    res = run(cands, persona=persona, rules=rules, employers=employers, sponsor_lookup=tools.lookup_sponsor,
              fetch=fetch, as_of=as_of, budget=budget, run_dir=run_dir, memory=memory)
    p = make_proposal(res, persona, a.label, overrides)
    counts: dict = {}
    for d in res["decisions"]:
        counts[d["decision"]] = counts.get(d["decision"], 0) + 1
    print(f"stop_reason={res['stop_reason']} requests={res['requests']} decided={res['n_decided']}/{res['n_candidates']} "
          f"runway={res['runway'].get('days')} as_of={as_of} rules={rules.get('version')} overrides={overrides or 'none'}")
    print("counts:", json.dumps(counts, sort_keys=True), "fragile:", sum(1 for d in res["decisions"] if d.get("fragile")))
    print("run:", run_dir.relative_to(common.ROOT) if common.ROOT in run_dir.parents else run_dir)
    print("proposal:", p.relative_to(common.ROOT) if common.ROOT in p.parents else p)
    return 0 if res["stop_reason"] == "done" else (3 if res["stop_reason"] == "runway-halt" else 4)


if __name__ == "__main__":
    sys.exit(main())

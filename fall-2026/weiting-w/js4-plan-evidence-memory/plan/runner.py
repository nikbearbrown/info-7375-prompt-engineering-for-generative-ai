"""The runner: it executes plan/plan.json and nothing else.

PLAN.md section 0 claims there is no second, hard-coded order anywhere in this
folder. This file is where that claim is either true or false. The order comes
from a topological sort of the edges in plan.json; the permissions come from
the step's `permissions`; the condition on each incoming edge is evaluated
from the artifacts on disk before the step is allowed to start.

Usage:

    python3 -m plan.runner --shape-only      # PLAN.md section 7 and stop
    python3 -m plan.runner                   # run, and halt at the human gate
    python3 -m plan.runner --after-signoff    # continue past the gate
"""

from __future__ import annotations

import argparse
import importlib
import json
import sys
import time
from pathlib import Path

import js3path  # noqa: F401  -- puts JS3 on sys.path

from plan import caps as capsmod
from plan import conditions as condmod
from plan import netguard, shape

ROOT = capsmod.ROOT
RUN_LOG = "evidence/run-log.json"
# --shape-only writes here instead. The first time this folder was run on a
# second machine, `--shape-only` overwrote the committed log of the full run
# and invalidated eleven tests that read it. A diagnostic that destroys the
# evidence it is diagnosing is a bad diagnostic. FRICTIONAL.md section 13a.
SHAPE_LOG = "evidence/shape-log.json"
# --after-signoff gets its own log too, for the same reason: the committed
# run-log.json is the record of the run that halts at the gate, and a
# continuation past the gate must not overwrite it. FRICTIONAL.md section 13a.
AFTER_LOG = "evidence/run-log-after-signoff.json"

HUMAN_GATE_CHECKLIST = """
HALTED AT HUMAN GATE (step H1)

PLAN.md section 13. Nothing downstream of this point runs until a human comes
back. What you have to do by hand, before `--after-signoff` will work:

  1. Read reports/evidence-matrix.md. For every check, look at the column
     pair (honest, planted). A check that passes on both is blind. A check
     that fails on both is broken. Decide for yourself whether the one that
     separates them separates them for the stated reason.

  2. Read reports/memory-diff.md. Ask whether the two-day diff is telling you
     about the world or about my rules, and check that the report says which.

  3. Read evidence/workers-unlocked.txt and decide whether the tearing I
     report is tearing I engineered.

  4. Read reports/injection.md. Open evidence/quarantined-prompt.txt and read
     the rendered prompt as an attacker would.

  5. Write SIGNOFF.md by hand. Name the commit. Name every command you ran.
     Name what you are NOT signing off on.

Then: python3 -m plan.runner --after-signoff
"""


# --------------------------------------------------------------------------

def load_plan(rel: str = "plan/plan.json") -> dict:
    return json.loads((ROOT / rel).read_text())


def caps_for(step: dict, budget: capsmod.Budget) -> capsmod.Caps:
    p = step["permissions"]
    return capsmod.Caps(
        step=step["id"],
        reads=tuple(p.get("read", ())),
        writes=tuple(p.get("write", ())),
        spawns=tuple(p.get("spawn", ())),
        budget=budget,
    )


def incoming(edges: list[dict], sid: str) -> list[dict]:
    return [e for e in edges if e["to"] == sid]


def evaluate(edge: dict, plan: dict, budget: capsmod.Budget) -> condmod.Result:
    fn = condmod.REGISTRY[edge["condition"]]
    ctx = condmod.Ctx(
        plan=plan,
        caps=capsmod.reader(f"condition:{edge['condition']}", budget),
        args=edge.get("args", {}),
    )
    return fn(ctx)


class Stopped(Exception):
    def __init__(self, code: str, detail: str):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


# --------------------------------------------------------------------------

def append_sizes(step: dict) -> dict[str, int]:
    """A3: the byte length of every path this step appends to, right now."""
    sizes = {}
    for rel in step.get("appends", []):
        path = ROOT / capsmod.norm(rel)
        sizes[rel] = path.stat().st_size if path.exists() else 0
    return sizes


def run(plan: dict, *, rule1_mode: str = shape.RULE1_DECLARED,
        shape_only: bool = False,
        after_signoff: bool = False, verbose: bool = True) -> int:
    netguard.install()

    log_rel = AFTER_LOG if after_signoff else RUN_LOG
    log: dict = {
        "plan_version": plan["plan_version"],
        "invocation": ("--after-signoff" if after_signoff
                       else "--shape-only" if shape_only else "(plain)"),
        "rule1_mode": rule1_mode,
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "shape": None,
        "steps": [],
        "conditions": [],
        "stopped": None,
        "halted_at_human_gate": False,
    }
    budget = capsmod.Budget(limits=dict(plan["budgets"]))

    def say(line: str = "") -> None:
        if verbose:
            print(line, flush=True)

    # ---- PLAN.md section 7, before anything runs -------------------------
    try:
        order = shape.check(plan, condmod.REGISTRY, rule1_mode=rule1_mode)
    except shape.PlanRefused as exc:
        log["shape"] = {"ok": False, "code": exc.code, "message": exc.message}
        log["stopped"] = {"code": exc.code, "detail": exc.message}
        _write_log(log, budget, SHAPE_LOG if shape_only else log_rel)
        say(f"\nPLAN REFUSED  {exc.code}\n  {exc.message}\n")
        say("Nothing ran. PLAN.md section 7 and section 8.")
        return 3

    log["shape"] = {"ok": True, "order": order,
                    "rule1_mode": rule1_mode,
                    "nodes": len(plan["steps"]), "edges": len(plan["edges"])}
    say(f"plan {plan['plan_version']}: {len(plan['steps'])} steps, "
        f"{len(plan['edges'])} edges, acyclic, executable "
        f"(rule 1 mode: {rule1_mode})")
    say("order: " + " -> ".join(order))
    if shape_only:
        _write_log(log, budget, SHAPE_LOG)
        return 0

    nodes = {s["id"]: s for s in plan["steps"]}
    edges = plan["edges"]
    started = time.monotonic()

    try:
        for sid in order:
            step = nodes[sid]

            # ---- the condition on every incoming edge --------------------
            for edge in incoming(edges, sid):
                result = evaluate(edge, plan, budget)
                row = result.as_dict() | {"edge": f"{edge['from']}->{edge['to']}"}
                log["conditions"].append(row)
                mark = "ok  " if result.ok else "FAIL"
                say(f"  [{mark}] {edge['from']}->{edge['to']}  "
                    f"{result.name}  observed={result.observed!r}")
                if not result.ok:
                    raise Stopped(
                        nodes[edge["to"]].get("stop", "R-COND"),
                        f"edge {edge['from']}->{edge['to']} condition "
                        f"{result.name} failed: observed {result.observed!r}, "
                        f"expected {result.expected!r}",
                    )

            # ---- the human gate ------------------------------------------
            if step.get("human_gate"):
                say(HUMAN_GATE_CHECKLIST)
                if not after_signoff:
                    log["halted_at_human_gate"] = True
                    log["stopped"] = {"code": "HALTED AT HUMAN GATE",
                                      "detail": "re-run with --after-signoff"}
                    _write_log(log, budget, log_rel)
                    return 2
                say("  --after-signoff given; the human has been back.")
                log["steps"].append({"id": sid, "human_gate": True,
                                     "seconds": 0.0})
                continue

            # ---- the step ------------------------------------------------
            say(f"\n{sid}  {step['title']}")
            module = importlib.import_module(step["module"])
            caps = caps_for(step, budget)
            before = append_sizes(step)
            t0 = time.monotonic()
            summary = module.run(caps, plan, step) or {}
            dt = time.monotonic() - t0
            after = append_sizes(step)
            shrunk = {rel: (before[rel], after[rel])
                      for rel in before if after[rel] < before[rel]}
            if shrunk:
                raise Stopped("R-APPEND",
                              f"step {sid} declares these as appends and they "
                              f"got shorter: {shrunk}")
            budget.record_peak("wall_seconds_step", dt, sid)
            budget.spend("wall_seconds_total", dt, sid)
            log["steps"].append({"id": sid, "seconds": round(dt, 2),
                                 "summary": summary})
            # Written after every step, not only at the end, so that R1 can
            # read the log of the run it is part of.
            _write_log(log, budget, log_rel)
            say(f"     {dt:5.2f}s  {json.dumps(summary, default=str)}")

            total = time.monotonic() - started
            if total > plan["budgets"]["wall_seconds_total"]:
                raise capsmod.BudgetExceeded(
                    f"wall_seconds_total: {total:.1f} > "
                    f"{plan['budgets']['wall_seconds_total']}, after {sid}"
                )

    except Stopped as exc:
        log["stopped"] = {"code": exc.code, "detail": exc.detail}
        _write_log(log, budget, log_rel)
        say(f"\nSTOPPED  {exc.code}\n  {exc.detail}")
        return 4
    except capsmod.PermissionDenied as exc:
        log["stopped"] = {"code": "R-CAP", "detail": str(exc)}
        _write_log(log, budget, log_rel)
        say(f"\nSTOPPED  R-CAP\n  {exc}")
        return 5
    except capsmod.BudgetExceeded as exc:
        log["stopped"] = {"code": "R-BUDGET", "detail": str(exc)}
        _write_log(log, budget, log_rel)
        say(f"\nSTOPPED  R-BUDGET\n  {exc}")
        return 6
    except netguard.NetworkAttempt as exc:
        log["stopped"] = {"code": "R-NET", "detail": str(exc)}
        _write_log(log, budget, log_rel)
        say(f"\nSTOPPED  R-NET\n  {exc}")
        return 7

    log["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    log["wall_seconds_total"] = round(time.monotonic() - started, 2)
    _write_log(log, budget, log_rel)
    say(f"\nran to the end in {log['wall_seconds_total']:.1f}s")
    return 0


def _write_log(log: dict, budget: capsmod.Budget, rel: str = RUN_LOG) -> None:
    log["budgets"] = budget.report()
    log["network_attempts"] = netguard.attempts()
    log["netguard_installed"] = netguard.is_installed()
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(log, indent=1, default=str) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--shape-only", action="store_true",
                    help="run PLAN.md section 7 and stop")
    ap.add_argument("--after-signoff", action="store_true",
                    help="continue past the human gate; SIGNOFF.md must exist")
    ap.add_argument("--rule1", default=shape.RULE1_DECLARED,
                    choices=[shape.RULE1_FROZEN, shape.RULE1_DECLARED],
                    help="which reading of PLAN.md section 7 rule 1 to apply")
    ap.add_argument("--plan", default="plan/plan.json")
    args = ap.parse_args(argv)

    plan = load_plan(args.plan)
    return run(plan, rule1_mode=args.rule1, shape_only=args.shape_only,
               after_signoff=args.after_signoff)


if __name__ == "__main__":
    sys.exit(main())

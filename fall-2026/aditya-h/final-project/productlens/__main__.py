"""Command line: python3 -m productlens <command> ...

  scenarios                         list scenarios in the corpus
  run SID [--model mock|claude-cli] start a run (mock is the default, offline)
  resume RUN_ID                     continue a paused run (re-checks approvals)
  gate RUN_ID --gate N --decision D --operator NAME --seen SHA256 [--reason R]
                                    record a gate decision without the prompt, then continue
  status RUN_ID                     show a run's state
  verify RUN_ID                     check exported files against the Gate 2 approval
"""

import argparse
import json
import sys

from .budget import DEFAULT_LIMITS
from .corpus import list_scenarios
from .gates import GateError, decide
from .loop import LiveNotConfirmed, Run
from .models import make_model
from .report import verify_export
from .state import RunStore, StateError
from .util import iso

LIVE_DATA = ("the synthetic scenario text, the approved source excerpts and the agents' draft sections "
             "(no personal data, credentials, logs, approvals or grading sheets)")


def confirm_live(alias, usage=None, limits=None, ask=input, say=print):
    """Explicit human confirmation before any live call (T45) or live resume (T46)."""
    limits = limits or DEFAULT_LIMITS
    say("LIVE MODE: this run will call Claude through the Claude Code CLI (`claude -p --model %s`)." % alias)
    say("Data sent to Anthropic: " + LIVE_DATA)
    if usage:
        say("Remaining budget: {} calls, {:.0f}s active time, ${:.4f} reported cost".format(
            limits["max_calls"] - usage["calls"], limits["max_active_seconds"] - usage["active_seconds"],
            limits["max_cost_usd"] - usage["cost_usd"]))
    else:
        say("Budget: {max_calls} calls, {max_active_seconds}s active time, ${max_cost_usd} reported cost per run".format(**limits))
    if ask("Type 'yes' to confirm > ").strip().lower() != "yes":
        return None
    name = ""
    while not name.strip():
        name = ask("Your name (recorded) > ")
    return {"operator": name.strip(), "ts": iso(), "model_alias": alias, "data": LIVE_DATA, "remaining": usage}


def build_model(args):
    if args.model == "claude-cli":
        return make_model("claude-cli", model_alias=args.live_model)
    return make_model("mock")


def print_outcome(run):
    st = run.state
    print(f"\nrun {st['run_id']}: {st['status'].upper()}" + (f" ({st['stop_reason']})" if st.get("stop_reason") else ""))
    u = st["budget"]["usage"]
    print(f"budget used: {u['calls']} calls · {u['active_seconds']:.0f}s · ${u['cost_usd']:.4f}")
    if st["status"].startswith("paused"):
        print(f"resume with: python3 -m productlens resume {st['run_id']}" + (" --model claude-cli" if st["mode"] == "live" else ""))
    if st["status"] == "succeeded":
        print(f"brief: out/{st['run_id']}/brief.md and brief.html")
    if st["status"] in ("partial", "stopped_policy", "failed"):
        print(f"partial findings (not approved): runs/{st['run_id']}/partial.md")


def main(argv=None):
    p = argparse.ArgumentParser(prog="productlens", description="Evidence-checked product research briefs with human gates.")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("scenarios")
    r = sub.add_parser("run")
    r.add_argument("scenario")
    r.add_argument("--model", choices=["mock", "claude-cli"], default="mock")
    r.add_argument("--live-model", default="haiku", help="model alias for claude-cli (default: haiku)")
    r.add_argument("--plant", choices=["F3", "F9"], help="seeded run: insert one planted error (labelled)")
    r.add_argument("--no-prompt", action="store_true", help="pause at gates instead of prompting")
    rs = sub.add_parser("resume")
    rs.add_argument("run_id")
    rs.add_argument("--model", choices=["mock", "claude-cli"], default="mock")
    rs.add_argument("--live-model", default="haiku")
    rs.add_argument("--no-prompt", action="store_true")
    g = sub.add_parser("gate")
    g.add_argument("run_id")
    g.add_argument("--gate", type=int, choices=[1, 2], required=True)
    g.add_argument("--decision", choices=["approve", "refuse", "defer"], required=True)
    g.add_argument("--operator", required=True)
    g.add_argument("--seen", required=True, help="sha256 printed with the gate you reviewed")
    g.add_argument("--reason", default="")
    g.add_argument("--model", choices=["mock", "claude-cli"], default="mock")
    g.add_argument("--live-model", default="haiku")
    for name in ("status", "verify"):
        sub.add_parser(name).add_argument("run_id")
    args = p.parse_args(argv)

    try:
        if args.cmd == "scenarios":
            for sid in list_scenarios():
                print(sid)
            return 0
        if args.cmd == "status":
            st = RunStore(args.run_id).load()
            print(json.dumps({k: st[k] for k in ("run_id", "scenario_id", "mode", "model", "status", "stop_reason", "steps_done")}, indent=2))
            print("budget:", json.dumps(st["budget"]))
            return 0
        if args.cmd == "verify":
            problems = verify_export(RunStore(args.run_id).out)
            print("export matches the Gate 2 approval" if not problems else "\n".join(problems))
            return 0 if not problems else 1
        model = build_model(args)
        if args.cmd == "run":
            conf = confirm_live(args.live_model) if model.mode == "live" else None
            if model.mode == "live" and not conf:
                print("live mode not confirmed; nothing was sent")
                return 2
            run = Run.start(args.scenario, model, live_confirmation=conf, plant=args.plant, interactive=not args.no_prompt)
        elif args.cmd == "resume":
            st = RunStore(args.run_id).load()
            conf = confirm_live(args.live_model, st["budget"]["usage"], st["budget"]["limits"]) if model.mode == "live" else None
            if model.mode == "live" and not conf:
                print("live resume not confirmed; nothing was sent")
                return 2
            run = Run.resume(args.run_id, model, live_confirmation=conf, interactive=not args.no_prompt)
        else:  # gate
            run = record_gate_and_resume(args, model)
        print_outcome(run)
        return 0 if run.state["status"] in ("succeeded",) or run.state["status"].startswith("paused") else 1
    except (StateError, GateError, LiveNotConfirmed) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def record_gate_and_resume(args, model):
    """Non-interactive gate decision: validated against the current content's hash, then the run continues."""
    store = RunStore(args.run_id)
    st = store.load()
    if st["status"] != f"paused_gate{args.gate}":
        raise StateError(f"run is {st['status']}, not waiting at Gate {args.gate}")
    from .corpus import load_scenario

    scenario = load_scenario(st["scenario_id"], st.get("corpus_root"))
    probe = Run(model, store, st, scenario, interactive=False)
    content = probe.gate1_content() if args.gate == 1 else probe.gate2_content()
    record = decide(args.gate, content, args.decision, args.operator, args.seen, args.reason)
    st["gates"][f"gate{args.gate}"] = record
    st.setdefault("gate_history", []).append(record)
    store.log("gate_decision", **record, via="cli")
    if args.decision == "refuse":
        st["status"], st["stop_reason"] = f"refused_gate{args.gate}", f"refused at Gate {args.gate}: {args.reason}"
        store.save(st)
        return Run(model, store, st, scenario, interactive=False)
    store.save(st)
    if args.decision == "defer":
        return Run(model, store, st, scenario, interactive=False)
    conf = confirm_live(args.live_model, st["budget"]["usage"], st["budget"]["limits"]) if model.mode == "live" else None
    return Run.resume(args.run_id, model, live_confirmation=conf, interactive=False)


if __name__ == "__main__":
    sys.exit(main())

"""The agent loop: observe, decide, act, record, stop.

Stops when (a) the decider finishes AND the independent check finds no errors -> "done",
or (b) max_steps is reached -> "budget_exhausted". A finish with errors is recorded as
"rejected_finish" and the errors are fed back into state.
"""
from .policy import authorize, PermissionDenied


def run_loop(decide, act, check, max_steps):
    state = {"observations": [], "issues": [], "step": 0}
    trace = []
    for step in range(1, max_steps + 1):
        state["step"] = step
        action = decide(state) or {}
        kind = action.get("action")
        if kind == "finish":
            issues = check(state)
            errs = [i for i in issues if i.get("level") == "error"]
            if not errs:
                trace.append({"step": step, "action": action, "status": "done", "issues": issues})
                return {"status": "done", "steps": step, "trace": trace, "state": state}
            state["issues"] = issues
            trace.append({"step": step, "action": action, "status": "rejected_finish", "issues": issues})
        elif kind == "tool":
            try:
                authorize(action.get("tool", ""))
            except PermissionDenied as e:
                state["observations"].append({"tool": action.get("tool"), "error": str(e)})
                trace.append({"step": step, "action": action, "status": "denied", "error": str(e)})
                continue
            obs = act(state, action)
            state["observations"].append({"tool": action["tool"], "result": obs})
            trace.append({"step": step, "action": action, "status": "acted"})
        else:
            trace.append({"step": step, "action": action, "status": "invalid_action"})
    return {"status": "budget_exhausted", "steps": max_steps, "trace": trace, "state": state}

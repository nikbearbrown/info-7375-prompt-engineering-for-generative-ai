"""The permission policy, enforced in code. Every tool the agent may use is listed here with what it may read, write
and send. A tool not listed, or an action not allowed, raises PermissionDenied before anything happens.

Source: packet/plan.md (commit 3f3b68b5) — "the tool only reads the local dataset file"; release never applies,
emails, messages or logs in. No tool may send anything.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SPONSOR_CSV = HERE / "data" / "sponsor" / "sponsor_records_v3_tool_columns.csv"
ALIASES = HERE / "sponsor" / "inputs" / "brand-aliases.json"
TEST_FIXTURES = HERE / "tests" / "fixtures"
EVAL_FIXTURES = HERE / "eval" / "fixtures"

TOOLS = {
    # name: read = allowed files/folders or hosts; write = allowed files/folders; send = never; who = authority needed
    "collect_board": {"read": {"boards-api.greenhouse.io", "api.ashbyhq.com"}, "write": {HERE / "data" / "raw"},
                      "send": False, "who": "agent, 3 requests per collect (jsagent4.collect.Budget)"},
    "check_sponsor": {"read": {SPONSOR_CSV, ALIASES, TEST_FIXTURES, EVAL_FIXTURES}, "write": set(), "send": False,
                      "who": "agent, 25 distinct employers per run"},
    "record_decision": {"read": set(), "write": {HERE / "approvals" / "approvals.jsonl"}, "send": False,
                        "who": "Arundhati only, typed at a terminal (jsagent5.gate.OWNER)"},
    "act_recheck": {"read": {"boards-api.greenhouse.io", "api.ashbyhq.com"}, "write": {HERE / "out" / "acts"},
                    "send": False, "who": "agent, only after a valid approval (G1-G4)"},
}


class PermissionDenied(Exception):
    pass


def _inside(target, allowed):
    if isinstance(target, str) and not target.startswith(("/", ".")) and "/" not in target:
        return target in allowed  # a host name
    t = (HERE / Path(target)).resolve() if not Path(target).is_absolute() else Path(target).resolve()
    for a in allowed:
        if isinstance(a, Path):
            a = a.resolve()
            if t == a or a in t.parents:
                return True
    return False


def require(tool, action, target):
    """Raise PermissionDenied unless `tool` may do `action` (read|write|send) on `target`."""
    p = TOOLS.get(tool)
    if p is None:
        raise PermissionDenied(f"tool {tool!r} is not in the permission policy")
    if action == "send":
        if not p["send"]:
            raise PermissionDenied(f"{tool} may not send anything")
        return
    if action not in ("read", "write"):
        raise PermissionDenied(f"unknown action {action!r}")
    if not _inside(target, p[action]):
        raise PermissionDenied(f"{tool} may not {action} {target}")

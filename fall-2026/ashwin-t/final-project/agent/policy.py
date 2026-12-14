"""Tool policy: the allow-list is DATA, the refusal is CODE.

CONTRACT.md 3.2 requires exactly this split. `ALLOW_LIST` below is a plain
data structure with no behaviour: it can be read, printed, diffed in review,
or serialised into a run manifest. `check_tool()` is the only place that
decides, and it decides by looking at that data -- never by hard-coded `if`
chains on tool names. Adding a tool therefore means editing one data literal
and adding the module; it never means editing the refusal logic.

CONTRACT.md 3.5 exit codes live here too, because the refusal has to name one
and nothing else in the package should be inventing exit codes.
"""

# --- Exit codes (CONTRACT.md 3.5) -------------------------------------------
# Every entry point in the project uses these and only these.
EXIT_OK = 0            # success
EXIT_PARTIAL = 1       # ran, but did not reach a supported conclusion
EXIT_REFUSED = 2       # refused by policy or by the gate
EXIT_NOT_READY = 3     # preconditions missing (e.g. no run folder)
EXIT_CHECK_FAILED = 4  # the checker rejected the result


# --- The allow-list, as data (CONTRACT.md 3.2) ------------------------------
# v1 allows exactly three read-only tools. "Nothing else. No shell, ever."
# `read_only` is carried explicitly rather than assumed so that the dispatcher
# can assert it at call time: a future tool that forgets to be read-only is
# refused by the same code path that refuses an unknown name.
ALLOW_LIST = {
    "read_logs": {
        "module": "agent.tools.read_logs",
        "read_only": True,
        "kind": "log_line",
        "summary": "Read JSONL log lines from logs/<service>.log in a run folder.",
    },
    "query_traces": {
        "module": "agent.tools.query_traces",
        "read_only": True,
        "kind": "trace_span",
        "summary": "Read spans from traces/<trace_id>.json in a run folder.",
    },
    "read_deploys": {
        "module": "agent.tools.read_deploys",
        "read_only": True,
        "kind": "deploy_event",
        "summary": "Read deploy events from deploys/deploys.json in a run folder.",
    },
}

# Frozen copy used by tests and by `python3 -m agent tools` so that a caller
# that mutates the dict it is handed cannot widen the policy for anyone else.
ALLOWED_TOOL_NAMES = tuple(sorted(ALLOW_LIST))


class ToolRefused(Exception):
    """Raised when a tool call is refused by policy.

    Carries the exit code the contract assigns to a refusal so that callers do
    not have to remember it (CONTRACT.md 3.5: refused == 2).
    """

    exit_code = EXIT_REFUSED

    def __init__(self, tool_name, reason):
        self.tool_name = tool_name
        self.reason = reason
        super().__init__("tool %r refused: %s" % (tool_name, reason))


def is_allowed(name):
    """True only if `name` is exactly a key of the allow-list.

    Deliberately strict: no normalisation, no case folding, no stripping, no
    prefix matching. "read_logs " and "Read_Logs" and "agent.tools.read_logs"
    are all different strings and all denied. Fuzzy matching here is how an
    allow-list quietly stops being one.
    """
    return isinstance(name, str) and name in ALLOW_LIST


def describe(name):
    """Return a copy of the allow-list entry, or None. Copy, so callers
    cannot mutate the policy by mutating what they were handed."""
    entry = ALLOW_LIST.get(name) if isinstance(name, str) else None
    return dict(entry) if entry is not None else None


def check_tool(name):
    """Return the allow-list entry for `name` or raise ToolRefused.

    This is THE refusal. Every path to a tool goes through it.
    """
    if not is_allowed(name):
        raise ToolRefused(name, "not in the v1 allow-list %s" % (ALLOWED_TOOL_NAMES,))
    entry = ALLOW_LIST[name]
    if not entry.get("read_only", False):
        # v1 requires READ_ONLY on every tool. A tool that is not read-only is
        # refused even if somebody added it to the allow-list.
        raise ToolRefused(name, "tool is not read-only; v1 forbids write tools")
    return dict(entry)

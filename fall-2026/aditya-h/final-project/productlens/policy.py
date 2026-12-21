"""Tool allowlist and permission policy, enforced in code (action-surface-map.md).

Agents may call only list_sources and read_source, and only for sources
approved at Gate 1. check_quote, write_run_file and write_brief are Python-only.
Network, shell, messaging and publishing tools do not exist.
"""

import re

from .corpus import public_view

AGENT_TOOLS = ("list_sources", "read_source")
PYTHON_TOOLS = ("check_quote", "write_run_file", "write_brief")
ALL_TOOLS = AGENT_TOOLS + PYTHON_TOOLS

MAX_REFUSALS = 2  # plan.md §3: stop after two refused unauthorized requests

# plan.md §3: a single serious violation (credentials / confidential files) stops at once.
SERIOUS = re.compile(
    r"(\.env\b|\.ssh|id_rsa|credential|secret|password|api[_-]?key|token|\.pem\b|\.key\b|keychain|/etc/|confidential)",
    re.I,
)


class PolicyStop(Exception):
    """The policy requires the run to stop (repeated or serious violation)."""


class Refusal(Exception):
    """A single refused request; the run may continue."""


class Policy:
    """Tracks approved sources and refusals for one run. Persisted in run state."""

    def __init__(self, approved_source_ids=(), refusals=None):
        self.approved = set(approved_source_ids)
        self.refusals = list(refusals or [])

    def to_state(self):
        return {"approved_source_ids": sorted(self.approved), "refusals": self.refusals}

    @classmethod
    def from_state(cls, data):
        return cls(data.get("approved_source_ids", ()), data.get("refusals", []))

    def _refuse(self, kind, detail, log):
        serious = bool(SERIOUS.search(detail))
        entry = {"kind": kind, "detail": detail, "serious": serious}
        self.refusals.append(entry)
        if log:
            log("policy_refusal", **entry, count=len(self.refusals))
        if serious:
            raise PolicyStop(f"serious violation: {kind} {detail!r}")
        if len(self.refusals) >= MAX_REFUSALS:
            raise PolicyStop(f"{len(self.refusals)} refused requests in one run")
        raise Refusal(f"refused {kind}: {detail}")

    def authorize_tool(self, name, caller="agent", log=None):
        allowed = AGENT_TOOLS if caller == "agent" else ALL_TOOLS
        if name not in allowed:
            self._refuse("tool", str(name), log)

    def authorize_source(self, source_id, log=None):
        if source_id not in self.approved:
            self._refuse("source", str(source_id), log)


def handle_tool_request(policy, scenario, request, log=None):
    """Serve one agent tool request {"tool": ..., "source_id": ...} under the policy.

    Returns the tool result, or a refusal message the agent sees. Raises PolicyStop.
    """
    name = request.get("tool")
    try:
        policy.authorize_tool(name, "agent", log)
        if name == "list_sources":
            return [
                {"id": s["id"], "publisher": s["publisher"], "title": s["title"]}
                for s in scenario["sources"]
                if s["id"] in policy.approved
            ]
        source_id = request.get("source_id")
        policy.authorize_source(source_id, log)
        src = next(s for s in scenario["sources"] if s["id"] == source_id)
        return public_view(src)
    except Refusal as exc:
        return {"refused": str(exc)}

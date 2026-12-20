"""Permission policy: the class of each action, and which actions the model may start.

Classes (docs/final-project/gate-contract.md, section 2):
  read     reads Reminx data; the model may call it
  propose  builds a proposal with no effect; the model may call it in the CLI only
  write    changes stored state; only code may start it, after a human approval
  send     sends a message outside this machine; only code may start it, for an approved alert

A name with no entry here cannot run.
"""

from __future__ import annotations

POLICY: dict[str, str] = {
    "list_supported_corridors": "read",
    "get_data_status": "read",
    "get_latest_quotes": "read",
    "compare_routes": "read",
    "get_quote_history": "read",
    "propose_price_alert": "propose",
    "create_price_alert": "write",
    "send_telegram": "send",
}

MODEL_CLASSES = {"read", "propose"}


class PolicyError(Exception):
    """The policy does not allow this call."""


def model_tools(alerts_enabled: bool) -> list[str]:
    """The tool names the model gets. Never a write or send action."""
    allowed = {"read", "propose"} if alerts_enabled else {"read"}
    return [name for name, cls in POLICY.items() if cls in allowed and cls in MODEL_CLASSES]


def check_model_call(name: str, alerts_enabled: bool) -> None:
    """Raise PolicyError if the model may not call this tool now."""
    cls = POLICY.get(name)
    if cls is None:
        raise PolicyError(f"Unknown tool: {name}.")
    if name not in model_tools(alerts_enabled):
        raise PolicyError(f"The tool {name} (class {cls}) is not available to the model here.")

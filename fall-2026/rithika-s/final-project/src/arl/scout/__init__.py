"""ARL Scout: a bounded research agent over a passage corpus (docs/scout/CONTRACT.md).

Names are exported lazily (PEP 562 module __getattr__): importing a submodule such as
arl.scout.verifier runs this file but loads no loop or policy module.
"""

from __future__ import annotations

import importlib
from typing import Any

_EXPORTS: dict[str, str] = {
    # loop and budget
    "run_scout": "loop",
    "RunResult": "loop",
    "Budget": "types",
    "Decision": "types",
    "Observation": "types",
    "ExitCode": "exits",
    # policies
    "RulePolicy": "policies",
    "ClaudePolicy": "policies",
    "CorroboratingPolicy": "policies",
    # dispatcher
    "Dispatcher": "dispatcher",
    "POLICY": "dispatcher",
    "ToolResult": "dispatcher",
    "Verdict": "dispatcher",
    # gate
    "Proposal": "gate",
    "Citation": "gate",
    "Approval": "gate",
    "GateOutcome": "gate",
    "fingerprint": "gate",
    "human_gate": "gate",
    "render_proposal": "gate",
    "ask_human": "gate",
    "auto_decide": "gate",
    # state, trace, drift, verifier
    "StateStore": "state",
    "LedgerEntry": "state",
    "StaleVersionError": "state",
    "TraceWriter": "trace",
    "TRACE_FIELDS": "trace",
    "check_rewrite": "drift",
    "DRIFT_MIN_KEEP": "drift",
    "DRIFT_MAX_NEW": "drift",
    "lexical_support": "verifier",
    "support_fraction": "verifier",
    "verify": "verifier",
    "verify_v2": "verifier",
    "SUPPORT_THRESHOLD": "verifier",
}


def __dir__() -> list[str]:
    """Exported names, for tab completion and dir()."""
    return sorted(_EXPORTS)


def __getattr__(name: str) -> Any:
    """Import the defining submodule on first use of an exported name."""
    if name in _EXPORTS:
        module = importlib.import_module(f"{__name__}.{_EXPORTS[name]}")
        return getattr(module, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

"""The user-facing CLI the contract names.

CONTRACT 6 names exactly one command in this package:
``python3 -m tracecase change-demo <run_id>``.  Everything else the project
does is reached through ``python3 -m agent ...``; this package exists because
the contract wrote that invocation down before the code existed, and the rule
of this project is that the contract is met or the deviation is recorded.

Nothing here is part of the agent.  ``change-demo`` is a *fault injector*: it
exists to break a thing that was true, so that the gate's refusal can be
observed rather than asserted.  It is deliberately not importable by
``agent.*`` and the agent never calls it.
"""

__all__ = ["changedemo"]

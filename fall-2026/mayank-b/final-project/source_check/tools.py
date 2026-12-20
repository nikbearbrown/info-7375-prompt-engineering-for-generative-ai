"""The tools Source Check exposes, what each may read and write, and the rule that governs it.

This table is the action-surface map in code. Enforcement is not here: it is in store.write_file() (no write outside
state/), store.send() (no outbox write without verifiable authority) and gate.decide()/release() (allowlisted humans
only, bound to the fingerprint of the screen). No tool writes under data/ (D5.5 rule 2).
"""

TOOLS = {
    "read_policy":       {"reads": ["data/policies.json"], "writes": [], "network": False,
                          "rule": "read only"},
    "read_ticket":       {"reads": ["data/tickets.json"], "writes": [], "network": False,
                          "rule": "read only; customer name, email and payment are never shown to the reviewer"},
    "extract_claims":    {"reads": [], "writes": [], "network": "claude -p only",
                          "rule": "returns claims under the JSON contract; never a verdict (D5.5 rule 3)"},
    "add_to_queue":      {"reads": [], "writes": ["state/queue"], "network": False,
                          "rule": "any HOLD"},
    "release_to_outbox": {"reads": ["state/log.jsonl", "state/decisions", "state/consumed"],
                          "writes": ["state/outbox", "state/consumed"], "network": False,
                          "rule": "only a logged checker PASS, or a consumed allowlisted human approval, for this exact text"},
    "send_fallback":     {"reads": [], "writes": ["state/outbox", "state/human_replies"], "network": False,
                          "rule": "fixed text only; always opens a human reply case"},
    "write_log":         {"reads": [], "writes": ["state/log.jsonl"], "network": False,
                          "rule": "before every action; a failed write stops the action"},
}

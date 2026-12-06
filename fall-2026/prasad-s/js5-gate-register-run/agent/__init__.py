"""Job-Search Agent 5: the loop, the tools, the memory, the evidence checks and the proposal step.

Implements GATE.md v0.8, CONTRACT.md v0.22 (JS1's contract as amended for JS2-JS5), PLAN.md v2.3
and EVIDENCE_MATRIX.md v1.3. Python 3.11+ standard library only. The agent never calls Claude or
any other model, and it approves nothing: approvals are tools/approve.py's (APPROVAL.md §0).
"""

CONTRACT_VERSION = "v0.22"
# Every place the run's files name their documents takes them from here.
DOCUMENTS = {"GATE.md": "v0.8", "CONTRACT.md": "v0.22", "PLAN.md": "v2.3", "EVIDENCE_MATRIX.md": "v1.3"}

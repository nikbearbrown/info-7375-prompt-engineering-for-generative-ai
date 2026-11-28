"""Job-Search Agent 4: the loop, the tools, the memory and the evidence checks.

Implements GATE.md v0.6, CONTRACT.md v0.16 (JS1's contract as amended for JS2-JS4), PLAN.md v2.1
and EVIDENCE_MATRIX.md v1.3. Python 3.11+ standard library only. The agent never calls Claude or
any other model.
"""

CONTRACT_VERSION = "v0.16"
# Every place the run's files name their documents takes them from here.
DOCUMENTS = {"GATE.md": "v0.6", "CONTRACT.md": "v0.16", "PLAN.md": "v2.1", "EVIDENCE_MATRIX.md": "v1.3"}

# action-surface-map — every way the agent can touch the world

> Packet document 3/10. Drafted by Claude 2026-12-11 from the code; C11 in the claim graph re-checks it by scanning the source.

| surface | can it act? | where | guard |
|---|---|---|---|
| HTTP GET to boards-api.greenhouse.io, api.ashbyhq.com | read only | [collect.fetch](../jsagent4/collect.py "host not on allow-list") | allow-list + request budget |
| write files in this folder (`data/`, `out/`, `evidence/`) | local only | `run.py` | none beyond the folder |
| append to the approvals log | records a human decision | [gate.record_decision](../jsagent5/gate.py "may not decide: only") | owner, fingerprint prefix, expiry, terminal |
| release URLs (`act`) | prints URLs; opens nothing | [gate.authorize](../jsagent5/gate.py "G5 C-LIVE") | G1–G5 |
| apply / email / message / log in / open a browser | **no code path** | [CLAIM-GRAPH C11](../CLAIM-GRAPH.md "C11") | static scan |

Earlier comparison of surfaces (JS1): [ACTION-SURFACES.md](../../js1-contract-and-watch/ACTION-SURFACES.md "Which surface my agent uses")

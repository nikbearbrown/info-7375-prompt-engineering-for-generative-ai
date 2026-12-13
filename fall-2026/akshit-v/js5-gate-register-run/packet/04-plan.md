# 04 · Plan

> Drafted by Claude Code from the files it links (2026-12-13). Every link names, in a comment, a phrase its target must contain; `scripts/check_links.py` opens each target and checks it (`packet/LINKS.md`).

The reviewed plan this run builds on is JS4's: steps with inputs, outputs and permissions, an acyclic and executable order, evidence on every edge, stop and refusal paths ([JS4 PLAN.md](../../js4-plan-evidence-memory/PLAN.md) <!-- says: "## 3. Evidence on the edges (each a condition a stranger could test)" -->), changed by a reviewer's counterexample ([section 9](../../js4-plan-evidence-memory/PLAN.md) <!-- says: "**C1, the lost update.**" -->).

JS5 adds one step after the shortlist: **the gate.** The run's order, cheap and certain checks first and Claude last ([agent5/run.py](../agent5/run.py) <!-- says: "Order (cheap and certain first, Claude last)" -->):
1. fetch the four boards (the JS2 loop and policy);
2. filter v1.2 on every posting; skip out of scope, not kept, outside the US;
3. live-check every remaining posting at its own URL;
4. Claude reads only the survivors; every claim is checked against the posting;
5. every posting gets one decision: skip, escalate, defer, refuse or eligible ([agent5/eligibility.py](../agent5/eligibility.py) <!-- says: "The order is fixed: skip, then escalate, then defer, then refuse, then eligible." -->);
6. the proposal and its fingerprint wait for me.

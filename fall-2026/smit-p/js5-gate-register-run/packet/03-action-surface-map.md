# 03 · Action-surface map

**Everything the agent can touch, and the code that limits it.**

| Surface | Allowed | Limited by | Evidence |
|---|---|---|---|
| network | GET to `boards-api.greenhouse.io`, `api.lever.co`, `api.ashbyhq.com`; no redirects | `agent.check_url`, `_NoRedirect`; mutant M7 in JS4 | disabling it is a deliberate bug the tests catch ([JS4 mutation log](../../js4-plan-evidence-memory/tests/mutation-log.md) <!-- says: "allow-list disabled" --> ); first enforced in [JS2 POLICY.md](../../js2-loop-tools-diff/POLICY.md) <!-- says: "25" --> |
| board lookups | ≤ 20 per worker per collection run; the gate's own lookups (evaluate, use-time re-check, evaluation set) are **not** counted against that budget | JS4 budget rule B2, checked against the plan | [JS4 PLAN.md](../../js4-plan-evidence-memory/PLAN.md) <!-- says: "Budget changes are checked, and admitted to be social" --> |
| files | the agent and the action write `runs/`, `memory/`, `private/`; the check scripts also write `eval/`, `evidence/`, `claims/` and generated reports | nothing writes outside this folder | `src/agent.py`, `src/use.py`, `src/*.py` |
| Claude | one summary call per run, counts and ids only | JS4 rule S2 | [JS4 PLAN.md](../../js4-plan-evidence-memory/PLAN.md) <!-- says: "Claude sees no posting text" --> |
| a tool server (JS3) | one read-only tool | its own evaluation | [JS3 TOOL-SERVER.md](../../js3-filter-tool-score/TOOL-SERVER.md) <!-- says: "score_posting" --> |
| acting on a shortlist | copy an **approved** list into `private/` | `use.py` refuses unless `gate.verify` counts | [CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md) <!-- says: "fingerprint mismatch" --> |
| apply, email, message, log in | **none** | no such code | [REGISTER.md, Never](../REGISTER.md#3-never) <!-- says: "None of them exists in the code" --> |
| pause | anyone: create `config/PAUSE` | `gate.paused()` | [REGISTER.md, Owners](../REGISTER.md#2-owners) <!-- says: "Pausing is always allowed" --> |

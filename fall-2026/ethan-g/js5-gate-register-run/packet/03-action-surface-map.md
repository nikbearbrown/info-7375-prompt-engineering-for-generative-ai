# 3. Action-surface map

Ethan Gomes · INFO 7375 · 2026-12-12

| Action | Allowed? | Where it is enforced |
|---|---|---|
| HTTPS GET to the two board hosts | Yes, within budgets | [JS2 GATE §5](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/fall-2026/ethan-g/js2-loop-tools-diff/GATE.md) <!-- says: "Allow HTTPS only, on port 443" -->, `jsagent/policy.py` |
| Any other host, or any other method | No | the same allow-list; the refusal began in [JS1](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/fall-2026/ethan-g/js1-contract-and-watch/CONTRACT.md) <!-- says: "Access any host other than" --> |
| Write files | Only to the snapshot, memory and `out/` folders, each by permission token | [JS4 PLAN §6a](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/fall-2026/ethan-g/js4-plan-evidence-memory/PLAN.md) <!-- says: "JS4's steps need more, so I approve exactly these additions" --> |
| Approve a proposal | **Only me**, in an interactive terminal | [APPROVAL.md §3](../APPROVAL.md) <!-- says: "requires an interactive terminal" --> |
| Release a shortlist | Only through the gate, after my approval and a fresh liveness check | [APPROVAL.md §3](../APPROVAL.md) <!-- says: "An approval exists" --> |
| Apply, email, message, log in | Never | [REGISTER.md §3](../REGISTER.md) <!-- says: "**apply** for a job, **email** or **message** anyone" --> |
| Run while paused | No | [REGISTER.md §2](../REGISTER.md) <!-- says: "by creating a file named `PAUSED`" --> |

How a wider action surface changes what a model does was measured in
[JS1's action-surface experiment](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/fall-2026/ethan-g/js1-contract-and-watch/experiments/action_surface/ACTION_SURFACE.md) <!-- says: "Only the action surface changes." -->.

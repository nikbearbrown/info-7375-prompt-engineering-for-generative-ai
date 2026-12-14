# Gates — Job-Search Agent 5

*Packet document 5 of 10 (Chapter 15). Each gate binds a consequential step to exact content and to a responsible decision. **[APPROVAL.md](../APPROVAL.md) is authoritative for the approval gate (A1)**; this file lists every gate in the workflow and must not contradict it. Drafted by Claude Code on 2026-12-10.*

## The gates

| Gate | What it binds | Who decides | Evidence it needs | Effect when passed | Rollback limits | Expiry | While pending |
|---|---|---|---|---|---|---|---|
| **O1: Predictions before the work** | FRICTIONAL's predictions | Me | The commit `66c5656b`, before any JS5 work | The work may start | — | — | No JS5 work |
| **O2: APPROVAL.md before the gate code** | The approval policy | Me | The commit `7591cb64`, with 0 Python files in the folder | Gate code may be written | Later changes only as dated entries (APPROVAL §8) | — | No gate code |
| **O3: The packet's pre-run documents before the code** | This file, [brief.md](brief.md), [data-boundary.md](data-boundary.md), [action-surface-map.md](action-surface-map.md), [plan.md](plan.md), [pre-mortem.md](pre-mortem.md), [REGISTER.md](../REGISTER.md) | Me | Their commit, before G1 | Code may be written | As O2 | — | No code |
| **L1: Each live run** | One run: boards, seed, run ID, date. **At most 2 JS5 live runs:** 1, plus 1 only if an actual failure requires correction (plan budgets) | **Me**, before each run | A preflight record; the request budget | At most 14 allow-listed GETs ([plan.md](plan.md), G5) | **None:** requests cannot be unsent | One run | Nothing is fetched |
| **PA: Pause** | Every supervised run, approval processing and shortlist change | **Me**, the sole owner | `config/PAUSED`, and `config/pause-log.jsonl` recording each pause and resume | While paused: nothing runs, **fail-closed** | Resuming needs my recorded authorization. *Correction (2026-12-13, review F10): not enforced by the code; deleting `config/PAUSED` by hand resumes without a log entry ([REVIEW-CHECK](../review/REVIEW-CHECK.md))* | Until I resume | Everything refuses and reports `paused` |
| **E1: Evaluation labels before the evaluation run** | `evaluation/expected.csv` | **Me** (the labels) | Its commit, before G7 | The agent may be scored against it | Labels change only by a new, dated commit; the original stays | — | No evaluation run |
| **A1: Approval of a shortlist item** | **The exact proposal fingerprint**, its scope (Anthropic and OpenAI), its observation date and the item ([APPROVAL.md §1–§3](../APPROVAL.md)) | **Me only** | P1–P7, all checked by the gate when it acts | One entry in my local shortlist, nothing else | **Yes:** revocation invalidates without deleting; a new shortlist version removes the item | The **earlier** of 24 h after approval and 24 h after observation (P4) | The item stays proposed or deferred, never auto-approved |
| **A2: Liveness at apply time** (P7) | The item at the moment of adding | The gate | A fresh listing, or an Anthropic lookup | Live: added. 404: refused | — | Checked each time it applies | Inconclusive: deferred as `liveness unknown`, never reported as removed |
| **X1: Escalation** | An item with uncertain authorization or eligibility | The agent or me flags it; **only I** record the advice | My record of the advice and its date | It can be proposed again in a **new** proposal (APPROVAL §4) | — | — | It cannot be approved in this proposal. **No one is contacted** |
| **F1: Premortem before the trigger** | The controlled-failure prediction | Me | Its commit before G10 | The failure may be triggered, on a copy | — | — | Nothing is triggered |
| **R1: Audit predictions before the review** | My audit predictions | Me | Their commit before G12 | The fresh Claude session may review | — | — | No review is requested |
| **P1: Publishing** | Commits and pushes to the public repository | **Me only.** Claude Code gives the commands and does not run them | The final audit (personal data, secrets, local paths) | The work is public | **None:** pushed history cannot be recalled ([data-boundary.md](data-boundary.md), D1) | — | Stays local |
| **S1: Sign-off** | The sign-off | **Me:** signed or withheld | The claim-to-evidence graph; "Not checked" items | Submission | — | — | Withholding is a valid result |

## What the gates do not do

- **No gate verifies my identity.** A1's `--confirm` proves which proposal version was approved, not who typed it (APPROVAL §3). That goes in the sign-off as "Not checked".
- **No gate decides eligibility.** X1 sends the question to a person; it does not answer it.
- **The order gates (O1–O3, E1, F1, R1) are kept by me, not by code.** Their evidence is git's commit order, which an auditor can check (plan G0), but nothing enforces it automatically.

## Earlier gates this builds on

- **JS2:** [GATE.md](../../js2-loop-tools-diff/GATE.md) (exits, budgets, permission policy).
- **JS4:** plan before run, premortem before trigger ([PREMORTEM.md](../../js4-plan-evidence-memory/PREMORTEM.md), committed in `eac5d175` before the race test was enabled).

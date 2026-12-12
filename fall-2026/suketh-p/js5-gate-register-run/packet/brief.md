# Brief · Job-Search Agent 5

*Claude Code drafted this brief on 2026-12-11 from the records it links to, after the run: it was first committed at 17:07:36 EST (`450749ec`), and Chapter 15 asks for it before Claude executes anything. It is the student's to confirm or correct; the last section says where that stands.*

## The task

The student's purpose, from the JS1 contract: an agent that helps find engineering roles in machine learning, AI systems and data infrastructure, and gives "a short list I can check against the posting and résumé myself" ([JS1 CONTRACT.md](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/99a744371efeab8688ee120cdab3bac0144c7c48/fall-2026/suketh-p/js1-contract-and-watch/CONTRACT.md)). On GitHub and on screen the job seeker is Alex Morgan, a fictional persona ([persona/alex_morgan.json](../persona/alex_morgan.json)).

In JS5 the one thing the student can approve is an exact batch for `approved/<proposal-id>.md`: "my local list of postings to check by hand for the fictional Alex Morgan persona" ([APPROVAL.md](../APPROVAL.md#what-i-can-approve)).

## What it is not for

The same contract says what "relevant" means: "It will not mean that the candidate meets every requirement or should apply." The agent never applies, and no list it writes is sent to anyone.

## The owner and the people it affects

- The student is the owner, the sole approver and the incident contact ([REGISTER.md](../REGISTER.md)).
- The job seeker is fictional. The employers' boards supply public vacancy information. No real reviewer's feedback has been recorded: "A consented discussion is **pending**." ([REGISTER.md](../REGISTER.md#people-consent-and-correction)).
- A person affected by a result can raise it with the student through the course's private channel or the TA; the result is set aside while the student checks it (the same section).

## Who decides what

The student decides each live run, each gate decision, the eval labels and the final ship, narrow, defer or stop decision. Claude Code proposes, builds, runs approved commands and drafts records; it approves nothing ([approvals/APPROVALS.md](../approvals/APPROVALS.md), [gates.md](gates.md)).

## When the workflow would be inappropriate

The student's register names what pauses it: "One unauthorized request, one accidental inclusion of personal data, or one hard-mismatch posting cleared for publication is enough for me to pause the affected workflow." ([REGISTER.md](../REGISTER.md#when-i-stop-and-ask)). Real personal data in the project, a request outside the allow-list, or a list sent to an employer would each fall outside this brief.

## Scope

- Boards: Anthropic and Databricks on Greenhouse, and Linear on Ashby, read at their public addresses only ([REGISTER.md](../REGISTER.md#never-list)).
- Requests: HTTPS GET only. Each live run needs the student's approval, given beforehand, for its run ID and its request cap ([approvals/APPROVALS.md](../approvals/APPROVALS.md)).
- Never: apply, email, message, log in, follow a redirect, or collect another person's data ([REGISTER.md](../REGISTER.md#never-list)).
- What the data may be and what the agent may do with it: [data-boundary.md](data-boundary.md) and [action-surface-map.md](action-surface-map.md).

## What JS5 builds on

| Assignment | What it left | Where |
|---|---|---|
| JS1 | the contract: purpose, what is in and out, refusals, the relevance rule | [CONTRACT.md](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/99a744371efeab8688ee120cdab3bac0144c7c48/fall-2026/suketh-p/js1-contract-and-watch/CONTRACT.md) |
| JS2 | the bounded loop's gate: exits, budgets, the permission policy | [GATE.md](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/9c1db189e1d5bff23827971314e870ecd8fb1bc7/fall-2026/suketh-p/js2-loop-tools-diff/GATE.md) |
| JS3 | the student's filter, used here in its v0.2 form | [FILTER.md](../FILTER.md) |
| JS4 | the plan, the evidence matrix, the memory and its gate | [PLAN.md](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/75a49e4abf6ee1857030f7c8749eea98b12ce3b9/fall-2026/suketh-p/js4-plan-evidence-memory/PLAN.md) |
| JS5 | the approval gate, the register, and a supervised live run with a controlled failure | [APPROVAL.md](../APPROVAL.md), [REGISTER.md](../REGISTER.md), [REPORT.md](../REPORT.md) |

## What counts as done

From the student's APPROVAL.md, the assignment brief and the student's two changes of 2026-12-11:

- A yes binds to one exact proposal through its SHA-256 fingerprint, scope and expiry, so a changed proposal cannot ride on an old yes.
- The gate can refuse, escalate and defer, as well as approve.
- An evaluation set, labelled by the student before any verdict, can embarrass the agent. The skip rate is reported with false keeps and false skips, and the target is at least half skipped.
- One review covers at most eight postings.
- One failure, predicted before the run, is triggered on purpose and caught by a check that shares no code with the agent. The student then reviews the corrected source evidence and makes a fresh decision, tied to the rebuilt proposal's fingerprint.
- The packet links the report's claims to their evidence, and it includes the read-only audit, the student's rulings and Gap Account, the student's final decision and the student's sign-off.

Where each stands: [REPORT.md](../REPORT.md) and [evidence.md](evidence.md).

## Confirmation

On 2026-12-11 the student wrote: "The purpose, scope, and approval authority read correctly. I’d make two changes under What counts as done." Both changes are made above: the controlled failure now ends with the student's review and fresh decision, and a new item says what the packet includes ([the student's words](../evidence/packet/2026-12-11-recovery-predictions-brief-as-pasted.txt)). At 18:07:19 EST, asked to reply "confirmed" or say what to change, the student replied "confirmed" ([as typed](../evidence/packet/2026-12-11-brief-confirmation-as-typed.txt)). That confirms the brief above as it stood in commit `4027d595`.

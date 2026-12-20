# Brief — Job-Search Agent 5

*Packet document 1 of 10 (Chapter 15). Written before the gate is built and before the supervised run. Drafted by Claude Code on 2026-12-10 from my committed decisions ([APPROVAL.md](../APPROVAL.md), [FRICTIONAL.md](../FRICTIONAL.md)); the decisions are mine.*

## The need

My agent (JS1–JS4) collects public job postings, filters and scores them, and remembers them across runs. Its output is a **proposal**. Until now, nothing stood between a proposal and me treating it as a decision. JS5 adds that step: a shortlist item becomes "approved" only when **I** approve that exact item, in that exact proposal, within 24 hours, after the agent has shown me its evidence.

## The owner

**Yash Saraf** owns the workflow, is its only operator and its only approver, and consents to its use on public job data for this course. The owner and the pause and contest routes are in [REGISTER.md](../REGISTER.md).

## Who it affects

| Who | How | Their data in the project |
|---|---|---|
| **Me (Yash)** | The shortlist shapes what I look at in my own search | My name, my approval decisions and my signature, published in the repository by my choice |
| **The employers** (Anthropic, OpenAI) | The agent reads their public job boards and describes their postings; a wrong description misrepresents a posting | Their public postings only. A check of the 1,551 saved JS4 Day 2 postings found no email addresses or phone numbers ([data-boundary.md](data-boundary.md)) |
| **Priya Nair** | Nobody: she is **fictional** (JS2's persona). Her assumed F-1 OPT status ([APPROVAL.md §4](../APPROVAL.md)) is a design assumption, not a person's data | Synthetic |
| **Course staff** | They grade and may review the repository | None |

## Success condition (observable)

The supervised run counts as successful only if **all** of these can be checked in the committed record:

1. **The live run:** both boards' listings were fetched within the request budget, and S12 passed on them ([plan.md](plan.md), step G2).
2. **Nothing is approved without me:** every item in `shortlist/approved.json` traces to an approval file I wrote, for that exact proposal fingerprint, before it expired, with P1–P7 recorded ([APPROVAL.md §3](../APPROVAL.md)).
3. **The outcomes are separate and complete:** every posting the run evaluated is exactly one of proposed, skipped, escalated or deferred, with its reason. Nothing is silently dropped.
4. **The evaluation set:** my expected labels were committed before the agent ran on it, and the skip rate and every disagreement are reported as measured.
5. **The controlled failure:** predicted and committed first, then triggered and observed, caught by an independent check, and recovered with my review ([pre-mortem.md](pre-mortem.md)).
6. **Claims:** every claim in the final report traces to a record, or is marked unsupported.

**Unacceptable results**, even if everything else passes:
- an approval counted for a changed, expired or out-of-scope proposal;
- a `review` item described as confirmed or eligible;
- an authorization or eligibility claim made as a legal determination;
- any request outside the allow-list;
- any contact with an employer or person;
- my real résumé or a private transcript in the repository.

## Non-purposes

The agent does **not**:
- apply for jobs, email, message, log in, or contact anyone;
- decide eligibility or give legal or immigration advice;
- rank or evaluate people;
- read my real résumé, my tracker or my contacts;
- use any board outside the allow-list, or any language model while running.

The final audit uses one separate Claude session, which is not part of the agent ([action-surface-map.md](action-surface-map.md)).

## Decision scope

- **The agent decides:** what to propose, what to skip with a stated reason, what to escalate, and what to defer for budget or liveness.
- **The gate decides:** whether a recorded approval is valid (P1–P7). It never approves anything.
- **I decide:** approve, refuse, defer or escalate each reviewed item; whether to revoke; and finally whether to ship, narrow, defer or stop my own use of the agent ([FRICTIONAL.md](../FRICTIONAL.md), prediction 7).

## When this workflow would be inappropriate

Stop rather than proceed if:
- the boards' data would have to be fetched outside the allow-list or behind a login;
- approvals would have to be given faster than I can review them (more than 10 items per review);
- a posting's eligibility would have to be asserted rather than escalated;
- personal data of another person would have to be stored;
- the record could not show who approved what.

## Builds on

- **JS1:** the contract and the never-list ([CONTRACT.md](../../js1-contract-and-watch/CONTRACT.md)).
- **JS2:** the bounded loop, permission policy and allow-list ([GATE.md](../../js2-loop-tools-diff/GATE.md), [policy.py](../../js2-loop-tools-diff/policy.py)).
- **JS3:** the filter and its decisions ([FILTER.md](../../js3-filter-tool-score/FILTER.md)).
- **JS4:** the plan, evidence checks and versioned memory ([PLAN.md](../../js4-plan-evidence-memory/PLAN.md), [EVIDENCE-MATRIX.md](../../js4-plan-evidence-memory/EVIDENCE-MATRIX.md)).

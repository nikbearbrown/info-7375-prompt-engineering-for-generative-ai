# 10 · Transfer reflection and decision

Packet: [01 brief](01-brief.md) · [02 data-boundary](02-data-boundary.md) · [03 action-surface map](03-action-surface-map.md) · [04 plan](04-plan.md) · [05 gates](05-gates.md) · [06 premortem](06-premortem.md) · [07 evidence](07-evidence.md) · [08 artifact](08-artifact.md) · [09 audit-note](09-audit-note.md) · **10 transfer-reflection**

## What the record says, before my decision

*(Claude Code's summary of the record, so the decision below can point at it.)*

| For relying on it | Against relying on it |
|---|---|
| It skipped 94.7% of 1,057 postings, and all 25 real must-skip items ([../eval/RESULTS.md](../eval/RESULTS.md)) | It shortlisted only Palantir jobs (44 of 44), and 31 of 44 need a clearance or "U.S. Person" |
| The gate refused every bad case it was given: a closed posting (A7), a changed proposal (A2), a replay (A9), a shell without a terminal (A1), and after the fix a SEEDED proposal (A4) ([../controlled-failure/README.md](../controlled-failure/README.md), [../gate-evidence/](../gate-evidence/)) | Five made-up postings that lie in their fields got through the filter and the flag. Only my reading catches them ([../eval/RESULTS.md](../eval/RESULTS.md)) |
| Every number in the report is recomputed from a record ([../CLAIMS.md](../CLAIMS.md)) | The reviewer found a gate bug I had missed (SEEDED proposals could reach the real list). It is fixed, but the fix was not reviewed again ([09-audit-note.md](09-audit-note.md)) |
| My recovery after the controlled failure worked as I predicted | The flag missed 4 of 19 clearance postings. "Live" means "in the board's list", not "open". The persona is fictional, so nothing is shown about a real candidate |

## My decision

**NARROW.** *In my own words:*

> I would use this agent only as a first filter, not to decide which jobs I should apply for. I would read every posting myself,
> especially anything involving work authorization or security clearance. The five constructed postings that passed the filter
> showed me that I cannot rely on it to catch everything.

Evidence: the five fool attempts in [../eval/RESULTS.md](../eval/RESULTS.md); the clearance flag catching 15 of 19
([../CLAIMS.md](../CLAIMS.md), C6b).

## One task I will hand to an agent more readily after this work

> I would let an agent remove clearly unsuitable postings and explain why it skipped them, as long as I can check its reasons.

Evidence: 1,001 of 1,057 skipped, each with the rule that failed; 25 of 25 real must-skip items skipped ([../eval/RESULTS.md](../eval/RESULTS.md)).

## One task I will keep practicing myself

> I will decide whether a job is actually right for me and whether I meet its requirements.

Evidence: the 7 escalated postings that only a candidate can answer (REGISTER.md section 5), and my own Gap Account
([09-audit-note.md](09-audit-note.md)).

## The decision that stays human

*(Not answered separately. My answer just above, deciding whether a job is right for me and whether I meet its requirements,
is that decision. The controlled recovery I cite is in [../controlled-failure/README.md](../controlled-failure/README.md).)*

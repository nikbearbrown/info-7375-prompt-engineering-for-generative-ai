# Brief: what this workflow is for, whose it is, and what would make it wrong

*Packet document 1 of 10. Its job: the need, the owner, who is affected, the observable success state, the non-purpose and the decision scope.*

**Next:** [data-boundary](data-boundary.md) → [action-surface map](action-surface-map.md) → [plan](plan.md) → [gates](gates.md) → [pre-mortem](pre-mortem.md) → [evidence](evidence.md) → [artifact](artifact.md) → [audit-note](audit-note.md) → [transfer-reflection](transfer-reflection.md).

## The need

- **The problem.** JS1–JS4 built an agent that watches three public job boards for **Priya Nair**, a fictional Boston-based new graduate (JS1 persona). It scores the postings (JS3 filter v1.1) and keeps dated, checked evidence about them (JS4).
- **What it lacks.** Its output is a *shortlist*, and a shortlist is a proposal. Nothing yet decides **who says yes to it, to what exactly, until when, and what that yes permits**.
- **The task.** Put a human gate between "the agent proposes" and "this list is used". Write down the rules about data and people, then run the whole thing once under supervision, with one failure triggered on purpose.

## Owner and decision scope

- **Owner:** **Aditya Raj**. He owns the rules, is the only reviewer, and is the person who can pause the agent ([REGISTER §2](../REGISTER.md#2-owners-who-decides-who-can-pause)).
- **Whose search it is.** Priya is fictional, so Aditya operates the agent on her behalf. Questions addressed to her go to him and stay open.
- **What he decides:**
  - whether one exact proposal is worth Priya's reading time ([APPROVAL.md §1](../APPROVAL.md#1-what-an-approval-permits-and-what-it-never-permits));
  - the six defaults in [APPROVAL.md §14](../APPROVAL.md#14-decisions-awaiting-aditya-the-consolidated-review);
  - whether the recovery from the controlled failure is acceptable;
  - which reviewer findings are genuine;
  - ship / narrow / defer / stop;
  - whether to sign.
- **What Claude Code does:** it drafts, implements, runs and checks. It decides none of the above.

## Who is affected

| Who | How | Where it's handled |
|---|---|---|
| Aditya | his name, labels and decisions are in the packet | [REGISTER §4](../REGISTER.md#4-people) |
| Priya | fictional. Nobody's job search changes. | [REGISTER §4](../REGISTER.md#4-people) |
| Databricks, Figma, Notion | their public postings are characterized ("absent from a verified-complete board", "explicit requirement", "conflicting") | [REGISTER §4](../REGISTER.md#4-people), the contest route |

## Success: observable, not narrated

The run succeeds when **all** of these hold, and each maps to evidence:
1. **The proposal.**
   - One proposal exists, with its fingerprint, scope, expiry and attention budget.
   - Its view shows every fingerprinted value ([artifact](artifact.md); `test_view_embeds_exact_object` in [evidence §2](evidence.md#2-tests)).
2. **The gate cases.** The gate returns the specified status for each requested case ([gates](gates.md), the test matrix):
   - an unchanged approval, a changed posting and a changed scope;
   - the expiry boundary, an unauthorized reviewer, refusal, deferral, escalation and overflow.
3. **The evaluation set.** The frozen set runs, and its skip count, denominator and disagreements are reported from saved rows ([evidence §4](evidence.md#4-the-frozen-evaluation-set)).
4. **The controlled failure.** It was predicted in writing, then triggered. The independent check caught it, and the recovery is reviewed ([evidence §3](evidence.md#3-the-controlled-failure-casebook)).
5. **The claims.** Every consequential claim in the final report traces to a record, or is marked unsupported ([claims/CLAIMS.md](../claims/CLAIMS.md)).
6. **Aditya's records.** His decision on the proposal, and his sign-off or withholding, are recorded in his own words ([audit-note](audit-note.md)).

**Unacceptable results (any one fails the run):**
- an approval that counts for a changed proposal;
- an approval by anyone other than Aditya;
- a claim that a job is live today;
- any network request, contact or application;
- a planted defect that reaches an approved list;
- a number that cannot be recomputed from saved rows.

## Non-purpose

The workflow does **not**:
- decide whether Priya is eligible for a job;
- tell her to apply;
- contact any employer, recruiter or person;
- fetch anything;
- rank people;
- claim that any posting is open today.

A covered item means "worth reading, as observed on 2026-12-06", and nothing more.

## When this workflow would be inappropriate

- **If its inputs were a real person's private data.** The real résumé, tracker or contacts would need consent, and a different data boundary. They are excluded ([REGISTER §1](../REGISTER.md#1-data-every-source-and-file)).
- **If the list were used as an eligibility decision.** The screen cannot read what a job really is. The planted keyword-stuffing case P05 fooled it ([evidence §4](evidence.md#4-the-frozen-evaluation-set)).
- **If the captures were treated as current.** They are a 2026-12-06 observation.

## Context carried from JS4

- **S50's history.** JS4's versioned memory records S50 as `first_observed_by_watch` at 2026-11-10T23:21:15Z. Its facts are sourced to `/jobs/24/…` (`js4-plan-evidence-memory/memory/versions/seen.v0007.json`, at `936294af`).
- **How JS5 uses it.** JS5's code does not read that memory. It reads the 2026-12-06 capture directly, and the memory is cited here only as history.

# TraceCase — sign-off

**SIGNED — NARROW.**
**Date:** 2026-12-19 · **Reviewer:** Ashwin Sunil Thankachan

> *Until this date the file was an unsigned, AI-assisted evidence summary that granted no release
> authority and said so in its first line. The sections headed "Ashwin's sign-off" below are his,
> written by him and unedited. The two sections marked as the assistant's are the evidence summary
> that draft contained, kept because they state their own limits.*

---

## Ashwin's sign-off, 2026-12-19

> **Date:** December 19, 2026
> **Reviewer:** Ashwin Sunil Thankachan
> **Decision: SIGNED — NARROW**
>
> I am signing off on TraceCase as a supervised incident investigation, evidence verification and
> proposal review system within a controlled environment.
>
> I am withholding authorization for autonomous remediation and production deployment.
>
> **What I personally checked:**
>
> 1. I inspected the proposal and supporting evidence for `dev-stale-cache-01-live-06` using the
>    gate show and evidence commands. I reviewed the deployment history, cache TTL change and the
>    discrepancy between the catalogue price of 24.50 and the charged price of 19.99.
>
> 2. I personally approved reverting `dp-0002` as a temporary mitigation within the sandbox using my
>    terminal. I explicitly distinguished reducing the stale-price window from fixing the underlying
>    cache invalidation issue.
>
> 3. I deliberately changed the cited evidence using `tracecase change-demo` and attempted release.
>    I observed the fingerprint mismatch and confirmed that the gate refused the release.
>
> 4. I restored the original evidence, checked that the fingerprints matched again, verified that
>    `approval_is_spent` returned `True`, and attempted release again. The gate refused with exit
>    code 2. This confirmed that restoring evidence did not restore the previous authorization.
>
> 5. I reviewed the evaluation results, claim-support judgments, diagnosis verdicts, audit findings
>    and documented limitations. I accepted responsibility for the final decisions recorded against
>    the rubric.
>
> **What I have not checked:**
>
> - Production deployment or real customer workloads.
> - Generalization across different models and independent human evaluators.
> - Execution on a second independent machine.
> - Every possible configuration change outside the fingerprint's inputs.
> - Authentication of the person operating the approval terminal.
> - The final recording, recording accessibility and Canvas submission package, which remain
>   outstanding.
>
> I distinguish the commands I personally executed from additional automated and independent
> verification recorded elsewhere in the project.
>
> **What I am not claiming:**
>
> I am not claiming production readiness, reliable autonomous diagnosis, superiority over the
> baseline, complete failure detection or that citation verification establishes factual
> correctness.
>
> My decision is based on the demonstrated behavior of the control mechanisms and the limitations
> exposed by the evaluation. I retain responsibility for judging whether the evidence is sufficient,
> whether a proposed action is appropriate and whether the remaining risks are acceptable.

### Where each of his five checks is on disk

*Added by Claude Code, so the sign-off can be audited rather than believed. Not his words.*

| his check | the record |
|---|---|
| 1 — inspected the proposal and the evidence, incl. 24.50 against 19.99 | `ev-0057`, the `order.persist` span in [evidence/runs/dev-stale-cache-01-live-06/evidence.json](evidence/runs/dev-stale-cache-01-live-06/evidence.json), carrying `catalog_item.price: "24.50"` beside `price.charged: "19.99"`. It is the only record in the run showing the price was **wrong** rather than merely **old** — and the agent collected it and did not cite it |
| 2 — approved `dp-0002` as a temporary mitigation | [evidence/approvals/ap-0001.json](evidence/approvals/ap-0001.json), 2026-12-17T17:10:24Z, gate-log entry 21. His statement names the mitigation/fix distinction in his own words |
| 3 — changed the cited evidence, release refused | gate-log entry 22, `fingerprint_changed`, 17:11:38Z. Live fingerprint `21b4146f54ff7bde…` against approved `1840cf232a7c3086…` |
| 4 — restored, fingerprints matched, still refused | [docs/CONTROLLED-FAILURE-RECOVERY.md](docs/CONTROLLED-FAILURE-RECOVERY.md); `mismatched: []` in `evidence/controlled-failure/dev-stale-cache-01-live-06/history.jsonl`; live fingerprint back to `1840cf232a7c3086…`; gate-log entry 23, `approval_spent`, exit 2, 2026-12-18T01:38:11Z. `agent/gate.py:941` is the `approval_is_spent` he ran |
| 5 — reviewed the results and the judgements | 35 of 35 claims and 30 of 30 verdicts, `scored_by: "Ashwin"` in 32 label files; six audit rulings in [packet/audit-note.md](packet/audit-note.md) §2; the Gap Account signed off in §5 with a seventh gap added |

**His scope matches R1, R3 and R4 exactly.** Supervised investigation, evidence verification and
proposal review, in controlled environments; autonomous remediation and production deployment
withheld. Four decisions taken separately on the same day, none contradicting another.

---

## The assistant's evidence summary, and its limits

*Written by Claude Code. Kept because the sign-off above refers to it, and because it states what it
cannot establish.*

### Observed in the human gate demonstration

Reviewer-01 inspected the price discrepancy in `ev-0057` and approved reverting `dp-0002` only as a
temporary sandbox mitigation. Reducing the cache lifetime leaves the invalidation problem unresolved.
Changing `ev-0055` moved the fingerprint from `1840cf232a7c` to `21b4146f54ff`. Release refused.
After restoration, both cited records verified again. The second release attempt returned exit 2
because `ap-0001` remained spent. See [the gate record](packet/gates.md) and
[the audit history](evidence/approvals/gate-log.jsonl).

### Independent checks and their limits

The assistant verified the frozen file hashes, the four scored reports, offline replay, the
read-only API and console navigation. **These checks do not establish that the student personally
ran every command.** The model produced zero correct diagnoses across 14 held-out agent runs,
including five abstentions and two runs without answers. Only two of eleven held-out claims were
fully supported. See [the results](eval/FINAL-RESULTS.md).

### Not checked in this review

- Production behavior, real customer data, production rollback and out-of-band configuration changes.
- Generalization to other models or workloads, or agreement between independent human scorers.
- The final recording, its access permissions and the uploaded Canvas archive.
- The latest Docker integration and full browser suite in the independent review environment.
  The original implementation report and this review used different execution environments.

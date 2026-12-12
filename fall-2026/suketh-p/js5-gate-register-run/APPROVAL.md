## `APPROVAL.md`

**Owner** Suketh Reddy Produtoor  
**Date** 11 December 2026  
**Status** Initial gate policy. Batch decision pending.

### What I can approve

I can approve one exact batch for `approved/<proposal-id>.md`, my local list of postings to check by hand for the fictional Alex Morgan persona. I want to find the kind of work I look for myself, including model serving, ML infrastructure, and data platforms. A role can fit that scope even if it uses a different stack from mine.

I’m carrying forward JS1’s role scope, JS2’s read-only access policy, JS3’s distinction between mandatory and preferred qualifications, and JS4’s practice of binding an approval to the record I reviewed. [JS1 contract](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/99a744371efeab8688ee120cdab3bac0144c7c48/fall-2026/suketh-p/js1-contract-and-watch/CONTRACT.md) · [JS2 gate](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/9c1db189e1d5bff23827971314e870ecd8fb1bc7/fall-2026/suketh-p/js2-loop-tools-diff/GATE.md) · [JS3 filter](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/ae850602c36e548ef255c082acd3555a6c558498/fall-2026/suketh-p/js3-filter-tool-score/FILTER.md) · [JS4 plan](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/75a49e4abf6ee1857030f7c8749eea98b12ce3b9/fall-2026/suketh-p/js4-plan-evidence-memory/PLAN.md)

Each proposal records the **action, target, reason, effects, evidence, and rollback**. It names the boards, capture run and time, filter version, persona hash, batch number, deferred keys, and expiry. For every item it records the posting ID, title, URL, decision-relevant content hash, and evidence for liveness, location, work authorization, and pay. If I withdraw a published batch, I’ll mark it superseded and retain the decision receipt.

### Run scope

| Run | Scope |
|---|---|
| **R3** `2026-12-11-live-1` | One GET each for Anthropic, Databricks, and Linear. Three requests, five seconds each, and 30 seconds overall. |
| **R4** `2026-12-11-lookups-1` | Up to 15 remembered-but-unlisted postings and one listed control per Greenhouse board. Seed `20261210`. Maximum 32 requests, one attempt each, at least one second apart, with a five-second timeout. |
| **R5 and R6** | Check the first batch’s Greenhouse postings at their individual endpoints under the recorded approvals. Each run has a 10-request cap. R6 rechecks the same postings at least three hours after my gate decision. |

My network approvals cover the named reads. Publishing a batch requires a separate decision. The inherited runner can report `incomplete` when the run has no state-write approval, so I’ll use the per-board trace to determine which captures succeeded. See `approvals/APPROVALS.md`.

### When my approval counts

I’m the sole approver. My dated decision names the proposal ID, SHA-256 fingerprint, scope, expiry, and a single-use decision ID. I’ll review up to **eight postings per batch**, carrying forward my JS4 limit. Overflow stays queued for a fresh review and decision.

The proposal expires **24 hours after issue**. At publication, the liveness evidence must be **at most six hours old**. For Greenhouse, I require a valid 200 response that names the exact posting ID. A 404 means the posting was unavailable at that endpoint at the recorded time. A timeout, redirect, malformed response, or wrong ID leaves its status unverified. For Linear, I require the posting to appear as listed in a same-day capture and record the result as **listed as of the capture time**.

The fingerprint covers the canonical proposal JSON, including the ordered postings, evidence references and hashes, scope, expiry, and publication target. The later lookup timestamp belongs in the recheck receipt. If a recheck finds a material change to the posting, the revised proposal gets a new fingerprint and comes back to me.

| Outcome | My rule |
|---|---|
| **REFUSED** | I decline the proposal, the approval is expired or reused, the approver or scope differs, the fingerprint changes, or evidence shows an unavailable posting or a hard eligibility mismatch. |
| **ESCALATED** | Sponsorship language is qualified, contradictory, or unclear for the specific role. I review the full wording and decide if I need clarification from the employer’s recruiting team. |
| **DEFERRED** | The batch is awaiting my decision, the evidence is stale or unavailable, the location needs clarification, the review budget is full, or the project is paused. |
| **APPROVED** | My decision matches the exact proposal, the required evidence checks pass, and the batch is within scope and budget. The gate writes the local list once and records the receipt. |

If several conditions apply, I’ll use refusal first, then escalation, then deferral, and record each item’s reason. If I want to proceed with a smaller batch, I’ll review its new fingerprint.

### What I check on each posting

- **Location.** I’ll read the location field and relevant remote, hybrid, office, or travel terms. A country-ambiguous `Remote` goes to review.
- **Authorization.** The fictional persona may need employer sponsorship in the future. An explicit incompatibility is a skip. Qualified or conflicting wording goes to escalation. If the posting is silent, I can include it in the manual-review list only if I explicitly acknowledge **sponsorship unknown** in my decision. I’d verify it before acting.
- **Pay.** I’ll use the posted amount, currency, period, and location qualifier where available. I’ll preserve the source text for placeholders such as `$1 to $2 USD` and flag the pay as unverified. Missing pay stays **pay not stated**.
- **Evidence.** Each check points to the saved response, its hash, and the relevant field or passage. I count a separate parser that reads the raw responses and imports no `jobwatch` code as independent recomputation of the recorded facts. For wording that needs judgement, I’ll read the original passages myself on three to five shortlisted postings.

### Evaluation and change test

Before I see the filter’s verdicts, I’ll label up to **12 live candidates** with a decision and reason. I’ll look for three confirmed unavailable postings, three location mismatches, two explicit authorization mismatches, two keyword-only matches, and two genuine keep controls. If the live data has fewer cases in a group, I’ll record the actual count. Any constructed examples will carry a `PLANTED` label and have their own results.

I’ll report **skipped ÷ evaluated** for the challenge set and the full live run. I’ll show deferred and escalated counts, false keeps, and false skips alongside the rate. My target is at least half skipped. I’ll review any case where the agent kept a posting that the evidence says should be skipped.

My pre-code gate test changes one field in a synthetic posting from `Boston, MA` to `London, UK` after approval. The posting ID stays the same. The expected result is **REFUSED** under the old fingerprint, with no publication of the changed batch. R6 will show what the actual recheck finds. If I reopen a rule after reviewing the results, I’ll record the date, commit, evidence, and wording before and after the change here.

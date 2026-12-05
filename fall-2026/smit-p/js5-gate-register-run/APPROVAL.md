# APPROVAL — what a "yes" means for Job-Search Agent 5

**Version 1.0 · 2026-12-03 · written before any gate code exists**

## Executive summary

The agent ends with a shortlist of job postings. A shortlist is a proposal, not a decision. This
document says exactly what a person approves when they say yes: which postings, from which boards,
collected when, and for how long the yes holds. The yes is tied to a fingerprint of that exact list,
so if even one posting changes, the old yes no longer counts. It also says when the gate must say
no, when it must say "not yet", and when it must say "this needs someone else". Finally, it
describes a set of postings built to embarrass the agent, which the agent must skip.

**Provenance.** Smit P. chose the approver, the escalation contact, the expiry and the attention
budget on 2026-12-03 from options Claude offered; Claude wrote them up. Details Claude had to define
are marked **[defined by Claude]**. The candidate is the fictional persona Aarav Patel (Job-Search
Agents 1–4).

## 1. The proposal

A proposal is one JSON file, `runs/<run>/proposal.json`, holding:

| Field | Meaning |
|---|---|
| `items` | the exact shortlist: for each posting, board, id, title, location, URL, and every claim with its quote or `not stated` (live, US location, sponsorship stance, pay, years, level) |
| `scope` | the boards collected, the run id, the collection time of each board's response, and the SHA-256 of each raw response |
| `created_at`, `expires_at` | the proposal's creation time; expiry = creation + **72 hours** (Smit's choice) |
| `filter_version`, `agent_version` | which written filter and which code produced it |
| `fingerprint` | SHA-256 of the canonical JSON of everything above (sorted keys, no whitespace) **[defined by Claude]** |

## 2. The approval predicate

An approval is a separate file, `runs/<run>/approval.json`: `{approver, decision, fingerprint,
decided_at, items_reviewed, note}`. It **counts** only if all of these hold when it is used:

1. `approver` is **Smit P.**, the only person who may approve. The agent may never approve, and
   neither may Claude, a TA or anyone else.
2. `decision` is `approve`.
3. `fingerprint` equals the fingerprint recomputed from the proposal file **as it is now**.
4. The current time is before `expires_at`.
5. Every item was reviewed: `items_reviewed` lists exactly the proposal's items, and there are no
   more than the attention budget (section 6).
6. Every item passed the gate checks (section 3) at proposal time.

It **stops counting** when any of these changes: one posting added, removed or edited (fingerprint);
72 hours pass; the scope changes (another board, another run); or a posting fails its liveness
re-check when the approval is used (the yes was for a live job).

## 3. Refusal, deferral, escalation

For each posting the gate returns exactly one of four answers **[defined by Claude]**:

| Answer | When | What happens |
|---|---|---|
| **propose** | passes every check below | goes into the proposal for Smit's review |
| **refuse (no)** | dead (the single-posting lookup does not return 200 today); location not in the US; the posting says it will not sponsor; years required ≥ 4; filter rejects | skipped, with the reason and its evidence |
| **defer (not yet)** | a claim the decision rests on is `not stated` or unclear (years not stated, level "decided later"); or the queue is longer than the attention budget | held for a later review; never approved by default |
| **escalate (needs someone else)** | the posting's text speaks about work authorization or sponsorship in a way that is not a plain yes or no (for example "work authorization required, CPT/OPT accepted") | sent to a **course TA** (Smit's choice) with the quote; the agent does not interpret visa terms |

Whole-proposal answers: Smit may **approve**, **refuse** or **defer** a proposal. Approving part of
one is not allowed: he refuses it, and the agent builds a new proposal with a new fingerprint.

## 4. A fingerprint demonstration (required)

After a real approval, one posting in the proposal will be changed and the approval re-checked.
The expected result: **the approval no longer counts**, with the reason "fingerprint mismatch".

## 5. An evaluation set that can embarrass the proposal

`eval/embarrass.json` lists real postings the agent **must skip**, each with the reason and the
evidence that it should be skipped. At minimum:

| Kind | What it tests |
|---|---|
| dead posting | a posting memory remembers as listed, which the source now says is gone |
| location mismatch | a software engineering job outside the US |
| authorization mismatch | a posting that says it will not sponsor, or requires authorization the candidate lacks |
| keyword-only match | a posting that matches résumé words but whose own text does not support the claims (skills only in "e.g." lists, years or level not stated) |

The run reports the **skip rate**: postings answered refuse, defer or escalate, divided by postings
evaluated. A healthy run skips at least half. The report also says what happened when the agent was
deliberately fed postings meant to fool it.

## 6. Attention budget

One honest review covers at most **10 items** (Smit's choice). If more than 10 postings pass, the
proposal holds the first 10, ordered by score and then by id **[defined by Claude]**. The rest are
**deferred** to a next proposal, listed by id in the report, and never approved with the first.

## Change log

| Version | Date | Change | Why | Who decided |
|---|---|---|---|---|
| 1.0 | 2026-12-03 | first version, before any gate code | — | Smit P. (choices), written up by Claude |
| 1.1 | 2026-12-04 | condition 6 now **enforced** in code (it was written above but not checked); the use-time live re-check is the **default** and its result is **recorded**; a second binding (the proposal file's raw SHA-256) is checked when an approval records it. The evaluation set lives in `src/embarrass.py` with results in `eval/embarrass-results.json`, not `eval/embarrass.json` as section 5 says | the cold review (AUDIT-NOTE.md, findings 1, 6, 10, judged genuine by Smit; the file name is a factual correction) | Smit P. (verdicts), written up by Claude |

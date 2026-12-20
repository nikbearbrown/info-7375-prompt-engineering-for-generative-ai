# APPROVAL — the gate between a shortlist and acting on it

Yudan Zhou (@yudanzhou) · INFO 7375 · 2026-12-13

Written **before** `agent/gate.py` exists. The commit that adds this file comes before the gate code.

## 0. What is being approved, and what is not

The agent produces a **proposal**: a short list of postings it thinks Mira (the fictional persona) could apply to. Approving it means one thing only: **"I, Yudan, have reviewed these exact items and agree they are worth Mira's time to open and consider."** The agent does nothing after an approval except write `approved-shortlist.md`. It never applies, emails, messages or logs in; any application would be done by a person, outside the agent.

## 1. The proposal

`python -m agent.gate propose --run <run>` writes `runs/<run>/proposal.json`:

| Field | What it holds |
|---|---|
| `items` | at most **10** postings (the attention budget, §6): board, id, title, location, URL, the filter v4 decision, score and claims, the SHA-256 of the posting's text as fetched, and the liveness evidence (§5) |
| `scope` | which boards (the 4 on the allow-list), which run, and when their listings were fetched |
| `created_at`, `expires_at` | expiry = **24 hours** after the listings were fetched. Job boards change daily (JS4: 334 of 1,566 postings gone in 25 days) |
| `queue` | how many more postings passed the filter but were not put in front of the reviewer |
| `fingerprint` | SHA-256 of the canonical JSON of `scope`, `expires_at` and, for each item, board, id, title, location, URL, decision and **text hash** |

The proposal is built from today's live listings only, never from memory alone.

## 2. Who may approve

`config/approvers.json` lists who may give an approval: **`yudan` only**. The agent, Claude, and any name not in that file cannot. An approval is a file in `approvals/` written by:

```
python -m agent.gate decide --proposal runs/<run>/proposal.json --as yudan --decision approve --confirm <first 12 characters of the fingerprint>
```

`--confirm` makes the yes **a yes to something specific**: the approver must type the fingerprint that the review printed. A wrong or missing prefix writes nothing. Claude does not run this command; Yudan runs it in her own terminal.

## 3. The approval predicate

`python -m agent.gate check --proposal runs/<run>/proposal.json` answers APPROVED only if **all** of these hold:

| # | Condition | If it fails |
|---|---|---|
| P1 | an approval record exists whose fingerprint equals the fingerprint **recomputed now** from the proposal file | REFUSED: "proposal changed since approval" (or DEFERRED if there is no decision yet) |
| P2 | the approver is in `config/approvers.json` | REFUSED |
| P3 | the approval was given before `expires_at`, and now is before `expires_at` | REFUSED: expired |
| P4 | the scope's boards are all on the allow-list, and the listings in scope were fetched in this run | REFUSED |
| P5 | the approval has not been revoked (`approvals/revoked.json`) | REFUSED |
| P6 | every item passes the item rules (§5) | REFUSED for that proposal; the failing items are named |

**What makes an approval stop counting:** the proposal file changes in any fingerprinted field (one title, one URL, one posting's text); the expiry passes; it is revoked; or a re-check (`check --recheck`) finds an item dead.

## 4. Refusal, deferral, escalation

| Outcome | Meaning | When |
|---|---|---|
| **REFUSED** | no | any of P1–P6 fails, or the approver refuses |
| **DEFERRED** | not yet | no decision has been recorded; or the evidence is older than 24 h; or the approver chose `defer`. Items beyond the attention budget are always deferred to a later review |
| **ESCALATED** | this needs someone else | an item's only evidence about work authorisation is the posting's own sentence saying it sponsors (JS4 R5: such a sentence can be false and no check here can tell), or the posting names F-1, OPT, CPT or STEM OPT. The person who can judge is the university's international student office, or the employer's recruiter, asked **by Yudan**. The agent contacts nobody. Escalated items are removed from the proposal and listed separately |

## 5. Item rules (P6)

An item may stay in a proposal only if:
- **live**: for Greenhouse and Lever, its own posting URL returned 200 today (a lookup, not just the listing); for Ashby, which has no per-posting endpoint in this project, it was in today's listing and is labelled `listing-only`;
- **in the US**: the separate location check says `us` (not `insufficient`, not `partly`);
- **not ruled out**: filter v4 did not reject it, and it does not require citizenship or a clearance;
- **not escalated** (§4).

## 6. Attention budget

One honest review covers **10 items**. For each, I open the URL, read the claims table, and check the location and the authorisation sentence: about 3 minutes each, 30 minutes in total. When more postings pass the filter, the agent puts the 10 highest-scoring in the proposal and reports the rest as `queue`; they are **not** approved by approving the 10. A later review gets a new proposal with a new fingerprint.

## 7. An evaluation set that can embarrass the proposal

`eval/eval-set.jsonl` lists postings the agent **should skip**, each with its reason and source:

| Kind | Source |
|---|---|
| dead: listed in memory, gone on the board | real: the four Databricks postings that returned 404 on 2026-12-05 |
| location mismatch: an analyst title outside the US | real postings from today's run |
| authorisation mismatch: requires citizenship or a clearance | real postings from today's run |
| keyword-only: matches the words but is senior, or "excel" as a verb | real postings, and fixtures |
| fooled on purpose: a posting that says it sponsors visas; a title stuffed with every keyword | **fixtures I write**, labelled as fixtures |

`python -m agent.evalset` runs every item through the same rules as the proposal and reports, for each, skipped or not, and by which rule. I report two skip rates: over **everything the agent evaluated today** (all postings fetched), and over **the evaluation set**. A healthy run skips at least half of what it evaluates. Every item the agent does **not** skip is a finding, written up in `EVAL.md`.

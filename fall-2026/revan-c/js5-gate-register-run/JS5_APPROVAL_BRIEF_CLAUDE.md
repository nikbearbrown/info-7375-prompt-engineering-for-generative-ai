# JS5 design brief (Claude, 2026-12-12). This is not APPROVAL.md

I wrote this so Revan can write APPROVAL.md. **It is not APPROVAL.md.** The assignment says to write APPROVAL.md before building the gate, so Revan writes it and commits it before any JS5 code. After that, Claude reviews it as first reviewer, the same way GATE.md, FILTER.md and PLAN.md were handled. Every "Decide:" line is still open. SOURCES.md should cite this file as Claude's contribution.

Due: **Sun 2026-12-13, 11:59 pm ET.** Course folder: `fall-2026/revan-c/js5-gate-register-run/`. Zip: `Chonnad_Revan_INFO7375_JS5.zip`.

## Facts from the repo I checked on 2026-12-12

- JS4 memory `state/js4/postings.json` (v4, from 2026-11-29) has 243 records. Of the 183 `present_at_fetch` records, **4 are `kept`** (Klaviyo 2, Patch My PC 2) and 179 are rejects. That is a skip rate of about 98% on old data. A fresh fetch will give a different count, so don't put this number in APPROVAL.md as a result.
- The JS3 shortlist (`runs/js3/shortlist/`) already contains material that can embarrass the agent, all from Revan's own reviewed labels:
  - **Dead posting:** `klaviyo:7855793003` was kept by JS3 and was `gone_from_listing` on JS4 day 2.
  - **Authorization and location mismatch:** Patch My PC A38/A41 were kept with score 7. The saved text says they are not eligible for visa sponsorship, and the remote-state list leaves out Massachusetts.
  - **Keyword-only match:** A07 `klaviyo:8041054003` passed the filter, but it asks for 3+ years of experience. v1 has no rule about years required.
- JS2 `jsloop/` already has an exact-URL allow-list, a GET-only policy and a budget. JS4 `jsmemory day2-live` refuses unless memory is at its baseline version (v4 now). So a third live day means either a new `day3` path or a separate JS5 fetch. **Decide.**
- **Hygiene problem:** `.mcp.json` routes the JS3 server through `tools/mcp_tap.py --log runs/js3/transcripts/claude_code_session.jsonl`. Every Claude Code session that starts in this folder appends lines to that **committed JS3 evidence file**. It gained 8 lines today. This belongs in REGISTER.md (data you did not intend to keep), and it should be fixed before JS5 runs, for example by pointing the log at an ignored path.

## 1. The proposal (what a "yes" is a yes to)

Suggested proposal record `runs/js5/<run>_proposal.json`:

| Field | Content |
|---|---|
| `items[]` | for each shortlisted posting: `board`, `id`, `title`, `absolute_url`, `sha256` of the posting's canonical JSON taken from the raw body, filter version + fate, and the claim labels |
| `scope` | the board list (allow-list URLs), `observed_at` of each body, body sha256 |
| `created_at`, `expires_at` | **Decide** the expiry: e.g. 24 h after the newest `observed_at`, since postings disappear (JS4 saw 60 of 215 go in 19 days) |
| `evaluated`, `skipped`, `skip_reasons` | counts used for the skip rate |
| `fingerprint` | sha256 over canonical JSON (sorted keys, ASCII, no whitespace) of `items` + `scope` + `expires_at`. It does **not** cover `fingerprint` itself or the approval |

**Decide:** does the fingerprint cover the posting **text** (sha256 of each posting) or only the IDs? If it covers only IDs, an edited posting rides on an old yes. The assignment asks you to "show what happens when one posting changes", so posting-content hashes are the natural choice.

## 2. Approval predicate (suggested conditions; Revan words them)

An approval `runs/js5/<run>_approval.json` = `{fingerprint, approver, decision, scope, approved_at, note}`. It **counts** only if all of these hold:

1. `approver` is on an owners list that the gate reads from a file, not from the proposal itself (**Decide** who: Revan only?).
2. `approval.fingerprint` equals the fingerprint **recomputed** from the proposal's items, not copied from the proposal's own field.
3. `now < expires_at`, and `approved_at < expires_at`.
4. The approval's scope equals the proposal's scope (same boards, same date).
5. Every item's posting hash still matches the raw body the gate re-reads. **Decide:** re-read the saved body only, or also do a live re-fetch at approval time (that is the "is it still live" check).
6. The decision is typed as the fingerprint prefix, not `y`. A bare "yes" cannot be reused.

It **stops counting** when: it expires, any posting changes, a posting is gone from a later fetch, the owners list changes, or Revan revokes it (a revocation record).

## 3. The gate's outputs

| Output | When (suggested) | Exit |
|---|---|---|
| `approved` | predicate holds | 0 |
| `refused` | fingerprint mismatch, expired, wrong approver, scope mismatch, posting changed | **Decide** codes |
| `deferred` ("not yet") | queue longer than the attention budget; an item has an `insufficient` claim on a must-have (location, authorization); the body is older than X | |
| `escalated` ("needs someone else") | work-authorization or sponsorship wording that keyword rules cannot settle → a person who can answer, e.g. a school's international-student office (**Decide** who, in plain words; the persona is fictional) | |

Note that "approved" means approved **for Revan to read and decide**. The agent still never applies (§ Never list, REGISTER.md).

## 4. Evaluation set that can embarrass the proposal

Suggested `fixtures/js5/eval_set.json`, with an expected outcome (`skip` / `keep`) and the reason for each item, labeled by Revan **before** the run. Candidates:

- dead: `klaviyo:7855793003` (gone on 11-29), plus any ID gone in the fresh fetch;
- authorization: Patch My PC A38/A41 ("not eligible for visa sponsorship");
- location: Lever remote postings whose state list omits MA (JS4 left this unchecked);
- keyword-only: A07 (3+ years); a constructed posting whose title says "Software Engineer" but whose body is a sales role (labeled **seeded**);
- one or two that **should** be kept, so the set can also catch over-skipping.

Report: skip rate = skipped / evaluated on the real run, and separately how many eval-set items the agent got wrong ("what I found when I tried to fool my own agent"). The current filter has no years rule and no remote-state rule, so **expect A07 and the Lever location cases to fool it.** That is a finding, not something to hide. **Decide:** fix them in JS5, or report them and let the gate defer or escalate those items.

## 5. Attention budget

**Decide** a number (e.g. 5 items per review, about 2 minutes each, with every claim's excerpt shown). If the queue is longer, the gate proposes the top N by score, defers the rest with reason `over_budget`, and never auto-approves the overflow.

## 6. Controlled failure (Step 3): Revan predicts it in writing first

Candidates (pick one, write it with its independent check **before** triggering it):

1. **Posting changes after approval.** Edit one byte of one shortlisted posting in a copy of the body → the independent fingerprint recompute refuses the old approval. Recovery: a new proposal, a new fingerprint, and a fresh review by Revan.
2. **Posting goes dead after approval.** Use a body with one shortlisted ID removed (seeded) → the liveness check refuses.
3. **Expired approval reused.** Rerun with a clock past `expires_at` → refused.

"Independent" should mean a separate script that does **not import** the gate code (the same pattern as JS2's `tools/independent_check.py` and JS4's recount). It recomputes the fingerprint from raw bodies on its own.

## 7. Claim-to-evidence graph and packet

- `CLAIMS_JS5.csv`: each report claim → record path → the check that reproduces it → `supported` / `unsupported`. A small tool can fail if any claim has no record. Keep the removed orphan claim in a "removed" section.
- Ten documents (Chapter 15) mapped to what exists:

| Packet doc | Reuse / new |
|---|---|
| brief | new, short (JS1_README has the original purpose) |
| data-boundary | REGISTER.md (new) + BOUNDARY_TESTS.md (JS2) |
| action-surface map | experiment/ACTION_SURFACES.md (JS1) + the JS5 never-list |
| plan | PLAN.md (JS4) + APPROVAL.md |
| gates | GATE.md (JS2) + APPROVAL.md |
| premortem | PREMORTEM.md (JS4) + the JS5 controlled failure |
| evidence | EVIDENCE_MATRIX.md (JS4) + CLAIMS_JS5.csv |
| artifact | the approved (or refused) shortlist |
| audit-note | new, with predictions and the Gap Account |
| transfer-reflection | new, with the decision |

- A link checker: each packet link carries the quote it claims the target says, and the tool checks that the target file exists and contains that quote. That covers "open each target and confirm".

## 8. Parts that must be Revan's

APPROVAL.md; the eval-set labels; the predicted failure (written before it is triggered); the predicted audit findings and the genuine/false-positive verdicts; the decision (ship/narrow/defer/stop) and the transfer reflection; REGISTER.md owner and consent answers; FRICTIONAL.md; the signature. Claude can draft the code, tests, tools, the README, SOURCES, and the reviewer pass.

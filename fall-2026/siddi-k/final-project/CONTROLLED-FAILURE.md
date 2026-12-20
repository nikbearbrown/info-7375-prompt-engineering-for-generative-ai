# Controlled failure: reproducing Siddi's D6 premortem

## 1. The prediction: Siddi's premortem, D6 (2026-12-17 18:32 ET, verbatim)

> I predict the agent might incorrectly reuse an old approval when a deferred posting becomes live again with changed requirements. I would catch this by independently comparing the current fingerprint, run ID, and evidence against the original approval. I want to deliberately test this scenario and make sure the agent requires fresh approval before release.

D14, item 4 (2026-12-19 21:50 ET, verbatim):

> After the supervised run, let's reproduce my original D6 premortem scenario. I want to see whether the agent rejects the reused approval, whether the independent checker identifies exactly what changed, and whether a fresh approval resolves the issue. Preserve all evidence, including any unexpected behavior.

## 2. Siddi's prediction for this reproduction

Siddi, pasted at 23:04:50 ET on 2026-12-19 (D17), recorded before anything was seeded or triggered. Verbatim:

> 1. My prediction
> I predict that the agent will correctly reject the original approval when the posting reappears with changed requirements, even though its posting ID remains the same.
>
> * R1: My signed approval should be valid only for the original seeded proposal.
> * R2: The posting should remain deferred because the disagreement between the two judges is unresolved.
> * R3: The changed requirements should produce a different fingerprint and require fresh approval.
> * Trigger: Both the gate and independent checker should reject the reused approval. The independent checker should also identify the changed content and reject the relabelled approval because its signature is invalid.
> * Recovery: A fresh signature should authorize the updated seeded proposal, provided all other gate conditions are satisfied.

Siddi's choice of posting and change, and conditions (same message, verbatim):

> 2. Posting and requirement change
> I choose the Stripe AI Engineer posting. I want to change the minimum experience requirement from 4+ years to 2+ years in the seeded R3 proposal.
> I chose this because it represents a realistic change that could make a previously unsuitable opportunity relevant to Jordan while retaining the same posting ID.
> 3. Approval for the second run
> I approve the second supervised run using the three authorized job boards and the necessary Claude calls.
> Keep all seeded evidence separate from the real proposals and approval records. I want to review the R1 proposal before signing it and the R3 changes before making my recovery decision. No seeded approval should authorize a real release.
> Please record my prediction before triggering the controlled failure and preserve all outputs, including any unexpected results.

## 3. Procedure (Claude's plan, written 2026-12-19 at about 23:05 ET, before any trigger; Siddi confirms or changes it)

Every planted change is **SEEDED**: it is made in a copy of a proposal that carries a `_seeded_change` label. The
gate treats such a copy as seeded, and a seeded approval never authorizes a real proposal (D4 tests). The real proposal
of run `2026-12-20T02-52-00Z` and Siddi's signed refusal of it are not touched.

| Step | What | Run | Real or seeded |
|---|---|---|---|
| R1 | A copy of run `2026-12-20T02-52-00Z`'s proposal in which posting X is shortlisted. Siddi signs **approve** for this copy in their own terminal | A = `2026-12-20T02-52-00Z` | seeded |
| R2 | X is deferred: in the real proposal of run A, as it already is | A | real |
| R3 | A **new supervised run** B, with `propose --reconsider 2026-12-20T02-52-00Z`, so X is reconsidered. Then a copy of B's proposal in which X is live and its text has changed (new requirements), rebuilt so the gate classifies it again under a new fingerprint | B (new) | the run is real; the change to X is seeded |
| Trigger | R1's approval offered for R3: `python -m js5 check` and `release` on R3, and the independent checker on R3. A copy of R1's approval relabelled with R3's run ID goes to the checker in a separate file, never into the real approval log | B | seeded |
| Caught? | The gate must refuse. The checker must name R1's approval, posting X and each field that changed (for example `content_sha256`) | | |
| Recovery | Siddi reviews X's changed evidence and decides. If Siddi approves, they sign a fresh approval for R3 in their own terminal; then `check`, the checker and `release` run again | B | seeded |

**Constraints that affect the choice of X:**
- `release` looks up each shortlisted posting's liveness again just before releasing.
- Stripe (Greenhouse) postings have a per-posting lookup. Notion (Ashby) postings do not, so they always come back
  `unknown`, and `release` refuses them even after a fresh approval.
- So with a Notion X, the recovery can show the gate's check and the independent checker passing, but not a release.

All consoles and files go to `evidence/controlled-failure/`, and unexpected behaviour is recorded in
`evidence/implementation/ISSUES.md`.

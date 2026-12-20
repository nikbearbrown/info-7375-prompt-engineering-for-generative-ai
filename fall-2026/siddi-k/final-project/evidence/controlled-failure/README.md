# Controlled failure evidence (D6 premortem, D17): everything here is SEEDED

Nothing in this folder is a real proposal, approval or release.
- Each proposal here carries a `_seeded_change` label saying what was planted, by whom, when, and on which real
  proposal (by path and SHA-256).
- Since D17 (`tests/test_seeded_separation.py`), approvals for seeded proposals are recorded in `approvals/` here,
  never in `evidence/approvals/`.
- Releases of seeded proposals are written under this folder, never under `runs/`.
- The gate reads only the register of a proposal's own kind.

The procedure and Siddi's prediction are in [CONTROLLED-FAILURE.md](../../CONTROLLED-FAILURE.md).

| File | What |
|---|---|
| `R1-seed-input.json` | A copy of `runs/2026-12-20T02-52-00Z/js5/proposal.json`, reduced to `stripe:8144196` (AI Engineer), with Claude's verdict seeded `relevant` (real: `not_relevant`) |
| `R1-proposal.json` | The gate's rebuild of it: the posting proposed, fingerprint `be2f44fe…`, created 2026-12-20T04:10:23Z |
| `1-R1-console.txt` | The rebuild and the gate's check before any signature |
| `2-R1-signed-verification.txt` | Siddi's signed approval of R1, and the checks that it counts for R1 only |
| `R3-seeded-posting.json`, `R3-text-change.diff` | The posting with the one seeded line ("4+ years" → "2+ years"), and the diff |
| `R3-claude-judge-stripe-8144196.json` | The live Claude judgment of the seeded text: not_relevant |
| `R3-seed-input.json`, `R3a-proposal.json` | **R3a: the ACTUAL judgment of the modified posting** (D19). A copy of run B's proposal reduced to the posting, with the seeded text, judged by the agent's own judges: deferred |
| `R3b-seed-input.json`, `R3b-proposal.json` | **R3b: a SEEDED SCENARIO only** (D19). As R3a, with Claude's verdict seeded relevant as in R1: proposed. Approved by Siddi "strictly to demonstrate recovery through a fresh signature" |
| `3-relabelled-R1-approval.jsonl` | R1's approval with R3b's run ID, fingerprint and created_at: a forged trigger, given only to the checker |
| `4-run-B-R3-trigger-console.txt` | Run B, its proposal, the R3 build, the rebuilds and the trigger |
| `2026-12-20T04-34-57Z/` | The release of the seeded R3b after Siddi's fresh approval: the liveness recheck and the released file |
| `5-recovery-console.txt` | The recovery: gate and checker on every proposal involved, the release, and where it wrote |

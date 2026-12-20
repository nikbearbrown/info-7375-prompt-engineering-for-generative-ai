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

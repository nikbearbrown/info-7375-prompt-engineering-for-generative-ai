# Plan

*Claude's draft, 2026-12-07; PENDING the author's review. Commit ids are from this repository's history. They are not in the ZIP, which has no `.git`.*

## Done (offline, authorized by the author on 2026-12-07)

| Phase | What | Commits |
|---|---|---|
| Spec | APPROVAL.md v0.1 to v0.4. The author approved v0.2 as the implementation spec; v0.3 and v0.4 are PENDING | 413e6dc, 69b6e61, d854340, 6a2c4ea |
| Spec, later (added 2026-12-13) | v0.5 (C16–C21, review fixes), v0.6 (rule 16 and C22–C24, NARROW D4), v0.7 (C25, D5). All PENDING the author's review; v0.7 is current | 32c4833, cdb8c2f, 1eab2b4 |
| Bundle | Minimum inputs, manifest, privacy rules | 5536da1 |
| A | Fingerprint and independent checker; gate; approval rules. Tests committed before the modules | 433e51e, 7e49b37, 5897453, 8ddd3ca, 698476a, 363fc63, 1dfd5eb |
| B | Evaluation runner, report, independent skip-rate checker | e6fb8e1 |
| C | Register and governance tests; PAUSE control | 8ca64f8, b95ad74 |
| D | Approval CLI, refresh module (offline only), real offline run, labelled demos | 06f589e |
| E | Controlled failure: prediction first, then the outcome | aa6a603, c540b48 |
| F | Claim-to-evidence graph | 75ed39b |
| G to J | This packet, audit note, decision, sign-off sheet, README and the other docs, ZIP check | see [audit-note.md](audit-note.md) and `FRICTIONAL.md` |
| H (review fixes) | Regression tests first, then fixes for R2–R8 and R11–R15 | 0e87c4f, 32c4833 |
| K (added 2026-12-13) | The author's NARROW decision D4: tests first, then rule 16, C23 and C24 | 71af384, cdb8c2f, 96a3199 |
| L (added 2026-12-13) | The author's policy decisions D5: tests first, then C25; review documents | 86cb7f1, 1eab2b4, 5c92de5, af8b936 |
| M (added 2026-12-13) | Rubric corrections: current-status notes, author-review support files, controlled-failure review | see `FRICTIONAL.md` |

The order "tests first, then the module" is visible in the commits. Where it did not hold (the approval CLI, the refresh module, offline_run and the demos), `FRICTIONAL.md` says so.

## Pending: each step waits on the author ([human gates](gates.md#human-gates))

1. **G2.** Approve a live liveness refresh: 47 GETs to two hosts, `python3 -m js5.refresh_liveness --live`.
2. **Rerun on the fresh evidence.** Run `python3 -m js5.offline_run --liveness output/refresh/<stamp>/liveness_results.json`. With the SEEDED clock the gate proposed stripe 8224915 and 8243617. A fresh run may differ, and that is not predicted here ([evidence](evidence.md#seeded-and-synthetic-demonstrations)).
3. **G3, blocked under NARROW.** Rule 16 refuses every production record, so a real approval cannot act. Unblocking it needs a verifiable authorship mechanism (for example, records signed with a key the agent cannot reach) and a new decision by the author.
4. **Supervised run.** `python3 -m js5.supervised_run --proposal <proposal>` would then run within the proposal's expiry. Until then it records `defer` (no record) or `refused_by_gate` (rule 16).
5. **G4 and G5.** The author reviews [audit-note.md](audit-note.md), decides on the sign-off, then pushes and submits. *(Update, 2026-12-13: the author classified the findings and confirmed the sign-off as WITHHELD for production authorization. Publishing is pending.)*

## Not planned

- **Fetching Greenhouse descriptions.** That would need a new network scope (FN-3 in `output/eval/EVAL_REPORT.md`). The author decided against further Greenhouse requests now (D5, in `DECISION.md`).
- **Any action beyond the local shortlist.**

> Drafted by Claude Code on 2026-12-09; reviewed and accepted by Tushar Patel on 2026-12-10.

# 04 Plan

The steps as they ran. Each one produced evidence before the next began. Times are git commit times. Steps 1–9 are on 2026-12-08 EST (2026-12-09 UTC); steps 10–12 are on 2026-12-09 EST; step 13 is on 2026-12-10.

| Step | Depends on | Evidence produced | Commit |
|---|---|---|---|
| 1. Gate rules written before code | — | [APPROVAL.md](../APPROVAL.md) | `ee1a32ae` 22:24 |
| 2. Sponsorship evidence sheet (read-only extract) | 1 | [labels/sponsorship-evidence-sheet.md](../labels/sponsorship-evidence-sheet.md) | `3f16e448` 22:40 |
| 3. Register and frozen labels, before code | 1 | [REGISTER.md](../REGISTER.md), [labels/sponsorship-labels.csv](../labels/sponsorship-labels.csv) | `b3da3ac6` 22:40 |
| 4. Gate build and 55 tests | 1, 3 | [BUILD-NOTES.md](../BUILD-NOTES.md), [phase-B suite](../evidence/test-runs/js5-phase-b-suite.txt) | `ba68c179` 23:12 |
| 5. Freeze the evaluation manifest | 4 | [evaluation/manifest.json](../evaluation/manifest.json) | `256b8755` 23:12 |
| 6. First attempt and controlled failure | 5 | [evaluation/RESULTS.md](../evaluation/RESULTS.md), [CONTROLLED-FAILURE.md](../evidence/controlled-failure/CONTROLLED-FAILURE.md) | `7983e94b` 23:13 |
| 7. Recovery decisions, before any fix | 6 | [APPROVAL-AMENDMENT-1.md](../APPROVAL-AMENDMENT-1.md) | `a95cb2c1` 23:36 |
| 8. Recovery build and run | 7 | [RECOVERY.md](../evidence/recovery/RECOVERY.md), [recovery suite (85)](../evidence/test-runs/js5-recovery-suite.txt) | `0973fc26` 23:43 |
| 9. Recovery reviewed and accepted | 8 | [RECOVERY-REVIEW.md](../RECOVERY-REVIEW.md) | `280514f9` 23:55 |
| 10. Live packet and one review (2026-12-09 17:43–17:50Z) | 9 | [evidence/live-run/LIVE-RUN.md](../evidence/live-run/LIVE-RUN.md) | `5259c166` (2026-12-09 14:59 EST) |
| 11. Audit predictions, then the review | 10 | [AUDIT-NOTE.md](../AUDIT-NOTE.md), [REVIEW-2026-12-09](../evidence/review/REVIEW-2026-12-09.md) | `90f7d1f2` (predictions); review in `bf8ea78d` |
| 12. Post-freeze runs and fixes after the review | 11 | [evidence/post-review/RESULTS.md](../evidence/post-review/RESULTS.md) | `bf8ea78d` |
| 13. Decision and sign-off | 12 | [DECISION.md](../DECISION.md) (Narrow, Tushar Patel, 2026-12-10), [SIGNOFF.md](../SIGNOFF.md) (signed by Tushar Patel, 2026-12-10) | drafts in `bf8ea78d`; final in the two commits after it |

**Stop conditions** are the refuse / defer / escalate table in [APPROVAL.md §4](../APPROVAL.md#4-when-i-refuse-defer-or-escalate). The plan calls the gate at step 6 (synthetic) and step 10 (live). See [05 Gates](05-gates.md).

**Budgets.** At most 5 postings per packet, 2 packets and 10 postings per session, 20 minutes of review, and 1 escalation per posting ([APPROVAL.md §6](../APPROVAL.md#6-my-attention-budget)).

**Replanning triggers.** A miss in the first attempt triggers the recovery process: keep the first attempt, review the fix, add a regression test, rerun and approve again ([APPROVAL.md §5 recovery plan](../APPROVAL.md#my-independent-check-and-recovery-plan)). It ran once. The review was recorded as a dated amendment before any fix (step 7). A contract conflict found during the build stops that part of the work: CONFLICT-1, the 20-gone claim ([BUILD-NOTES](../BUILD-NOTES.md#contract-conflict-stop-for-this-part)).

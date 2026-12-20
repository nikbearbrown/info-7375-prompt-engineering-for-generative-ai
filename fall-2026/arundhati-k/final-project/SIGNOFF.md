# Sign-off and driver's seat

*My text, sent in chat 2026-12-19, pasted verbatim by Claude Code (format sample for an invented library agent). Claude
Code corrected three file paths / commit hashes to match the repo (marked †). Four lines (Not checked item 1; Driver's seat rows 1, 3, 5) were
worded by Claude Code to match who actually did the work and approved by me on 2026-12-19 ("I'd use all four suggested wordings").*

## Sign-off

| Checked (name the test or run) | How |
|---|---|
| Recovery run, D1–D5 passed | I reviewed the recovery results in `evidence/eval/sponsor-eval-2026-12-19-recovery.md`† (commit `99085d7d`). |
| Approval-gate protection | I reviewed the approval-gate change and its test results in commit `41f008c1`. |
| Sponsor policy restrictions | I ran/reviewed `test_check_sponsor_may_not_read_other_files` and `test_check_sponsor_may_not_write_or_send`. |
| Permission policy usage | I ran the grep command myself and checked where `policy.require` is called. |

**Not checked (specific to this system):**

1. Whether `decide` and `act` work end to end on a final-project proposal. They were never run in this folder; the seeded proposal had no approvable postings (reviewer finding #3).
2. Whether every over-budget posting receives a sponsor recheck before an action. The reviewer identified this as a gap in finding #7.
3. Whether the sponsor matcher correctly identifies legal entities across a large and representative set of real employers. The holdout contains only five companies.
4. Whether the sponsor dataset is complete and current for every employer.

**Not claiming:** That the agent can determine whether every employer sponsors visas, that `unknown` means an employer does not sponsor, or that five holdout companies establish general matching accuracy. I am also not claiming that the system is ready for fully automated job applications.

**Signed for:** The tested offline workflow, the five-company sponsor evaluation, and the approval-gate behavior covered by the tests.

**Not signed for:** Live job applications, broad sponsor-matching accuracy, or the unresolved budget/recheck and permission-policy gaps.

**Name and date:** Arundhati Kandelkar, 2026-12-19

## Driver's seat

| Claude did | I did | Why it stays mine | Pointer |
|---|---|---|---|
| Wrote the `check_sponsor` wrapper, the permission policy, the agent wiring and the tests (the sponsor matcher itself is my November code, copied unchanged). | Chose the Version B rule that ambiguous related-looking company records go to human review. | The rule determines which employers I trust automatically and which require my time and review. | `08dee783`; `99085d7d` |
| Counted dataset rows sharing the same first word (40%). | Considered the trade-off of sending more possible matches to human review. | Only I can decide whether the extra manual review is worth the caution. | `packet/pre-mortem.md` §4, commit `08dee783`† |
| Wrote the evaluation script and the synthetic D-case fixture (the reference sheet is mine). | Selected the five holdout companies and checked their SEC EDGAR records. | The labels are the evaluation's ground truth; I need to verify the original records myself. | `HOLDOUT.md`; `f7e979c2`† |
| Helped implement and test the approval-gate improvement. | Chose to address the approval-gate weakness identified by the reviewer. | Approval must remain under my control because it authorizes the next action. | `41f008c1` |
| Drafted and revised project documentation. | Reviewed the claims, reviewed and committed Claude's timestamp corrections, and made the final sign-off decision. | I am responsible for the accuracy of the final claims and what I say the system can do. | `f36683f6`; packet documents |

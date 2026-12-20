> Drafted by Claude Code on 2026-12-09; reviewed and accepted by Tushar Patel on 2026-12-10.

# 05 Gates

There is one consequential action: create the shortlist file once. The gate binds it as follows.

- **Exact content.** A SHA-256 fingerprint covers the canonical proposal: postings, evidence hashes, output bytes, destination, build hash and the 30-minute lifetime ([APPROVAL.md §3](../APPROVAL.md#3-how-approval-stays-tied-to-the-proposal)). One changed posting cancels the whole packet ([§3, one posting changes](../APPROVAL.md#what-happens-when-one-posting-changes)). This was tested by C19/C20 and I2 ([RESULTS.md](../evaluation/RESULTS.md)). After the review, tests were added for an edited packet (`packet_tampered`) and an approval record for another proposal (`approval_mismatch`) ([post-review §3](../evidence/post-review/RESULTS.md#3-f05-new-tests-for-unexercised-gate-paths)).
- **Responsible decision.** Only my exact typed `APPROVE <fingerprint>` at a terminal counts ([APPROVAL.md §2](../APPROVAL.md#how-i-give-approval)). Anything else is recorded as later. Live approval not completed; the gate did not accept APPROVE with a mismatched value (`f724adeb…`, the Stripe source-file hash), recorded LATER. See [LIVE-RUN.md](../evidence/live-run/LIVE-RUN.md#sessions).
- **Evidence shown before the decision.** Blockers come first, then the observation times, status, location, sponsorship quote or silence label, the exact output bytes and the destination ([APPROVAL.md §6](../APPROVAL.md#6-my-attention-budget)).
- **Effects and rollback limits.** The only effect is one local file. It cannot be overwritten, and a failed write after the claim consumes the approval ([BUILD-NOTES items 16–17](../BUILD-NOTES.md#choices-where-the-contracts-are-silent)). Nothing external is touched. Rollback means deleting the local file, which does not undo a git push.
- **Expiry.** 30 minutes after the yes. The boundary instant counts as expired. Tested by C17/C18, and on the execute path after the review (post-review §3). All expiry tests use a synthetic clock.
- **While review is pending.** No file is written. "No response means defer" ([APPROVAL.md §2](../APPROVAL.md#how-i-give-approval)). "Silence and timeout are not approval" ([§4](../APPROVAL.md#4-when-i-refuse-defer-or-escalate), Defer row). After my no or defer, the unchanged proposal is not shown again in that session ([§6](../APPROVAL.md#6-my-attention-budget)).
- **Per-posting checks.** Identity, status, eligibility, sponsorship (an independent check plus G5), location and claims ([APPROVAL.md §2](../APPROVAL.md#what-gets-checked-for-each-posting)). **There is no check for a posting that merely matches keywords:** 8243617 was allowed ([post-review §1](../evidence/post-review/RESULTS.md#1-f01-keyword-only-postings-through-the-gate)).

**What the gate does not protect against.** Someone who controls my account or files ([APPROVAL.md §2](../APPROVAL.md#how-i-give-approval), last paragraph).

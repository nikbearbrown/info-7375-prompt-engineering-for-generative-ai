# audit-note — Job-Search Agent 5

_Index page compiled by Claude (2026-12-13); the linked documents are the content and their authors are named there._

The failure predicted in [pre-mortem.md](pre-mortem.md) was triggered and caught: [CONTROLLED-FAILURE.md §2](../CONTROLLED-FAILURE.md#2-triggered), [§3](../CONTROLLED-FAILURE.md#3-caught), [§4](../CONTROLLED-FAILURE.md#4-recovery-and-review). Earlier reviews: [JS4 review of PLAN v0](../../js4-plan-evidence-memory/review/review-v0.md), [JS2 review packet](../../js2-loop-tools-diff/REVIEW-PACKET.md).

## Prediction (before the review)

Written by me and committed before the reviewer was started.

* The reviewer may find that the privacy rule says the agent should not store other people’s personal data, but the current code saves postings unredacted.
* The reviewer may find that the gate’s live check confirms a posting exists without checking whether its full text still matches the saved version.
* The reviewer may find that a posting can be recommended despite missing the new-grad or Boston/remote criteria.

## Review run

A fresh Claude subagent reviewed the folder read-only on 2026-12-13 (about 4:20 PM ET), with only the brief and the folder, after my prediction above was committed (`0da6363`). Its full, unedited report: [review/review-2026-12-13.md](review/review-2026-12-13.md).

## Findings and my judgment (genuine / false positive)

Findings are numbered as in [review/review-2026-12-13.md](review/review-2026-12-13.md).

1. Genuine — The required sign-off, frictional, audit, and transfer sections are blank or placeholders, and several files are untracked.
2. Genuine — The filter accepts US cities broadly, while the gate has no location rule, so it can pass roles outside the stated Boston/remote scope.
3. Genuine — The seeded postings use the same wording as the rules, and the gate’s 50% metric was added after the 30% filter-only result.
4. Genuine — The phrase matcher escalates a citizenship requirement instead of refusing it, can treat “not eligible” as a sponsorship yes, and the correct Databricks reading was wrongly withdrawn for lacking a sponsorship keyword.
5. Genuine — The CLI approval path can be bypassed by passing arbitrary JSON and a free-text approver; no approval was recorded, so fingerprint binding wasn’t exercised in a real approval.
6. Genuine — The controlled-failure write-up says the gate asked for clarification based on an old approval, but the demo did not call the decision function with an approval.
7. Genuine — The README says all shown Claude replies came from December 13, but some saved replies are dated December 6.
8. Genuine — The claim graph omits later README claims, and at least one cited evidence item is too weak to support its claim.
9. Genuine — One refused posting makes the gate refuse the whole proposal, even though the approval rules say refusal applies to that posting.
10. Genuine — The register’s six-company allow-list and storage locations don’t match the code’s host checks and actual output folders.

## Gap Account

An offline reviewer can’t establish whether a posting is still live or whether its current page has changed since the saved copy; those need a fresh source check. They also can’t learn Priya’s real preferences, consent, or circumstances from files—Priya is fictional, so her profile can’t stand in for a real person.

## Sign-off

The sign-off is in [../SIGN-OFF.md](../SIGN-OFF.md).

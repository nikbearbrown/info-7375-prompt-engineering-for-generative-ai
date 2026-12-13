# audit-note — Job-Search Agent 5

_Index page compiled by Claude (2026-12-13); the linked documents are the content and their authors are named there._

The failure predicted in [pre-mortem.md](pre-mortem.md) was triggered and caught: [CONTROLLED-FAILURE.md §2](../CONTROLLED-FAILURE.md#2-triggered), [§3](../CONTROLLED-FAILURE.md#3-caught), [§4](../CONTROLLED-FAILURE.md#4-recovery-and-review). Earlier reviews: [JS4 review of PLAN v0](../../js4-plan-evidence-memory/review/review-v0.md), [JS2 review packet](../../js2-loop-tools-diff/REVIEW-PACKET.md).

## Prediction (before the review)

Written by me and committed before the reviewer was started.

* The reviewer may find that the privacy rule says the agent should not store other people’s personal data, but the current code saves postings unredacted.
* The reviewer may find that the gate’s live check confirms a posting exists without checking whether its full text still matches the saved version.
* The reviewer may find that a posting can be recommended despite missing the new-grad or Boston/remote criteria.

## Review run

## Findings and my judgment (genuine / false positive)

_(Lavanya writes this.)_

## Gap Account

_(Lavanya writes this.)_

## Sign-off

_(Lavanya writes this.)_

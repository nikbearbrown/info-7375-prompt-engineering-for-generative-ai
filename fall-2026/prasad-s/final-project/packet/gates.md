# Gates — WorthLoop

**Date:** 2026-12-18

[Plan](plan.md) → Gates → [Premortem](premortem.md)

The original gates and expected outcomes were recorded before
implementation in [APPROVAL.md](../APPROVAL.md),
[GATE.md](../GATE.md), [FINAL_CONTRACT.md](../FINAL_CONTRACT.md) and
[packet cases](../tests/expected/packet_cases.md). This document
summarizes the final implementation.

## What the human actually authorizes

The CLI displays the entire saved packet and its SHA-256, then
displays each claim alongside the current cited persona field.
The approver types the complete 64-character fingerprint and
their name, with required acknowledgements and readings.
Approval saves the exact reviewed byte sequence under
`proposals/approved/<fingerprint>.md` and records the decision in
`approvals.tsv`. The record does not authorize changed bytes,
a different packet, an email or an application submission.

The approval command is human-operated. A typed name is an
attribution record, not cryptographic identity authentication.
The human must assess meaning: matching a field and value alone
does not prove a sentence is a fair reading.

## Predicate

[tools/gate.py](../tools/gate.py) defines the packet rows
`record`, `fingerprint`, `scope`, `expiry`, `sealed`,
`constructed`, `source` and `claims`.

| Row | Condition |
|---|---|
| record | A valid approved line exists with the required fields and no later matching withdrawal |
| fingerprint | Presented file and saved approved copy match the recorded SHA-256 |
| scope | Recorded source/seed hashes and any required acknowledgements are valid |
| expiry | Within 48 hours of observation time or constructed clock |
| sealed | The posting is not from the protected final held-out set |
| constructed | Constructed provenance, clock and acknowledgement agree |
| source | Packet is tied to its source proposal and its fingerprint |
| claims | One to five claims cite allowed persona fields and matching values |

The inherited shortlist predicate additionally has labels and
state rows; it is not the same predicate as the packet's.
See APPROVAL.md §3 and FINAL_CONTRACT.md §3.

## Human outcomes and evidence

| Outcome | What the system records | Demonstration |
|---|---|---|
| Approval | Typed decision and exact approved copy; handoff requires a separate command | [Constructed packet 1](../review/approve_packet_constructed_1_2026-12-16.txt) |
| Content change | Fingerprint failure; held receipt; no new handoff copy | [K6 changed-field console](../review/k6_changed_field_console_2026-12-16.txt) |
| Expired observation | Refused on expiry, not approval | [Real Stripe packet](../review/approve_packet_2_2026-12-16.txt) |
| Semantic refusal | Human identifies unsupported meaning; refusal recorded | [Controlled failure](../review/controlled_failure_refusal_2026-12-16.txt) |
| Deferral | No reading typed for pay quote; deferred line, no approval. A second review records the reading and new approval | [Blank reading](../review/defer_packet_constructed_5_2026-12-17.txt), [completed reading](../review/approve_packet_constructed_5_2026-12-17.txt) |
| Escalation | Address check takes precedence over quote reading; no approval. Peer answers; human records refusal with that answer; handoff held | [Escalation](../review/escalate_packet_constructed_6_2026-12-17.txt), [refusal](../review/refuse_packet_constructed_6_2026-12-18.txt) |
| Withdrawal | An appended withdrawal invalidates an earlier yes; history remains | [Gate cases](../tests/expected/gate_cases.md) (test specification, not a claim of a separate live scene) |

The authoritative logs are [approvals.tsv](../approvals.tsv)
and [outbox/receipts.tsv](../outbox/receipts.tsv). After CP69,
they hold eight and six lines respectively. Three packets were
handed off, all constructed. A held receipt is not a sent packet.

## What's not guaranteed

Fingerprint checks protect approval integrity, not the truth of
the approved sentence or the applicant's actual qualifications.
An inattentive person could approve a misleading claim. The
[premortem](premortem.md) predicted precisely this risk and
[evidence](evidence.md) documents its controlled trigger and recovery.

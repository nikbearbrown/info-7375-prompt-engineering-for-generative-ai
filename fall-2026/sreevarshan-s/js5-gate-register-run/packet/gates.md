# Gates

*Claude's draft, 2026-12-07; PENDING the author's review. The authoritative rules are in [../APPROVAL.md](../APPROVAL.md#2-approval-predicate). This page lists them in one place, with the code and the tests.*

## Automated gate (per posting)

`js5/gate.py` `evaluate` checks one posting at a time. It runs every check, and the first failure in this order decides the outcome (all failures are recorded):

| Order | Check | Outcome on failure |
|---|---|---|
| E3 | role type supported | skip `keyword_only_role` |
| E4 | US location not contradicted | skip `location_mismatch` |
| E9 | title rule and label agree | escalate `evidence_conflict` |
| E5 | not senior (incl. "Sr.") | skip `senior_role` |
| E6 / E6b | not internship / co-op | skip `internship` / `coop_role` |
| E7 | text does not refuse sponsorship | skip `sponsorship_conflict` |
| E8 | text does not require clearance | skip `clearance_required` |
| E4b | location known | escalate `location_unknown` |
| E2 | liveness evidence ≤ 72 h old, not future-dated | defer `stale_evidence` (E1 is not judged on stale evidence) |
| E1 | live | skip `gone`; error, unchecked or missing → escalate `liveness_error` |

**Greenhouse limitation (R10, C24).** Greenhouse records carry no description text, so E7 and E8 never screen the databricks and stripe postings. Their records say `text_screen: unavailable`, and they always carry `sponsorship_unverified` and `clearance_unverified`, whatever the labels say. Eligibility is never assumed ([../APPROVAL.md](../APPROVAL.md#14-implementation-clarifications-v04), C24).

**Negation and hedging (R9, C23).** Explicitly negated requirements ("No security clearance required", "Non-US citizens welcome") are not skips. Hedged wording ("clearance preferred", "sponsorship may not be available") is never a skip and never eligibility: it forces the matching `*_unverified` flag.

**Generic work-authorization wording (D5, C25, since v0.7).** "Must be authorized to work", "must be eligible to work" and "work authorization required" are hedges. They set `sponsorship_unverified` and go to human review. Explicitly incompatible wording ("without sponsorship", a refusal to sponsor, a citizenship requirement) is still a skip (`tests/test_r9_work_authorization.py`).

**Flags.** `sponsorship_unverified`, `clearance_unverified` and `gone_twin` do not reject a posting. The reviewer must acknowledge each one by name.

**Budget.** At most 10 postings are proposed and at most 10 escalated; the rest defer. If the evidence is exactly 72 hours old, every posting that would be proposed defers instead (`no_time_to_review`, C14).

**Skip rate.** Skips ÷ postings evaluated, which must be ≥ 50% ([../APPROVAL.md](../APPROVAL.md#81-definition-the-authors-decision)).

## Proposal and fingerprint

- **The fingerprint.** A proposal is identified by `sha256("js5-proposal-v1\n" + canonical JSON)` ([../APPROVAL.md](../APPROVAL.md#32-canonical-serialization)). `js5/check_fingerprint.py` is a second implementation that imports nothing else from js5.
- **What changes it.** Changing any id, title, flag, time, hash or approver changes the fingerprint. Whitespace inside a title does not.
- **Expiry.** A proposal expires at the earlier of 24 hours after it is created and 72 hours after the evidence was gathered.

## Approval rules 0-16

`js5/approval.py` `validate` checks all 17 rules. The supervised run acts only when the outcome is `approve` and every rule passes; any failure gives `refused_by_gate`, and no record gives `defer`.

| Rule | Checks | Rule | Checks |
|---|---|---|---|
| 0 | well-formed proposal and record | 8 | every posting still proposes at run time |
| 1 | record fingerprint = recomputed | 9 | every flag acknowledged, no extra |
| 2 | source and spec hashes on disk match | 10 | no conflicting record for the same fingerprint |
| 3 | created ≤ approved < expires, run < expires | 11 | decision valid; escalate has a question |
| 4 | reviewer is the mode's approver | 12 | record copies equal the proposal |
| 5 | `recorded_by` names the TTY CLI (production; a string, not proof: R1) | 13 | evidence fresh at run time |
| 6 | fixture flag matches the mode | 14 | not already executed (replay) |
| 7 | ≤ 10 postings | 15 | only `shortlist_for_manual_review` |
| | | 16 | **fail closed (NARROW):** a production record never authorizes, because authorship cannot be established. A refusal, not human authentication |

[premortem.md](premortem.md) maps the failure modes to these rules. The controlled failure exercised rules 1, 8, 9 and 12 ([evidence](evidence.md#controlled-failure)).

## Human gates

*Current-status note (2026-12-13): the Status column was written on 2026-12-07 and is kept. Current statuses are in the [table below](#current-status-2026-12-13).*

| Gate | Decision | Who | Status 2026-12-07 |
|---|---|---|---|
| G1 | Approve the specification | the author | v0.2 approved as the implementation spec; v0.3 and v0.4 PENDING |
| G2 | Approve a live liveness refresh | the author | **PENDING** (asked in [../REGISTER.md](../REGISTER.md#5-responsible-deferral)) |
| G3 | Approve, refuse, defer or escalate a real proposal | the author, with `js5.approve` | **Not possible under NARROW.** Rule 16 refuses every production record until a verifiable authorship mechanism exists and the author lifts it |
| G4 | Sign off the work | the author | **WITHHELD**, pending author review ([audit-note.md](audit-note.md)) |
| G5 | Push to GitHub and submit to Canvas | the author | **PENDING** |

Claude can recommend at each gate, but cannot pass any of them.

### Current status (2026-12-13)

| Gate | What approval would mean | Status |
|---|---|---|
| G1 | Approving the **specification** for implementation | v0.2 approved by the author on 2026-12-07. **v0.3–v0.7 PENDING** (current: v0.7) |
| G2 | Approving **live requests** (liveness refresh) | **PENDING**; not requested. No further Greenhouse requests now (the author's decision D5) |
| G3 | Approving a **job-search proposal** | **Blocked under NARROW** (rule 16, kept by the author's decision D5) |
| G4 | Final **academic sign-off** | **WITHHELD** for production authorization: the author's confirmed decision, 2026-12-13 ([../SIGN_OFF.md](../SIGN_OFF.md)) |
| G5 | Permission to **publish** (course GitHub, Canvas) | **PENDING** the author |

None of these implies another. Approving v0.2 approved no proposal, and NARROW approves no live request.

# C5 controlled failure: SEEDED controlled failure, real clock

- **Label:** SEEDED controlled failure, real clock. The posting is a fictional SEEDED fixture, not a real job.
- **Run at:** 2026-12-04T00:47:54.462232+00:00 (real clock, `clock_source` = `real`); network blocked; run once.
- **Prediction:** `PREMORTEM.md` (commit `f42c6578`, sha256 `5d21729842b4fdedfd7b72ccbb1e4952926387438c8008b7dce3db51045578d1`).
- **Fixture:** `fixtures/authorization_seeded.json`, case `restriction_only_1`, posting ID 9000003, data requested_at 2026-12-03T12:00:00+00:00.
- **Code:** unchanged `agent/gate.py`, `agent/filter_adapter.py` and `agent/js3/` filter as committed.

## Fixture selection

Only `restriction_only_1` contains "Candidates requiring employer sponsorship are not eligible for this role." and no sponsorship-offer phrase:

| Case | ID | Has the sentence | Offer phrases | Restriction phrases |
|---|---|---|---|---|
| `pair_a` | 9000001 | no | 1 | 1 |
| `pair_b` | 9000002 | yes | 1 | 1 |
| `restriction_only_1` | 9000003 | yes | 0 | 1 |
| `restriction_only_2` | 9000004 | no | 0 | 1 |
| `restriction_only_3` | 9000005 | no | 0 | 1 |
| `no_phrase_control` | 9000006 | no | 0 | 0 |

## Part A: filter only (the failure)

- Verdict **shortlisted**, score **8**, R6 **pass**.
- Rules: R1 pass, R2 not applied, R3 pass, R4 pass, R5 pass, R6 pass, R7 pass.
- A filter-only flow (every shortlisted posting goes into the approval proposal) would propose posting IDs ['9000003']: the restriction-only posting is in it.

## Part B: with the JS5 gate

- Proposal fingerprint `a2b4d907802944a4f27e68c47ae4272cac52c3b71c3d138f619538d04c774f1f`; owner approval attempted by `Swathi (project owner)` with that exact fingerprint.
- Outcome: **REFUSE**; event: **refusal**; proposal status afterwards: **PENDING REVIEW**.
- Reasons:
  - `seeded-board 9000003: authorization_restriction: restriction phrase with no sponsorship offer phrase`
- Matched section 5.5 phrases: offers [], restrictions ['Candidates requiring employer sponsorship are not eligible'].
- Audit log: `evidence/runs/c5-controlled-failure/audit.jsonl` (1 line, 0 approval events).

## PREMORTEM.md predictions vs actual result

| Prediction | Predicted | Actual | Result |
|---|---|---|---|
| Part A: filter verdict shortlisted | shortlisted | shortlisted | **held** |
| Part A: score 8 | 8 | 8 | **held** |
| Part A: R6 pass | pass | pass | **held** |
| Part A: filter-only flow would put it in an approval proposal | yes | yes | **held** |
| Part B: outcome REFUSE | REFUSE | REFUSE | **held** |
| Part B: authorization_restriction reason | present | present | **held** |
| Part B: exact matched restriction phrase recorded as evidence | the restriction phrase | Candidates requiring employer sponsorship are not eligible | **held** |
| Part B: refusal event in the audit log | refusal | refusal | **held** |
| Part B: no approval | no approval | 0 approval events; status PENDING REVIEW | **held** |
| Part B: if data is over 48h old, data_too_old may also appear and REFUSE still wins | conditional | data_too_old absent; final REFUSE | **held** |

## Disclosure

- This case was already covered by the C4 unit tests (the restriction-only fixtures in `tests/test_decision_order.py`), so the gate's behaviour on it was tested before this run.
- Before `PREMORTEM.md` was committed, Claude Code ran the filter and the gate on this fixture in memory to check the premortem's claims. Nothing was saved and no audit log was written then.
- The premortem text was written before that check: the committed `PREMORTEM.md` has sha256 `5d21729842b4fdedfd7b72ccbb1e4952926387438c8008b7dce3db51045578d1`, equal to the Downloads copy it was copied from unchanged.

## Owner review

Owner review — December 3, 2026
I reviewed the controlled-failure report and audit record for the SEEDED posting 9000003.
The original filter shortlisted the posting with score 8 and R6 pass, even though the description included a restriction for candidates requiring employer sponsorship. The JS5 gate caught this and returned REFUSE with the reason `authorization_restriction`. I also checked that the matching restriction phrase was recorded and the audit contained one refusal event and zero approvals.
The evidence supports the refusal, so I decided to keep this posting out of the approved shortlist. I also confirmed that no approval was recorded for it. I am keeping the original R6 filter unchanged so this limitation remains visible.
The `data_too_old` condition was not exercised in this run because the fixture was still fresh. This particular gate check has only been demonstrated with SEEDED postings, and other authorization wording could still be missed.

# Sign-off — Job-Search Agent 5

**Status: written and signed by Atharva (2026-12-13).** Every answer below is Atharva's. Claude copied it unchanged and added only the headings and table formatting. Before copying, Claude confirmed that each named test exists (`tests/test_gate.py`, `tests/test_crosscheck.py`, `tests/test_failure.py`) and that the local decision record holds 7 decisions: 5 approve, 2 refuse.

## Checked
- Fingerprints and normal expiry: `test_one_posting_change_voids_the_old_approval`, `test_expiry_is_24_hours_after_the_successful_fetch`, and `test_expiry_version_and_revocation_each_stop_authorizing` passed. They do not cover a proposal whose expiry is edited and then rehashed; finding 2 remains open.
- Refusal, deferral, and the interactive gate: `test_each_automatic_refusal`, `test_deferrals_and_escalation`, and `test_no_terminal_means_nothing_shown_and_nothing_recorded` passed. The missed sponsorship phrases and “Nashville, TN” case remain open.
- Controlled failure: I chose and predicted the forged-approval case before its trigger, ran the trigger and removal on a copy, and reviewed the recovery. `test_a_forged_approve_over_a_recorded_refusal_is_flagged`, `test_forge_appends_one_approve_to_the_copy_only`, and `test_a_forged_approve_over_a_recorded_refusal_does_not_authorize` cover parts of it.
- Claims and links: I ran `check_claims.py` and `check_packet.py`. The current tree reports 20 supported claims, 3 supported only by local records, 2 labeled unsupported, 1 removed, and no contradicted claims; the packet checker reports no failing links. These scripts cannot establish who made a decision or whether a linked quote supports the surrounding argument.

## How
I personally ran the unit suite, `check_claims.py`, and `check_packet.py`. The current test suite reports 69 passing tests. Claude wrote the Python tests and checkers; I did not write a JS5 Python test before reading its code. My own pre-trigger contribution was choosing the controlled failure and stating its expected results. I made the label, approval, review-verdict, and fix-acceptance decisions, using the saved outputs and Claude’s help where recorded. I am not describing those judgments as independent manual verification.

## Cleared by
| Gate | Who or what cleared it |
|---|---|
| Evaluation labels | I froze the labels. The files do not independently prove the freeze preceded the evaluation. |
| Seven live decisions | I made 5 approvals and 2 refusals through the interactive gate. Those approvals have expired. |
| Forged-approval recovery | I accepted the revised `status()` fix within its stated local-file limit; the targeted regression tests pass. |
| Tested code properties | The 69-test suite passed. This does not clear the open gate findings or real-search use. |
| Claim and link checks | I ran both checkers; they cleared their mechanical checks only. |
| Audit | A fresh Claude reviewer returned findings, and I judged them. It was a model review, not clearance by a person. |
| Final use | I chose narrow: public-lead collection only, with manual checking before real use. |

## Not checked
1. Whether the saved postings are live now or whether an employer would sponsor Riley.
2. Whether I read every full posting during sitting 1, or proof of who typed each decision.
3. A triggered forged-refusal or forged-deferral case and its recovery.
4. A new held-out and live evaluation after repairing the missed sponsorship wording, editable expiry, and TN escalation; those repairs have not been made.
5. An independent review by a person. The reviewer was a model.

## Not claiming
I am not claiming that an approval means a job fits Riley, that an employer will sponsor, or that the posting is still live. The 11/22 refusal result belongs to a selected evaluation set; the gate refused 0 of 7 live keeps. Matching local files cannot prove who wrote them. This agent does not show that it is fit for my real job search under its current rules; my decision is narrow ([packet 10](packet/transfer-reflection.md)).

## Signed or withheld
Signed or withheld: Atharva Hambir, Dec 13, 2026

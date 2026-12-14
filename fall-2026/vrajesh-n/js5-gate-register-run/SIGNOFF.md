# Sign-off - Job-Search Agent 5

## Checked: which properties, by which of the tests (named)
`python -m unittest discover -s . -p "test_gate.py"` runs 49 tests (`review/8-green-after-audit.txt`); `python scripts/mutation_check.py` breaks the gate 24 ways in a copy and requires the suite to fail each time: 24 of 24 (`review/5-mutation-checks.txt`).

The 49-test gate suite was rerun and passed. The mutation score above is a saved result; the mutation script was not rerun in this conversation. `git diff --check` passed. The required course validator was run with `python3 -X utf8 scripts/validate_course.py` from the repository root and failed on existing broken links, non-Python files elsewhere in the repository, and a lesson-15 symlink test reporting Windows `WinError 1314`.

| Property | Test or evidence |
|---|---|
| A fingerprint covers items, scope and expiry; changing, dropping or adding one posting, or the expiry, changes it | `Fingerprint` tests; mutations M1, M8 |
| An approval counts only for the approver list, the exact fingerprint, before expiry, in scope, not paused or revoked | `Predicate` tests; mutations M1, M2, M3, M12 |
| An approval record edited after it was written is refused | `test_an_approval_record_edited_after_it_was_written_is_refused`; M6 |
| A dead posting is REFUSED; a failed lookup, a missing endpoint or no approval is DEFERRED; cannot_tell or personal data is ESCALATED; precedence is REFUSED over ESCALATED over DEFERRED | `Recheck`, `Escalation` tests; M4, M5, M10, M13 |
| The gate re-reads each item from its source file and refuses on a changed hash, title, verdict, label, url; quotes are matched strictly | `Escalation` tests, `QuoteMatching`; M7, M15 |
| One review covers at most 10 items; the rest are listed "not reviewed" and never approved | `AttentionBudget` tests; M9, M16 |
| `approve` refuses without a real console, including when stdin is the NUL device | `test_approve_refuses_when_stdin_is_the_null_device`; M14 |
| The evaluation set embarrassed the shortlist: 34 of 44 traps skipped, 6 of 6 group-E keeps fooled it, 6 of 6 controls kept | `results/eval-results.md`; predictions written first (`eval/predictions.md`) |
| The controlled failure happened and the independent check caught it (1 of 10 dead; REFUSED) | `controlled-failure/failure-record.txt`; prediction `controlled-failure/PREDICTION.md` was committed first (`4fdc7bd3`) |
| Both previously unchecked Commure posting pages were inspected in Chrome: one displayed Job not found; the other loaded its description and an application link | `results/commure-browser-check-2026-12-13.md`; browser observation, not a gate endpoint result |
| Every claim in REPORT.md is recomputed from a record; one claim with no record was removed | `claim-graph.md`, `claims/removed-orphan.md` |
| Every link in the packet leads to a file containing the phrase it claims | `packet/link-check.md` (27 links; a negative test showed the checker fails on a wrong phrase and a missing file) |

## How
- **By hand (confirmed in conversation, 2026-12-13):** Vrajesh agreed with all 14 reviewer judgments, the six group E skip labels, and the objection to skipping B-06 for location alone. He accepted removing the dead posting and asked to check the two unrechecked postings; those browser checks are now recorded below. This records his responses, not a claim that he inspected the code or raw records by hand.
- **By a test I wrote before reading Claude's code:** none. Claude wrote the tests before the code; the red output is `review/1-red-before-code.txt`. Four tests were added after an automated security review and one after a finding of Claude's own (`review/3-` to `review/6-`).
- **By recomputation:** the claim graph, the skip rates, and the link checker recompute from saved files.
- **With Claude's help:** all code, tests, scripts, the evaluation set group E labels, and the drafts of every document (`SOURCES.md`).

## Cleared by: who cleared which gate

| Gate | Cleared by | Evidence |
|---|---|---|
| The terms of the approval (24 hours, 10 items, Ashby deferred unless accepted by name) | Vrajesh ("defaults OK", 2026-12-06) | `APPROVAL.md` commit `e97c862c` |
| The gate's code | Claude wrote it; **no human reviewed the code**; an automated security review and an independent Claude reviewer read it | `audit/` |
| A real shortlist for use | **Nobody.** The real proposal was unapproved (expiry 2026-12-14T21:54:09Z); the approvals in the repository are stand-ins written by scripts | `proposals/`, `controlled-failure/standin-approvals/` |
| The controlled failure's recovery | Remove the dead posting. Browser checks of both Commure links are now recorded: AI Integrations is unavailable at the original URL; Scribe AI loads. The historical seven-item shortlist is not approved for use. | `controlled-failure/failure-record.txt`, `results/commure-browser-check-2026-12-13.md` |
| The register's consent, escalation and retention answers | Vrajesh confirmed that a classmate agreed in person to help and selected January 1, 2027 for deletion. Site-terms findings are documented, with unresolved permissions and scope limits. | `REGISTER.md`, `audit/site-terms-review.md` |
| The decision (ship, narrow, defer, stop) | **SHIP - I choose to ship.** | This file, decision section below |

## Not checked
1. No real approval by a person was ever exercised end to end: the CLI approval path was tested by test only (it refuses without a console), never run by a human on a real shortlist.
2. The gate's re-judging uses the same rule and label code as the generator: it catches tampering, not a mistake both share. The independent check is only the live lookup, which covers Greenhouse and Lever.
3. The approval record is not signed. Anyone with write access to the folder can write one (`README.md` limits).
4. Group E labels were selected after seeing what the rule kept. Vrajesh agreed with all six on 2026-12-13, but this was not blind labeling and cannot turn the selected examples into an unbiased accuracy estimate; he also agreed B-06 should not be skipped for location alone.
5. The controlled failure used a 42-day-old snapshot stamped as fresh. It shows the independent check works on a staged stale list, not how often a real shortlist goes stale (the real one: 0 of 8 lookups were dead after 8 days, 2 of 10 not checkable).
6. Saved postings were scanned for email and phone patterns only; names of individuals in the saved listings (about 3,000 postings per day) were not checked.
7. A dated site-terms review is now documented in audit/site-terms-review.md. Some pages could only be partly verified, and application of general website terms to the exact third-party job-board endpoints remains unresolved; no general redistribution permission is established.
8. `at_a_terminal()` was run only on Windows 11.

## Not claiming
I am not claiming authenticated approval records, an independent second eligibility judgment, representative evaluation accuracy, full verification of personal names in saved postings, or blanket permission to retain and redistribute posting text. The two Commure posting pages have now been checked in a browser: AI Integrations shows Job not found, while Scribe AI loads its description and an application link. Choosing SHIP does not turn a stand-in approval into my approval of a particular shortlist.

## Why I sign
I choose to ship because the project provides a working approval-gate mechanism with recorded tests, visible failure behavior, and explicit limits that can be inspected. I accept responsibility for reviewing the evidence and deciding how much to rely on the output. I will not treat a passing gate or a high skip rate as proof that every posting is suitable or that all data-use questions are settled.

## The decision: ship, narrow, defer or stop
**Decision: SHIP.** I choose to ship the tool for producing a shortlist that I review personally, within its documented GET-only, allow-list and request-budget limits. It does not apply, send messages, log in or fill forms. My decision does not certify the current saved proposal, waive the gate's existing requirements, resolve the terms questions, or establish that publication or deployment has occurred.

## Signed or withheld

- **Signed or withheld:** signed
- **Name/signature:** Vrajesh Nasit
- **Actual signing date:** 12/13/2026
- **Corrections or qualifications after review:** No corrction, the document feels good

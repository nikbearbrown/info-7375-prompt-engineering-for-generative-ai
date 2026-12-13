# Sign-off - Job-Search Agent 5

> Draft by Claude. Facts in "Checked", "Cleared by" and "Not checked" are for Vrajesh to read, correct and put in his own words.
> **"How" (by hand), "Not claiming", "Why I sign", the decision, and "Signed or withheld" are left empty on purpose: they are his to write.**

## Checked: which properties, by which of the tests (named)
`python -m unittest discover -s . -p "test_gate.py"` runs 49 tests (`review/8-green-after-audit.txt`); `python scripts/mutation_check.py` breaks the gate 24 ways in a copy and requires the suite to fail each time: 24 of 24 (`review/5-mutation-checks.txt`).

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
| Every claim in REPORT.md is recomputed from a record; one claim with no record was removed | `claim-graph.md`, `claims/removed-orphan.md` |
| Every link in the packet leads to a file containing the phrase it claims | `packet/link-check.md` (25 links; a negative test showed the checker fails on a wrong phrase and a missing file) |

## How
- **By hand (his words):** *to be written by Vrajesh.*
- **By a test I wrote before reading Claude's code:** none. Claude wrote the tests before the code; the red output is `review/1-red-before-code.txt`. Four tests were added after an automated security review and one after a finding of Claude's own (`review/3-` to `review/6-`).
- **By recomputation:** the claim graph, the skip rates, and the link checker recompute from saved files.
- **With Claude's help:** all code, tests, scripts, the evaluation set group E labels, and the drafts of every document (`SOURCES.md`).

## Cleared by: who cleared which gate

| Gate | Cleared by | Evidence |
|---|---|---|
| The terms of the approval (24 hours, 10 items, Ashby deferred unless accepted by name) | Vrajesh ("defaults OK", 2026-12-06) | `APPROVAL.md` commit `e97c862c` |
| The gate's code | Claude wrote it; **no human reviewed the code**; an automated security review and an independent Claude reviewer read it | `audit/` |
| A real shortlist for use | **Nobody.** The real proposal expired unapproved; the approvals in the repository are stand-ins written by scripts | `proposals/`, `controlled-failure/standin-approvals/` |
| The controlled failure's recovery | **Proposed by Claude; not yet reviewed by Vrajesh** | `controlled-failure/failure-record.txt` |
| The register's consent and escalation answers | **Open: Vrajesh has not supplied them** | `REGISTER.md` |
| The decision (ship, narrow, defer, stop) | *Vrajesh, to be written* | `packet/10-transfer-reflection.md` |

## Not checked
1. No real approval by a person was ever exercised end to end: the CLI approval path was tested by test only (it refuses without a console), never run by a human on a real shortlist.
2. The gate's re-judging uses the same rule and label code as the generator: it catches tampering, not a mistake both share. The independent check is only the live lookup, which covers Greenhouse and Lever.
3. The approval record is not signed. Anyone with write access to the folder can write one (`README.md` limits).
4. Group E "should skip" labels are Claude's, chosen after seeing what the rule kept. Vrajesh did not label them, and the set cannot show what he would judge worth his time.
5. The controlled failure used a 42-day-old snapshot stamped as fresh. It shows the independent check works on a staged stale list, not how often a real shortlist goes stale (the real one: 0 of 8 lookups were dead after 8 days, 2 of 10 not checkable).
6. Saved postings were scanned for email and phone patterns only; names of individuals in the saved listings (about 3,000 postings per day) were not checked.
7. The companies' terms of use were not individually read for this assignment (`REGISTER.md` marks this for Vrajesh).
8. `at_a_terminal()` was run only on Windows 11.

## Not claiming
*To be written by Vrajesh.*

## Why I sign
*To be written by Vrajesh.*

## The decision: ship, narrow, defer or stop
*To be written by Vrajesh, with reasons, one task he will hand to an agent more readily, and one he will keep practicing (see `packet/10-transfer-reflection.md`).*

## Signed or withheld
**Signed or withheld:** *to be completed by Vrajesh Mathurbhai Nasit, with the date.*

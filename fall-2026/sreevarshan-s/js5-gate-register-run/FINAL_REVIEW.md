# FINAL_REVIEW.md: what to review before signing or withholding

*Prepared by Claude (Claude Code), 2026-12-08, for the author's final review. Nothing here is the author's statement. Where it reports the author's decisions, it records them as decisions the author supplied in chat. It does not say the author has reviewed any file, test or finding.*

## 1. Where the project stands

- **Decision: NARROW.** This is the author's decision (D4, 2026-12-08), kept in the author's policy decisions (D5, the same day). The agent may evaluate offline and recommend locally. No production approval file counts as the author's authorization.
- **Sign-off: WITHHELD**, pending the author's review ([SIGN_OFF.md](SIGN_OFF.md)). Claude cannot sign. *Current-status note (2026-12-13): the author confirmed the final academic sign-off as WITHHELD for production authorization (Sreevarshan Sathiyamurthy, 2026-12-13).*
- **The real run proposes nothing.** Of 47 postings: 40 skip, 0 propose, 6 defer, 1 escalate (strict skip rate 85.1%). The supervised run defers because the Nov-30 evidence is older than 72 hours.
- **Nothing was applied for, sent or submitted.** No live request was made in JS5. There is no `approvals/` folder, and no real approval record exists.
- **The author ran the full test suite** on 2026-12-08 in Terminal on their Mac. They report 446 passed in 13.87 s, with 0 failed and 0 skipped ([TEST_RESULTS.md](TEST_RESULTS.md)). Claude wrote the tests; the author executed them. That is not a review of the tests or the code.
- **The specification** is [APPROVAL.md](APPROVAL.md) v0.7. The author approved v0.2 only. v0.3–v0.7 are Claude's changes, and they are pending the author's review.

## 2. The author's decisions, as supplied

| id | date | decision (the author's words, condensed) | how it was applied |
|---|---|---|---|
| D4 | 2026-12-08 | NARROW. The author stated they had reviewed Claude's Phase A–J completion report. Fail closed on R1, fix R9 negation, preserve uncertainty for R10 | C22–C24; tests first in 71af384, then the fixes in cdb8c2f |
| D5.1 | 2026-12-08 | Keep rule 16 enabled. Production approvals stay blocked until human-authenticity verification exists. No workaround, no simulated authorization | No code change. Rule 16 stays as written in C22 |
| D5.2 | 2026-12-08 | A generic work-authorization requirement is not, by itself, evidence that an F-1 OPT candidate is ineligible. Reject explicitly incompatible requirements; leave uncertain eligibility unverified and send it to human review | C25: tests first in 86cb7f1 (12 failing), then the fix in 1eab2b4 |
| D5.3 | 2026-12-08 | No further Greenhouse requests now. Keep the missing descriptions and their consequences documented as limitations | No code change. Limitation recorded in [packet/data-boundary.md](packet/data-boundary.md) and C24 |
| D5.4 | 2026-12-08 | Keep NARROW and keep SIGN_OFF WITHHELD pending the author's review | [DECISION.md](DECISION.md), [SIGN_OFF.md](SIGN_OFF.md) |

D4 says the author reviewed the completion report. That is the author's statement about the report. No decision above records that the author reviewed the code, the tests, the findings or the specification.

## 3. The approval policy

- **The only action** is appending postings to a local file, `output/approved_shortlist.json`, for manual review. There is no apply, email, message, login or submit action.
- **The gate** checks each posting in a fixed order: E3, E4, E9, E5, E6, E6b, E7, E8, E4b, E2 (evidence at most 72 h old), E1 (liveness), E10. It sets three flags: `sponsorship_unverified`, `clearance_unverified` and `gone_twin`. A proposal holds at most 10 postings and is identified by a SHA-256 fingerprint. `js5/check_fingerprint.py` recomputes the fingerprint and imports nothing from `js5`.
- **Approval records** must pass rules 0–16 before anything is written ([APPROVAL.md](APPROVAL.md) 2.3, 14). Among them:
  - the fingerprint is recomputed and must match (rules 1 and C17);
  - every posting is rechecked against its liveness evidence (rule 8);
  - every flag must be acknowledged (rule 9);
  - a record cannot be replayed (rule 14);
  - the action stays within the action surface (rule 15).
- **Test mode and production mode differ:**
  - In test mode, the approver is `TEST-FIXTURE-NOT-A-HUMAN`, the record is marked as a fixture, and the production folders are never used.
  - In production, rule 16 refuses every record, including one written by `js5.approve`. **This is a refusal, not human authentication.** No field and no TTY check proves who wrote a file.
- **D5.2 in the gate** ([js5/gate.py](js5/gate.py), `SPONSORSHIP_HEDGES`):
  - "must be authorized to work", "must have authorization to work", "must be eligible to work" and "work authorization required" now set `sponsorship_unverified`, which needs human review;
  - "without sponsorship", a refusal to sponsor, and citizenship requirements remain skip `sponsorship_conflict`;
  - the boundary cases are in [tests/test_r9_work_authorization.py](tests/test_r9_work_authorization.py);
  - none of the 47 real outcomes changed.

## 4. The controlled failure

[CONTROLLED_FAILURE.md](CONTROLLED_FAILURE.md) records one failure, set up and checked in this order:

1. **Prediction.** P1–P7 and the detection method were committed in aa6a603, before the trigger existed.
2. **Trigger.** An approved TEST proposal was changed after approval.
3. **Outcome.** The outcome was recorded in c540b48. All of P1–P7 matched:
   - the supervised run returned `refused_by_gate`, failed rules `[1, 8, 9, 12]`;
   - it wrote one `not_executed` audit line and no shortlist;
   - the independent checker exited 0 for the original and 1 for the changed proposal;
   - recovery needed a new proposal and a new TEST record;
   - nothing outside `output/controlled_failure/` changed.

Two limits apply. **The prediction was not blind**: the in-memory result was already known from the Phase B evaluation, and Part 1 says so. The run used SEEDED clocks and TEST records under spec v0.4, before rule 16. A replay against the current code gives the same `[1, 8, 9, 12]` (`tests/test_controlled_failure.py`).

## 5. The 15 audit findings

*Current-status note (2026-12-13): the dispositions, with evidence for each finding, are in [AUTHOR_REVIEW_DECISIONS.md](AUTHOR_REVIEW_DECISIONS.md). On 2026-12-13 the author confirmed 13 GENUINE, 3 PARTIALLY GENUINE (R5, R7, R14) and 0 FALSE POSITIVE, based on the summaries and supporting reports. The "author's judgment still needed?" column below was written on 2026-12-08. A 16th finding, R16 (test residue in `output/audit.jsonl`), is in [packet/audit-note.md](packet/audit-note.md#finding-r16-found-2026-12-13).*

Claude found and fixed all of these. No one has reviewed them independently. Full evidence is in [packet/audit-note.md](packet/audit-note.md).

| id | finding | status now | author's judgment still needed? |
|---|---|---|---|
| R1 | Hand-written production record was accepted | Fail closed by rule 16 (C22); the fabricated record is refused `[16]` and nothing is written (`output/demo/fabricated_production_record_refused/`). Not authentication | No, after D5.1. A new decision is needed only if an authorship mechanism is ever built |
| R2 | Forgery test was a strawman | Realistic forgery N22e, refused `[16]` | No |
| R3 | Refreshed liveness could never pass rule 8 | Fixed (C16), shown only with a synthetic file | Yes, for live use: a liveness refresh (G2) needs network approval |
| R4 | A crash between write and audit allowed replay | Fixed (C18) | No |
| R5 | A torn audit line was fatal | Fixed (C19) | No |
| R6 | PAUSE could be bypassed with `--root` | Fixed (C20) | No |
| R7 | The two fingerprint implementations disagreed on edge inputs | Fixed; the case list is not exhaustive | No |
| R8 | The stored fingerprint was unchecked and used as a path | Fixed (C17) | No |
| R9 | Negated or hedged text caused a hard skip; generic work-authorization wording caused a skip | Fixed (C23, then C25 after D5.2). The patterns are Claude's heuristics | No, after D5.2 |
| R10 | Greenhouse postings were never text-screened | Uncertainty preserved (C24): `text_screen: unavailable`, both flags always set | No, after D5.3, provided the limitation is accepted |
| R11 | Stale statements in documents | Fixed | No |
| R12 | Broken references the validator could not see | Fixed (`js5/check_links.py`); ARCHITECTURE.md is exempt as historical | No |
| R13 | Register rows were inaccurate | Fixed | Yes: [REGISTER.md](REGISTER.md) as a whole is pending the author's review |
| R14 | An injected clock was accepted in production | Fixed (C21) | No |
| R15 | Attribution was borrowed from JS3 records | Fixed | No |

## 6. What is not verified

- No independent human has reviewed the code, tests, findings or documents. Claude wrote all of them. The author has run the suite, but has not reported running the validators or the ZIP check.
- The NARROW path has never been exercised with a real approval. The only approvals ever made were TEST fixtures under a SEEDED clock.
- The 33 Greenhouse postings have no description text, so their sponsorship and clearance requirements are unknown (D5.3).
- The text patterns are heuristics and are not exhaustive.
- The JS3 labels were recorded as reviewed by JS3 on 2026-11-24. JS5 did not verify them.
- [packet/transfer-reflection.md](packet/transfer-reflection.md) is a Claude draft and not the author's reflection. *(Update, 2026-12-13: it now states the author's five confirmed answers. Claude drafted the wording.)*

## 7. Reproducing the standalone ZIP

Run these from the repository. The ZIP must be written outside it.

```bash
python3 -m js5.make_zip ~/Desktop/js5_check/js5.zip
```

```bash
cd ~/Desktop/js5_check && unzip -q js5.zip && cd eng_job_5 && PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider -rs
```

The expected result is 443 passed and 3 skipped. The three skips need `.git`, which the ZIP leaves out ([TEST_RESULTS.md](TEST_RESULTS.md)). The offline commands in [README.md](README.md) also run from the extraction.

## 8. The rubric audit

[RUBRIC_AUDIT.md](RUBRIC_AUDIT.md) maps each requirement the author gave in chat to its file and check. The official rubric is not in the project, so the checklist is not a score.

## 9. Files that need the author's attention

*Current-status note (2026-12-13): the consolidated list of what the author must confirm is now in [FINAL_SUBMISSION_READINESS.md](FINAL_SUBMISSION_READINESS.md#the-authors-decisions-recorded-on-2026-12-13). The list below was written on 2026-12-08 and is kept as written.*

1. [FINAL_REVIEW.md](FINAL_REVIEW.md): this document.
2. [APPROVAL.md](APPROVAL.md) v0.3–v0.7: Sections 2.3, 13 (D4, D5) and 14 (C16–C25).
3. [REGISTER.md](REGISTER.md): the data register.
4. [packet/audit-note.md](packet/audit-note.md): the findings and gap account.
5. [DECISION.md](DECISION.md): check that D4 and D5 are recorded as the author meant them.
6. [SIGN_OFF.md](SIGN_OFF.md): sign or withhold, in the author's own hand.
7. [packet/transfer-reflection.md](packet/transfer-reflection.md): rewrite in the author's own words.
8. [SOURCES.md](SOURCES.md) and [FRICTIONAL.md](FRICTIONAL.md): check the AI-involvement disclosure.
9. [TEST_RESULTS.md](TEST_RESULTS.md) and [SIGN_OFF.md](SIGN_OFF.md): check that your test run is recorded the way you reported it.
10. [RUBRIC_AUDIT.md](RUBRIC_AUDIT.md): compare it with the official rubric before handing it to the auditor.

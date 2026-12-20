# CLAIMS.md: claim-to-evidence graph

Each claim my final report makes, the record that supports it, and the check that opens that record.
Generated from `claims/claims.json`; checked by `tools/check_claims.py`, which reads each record
itself (text match, regex, `git merge-base --is-ancestor`, or a presence/absence recomputation on the
raw files). Before: `evidence/js5/claims-check-before.txt`. After: `evidence/js5/claims-check-after.txt`.

| id | claim | record | status | in report? |
|---|---|---|---|---|
| C1 | Filter v1.1 kept 7 of the 160 postings on the Dec 6 Scale AI board (95.6% skipped). | evidence/js5/board-scores-20261206.txt | supported | in report |
| C2 | The full pipeline skipped 17 of the 17 evaluation postings (100%) with 0 disagreements with the expected outcomes. Those outcomes are rule-derived (10) or follow the G2 rule (7), so this shows the code follows the written rules, not that a person agreed (AUDIT.md finding 3). | evidence/js5/eval-run-20261213T214544Z.txt | supported | in report |
| C3 | All 28 gate tests pass. | evidence/js5/tests-after-code-v2.txt | supported | in report |
| C4 | The full suite (421 tests, 393 inherited) passes. | evidence/js5/full-suite-v2.txt | supported | in report |
| C5 | The tests for APPROVAL.md section 10 items 8, 9 and 11 failed against the code before those items were built. | evidence/js5/tests-before-items-8-11.txt | supported | in report |
| C6 | The gate tests were committed before the gate code. | git: df17a5b6 is an ancestor of c202585b | supported | in report |
| C7 | One changed posting invalidated an approval: the gate failed predicates [2, 7] (SIMULATED data). | evidence/js5/controlled-failure/RUN2-20261213T215346Z.txt | supported | in report |
| C8 | The independent verifier, which imports only the standard library, also failed predicate 2 on that stale approval. | evidence/js5/controlled-failure/RUN2-20261213T215346Z.txt | supported | in report |
| C9 | The controlled-failure prediction was committed before the failure was triggered. | git: 8138c2bf is an ancestor of 23eae012 | supported | in report |
| C10 | Posting 4609736005 was on the Nov 10 board and is gone from the Dec 6 fetch. | out/raw/20261110T183029Z_scaleai_a1.json vs out/raw/20261206T213058Z-live_scaleai.json | supported | in report |
| C11 | There were 0 Boston or remote role postings on the Dec 6 Scale AI board and the Dec 8 OpenAI board. | evidence/js5/eeo-citizenship-context.txt + evidence/js5/openai-strict-remote-probe-20261208.txt | supported | in report |
| O1 | Every shortlisted job is live. | none | UNSUPPORTED | removed / kept out |
| O2 | The gate tests also pass on Python 3.11. | none | UNSUPPORTED | removed / kept out |

## Orphan claim removed

**O1, "Every shortlisted job is live."** It was in the report, and the checker marked it UNSUPPORTED
(`claims-check-before.txt`, exit 1). No record supports it: G1 only checks that a posting id appears
in the Dec 6 snapshot, and nothing re-fetches a posting when the approval is given. I removed it from
the report rather than invent support. The honest replacement claim is C10: one posting is shown gone.

**O2** ("also passes on Python 3.11") is kept out of the report: the only source is Claude Code's
Dec 8 statement, and no 3.11 output was saved.

## Graph

```mermaid
graph LR
  C1["C1"] --> RC1["evidence/js5/board-scores-20261206.txt"]
  C2["C2"] --> RC2["evidence/js5/eval-run-20261213T214544Z.txt"]
  C3["C3"] --> RC3["evidence/js5/tests-after-code-v2.txt"]
  C4["C4"] --> RC4["evidence/js5/full-suite-v2.txt"]
  C5["C5"] --> RC5["evidence/js5/tests-before-items-8-11.txt"]
  C6["C6"] --> RC6["git: df17a5b6 is an ancestor of c202585b"]
  C7["C7"] --> RC7["evidence/js5/controlled-failure/RUN2-20261213T215346Z.txt"]
  C8["C8"] --> RC8["evidence/js5/controlled-failure/RUN2-20261213T215346Z.txt"]
  C9["C9"] --> RC9["git: 8138c2bf is an ancestor of 23eae012"]
  C10["C10"] --> RC10["out/raw/20261110T183029Z_scaleai_a1.json vs out/raw/20261206"]
  C11["C11"] --> RC11["evidence/js5/eeo-citizenship-context.txt + evidence/js5/open"]
  O1["O1"] --> RO1["NO RECORD"]
  O2["O2"] --> RO2["NO RECORD"]
```

# CLAIMS.md — the claim-to-evidence graph

**Author:** Prasad Shinde
**Written:** 2026-12-08
**Version:** v1.2 — 2026-12-10: C19–C26, the README's claims; v1.1 — 2026-12-09: C14–C16's notes point at the saved test run (the review's F5). Before it: v1 — 2026-12-08 (28cc8e41)
**Checked by:** tools/check_claims.py (CONTRACT.md v0.24, v0.25), which also checks every link in packet/, README.md and this file

(Brief: "For the claims in your final report ('it skipped 61%,' 'every shortlisted job is live'), trace each to the record that supports it. Mark every claim with no record as unsupported, and show one orphan claim you removed.")

Each row names where a claim is stated, its exact words, and the record that holds it, with the exact words the checker must find there. Where a check's own output exists, that is the record; a document is the record only where it is the decision itself.

## Claims

| Claim | Stated in | Stated as | Record | Record says | Status | Note |
|---|---|---|---|---|---|---|
| C01 | packet/brief.md | 8 of 13 skipped | eval/results/eval_2026-12-06T212430Z.md | Skip rate, skipped ÷ evaluated: 8/13 (62%) | supported | The harness's own report |
| C02 | packet/brief.md | 2 of 2 kept | eval/results/eval_2026-12-06T212430Z.md | Kept ÷ must-keep: 2/2 | supported | The harness's own report |
| C03 | packet/premortem.md | the evaluation matched every prediction | eval/results/eval_2026-12-06T212430Z.md | Predictions matched, on the first word: 13/13 | supported | The harness's own report |
| C04 | packet/brief.md | it counts only within 48 hours of the proposal's observation | APPROVAL.md | An approval counts only within 48 hours of the proposal's observation time | supported | The decision itself; shown by fooling attempt 2 |
| C05 | packet/brief.md | a changed scope is refused in the answer key's test only | tests/expected/gate_cases.md | one scope file's bytes changed after approval | supported | Tested, never shown live: the brief says so |
| C06 | packet/gates.md | A yes names the SHA-256 of the proposal's exact bytes | APPROVAL.md | a SHA-256 computed from the proposal file's exact bytes | supported | The decision itself; shown by demonstration 1 |
| C07 | packet/gates.md | A proposal over ten postings is deferred whole and split | approvals.tsv | "cap": 10, "count": 12 | supported | P3's deferred line |
| C08 | packet/gates.md | a refusal does not bar a later approval | review/supervised_run_2026-12-07.txt | a refusal does not bar a later approval; only a withdrawal does | supported | Fooling attempt 7's note in the run log |
| C09 | packet/action-surface-map.md | two hosts over https, exact match | GATE.md | exact match only, over https: boards-api.greenhouse.io and api.ashbyhq.com | supported | The rule itself; checked in review/verify_register_2026-12-05.txt, check 5 |
| C10 | packet/action-surface-map.md | score_posting only, read-only | review/supervised_run_2026-12-07.txt | Unknown tool: this server has one tool, score_posting | supported | Fooling attempt 4's output |
| C11 | packet/premortem.md | verified because its name is its own SHA-256 | review/supervised_run_2026-12-07.txt | its name: 8d874021f15ecc45b83ea43be6838ba62221de9c4657f72c0294bdcb006d14a9 | supported | The controlled failure's recovery; the hash printed just before it matches |
| C12 | packet/premortem.md | P2 was empty, so no real run's proposal reached the gate | tests/expected/run3_2026-12-06.md | No approval was run on it | supported | Run 3's results |
| C13 | packet/plan.md | One run's prediction was not written first: Run 3's | review/verify_run3_2026-12-06.txt | created 2026-12-06 13:29:50 -0500 | supported | After the run began at 13:17:08 -0500 |
| C14 | packet/evidence.md | One test per case in the three answer keys | CONTRACT.md | one test per case in tests/expected/gate_cases.md v1.2 (57 cases; 654 tests, OK, run by me) | supported | The gate's answer key; the run itself is saved in review/tests_2026-12-09.txt (693 tests, OK, at ed8f9b1a), which evidences the count on that day, not the mapping of tests to cases (the review's F5) |
| C15 | packet/evidence.md | One test per case in the three answer keys | CONTRACT.md | one test per case in tests/expected/harness_cases.md v1 (18 cases; 672 tests, OK, run by me) | supported | The harness's answer key; the run itself is saved in review/tests_2026-12-09.txt (693 tests, OK, at ed8f9b1a), which evidences the count on that day, not the mapping of tests to cases (the review's F5) |
| C16 | packet/evidence.md | One test per case in the three answer keys | CONTRACT.md | one test per case in tests/expected/claims_cases.md v1 (19 cases; 691 tests, OK, run by me) | supported | The checker's answer key; the run itself is saved in review/tests_2026-12-09.txt (693 tests, OK, at ed8f9b1a), which evidences the count on that day, not the mapping of tests to cases (the review's F5) |
| C17 | APPROVAL.md | One review covers at most 10 postings. | — | — | unsupported | A cap I set, not a measurement; the 55-second review of near-identical constructed postings does not test it (APPROVAL.md §6, v2.5) |
| C18 | tests/expected/run3_2026-12-06.md | Run 3 — what I expect, written before it runs | review/verify_run3_2026-12-06.txt | created 2026-12-06 13:29:50 -0500 | removed | The orphan: the file's title claimed a prediction written before Run 3; its creation time, after the run began, refuted it, and the title was relabeled before the file was committed (JS5-CP9) |
| C19 | README.md | 693 tests, OK | review/tests_2026-12-09.txt | Ran 693 tests | supported | The saved run, at ed8f9b1a |
| C20 | README.md | 91 new, 0 kept | tests/expected/run3_2026-12-06.md | FILTER v2 kept 0 of 91 | supported | Run 3's results, from its run report |
| C21 | README.md | 9 live lookups | eval/results/eval_2026-12-06T212430Z.md | Used: 9 lookups | supported | The harness's own report |
| C22 | README.md | 8 of 13 skipped | eval/results/eval_2026-12-06T212430Z.md | Skip rate, skipped ÷ evaluated: 8/13 (62%) | supported | The harness's own report |
| C23 | README.md | the old yes refused on the state row | evidence/seeded/demo2/results/approvals_demo2b.tsv | the newest state version in state/ is 6 | supported | Demonstration 2's refused line, from its throwaway copy |
| C24 | README.md | restored from git, its hash equal to its name | review/supervised_run_2026-12-07.txt | its name: 8d874021f15ecc45b83ea43be6838ba62221de9c4657f72c0294bdcb006d14a9 | supported | The controlled failure's recovery |
| C25 | README.md | The same bytes, clocked 2030, now refused | review/audit_checks_2026-12-09.txt | not yet in its window: clock 2030-01-01T00:00:00Z | supported | The review's F7, closed |
| C26 | README.md | The gate never approved a real run's shortlist | tests/expected/run3_2026-12-06.md | No approval was run on it | supported | P2 was empty; P1, the one real proposal approved through the command, was refused on expiry (approvals.tsv) |

## Changelog
- **v1 — 2026-12-08.** Eighteen rows: sixteen supported claims from the packet, one unsupported claim marked as such, and the orphan removed. The rows were drafted by Claude (Claude.ai) in the review chat at my request; the brief's scope sentence was narrowed the same day, because the supervised run did not show a changed scope; the decisions are mine.
- **v1.1 — 2026-12-09.** C14–C16's notes point at the saved test run, review/tests_2026-12-09.txt (the review's F5). Drafted by Claude (Claude.ai) in the review chat at my request; the decision is mine.
- **v1.2 — 2026-12-10.** C19–C26: the README's claims, each traced to its record. Drafted by Claude (Claude.ai) in the review chat at my request, with the README; the decisions are mine.

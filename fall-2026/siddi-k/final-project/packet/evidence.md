# evidence

*Compiled by Claude on 2026-12-20. Every factual claim below has an id. Its record is named in
[evidence/claims.json](../evidence/claims.json "expects: Every factual claim evidence.md makes"), and
`python -m js5 claims` opens each record and checks it (the generated graph: `reports/CLAIMS-GRAPH.md`). A check shows
only that the record says what the claim says. Claude wrote the claims and their checks; Siddi has not checked them.*

The brief asks evidence to be kept apart by where it comes from. Each claim's `kind` is one of four:
- **code inspection:** reading the code or a review of it;
- **fixture output:** the system run on fixtures, test keys or saved data;
- **model output:** results that depend on Claude's judgments;
- **human observation:** what Siddi decided or recorded.

## Commands and what they showed

| Command | Kind | Observed | Claim |
|---|---|---|---|
| `python -m unittest discover -s tests` | fixture output | 207 tests OK with Windows' and with Git's ssh-keygen (2026-12-20 07:11–07:12 ET) | C16, C16b |
| the same, after D26 (`50c946b4`) | fixture output | 218 tests OK with Git's ssh-keygen, and OK with 2 skipped with Windows' (2026-12-20 08:58 ET) | C18, C18b |
| README's "First run on a clean machine", run by Siddi in a zip of `a6286ac0` | fixture output | every step as README expects; 218 tests OK with 2 skipped (2026-12-20 11:18–11:21 ET; STRANGER-RUN.md §2) | C19 |
| the same steps 1–9, run by a stranger with Python 3.12.10 in a zip of `2705ca3f` | fixture output | every step as README expects; 218 tests OK with 2 skipped (2026-12-20 17:29–17:32 ET; STRANGER-RUN.md §1) | C20 |
| the same, in an export of the folder alone (`c52751e7`) | fixture output | 162 tests OK; the dev replay gave 10/10 | C15 |
| `python -m js5 evalset --set dev` (live, after the D07 fix) | model output | recall 0.67 | C1 |
| `python -m js5 evalset --set dev --replay evidence/evalset/dev-development-20261220T001847Z` | model output (replayed) | recall 1.00 | C2 |
| `python -m js5 evalset --set heldout --final` (once, D13) | model output | 10 of 10 correct; 2 suitable live postings | C3, C4, C5 |
| `python -m js4 run`, then `python -m js5 propose 2026-12-20T02-52-00Z --reconsider 2026-12-13T11-29-30Z` | model output | 15 evaluated: 1 proposed, 3 refused, 11 deferred | C6, C7 |
| `python -m js5 sign 2026-12-20T02-52-00Z refuse --key …` (Siddi's terminal) | human observation | one signed refusal; no real approval exists | C8, C9 |
| the second run, `python -m js5 propose 2026-12-20T04-34-57Z --reconsider 2026-12-20T02-52-00Z` | model output | the refused posting shortlisted again (review finding 3) | C10 |
| the controlled failure (CONTROLLED-FAILURE.md §3) | fixture output | the independent check caught the reuse | C12 |
| Siddi's seeded approvals (D18, D19) | human observation | two, both seeded, in their own register | C11 |
| `python -m js5 release` on R3b again, after review finding 1's fix | fixture output | refused: the text changed since approval | C13 |
| the independent review (D20) | code inspection | 14 findings | C14 |
| the 10b reproduction (throwaway key and agent) | fixture output | a signature with no passphrase typed | C17 |

## What the sample can and cannot show

- **H10 is a genuine limitation (Siddi, D14).** Both judges agreed on a held-out posting, and both were wrong
  ([audit-note.md](audit-note.md "expects: H10: both judges agreed, and both were wrong")).
- **10 of 10 is not perfect classification.** The held-out set has 2 suitable live postings, so its recall rests on
  2 cases (C4).
- **Claude's verdicts vary.** The same posting got different verdicts in two live runs, so the live recall is 0.67
  while the replay is 1.00 ([eval/README.md](../eval/README.md "expects: verdict on the same posting changed between runs")).
- **Claude has seen the held-out set.** It wrote or chose every posting, so the set is protected by procedure only
  ([eval/README.md](../eval/README.md "expects: ## Limitation: Claude has seen the held-out set")).
- Everything else that is open is in [audit-note.md](audit-note.md "expects: Limitations accepted or still open").

## Human observations that are not claims

- Siddi's labels of the 20 evaluation postings: `eval/dev/LABELS.md`, `eval/heldout/LABELS.md`.
- Every decision, verbatim with its time: [DECISIONS.md](../DECISIONS.md "expects: D23").
- What Siddi checked before signing: [gates.md](gates.md "expects: The decisions Siddi made at the gate").
- The record of each step, failure and correction:
  [evidence/implementation/ISSUES.md](../evidence/implementation/ISSUES.md "expects: before any implementation").

Next: [artifact.md](artifact.md "expects: # artifact").

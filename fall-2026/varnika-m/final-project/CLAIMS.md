# CLAIMS — the claim-to-evidence graph

Every number below is recomputed from the saved records by `python3 -m final.claims` (results in
[claims-check.json](claims-check.json)). A claim passes only when the recomputed value equals the value stated here.
*Drafted by Claude Code, 2026-12-20. The residual-gap column is where the sign-off's "not checked" lines come from.*

| # | Claim | Producing mechanism | Evidence (recomputed from) | Decision owner | Residual gap |
|---|---|---|---|---|---|
| C1 | 158 offline tests pass | the test suite | `tests/` run now | Varnika (accepts the tests as hers or not) | tests written by the same author as the code; they test what was foreseen |
| C2 | today's fetch read 725 + 315 + 32 postings with 4 GET requests; the missing board was not found | `agent.loop` | `jobs/runs/2026-12-20T200432Z.json` | Varnika (the fetch's authority) | the run had no per-fetch yes (05-gates G3) |
| C3 | JS2's independent check supports that run record | `check_run.py` (its own parser) | the raw bodies | — | a bug shared by loop and checker |
| C4 | proposal `b34b48a4…`: 10 in the batch (7 flagged), 35 queued; 1,015 of 1,072 skipped | `final.propose` | `runs/…/proposal.json`, fingerprint recomputed | Varnika (the gate) | the filter's skips are rules, not judgments |
| C5 | the system agrees with the Claude judge on all 11 held-out items (10 SKIP, 1 FIT) | `final.evaluate` | `eval/heldout/labels/`, `labels-s1-amendment2/` | Varnika (whether a judge's labels count) | labels are one model's; 10 of 11 are easy skips; H1 untested |
| C6 | on the 6 supplementary items (not held out), 5 agree; the miss is DevOps Engineer, over-flagged | `final.evaluate` | `eval/heldout/labels-supplement/` | Varnika | titles seen in tuning; 6 items |
| C7 | JS5's 25 must-skip items are still skipped with flag v4 | `final.evaluate` | `eval/dev/must-skip.json` + the dev fetch | — | 4 of the 25 were mislabeled by JS5 (FINDINGS F1); the dead posting's "caught" is circular (JS5 review finding 3) |
| C8 | 7 deliberate posting cases and 3 gate cases behave as written before they ran | `final.evaluate`, tests | `eval/deliberate.json` | — | CONSTRUCTED cases cover only what Claude Code thought of |
| C9 | flag v4 and v3 differ on 2 of 1,057 development postings and 2 of 1,072 today | `final.evaluate` | both fetches' raw bodies | — | v4's new patterns are proven only on D1, D2 |
| C10 | the controlled failure's outcome is the one [controlled-failure/README.md](controlled-failure/README.md) states (since the review: step 2 fails T3 and T6) | `final.controlled_failure` | `controlled-failure/evidence/outcome.json` | Varnika (whether the recovery is accepted) | it checks the script against the README, not against PREDICTION.md (review finding 7); a forged log line; the positive control's terminal was injected |
| C11 | 17 judge calls, all accepted, USD 0.80 | `final.heldout judge` | `eval/heldout/labels*/` | Varnika (the spend) | cost is the CLI's report |
| C12 | no real apply-later list exists in this folder | — | `approved/` listed now | Varnika | — (it is a fact about now; it changes if she applies) |
| C13 | every file copied from JS2–JS5 is unchanged, except `jobs/state/` (the agent's memory, updated by today's fetch) and `agent/tools.py` (the Python 3.12 fix, [FINDINGS F9](FINDINGS.md)) | `COPIED.json` | hashes recomputed now | — | the copy's sources are checked only inside the repository |
| C14 | every relative link inside this folder points to a file that exists; 3 links leave the folder (to `../final-project-film/`, which exists on GitHub, not in the Canvas zip) | the links in every `.md`, read the way `js5.links` reads them | run now | — | a link that exists can still say the wrong thing (09-audit-note says who read which targets) |
| C16 | only 2 of the 11 held-out postings were new in today's fetch, the one FIT among them; 9 were in an earlier fetch | the run record's new postings per board | `jobs/runs/2026-12-20T200432Z.json` | — | "new" is the agent's memory (`jobs/state/`), which counts every earlier fetch since JS2 |
| C15 | today's shortlist (batch and queue) is 45 postings, all from `lever/palantir`; 31 carry an escalation flag | `runs/2026-12-20T200432Z/proposal.json`, `queue.json` | counted now | — | a count of flags, not of postings that truly need a clearance |

**Orphans and circularity.** C5 and C6 share one evidence route (one judge, one prompt): a defect in the prompt would move
both. C7 rests on JS5's selection rule, which F1 showed was wrong for 4 items. Nothing in this graph shows that a person
reviewed any of it today.

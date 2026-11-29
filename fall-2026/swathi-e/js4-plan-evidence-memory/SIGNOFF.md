# Sign-off — Job-Search Agent 4

Swathi Baba Eswarappa, 2026-11-28.
Claude Code compiled the Checked, Not checked and Not claiming lists below from the committed records; I reviewed every row. The driver's seat "why" column is my text. My decision is my own.

"How" uses the assignment's categories:
- **by hand:** my own observation or judgment (Swathi).
- **by a test I wrote before reading Claude's code:** not used for any row. Claude Code wrote the tests from my plan and decisions, before the implementation (C3c), and the red runs are committed.
- **by recomputation:** a result recomputed from the saved or committed data.
- **with Claude's help (say which parts):** the parts Claude did are named in the row.

## Checked (which property, by which test)

| Property | Test / evidence | How |
|---|---|---|
| The plan's arithmetic and the review's criticisms hold | `REVIEW.md` Part 2: I verified each criticism; R3 budget arithmetic (2 + 1 + 1 + 5 = 9 > 8) checked myself (`acf59c14`) | by hand |
| Per-board completeness gate: an error, 0 postings or a large drop never becomes absence | `tests/test_gate.py`, `tests/test_memory.py` (tests `c8bc2736`, before the code `e99050f3`) | with Claude's help: Claude Code wrote the tests from my plan, before the code |
| Replayed responses are the saved JS3 bytes | Runs 1 and 2: each sha256 equals the JS3 trace value (`96e1c707`); `tests/test_replay.py` | by recomputation, with Claude's help: Claude Code ran the replay |
| The planted error is caught | Run 3: K4 records summary 99 versus 42 recomputed from the raw fixture as a claim-check failure, and the run finishes (`96e1c707`); `tests/test_reconcile.py` | by recomputation, with Claude's help: Claude Code ran it |
| Counts and ID differences come from raw bytes and agree with memory | K4 on every run: counts equal the summary; Plaid November 17 → 19 and Databricks / Stripe November 17 → 28 diffs from raw bytes equal the memory diffs (`96e1c707`, `daf8b1d3`) | by recomputation, with Claude's help: Claude Code ran the runs |
| A stale write is rejected and leaves the state unchanged | Stale-write demo: expected 2, actual 3, sha256 unchanged (`96e1c707`); two-worker demo: expected 4, actual 5, sha256 unchanged, one rejection line (`911980b6`); `tests/test_memory.py`, `tests/test_two_workers.py` | with Claude's help: Claude Code wrote the tests and ran the demos |
| The premortem's failure is real without the protection, and prevented with it | `PREMORTEM.md` (`92e94a96`) before `tests/test_two_workers.py` (`911980b6`): the simulated JS3 last-writer-wins write loses A's update; `agent/memory.py` rejects B's stale write | with Claude's help: Claude Code wrote the tests after the premortem was committed |
| Fresh is not true, without overclaiming | Live run: 85 Databricks and 104 Stripe postings listed on November 17 were absent on November 28; both positive controls returned 200 with the same ID and title, then 4 lookups returned 404; only the PLAN.md section 6 phrase is recorded (`daf8b1d3`) | with Claude's help: Claude Code ran the single live run at my go-ahead |
| Live requests stayed within the terms gate | Live report: 8 GET to `boards-api.greenhouse.io`, 0 to Ashby, no forbidden parameter (`daf8b1d3`); `TERMS-GATE.md` sha256 checked at S0 | by recomputation from the report, with Claude's help: Claude Code wrote the gate |
| Injection text is treated as data | `tests/test_injection_scored.py` (`08691fa7`): a shortlisted posting (score 6 of 8) keeps the same verdict, score, points and R1-R7 outcomes with the instruction text added; the text is stored only in the notes' `data` string | with Claude's help: Claude Code wrote the test after finding that the C3c fixture was vacuous |
| One notes file survives two workers | `tests/test_two_workers.py`: two real processes, 100 lines, 50 per worker, none broken; demo: earlier 64 lines byte-identical (`911980b6`) | with Claude's help: Claude Code wrote the tests and ran the demo |
| The checks do not import the producer's code | `tests/test_static.py`: `agent/checks/` imports only the standard library and `agent.checks` | with Claude's help: Claude Code wrote the static test |
| The copied JS3 files are what PROVENANCE.md says | Source and destination sha256 values in `PROVENANCE.md` (`e99050f3`) | by recomputation, with Claude's help: Claude Code computed the hashes |

## Not checked

- **The filter's relevance judgments.** K2 checks that a quote exists in the posting, not that the filter's role and experience judgments are right (`EVIDENCE-MATRIX.md` section 3).
- **Most locations.** K3 is too strict to decide most Greenhouse postings: 1,671 of 1,832 were "insufficient" on November 17 (Databricks offices with 1-2 part locations, Stripe offices without a `location`), so it neither confirmed nor contradicted most US claims (P6 not held).
- **The K2 "absent" results.** All 34 replayed and 26 live absent quotes match when tags are removed without a space. They are an artifact of `PLAN.md` normalization step 2, not misquotes. The rule was not changed, so K2 currently reports false "absent" results.
- **Ashby / Plaid liveness.** There is no per-posting endpoint and live Ashby access is no-go, so Plaid absences were never checked directly.
- **P13 live.** No Ashby, unlisted-host or ninth request was attempted during the live run; the refusals are shown only by unit tests with fake transports.
- **What a 404 means.** The four 404 bodies are identical to the generic Greenhouse body for a board that does not exist, so a 404 does not show why a posting is missing.
- **True parallelism in memory.** The memory test controls the order of the two workers' steps; it does not run them truly in parallel.
- **Overlap in the notes test.** The concurrent notes test runs two real processes but does not measure how much their writes overlapped.
- **Recomputing live K2 / K4 from the repository.** The raw live responses are not committed, so others cannot recompute live K2 and K4 from the repository; only the sha256 values are recorded.
- **robots.txt, the providers' privacy policies and server rate limits** (`TERMS-GATE.md` section 3).
- **Recruiter names from Stripe and Plaid.** The name search before pushing used only names found in the November 17 Databricks text. A phone-number search of all JS4 files on 2026-11-28 found no hits, and no "@" character is part of an email address; the only uses are the email-removing pattern in agent/run.py, the sentences that describe it, a Python decorator and a diff header.
- **Pay.** Pay is not claimed (`PLAN.md` section 1; `EVIDENCE-MATRIX.md` C9).

## Not claiming

- I am not claiming that any posting was filled or closed. A 404 after a passing control is recorded only with the `PLAN.md` phrase.
- I am not claiming that any Plaid posting is gone; Plaid absences are "previously listed", with no liveness check.
- I am not claiming that the filter's verdicts are correct for Priya.
- I am not claiming that the two watchers are independent opinions. They read different boards but share one design, one normalization and one filter.
- I am not claiming that the memory protection is safe under every concurrent schedule. It is shown for the controlled order tested.
- I am not claiming that a K2 "absent" result means a misquote.
- I am not claiming that the November 19 Plaid observation is live or current; it is a replay of a saved response.
- I am not claiming permission beyond `TERMS-GATE.md`'s conditional go for Greenhouse.
- I am not claiming anything about pay.

## Driver's seat

| Task | What Claude should do | What I should do | Why that part stays mine (my words) | Evidence |
|---|---|---|---|---|
| Deciding which check counts as independent | List each check's data source, code path and shared dependencies; point out shared failure modes (for example, K1 depends on Greenhouse itself) | Decide which checks count as independent and say so honestly in the matrix and sign-off | I need to decide whether a check is truly independent or just repeating the same information. Otherwise, two checks could make the same mistake. | `EVIDENCE-MATRIX.md` section 3; `tests/test_static.py` |
| The plan and its later changes | Review the plan, find counterexamples and ambiguities, draft wording from my decisions | Verify each criticism, decide each finding, approve each version | Claude suggested improvements, but I had to understand the problems and decide which changes made sense for my project. | `REVIEW.md`; `PLAN.md` section 15 |
| Permission to make live requests | Research and summarise terms, enforce the budget and allow-list in code, show the plan in a dry run | Decide go or no-go per provider, set the budget, give the go-ahead for the one live run | I was responsible for approving real API requests after reviewing the terms and request limits. | `TERMS-GATE.md`; `evidence/runs/c7-live-2026-11-28/` |
| Reading results that contradict my predictions | Report every result as it is, diagnose causes, never change a rule after seeing the data | Decide what a failed prediction means and whether anything changes next | When P5 and P6 failed, I chose to keep the original results and investigate instead of changing the rules afterward. | P5 and P6 in `README.md` |
| What the agent is allowed to claim about a missing posting | Record only the PLAN.md phrases and the evidence behind them | Decide the wording and what it may and may not claim | I didn't want the agent to call a job closed without enough evidence. A 404 alone doesn't prove that. | `PLAN.md` section 6; live run report |

## Signed or withheld

Signed — Swathi Baba Eswarappa, November 28, 2026.

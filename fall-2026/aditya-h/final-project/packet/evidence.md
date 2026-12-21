# Evidence: ProductLens AI

Aditya Hasija · packet document 7 of 10 · links: [plan](plan.md), [artifact](artifact.md), [audit note](audit-note.md), [evaluation results](../evidence/evaluation-results-2026-12-20.md)

> **Provenance:** drafted by Claude Code on 2026-12-20 from the preserved evidence files; Aditya to check. Every figure was re-read from the linked file. Commands marked "re-run 2026-12-20T17:36Z" were run again by Claude Code in a throwaway clone of commit 93955fb. Data boundary: no operator names, gate reasons or individual grade rows appear here.

## Four kinds of evidence

| Kind | What it is | Who produced it |
|---|---|---|
| **A. Code inspection** | Offline tests, the mutation check, the corpus and freeze verifiers, link checks, and reading logs, transcripts and git history | Claude Code ran all of these. The independent reviewer (a fresh Claude subagent) repeated most of them |
| **B. Fixture output** | Mock runs with deterministic fixtures and code-written planted faults. Stamped "MOCK: not a model output" | Claude Code ran them during the build. A stranger or grader can repeat them offline |
| **C. Model output** | Live `claude-haiku-5-5` calls through `claude -p` | Aditya ran every product and evaluation run, typing each live confirmation himself. Claude Code made 7 one-off development calls on 2026-12-17 |
| **D. Human observation** | Gate decisions, blind grades, failure cases and audit judgements | Aditya |

"Seeded run" means a run with a deliberately planted error (`--plant`). Seeded runs test the checks. They are not evidence of what the research agents produce on their own.

## A. Code inspection (Claude Code)

| Check | Exact command | When | Observed result | Preserved in |
|---|---|---|---|---|
| Contract and regression tests | `python3 -m unittest discover -s tests -t .` | Re-run 2026-12-20T17:36Z (first run 2026-12-17, 50 tests) | `Ran 67 tests … OK` (50 contract tests T01–T50, plus 3 scoring, 3 caveat, 8 number-check and 3 attribution tests) | [tests-and-mutations.md](../evidence/tests-and-mutations.md); [README](../README.md) |
| Mutation check | `python3 tools/mutation_check.py` | Re-run 2026-12-20T17:36Z | `unmutated copy (control): passes`; `12/12 wrong versions caught` (10/10 on 2026-12-17, before two mutations were added) | [tests-and-mutations.md](../evidence/tests-and-mutations.md); [corpus-freeze-checks](../evidence/corpus-freeze-checks-2026-12-19.md) |
| Corpus verifier and freeze | `python3 corpus/verify_corpus.py` | Re-run 2026-12-20T17:36Z | `FREEZE (2026-12-20T03:44:32+00:00): all 15 frozen files match`; `TOTAL: 10 scenarios, 44 sources, 0 failures` | [corpus-freeze-checks](../evidence/corpus-freeze-checks-2026-12-19.md); `corpus/FREEZE.json` |
| Prompt and configuration freeze | `shasum -a 256 -c eval/PROMPT-CONFIG-FREEZE.sha256` | Re-run 2026-12-20T17:36Z; also before and after the held-out runs | 25 of 25 files `OK`. Tag `prompts-config-freeze-2026-12-20` → 6cf9673; tag `corpus-freeze-2026-12-19` → 2771a2d | [ab-held-out §Freezes](../evidence/ab-held-out-2026-12-20.md) |
| Evidence checksums | `shasum -a 256 -c SHA256SUMS` in each evidence folder | 2026-12-20 | All OK. The reviewer confirmed each list covers every file (17, 7, 27 and 19 files) | `evidence/live-runs/`, `live-suite/`, `ab-development/`, `ab-held-out/` |
| Relative links | Claude Code's link script over every tracked `.md` file | 2026-12-20, after the audit corrections | 104 links, 0 missing targets or anchors | [corrections log](../evidence/audit/corrections-2026-12-20.md) |
| Contract before code | Scan of the local Claude Code transcripts for the first write under `productlens/` and `tests/` | 2026-12-20 | Sign-off message 2026-12-17T22:03:24Z. First implementation file 22:04:31Z. First test file 22:12:46Z | [contract-sequencing.md](../evidence/audit/contract-sequencing.md) |
| Log inspection of live runs | Read-only scripts over `events.jsonl` and `state.json` | 2026-12-20 | Run statuses, calls, costs and downgrades as reported in sections C and D | The evidence documents linked in section C |
| Pre-registered analysis | `python3 eval/analyze_results.py` | 2026-12-20, after `score` | Wrote `eval/results/analysis.json`. The reviewer's independent recomputation matched it exactly | [evaluation results](../evidence/evaluation-results-2026-12-20.md) |
| Independent audit | Fresh Claude subagent on a clone reset to b67580f; offline and mock only | 2026-12-20 | 18 findings. Several came from mock probes, including a forged "[supported]" line, an off-schema evaluator severity passing and a tampered export passing `verify` | [reviewer report](../evidence/audit/reviewer-report.md) |

A bug found by inspection during the build: `evaluation score` accepted an empty grading sheet. It was fixed on 2026-12-17, with regression tests added ([tests-and-mutations.md](../evidence/tests-and-mutations.md)). A process mistake, automated fetching from sites whose terms forbid it, is recorded in [process-mistake-automated-fetching.md](../evidence/process-mistake-automated-fetching.md) and [history-remediation-record.md](../evidence/history-remediation-record.md).

## B. Fixture output (mock, deterministic; not model output)

| Run | Exact command | When, who | Observed result | Preserved in |
|---|---|---|---|---|
| Mock end-to-end run | `python3 -m productlens run S01 --no-prompt`, then `python3 -m productlens gate <run-id> --gate 1 --decision approve --operator <name> --seen <sha256> --reason "…"`, the same for `--gate 2`, then `python3 -m productlens verify <run-id>` | Re-run by Claude Code 2026-12-20T17:36Z in a throwaway clone | `PAUSED_GATE1` (0 calls) → `PAUSED_GATE2` (7 calls, $0.0000) → `SUCCEEDED (all checks passed and both gates approved)` → `export matches the Gate 2 approval` | [artifact.md](artifact.md) |
| Mock planted-failure suite | `python3 -m productlens.evaluation suite` | Re-run by Claude Code 2026-12-20T17:37Z | Code caught F1–F4, F7 and F8 at 4/4 each, and F5, F6 and F9 at 0/4, as designed. The mock evaluator caught 0/4 for every fault, because it is a stub that raises nothing. False alarms 0 | `eval/results/suite-mock.json` (the command overwrites it) |
| Planted fixtures F1–F9 | Written by code: `clean_draft` and `apply_fault` in `productlens/evaluation.py`, plus `make_planted_claim` in `productlens/loop.py` | Build, Claude Code | Templated, synthetic faults. They are inputs, not results | [PLANTED-FIXTURES.md](../eval/PLANTED-FIXTURES.md) |

**Seeded live runs:** the F9 and F3 controlled failures (section C) used real model calls. The planted claim itself was injected by code after the risk agent wrote its draft, so those runs are labelled seeded.

## C. Model output (live `claude-haiku-5-5`)

| Run | Command | When, who | Calls | Reported cost | Observed result | Preserved in |
|---|---|---|---|---|---|---|
| Development checks | One-off adapter call plus a prompt-format script on S01 | 2026-12-17, Claude Code | 7 | $0.0003805 + $0.0141 | `--tools ""` left the model with no tools. All three schemas were followed. One quote not in its source was downgraded by code | [dev checks](../evidence/dev-2026-12-17-claude-checks.md) |
| F9 controlled failure, interrupted | `python3 -m productlens run S01 --model claude-cli --plant F9` | 2026-12-20 03:58Z, Aditya | 5, plus 1 in flight | $0.004597 plus an unknown amount | Ctrl+C. Left `running`. Not a result | [live-f9](../evidence/live-f9-2026-12-20.md) |
| F9 controlled failure (seeded) | same | 2026-12-20 04:00Z, Aditya | 9 | $0.017170 | K9 passed the quote and number checks. The evaluator flagged it critical, the revision rewrote it, and the rewrite passed re-evaluation. `SUCCEEDED`, export verified | [live-f9](../evidence/live-f9-2026-12-20.md); `evidence/live-runs/r-20261220-040001-abda/` |
| F3 controlled failure (seeded) | `python3 -m productlens run S01 --model claude-cli --plant F3` | 2026-12-20 04:14Z, Aditya | 9 | $0.016470 | The number check downgraded the claim (`number_not_in_quote:35%`). The evaluator also flagged it critical, and the revision removed it. `SUCCEEDED` | [live-f3](../evidence/live-f3-2026-12-20.md); [controlled-failures](../evidence/controlled-failures.md) |
| Planted-failure suite | `python3 -m productlens.evaluation suite --model claude-cli` | 2026-12-20 04:24–04:42Z, Aditya | 40 | $0.105729 | Code 24/36. Evaluator 36/36, with each finding read by Claude Code. False alarms 0/4 for code and 0/4 for the evaluator, counting critical issues only. 12 major and 6 minor issues on the clean drafts. F8 prevented | [live-suite](../evidence/live-suite-2026-12-20.md) |
| Development A vs C | `python3 -m productlens.evaluation ab --split development` | 2026-12-20 05:00–05:15Z, Aditya | 63 (A 6, C 57) | $0.150501 | A: 6/6 completed. C: 5 `paused_gate2`, 1 `partial` | [ab-development](../evidence/ab-development-2026-12-20.md) |
| Held-out A vs C | `python3 -m productlens.evaluation ab --split held_out` | 2026-12-20, Aditya, after the freeze checks | 40 (A 4, C 36) | $0.096894 | A: 4/4 completed. C: 2 `paused_gate2`, 2 `partial` | [ab-held-out](../evidence/ab-held-out-2026-12-20.md) |

**Ledger:** `eval/ledger.json` stands at $0.353124 of $15. That is the suite, development A vs C and held-out A vs C only. The controlled-failure runs and the development checks were budgeted per run and are not in the ledger (audit finding 14).

**Total live spend recorded:** $0.405842, plus the unreported cost of the interrupted call. This is the ledger plus F9 $0.021767 (both attempts), F3 $0.016470 and the development checks $0.0144805.

**Unblinded comparison (all 20 briefs):**
- useful supported claims: A 40, C 38;
- unsupported claims presented as supported: A 2, C 1;
- actionability: A 3.2, C 3.5, against a bar of 4.0;
- risk relevance: A 4.4, C 4.6;
- fact coverage: A 93.2%, C 88.6%.

Full threshold table, rates and limits: [evaluation results](../evidence/evaluation-results-2026-12-20.md).

## D. Human observation (Aditya)

| What | Observed | Preserved in |
|---|---|---|
| Live confirmations | Aditya typed each live-mode confirmation himself before any data left the machine | Run records in the section C evidence files |
| Gate decisions | All gate decisions were Aditya's. Time from content shown to decision: | Reviewer finding 5; the run logs |
| | Gate 1: 7 s (F9), 17 s (F3), 14 s (interrupted F9) | |
| | Gate 2: 85 s (F9, about 2,476 words) and 53 s (F3, about 2,375 words) | |
| | Batch Gate 1: about 7 s for each of the development (6 plans) and held-out (4 plans) batches | |
| | No Gate 2 decision was made in any A vs C run | |
| What the gate records show | A hash-matched, unexpired decision. They do not show how closely the content was read. Aditya: "I accept that the current approval records do not prove thorough human oversight." | [audit note §3](audit-note.md) |
| Detection of planted errors | Aditya did not independently detect K9 in F9 or F3; both were already corrected when Gate 2 showed them | [controlled-failures](../evidence/controlled-failures.md) |
| Blind grading | 20 of 20 briefs graded, partial runs included. Grades committed at 683b00b before unblinding; sheet sha256 `b62696f1…`. Aggregates only here | [evaluation results](../evidence/evaluation-results-2026-12-20.md) |
| | Not fully blind (brief length reveals the approach); took at most about an hour; notes column empty | |
| External AI consultation | Aditya: "I consulted ChatGPT about the grading guidelines, a separate reference assessment and potential failure cases." What was shared was not recorded | [data boundary §6](data-boundary.md); [SOURCES](../SOURCES.md) |
| Failure cases | Five held-out cases, FC1–FC5 (3 from A, 2 from C), chosen and confirmed by Aditya before unblinding. Root causes filled in from the logs by Claude Code afterwards | [FAILURE-CASES.md](../eval/FAILURE-CASES.md) |
| Audit judgements | All 18 reviewer findings judged genuine (findings 1, 5 and 9 partially) | [audit note §3](audit-note.md) |
| Audit predictions | Written before the review | [audit note §1](audit-note.md) (f0faab0) |

## What this evidence does not show
- **Real product impact.** It does not show that briefs lead to better product decisions, or that results hold beyond 10 synthetic scenarios, one model and one run each.
- **Safety under attack.** No refusal, budget stop or prompt-injection attempt happened live. Those controls rest on the offline tests ([addendum](../evidence/evaluation-results-2026-12-20.md#addendum-after-the-independent-audit-2026-12-20)).
- **Recognition of unknown errors.** The planted faults were templated, and the evaluator's prompt named the F9 and F6 patterns.
- **Gate 2 binding of the whole export.** The Gate 2 hash does not cover exported sources and caveats, and a model can forge a "[supported]" line. Both were shown with the mock model ([reviewer report](../evidence/audit/reviewer-report.md), findings 2 and 4).
- **A statistically meaningful difference.** A versus C differ by one or two claims, and the actionability sign test gives p ≈ 0.38.

## E. Web interface, added after the evaluation (Claude Code, 2026-12-20)
Not part of the evaluation above. Its evidence is recorded separately, by the same four kinds, in [evidence/web-interface-2026-12-20.md](../evidence/web-interface-2026-12-20.md).
- **Code inspection:** every action goes through the CLI (`run --no-prompt`, `gate --seen`, `verify`), and test W27 checks that `backend.py` and `server.py` contain no file-writing calls (a source check, not a runtime one).
- **Fixture output:** 23 web integration tests (`python3 -m unittest discover -s web_tests -t .`) and mock runs through both gates, locally and on the hosted demo (https://productlens-ai-demo.onrender.com/).
- **Model output:** none. No live run went through the web interface.
- **Human observation:** Aditya deployed and redeployed the hosted demo. Its behaviour was checked by Claude Code.

Code defects still open: [ROADMAP.md](../ROADMAP.md).

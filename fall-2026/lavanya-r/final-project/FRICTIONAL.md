# FRICTIONAL: README Checker final project

> **Entries: written by Lavanya R.** The facts table below was compiled by Claude from commits and saved files on
> 2026-12-20 so entries can cite them; it is not an account of experience. Label any entry written after the
> fact as retrospective, with the date it was written.

## Facts to cite (dates, commits, evidence)

| Date | What happened | Evidence |
|---|---|---|
| 2026-12-13 | Project chosen: README Checker, narrowed | — |
| 2026-12-14 | Verdict rules and premortem drafted in four rounds after gap checks | [draft 1](notes/2026-12-14-rules-and-premortem-draft1.md) → [draft 4](notes/2026-12-14-rules-draft4.md) |
| 2026-12-15 | 13 test cases and two decisions; tests failing before code | `1189501e`; [failing output](evidence/test-runs/2026-12-15-all-tests-before-code.txt) |
| 2026-12-15 | Container choice A (one per README run, not per step: a change from the pitch) | [decision](notes/2026-12-15-container-decision.md) |
| 2026-12-15 | Loop and gate rules; first gated run approved in the terminal | `42fdc41e`; [transcript](evidence/gate/2026-12-15-smoke-decide-terminal.txt) |
| 2026-12-15 | Fixture table and answer key; batch-gate rule change | [fixture plan](notes/2026-12-15-fixture-plan-v1.md) |
| 2026-12-16 | pip in the container prints a root-user `WARNING`, so rows 3 and 13 could not be "pass" | [pip output](evidence/test-runs/2026-12-16-pip-output-index-up-plain-install.txt); `318041a2` |
| 2026-12-19 | Answer key changes (row 17 → incorrect config path; rows 3/13 → warning); held-out sealed | [decisions](notes/2026-12-19-answer-key-decisions.md); `f272798e` |
| 2026-12-19 | First dev gate refused: prerequisite lines listed as steps; prompt tuned | [refused](out/dev-2026-12-19/REFUSED.md); [tuning 1](evidence/tuning/2026-12-19-extract-prompt-prerequisites.md) |
| 2026-12-19 | First approved dev run: d04 and d05 missed; Claude called the outage blocked; network check found nothing | `out/dev-2026-12-19-b/`; [controlled failure](evidence/controlled-failure/README.md) |
| 2026-12-19 | Seeded replay before/after recovery; 5 real judgments; file-list fix | [tuning 2](evidence/tuning/2026-12-19-judge-file-list-and-signals.md); [decisions](notes/2026-12-19-recovery-and-d04-decisions.md) |
| 2026-12-20 | Tuning frozen; dev rerun 3 of 3; held-out once 5 of 5; baseline also 5 of 5 on held-out | [results](eval/RESULTS.md); [freeze](notes/2026-12-20-path-rule-freeze-audit-predictions.md) |

## Entries

All seven entries were written on 2026-12-20, after the events they describe, and are labelled retrospective.
Each "Episode" date and the commit list were added from the facts table above.

### 1. Verdict rules — Retrospective, 2026-12-20 (episode: 2026-12-14 to 12-15)

I first wrote that a warning counted if it mattered to the person setting up the project. The gap checks showed that two readers could make different choices. I changed the rule to use an explicit warning signal, then separated an uncertain cause from a confirmed README defect. I also moved literal placeholders to fail before execution. Claude turned the cases into tests. I kept the expected results and the decision about what counts as evidence. Next time I would check the overlap between rules before writing the code.

Evidence — [Draft 1](notes/2026-12-14-rules-and-premortem-draft1.md), [draft 4](notes/2026-12-14-rules-draft4.md), [verdict tests](tests/test_verdicts.py). Commit: `1189501e` (rules, cases and failing tests, before any code).

### 2. Pip warning — Retrospective, 2026-12-20 (episode: 2026-12-16 to 12-19)

I expected the greeting installs to work. The saved pip output showed a root-user `WARNING` even though the install succeeded. I changed rows 3 and 13 from pass to warning at line 13 before sealing the key. I kept them as working fixtures. Claude supplied the output, and I made the scoring decision. Next time I would record the runtime warning behavior before locking the key.

Evidence — [Pip output](evidence/test-runs/2026-12-16-pip-output-index-up-plain-install.txt), [answer-key decisions](notes/2026-12-19-answer-key-decisions.md). Commits: `318041a2` (pip output saved), `f272798e` (key locked and held-out sealed).

### 3. Refusing the gate — Retrospective, 2026-12-20 (episode: 2026-12-19)

I expected the screen to list actions a reader could take. Claude also listed bare requirements such as Python 3.11, creating ten extra unclear steps. I refused the screen in writing before any commands ran. I asked for a rule that skips prerequisite descriptions while retaining vague actions such as setting up a database. Claude changed the prompt. The new screen had no extra unclear steps. The fixtures did not test vague prose, so I would add an independent example before trusting that distinction more widely.

Evidence — [Refusal](out/dev-2026-12-19/REFUSED.md), [tuning log](evidence/tuning/2026-12-19-extract-prompt-prerequisites.md), [extraction prompt](checker/prompts/extract.txt). Commits: `f272798e` (refusal recorded), `4d5d6fee` (prompt change).

### 4. Controlled failure — Retrospective, 2026-12-20 (episode: 2026-12-19)

I expected Claude to blame a dependency timeout on the README. In f16, Claude said blocked, but the network check missed pip's wording. The five additional real judgments also said blocked. I chose a labelled seeded replay using the real receipt and a stand-in fail reply. Before recovery the code accepted fail. After the approved phrase additions it changed the verdict to blocked. I learned that the replay demonstrates the check's behavior without showing that Claude naturally made the mistake. Next I would try an independent outage receipt.

Evidence — [Controlled failure](evidence/controlled-failure/README.md), [recovery decisions](notes/2026-12-19-recovery-and-d04-decisions.md). Commit: `4d5d6fee`.

### 5. Baseline comparison — Retrospective, 2026-12-20 (episode: 2026-12-20)

I wanted the held-out run to show whether the checker caught the planted defects. It caught 5 of 5 with 0 false alarms, and the exit-code baseline scored the same. I kept that comparison in the results. The checker scored 4 of 4 on the failure set against the baseline's 1 of 4, where cause, promised output or runner limits mattered. Claude helped produce the runs and scores. I would need a fresh, independently selected set before claiming an advantage beyond these fixtures.

Evidence — [Results](eval/RESULTS.md), [freeze note](notes/2026-12-20-path-rule-freeze-audit-predictions.md). Commit: `4d5d6fee`.

### 6. Reviewing Claude's work — Retrospective, 2026-12-20 (episode: 2026-12-15 to 12-20)

I accepted the test code that Claude wrote from my cases and rules. I changed the d04 approach after the first run blocked a wrong filename because the judge could not see the project files. I approved sending relative file names and checking cited paths. I rejected the first gate screen when it included prerequisite lines. Claude did the implementation work, while I chose which changes to approve. I would keep reviewing the assertions and the actual gate screen before another run.

Evidence — [Verdict tests](tests/test_verdicts.py), [recovery decisions](notes/2026-12-19-recovery-and-d04-decisions.md), [refused screen](out/dev-2026-12-19/REFUSED.md). Commits: `1189501e` (tests), `4d5d6fee` (file-list fix).

### 7. What remains unresolved — Retrospective, 2026-12-20 (episode: 2026-12-20)

I froze tuning before the held-out evaluation and recorded the results. The audit report still found gaps in timeouts, approval binding, citation checks and the seal's treatment of hidden files. Claude's review helped identify them. I have not shown that the checker handles real READMEs or that a matching quote proves the cause. I would keep use limited to supervised synthetic fixtures until an independent evaluation and a review of the safety gaps support a wider decision.

Evidence — [Audit report](evidence/audit/2026-12-20-reviewer-report.md), [freeze note](notes/2026-12-20-path-rule-freeze-audit-predictions.md), [results](eval/RESULTS.md). Commits: `4d5d6fee` (audit report), `6a98d9a0` (audit responses).

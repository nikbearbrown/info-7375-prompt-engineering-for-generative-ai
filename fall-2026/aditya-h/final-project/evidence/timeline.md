# Project timeline with commits (for FRICTIONAL.md and the final explanation)

Compiled by Claude Code on 2026-12-20 from `git log`, [DECISIONS.md](../DECISIONS.md) and the evidence files. These are facts and pointers, not Aditya's account; his account is in [FRICTIONAL.md](../FRICTIONAL.md).

- **Times:** git commit times in ET.
- **Hashes:** commits before a484362 keep their original hashes. Later commits are the post-rewrite hashes (see [history-remediation-record.md](history-remediation-record.md)).
- **"Claude Code"** means the assistant that built the system. Aditya ran every live run and made every gate decision.

## Before code (12-07 to 12-17)

| When | What happened | Who | Accepted, modified or rejected | Evidence |
|---|---|---|---|---|
| 12-07 | Claude Code proposed narrowing the November PRD to a command-line tool: Python, frozen corpus, mock model by default, two gates, A vs C | Claude Code proposed; Aditya said "Yes, set them up" | **Accepted** | 3f23dd5, [proposal/BUILD-PROPOSAL.md](../proposal/BUILD-PROPOSAL.md) |
| 12-14 | Interview round 1: brief | Aditya's words | Brief §4 and §9 **rewritten by Aditya** after Claude Code challenged who checks meaning and the pitch dates | 4b08ed5, [interview/](../interview/) |
| 12-14 | Round 2: data boundary and action surface | Aditya | Kept the five tools Claude Code proposed (**accepted**); his own boundary rules | f4cfe04 |
| 12-14 | Chose `claude -p` rather than an API key, a URL-plus-excerpt corpus, a friend for the stranger run, and building in his personal repo first | Aditya | Chose from Claude Code's options | DECISIONS rows 12-14 |
| 12-15 | Round 3: plan and gates. Split frozen (held out S04, S06, S09, S10) | Aditya | Budget numbers **accepted** from Claude Code's suggestions. **F9 added by Aditya**, and the thresholds are his | bc8232c, [eval/split.json](../eval/split.json) |
| 12-17 | Round 4: pre-mortem (F9 primary, F3 secondary; dated Dec 15 by Aditya) and contract T01–T50 | Aditya | Blind grading **accepted** from Claude Code, with his own conditions; useful-findings guard and Haiku-first are his | b18f001 |
| 12-17 17:04 | Gate signed in chat, 67 s before the first implementation file was written | Aditya | — | a484362, [audit/contract-sequencing.md](audit/contract-sequencing.md) |

## Build (12-17)

| When | What happened | Who | Evidence |
|---|---|---|---|
| 12-17 17:18 | Core system, 50 contract tests, corpus, evaluation harness, mutation tool | Claude Code wrote all of it | 77e491b |
| 12-17 17:20 | **Bug found:** the scoring step accepted an empty grading sheet. Fixed, with 3 regression tests (53 tests) | Claude Code found and fixed it | 8d2226d |
| 12-17 | **Process mistake:** Claude Code fetched Baymard and IIE pages automatically, although both sites ban it. It did so again for their terms pages on 12-19 | Claude Code | [process-mistake-automated-fetching.md](process-mistake-automated-fetching.md) |

## Corpus and terms review (12-19)

| When | What happened | Who | Accepted, modified or rejected | Evidence |
|---|---|---|---|---|
| 12-19 | Aditya's rule: flag any source with unclear permission instead of keeping it silently | Aditya | — | DECISIONS 12-19 |
| 12-19 19:08 | Source caveats reach the agents, evaluator, baseline, Gate 1 and exports (56 tests) | Claude Code, after Aditya's corpus decisions | — | 8070a3c |
| 12-19 19:25 | Terms review: 18 sources replaced; prohibited publishers removed (Baymard, Microsoft, FIDO Alliance, IIE, NAFSA) | Claude Code checked terms; Aditya decided | — | 6fef3a3, [corpus/CORPUS-REVIEW.md](../corpus/CORPUS-REVIEW.md) |
| 12-19 | Aditya approved the corpus **subject to corrections**: spelled-out percentages in the number check (same method for A and C, with regression tests), licences and credits wherever excerpts appear, non-commercial use | Aditya | Claude Code's corpus **modified** | DECISIONS 12-19 |
| 12-19 | **Mutation check made honest.** A missing corpus in the sandbox had made every mutant fail for the wrong reason, inflating the catches. An unmutated control run must now pass first | Claude Code found it | — | DECISIONS 12-19 |
| 12-19 | Git history assessed (nothing run), then **rewritten with Aditya's authorisation** to remove 12 prohibited excerpts. The gate commits kept their hashes | Claude Code assessed; Aditya decided | — | [history-remediation-plan.md](history-remediation-plan.md), [record](history-remediation-record.md), 4b89445, 722d87c |
| 12-19 22:44 | Corpus and reference facts frozen (67 tests) | Aditya approved | — | 2771a2d, tag `corpus-freeze-2026-12-19` |
| 12-19 | "Percentage points" read as "%": recorded, not fixed | Aditya: scope closed | — | DECISIONS 12-19 |

## Live runs (evening of 12-19 ET = 12-20 UTC)

| When | What happened | Who | Evidence |
|---|---|---|---|
| 23:00 | **F9 controlled failure.** The first attempt was interrupted with Ctrl+C after 5 calls, because no progress output made it look stuck. On the second run, the evaluator flagged K9 critical and the revision fixed it. Aditya approved both gates and **did not independently detect K9**. UX limits recorded | Aditya ran it | a164ae9, [live-f9-2026-12-20.md](live-f9-2026-12-20.md) |
| 23:21 | **F3.** The number check downgraded the plant and the revision removed it; claim ids collided across sections | Aditya ran it | 360b2e3, [live-f3-2026-12-20.md](live-f3-2026-12-20.md) |
| 23:53 | **Planted-failure suite:** code 24/36, evaluator 36/36, 40 calls, $0.1057. Findings read by Claude Code | Aditya ran it | 877da5d, [live-suite-2026-12-20.md](live-suite-2026-12-20.md) |
| 00:20 | **Development A vs C:** 12 runs, 1 C partial; years and document numbers wrongly downgraded | Aditya ran it | a34aec1 |
| 00:21 | Prompts and configuration frozen | Claude Code; Aditya verified before the held-out runs | 6cf9673, tag `prompts-config-freeze-2026-12-20` |
| 00:47 | **Held-out A vs C:** 8 runs, 2 C partial | Aditya ran it | ca1c35f |

## Grading and results (12-20)

| When | What happened | Who | Evidence |
|---|---|---|---|
| 00:51 | Blind packet of 20 briefs | Claude Code | 3e7008e |
| 00:56 | Aditya's two grading rules confirmed (what counts as useful supported; when years and identifiers need support) | Aditya | a5be0b1, [eval/GRADING-GUIDE.md](../eval/GRADING-GUIDE.md) |
| 01:51 | Grades committed before unblinding | Aditya graded; he consulted ChatGPT on the guidelines and failure cases | 683b00b |
| 01:57 | **Friction:** the failure cases were first reported done but had not been saved. Aditya gave them in chat; Claude Code checked and wrote them up, and Aditya confirmed | Both | ffc5228, [eval/FAILURE-CASES.md](../eval/FAILURE-CASES.md) |
| 01:57 | Pre-registered analysis script | Claude Code | 1cfe146 |
| 02:00 | Key committed (hash matched); Aditya ran `score` | Aditya | 351d0a2 |
| 02:03 | Results. **C did not justify its complexity for research quality.** Actionability 3.5 against 4.0; one-claim differences | Claude Code computed; the decision is Aditya's | d555384, [evaluation-results-2026-12-20.md](evaluation-results-2026-12-20.md) |

## Audit (12-20)

| When | What happened | Who | Evidence |
|---|---|---|---|
| 02:05 | Five predictions committed before the reviewer was launched | Aditya | f0faab0 |
| 12:15 | Reviewer report: 18 findings, saved verbatim | Fresh Claude subagent | 47dfce8, [audit/reviewer-report.md](audit/reviewer-report.md) |
| 12:35 | All 18 judged genuine or partly genuine. Documentation corrected with a record; code defects moved to the roadmap | Aditya judged; Claude Code recorded | 93955fb, [audit/corrections-2026-12-20.md](audit/corrections-2026-12-20.md), [ROADMAP.md](../ROADMAP.md) |
| 12:38 | Gap Account | Aditya's words | 0a5f6d0, [packet/audit-note.md](../packet/audit-note.md) |

## Moments where Aditya's position held against Claude Code
- **"Do not run it on my behalf":** every live run and gate decision was his.
- **Terms first:** sources were removed even where that left thin evidence (S01 has no permitted abandonment rate, S05 has no student count). The history rewrite followed from the same rule.
- **Scope closed:** UX, Ctrl+C, id collisions and percentage points were recorded, not fixed, despite the temptation to polish.
- **No tuning:** prompts, thresholds and the split were left unchanged after the development results, and after unblinding.
- **Not claiming detection:** he did not claim to have spotted K9 at Gate 2.

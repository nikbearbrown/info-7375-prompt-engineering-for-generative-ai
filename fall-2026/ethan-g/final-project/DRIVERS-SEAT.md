# Driver's seat

What I did in this project, and which parts stay mine. What Claude contributed is listed in [SOURCES.md](SOURCES.md).

## What Claude did

*Drafted by Claude Code (Claude Opus 5.5) from the repository and its history, checked by Ethan on 2026-12-20."*

**Wrote the system, to tests written first.**

- All the code: everything in `datasentry/`, the top-level scripts (`setup_data.py`, `build_v2.py`, `get_green.py`, `freeze_heldout.py`, `cleaning_evidence.py`, `run_tests.sh`, `run_demo.sh` and the others), and the planner's and writer's prompts inside the system, all written from Ethan's contract.
- Every test in `tests/`, written from the contract and, for most of the code, committed before the code it tests (the "Test … before …" commits). That includes the version 2 acceptance tests, written from Ethan's version 2 decisions ([tests/test_v2_acceptance.py](tests/test_v2_acceptance.py)).

**Built and ran what needed no decision.**

- Built the data files from the public months, following Ethan's cleaning rules, and the counts behind those rules ([counts.json](results/2026-12-18-v2-cleaning-evidence/counts.json)).
- Ran the seven scripted failure cases, the replays and the run report ([results/run-report.md](results/run-report.md)), and scored the experiment's October after the run when Ethan asked.
- Ran three fresh-clone checks. The first found that a fresh clone couldn't confirm Ethan's approval, because the planted copies it is bound to aren't in git; `setup_data.py` now rebuilds them (tests `c6527860`, fix `efb5dc29`).

**Drafted documents, for Ethan to check.**

- The README, [SOURCES.md](SOURCES.md) and [REQUIREMENTS-MAP.md](REQUIREMENTS-MAP.md).
- Four packet documents: [data boundary](packet/02-data-boundary.md), [action-surface map](packet/03-action-surface-map.md), [evidence](packet/07-evidence.md) and [artifact](packet/08-artifact.md). Ethan checked each one.
- Section 2 of the [audit note](packet/09-audit-note.md) (how the review was set up), which Ethan checked.
- On Ethan's contract: at his request, seven typing fixes and "In version 1," on two lines, before version 2 was committed. Ethan wrote the contract and made every other edit himself.

**Set up the independent review, and acted on it.**

- Made the reviewer's copy (without Ethan's audit note or the git history), wrote its prompt, and started a fresh Claude Code session with no memory of building the project. Ethan's predictions were committed first.
- Fixed finding 1 after Ethan decided it should be fixed: a file-access guard after the code policy, tests first (`b8afd4a3`, `818b6e86`).
- Corrected its own documents against the findings (`ea659aa0`).

**Answered when asked.** When Ethan asked what the evidence pointed to at a gate, or which decision it would make, it gave its reading. Several times its suggested wording went into Ethan's documents when he chose to use it.

**Where it got things wrong.**

- **The code policy it wrote could be bypassed** (finding 1), and its own tests didn't catch that. The reviewer did.
- **The constants gap:** its limit reader missed limits kept in top-level constants, so the gate screen Ethan approved yellow-v2-2 from was incomplete (finding 2). It fixed the reader between runs (`55870a0e`), after that approval.
- **Its README told the controlled failure more cleanly than the records** (finding 4), and several of its documents had drifted from the records (finding 9).
- **It missed one of Ethan's decisions:** the experiment's October wasn't scored automatically, as he had decided. It was scored afterwards, at his request, and labelled that way.
- **Other slips, each fixed when found:** the test suite hung at the pause; the run report read the wrong October file; and once, while checking a finding, it rewrote a run record (`citations.json`) and restored it from git at once.

**What it ran at Ethan's request, and what it never did.**

- It made one live run, the [wiring check](runs/2026-12-17_065110_wiring-check/), when Ethan asked for it ("run the short wiring check now"). That was a check that the parts connected, not an evaluation run. Every other live run was Ethan's, in his own terminal.
- After Ethan scored February 2025, it ran the diagnosis he asked for ("yes, run the diagnosis"), which found the one flagged good row, the 1,702-mile trip ([diagnosis](approved/2026-12-17_202751_controlled-failure-rerun/diagnosis-yellow-2025-02.json)). That re-reads a month already scored; it isn't a new score.
- It never opened the gate (the gate refuses inside a Claude Code session), never scored an after-approval set, never made a decision on Ethan's behalf and never pushed anything.

## What I did

### Chose the project and set the rules
I chose the project in my October pitch ([what changed since](README.md#changed-since-the-october-pitch)), and I wrote the contract, [CONTRACT.md](CONTRACT.md), versions 1 and 2: what the agents may see and do, the pass line, the budget, the gate and what must never happen.

### Made the version 2 decisions
I decided the cleaning rules, June 2026 as the unseen month, the 25% headroom and 365-day date rule, the stop-point pause and the declared runs, all before any version 2 run ([version-2-decisions.md](packet/version-2-decisions.md)).

### Predicted before each set of runs
I wrote [the premortem](packet/06-premortem.md) before building, and predictions before each set of runs ([version 1](packet/predictions.md), [green](packet/predictions-green.md), [version 2](packet/predictions-v2.md)), with my gate criteria fixed in advance.

### Ran the system
I ran every live run in my own terminal except the wiring check: the controlled failure and its rerun, final-2 and final-3, the ablation, the live injection run, the extras, green, and the five version 2 runs. I wrote [the controlled-failure stop-point note](packet/controlled-failure-stop-point.md).

### Decided at the gate
In version 1, I approved the controlled-failure rerun and refused final-2. In version 2, I deferred yellow-v2-1, approved yellow-v2-2, deferred yellow-v2-3 and refused green-v2. Each decision has a reason in my own words ([gate-log.jsonl](approved/gate-log.jsonl), [05-gates.md](packet/05-gates.md)).

### Scored the unseen months
I scored February 2025 ([version 1](approved/2026-12-17_202751_controlled-failure-rerun/heldout-yellow-2025-02.json)) and June 2026 ([version 2](approved/2026-12-18_043719_yellow-v2-2/heldout-yellow-2026-06-v2.json)), each once, after the approval.

### Ran the audit
I committed my predictions before the review, ruled on all 12 findings, compared them with my predictions, and recorded the failed cases and the Gap Account ([09-audit-note.md](packet/09-audit-note.md)).

### Wrote and checked the documents
I wrote the brief, plan, gates, audit note and transfer reflection myself, and I decided every fact, decision and ruling in them. After writing the first draft, I asked Claude Code whether any corrections or additions should be made. Based on its feedback, I made the changes myself and told Claude Code to commit them. Claude Code wrote the four sections on the data boundary, action-surface map, evidence and artifact, and set up the audit's section 2, then I reviewed it and approved it. FRICTIONAL and the sign-off are still to come.

### Made the project's calls
- no separate branch;
- the Saturday cut-off;
- leaving the two deferrals as they are;
- fixing only finding 1 after the review;
- deciding to narrow, not ship.

I also downloaded the documentation PDFs by hand, wrote the search question sets ([retrieval_questions.json](eval/retrieval_questions.json)), and chose search version 2 ([recall, v1 against v2](results/2026-12-17-retrieval-v2/recall-v1-v2.json)).

## What stays mine, and why

- **The gate.** An agent can't approve its own work. In version 2, the writers set limits from the headroom rule's own arithmetic, and only my criteria caught it.
- **Predictions before results.** They only count if they come from someone who hasn't seen the results, and the person accountable for the project has to be the one making them.
- **The contract.** What counts as good data, and what must never happen, are value judgments, not engineering ones.
- **Rulings on the review.** Deciding whether a finding is genuine needs someone accountable for the claims it challenges.
- **The after-approval scoring.** It's the one honest test, so a person decides when it happens, and it happens once.

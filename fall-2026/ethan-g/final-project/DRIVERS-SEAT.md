# Driver's seat

## What Claude did

*Drafted by Claude Code (Claude Opus 5.5) from the repository and its history, for Ethan to check.*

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

*Ethan's to write.*

## What stays mine, and why

*Ethan's to write.*

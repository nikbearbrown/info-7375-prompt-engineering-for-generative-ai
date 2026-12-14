# Job-Search Agent 5 — The Gate, the Register, and the Supervised Run

**Author:** Prasad Shinde · INFO 7375 · **Written:** 2026-12-10 · **Folder:** fall-2026/prasad-s/js5-gate-register-run/

WorthLoop watches four employers' public job boards for postings worth a junior product manager's time, judged for a fictional persona, Alex Rivera. JS5 adds a human gate: a shortlist is a proposal, and nothing counts as approved until I approve its exact bytes with the approval command, inside its expiry, against the current state. It also adds a register of the data and the people the project touches, and a supervised run that tried to fool the gate, each step predicted before it ran.

## Language, toolchain, and what it touches
- Python 3.13 (the code needs 3.11 or later), the standard library only, no third-party package.
- No model and no API key: the agent calls no model ([REGISTER.md §3](REGISTER.md#3-never)). Claude's part in the work is under "Who did what".
- Network: only boards-api.greenhouse.io and api.ashbyhq.com, over https, exact host ([GATE.md §5](GATE.md#5-permission-policy)). Every run is started by me; nothing runs on a schedule.
- Run every command from this folder.

## The commands
```
python3.13 -B -m unittest discover -s tests                              # the tests
python3.13 -m agent                                                     # a live run of the agent
python3.13 -m agent --seed BOARD_KEY=PATH                                # a seeded run, labeled seeded in its report
python3.13 tools/approve.py approve proposals/<file>.md                   # or check, withdraw, refuse
python3.13 tools/propose.py constructed --postings <file> --clock <UTC>   # or p1, split
python3.13 -B tools/eval_harness.py                                      # the evaluation set
python3.13 -B tools/check_claims.py                                      # the claims and the packet's links
```

## What ran in JS5
Past tense only for what ran and is on record; constructed and seeded runs are labeled so.

| When | What | Kind | What happened | Record |
|---|---|---|---|---|
| 2026-12-06 | Run 3 | live | Finished, with the deliberate failure on js2nosuchboard; 91 new, 0 kept; state version 4; an empty proposal. Its expectations were written after it ran, and are labeled reconstructed | [Run 3's record](tests/expected/run3_2026-12-06.md#6-results-logged-2026-12-06-after-the-run) |
| 2026-12-06 | The evaluation run | live lookups; 5 of its 13 entries constructed | 9 live lookups; 8 of 13 skipped; both must-keep controls kept; every prediction matched, the set having been built from limits already known | [the evaluation's results](tests/expected/eval_set.md#6-results-logged-2026-12-06-after-the-run) |
| 2026-12-07 | The supervised run: P3, demonstration 1, fooling attempts 1 to 7, demonstration 2 and the controlled failure | constructed and seeded; attempts 1, 3, 5 and 7 and the controlled failure in throwaway copies | P3 deferred whole, split, part 1 approved and part 2 refused; the tamper refused on the fingerprint; the old yes refused on the state row; a well-formed hand-typed line counted; the lost copy caught and restored from git, its hash equal to its name | [the supervised run's results](tests/expected/supervised_run_2026-12-07.md#9-results-logged-2026-12-07-after-the-runs) |
| 2026-12-08 | The review | Claude (Claude.ai), in the review chat; not independent of the work | Fourteen findings, F1 to F14, each ruled by me | [the audit note](packet/audit-note.md#2-the-reviews-findings) |
| 2026-12-09 | Build 5, and the re-check | the re-check in a throwaway copy | The same bytes, clocked 2030, now refused: not yet in their window | [the re-check](review/audit_checks_2026-12-09.txt) |
| 2026-12-09 | The tests | — | 693 tests, OK | [the saved run](review/tests_2026-12-09.txt) |

## Where everything is
| The brief asks for | Here |
|---|---|
| APPROVAL.md and the gate's code and tests | [APPROVAL.md](APPROVAL.md); tools/gate.py, tools/approve.py, tools/propose.py; tests/test_gate_cases.py, one test per case in [the answer key](tests/expected/gate_cases.md) |
| REGISTER.md | [REGISTER.md](REGISTER.md) |
| The controlled-failure record | [its prediction](tests/expected/supervised_run_2026-12-07.md#8-the-controlled-failure-a-lost-approved-copy-v11-planmd-a3), [PLAN.md A3](PLAN.md#a3--2026-12-07-the-controlled-failure-runs-form), and [its result](tests/expected/supervised_run_2026-12-07.md#9-results-logged-2026-12-07-after-the-runs) |
| The claim-to-evidence graph | [CLAIMS.md](CLAIMS.md), checked by tools/check_claims.py |
| The ten-document packet | [packet/](packet/README.md) |
| The audit note with the Gap Account | [packet/audit-note.md](packet/audit-note.md) |
| The decision and transfer reflection | [packet/transfer-reflection.md](packet/transfer-reflection.md) |
| The sign-off | [SIGNOFF.md](SIGNOFF.md) |
| SOURCES.md and FRICTIONAL.md | [SOURCES.md](SOURCES.md); [FRICTIONAL.md](FRICTIONAL.md) |

## What JS5 does not show
The gate never approved a real run's shortlist: Run 3's proposal was empty, and every approval on record is of a constructed or a seeded proposal. Everything that remains open is in the audit note's [§5](packet/audit-note.md#5-unresolved) and the sign-off's "Not claiming".

## Inherited from JS4
JS5 began as a copy of JS4 at commit b4c0aa4d, committed unchanged as JS5-CP3 (6d3bf9f7): the agent and 597 of today's 693 tests, PLAN.md, GATE.md, CONTRACT.md, EVIDENCE_MATRIX.md, PREMORTEM.md and SEAL.md, state versions 1 to 3, and JS4's runs, evidence and review records. Everything since is JS5's, each change in git log. In review/, a file committed at JS5-CP3 is JS4's; `git log --diff-filter=A --format='%h %s' -- review/<file>` shows when any file arrived.

## Reading a proposal on GitHub
A proposal's header lines (Proposal, Produced by, State, Observation time, Scope, Exit) are plain lines with no list markers, so GitHub renders them as one paragraph. The raw view shows them as the gate reads them, one per line.

## Who did what
- Claude Code built the code in five builds from my prompts; each prompt and report is saved in review/, and I committed each build, with its trailer, after running the tests myself.
- Claude (Claude.ai), in the review chat and in my main chat, drafted many of the documents at my request; each document's changelog says which parts. The review chat also reviewed the work, so its review is not independent of it.
- Mine: every decision and ruling, every approval and refusal in approvals.tsv, and the parts each changelog marks as mine. The audit note's predictions, rulings and Gap Account, the transfer reflection, the sign-off and FRICTIONAL.md were drafted by Claude (Claude.ai) in my main chat from the record, at my request; the judgments in them are mine by ratification, and SIGNOFF.md §5 gives the split document by document.

## Changelog
- **v1 — 2026-12-10.** JS5's README, replacing the copy JS4's came in as. Drafted by Claude (Claude.ai) in the review chat from the record, at my request; checked and edited by me.
- **v1.1 — 2026-12-10.** "Who did what" corrected: the audit note's predictions, rulings and Gap Account, the transfer reflection, the sign-off and FRICTIONAL.md were drafted by Claude (Claude.ai) in my main chat and are mine by ratification, as each file now states.

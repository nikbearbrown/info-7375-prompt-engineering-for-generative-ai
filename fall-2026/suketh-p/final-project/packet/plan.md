# Plan

Drafted by Claude Code on 2026-12-17 from the record, after the build. After the read-only review, the student sent corrections on 2026-12-17, and Claude Code made them that day; each is listed in the audit note, under "Corrections". **The student confirmed the corrected page on 2026-12-18.**

What Fine Print is for, and what success means, is in [brief.md](brief.md). The approvals this plan calls G1 to G10 are in [gates.md](gates.md). What each step may read, write and send is in [action-surface-map.md](action-surface-map.md). The commands and their results are in [evidence.md](evidence.md).

## When this was written

Chapter 15 says the six pre-build files, this one among them, are written "before Claude executes anything". This page was written after the build, on 2026-12-17. It records the steps as they ran, with the commit and the log behind each one. Nothing on it is backdated.

These existed before the build. All times are EST.

| Before the build | Whose | When |
|---|---|---|
| The October pitch, [PROJECT-BRIEF.md](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/8e244c3c/fall-2026/suketh-p/final-project-film/PROJECT-BRIEF.md) | Its header says Claude Code drafted it from the student's A3 record, and that §2's alternatives, §5's background rule and §7 are from the student's own answers | committed 2026-10-14 (`8e244c3c`) |
| [design/DESIGN.md](../design/DESIGN.md) | Claude Code's. The student never approved it as a whole | first written by 11:58 on 2026-12-12 |
| [The Phase 1 plan](../design/plans/2026-12-13-phase-1-foundation.md), 9 tasks | Claude Code's | 12:07 on 2026-12-13 |
| The student's twelve rules and five test cases, [CONTRACT.md](../CONTRACT.md) | The student's | received 13:21:43 on 2026-12-13; the rules committed 14:04 (`bdaab510`), the test cases 14:07 (`f7454d36`) |
| [Capture request C1](../approvals/REQUEST-C1.md) | Claude Code's | 13:20 on 2026-12-13 (`9687b998`) |
| [The Phase 2 plan](../design/plans/2026-12-13-phase-2-agent.md), 14 tasks and a Runs section | Claude Code's, drafted by a background agent | 14:42 to 15:03 on 2026-12-13, updated at 15:30 |
| [The premortem](pre-mortem.md) | The student's | received 13:21:43 on 2026-12-13; committed 15:28 (`5eb5ed34`) |

The times for DESIGN.md and the plans come from [design/README.md](../design/README.md). Git dates those copies 2026-12-15, the day they were copied in.

**The order was not clean.** At 12:07 on 2026-12-13, Claude Code took a message from the student as the go-ahead to build the parts that did not depend on open questions ([design/README.md](../design/README.md)). Phase 1 (`f30bed79` at 12:09 to `9687b998` at 13:20: the code, then request C1) came before the student's rules arrived at 13:21:43. Phase 1 carried JS5's modules and built the capture, the sample, the model transport and the labelling page. The agent itself, Phase 2 (the loop, the decision and the gate), started at 15:45 (`ff2336b9`). That was after the contract (14:04), the student's five failing tests (`80dfb316`, 14:17) and the premortem (15:28).

## The steps as they ran

```mermaid
flowchart TD
  P1[Phase 1 code] --> CAP[Capture, G1] --> S[Sample and label page] --> L[Labels]
  K[Contract, tests, premortem] --> P2[Phase 2 code and review fixes]
  P1 --> P2
  P2 --> CF[Controlled failure and recovery, G2]
  L --> CF
  CF --> DEV[Development runs and two prompt changes, G3 to G6]
  DEV --> FR[Freeze fp-3]
  FR --> HO[Deliberate cases, then the held-out run, G7]
  HO --> OS[Open-status checks, G8 and G9]
  OS --> GATE[The student's gate session, G10]
```

Each step names what it needed, its limits, its evidence and how it ended.

**Who ran the live steps.** Claude Code ran each live step (2, 10 to 13, 16, 19 and 21) on the student's machine. Each began after the student's approval had been committed word for word ([approvals/APPROVALS.md](../approvals/APPROVALS.md)). The student ran the gate's `review` and `gate-decide` themselves (step 22). Step 20's walkthrough came from a clean-copy check that the student's GPT-based desktop workspace assistant ran through `exec_command`, not from the classmate's session (the student, 2026-12-17). Step 23, the brief's fallback, is the student's own clean clone: in their words, "I tested Fine Print myself from a fresh GitHub clone".

| # | Step (EST) | Needed | Limits | Evidence | Ended |
|---|---|---|---|---|---|
| 1 | Phase 1, the code and then request C1, 2026-12-13, 12:09 to 13:20 | DESIGN.md, the Phase 1 plan, the go-ahead taken at 12:07 | offline; each test committed before its code | `f30bed79` to `9687b998`; [test logs](../evidence/test-runs/README.md) | 9 tasks done |
| 2 | Capture C1, 13:37:45 to 13:37:57 | step 1; G1 | 9 requests, 10 s each, 180 s in all | `2efae4e2`; [console](../evidence/live/2026-12-13-capture-1-console.txt) | 9 of 9 boards answered; 3,566 postings |
| 3 | Seen list, sample and label page, 13:50 to 13:55 | step 2 | offline; seed `20261213` | `48a36e87`, `8fc3011f`, `35831f67`; [sample log](../evidence/sample/2026-12-13-sample.txt) | 60 postings: 30 development, 30 held-out ([eval/SAMPLE.md](../eval/SAMPLE.md)) |
| 4 | The student's contract, tests and premortem, 14:04 to 15:29 | the student's message of 13:21:43 | none | `bdaab510`, `f7454d36`, `80dfb316` ([5 failing tests](../evidence/test-runs/2026-12-13-contract-student-RED.txt)), `5eb5ed34`, `a04adb82`, `6103384c` | committed before any Phase 2 code |
| 5 | Phase 2 code, Tasks 1 to 13, 15:45 to 21:30 | step 4 | offline; tests first | `ff2336b9` to `1dd7435b`; [test logs](../evidence/test-runs/README.md) | 13 tasks done |
| 6 | A fresh review of Tasks 1 to 13, then its fixes, 21:52 to 23:02 | step 5 | tests first | [the Phase 2 plan's last section](../design/plans/2026-12-13-phase-2-agent.md); `5c779c6b` to `261f79b3` | 8 fixes and a follow-up to fix 4; Task 14 moved before the development run |
| 7 | The controlled-failure command, 2026-12-14, 09:50 to 09:55 | step 5 | no model call, no request | `bb46cfa6`, `10b9b9f8` | done |
| 8 | The labels, 10:07 | the label page (step 3) | filled by a GPT-based desktop workspace assistant at the student's request; committed before any run | `8d8d0366` (60 labels), `bfbf4076` (CF1) | done |
| 9 | The controlled failure, the recovery and the control, 10:09 to 10:16 | steps 4, 7 and 8 | PLANTED replies on a SYNTHETIC posting; no model call | [the casebook](../eval/controlled-failure/README.md) | caught by label CF1; rule 3 widened, which the student accepted by 10:48 (G2); the control still ruled Alex out |
| 10 | D1, run `2026-12-14-dev-1`, 10:49:07 to 10:49:08 | steps 8 and 9; G3 | 120 calls; 150 calls a UTC day | `ec986d2a`; [console](../evidence/live/2026-12-14-dev-1-console.txt); [approvals/APPROVALS.md](../approvals/APPROVALS.md), D1 | stopped at its first call: the `claude` sign-in had expired |
| 11 | D1's rerun, `2026-12-14-dev-2`, 14:21:29 to 14:24:43 | the student's new sign-in; G4 | 119 calls | `648da2f8`; score `e453fe54`, [DEV-1.md](../eval/DEV-1.md) | FAIL: 13 of 18 agree (17 needed) |
| 12 | Prompt fp-2, then D2, `2026-12-14-dev-3`, 16:00:46 to 16:03:50 | "Yes, make both"; G5 | 119 calls | `428c76e9`, `39baa947`; score `8b7fb03b`, [DEV-2.md](../eval/DEV-2.md) | FAIL: 16 of 18 |
| 13 | Prompt fp-3, then D3, `2026-12-14-dev-4`, 17:35:09 to 17:38:19 | "Build it"; G6 | 89 calls | `948c7d9b`, `98516a40`; score `9fe4f9a3`, [DEV-3.md](../eval/DEV-3.md) | 17 of 18, the 17 needed |
| 14 | Freeze fp-3, 17:49 by APPROVALS.md (the commit is dated 17:50) | "Freeze fp-3" | none | `7dcebdf4`; [frozen-prompt.json](../eval/frozen-prompt.json) | frozen |
| 15 | The six deliberate cases, picked and run at 18:12 | G7 | PLANTED replies; no model call | `dbeb2826`; the run committed as `7d7f4fcc` | 6 of 6 planted faults caught |
| 16 | H1, `2026-12-14-heldout-1`, 2026-12-15, 09:43:55 to 09:47:21 | steps 14 and 15; G7 | 120 calls; each posting read once | `7f6fe283`; score `216d4e85`, [REPORT.md](../eval/REPORT.md) | FAIL: 17 of 19 agree (18 needed). The result stands |
| 17 | The replay on four Pythons, 09:50 | step 16 | no model call, no request | `f0caa376`; [log](../evidence/test-runs/2026-12-15-replay-fresh-copies.txt) | the same 30 decisions on 3.10, 3.12, 3.13 and 3.14 |
| 18 | The README's commands in a fresh copy, 10:03 to 10:13 | step 17 | none | `3819abd2`, `a51971bb`, `63844bc8`, `05df278d`, `b6b8149d`; [first fresh copy](../evidence/test-runs/2026-12-15-readme-commands-fresh-copy-1.txt), [fresh clone](../evidence/test-runs/2026-12-15-fresh-clone-from-github.txt) | one failing test found and fixed; the README corrected |
| 19 | L1, `2026-12-15-open-1`, 20:02:57 to 20:03:04; its four pages at 20:03:43 | step 16; G8 | 5 requests | `65ff5e8c`, `2bf3207a` | all 14 postings open. The pages expired at 20:03:43 on 2026-12-16 with no decision in this project |
| 20 | The stranger run: the classmate's session, scheduled for 1 p.m. on 2026-12-15. The walkthrough sent that evening came from the student's GPT-based desktop workspace assistant | step 18 | a clean local copy at `2232bbc2` | `44bedb13`; [STRANGER-RUN.md](../STRANGER-RUN.md) | the README gained a retry value beside three commands. What the classmate ran is unconfirmed |
| 21 | L2, `2026-12-17-open-2`, 12:09:31 to 12:09:38; its four pages at 12:10:00 | G9 | 5 requests | `c2b2427e`, `a335d1fa` | all 14 postings open |
| 22 | The student's gate session, 2026-12-17, 12:11:29 to 12:12:12 | step 21; G10 | the gate's rules ([gates.md](gates.md)) | `8ea82968` | 9 shortlisted, 4 refused, 1 deferred. Later that day the student withdrew L01 from the working shortlist by an audit correction, which leaves 8 ([shortlist/README.md](../shortlist/README.md)) |
| 23 | The student's own clean clone, the brief's fallback, 2026-12-18, 11:45 | the push of `5712b865` (09:48); the classmate's account still pending | a fresh clone of `5712b865` from GitHub; Python 3.12.7 on macOS 27.0.1 | [STRANGER-RUN.md](../STRANGER-RUN.md); [terminal output](../evidence/stranger-run/2026-12-18-student-clean-clone.txt) | each command printed the line the README gives; no command needed changing. Two of the six checks are not in the log (evidence.md, 1.14) |

**The run IDs.** Request D1 covers two run IDs: `dev-1`, which stopped at its first call, and its rerun `dev-2`. D2 ran as `dev-3` and D3 as `dev-4`. The reports are numbered by request: [DEV-1.md](../eval/DEV-1.md) scores `dev-2`, [DEV-2.md](../eval/DEV-2.md) scores `dev-3` and [DEV-3.md](../eval/DEV-3.md) scores `dev-4`. [eval/LIMITS.md](../eval/LIMITS.md), point 3, has the same table.

**Run after the table:** the course validator, `python3 scripts/validate_course.py`, at 17:25 on 2026-12-17; the lines it printed included none about this folder (0 lines; [packet-check log](../evidence/packet/2026-12-17-packet-checks.txt)). The audit's read-only review, 17:26 to 17:50 on 2026-12-17, on commit `fc396cbf` ([its reply](../evidence/packet/2026-12-17-review-reply.txt)).

**Not run yet:** the zip. The demo was recorded on 2026-12-18; the student narrated it themselves that afternoon and approved the new cut (README.md, "Where it stands"). Two clones of the release commit, `5712b865`, from GitHub ran on 2026-12-18, after its push (evidence.md, 1.12).

## Budgets

| Limit | Value | Where it is enforced |
|---|---|---|
| Calls to Claude per posting | 4 | `loop.DEFAULT_BUDGET` ([fineprint/loop.py](../fineprint/loop.py)) |
| Actions per call | 20 | `loop.DEFAULT_BUDGET` |
| Lookups per posting | 1 in code; 0 in every approved run | `loop.DEFAULT_BUDGET`, `policy.LOOKUPS_PER_POSTING`; each approval |
| Calls per run | the approval's number, at most 150 | `run.MAX_CALLS` ([fineprint/run.py](../fineprint/run.py)) |
| Calls per UTC day | 150, counted before each call | `run.DAY_CAP` |
| Postings per run | 60 | `run.MAX_POSTINGS` |
| Time per run | 60 minutes | `run.RUN_SECONDS` |
| Requests per network run | the approval's number | `policy.NetworkApproval` ([fineprint/policy.py](../fineprint/policy.py)) |

What each approval allowed, and what the run used ([approvals/APPROVALS.md](../approvals/APPROVALS.md)):

| Run | Approved | Used |
|---|---|---|
| `2026-12-13-capture-1` | 9 requests | 9 |
| `2026-12-14-dev-1` | 120 calls | 1, which failed |
| `2026-12-14-dev-2` | 119 calls | 30, one per posting |
| `2026-12-14-dev-3` | 119 calls | 30 |
| `2026-12-14-dev-4` | 89 calls | 30 |
| `2026-12-14-heldout-1` | 120 calls | 30 |
| `2026-12-15-open-1` | 5 requests | 5 |
| `2026-12-17-open-2` | 5 requests | 5 |

The state counted 91 calls on the UTC day 2026-12-14 and 30 on 2026-12-15.

## Stop conditions and refusal paths

**The loop, per posting** ([fineprint/loop.py](../fineprint/loop.py)) has six exits: `resolved`, `escalated`, `budget-exhausted`, `model-error`, `refused` and `call-failed`. A reply never ends the loop by its own say-so. Code decides the outcome.
- In the four live runs that finished, every posting ended `resolved` after one call.
- The only other exit seen in a live run was `call-failed`, on dev-1's first posting.
- In the PLANTED deliberate run, case 5 ended `escalated` on a planted 404.

**A run** ([fineprint/run.py](../fineprint/run.py)) is refused before it reads any posting, and writes nothing, when:
- no approval names it;
- its folder already exists;
- the labels file lacks a complete, valid row for any posting of the split;
- for held-out, the frozen prompt is not the prompt as it is now;
- a posting is missing from the capture;
- or the state cannot be read.

Once running, it ends `finished`, `incomplete` (60 minutes), `budget-exhausted` (the approval's limit, the day cap or 60 postings) or `error` (a failed call, or two postings in a row ending `model-error`). Seen in the record:
- dev-1 ended `error`;
- the other four live runs ended `finished`;
- the clean-copy check's walkthrough, the student's GPT-based desktop workspace assistant's own account, reports that a replay under a run ID already used was refused; no log of that check is in the repository ([STRANGER-RUN.md](../STRANGER-RUN.md)). `test_existing_run_id_refused` pins the refusal ([tests/test_fp_run.py](../tests/test_fp_run.py)).

**Network runs** (the capture and the two checks) send a request only under an approval that names the run and a limit, only as an HTTPS GET to the two board hosts, and write only inside their own folder ([fineprint/policy.py](../fineprint/policy.py)). All three finished within their limits.

**The score** fails a run by the student's rule 10 ([CONTRACT.md](../CONTRACT.md)). It failed dev-2, dev-3 and the held-out run.

**The gate** accepts a decision only when its checks on the whole page pass: the page's SHA-256, the sole approver, the 24 hours, one decision per page, a readable decision time, and verdicts on postings the page holds. Inside an accepted decision, a posting whose open status is stale, or whose sponsorship unknown is not acknowledged, is deferred, not shortlisted. [gates.md](gates.md) lists each refusal and the test that pins it.

**Never.** There is no code path to apply, email, message or log in ([action-surface-map.md](action-surface-map.md)).

## What changed the plan

1. **The fresh review**, reported at 21:52 on 2026-12-13, found problems in Tasks 1 to 13. Eight fixes followed, each test first. Task 14, the controlled failure, moved before the development run, so the development score and tuning would use the final rule 3, and a later replay of the held-out run would report the same decisions (the Phase 2 plan, last section).
2. **D1's first call failed** at 10:49 on 2026-12-14, because the `claude` command's stored sign-in had expired. The student signed in again. The rerun needed a new run ID and a new approval (G4).
3. **dev-2 failed**, 13 of 18, with three unsupported clearances. The student chose "Yes, make both": prompt fp-2 and a code check (`428c76e9`), then D2.
4. **dev-3 failed**, 16 of 18. The student chose "Try another fix", then "Build it": prompt fp-3 (`948c7d9b`), then D3, under [the fp-3 plan](../design/plans/2026-12-14-fp-3-kind-versus-amount.md).
5. **dev-4 reached the bar**, 17 of 18. Claude Code recommended a freeze. The student answered "Freeze fp-3", and H1 followed.
6. **The held-out run failed**, 17 of 19. Nothing changed. The held-out postings are read once ([REQUEST-H1.md](../approvals/REQUEST-H1.md)), and the result stands.
7. **The README's fresh-copy check** found a test that had failed since `dbeb2826`. It was fixed in `a51971bb`, and the README was corrected in `63844bc8`.
8. **L1 moved.** At 13:04 on 2026-12-15 the student moved it from 2 pm to after 8 pm, in their own words ([APPROVALS.md](../approvals/APPROVALS.md)).
9. **L1's pages expired** at 20:03:43 on 2026-12-16 with no decision in this project. Request L2 followed ([REQUEST-L2.md](../approvals/REQUEST-L2.md)). On 2026-12-15 a separate assistant had run the gate commands on those pages in a writable snapshot, outside this project ([eval/LIMITS.md](../eval/LIMITS.md), point 11).
10. **The clean-copy check's suggestion** put a retry value beside three README commands. The student's GPT-based desktop workspace assistant ran that check. It was first credited to the classmate; the student corrected that on 2026-12-17 ([STRANGER-RUN.md](../STRANGER-RUN.md)).
11. **The audit correction.** After the gate session, the student stood by L01's label, ruled out, and withdrew L01 from the working shortlist. The gate's own records still show the approval ([APPROVALS.md](../approvals/APPROVALS.md), L2, "Audit correction").

## Where the build departed from the written plans

- **The Phase 2 plan's own list of changes from DESIGN.md** ("Changes from DESIGN.md to log when this plan is approved"):
  - the shortlist is the gate's own file;
  - the controlled failure uses a SYNTHETIC posting, as the student's premortem planned ("a labelled synthetic posting"), not a real one;
  - the deliberate cases use development postings;
  - for the gate's open status, only a 404 means gone;
  - DESIGN.md's record check (5.3) flagged "nice to have", "bonus" and "plus" as well as "preferred". The build named only "preferred". "Nice to have" and its spellings came with the student's recovery (`7ed4cfa5`). "Bonus" and "plus" never did (`checks.RULE3_WORDS`).
- **A changed prompt reads the development split again** (`b3e147e0`, `8ef0486c`). As planned, the resume rule would have skipped every development posting after a prompt change, so tuning could never have read anything.
- **The deliberate cases ran before the held-out run**, at 18:12 on 2026-12-14. The plan's Runs section put their run after the held-out run, and so does REQUEST-H1, under "After the run". REQUEST-H1 added only that the picks come before any held-out result is read. The deliberate run makes no model call. Five of its six postings are from development; case 2's is not (next point).
- **Deliberate case 2, DC2, is a posting from outside the 60, with no label.** REQUEST-H1 allowed a posting from outside the sample only as one "that the student then labels". DC2 was never labelled, and `labels/deliberate-labels.tsv`, which the cases file names, does not exist. In the student's ruling, 2026-12-17, it is recorded as this departure and treated as a planted guard check: it shows what the code does with its planted fault, nothing about agreement with a label ([evidence.md](evidence.md), 1.7).
- **Three development requests needed four run IDs** (above).
- **The plan's Tuesday gate session** did not happen on Tuesday. L1 ran that evening and its pages expired. The student decided on L2's pages on 2026-12-17.
- **The replay check** ran in fresh copies outside the repository (`f0caa376`), with one run ID per Python, such as `2026-12-15-replay-python3.10`, not the plan's `2026-12-15-replay-1`.

## What this page does not show

- **That the student approved the plans.** The plans are Claude Code's. The student's decisions are the ones recorded in [CONTRACT.md](../CONTRACT.md), [the premortem](pre-mortem.md) and [approvals/APPROVALS.md](../approvals/APPROVALS.md). Where the plans differ from those records, the records hold ([design/README.md](../design/README.md)).
- **When DESIGN.md and the plans were written.** Their times come from Claude Code's working notes and the files' own change times. Git cannot confirm them.
- **The judgments.** The reviewer's findings, the student's rulings, their Gap Account and their sign-off, withheld on 17 December 2026 and given on 18 December 2026, are in [audit-note.md](audit-note.md). The student's decision, to defer live use, is in [transfer-reflection.md](transfer-reflection.md). Claude Code's comparison of the options, Memo A, is [memo-a.md](memo-a.md).

The student confirmed this page on 2026-12-18, with the other corrected drafts (the audit note, "Corrections").

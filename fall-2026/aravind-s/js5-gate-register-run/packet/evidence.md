# Evidence: what was run, what was observed, and what kind of evidence each is

Written 2026-12-09, after the supervised run (JS5). Claude Code drafted it from the records, and I read and approved it on 2026-12-09 ("Yes, commit"); every number below is
copied from the file it cites. Chapter 15 asks to keep five kinds of evidence apart, so each section below is one
kind. A claim in the report points at a row here, and a row points at its record.

## 1. Deterministic output on fixtures (the same input gives the same result every time)

| What | Command (from the repo root) | Observed | Record |
|---|---|---|---|
| the whole test suite | `python3 -m unittest discover -s tests -t .` | 770 tests, OK, 1 skipped (the private-folder scan, which runs only where my private folder exists; run there with `JOB_AGENT_PRIVATE_DIR` set, it passes), 2026-12-09 | this command |
| my own gate test, written before I read the gate's code | `python3 -m unittest tests.test_aravind_gate` | passes: a changed description refuses the use, the queue stays empty, all three postings come back | [tests/test_aravind_gate.py](../tests/test_aravind_gate.py) |
| APPROVAL.md's 24 gate cases and the red-team cases | `python3 -m unittest tests.test_approval tests.test_approval_redteam` | pass | the two test files |
| the gate against the independent checker | `python3 -m unittest tests.test_crosscheck_approval` | pass; on its first run it found one real disagreement (the gate's effects and rollback wording), fixed in 19340f8 | [tests/test_crosscheck_approval.py](../tests/test_crosscheck_approval.py) |
| planted mistakes | `python3 tools/mutants.py` | 179 of 179 caught, 2026-12-08, 1:02 to 3:35 AM ET, on commit 19340f8 | [js5/MUTANTS-2026-12-08.md](../js5/MUTANTS-2026-12-08.md) |
| the controlled failure | `python3 tools/controlled_failure.py` | the gate kept counting 4 queued postings while the file held 5; the checker failed the queue check and named the added posting; a later use's queue check would refuse | [js5/CONTROLLED-FAILURE.md](../js5/CONTROLLED-FAILURE.md) |
| the evaluation | `python3 tools/score_eval.py js5/eval/2026-12-07T044944Z` | the agent skipped 12 of 20 cards; 15 of 20 agree with my labels; Trick B fooled it. 13 of the 20 cards were drawn from kinds meant to be skipped, and the 2 dead cards are skips by kind, not by the filter; of the 8 cards the agent kept, I labeled 3 skip | [RESULTS.md](../js5/eval/2026-12-07T044944Z/RESULTS.md) |
| the register's shape | `python3 -I tools/check_register.py` | status review-required: no problem, 8 rows routed to review because they are personal | [REGISTER.md](../REGISTER.md) |

## 2. Code inspection (read, not run)

- The agent has no code path that sends, emails, messages, applies, logs in or opens a posting link; its only network
  call is the HTTPS GET to three hosts, built from one template per system ([GATE.md](../GATE.md)). The tests enforce
  the hosts and budgets; the absence of a send path is a reading of the code, by Claude Code.
- The gate makes no model call, and neither do the watchers (`search`): `CLAUDE_CALLS = 0` in `job_agent/plan.py`.
- The gate reads its own queue files only when a use writes one and when a later use checks them (APPROVAL.md
  Section 4, step 8), confirmed by the controlled failure in section 1.

## 3. Model output (written by Claude, kept word for word)

| What | When | Record |
|---|---|---|
| the red-team attack on the gate: a fresh Claude subagent that had not seen the gate being built | 2026-12-07, 04:40 to 04:59 UTC | [js5/attack/2026-12-07T044037Z/](../js5/attack/2026-12-07T044037Z/README.md): 11 holes and 4 kinds of crash, all fixed and tested; 3 spec gaps, one fixed and two kept as known gaps by my decision; one more finding (R1), fixed |
| the independent checker's code, written by a helper told not to open the gate's code, and its 37 questions about the wording | 2026-12-06 to 2026-12-07 | [tools/check_approval.py](../tools/check_approval.py); its briefs and every file it opened: [js5/checker-helper/](../js5/checker-helper/README.md); the answers are in APPROVAL.md 1.1's changelog |
| the reviewer's audit | not yet run | [audit-note.md](audit-note.md) |

The supervised run itself used no model output: no Claude call was made by the agent on either live day.

## 4. Human observation (mine, recorded when it happened)

| What | When | Record |
|---|---|---|
| my rules, failure sentence and tricks | 2026-12-06 | [APPROVAL.md](../APPROVAL.md) Section 1 |
| my labels for the 20 cards, before the agent ran on them | 2026-12-08 | [LABELS.md](../js5/eval/2026-12-07T044944Z/LABELS.md) |
| my controlled-failure prediction, locked before the trigger | 2026-12-08, 4:50 PM ET | [js5/CONTROLLED-FAILURE.md](../js5/CONTROLLED-FAILURE.md) |
| my decision on live day 1: approve 4, defer 1; review time 3 min 58 s; how I read them, in my words | 2026-12-08 | [js5/LIVE-DAY-1.md](../js5/LIVE-DAY-1.md) |
| my reviewed recovery from the controlled failure ("C: both") | 2026-12-09 | APPROVAL.md 1.2; CONTROLLED-FAILURE.md |

## 5. External product behavior (what the job boards did)

| What | When | Record |
|---|---|---|
| live day 1: OpenAI 883 postings, Verkada 343, Palantir 307; the made-up board answered HTTP 404 as it always does | 2026-12-08, 4:58 PM ET | `runs/2026-12-08T215833.719420Z-W1/`, `runs/2026-12-08T215843.221260Z-W2/` |
| the fresh fetch at use: all 5 proposed postings present and unchanged | 2026-12-08, 5:09 PM ET | `js5/runs/2026-12-08T220935Z-gate-use/` |
| live day 2: OpenAI 881 postings (5 gone, 3 new), the 4 queued postings unchanged, one waiting posting closed | 2026-12-09, 2:12 AM ET | [js5/LIVE-DAY-2.md](../js5/LIVE-DAY-2.md) |

Each saved answer carries its SHA-256 and arrival time. These are what the boards returned on those days; a run on
another day will see other postings.

## The brief's success conditions, and the evidence for each

| [brief.md](brief.md) success condition | Met? | Evidence |
|---|---|---|
| 1. live day 1: a proposal of at most 5, my decision with time measured, the queue holds exactly what I approved, the independent checker passes | yes | LIVE-DAY-1.md; `js5/approvals/p-2026-12-08T215854Z/independent-check.txt` (6 passed, 0 failed) |
| 2. live day 2: the gate checks again and refuses anything changed, gone or expired | partly, then yes for expiry | day 2 ran, and nothing I approved had changed; there was no open yes left to refuse (LIVE-DAY-2.md). Added after the outside review: a live day 3 decision left unused was refused as expired on 2026-12-11, nothing written ([js5/LIVE-DAY-3.md](../js5/LIVE-DAY-3.md)). A change or a gone posting is still shown only by tests (G3 to G5, my own test) |
| 3. the controlled failure, triggered, with what caught it | yes | CONTROLLED-FAILURE.md |
| 4. the evaluation's skip rate with counts, and my tricks | yes | RESULTS.md and AFTER-REVEAL.md |
| unacceptable: a posting in the queue I did not approve, unseen | did not happen | the checker passes on the real queue; the one unapproved posting, planted in a copy, was caught |
| unacceptable: contact with anyone, or a host off the list | did not happen | no send path (section 2); every request in the traces went to the three hosts |
| unacceptable: personal data of others stored, or my private data committed | did not happen | the privacy scan and the private-marker test pass (section 1) |

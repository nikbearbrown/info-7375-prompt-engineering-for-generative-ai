# Evidence: what was run, what was observed, and what kind of evidence each is

Written 2026-12-09, after the supervised run (JS5), from the records; I read and approved it on 2026-12-09 ("Yes, commit"); every number below is
copied from the file it cites. *Updated 2026-12-12:* the rows marked with that date, and the last
section. Chapter 15 asks to keep five kinds of evidence apart, so each section below is one
kind. A claim in the report points at a row here, and a row points at its record.

## 1. Deterministic output on fixtures (the same input gives the same result every time)

| What | Command (from the repo root) | Observed | Record |
|---|---|---|---|
| the whole test suite | `python3 -m unittest discover -s tests -t .` | 782 tests, OK, 1 skipped (the private-folder scan, which runs only where my private folder exists; run there with `JOB_AGENT_PRIVATE_DIR` set, it passes), 2026-12-12. On 2026-12-09: 781, and 770 before APPROVAL.md 1.3's tests were added that morning. Without git history (the course folder or the zip) a second test is skipped, the check of FILTER.md 1.0's text against commit 66e26d9 (updated 2026-12-12) | this command |
| my own gate test, my case and expected results (corrected 2026-12-12: this said it was written before I read the gate's code; I had opened `job_agent/approval.py` before I filled in my part) | `python3 -m unittest tests.test_aravind_gate` | passes: a changed description refuses the use, the queue stays empty, all three postings come back | [tests/test_aravind_gate.py](../tests/test_aravind_gate.py) |
| APPROVAL.md's 24 gate cases and the red-team cases | `python3 -m unittest tests.test_approval tests.test_approval_redteam` | pass | the two test files |
| the gate against the independent checker | `python3 -m unittest tests.test_crosscheck_approval` | pass; on its first run it found one real disagreement (the gate's effects and rollback wording), fixed in 19340f8 | [tests/test_crosscheck_approval.py](../tests/test_crosscheck_approval.py) |
| planted mistakes | `python3 tools/mutants.py` | 179 of 179 caught, 2026-12-08, 1:02 to 3:35 AM ET, on commit 19340f8 | [js5/MUTANTS-2026-12-08.md](../js5/MUTANTS-2026-12-08.md) |
| the 3 planted mistakes added with APPROVAL.md 1.3 | `python3 tools/mutants.py --only="JS5 1.3"` | 3 of 3 caught, 2026-12-12, 1:04 to 1:10 AM ET, on commit 3cda91f; on 2026-12-09 each was tried by hand, one by one, with no saved output | [js5/checks-2026-12-12/](../js5/checks-2026-12-12/README.md) |
| the controlled failure | `python3 tools/controlled_failure.py` | the gate kept counting 4 queued postings while the file held 5; the checker failed the queue check and named the added posting; a later use's queue check would refuse | [js5/CONTROLLED-FAILURE.md](../js5/CONTROLLED-FAILURE.md) |
| the evaluation | `python3 tools/score_eval.py js5/eval/2026-12-07T044944Z` | the agent skipped 12 of 20 cards; 15 of 20 agree with my labels; Trick B fooled it. 13 of the 20 cards were drawn from kinds meant to be skipped, and the 2 dead cards are skips by kind, not by the filter; of the 8 cards the agent kept, I labeled 3 skip | [RESULTS.md](../js5/eval/2026-12-07T044944Z/RESULTS.md) |
| the register's shape | `python3 -I tools/check_register.py` | status review-required: no problem, 8 rows routed to review because they are personal | [REGISTER.md](../REGISTER.md) |
| the packet's ten documents | the course's chapter 15 `validate_packet` on `packet/` | structurally complete, no issues; it adds that evidence, authority and understanding must still be assessed (2026-12-12) | [js5/checks-2026-12-12/validate-packet.txt](../js5/checks-2026-12-12/validate-packet.txt) |
| every Markdown link inside the repo | `python3 tools/check_links.py` | 0 broken; it proves a target exists, not that it says what the link claims (see the last section) | this command |

## 2. Code inspection (read, not run)

- The agent has no code path that sends, emails, messages, applies, logs in or opens a posting link; its only network
  call is the HTTPS GET to three hosts, built from one template per system ([GATE.md](../GATE.md)). The tests enforce
  the hosts and budgets; the absence of a send path is a reading of the code.
- The gate makes no model call, and neither do the watchers (`search`): `CLAUDE_CALLS = 0` in `job_agent/plan.py`.
- The gate reads its own queue files only when a use writes one and when a later use checks them (APPROVAL.md
  Section 4, step 8), confirmed by the controlled failure in section 1.

## 3. Model output (written by a model, kept word for word)

| What | When | Record |
|---|---|---|
| the red-team attack on the gate: a fresh model session that had not seen the gate being built | 2026-12-07, 04:40 to 04:59 UTC | [js5/attack/2026-12-07T044037Z/](../js5/attack/2026-12-07T044037Z/README.md): 11 holes and 4 kinds of crash, all fixed and tested; 3 spec gaps, one fixed and two kept as known gaps by my decision; one more finding (R1), fixed |
| the independent checker's code, written by a separate model session told not to open the gate's code, and its 37 questions about the wording | 2026-12-06 to 2026-12-07 | [tools/check_approval.py](../tools/check_approval.py); its briefs and every file it opened: [js5/checker-helper/](../js5/checker-helper/README.md); the answers are in APPROVAL.md 1.1's changelog |
| the outside review: a fresh model session given the frozen candidate commit | 2026-12-09, 2:58 to about 3:05 AM ET (updated 2026-12-12; this row said "not yet run") | [js5/review/2026-12-09T075807Z/](../js5/review/2026-12-09T075807Z/README.md): 14 findings; my verdicts in [audit-note.md](audit-note.md), section 6 |

The supervised run itself used no model output: no Claude call was made by the agent on any of the three live days (updated 2026-12-12; this said "either live day").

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

## Links opened and read (added 2026-12-12)

Chapter 15 treats a link as a claim, and `tools/check_links.py` proves only that each target exists. So 12 links that carry a claim about evidence were chosen
by hand (not at random) from the README, the packet and REGISTER.md, and each target was read on 2026-12-12. All 12 say what the link claims. The other links were not read this
way.

| Link (from, to) | What the link claims | What the target says |
|---|---|---|
| README, to js5/LIVE-DAY-3.md | a yes left unused, then refused as expired | the use of 2026-12-11 was refused: "the yes has expired (rule 4)", exit 3, nothing written |
| README, to js5/eval/2026-12-07T044944Z/README.md | my labels frozen first | the kit was made before any label; the card kinds stay sealed until the labels are committed |
| audit note, to js5/review/2026-12-09T075807Z/README.md | the review's brief and report, word for word | PROMPT.md is the brief word for word (two local paths masked); FINDINGS.md the report, 14 findings |
| audit note, to pre-mortem.md | it names an unapproved posting in Jane's queue as the failure I would trigger | its section "The failure I will trigger" predicts exactly that |
| this page, to js5/MUTANTS-2026-12-08.md | 179 of 179 caught, 1:02 to 3:35 AM ET, commit 19340f8 | the log starts 1:02 AM at 19340f8 and ends "179 of 179 planted mistakes caught", 3:35 AM |
| this page, to js5/CONTROLLED-FAILURE.md | the gate kept counting 4 while the file held 5; the checker named the added posting | the same, with the checker's output word for word |
| this page, to RESULTS.md | 12 of 20 skipped, 15 of 20 agree | the same counts |
| gates.md, to js5/checker-helper/README.md | the checker's writers opened no file in `job_agent/` | "Neither helper opened any file in `job_agent/` or either gate test file" |
| REGISTER.md, to js5/TERMS-OF-USE-2026-12-09.md | the boards' terms were read by a model | a web-fetch session read each provider's API docs and terms page; condensed |
| this page, to LIVE-DAY-3.md (success condition 2) | a yes left unused was refused as expired, nothing written | the same |
| README, to js4/README.md | JS4's documents and README are in js4/ | JS4's README, moved there on 2026-12-09, text unchanged |
| SOURCES.md, to js5/attack/2026-12-07T044037Z/README.md | the attack's brief and report, word for word | PROMPT.md and REPORT.md, word for word, with times |

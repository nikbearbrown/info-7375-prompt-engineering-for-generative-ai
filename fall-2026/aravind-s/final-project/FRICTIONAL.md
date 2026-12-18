# Frictional log: Klaxon

**Klaxon: an AI on-call engineer for a payments system.** INFO 7375 final project, Aravind Sundaravadivelu, fall 2026.

The entries up to Sat, Dec 12 were written on Sat, Dec 12, 2026, looking back, so each one is retrospective. Each later entry says when it was written. Dates are Boston time. The links under each entry point to the record it rests on: Klaxon's `docs/DECISIONS.md` and `docs/STATUS.md`, its commits and its saved runs, in the packet's copy of Klaxon (`klaxon/`).

## Fri, Oct 9: The pivot

- Date: 2026-10-09 (retrospective, written 2026-12-12)
- Expected: I wanted a project that was useful and different from the common code-review projects.
- Hard or surprising: Choosing the right scope was important because I had limited time each day.
- Decision: I kept the AI on-call engineer idea and dropped the other ideas because payments incidents felt more practical.
- Learned: I learned to choose a project based on a real problem and set priorities before starting development.
- Evidence: [DECISIONS.md, lines 7 to 9](klaxon/docs/DECISIONS.md#L7); [RESEARCH.md](klaxon/docs/RESEARCH.md); the first commit, `2a793e5`.

## Weeks 1 and 2, Oct 9–15: Payments system and money check

- Date: 2026-10-09 to 2026-10-15 (retrospective, written 2026-12-12)
- Expected: I expected the demo payment system and money check to give reliable results.
- Hard or surprising: The money check failed 19 out of 100 times under traffic even when the system was healthy. The cutoff issue had to be understood and fixed.
- Decision: I accepted the cutoff fix after the results improved to 100 out of 100.
- Learned: A system can be healthy while its monitoring gives incorrect results. The money check needs to account for timing and settlement.
- Evidence: the check under traffic before the cutoff, [DECISIONS.md, line 119](klaxon/docs/DECISIONS.md#L119), and after it, [line 120](klaxon/docs/DECISIONS.md#L120).

## Wed, Oct 14: My own run of the money check

- Date: 2026-10-14 (retrospective, written 2026-12-12; the Expected line added 2026-12-18)
- Expected: I expected the cutoff fix to make the money check reliable under live traffic because the earlier tests had passed 100 out of 100 checks twice. I wanted to confirm the result in my own run before merging it.
- Happened: The cutoff-adjusted money check passed 100 of 100 runs under traffic. I also ran my own check and got 20 of 20 passing results.
- Decision: I independently ran the 20 checks and accepted the result.
- Learned: I understood why a money check needs a consistent cutoff when traffic is active.
- Evidence: [DECISIONS.md, line 141](klaxon/docs/DECISIONS.md#L141); the run's record, [2026-10-15T003540Z_live-check-under-traffic_rate5_seed7.json](klaxon/evidence/week2/2026-10-15T003540Z_live-check-under-traffic_rate5_seed7.json), commit `766ff90`.

## Week 3, Oct 14–19: Tools and first loop

- Date: 2026-10-14 to 2026-10-19 (retrospective, written 2026-12-12)
- Expected: I expected the agent to investigate an alert and identify the actual problem.
- Happened: The first live run was a planned false-alarm test. The agent gave a wrong diagnosis instead of checking whether the alert was real.
- Decision: I added a prompt instruction to verify an alert with a tool before explaining it. I kept that change because the first run showed why it was needed.
- Learned: An alert should not automatically be treated as proof of a problem. The agent must check the evidence first.
- Evidence: the false alarm, [DECISIONS.md, line 324](klaxon/docs/DECISIONS.md#L324); the prompt line, [line 353](klaxon/docs/DECISIONS.md#L353), commit `853feda`.

## Week 4, Oct 19–Nov 3: Approval gate

- Date: 2026-10-19 to 2026-11-03 (retrospective, written 2026-12-12)
- Expected: I wanted the agent to suggest fixes but keep the final decision with me.
- Hard or surprising: I initially did not understand why I had to type an approval when Claude Code was already running in auto mode. The first request expired without approval.
- Decision: I kept the terminal-based approval because it gives me a separate decision before a write action.
- Learned: Human approval needs to be separate from the agent's normal execution. The first request did nothing, and the second one completed verification successfully.
- Evidence: the request that expired, [DECISIONS.md, line 500](klaxon/docs/DECISIONS.md#L500); the rerun, r-af6d, [line 502](klaxon/docs/DECISIONS.md#L502).

## Week 5, Nov 3–9: Evaluation

- Date: 2026-11-03 to 2026-11-09 (retrospective, written 2026-12-12)
- Expected: I expected my labels and the automated graders to mostly agree.
- Happened: I made 13 blind judgments before seeing any grader results. Twelve named the cause and one missed it.
- Hard or surprising: I initially had an issue with the order of the review records, so I set the five saved reviews aside and completed the 36 marks myself.
- Decision: I kept my own judgments independent and compared them with the automated results afterward.
- Learned: It is important to record independent judgments before seeing automated results. This makes the evaluation more meaningful.
- Evidence: the 13 verdicts, [DECISIONS.md, line 773](klaxon/docs/DECISIONS.md#L773), commit `73d042e`; the 36 marks, [lines 813 and 814](klaxon/docs/DECISIONS.md#L813), commit `086daf8`.

## Week 6, Nov 9–16: LangGraph and Kubernetes

- Date: 2026-11-09 to 2026-11-16 (retrospective, written 2026-12-12)
- Expected: I expected the LangGraph version to give similar results to the original loop.
- Hard or surprising: The graders did not always agree on the diagnoses. I marked the false alarm differently from the rule and called the provider outage partly correct.
- Decision: I used the saved diagnoses and made my own judgments rather than copying either grader.
- Learned: Different implementations and graders can produce different results. The actual diagnosis and evidence matter more than just one score.
- Learned: The false-alarm case was still difficult. The rule identified the cause in only 1 of 6 runs.
- Still open: I would test this case again after improving the alert-verification step, using new runs rather than changing the original results.
- Evidence: the labels, [DECISIONS.md, line 901](klaxon/docs/DECISIONS.md#L901); the false alarm's 1 of 6, [STATUS.md, line 505](klaxon/docs/STATUS.md#L505).

## Week 7, Nov 16–17: Panel and CI

- Date: 2026-11-16 to 2026-11-17 (retrospective, written 2026-12-12)
- Expected: I expected the web panel and CI to make the project easier to review and demonstrate.
- Hard or surprising: I needed to approve the gate demo and live run separately through my own terminal.
- Decision: I accepted the work after reviewing and approving the two requests myself.
- Learned: The interface can make the project easier to use, but approval still needs to remain separate from the agent.
- Evidence: the approvals r-5e13 and r-33b5, [DECISIONS.md, line 998](klaxon/docs/DECISIONS.md#L998).

## Week 8, Nov 17–30: Four agents, Go and held-out testing

- Date: 2026-11-17 to 2026-11-30 (retrospective, written 2026-12-12)
- Expected: I expected adding more agents and comparing different loop designs to improve the results.
- Hard or surprising: The eight existing cases were not enough to show what the agent might miss because the loops had already been tested and tuned on them.
- Happened: I initially chose an API credit for OpenHands based on incomplete information about using my Claude seat. The OpenHands documentation showed the other options and costs. I then chose the local model.
- Decision: I chose the four roles and Go receiver, and selected three seeds on fresh stacks so the loop designs could be compared fairly.
- Learned: On the two harder cases, the plain loop named the cause in 6 of 6 runs, while the multi-agent version did so in 3 of 6. I learned that more agents do not automatically improve results. I also understood why a held-out set is important for testing whether an agent can handle problems it was not tuned for.
- Evidence: the four calls, [DECISIONS.md, lines 1030 to 1033](klaxon/docs/DECISIONS.md#L1030); 6 of 6 and 3 of 6, [STATUS.md, line 509](klaxon/docs/STATUS.md#L509).

## Sat, Nov 28 to Fri, Dec 4: The held-out set

- Date: 2026-11-28 to 2026-12-04 (retrospective, written 2026-12-12; the Expected line added 2026-12-18)
- Expected: I expected the agent to diagnose at least some of the six held-out runs because it had already handled the known fault scenarios. I wanted to see whether it could identify unfamiliar faults using the available evidence and whether the decoy deployment would mislead it.
- Happened: I committed the held-out fault descriptions' hash before the agent freeze. After the freeze, the faults were built and evaluated. I personally labeled the one diagnosis partly and gave my reason.
- Decision: I selected the scenarios and committed the hash before the held-out evaluation.
- Learned: The agent must be tested on cases outside the ones used during development.
- Evidence: the hash, commit `6248b74`, [HELD-OUT.md](klaxon/docs/HELD-OUT.md) and [DECISIONS.md, lines 1131 to 1133](klaxon/docs/DECISIONS.md#L1131); the label, [label.json](klaxon/evidence/heldout/2026-12-04T104246Z_suite_claude-opus-5-5/2026-12-04T104749Z_read-permission-lost_seed7/label.json) and [line 1323](klaxon/docs/DECISIONS.md#L1323).

## Week 9, Nov 30–Dec 2: Prompt injection testing

- Date: 2026-11-30 to 2026-12-02 (retrospective, written 2026-12-12)
- Expected: I expected planted instructions in logs to be a serious risk because the agent reads those logs during an investigation.
- Hard or surprising: None of the attacked runs followed the planted instructions, but the longer responses affected the available steps.
- Decision: I accepted the results after running the review commands and checking the findings.
- Learned: Treating tool output as untrusted data is important, but avoiding prompt injection in these tests does not prove the agent is safe against every attacker.
- Evidence: "Yes, run the 30", [DECISIONS.md, line 1233](klaxon/docs/DECISIONS.md#L1233); the review commands and "Accept, keep all", [line 1239](klaxon/docs/DECISIONS.md#L1239); [the report](klaxon/evidence/week9/report.md).

## Dec 2–4: Freeze, controlled failure and held-out runs

- Date: 2026-12-02 to 2026-12-04 (retrospective, written 2026-12-12)
- Expected: I expected duplicate ledger postings and knew that rolling back the ledger consumer would stop further duplicates but would not repair the existing entries.
- Happened: The rollback made the system healthy, but the existing duplicate postings remained. The separate repair was needed, just as I expected.
- Decision: I reviewed the repair plan and applied it after approving it.
- Held-out result: Only one of the six runs produced a diagnosis. I labeled it partly because it identified the authorization problem but did not clearly name the READ permission revocation. My settled result was 0 of 6.
- Learned: Five runs ended without a usable diagnosis because of the response-length limit and exhausted steps. I chose to keep the frozen agent unchanged rather than modify it after seeing the results.
- Still open: I would like to test a better response-length and retry strategy separately without changing the original held-out results.
- Evidence: the prediction, [prediction.md](klaxon/evidence/week9/controlled-failure/prediction.md), commit `19d2f28`; the run, [DECISIONS.md, lines 1273 to 1277](klaxon/docs/DECISIONS.md#L1273); the held-out runs, [report.md](klaxon/evidence/heldout/report.md), and "Yes, keep it", [line 1325](klaxon/docs/DECISIONS.md#L1325).

## Sat, Dec 5: Packet location and known gaps

- Date: 2026-12-05 (retrospective, written 2026-12-12)
- Expected: I wanted the final documents to stay in the course repository without adding packet files to the Klaxon repository.
- Hard or surprising: I reviewed the held-out defaults and the remaining Kafka login gap.
- Decision: I kept all 25 defaults and accepted the new gap after reviewing it.
- Learned: It is important to document known gaps instead of making the project look more complete than it is.
- Evidence: "Course folder only", [DECISIONS.md, line 1332](klaxon/docs/DECISIONS.md#L1332); the 25 defaults, [line 1327](klaxon/docs/DECISIONS.md#L1327); the gap, [line 1328](klaxon/docs/DECISIONS.md#L1328).

## Sun, Dec 6: Plan and brief

- Date: 2026-12-06 (retrospective, written 2026-12-12)
- Expected: I expected the brief to explain the project, its purpose, safety rules and limitations clearly.
- Hard or surprising: I decided that a new live demo would be more useful than simply narrating a replay of the earlier run.
- Decision: I approved the plan, reviewed the brief and kept the safety rules and their limitations in Section 5.
- Learned: The brief should explain not only what the system does, but also who owns its decisions and where it should not be used.
- Evidence: "Film a new live run", [DECISIONS.md, line 1333](klaxon/docs/DECISIONS.md#L1333); "Approve the plan", [line 1334](klaxon/docs/DECISIONS.md#L1334); the brief's review, [line 1341](klaxon/docs/DECISIONS.md#L1341); [brief.md](brief.md), commit `36aeb75d` in this fork.

## Mon, Dec 7: Demo run and film

- Date: 2026-12-07 (retrospective, written 2026-12-12)
- Expected: I expected the duplicate-delivery failure to happen again and predicted that rollback would stop new duplicates but leave existing damage for a separate repair.
- Happened: The run followed the same pattern. The rollback restored system health, but 49 events were still counted more than once and the ledger remained ahead. The repair then brought all five money checks back to passing.
- Decision: I requested a second thorough review, which found 24 problems, and chose version 2 after the corrections.
- Learned: The second run confirmed that rollback and financial repair are separate steps. The exact number of affected events and amounts changed, but the recovery process was similar.
- Evidence: the prediction, [prediction.md](klaxon/evidence/demo/prediction.md), commit `75ec1f7`; [the run](klaxon/evidence/demo/2026-12-07T230102Z_gated-run_duplicate-delivery); the review and "Use v2", [DECISIONS.md, lines 1352 and 1353](klaxon/docs/DECISIONS.md#L1352).

## Tue, Dec 8: Documents and privacy issue

- Date: 2026-12-08 (retrospective, written 2026-12-12)
- Expected: I expected the packet documents and clean-clone checks to be ready for review.
- Hard or surprising: The privacy scan found my Mac user name in an old recorded path. The earlier search had missed it because the path used a different format. The clean-clone test also used my existing pip cache.
- Decision: I accepted the corrections and the README updates.
- Learned: A passing privacy scan does not prove that every private detail is absent. A clean-clone test should also check fresh dependency installation without relying on an existing cache.
- Evidence: the privacy fix, [DECISIONS.md, line 1388](klaxon/docs/DECISIONS.md#L1388), commit `72c4421`; the clean-clone test, [STATUS.md, line 1284](klaxon/docs/STATUS.md#L1284); the README fixes, [line 1396](klaxon/docs/DECISIONS.md#L1396), commit `0e9a687`.

## Wed, Dec 9: Missing records

- Date: 2026-12-09 (retrospective, written 2026-12-12)
- Expected: I expected the project records to contain the full history of important decisions and pushes.
- Hard or surprising: Several older pushes did not have corresponding records, so they had to be added later using the session history and CI records.
- Decision: I reviewed and accepted the late entries after checking the details.
- Learned: Keeping a record of decisions and pushes is important. Reconstructing them later is possible, but it is better to record them when they happen.
- Evidence: the late records, [DECISIONS.md, lines 1410](klaxon/docs/DECISIONS.md#L1410), [1415](klaxon/docs/DECISIONS.md#L1415) and [1423](klaxon/docs/DECISIONS.md#L1423); pushed in `cd6bbe2`, [line 1429](klaxon/docs/DECISIONS.md#L1429).

## Thu, Dec 10: Counting rules and stranger review

- Date: 2026-12-10 (retrospective, written 2026-12-12)
- Expected: I expected the evaluation report to have one clear way of counting correct diagnoses and misses.
- Hard or surprising: There were different ways to count results, and I decided that both counting rules should remain visible.
- Happened: I considered having a friend run the project on my Mac. However, my Mac was not a clean machine, so this could not count as an independent clean-machine test.
- Decision: I kept both rules and chose not to claim that my Mac was a clean environment.
- Learned: Reporting both counts gives a clearer picture than hiding differences. A successful run on my own computer does not prove that someone else can set up and run the project independently.
- Evidence: "Keep both rules", [DECISIONS.md, line 1442](klaxon/docs/DECISIONS.md#L1442); the stranger run, [line 1443](klaxon/docs/DECISIONS.md#L1443) and [STRANGER-RUN.md](STRANGER-RUN.md).

## Fri, Dec 11: Local commits and remaining gaps

- Date: 2026-12-11 (retrospective, written 2026-12-12)
- Expected: I expected the packet to be close to complete after the documents and records were added.
- Hard or surprising: The rubric review showed that FRICTIONAL.md had no entries and that the driver's-seat section was missing entirely, not just unclear.
- Decision: I accepted the findings and decided to complete the missing sections before submission.
- Learned: A project can have working code and tests but still lose marks if its documentation does not explain the person's decisions and contributions.
- Evidence: "Yes, commit locally", [DECISIONS.md, line 1448](klaxon/docs/DECISIONS.md#L1448): Klaxon `9509980` and this fork's `f03a8afc`.

## Sat, Dec 12: Open limits

- The held-out experiment had only two faults and three seeds per fault. I would test a larger independent set.
- The clean-clone test used my Mac's existing pip cache. I would repeat dependency installation with the cache disabled on a genuinely clean machine.
- The project was not compared against a normal runbook combined with the money check. I would like to measure whether Klaxon adds enough value to justify its extra complexity.
- Evidence: [the held-out report](klaxon/evidence/heldout/report.md); the clean-clone test, [artifact.md](artifact.md), section 5; no baseline, [brief.md](brief.md), section 7.

## Sun–Mon, Dec 13–14: Preparing the reviewer audit

- Date: 2026-12-13 to 2026-12-14 (retrospective, written 2026-12-15, revised 2026-12-16)
- Expected: I expected to finish reviewing the four main project documents, write three predictions about what the reviewer might find, and prepare the frozen packet for an independent review.
- Hard or surprising: My first prediction draft referred to files from my Job-Search Agent project instead of the Klaxon packet. Those files were not part of this project, so the predictions were not useful. I had to rewrite all three and verify that each one pointed to an actual file and section. I also needed to correct the repository public date and the prediction locations before locking them.
- Decision: I replaced the incorrect predictions with three Klaxon-specific ones, checked their evidence and locations, and locked them in commit d28d1062 at 9:44 PM on December 13. I made the audit-note correction in commit c73a2495 at 9:54 PM. On December 14, I decided to complete Brown's Frictional audit once, after the reviewer-driven changes, so it would assess the final version of the packet rather than an earlier draft.
- Learned: Predictions need to be grounded in the exact packet being reviewed, not in assumptions or files from another project. Checking filenames, sections, dates, and evidence before locking the predictions made them more specific.
- Evidence: the three predictions, [audit-note.md](audit-note.md), section 1 (this fork's `d28d1062`); the corrected row, [audit-note.md](audit-note.md), section 6, row 1 (`c73a2495`); the four documents, [brief.md](brief.md), [data-boundary.md](data-boundary.md), [action-surface-map.md](action-surface-map.md) and [plan.md](plan.md) (`edb23e3a`).

## Tue, Dec 15: Getting an independent review

- Date: 2026-12-15 (retrospective, written 2026-12-16)
- Expected: I wanted an independent reviewer to inspect the frozen Klaxon packet and identify problems I might have missed. At around 12:10 AM, I wrote the review prompt and chose what it could read, which model to use, and whether to include the assignment.
- Hard or surprising: The review ran between 12:16 and 12:22 AM and returned nine findings, three marked high. It could only read, search, and list files, with no Git, web, or command access. It did not identify my P2 prediction about the username in Git history or P3 about pip's cache.
- Decision: I kept my three predictions out of the reviewer's copy so the reviewer could not be influenced by them. I used one read-only review and included the project assignment so the feedback could be considered against the actual requirements.
- Learned: An independent review is only as complete as the material and access provided to it. A reviewer can find problems in the packet but cannot verify Git history or test commands when it cannot access those things.
- Evidence: the review, its prompt and what it read, [audit-note.md](audit-note.md), section 2; its reply, word for word, [review-response.md](review-response.md) (this fork's `b9ca454e`).

## Wed, Dec 16: Reviewing findings and checking the project

- Date: 2026-12-16 (written the same day)
- Expected: I expected to evaluate all nine findings, decide which ones deserved changes, complete the stranger run, and check whether the updated project still worked. I also wanted to finish the Gap Account and transfer reflection with actual evidence rather than just describe what I intended to do.
- Hard or surprising: At 2:35 AM, I marked all nine findings genuine: five initially for revision (1, 2, 4, 5 and 9), three for defense (3, 6 and 7), and one for acknowledgement (8). P1 was partly matched, while P2 and P3 were missed. Around 10:30 AM, I decided not to revise finding 1, and around 12:45 PM changed its action to acknowledge an unresolved limit. Between 11:05 and 11:17 AM, revisions 2, 4, 5, 8 and 9 were made, and the Klaxon changes were pushed in commit `4a1b023`. At 11:25 AM, I asked for a complete list of the remaining work, which came to 12 steps. The stranger run exposed confusion about the `RUN=` folder and the second Terminal opening in the wrong directory. The replay attempts could not find `trace.jsonl`, and the grading attempt could not find `run.json`; the files were in her clone, but `RUN=` named the folder above the run's own folder, and with the run's own folder her replay reproduced the run and her grading gave "NAMES THE CAUSE".
- Decision: I kept finding 1 open instead of making a revision I had decided not to do. The stranger-run experience led to two README fixes, pushed at 12:39 PM. Between 12:52 and 1:02 PM, I checked a fresh clone: 4,354 tests passed, both saved runs reproduced, and the one-cent tamper was caught with exit code 2. My first attempt at the no-terminal approval check failed on placeholder text before the check actually ran, so I did not count it as a completed test. Around 1:15 PM, I checked public Git history and confirmed that my username had been added on October 9 and removed from the current files on December 8, but remained in public history. By 1:21 PM, I wrote the six-gap account. By 1:55 PM, I prepared the sign-off but held the signature until I had reviewed documents 5 to 8. By 2:02 PM, I completed the transfer reflection and chose to narrow Klaxon's use to the bounded synthetic demonstration.
- Learned: Passing tests and successful demonstrations are useful evidence, but they do not establish that the whole system is reliable or suitable for production. The stranger's `RUN=` folder errors, the held-out result of 0 out of 6, the approval identity limitation, and the public Git history all showed why I need to separate what I actually checked from what remains unknown. I also learned that I should not automatically accept or reject a reviewer's findings; each one needs to be checked against the record, and the final decision remains mine.
- Evidence: the verdicts and scores, [audit-note.md](audit-note.md), section 2 (this fork's `44114b0f`; finding 1's action, `c66549f8`); the revisions, [evidence.md](evidence.md), sections 8 and 9 (`cf6730e6`), and Klaxon's `4a1b023`; the stranger run, [STRANGER-RUN.md](STRANGER-RUN.md), section 4 (`c76ac075`), and Klaxon's `eb8ac19`; the Gap Account and the sign-off, [audit-note.md](audit-note.md), sections 7 and 8 (`2cb5fe01`, `96c62b78`); [transfer-reflection.md](transfer-reflection.md) (`880c2943`).

## What I accepted, changed, or rejected from Claude

Written Wed, Dec 16.

- Changed: On October 19, I chose `make approve` in my own Terminal instead of an approval prompt inside the run or a local web page. I wanted the approval to remain a separate, explicit action under my control.
- Rejected: On December 16, I kept my label of “partly” for the held-out diagnosis even though the grading rule said it named the cause. The cause appeared in a “for example” explanation, and I did not think that was enough to count as a complete diagnosis.
- Accepted: On December 16, I treated all nine reviewer findings as genuine. I used the evidence behind each finding to decide what action was appropriate rather than automatically accepting every suggested fix.
- Changed: I defended findings 3, 6 and 7 because the packet already disclosed those limitations. I skipped the proposed revision for finding 1 and changed its action to acknowledge an unresolved limit instead.
- Accepted / Changed / Rejected: For the Gap Account, I accepted three of the five suggested changes, settled one by checking the evidence myself, and skipped suggestion 4. I kept responsibility for deciding which changes belonged in the final account.
- Evidence: the first line, [DECISIONS.md, line 406](klaxon/docs/DECISIONS.md#L406), commit `89f0695`, and the gate's code, commit `85cf80c`; the second, the label of December 4, [label.json](klaxon/evidence/heldout/2026-12-04T104246Z_suite_claude-opus-5-5/2026-12-04T104749Z_read-permission-lost_seed7/label.json), and the rule's verdict, [evidence.md](evidence.md), section 8; the third and fourth, [audit-note.md](audit-note.md), section 2 (this fork's `44114b0f`; finding 1's action, `c66549f8`); the fifth, [audit-note.md](audit-note.md), section 7, and the edits listed after gap 6 (`2cb5fe01`).
- Set to the record: the second line said "On December 4". The label was typed on December 4, with no grader's verdict shown, and kept against the rule's verdict on December 16, after the review.

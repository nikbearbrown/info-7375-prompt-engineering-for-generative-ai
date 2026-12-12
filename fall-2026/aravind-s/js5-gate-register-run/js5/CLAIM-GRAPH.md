# The claim-to-evidence graph of js5/REPORT.md

Written by `python3 tools/claim_graph.py` from [REPORT.md](REPORT.md) and the hand-written edges in [CLAIM-GRAPH.json](CLAIM-GRAPH.json). Each row is one claim and the records it was checked against on this run. A claim with no record would be marked unsupported; a record that does not hold, broken.

| Claim | Text | Status | Records checked |
|---|---|---|---|
| C1 | My approval was bound to fingerprint 769922e0 of the exact proposal, and the decision was set to expire 24 hours after it was made. | **supported** | js5/approvals/p-2026-12-08T215854Z/decision.json holds the quote<br>js5/approvals/p-2026-12-08T215854Z/independent-check.txt holds the quote |
| C2 | When one approved posting's description changed before use, the gate refused the use and returned all three postings to me (my own test). | **supported** | tests/test_aravind_gate.py holds the quote<br>tests/test_aravind_gate.py holds the quote<br>`python3 -m unittest tests.test_aravind_gate` exited 0 and printed 'OK' |
| C3 | On live day 1 I approved 4 postings and deferred 1, in a measured review time of 3 min 58 s. | **supported** | js5/LIVE-DAY-1.md holds the quote<br>js5/approvals/p-2026-12-08T215854Z/decision.json holds the quote<br>js5/approvals/p-2026-12-08T215854Z/decision.json holds the quote |
| C4 | At use, a fresh fetch found all 5 postings present and unchanged, and exactly the 4 approved ones were written to Jane's queue. | **supported** | js5/approvals/p-2026-12-08T215854Z/independent-check.txt holds the quote<br>js5/approvals/p-2026-12-08T215854Z/independent-check.txt holds the quote |
| C5 | The independent checker, which imports nothing from the agent, passed 6 checks and failed none on that decision. | **supported** | js5/approvals/p-2026-12-08T215854Z/independent-check.txt holds the quote<br>`python3 -I tools/check_approval.py --all` exited 0 and printed '0 failed' |
| C6 | After my measured review time, rule 5 was revised from 5 to 3 postings a proposal, and intake still pauses when more than 15 are waiting. | **supported** | APPROVAL.md holds the quote<br>APPROVAL.md holds the quote<br>job_agent/approval.py holds the quote<br>`python3 -m unittest tests.test_approval.GateCases.test_g14_from_version_1_3_four_postings_are_refused_and_three_allowed` exited 0 and printed 'OK' |
| C7 | On the 20 blind cards, the agent skipped 12 of 20 (60%); my labels skip 13 of 20. | **supported** | js5/eval/2026-12-07T044944Z/RESULTS.md holds the quote<br>js5/eval/2026-12-07T044944Z/RESULTS.md holds the quote |
| C8 | The agent agreed with my labels on 15 of 20 cards. | **supported** | js5/eval/2026-12-07T044944Z/RESULTS.md holds the quote |
| C9 | My Trick B fooled the agent; Trick A did not, but only because the kit's copy of it had no address. | **supported** | js5/eval/2026-12-07T044944Z/RESULTS.md holds the quote<br>js5/eval/2026-12-07T044944Z/RESULTS.md holds the quote<br>js5/eval/2026-12-07T044944Z/AFTER-REVEAL.md holds the quote<br>js5/eval/2026-12-07T044944Z/TRICK-A-RERUN.txt holds the quote |
| C10 | Over live day 1's saved answers, the run skipped 1439 of 1533 postings (94%). | **supported** | js5/eval/2026-12-07T044944Z/RESULTS.md holds the quote |
| C16 | The 60% follows partly from how the set was drawn: 13 of the 20 cards came from kinds meant to be skipped, and the 2 dead cards count as skips by their kind, not by the filter. Of the 8 cards the agent kept, I labeled 3 skip. | **supported** | js5/eval/2026-12-07T044944Z/RESULTS.md holds the quote<br>js5/eval/2026-12-07T044944Z/RESULTS.md holds the quote<br>js5/eval/2026-12-07T044944Z/RESULTS.md holds the quote<br>js5/eval/2026-12-07T044944Z/RESULTS.md holds the quote<br>js5/eval/2026-12-07T044944Z/RESULTS.md holds the quote<br>tools/score_eval.py holds the quote<br>js5/eval/2026-12-07T044944Z/RESULTS.md holds the quote<br>js5/eval/2026-12-07T044944Z/RESULTS.md holds the quote |
| C11 | My prediction, locked before the run, held: the gate still reported the decision used while the independent checker failed the queue check and named the posting I had deferred. | **supported** | js5/CONTROLLED-FAILURE.md holds the quote<br>js5/CONTROLLED-FAILURE.md holds the quote<br>js5/CONTROLLED-FAILURE.md holds the quote<br>`python3 -I tools/controlled_failure.py` exited 0 and printed "lever:palantir:cd2423c6-da68-430c-8be5-0ae7eea36497 is in queue.v1.json's added list but was not approved in this decision"<br>`python3 -I tools/controlled_failure.py` exited 0 and printed 'Its status report counts 4 postings in the queue, from its own decision records' |
| C12 | After the queue file was restored, the checker passed again, and my reviewed recovery became APPROVAL.md 1.2. | **supported** | js5/CONTROLLED-FAILURE.md holds the quote<br>APPROVAL.md holds the quote |
| C17 | A real yes left unused (live day 3, 2026-12-09) was refused as expired when used on 2026-12-11, and nothing was written to Jane's queue. | **supported** | js5/day3/use-after-expiry.txt holds the quote<br>js5/approvals/p-2026-12-10T043259Z/attempts/2026-12-12T022355Z-1-refused.json holds the quote<br>js5/day3/independent-check-after-expiry.txt holds the quote<br>js5/approvals/p-2026-12-10T043259Z/decision.json holds the quote |
| C13 | On 2026-12-09 at 2:12 AM ET, all 4 queued postings were still listed on OpenAI's board, every bound field unchanged. | **supported** | recomputed: all 4 postings in js5/queue/queue.v1.json are in runs/2026-12-09T071253.367729Z-W1's saved answer, every bound field unchanged |
| C14 | The planted-mistake run caught 179 of 179 mistakes put into a copy of the repo: each one made at least one test fail. | **supported** | js5/MUTANTS-2026-12-08.md holds the quote |
| C15 | REGISTER.md names one case where the right output is to stop and ask a person: a posting with export-control restrictions, escalated to the employer's recruiting team, never approved by me alone. | **supported** | REGISTER.md holds the quote<br>REGISTER.md holds the quote<br>APPROVAL.md holds the quote |

**17 of 17 claims supported; 0 unsupported; 0 broken.**

## The claim removed

| Was | Text | Why it was removed |
|---|---|---|
| C13 (first draft) | Every posting in Jane's queue is still open. | Present tense with no record behind it: the gate never re-checks a queued posting (APPROVAL.md Section 9, known gap 1), and no saved answer is newer than the day-2 run. Replaced by the dated claim C13, recomputed from that run's saved answer. |

Its text is checked to be absent from the report on every run.

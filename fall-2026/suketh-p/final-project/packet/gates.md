# Gates

Drafted by Claude Code on 2026-12-17 from the record, after the build. After the read-only review, the student sent corrections on 2026-12-17, and Claude Code made them that day; each is listed in the audit note, under "Corrections". **The student confirmed the corrected page on 2026-12-18.**

Every approval here is quoted from [approvals/APPROVALS.md](../approvals/APPROVALS.md), which keeps each request and each reply word for word. The steps each approval opened are in [plan.md](plan.md). What each action can reach is in [action-surface-map.md](action-surface-map.md). The commands and their results are in [evidence.md](evidence.md). All times are EST.

## When this was written

Chapter 15 says the six pre-build files, this one among them, are written "before Claude executes anything". This page was written after the build, on 2026-12-17. These parts of the gate existed before the code that enforces them:
- the student's rule 11 (approval) and rule 12 (what Fine Print must never do), in [CONTRACT.md](../CONTRACT.md), received at 13:21:43 on 2026-12-13 and committed as `bdaab510` at 14:04;
- the student's fifth contract test case, in the same file: "A reviewed posting changes its location from Boston to London after the review page is generated", expected result "The old fingerprint fails and the gate publishes nothing.";
- the student's test for that case, `test_location_change_invalidates_approval` in [tests/test_contract_student.py](../tests/test_contract_student.py), received by 14:16 and committed in `80dfb316` at 14:17. It could not yet import the gate, so it ended in an error ([log](../evidence/test-runs/2026-12-13-contract-student-RED.txt));
- Claude Code's design of the gate, section 5.6 of [design/DESIGN.md](../design/DESIGN.md);
- each live step's request, committed before the student approved it.

The gate's own tests came at 21:07 (`c218315a`) and its code at 21:09 (`6939cc01`) on 2026-12-13.

## Who decides

The student's rule 11, word for word ([CONTRACT.md](../CONTRACT.md)):

> 11. Approval. Keep all five JS5 rules. I’m the sole approver. Each review covers at most eight postings and expires 24 hours after issue. The open-status check must be at most six hours old at publication. I must acknowledge every sponsorship unknown item. My decision applies to the SHA-256 of the exact review page I saw.

- **The student is the sole approver.** `gate-decide` accepts a decision only when `--approver` is the name in `gate.SOLE_APPROVER` ([fineprint/gate.py](../fineprint/gate.py)). The check compares a typed name. It cannot tell who typed it, as the 15 December batch shows ([eval/LIMITS.md](../eval/LIMITS.md), point 11).
- **Every live step and every gate decision needs the student's approval, given in the chat before the step runs.** An approval covers what it names and nothing more (APPROVALS.md, opening paragraph).
- **Claude Code** wrote each request, keeps this record, and filled the student's verdicts into the gate commands. For L2's pages, the student ran `review` and `gate-decide`, and Claude Code ran neither in this project (APPROVALS.md, L2).
- **Who ran the live steps.** Claude Code ran each approved live command (C1, the four development runs, H1, L1 and L2) on the student's machine, and `propose` after each open-status check. Each live command began after the student's approval had been committed word for word. The student ran `review` and `gate-decide` for L2's pages.
- **What the record can show.** It shows what was put in front of the student and what they replied. It cannot show what they read.

## The approvals, in order

### G1 · C1: one download of nine public job boards, 2026-12-13

- **Asked:** section 2 of the student's Sunday task list, which Claude Code wrote at 12:43. That list stays on the student's machine. After Claude Code's 12:46 check of the list, the question box read: "Approve the nine job sites, and the fallback rule, as written?" [REQUEST-C1.md](../approvals/REQUEST-C1.md) was committed at 13:20 (`9687b998`).
- **The student's words**, received at 13:21:43 as section 2 of a message answering the whole task list:

  > Suggested approval wording
  > Approved as written. Use one public listing request each for Anthropic, Databricks, Linear, Stripe, Figma, HubSpot, Miro, OpenAI and Notion. If fewer than 30 unseen postings pass the full filter, fill the gap with unseen postings that pass the engineering title and level rules. Report how many passed the full filter and how many came through the fallback.

- **Put in front of the student:** the task list's section 2. The reply came about a minute after C1 was committed, so APPROVALS.md reads it as an answer to the task list, not to C1's full text.
- **It allowed:** one public listing request to each of the nine boards, and the fallback. It added a requirement: report the two counts.
- **It did not allow:** any other request, any posting's own page, or any call to Claude.
- **Effect:** the capture ran from 13:37:45 to 13:37:57: 9 of 9 requests and 3,566 postings. The sample reports 8 postings that passed the full filter and 22 that came through the fallback.

### G2 · The controlled failure's recovery, 2026-12-14

- **Asked:** the premortem's point 4 ends "I’ll review the trace for both results" ([pre-mortem.md](pre-mortem.md)). After the recovery (`7ed4cfa5`) and its two runs, Claude Code pointed to both runs' summaries and traces and asked for the student's review.
- **The student's words**, received by 10:48, point 1 of their message:

  > I accept the Rule 3 fix. The replay flagged the five-year line under “Nice to have” when it was marked as required and returned worth a look, which matches the CF1 label. The same line under “Minimum qualifications” still ruled Alex out.

- **Put in front of the student:** the summaries of [cf-2](../runs/2026-12-14-cf-2/SUMMARY.md) and [cf-control](../runs/2026-12-14-cf-control/SUMMARY.md), and their traces. Both runs used PLANTED replies on a SYNTHETIC posting.
- **Effect:** the change to rule 3 stands. The whole case is in [the casebook](../eval/controlled-failure/README.md), as the premortem predicted it.

### G3 · D1: development run `2026-12-14-dev-1`

- **Asked:** [REQUEST-D1.md](../approvals/REQUEST-D1.md) (`f7ce7a17`, 09:59 on 2026-12-14), and a question naming Claude Opus 5.5, the 30 development postings, at most 120 calls and no lookups.
- **The student's words**, received by 10:48, point 2 of the same message:

  > I approve D1 (`2026-12-14-dev-1`). Run Claude Opus 5.5 on the 30 development postings, with a maximum of 120 calls in total and zero lookups. Use the committed labels to score the results.

- **It allowed:** that one run, scored against the labels committed in `8d8d0366`.
- **It did not allow:** a resume under another run ID, a rerun after a prompt change, the held-out postings, or any lookup.
- **While it waited:** the labels (10:07) and the controlled failure, its recovery and its control (10:09 to 10:16) were committed. Nothing live ran: those three runs used PLANTED replies, with no call to Claude and no network request ([the casebook](../eval/controlled-failure/README.md)).
- **Effect:** the run started at 10:49:07 and stopped at its first call. The `claude` command's sign-in had expired: 1 of 120 calls counted, and no decision. A resume needed a new run ID and a new approval.

### G4 · D1's rerun, `2026-12-14-dev-2`

- **Asked:** after the student signed in again, by 11:41, a question naming the run ID, the 30 development postings, Claude Opus 5.5, at most 119 calls (120 with D1's failed call), no lookups and scoring. Claude Code asked a second time, listing the points the answer should cover.
- **The student's words**, received by 14:20:

  > I approve rerun 2026-12-14-dev-2. Use Claude Opus 5.5 for the 30 development postings, with zero lookups and a cap of 119 calls. Including D1’s failed call, the combined cap is 120. Score the rerun against the committed labels.

- **It allowed:** D1's run as REQUEST-D1 describes it, with the run ID and the call cap changed.
- **Effect:** 14:21:29 to 14:24:43, 30 calls. Score: FAIL, 13 of 18 agree, with 17 needed ([DEV-1.md](../eval/DEV-1.md)).

### G5 · D2: `2026-12-14-dev-3`

- **Asked:** [REQUEST-D2.md](../approvals/REQUEST-D2.md) (`695616b9`, 14:41), after the student chose "Yes, make both". Claude Code's message reported both fixes, an offline recheck of dev-2 and its own reading of one case. It ended with a question naming run ID `2026-12-14-dev-3`, prompt fp-2, at most 119 calls, no lookups and "before 7 pm ET today".
- **The student's words**, received by 15:59:

  > yes proceed with the run

- **It allowed:** the one run that question names, as APPROVALS.md reads a yes to it.
- **It did not rule on** Claude Code's reading in the same message. The student accepted that reading on 2026-12-17 ([CONTRACT.md](../CONTRACT.md), "The student's rulings on Claude Code's two readings").
- **Effect:** 16:00:46 to 16:03:50, 30 calls. Score: FAIL, 16 of 18 ([DEV-2.md](../eval/DEV-2.md)).

### G6 · D3: `2026-12-14-dev-4`

- **Asked:** [REQUEST-D3.md](../approvals/REQUEST-D3.md) (`7d8eb818`, 17:23), after the student chose "Try another fix" and then "Build it". The message reported the change, a reading the proposal had not mentioned ("deep" before "learning", "neural" or "reinforcement" names a technique), the offline recheck and the expected effect. It ended with a question naming run ID `2026-12-14-dev-4`, prompt fp-3, at most 89 calls, no lookups and "before 7 pm ET today".
- **The student's words**, received at 17:34:20:

  > Yes I approve

- **It allowed:** the one run that question names.
- **It did not rule on** the "deep learning" reading. The student accepted that reading on 2026-12-17 ([CONTRACT.md](../CONTRACT.md), "The student's rulings on Claude Code's two readings").
- **Effect:** 17:35:09 to 17:38:19, 30 calls. Score: 17 of 18, the 17 needed ([DEV-3.md](../eval/DEV-3.md)). The report reads "not passed" only because the deliberate cases were not yet checked.

### G7 · H1: the held-out run, `2026-12-14-heldout-1`

- **Asked:** after D3's score, Claude Code recommended freezing fp-3, and the student answered "Freeze fp-3" (received by 17:47:49). After the freeze (`7dcebdf4`), [REQUEST-H1.md](../approvals/REQUEST-H1.md) was committed (`82d5a9e4`, 17:52). Claude Code's message reported the freeze, a correction to the prompt log, and the request.
- **The student's words**, received by 18:04:29:

  > I approve H1 under run ID 2026-12-14-heldout-1. Use Claude Opus 5.5 with the frozen fp-3 prompt to read the 30 held-out postings once, with a maximum of 120 calls and zero lookups. Start after 7 p.m. ET on 14 December and finish before 1 p.m. ET on 15 December. Score the run against the committed labels and include the six deliberate case results in eval/REPORT.md.

- **It allowed:** one reading of the 30 held-out postings with the frozen prompt, at most 120 calls, zero lookups, inside the window it names, then the score with the six deliberate cases.
- **It did not allow:** a resume or a rerun, any lookup, or any change to the prompt, the code or the labels.
- **While it waited:** Claude Code's six deliberate picks were committed (`dbeb2826`, 18:12) and run with no model call.
- **Effect:** 09:43:55 to 09:47:21 on 2026-12-15, inside the window, 30 calls. Score: FAIL, 17 of 19 agree, with 18 needed ([REPORT.md](../eval/REPORT.md)). The result stands.

### G8 · L1: the open-status check `2026-12-15-open-1`

- **Asked:** [REQUEST-L1.md](../approvals/REQUEST-L1.md) (`406f9062`, 11:25 on 2026-12-15, on GitHub at 12:32), and a question naming the run ID, at most 5 read-only requests, a time of the student's choosing, and verdicts within six hours of the check.
- **The student's words**, received by 12:36:09:

  > I approve open-status check 2026-12-15-open-1 for 2 p.m. ET on 15 December. Make at most five read-only requests in total to the public Greenhouse and Ashby job-board addresses. I’ll give my gate verdicts within six hours of the check.

- **Then the time moved**, received by 13:04:15:

  > Lets do it in the night after 8 as I have other works to do now

- **It allowed:** at most five read-only GET requests to the addresses in REQUEST-L1's table. The pages, the review and the decisions send no request, so they are not part of it.
- **While it waited:** Claude Code stopped its waiting job at about 13:04, before anything was sent, so the 2 pm run never happened. It took the student's "Lets continue where we left off", received by 20:02:28, as their word that they were ready.
- **Effect:** 20:02:57 to 20:03:04, 5 of 5 requests, all 14 postings open. Verdicts were due before 02:02:58 on 2026-12-16. The four pages, issued at 20:03:43, expired at 20:03:43 on 2026-12-16 with no decision in this project.

### G9 · L2: the open-status check `2026-12-17-open-2`

- **Asked:** [REQUEST-L2.md](../approvals/REQUEST-L2.md) (`9ae8d183`, 20:18 on 2026-12-16; its run ID changed in `36bd98c2` at 12:03 on 2026-12-17, before any approval). The student sent their verdicts first, received by 12:01:50. Claude Code's next message said the approval was still missing, quoted the student's L1 approval as an example, and listed what the new one must include.
- **The student's words**, received by 12:08:48:

  > I approve 2026-12-17-open-2 to run now with at most five read-only requests in total to the public Greenhouse and Ashby job-board addresses, and I’ll submit my gate verdicts within six hours of the check.

- **It allowed:** the same five read-only requests as L1, run now. The student runs `review` and `gate-decide`; Claude Code fills in the commands and runs neither.
- **Effect:** 12:09:31 to 12:09:38, 5 of 5 requests, all 14 postings open. Approvals were due before 18:09:32.

### G10 · The gate decisions on L2's four pages

See "The gate session" below.

## Decisions on the rules and the prompt

These are not runs, but each changed what Fine Print decides. Where the record says the answer was a button in the app's reply box, the table says so.

| When | The student's answer, as recorded | How | What changed | Record |
|---|---|---|---|---|
| 2026-12-13, by 14:06 | "Yes, change them" | not recorded | rule 2 and test case 1: six months became twelve; the premortem's point 4: 30 months became 24 | [CONTRACT.md](../CONTRACT.md), [pre-mortem.md](pre-mortem.md) |
| 2026-12-13, by 15:23 | "Yes. Change the heading to “Nice to have” and keep the five-year line as it is." | not recorded | the premortem's point 2: "Under Preferred qualifications" became "Under Nice to have" | [pre-mortem.md](pre-mortem.md) |
| 2026-12-13, asked at 15:32 | "Only ML and data" | a button | the scope of answer 2a (`f1fbda05`) | CONTRACT.md, last section |
| 2026-12-14, by 10:11 | "Yes, cover them" | a button | rule 3's spellings of "nice to have" (`7ed4cfa5`) | CONTRACT.md, "Rule 3's words" |
| 2026-12-14, by 14:32 | "Yes, make both" | a button | prompt fp-2 and a code check (`428c76e9`) | CONTRACT.md, "Rule 3's other direction" |
| 2026-12-14, 16:28:57 | "Try another fix" | not recorded | a new fix was proposed | APPROVALS.md, D3 |
| 2026-12-14, 17:14:09 | "Build it" | a button | prompt fp-3 (`948c7d9b`) | CONTRACT.md, "Experience without a number" |
| 2026-12-14, by 17:47:49 | "Freeze fp-3" | not recorded | the prompt was frozen (`7dcebdf4`) | APPROVALS.md, H1 |

Two of Claude Code's readings had no ruling from the student when those runs were approved (APPROVALS.md, D2 and D3): when Alex meets a line marked preferred without rule 3's words, the posting is not sent to a person for that line (G5); and "deep" before "learning", "neural" or "reinforcement" names a technique (G6). The student accepted both on 2026-12-17, by 18:35:36 EST ([CONTRACT.md](../CONTRACT.md), "The student's rulings on Claude Code's two readings").

## The gate in code

**The commands** ([fineprint/__main__.py](../fineprint/__main__.py)):
1. `liveness` checks the open status of every held-out result that is not ruled out, inside an approval (G8, G9).
2. `propose` makes pages of at most 8 postings. They are issued at the computer's time unless `--issued-at` names another, and expire 24 hours after issue. Both open-status checks' `propose` commands used the computer's time ([L1's console](../evidence/live/2026-12-15-open-1-propose-console.txt), [L2's console](../evidence/live/2026-12-17-open-2-propose-console.txt)).
3. `review` prints a page and its SHA-256, and writes nothing.
4. `gate-decide` takes the page, the SHA-256, a verdict per posting, any acknowledgements and the approver's name. Its decision time is the computer's clock. There is no option to set it.

**What a page shows**, per posting: the title, the verdict key, the location field, the address, the capture time, the text's SHA-256, the open status with its evidence file, how the reading ended, Fine Print's decision, code's reasons with their quotes, every flag and every "I cannot tell", and what the reader recorded. It does not show the posting's full text. The page also shows the SHA-256 of the whole proposal, so any change to the proposal changes the page and its fingerprint.

**The rules and the tests that pin them.** Claude Code's two gate test files use SIMULATED postings ([tests/test_fp_gate.py](../tests/test_fp_gate.py), [tests/test_fp_gate_cli.py](../tests/test_fp_gate_cli.py)). The student's [tests/test_contract_student.py](../tests/test_contract_student.py) makes up its own posting, unlabelled, under the board name `greenhouse/anthropic`.

| Rule 11, as code enforces it | Test |
|---|---|
| The decision names the SHA-256 of the page as it is now; any change refuses it | `test_location_change_invalidates_approval` (the student's), `test_fingerprint_differs`, `test_any_change_to_the_proposal_changes_the_fingerprint`, `test_page_is_deterministic_and_hash_is_of_its_bytes` |
| The sole approver | `test_wrong_approver_not_accepted` |
| At most 8 postings a page | `test_more_than_eight_refused`, `test_propose_makes_batches_of_eight` |
| A page expires 24 hours after issue; exactly 24 hours is not expired | `test_exactly_24_hours_is_not_expired` |
| Open status at most 6 hours old when deciding; exactly 6 hours is fresh | `test_open_status_exactly_6_hours_is_fresh` |
| Open status missing or unverified defers; gone refuses | `test_open_status_missing_unverified_or_gone` |
| Every sponsorship unknown must be acknowledged | `test_unacknowledged_sponsorship_unknown_is_deferred` |
| One accepted decision per page | `test_a_decided_proposal_cannot_be_decided_again` |
| Verdicts are approve, refuse or defer, on postings the page holds | `test_unknown_verdict_or_key_is_not_accepted` |
| Refusal comes before deferral | `test_refusal_wins_over_deferral` |
| No verdict defers; a ruled-out posting needs none | `test_missing_verdict_is_deferred`, `test_a_ruled_out_posting_needs_no_verdict` |
| Approving a ruled-out posting refuses it | `test_approving_a_ruled_out_posting_is_refused` |
| Only an accepted decision writes the shortlist | `test_only_an_accepted_decision_writes_the_shortlist` |
| Every decision is logged, never rewritten | `test_every_decision_is_logged_never_rewritten` |
| The page shows what the decision rests on | `test_page_shows_what_the_decision_rests_on` |
| The decision time is the computer's clock | `test_gate_decide_uses_the_wall_clock_and_prints_the_outcome` |
| A decision time that cannot be read is not accepted | `test_unreadable_decision_time_is_not_accepted`, added on 2026-12-17 after the code; it passed on its first run ([log](../evidence/test-runs/2026-12-17-decision-time-test.txt)) |

**Not accepted.** Nothing is shortlisted, and the decision is still logged, when:
- the SHA-256 is not the page's;
- the approver is not the sole approver;
- the page has expired;
- the page already has an accepted decision;
- the decision time cannot be read;
- or a verdict or an acknowledgement names a posting the page does not hold, or a verdict is not approve, refuse or defer.

**Per posting**, once a decision is accepted, refusal comes first:
- **refused:** a refuse verdict, an approve on a ruled-out posting, or open status "gone";
- **ruled out:** a ruled-out posting with no verdict, which needs none;
- **deferred:** a defer verdict; no verdict on any other posting; open status missing, not "open", with a time that cannot be read, dated after the decision, or more than 6 hours old; or a sponsorship unknown not acknowledged;
- **shortlisted:** an approve with none of these.

**While a page waits**, nothing is shortlisted and nothing is sent. After 24 hours the page can no longer be decided. Once its open status is more than 6 hours old, an approve on it is deferred. L1's pages expired this way, with no decision in this project.

**Effects and undo.** An accepted decision writes only two local files: `shortlist/shortlist.json` and a line in `proposals/decisions.jsonl`. Nothing leaves the computer. There is no command to undo a decision. The log is never rewritten, a page is decided once, and the code only adds entries to the shortlist.

**A deferred or refused posting** stays in the log and off the shortlist. The code keeps no queue of them. A defer is a logged outcome: `gate-decide` writes "deferred by the approver" into `proposals/decisions.jsonl`, and nothing else follows. Each page says a ruled-out posting may be deferred "to move it to review", but there is no review to move it to. That sentence is printed by `review_page` in [fineprint/gate.py](../fineprint/gate.py) and is part of every page's bytes. Claude Code left it unchanged on 2026-12-17: changing it would change the SHA-256 that `review` prints for the four decided pages, which would then no longer match their receipts. The student accepted Claude Code's pick to keep it ("Use your picks", received by 19:17:33 EST on 2026-12-17; the audit note, "Corrections", item 9). New pages, made after a new open-status check under a new approval, would list all 30 held-out postings again.

## The gate session on L2's pages

The four pages were issued at 12:10:00 on 2026-12-17 and expire at 12:10:00 on 2026-12-18 ([the propose console](../evidence/live/2026-12-17-open-2-propose-console.txt)). The student decided them between 12:11:29 and 12:12:12, within six hours of the check.

| Page | Postings | Need a verdict | Decided | Shortlisted | Refused | Deferred |
|---|---|---|---|---|---|---|
| [p1](../proposals/2026-12-17-open-2-p1.md) | 8 | L01, L07, L11 | 12:11:29 | L01 | L07, L11 | none |
| [p2](../proposals/2026-12-17-open-2-p2.md) | 8 | L21, L23, L27, L33 | 12:11:45 | L21, L23, L27 | L33 | none |
| [p3](../proposals/2026-12-17-open-2-p3.md) | 8 | L35, L45, L49 | 12:12:00 | L35, L45 | L49 | none |
| [p4](../proposals/2026-12-17-open-2-p4.md) | 6 | L52, L53, L58, L59 | 12:12:12 | L53, L58, L59 | none | L52 |

The 16 ruled-out postings needed no verdict. Each approved posting carried a sponsorship unknown, and the student acknowledged each one (the `acknowledged` list on each line of decisions.jsonl).

**What each decision is bound to: its page's bytes.** In [proposals/decisions.jsonl](../proposals/decisions.jsonl), the SHA-256 given with each decision equals the SHA-256 of its page's bytes on all four lines. These receipts tie each decision to a page. They do not show what the student read:

```text
9c04a445bce6ad9fe1fc3fdcc632b935cfb00852945ea84bca4918aac96d0b65  2026-12-17-open-2-p1
73d9a0fae6d49c7dbf05ebe0b73584f888925d366b26bfc99190faced7c4cc04  2026-12-17-open-2-p2
bfc91912861ccf5b4f19e0fc027ed532b96f334599624656eb51e308f5d0e748  2026-12-17-open-2-p3
81434c40ee935d2be9f0fdf254c5defa55f5922e2b4504900e08fa4b23a9e640  2026-12-17-open-2-p4
```

[The console](../evidence/live/2026-12-17-open-2-gate-console.txt) shows the sequence of commands: `review` printed each page before its `gate-decide` ran. Claude Code rebuilt it from the student's paste, received by 12:14:17; APPROVALS.md, L2, says how. It does not show what the student read on screen.

**When the verdicts were written.** The student's 14 verdicts were received by 12:01:50, before L2 was approved and before its pages existed (APPROVALS.md quotes them). L1's four pages from 2026-12-15 were still in `proposals/`. L2's pages differ from them only in the proposal ID, the issue and expiry times, the proposal's SHA-256 and the open-status lines (Claude Code's `diff`, 2026-12-17). The record does not say what the student read before sending the verdicts.

The student's ruling on the review's finding 1, 2026-12-17: "I chose the verdicts before the L2 pages existed. The receipts match the page bytes, and the reconstructed console shows the sequence of commands. Claims about what I read need separate evidence."

**How the verdicts reached the gate** (APPROVALS.md, L2):
- A script of Claude Code's mapped each label to its posting through `eval/sample.json`, and read each page's verdict keys and SHA-256 from `review`.
- Before the check, the commands were tested in a throwaway copy of the project, against L1's expired pages, with the clock set inside L1's window. That test decided nothing in this project.
- The student ran `review` and then `gate-decide` for each page in their own terminal, and pasted the output into the chat.

**Result:** 9 shortlisted (L01, L21, L23, L27, L35, L45, L53, L58, L59), 4 refused (L07, L11, L33, L49) and 1 deferred (L52), in [shortlist/shortlist.json](../shortlist/shortlist.json) and [proposals/decisions.jsonl](../proposals/decisions.jsonl). Commit `8ea82968`.

**Audit correction, later on 2026-12-17.** The student stood by L01's label, ruled out, and withdrew L01 from the working shortlist. They asked that the gate's records keep showing the approval, and they do: a page is decided once, and the log is never rewritten. The working shortlist is 8 postings ([shortlist/README.md](../shortlist/README.md); the student's words are in APPROVALS.md, L2, "Audit correction").

## What the record does not show

- **What the student read** before each approval. It shows only what was put in front of them.
- **C1's full context.** The task list the student answered stays on their machine.
- **Whether the student checked each page's open status** before running the commands, as REQUEST-L2's step 3 asks.
- **Who typed the approver's name.** The gate checks the name, not the person. On 2026-12-15 a separate assistant chose verdicts and supplied the student's name in a writable snapshot, not in the project checkout. The student's approval record is the four decisions of 2026-12-17 ([eval/LIMITS.md](../eval/LIMITS.md), point 11).
- **Why L01 was approved.** Its committed label says ruled out: "The role asks for a full-time start right away, and Alex is available from 15 January 2027." ([labels/labels.tsv](../labels/labels.tsv)). The student's gate verdict approved it, and the record holds no reason for the approval. Later that day the student stood by the label and withdrew L01 from the working shortlist (above).
- **Applying.** A shortlist entry is a local file. Nothing in Fine Print applies, emails, messages or logs in (rule 12; [action-surface-map.md](action-surface-map.md)).

The student confirmed this page on 2026-12-18, with the other corrected drafts (the audit note, "Corrections").

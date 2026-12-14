# Audit note

## 1. Predictions, before the critique

Shreyash's three predicted reviewer findings were pasted at 19:56 EST on 2026-12-13 and committed in
`643f9d8` before the review started
([`inputs/answers-round2-2026-12-13.md`](../inputs/answers-round2-2026-12-13.md)). Word for word:

> 1. I expect the reviewer to confirm that the approval was used only once, even when two copies of
>    the agent ran at the same time.
> 2. I expect the reviewer to question whether the sponsorship claims are supported by enough
>    evidence, rather than just the absence of a restriction.
> 3. I expect the reviewer to flag the unresolved maintainer role and the missing contact process for
>    employers to report mistakes.

## 2. The review

**How it was run.** A separate Claude session, `claude -p` (Claude Code CLI 2.1.340), model label
`claude-opus-5-5`, from 00:56:48 to 01:01:12 UTC on 2026-12-14 (19:56–20:01 EST on 12-13).

- **Read-only:** Read, Grep and Glob were pre-approved. Edit, Write, Bash, NotebookEdit, WebFetch and
  WebSearch were disallowed ([`review/command.txt`](../review/command.txt)). Other tools were loaded but
  not pre-approved, and the JSON records no denied attempt (`permission_denials: []`). Corrected after
  the second grading run: this line had said its tools were "limited to" the three.
- **What it was given:** the prompt in [`review/prompt.md`](../review/prompt.md), written before the
  review and committed with Shreyash's predictions (`643f9d8`). It did not see this conversation.
- **Its output, unchanged:** [`review/claude-review-2026-12-13.json`](../review/claude-review-2026-12-13.json),
  with the text in [`review/claude-review-2026-12-13.md`](../review/claude-review-2026-12-13.md).

It reported 10 findings and named what it could not review: it had no shell, so it ran no tests and no
`git log`.

**The findings, with the evidence located for each.** Claude Code located the evidence and wrote that
column. The judgment and the response columns are Shreyash's: [section 4](#4-shreyashs-judgment-of-each-finding).

| ID | Severity | Finding (the reviewer's, shortened) | Evidence located by Claude Code |
|---|---|---|---|
| R1 | high | The terminal check sits only in the command line. `State.append_decision` accepts any caller, so a one-line `python3 -c` can write a record with approver "Shreyash Yadav" that the gate accepts. REGISTER.md says Claude Code "cannot record a yes" | **located.** [`REGISTER.md`](../REGISTER.md) line 66 said, before the R1 fix, *"so Claude Code cannot record a yes"*. APPROVAL.md section 4 says only *"cannot record an approval **this way**"*. Nothing in [`js5/state.py`](../js5/state.py) `append_decision` checks for a terminal. The claim is stronger than the code |
| R2 | high | Four deliverables are missing: the audit note, the transfer reflection, the decision and the sign-off. The packet check fails. The push decision is not in the README, and it is conditional on records REGISTER labels personal | **located, at review time.** The review ran before these existed, by design: this note records the review. The validator output then listed `audit-note: missing` and `transfer-reflection: missing`. The seam between the push condition ("no … private data") and REGISTER's "personal" label is real |
| R3 | high | The recovery review rests on the wrong result. The only recovery done was on W3 (6 of 8 after), but Shreyash's reason cites the real run's 8 of 8. It was one click on Claude Code's summary | **located.** [`FRICTIONAL.md`](../FRICTIONAL.md) entry 2: *"I accepted the recovery because all eight independent checks passed"*; [`w3-check-after-recovery.txt`](../evidence/js5/controlled-failure/w3-check-after-recovery.txt): 6 of 8 |
| R4 | medium | APPROVAL.md section 5 says the gate *refuses* a proposal with a rule-breaking posting, but the code *defers* it. The gate trusts the proposer's `checks`: an item with no `checks` passes, and nothing re-runs S1–S5 at the boundary | **located.** [`js5/gate.py`](../js5/gate.py) `_not_reviewable`: `checks = it.get("checks") or {}`; a failing check gives DEFERRED. `rebuild` copies `checks` forward. Any change to the posting's text still changes `posting_sha256` and gives INVALID |
| R5 | medium | The evaluation set's "before" pass is filter v1.1 alone, not the whole JS4 agent. JS4's claim checks would flag a 404 (C6), so "fooled the JS4 agent" is stronger than the evidence | **located.** [`js5/evalset.py`](../js5/evalset.py) line 9: *"filter v1.1 only"*. **JS4's claim checks were not run on C1–C8 (NOT RUN).** Reading [`js4/checks.py`](../js4/checks.py), they would probably have marked C5, C6 and C8 NOT VERIFIED and shown C7's sentence; that is a reading of the code, not a result |
| R6 | medium | The race evidence does not show the atomic `O_CREAT\|O_EXCL` call deciding anything. Test b11 does not record which step stopped the losing copy. "At the same moment" overstates the real race | **located, and worse than reported.** Rerun of case 11, 15 times on fixture data, counting the losing copy's reason: **15 of 15 were stopped by the gate's read of the ledger; the atomic create decided none** ([`race-branch-count`](../evidence/js5/race-branch-count-2026-12-13.txt)). The gate's lock queues the two evaluations, so the read nearly always decides. In the real race, [`gate/audit.jsonl`](../gate/audit.jsonl) records 9–13 show the losing copy's lookups after the winner's consume and write. CONTROLLED-FAILURE.md part 6's sentence that b11 covers the atomic case is **wrong** |
| R7 | medium | REGISTER's inventory leaves files out. `evidence/js5/controlled-failure/w3-copy/gate/` holds copies of the personal decision and run logs, inside the folder and unlabelled, while REGISTER says scratch copies are outside and not kept. Nothing creates `gate/archive/`. The cleanup never scans `evidence/`, `gate/proposals/`, `gate/review/` or `data/` | **located.** [`REGISTER.md`](../REGISTER.md) line 50, "Scratch copies … outside the folder … not kept", is wrong for `w3-copy/`. [`js5/retention.py`](../js5/retention.py) scans only `runs/`, `gate/archive/` and the three live logs |
| R8 | low | The brief says a tracker row exists "only if" the gate's conditions held, but the action-surface map admits anyone can append a row | **located.** [`packet/brief.md`](brief.md) line 22 against [`packet/action-surface-map.md`](action-surface-map.md), "Where capability and authority part" |
| R9 | low | One of the "8 of 8" checks cannot fail on a double use: the ledger glob matches one exact name, so it finds 0 or 1. The checker also reads records the gate wrote | **located.** [`tools/check_single_use.py`](../tools/check_single_use.py) line 65. Under W3 the yes was used twice and this check still passed. Seven of the eight checks can fail on a double use |
| R10 | low | APPROVAL.md says "about 03:10 EST", but the README puts its commit at 02:58, before the tests at 03:04 | **located.** `git log`: `0e8e8f5` at 02:58:25 EST, `6dfa2a2` (tests) at 03:04:53. The order holds; the time written in APPROVAL.md's header is wrong |

## 3. Predictions against findings

This section compares the facts only. Shreyash's reading of them is in section 4.

| Prediction | What the review did |
|---|---|
| 1. "confirm that the approval was used only once" | **Did not hold as predicted.** The review did not confirm single use. It questioned the evidence for it (R6, R9), though it did not claim the yes was used twice |
| 2. "question whether the sponsorship claims are supported by enough evidence, rather than just the absence of a restriction" | **Not raised.** No finding is about the sponsorship claim's meaning; R5 mentions JS4's sponsorship check only as part of the evaluation set. The gap he named is written in claim G10's residual gap, and the reviewer did not dispute it |
| 3. "flag the unresolved maintainer role and the missing contact process" | **Not raised.** REGISTER.md section 3 already records both as unresolved. The review found other register gaps instead (R7) |

The review's findings were at seams none of the predictions named:

- the command line against the library (R1);
- REGISTER against the files actually present (R7);
- the race test against the claim made about it (R6).

## 4. Shreyash's judgment of each finding

*His words, pasted at about 20:13 EST on 2026-12-13, after he read sections 2 and 3, copied unchanged
([`inputs/answers-round4-2026-12-13.md`](../inputs/answers-round4-2026-12-13.md)):*

| Finding | Judgment | Decision | Reason |
|---|---|---|---|
| R1 | Genuine | Revise | The code allows another way to record a yes. The register should not claim that Claude cannot do it. |
| R2 | False positive | Defend | These documents were intentionally left unfinished because my decision comes after the review. |
| R3 | Genuine | Revise | I mixed up the real run's results with the W3 recovery results. |
| R4 | Genuine | Revise | The document should match what the code does. The gate also trusts earlier checks instead of running them again. |
| R5 | Genuine | Revise | We tested filter v1.1 alone, not the complete JS4 agent. |
| R6 | Genuine | Revise | Starting two copies together does not prove that the atomic create was tested. I also want a separate test with the ledger read disabled. |
| R7 | Genuine | Revise | The register and cleanup script do not cover all stored files. |
| R8 | Genuine | Revise | Anyone can manually edit the tracker. The claim should only cover rows written by `js5 act`. |
| R9 | Genuine | Revise | Only seven of the eight checks can detect a double use. We should state that clearly. |
| R10 | Genuine | Revise | The order was correct, but the recorded time was wrong. Git shows the correct time. |

He judged 9 findings genuine and 1 a false positive. He accepted neither every finding nor none of
them.

## 5. What was changed for each finding

Claude Code's record. Every change was made after his judgment, in the commit after `703203a`, unless a
commit is named.

| Finding | His response | What changed |
|---|---|---|
| R1 | revise | [REGISTER.md section 2](../REGISTER.md#2-who-decides-who-can-pause-and-what-the-agent-may-never-do) now says the terminal check is the only barrier, and that a direct `State.append_decision` call is not blocked. The [action-surface map](action-surface-map.md) row says so too. Claims G1 and G8 name the bypass in their gaps. **The code was not changed:** a check inside `append_decision` would still not authenticate anyone, and the tests write fixture decisions through it |
| R2 | defend | nothing: the documents were written after the review, as planned. This note, the [transfer reflection](transfer-reflection.md) and the [sign-off](../README.md#sign-off--job-search-agent-5) now exist, and `tools/validate_packet.py packet` passes |
| R3 | revise | his own review of the W3 recovery ("a partial recovery, not a complete one") is in [CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md#recovery-review). Claim G9 now rests on it |
| R4 | revise | [APPROVAL.md section 5](../APPROVAL.md#5-refuse-defer-escalate-a5) is marked corrected: the gate defers such a proposal, it does not refuse it. Section 10 says the gate trusts the proposal's `checks` and does not re-run S1–S5 at the boundary. **The code was not changed** |
| R5 | revise | "filter v1.1 alone" replaces "the JS4 agent" in the README, claim G6, APPROVAL.md section 10 and the `js5/evalset.py` docstring. JS4's claim checks on the set are recorded as NOT RUN |
| R6 | revise | CONTROLLED-FAILURE.md part 6 is corrected: the read decided all 15 fixture races. "At the same moment" became "started together". **New test**, at Shreyash's request: [`tests/test_js5_review_fixes.py`](../tests/test_js5_review_fixes.py) switches the read off, and the atomic create alone let exactly one copy write in 15 of 15 races ([count](../evidence/js5/race-noread-count-2026-12-13.txt)) |
| R7 | revise | REGISTER.md section 1 has new rows for `w3-copy/` (personal, inside the folder, not cleaned), `evidence/`, `review/` and `data/`. The proposal and decision-log rows say "not enforced", because nothing creates `gate/archive/`. Claim G7's gap lists them. **The cleanup code was not extended** |
| R8 | revise | the [brief](brief.md) narrows the success state to rows written by `js5 act` and points to the map's gap |
| R9 | revise | [CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md) part 5 and `tools/check_single_use.py`'s docstring say the ledger-count check cannot fail on a double use, and that the other 7 can |
| R10 | revise | APPROVAL.md's status line is corrected to "by 02:58 EST", with the old text and the git times shown |

## 6. Gap Account

**Status:** drafted by Claude Code from Shreyash's record, and shown to him in full at about 20:21 EST
on 2026-12-13. He set four conditions for confirming it, in his own words
([`inputs/answers-round4b-2026-12-13.md`](../inputs/answers-round4b-2026-12-13.md)): the tests, the approval
bypass, his decision and every unresolved gap. Part 6a states each one. **His confirmation**, at about 20:22 EST, word for word ([`inputs/answers-round5-2026-12-13.md`](../inputs/answers-round5-2026-12-13.md)): *"Yes, I confirm the Gap Account as written, with no further edits. It clearly separates the test results from what is still unresolved and does not overstate what the agent can safely do."*

**Shreyash's own words**, sent at about 21:41 EST as his part of the Gap Account, under his heading
"What is still missing" ([`inputs/answers-round6-2026-12-13.md`](../inputs/answers-round6-2026-12-13.md)):

> The approval bypass is still not fixed. The agent trusts earlier checks, and some stored files are not covered by the cleanup process. Passing tests does not mean the entire system is safe.

### 6a. Where things stand at the close of the review

- **Tests.** The whole suite ran after the review fixes. Result: 362 tests, OK. Of those, 361 passed
  and 1 is an expected failure inherited from JS3
  ([`tests-final`](../evidence/js5/tests-final-2026-12-13.txt)).
  - One of the 362 is the R6 test: two copies race with the ledger read switched off.
  - Separately, outside the suite, that race was repeated 15 times on fixture data. The atomic create
    alone let exactly one copy write in **15 of 15**
    ([`race-noread-count`](../evidence/js5/race-noread-count-2026-12-13.txt)).
  - With the read on, the read stopped the second copy in **15 of 15**
    ([`race-branch-count`](../evidence/js5/race-branch-count-2026-12-13.txt)).
  - These are fixture runs. On the real records the race ran once (8 of 8), and the read decided it.
- **The approval bypass remains a limitation. The code was not fixed.** Only `python3 -m js5 decide`
  checks for a terminal. A direct call to `State.append_decision` (for example from `python3 -c`)
  needs none, and the gate cannot tell such a record from Shreyash's (finding R1). The documents now
  say so. The code does not prevent it.
- **Shreyash's decision is narrow, not full deployment.** The agent finds, filters and prepares
  proposals for his review. Tracker writes stay off until the bypass is addressed and the atomic
  create is tested separately. Applying, emailing and contacting recruiters stay outside the agent.
  His sign-off is **withheld for full operation**, and he approves only the narrowed use. Nothing in
  the code switches tracker writes off: his refusal to give a new yes is the control.
- **Every unresolved gap** is listed in part 6c, with where each is documented.

### 6b. What the review did not reach

**Shreyash's Gap Account, in his own words** (22:02 EST, [`inputs/answers-round7-2026-12-13.md`](../inputs/answers-round7-2026-12-13.md)):

> The reviewer was read-only and used the same model as the builder, so both could miss the same problems. It cannot decide whether a job is right for Alex or know what the instructor said in class. Those decisions stay with me, while unclear visa requirements need an immigration advisor.

The table below is Claude Code's draft, which he confirmed as written at 20:22 EST.

For each gap, the question is whether a better prompt, a second run, a different reviewer or more
evidence would close it. If so, it is a *contingent miss*. If it turns on what this reviewer is, a model
that reads only the packet, it is a *structural gap for this review*.

| What the review did not reach | Kind | What could close it, and who decides now |
|---|---|---|
| The reviewer had no shell: it ran no test, no `git log` and no race count. R10 needed git to settle; R6 needed the count | **contingent** | A reviewer with a shell. Claude Code ran the count after the review, and it made R6 worse than reported |
| Shreyash's predictions 2 (sponsorship evidence) and 3 (maintainer, contest route) were not raised | **contingent** | A prompt that asked about them. Both were already written down as gaps (part 6c, items 9 and 5), so the review missed known gaps, not hidden defects |
| Whether the two Klaviyo jobs suit Alex. His yes says *"Both jobs look suitable for Alex"* ([decision record](../gate/decisions.jsonl)). The packet holds the postings, not his reading of them | **structural**: a judgment from his own reading and stake | Shreyash. That is why orphan claim G12 was removed rather than supported |
| Whether a work-authorization sentence that is not clearly yes or no excludes Alex (E5) | **structural**: immigration knowledge the packet never states | an immigration advisor. Nobody holds that role yet |
| What the course expects about real names. Shreyash asked at 19:39 EST whether the professor had asked students not to use them; the reviewer saw only the written brief | **structural**: a relationship he answers to | Shreyash, and the course staff |
| Asymmetry of stakes: a wrong posting he applied to would cost him, not the reviewer | **structural** | Shreyash |
| The reviewer is the same model as the builder (`claude-opus-5-5`), so it shares the builder's blind spots. A second pass by the same kind of reviewer would not remove them | **structural for this review** | a reviewer of another kind: the course staff, or a person |

### 6c. Every unresolved gap, in one place

1. **Approval bypass:** a direct `State.append_decision` call needs no terminal (R1). Code not fixed.
   [REGISTER.md section 2](../REGISTER.md#2-who-decides-who-can-pause-and-what-the-agent-may-never-do), claims G1, G8.
2. **Names are typed, not authenticated.** A tool given a pseudo-terminal could type them into
   `decide`. Claim G1.
3. **The gate trusts the proposal's own `checks` and `claims`.** An item with no `checks` passes, and
   S1–S5 are not re-run at the boundary (R4). Code not changed. [APPROVAL.md section 10](../APPROVAL.md#corrections-after-the-read-only-review).
4. **Retention is not enforced everywhere** (R7, E1). [REGISTER.md section 1](../REGISTER.md#1-every-source-and-file-labelled-by-the-real-policy), claim G7.
   - Undated folders (`runs/memory/` and others) are never deleted.
   - `gate/proposals/`, `gate/review/` and the decision and run logs are never deleted by the script,
     because nothing creates `gate/archive/`.
   - `evidence/` is not covered, including `w3-copy/`, which holds copies of the personal logs.
   - `review/` and `data/` are not covered.
   - Retention for the tracker and `inputs/` was decided at 22:02 EST: *"Keep the tracker for 30 days and the inputs for
     90 days, then delete the local copies."* The cleanup script does not do it; the copies are deleted by hand.
   - Pushed files stay in git history.
5. **No contest route, no maintainer, no escalation contact.** All three are `null` in
   `register.json`. Shreyash, 22:02 EST: *"There is still no contest route or assigned maintainer."* An employer cannot reach Shreyash to contest a result.
   [REGISTER.md sections 3–4](../REGISTER.md#3-people-consent-and-how-to-contest-a-result).
6. **JS4's claim checks were never run on the evaluation set** (NOT RUN, R5). Whether the whole JS4
   agent was fooled is unknown. Claim G6.
7. **On the real records, the race was decided by the read.** The atomic create alone was tested only
   on fixture data (R6). [CONTROLLED-FAILURE.md part 6](../CONTROLLED-FAILURE.md#6-the-gap-between-what-was-reported-and-what-happened), claim G3.
8. **One of the 8 single-use checks cannot detect a double use** (R9), and the checker reads records
   the gate wrote. Its author is also the gate's author. Claim G9.
9. **"Sponsorship verified" means no sentence in the posting mentions it**, not that the employer
   sponsors. This was Shreyash's prediction 2. Claim G10.
10. **The 15-minute review budget was never measured.** Claim G11, marked unsupported.
11. **Anyone with folder access can edit the tracker by hand,** and `verify` does not notice (R8).
    [Action-surface map](action-surface-map.md).
12. **The ledger is per folder.** A second clone could use the same yes again. Network file systems
    were not tested. [CONTROLLED-FAILURE.md part 8](../CONTROLLED-FAILURE.md#8-what-remains-uncertain).
13. **The narrowed use is kept by Shreyash's decision, not by a code switch.** [Transfer reflection](transfer-reflection.md).
14. **The stage rules were written while looking at the same postings they are tested on.** Passing
    the evaluation set is weak evidence about new postings. Claim G6.
15. **The Linear posting's queue reason is incomplete.** The frozen queue gives only "S4 hold" for the
    Linear posting, although its location claim also failed.
    [FRICTIONAL.md, part 2](../FRICTIONAL.md#part-2--claude-codes-log).

## 7. The sign-off

Shreyash's sign-off is the last section of the [README](../README.md#sign-off--job-search-agent-5).
**He withheld it for full operation and approved only the narrowed use.** It names what he checked, how,
five things he did not check, what he does not claim, and who cleared which gate.

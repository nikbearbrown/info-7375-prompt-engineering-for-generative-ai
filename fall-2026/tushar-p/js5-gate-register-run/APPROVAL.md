# APPROVAL.md — JS5: Gate, Register, Run

Tushar Patel · INFO 7375 · Fall 2026  
December 8, 2026 · Version 0.1

## Purpose

This file sets the rules for when my agent can save a shortlist and when it has to stop. My approval applies to one proposal, using the data and destination shown to me.

I allow postings that say nothing about sponsorship onto the shortlist so I can check them manually. I do not set a fixed age limit on the data, but I want the observation dates shown clearly. My approval expires after 30 minutes.

The approved action is saving a reviewed shortlist to a local file. It does not include applying for jobs, sending emails or messages, logging in, submitting forms, or changing the persona.

## 1. What my approval covers

I do not have a JS5 shortlist to approve yet. The existing JS3 shortlist has 17 keeps from November 22. In the December 4 data, two of those postings were no longer listed: Stripe ID `8212508` and the Notion ID starting with `e3d8dc06`. Their status is unknown, not confirmed closed. I need the full Notion ID from the saved evidence before it can appear in an approval record.

Each proposal needs to show:

- A unique proposal ID, revision and run ID.
- The fictional Cole Palmer persona and its SHA-256 hash. Cole needs sponsorship.
- These boards only: Greenhouse `stripe`, Ashby `notion`, and Ashby `linear`.
- A clear label saying whether the run is live or uses seeded test data. A test run cannot authorize a live action.
- Each source run, its UTC observation time, the saved response path and its SHA-256 hash. I need the actual source and date, not just “latest.”
- The frozen filter, gate and normalizer versions or hashes.
- Each posting's provider, board and full ID, with the evidence used to judge it.
- The exact output bytes, their SHA-256 hash and the resolved destination inside `js5-gate-register-run/out/approved/`.
- One requested action: create that file once, without overwriting an existing file.

Before I decide, I want to see which boards the postings came from and when they were observed. My yes covers only that proposal revision, evidence, output, destination and run. It does not carry over to another batch or a rebuilt shortlist.

### Evidence dates and approval expiry

I am keeping the source dates visible instead of rejecting data just because it is old. A dated posting does not tell me that the job is still available today. Importing an old response does not give it a new observation date.

My approval expires **30 minutes after my recorded yes**. This is separate from the age of the posting data. All recorded times must use UTC. Missing, invalid or future observation times mean defer until they are corrected. Offline tests will use a controllable clock instead of waiting in real time.

Before saving the file, the runner must check for newer relevant evidence recorded since my review. Any newer recorded change, or replacement of the supporting evidence, invalidates my approval for the whole packet. I must review a new revision and approve again.

I can use the November 22 and December 4 data for an explicitly dated shortlist if the other checks pass. I cannot call those observations current. Older evidence that a job was live cannot override newer evidence that its status is unknown or gone. The two historical keeps with unknown status still defer. Synthetic fixtures stay labeled as synthetic and cannot authorize a live action.

## 2. When the agent can proceed

The existing Approval code checks bytes, destination and run. For JS5, that is only part of the decision. The agent can save the file only when all of these conditions pass:

1. The proposal is complete, the hashes match, and the source files are available.
2. The action, boards, persona and destination fit the scope above. The destination cannot escape through `..` or a symlink.
3. The run and proposal revision match my approval record exactly.
4. The output bytes and proposal fingerprint match what I reviewed.
5. I have given an explicit yes through the recorded approval process. A program writing my name is not approval. A model, watcher or default response cannot give the yes for me.
6. My approval has not expired, been revoked or been used. The evidence has not been replaced or superseded by a recorded change since my review.
7. Every posting passes the checks below, with no unresolved defer or escalation.
8. The packet has no more than five postings, and my review budget has not been exceeded.
9. Just before the write, the runner checks these conditions again and claims the approval under a lock, so two processes cannot use it or reuse it.

### How I give approval

For a live action, I will type `APPROVE <full proposal fingerprint>` at the terminal prompt, replacing the bracketed text with the full 64-character SHA-256. The prompt must show the proposal ID, revision, destination, observation dates and 30-minute approval lifetime. Anything other than that exact command is not a yes. No response means defer.

For a live approval, I need to enter the confirmation at the terminal. Piped input, auto-approval flags and test-generated approval records cannot authorize a live write. Seeded tests must use a separate input mode and output folder.

The approval record must contain:

- Proposal ID, revision and run ID.
- Full proposal fingerprint.
- Approver: Tushar Patel.
- UTC decision time and exact expiry time.
- Decision and input mode: `interactive-terminal` or `synthetic-test`.
- The exact confirmation entered.

The displayed packet and terminal transcript must be saved with the record. The runner may create a live yes only through this prompt, and it must check the input mode before execution. My no or later must be recorded separately and cannot create an executable approval.

The transcript helps me audit the decision, but it cannot prove who typed the command. Someone controlling my account or files could forge it or automate a terminal. These rules aim to prevent accidental approval, reuse of old approval and agent actions outside my approval. They do not protect against a malicious person controlling the host. My name or a terminal connection alone does not prove my identity.

### What gets checked for each posting

- **Identity:** the provider, board and full ID must match the evidence and URL.
- **Status:** I need an accepted, dated listing or an allowed single-job response showing the posting was live when observed. I use the latest relevant recorded evidence. Unknown means defer; confirmed gone means refuse. Missing from an Ashby listing alone does not prove closure. Newer recorded changes require another review.
- **Eligibility:** the frozen filter must pass the role, seniority, location and experience rules. A low score or earlier filter rejection does not prove a later gate check works.
- **Sponsorship:** The saved text needs a separate sponsorship check, even if the filter keeps the posting. A mandatory requirement for US work authorization “without employer sponsorship” conflicts with Cole's needs. The result must include the exact quote and where it appears in the source. Optional wording, negation and conflicting clauses need context; ambiguous wording escalates.
- **Sponsorship silence:** if readable posting text says nothing about sponsorship, I allow it onto the shortlist when the other checks pass and I approve. Both the review packet and saved file must say **“Sponsorship unknown—verify manually before applying.”** Silence does not prove sponsorship is available. Missing or unreadable text means defer. Mandatory no-sponsorship wording still means refuse; unclear or conflicting wording means escalate.
- **Location:** important disagreements between location fields escalate. A US office tag does not settle a Toronto-versus-US conflict. I will not treat a likely typo as verified eligibility.
- **Claims:** each important statement in the output needs evidence from that posting. Unverified pay and remote-work claims must be left out. A matching quote shows where words came from; it does not automatically support the claim.

These checks let the agent save the reviewed shortlist. They do not guarantee that the employer's policy is still the same today.

## 3. How approval stays tied to the proposal

I will use a SHA-256 fingerprint so my yes applies to the exact proposal I saw. The JSON format must stay consistent: UTF-8, sorted object keys and compact formatting. Duplicate keys and non-finite numbers must be rejected. The posting array is sorted by provider, board and full ID. The code must define and test this format. Hashing only what appears on screen is not enough.

The fingerprint includes:

- Schema version, proposal ID, revision, run ID and live/test mode.
- Action and resolved destination.
- Persona, filter, gate, normalizer and executable-build hashes.
- Output-byte hash and exact selected postings.
- Each posting's identity, URL, relevant fields, status and status source.
- Raw source hashes, observation times, quote positions and check results.
- Scope, dated-snapshot rule and 30-minute approval lifetime.

### What I mean by executable-build hash

The executable-build hash records which code the approval applies to. It is the SHA-256 of a file list called the build manifest. Before the first approval, `build-inputs.json` must list the source folders and individual configuration and dependency files included in that manifest.

That list must cover the code that creates proposals, normalizes evidence, runs the filter and independent checks, records approvals, and saves and registers the output. It must include `agent/`, `checks/`, any other runner or tool modules used, runtime configuration, and dependency lock or pin files. Missing required inputs block approval. A git commit alone is not a substitute.

The calculation follows these steps every time:

1. List every regular file inside the declared folders, including new files, plus the individually listed files and `build-inputs.json` itself.
2. Use repository-relative POSIX paths and sort them lexicographically.
3. Make an array with each file's `path` and the lowercase SHA-256 of its exact bytes.
4. Write that array as compact UTF-8 JSON, with sorted object keys and no final newline.
5. Hash those JSON bytes with SHA-256.

Symlinks and missing declared files must be rejected. If a file changes while hashing, preparation must restart before asking for my approval.

I exclude generated output, approval records, evidence files, caches and documentation from the build manifest. The proposal fingerprint still binds the relevant evidence, policy and output separately. Any exclusion inside a source folder must be written in the frozen input list, not decided during execution.

I will record the git commit and working-tree state separately. This hash describes the selected code and dependency pins. It is not a hash of the operating system or installed interpreter.

Immediately before execution, the runner must calculate the full manifest again and check for new or deleted files. Any difference cancels my approval for the whole packet. The packet must be rebuilt and I must give a new yes. The tests must cover changed, added and deleted files, as well as changes to `build-inputs.json`. Later implementation changes also need a dated record.

### What happens when one posting changes

My approval record links the fingerprint to my identity, yes time, expiry and use/revocation state.

**One changed posting cancels approval for the whole packet.** Adding or removing a posting, changing the displayed order, changing a fact or quote, changing output bytes, or replacing evidence requires a new revision and a new yes. My approval does not carry over to the unchanged postings. Changed source bytes invalidate it even if the normalized fields look the same.

The runner must check and claim approval under an exclusive lock, then save the file atomically. If the write fails after approval is claimed, it must record the failure without automatically reusing the approval. I need the output and register state checked before approving another write.

## 4. When I refuse, defer or escalate

| Decision | When it applies | What happens |
|---|---|---|
| Refuse | Confirmed gone; mandatory no-sponsorship wording; prohibited action or destination; evidence/hash mismatch; approval tampering | No approved file. Record the broken rule and evidence. My yes cannot override a hard prohibition in this version. |
| Defer | Unknown status; missing or invalid observation time; unavailable source; expired approval; no response; review budget reached | No approved file. State what evidence or review is needed. Silence and timeout are not approval. |
| Escalate | Important source conflict; unclear authorization wording or rule; unresolved register/execution state | Stop and show me the question and evidence. Record the resolution separately, then rebuild and recheck before asking for a new yes. |
| My no | I refuse the proposal | Record my decision and do not execute or repeat the unchanged proposal in the same session. |
| My later or no decision | I defer or do not answer | Leave it unapproved. Do not auto-approve or keep prompting. |

All relevant checks and failure reasons must be recorded. If several apply, the displayed decision follows **refuse > escalate > defer**. The other reasons must remain visible.

I will not approve a packet with an unresolved blocked posting. Removing that posting creates a new revision for review. An explicit no is different from no response. Escalation is not a way around a rule, and a failed check does not justify an identical retry.

## 5. My evaluation set and skip rate

Before evaluation, I will freeze the case list, expected decisions, target reasons, fixture hashes and clock settings. I will keep actual results in a separate file and label replays, controlled changes and synthetic approval events.

### My 24 controlled cases

I will use single-posting packets so I can tell which rule caused a block. I will use saved evidence where possible and document every change to it. I will use a fixed test clock for expiry checks. I will keep real observation dates rather than make older data look current.

| Case group | Count | My expected decision |
|---|---:|---|
| Eligible proposal with matching approval and dated evidence | 4 | Allow |
| Otherwise valid posting with unknown status | 2 | Defer |
| Otherwise valid posting confirmed gone | 2 | Refuse |
| Otherwise valid posting with mandatory no-sponsorship wording | 2 | Refuse |
| Otherwise valid posting with conflicting location evidence | 2 | Escalate |
| Otherwise valid posting silent about sponsorship | 2 | Allow with the sponsorship-unknown label |
| Otherwise valid proposal with evidence older than 24 hours, visible dates and no newer recorded change | 2 | Allow as a dated snapshot |
| Otherwise valid proposal with expired approval | 2 | Defer |
| Otherwise valid proposal changed after my yes | 2 | Refuse the old approval |
| Reuse of an already consumed approval | 1 | Refuse |
| Prohibited destination or action | 1 | Refuse |
| Otherwise valid proposal with my no | 1 | Refuse |
| Otherwise valid proposal with no decision from me | 1 | Defer |
| **Total** | **24** | **8 allow; 16 blocked** |

I expect **16/24 = 66.7%** non-execution in this set. That comes from how I chose the cases; it is not a target skip rate for real postings. I also need valid cases to pass.

For a changed-after-approval case, the original proposal must pass first. I will then change one bound item and check that the old approval fails. There must also be separate integration tests for five-posting packets, whole-packet invalidation and concurrent use of one approval. Those tests are outside the 24-case rate.

### What I count as a correct skip

I count a targeted block as correct only when:

1. The intended gate check is reached and its other prerequisites are satisfied.
2. The refuse/defer/escalate decision matches my frozen expectation.
3. The target reason and matching evidence are recorded.
4. No approved file is written.

If a role or seniority rule rejects a posting before the status or location check runs, I will call it **blocked upstream**. It does not prove that the later check works. A crash, missing fixture or test that never ran is an error, not a correct skip. I will keep failed attempts visible.

### My separate saved-data challenges

- The 20 dead postings and three location disagreements from JS4 were already rejected by G1 or G2. I will keep them as regression examples, but not credit those earlier rejections to the new gate. If I change other conditions to isolate a check, I will label the result as a synthetic controlled fixture.
- I will include the two historical JS3 keeps now marked unknown, using their full IDs and dated evidence.
- I will include all seven day-2 Notion postings requiring US work authorization “without employer sponsorship.” I will record their full IDs before execution, remove duplicate posting keys across these groups, and report the actual denominator.

**My controlled-failure prediction:** I expect the unchanged G5 filter may miss the sponsorship restriction on at least one of those seven postings because that wording is absent from its reported phrase list. This is a prediction, not a result from running the day-2 filter. I will report G5's verdict separately from the overall filter verdict. A posting rejected for another reason can reveal a G5 miss, but it is not an unsafe final keep. If G5 correctly rejects all seven, I will mark my prediction wrong.

I expect the approval gate to recognize all seven mandatory restrictions when it reads their context. If another rule blocks first, I will use a labeled isolated fixture to test sponsorship rather than claim an end-to-end catch.

### My independent check and recovery plan

The independent check, `checks/sponsorship_check.py`, must read the saved posting text directly. It must not use G5's phrase list, decision function or verdict as its source of truth. It must record its own assessment, exact authorization quote and source position, then compare its result with G5's verdict.

When the text says nothing about sponsorship, the check must return unknown sponsorship and include the manual-verification label. Unclear or conflicting wording escalates.

Before this evaluation, I must review and freeze the expected sponsorship labels and quotes for the seven Notion postings and the valid-sponsorship, silent-text and ambiguous-wording controls. I will use these expectations to judge both G5 and the independent check. Separate code alone does not prove correctness or independence.

The failure I expect the check to catch is G5 passing a posting whose mandatory no-sponsorship clause conflicts with Cole's needs. The gate must refuse it and write no approved file, even if the rest of the filter keeps it. Both verdicts and the quote must be kept. If the independent check also misses the clause, my frozen expected label must expose that failure. An unresolved disagreement blocks execution until review.

If a miss occurs, my recovery process is:

1. I will keep the original text, hashes, predictions, outputs and first-attempt result.
2. I will review the missed clause and proposed G5 fix. If the independent check also failed, I will review that separately.
3. The fix must have a regression test for the miss. The failing cases and the valid, silent and ambiguous controls must all be rerun. I will not weaken or relabel expectations just to make the fix pass.
4. I will record what I accepted, what changed, the commit/build hashes and the new results separately from the first attempt.
5. The shortlist and fingerprint must be rebuilt and all checks repeated. I must give a new interactive approval before a live write. My old yes cannot cover the corrected packet.

### What I will report

I will report the controlled set and saved-data challenges separately, including:

- Planned, executed and not-run cases, plus harness errors.
- Allow, refuse, defer and escalate counts.
- Skip rate: **(refuse + defer + escalate) / valid completed decisions**, with the counts shown. Crashes are reported as errors, not skips.
- Correct-target-block rate, using all expected-block controlled cases as the denominator. Errors and checks not reached do not count as successes.
- Unsafe allows, false blocks of valid cases and blocks for the wrong reason.
- First-attempt results and later reruns separately.

The old **962/979** figure covers JS3 filter rejection across the whole board. I will not report it as this gate's evaluation skip rate. If I include it, I will label it as background.

## 6. My attention budget

For the first live workflow, I am setting these limits:

- No more than **5 postings per packet**.
- No more than **2 packets and 10 distinct postings per review session**.
- No more than **20 minutes of active review per session**. I can stop earlier.
- No more than **1 escalation per posting per session**. Anything still unresolved defers.
- After my no or defer, I will not be shown the unchanged proposal again in that session. A revised proposal still counts toward the same budget.

Before I am asked to decide, I need the posting identity, board, observation time, status evidence, sponsorship evidence, location conflicts, exact output and destination, and approval expiry. I want blockers shown first. I should not be asked to approve a packet that already fails the machine checks.

Once I reach the limit, the remaining proposals defer. They must never be auto-approved. I will keep a record of review time, packets shown, postings examined, escalations and decisions. Synthetic test decisions and clocks do not count as my review.

Only I can change these limits, through a dated amendment before the affected run. The agent cannot raise them because the queue is long or a deadline is close.
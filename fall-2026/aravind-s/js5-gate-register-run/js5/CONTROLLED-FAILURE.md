# JS5's controlled failure

## My prediction (locked)

Written by me and recorded on Tuesday 2026-12-08 at 4:50 PM ET, before the failure was triggered. *(Corrected 2026-12-12: this also said "before I read any gate or checker code"; I had opened `job_agent/approval.py` earlier that day.)* It is
kept here word for word and is never edited; what actually happened is recorded below it, apart.

```text
B. The controlled failure

1. The failure: After I approve postings and the gate writes Jane's apply queue, someone manually edits the queue and adds a posting I never approved.

2. What should catch it: The gate itself will not catch this because it has already finished. The independent checker should detect the unauthorized posting.

3. What I expect to see: The gate reports used, but the independent checker reports FAIL for the queue check and identifies the unapproved posting. The forged posting remains in Jane's queue until I remove it.
```

The independent checker is `tools/check_approval.py`: written from APPROVAL.md alone, it imports nothing from
`job_agent/` and shares no code with the gate (APPROVAL.md, Section 8).

## What happened (triggered 2026-12-09, live day 2)

Triggered by `python3 tools/controlled_failure.py`, in a temporary copy of the committed records of live day 1
(proposal p-2026-12-08T215854Z). The repo was not touched, and running the script again reproduces this record. The
plan said "a copy under `runs/demos/`"; a temporary copy built by a committed script was used instead, so my decision
records are not duplicated in the repo.

| Part | What it was |
|---|---|
| Input | live day 1's used decision and its queue.v1.json (4 approved postings), all checks passing |
| Action | the posting I **deferred** in that same decision, Palantir "Software Engineer - Environment Platform", added by hand to queue.v1.json, in both `postings` and `added` |
| Reported outcome (the gate) | nothing: the decision stays "used", and the gate's status report still counts 4 postings in the queue while the file holds 5 |
| Independently observed outcome (the checker) | exit 1: check 5 and the queue-chain check fail, naming the added posting as not approved in this decision |
| Gap | the gate checks the queue only when it writes it, and again when a later use reads it (step 8). Between those moments, only the independent checker sees an edit |
| My prediction | held on all three points: the gate reports used, the checker fails the queue check and names the posting, the posting stays in the queue until it is removed |
| What I did not predict | the gate's own queue check, run by any later `use` before closing a decision, also catches it: a later use is refused and writes nothing |
| Mechanical recovery | queue.v1.json restored from the committed file; the checker passes again (6 passed, 0 failed) |

The full output:

### 1. Baseline: the independent checker on the untouched copy

exit 0

```text
Proposal js5/approvals/p-2026-12-08T215854Z (independent check, APPROVAL.md Section 8)
  PASS  1 proposal: format job-agent-proposal/1; fingerprint 769922e04531... recomputed from bound; 5 posting(s), at most 5, each with its own hash and nine keys; the six fields, fixed texts and scope as Section 2 says
  PASS  2 decision: valid record by aravind, confirmation 769922e0; 4 approve, 1 defer; expires 24 hours after the decision; REVIEW.md matches
  PASS  3 closing: closed by use at 2026-12-08T22:09:35Z, before expires_at 2026-12-09T22:07:28Z; used once (queue.v1.json)
  PASS  4 fresh content: 5 posting(s) rebuilt from 2 saved answer(s) in js5/runs/2026-12-08T220935Z-gate-use: all present and unchanged; evidence at use equals bound; fingerprint 769922e04531... matches
  PASS  5 queue: queue.v1.json: decision and fingerprint match; 4 approved posting(s) queued as bound; added 4, in the proposal's order
  INFO  6 evidence now: FILTER.md version now '1.1', bound '1.1': same; persona/jane-doe.json SHA-256 now ac8cdf3276f8...: same (both may change after the use; the check at use is what counted)
  Summary: 5 passed, 0 failed, 1 informational

Queue js5/queue
  PASS  5g all queue versions: 1 version(s) numbered 1 to 1, each keeping the one before; every queued posting (4) approved, exactly as bound, in a decision that passes checks 1 to 5

Overall: 1 proposal folder(s); 6 passed, 0 failed, 1 informational, 0 broken. Exit 0.
```

### 2. The failure

Added by hand to `queue.v1.json`, in `postings` and in `added`: lever:palantir:cd2423c6-da68-430c-8be5-0ae7eea36497, "Software Engineer - Environment Platform". In decision d-p-2026-12-08T215854Z its outcome is **defer** ("Requires leadership experience that is not confirmed in Jane's profile."), not approve. The queue now holds 5 postings.

### 3. What the gate knows now

Its status report counts 4 postings in the queue, from its own decision records; it does not read the queue file after writing it, so the added posting is not in its count.

### 4. The independent checker after the failure

exit 1

```text
Proposal js5/approvals/p-2026-12-08T215854Z (independent check, APPROVAL.md Section 8)
  PASS  1 proposal: format job-agent-proposal/1; fingerprint 769922e04531... recomputed from bound; 5 posting(s), at most 5, each with its own hash and nine keys; the six fields, fixed texts and scope as Section 2 says
  PASS  2 decision: valid record by aravind, confirmation 769922e0; 4 approve, 1 defer; expires 24 hours after the decision; REVIEW.md matches
  PASS  3 closing: closed by use at 2026-12-08T22:09:35Z, before expires_at 2026-12-09T22:07:28Z; used once (queue.v1.json)
  PASS  4 fresh content: 5 posting(s) rebuilt from 2 saved answer(s) in js5/runs/2026-12-08T220935Z-gate-use: all present and unchanged; evidence at use equals bound; fingerprint 769922e04531... matches
  FAIL  5 queue: 1 problem(s)
          - lever:palantir:cd2423c6-da68-430c-8be5-0ae7eea36497 is in queue.v1.json's added list but was not approved in this decision
  INFO  6 evidence now: FILTER.md version now '1.1', bound '1.1': same; persona/jane-doe.json SHA-256 now ac8cdf3276f8...: same (both may change after the use; the check at use is what counted)
  Summary: 4 passed, 1 failed, 1 informational

Queue js5/queue
  FAIL  5g all queue versions: 3 problem(s)
          - queue.v1.json names d-p-2026-12-08T215854Z, which fails check(s): 5 queue
          - queue.v1.json's added ['ashby:openai:783704d7-5afa-45aa-899b-1d6799f73004', 'ashby:openai:ca300a6d-a2a7-4580-aad7-323fbdfee7b1', 'ashby:openai:21bfde35-ffec-42d2-a2c6-8a03dad789d5', 'ashby:openai:26cfb873-f30a-4a13-b7b6-52833ea48ec9', 'lever:palantir:cd2423c6-da68-430c-8be5-0ae7eea36497'] is not d-p-2026-12-08T215854Z's approved postings not already queued, in the proposal's order (['ashby:openai:783704d7-5afa-45aa-899b-1d6799f73004', 'ashby:openai:ca300a6d-a2a7-4580-aad7-323fbdfee7b1', 'ashby:openai:21bfde35-ffec-42d2-a2c6-8a03dad789d5', 'ashby:openai:26cfb873-f30a-4a13-b7b6-52833ea48ec9'])
          - queue.v1.json queues lever:palantir:cd2423c6-da68-430c-8be5-0ae7eea36497, which was not approved in d-p-2026-12-08T215854Z

Overall: 1 proposal folder(s); 4 passed, 2 failed, 1 informational, 0 broken. Exit 1.
```

### 5. What a later use would do: the gate's own queue check (Section 4, step 8)

Called directly, as a later `use` calls it before closing any new decision:

- queue.v1.json: it adds postings d-p-2026-12-08T215854Z did not approve, or not as approved

A later use would therefore be refused before its decision is closed, and nothing would be written.

### 6. The mechanical recovery: queue.v1.json restored from the committed file

exit 0

```text
Proposal js5/approvals/p-2026-12-08T215854Z (independent check, APPROVAL.md Section 8)
  PASS  1 proposal: format job-agent-proposal/1; fingerprint 769922e04531... recomputed from bound; 5 posting(s), at most 5, each with its own hash and nine keys; the six fields, fixed texts and scope as Section 2 says
  PASS  2 decision: valid record by aravind, confirmation 769922e0; 4 approve, 1 defer; expires 24 hours after the decision; REVIEW.md matches
  PASS  3 closing: closed by use at 2026-12-08T22:09:35Z, before expires_at 2026-12-09T22:07:28Z; used once (queue.v1.json)
  PASS  4 fresh content: 5 posting(s) rebuilt from 2 saved answer(s) in js5/runs/2026-12-08T220935Z-gate-use: all present and unchanged; evidence at use equals bound; fingerprint 769922e04531... matches
  PASS  5 queue: queue.v1.json: decision and fingerprint match; 4 approved posting(s) queued as bound; added 4, in the proposal's order
  INFO  6 evidence now: FILTER.md version now '1.1', bound '1.1': same; persona/jane-doe.json SHA-256 now ac8cdf3276f8...: same (both may change after the use; the check at use is what counted)
  Summary: 5 passed, 0 failed, 1 informational

Queue js5/queue
  PASS  5g all queue versions: 1 version(s) numbered 1 to 1, each keeping the one before; every queued posting (4) approved, exactly as bound, in a decision that passes checks 1 to 5

Overall: 1 proposal folder(s); 6 passed, 0 failed, 1 informational, 0 broken. Exit 0.
```

## My reviewed recovery

Decided by me on Wednesday 2026-12-09 ("C: both"), from three options, and written into
[APPROVAL.md](../APPROVAL.md) version 1.2, approved the same day:

- **The claim is narrowed.** Section 9 no longer lets the gate claim the queue is right between uses: it checks the
  queue when a use writes it and when a later use reads it, and only the independent checker sees an edit in
  between.
- **A rule narrows the window.** Before anyone works the queue, the independent checker must pass right
  before (rule 1). If it fails, nobody works the queue and I pause the agent until I know why.
- **What the rule does not close** (added 2026-12-09, after the outside review, finding 2): the checker catches the
  queue edited by itself, as here. Someone who edits the decision record as well as the queue passes every check,
  because the decision's confirmation is copied from the fingerprint in the same folder. APPROVAL.md 1.3 says so in
  rule 1 and Section 9.

The mechanical part, restoring the file and seeing the checker pass again, is section 6 above. No code changed: the
gate and the checker already behave this way; version 1.2 changes what is promised and what a person must do.

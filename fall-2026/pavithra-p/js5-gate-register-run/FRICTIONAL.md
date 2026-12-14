# Frictional: Job-Search Agent 5

Pavithra Prasad · INFO 7375 · JS5 · 2026-12-12 to 2026-12-13 (times ET)

## What I tried and expected

I put a gate in front of my unchanged JS4 agent (158 files, pinned in MANIFEST.sha256): a fingerprinted proposal, my review at my own terminal, and a release that runs an independent live check first. My predictions were committed alone (`9b1993f6`, 2026-12-12 13:05), 11 minutes before the first JS5 code ran; git cannot show which was drafted first.

Expected: "I expect the shortlist to become smaller after my review. A posting passing the JS4 filter does not necessarily mean it is suitable for Rohan."

Expected for L2, committed alone before it ran (`d5c4a66e`, 17:11): "I expect the results to be similar to L1, but with fewer or the same number of approvals because I will spend more time checking the actual requirements. I expect to reject roles requiring skills Rohan lacks and expect the new scope check to pass if the proposal remains unchanged."

## Where it got hard, and what I did

The 2026-12-12 entries were written on 2026-12-13 from the records they name.

* 2026-12-12: a rehearsal of the drill showed my predicted Pinterest posting (7838591) never reaches the independent check, because triage escalates it first. I switched the drill to a Spotify posting whose URL already answered 404 (PLAN.md A1, `4b7fc119`).
* 2026-12-12: the test for two releases at once crashed (both wrote the same temporary file). Fixed, and the test passes (C23, unsupported: the failing run was not saved).
* 2026-12-12, 14:00: the evaluation set ran 3 seconds after its expected results were committed (`33030649`): 16 of 20 matched, and it skipped 9 of 20 (45%), under half. The filter kept Ramp's iOS job that needs Swift (R11). I had labelled it yes in JS3. My disagreement, in my words: "My earlier decision was based too heavily on keyword matches. I overlooked Ramp's Swift and SwiftUI requirements, which do not match Rohan's skills. I now consider it a skip because technical relevance alone does not make someone qualified for a role." On L1 it reached my review and I refused it (d-bd94ed3e8b5d-20261213T192903Z).
* 2026-12-13, 13:16: L1, the live run (LIVE FETCH, SEEDED MEMORY), 5 seconds after the code commit (`afc0c93a`): 462 listed, 8 shortlisted, 1 held back for Rohan (travel).
* 2026-12-13, just before 14:21: my first real review was refused because it could not open my terminal. The tests had used a fake terminal. Claude Code fixed agent5/review.py and added test_open_tty_reads_and_writes_a_real_terminal (PLAN.md A5; C20, unsupported: the error was not saved).
* 2026-12-13, 14:29 to 14:30: I approved 2 of 7 in 68 and 35 seconds, far under my budget of 3 minutes a posting. Both were released after the independent check found them open. A PLANTED changed copy was refused as STALE, and a second release was refused (C09, C10).
* 2026-12-13, 14:31 to 14:36: the drill. I approved the Spotify posting on purpose; its URL answered 404 and release was blocked (C12). Claude Code wrote the recover command then, 15 seconds before use. After my fresh review, the recovery released only Full Stack (C13). Reading the records later showed Spotify's whole board was empty that day, so "closed" is narrower than it sounds (C16).
* 2026-12-13: grading passes by fresh Claude agents found claims with no saved record. Five were marked unsupported (C17 to C21), the orphan C15 was removed, and three tests were added (audit/grading-pass-1-2026-12-13.md).
* 2026-12-13, 14:57: I committed my audit prediction (`e5af3b6c`). A fresh Claude agent found 11 problems; I judged each in my words (packet/audit-note.md). At 15:14 I revoked the drill approval, and its release was then refused (C22). Claude Code added a scope recheck at release (PLAN.md A6).
* 2026-12-13, 17:11 to 17:35: L2 ran 11 seconds after my Expected commit and brought back the same 7 postings (C24). I spent 432 and 135 seconds and approved 1 of 7 (C25). I refused the Figma Support Engineer posting I had approved on L1: it asks for AI agents shipped in production. The release passed the scope recheck (C26).
* 2026-12-13, about 18:50: ChatGPT graded the finished folder and showed two gaps, which Claude Code repeated in memory: a decision line edited from refuse to approve passes the gate, and on Ashby and Lever a US to Canada change with the same cities was not caught (evidence/js5/two-gaps-planted.md). Both were written into APPROVAL.md section 14 and SIGNOFF.md.
* 2026-12-13, 19:33 to 19:35: after a second ChatGPT pass, Claude Code wrote the expected results first (PLAN.md A8), then fixed four gate gaps: the country check, required scope hashes, a last look for pause, revoke, expiry and file changes after the live check, and one proposal snapshot. Five new offline tests pass, 267 in all (evidence/js5/a8-tests.txt, C28). L1 and L2 did not use this code; the code they ran is kept in evidence/js5/l2-code/ (C27). The edited-record gap is still open.

Against my Expected:
* L1: the shortlist did get smaller: 8 shortlisted, 7 offered, 2 approved (C05, C06).
* L2: similar to L1, fewer approvals (1 against 2), skill mismatches refused, scope check passed. Not met: my time, about 81 seconds a posting, not 3 minutes.

## What I checked myself

* MANUAL-01: `shasum -a 256` on both approved L1 proposals matched the fingerprints I approved. MANUAL-02: I opened both released postings in my browser; same title and location (evidence/js5/manual-checks.md).
* MANUAL-05: I read the four lines that build a recovery and wrote what they do in my words.
* Not done: MANUAL-03 and MANUAL-04 (SIGNOFF.md, Not checked).

## Who did what

* Me: my predictions, five tests and attention budget; the drill posting; the expected result of every evaluation case; every decision and the revoke, typed at my own terminal; my audit prediction and judgments; my decision and my signature on the sign-off; approval of each commit (C21, unsupported: given in chat).
* Claude Code: drafted the plan, the docs and these dated entries from the records, wrote the code and tests, and ran every run and check except my reviews. It fixed the terminal bug and wrote the recover command. During L2 it quoted each posting's requirements into our chat and drafted samples of my Expected line and both review notes, which I used. After the ChatGPT grading pass it drafted the line that limits my Narrow decision, which I accepted, and made the A8 gate fixes.
* Reviewers: fresh Claude agents reviewed the plan, checked v1.1 against the reviews (C19, unsupported: report not saved), graded the folder and audited it. ChatGPT reviewed the plan and graded the finished folder.
* Accepted: most review points (review/RESPONSES.md). Changed: the drill posting. Rejected: the reviewers' score estimates, audit findings 6, 8 and 9 as written, and a second ChatGPT review of the plan.
* My own words: both Expected lines, the R11 disagreement, Learned, Still open and Next step. For some I looked at Claude Code or ChatGPT sample answers for reference first.

## What I learned, and what is still open

Learned: Passing hundreds of tests does not guarantee that the system works in real conditions. The terminal bug showed me the importance of testing the actual user experience.

Still open: The approval records show what decision was made, but cannot independently establish who made it.

Next step: I would protect approval records from automated modification and have an independent person witness a review to strengthen the evidence of human involvement.

## Where to find it

* PREDICTIONS.md, PLAN.md and its amendments, review/, audit/
* APPROVAL.md, REGISTER.md, FAILURE.md, CLAIMS.md, packet/
* approvals/, proposals/, out/, runs/20261213T181649Z/, runs/20261213T221116Z/, evalset/results.md

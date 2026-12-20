# Transfer reflection: the driver's seat and the decision

Written by Mayank Bhadrasen, 2026-12-20. Verbatim from [notes/decisions-mayank.md](../notes/decisions-mayank.md) D15 (sections 4 and 5). Claude Code only added the headers. The commit hashes he cites were checked against `git log` by Claude Code; all nine exist and match what he says about them.

## The driver's seat

What Claude did:

read the October checker and found it picked the policy version by the date the check ran
wrote tests from my decisions before writing code (76726a46, 7f0155df, 6b97804c), then built the checker, the loop, the gate and the coverage check
built the CLI and the live extraction, locked my cases with hashes (84a2296a), built the controlled failure trigger (bd03e3e9), ran the held-out set once (113b737f), and ran the independent reviewer (7d8ce83b)

What I did:

chose the project (D1)
decided the booking date picks the version (D2/D3)
wrote the gate contract (D5) and the loop rules (D8), and dropped n8n and Slack (D7)
wrote the held-out and failure cases (D9), corrected H4 (D10), and wrote PREDICTIONS
rejected DV2 as the reviewer (D11), judged the 14 findings, and decided to push (D13)

Why those parts stay mine:

The held-out cases. If the same Claude that built the code also chose the test cases, it would be testing what it already knows how to pass, and the 10/10 would mean nothing.
Rejecting DV2. If Claude made that call, the human gate would be Claude approving Claude's own extraction, which breaks D5.5 rule 3.
Deciding what counts as safe. That's where the accountability is. When a wrong promise goes out, the airline answers for it, not the tool, so a person has to own where the line is.

Parts I was fine handing off: writing code from a contract I wrote, and writing tests from it. My words are the spec, the tests are checked against those words before the code exists, and the break test shows whether the tests actually bite.

Where I had to check instead of trust:

the 8/8 dev run was on Claude's own drafts, so it's not evidence
the negation patterns were Claude's addition, and I kept them for my own reason
Claude's mutation script had a bug, and its number list missed "hundred"
the break test found 2 rules with no tests
the confirm code and the 0.85 eval threshold are still in the code without my sign-off

The places I changed Claude's proposals were the 6 vs 8, D8.3, H4 and F6.

## The decision: narrow

For my own use, Source Check runs only where the evidence holds:

batch checks of email support answers, not live chat
only the three topics with policy records: refunds, bereavement, free cancellation
only time-limit promises, since that's all the extraction prompt asks for (finding #11, H7)
one reviewer at a time (finding #4)
only after the three high-severity fixes land with regression tests (#1, #2, #3 in 7d8ce83b)

Everything outside that scope already HOLDs, so narrowing costs reviewer time, not safety.

Why not ship:

10/10 and 6/6 (113b737f) came from 24 synthetic drafts I wrote knowing what the scanner looks for
four cases held for lucky reasons (F1, F2, F6, H7, in the PREDICTIONS difference)
H4 is a false HOLD caused by my own rule (c6f6b7e8)

Why not stop: the core idea worked. The controlled failure reproduced exactly as October predicted, and the coverage check caught it (bd03e3e9 → 2cd3b73a).

What would have to be true to ship:

the extraction prompt asks for every promise, not just time limits
a fresh, much larger held-out set built from drafts that look like real bot output
the today's-version rule fixed for purchase-tied topics
locking for more than one reviewer
some measure of whether reviewers actually read the screen
a cost per answer the airline accepts, at about $0.18 per call ($2.79 for 16 calls)

What I'd hand to an agent more readily now: adversarial review of the plumbing. My D12 predictions only covered the words. The reviewer found ids, paths, types, hidden characters and timing in one pass.

What I'll keep practising myself: checking why each verdict happened, not just whether it was right. All 10 held-out verdicts were right, and I still had the reason wrong on four cases.

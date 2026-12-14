# FRICTIONAL.md — JS5: The Gate, the Register, and the Supervised Run

Tushar Patel · INFO 7375 · Fall 2026  
Written December 10, 2026

## December 8 — I changed two rules that would have made the review harder

My first approval rules would have deferred any posting that said nothing about sponsorship and rejected evidence older than 24 hours. The review made the cost of those choices clear: I could end up with nothing to review, or have to run another fetch just to see the same jobs. I decided to allow sponsorship-silent postings with a **“Sponsorship unknown—verify manually before applying”** label. I also dropped the data-age cutoff and kept the observation dates visible. The approval itself still expires after 30 minutes. (`ee1a32ae`)

## December 8 — My labels caught a problem in the checker too

I expected G5 to miss the seven Notion postings that required work authorization without employer sponsorship. It missed all seven, and the separate check found the restriction in each one. G1 had already rejected them on role, so I used C09 and C10 to see whether sponsorship alone could stop a packet.

What surprised me was that the separate check also got two examples wrong. It split the positive control after `U.S.` and treated “BIN sponsorship” and `Visa` as an immigration question. I kept the original labels and results, then asked Claude Code to fix both problems. The recovery matched all 50 supplementary rows, including the BIN example. I had already seen those rows and used them to guide the fix, so I count that as a development-set result. (`7983e94b`, `0973fc26`)

## December 8 — I changed Claude’s shortlist and location rule

I dropped Stripe `8243617` from the live proposal because it was already a useful example of weak keyword scoring. I also dropped Notion `85947779…` after finding that the evidence did not support the PostgreSQL requirement claim. I replaced them with Stripe `8128744` and Notion `e32799d2…`, both explicitly new-grad roles.

I also rejected the location rule Claude Code used for `7292520`. Its listing mentions US locations, but its only office is tagged `Canada Locations`. I wanted the gate to show me both fields and escalate. I accepted the missing-office fixture allowing through because the listing itself named US cities and the other checks passed. (`a95cb2c1`, `0973fc26`)

## December 8 — The scores needed an explanation

I carried a bad summary into `APPROVAL.md`: I said all 20 gone postings had failed G1 or G2. Two had actually passed those gates and failed G3. I corrected that in the amendment. Both later reached the status check on real saved 404s, and both still had eligibility failures. I reported those results separately.

The C21 scorer also counted the file from the first use against the replay. I kept the original **15/16** score. The targeted rerun showed that the replay wrote nothing and left the existing file untouched. The optional sweep had three runner errors from reused case IDs. I kept those errors in the record because the targeted recovery already answered my question. (`7983e94b`, `a95cb2c1`, `0973fc26`)

## December 9 — I copied the wrong hash from my own review screen

The terminal asked for the full proposal fingerprint. I copied `f724adeb…`, the Stripe source hash, while the proposal fingerprint was `da676ddd…`. The gate recorded `LATER`. I never gave a valid approval, and no shortlist was written.

That was the clearest usability problem I hit. The screen gave me several long hashes, and I grabbed the wrong one. I would prefer to type `APPROVE` and have the program record the full fingerprint of the packet it just showed me. I left the actual `LATER` event in the evidence. (`5259c166`)

## December 9–10 — I narrowed what I would trust

I pushed back when Claude treated the earlier grading feedback as a rule that I had to hand-write every document. The assignment allowed Claude’s help with disclosure. I accepted help with drafting and review, and I made the decisions about the scope, recovery, and what I would trust.

The follow-up audit gave me a concrete reason to choose **Narrow**. The gate let the known keyword weakness `8243617` through. The 955-posting sweep had a 98.5% skip rate, but the earlier JS3 filter accounted for 940 of the 941 skips. That result supports using the gate for a narrow manual review. I would still check role fit and sponsorship before relying on a shortlist entry. (`bf8ea78d`)

Claude chat helped review options, Claude Code built and ran the checks.

## What I accepted, modified and rejected from Claude

| | What | Record |
|---|---|---|
| Rejected | Claude chat's rule that I hand-write every document | 2026-12-09 chat |
| Rejected | Claude Code's live picks 8243617 and 85947779… | a95cb2c1 |
| Rejected | Claude Code's location exception; 7292520 now escalates | a95cb2c1, 0973fc26 |
| Modified | Claude chat's point that silence would mean zero allows: I allowed silence with a label and dropped the 24-hour limit | ee1a32ae |
| Accepted | Recovery choices R1–R4 with named limits; a fresh Claude Code session as reviewer; the proposed verdicts and Narrow | RECOVERY-REVIEW.md, bf8ea78d |
| Accepted without checking | Claude chat's summary that all 20 gone postings failed G1/G2 (wrong; corrected) | a95cb2c1 |

## Still unresolved

- No live approval or write ran; my one attempt recorded LATER.
- The gate has no keyword-only or fit check; 8243617 got through.
- The sponsorship check's 50/50 is on rows I used to guide the fix, so there is no held-out estimate.
- Neither G5 nor the check recognizes citizenship wording.
- The attention budget resets with each new session ID.

## Traceability

Suites: js5-phase-b (55 passed), recovery (85), post-review (97), and my own run on 2026-12-10 (evidence/test-runs/tushar-suite-2026-12-10.txt). Prompts: Claude chat prompts from 2026-12-08 to 12-10, not saved as files.
> Drafted by Claude Code on 2026-12-09; reviewed and accepted by Tushar Patel on 2026-12-10.

# AUDIT-NOTE.md: JS5

## Predictions

Drafted by Claude Code on 2026-12-09, **before** any reviewer has looked. The reviewer is a code-and-docs reviewer; which one was still Tushar's choice when this was written. Displayed model label and date (filled in 2026-12-10): Claude Opus 5.5 (`claude-opus-5-5`), 2026-12-09; see Findings. Each prediction names a file and could turn out wrong. "Expect" is the drafter's guess about whether the finding will be genuine. Tushar's own judgment goes under "My verdicts".

These predictions were drafted by Claude Code and approved by me before the review; I did not write my own. The reviewer was a fresh Claude Code session of the same model, not blind (see Gap #5).

| # | Predicted finding | File | Reason | Expect |
|---|---|---|---|---|
| P1 | **A new session ID resets the attention budget.** The "unchanged proposal not shown again" rule and the 2-packet / 20-minute limits are per `--session` value. Typing a new ID (e.g. `review-2026-12-09b`) would show `da676ddd…` again with a fresh 20 minutes. | `agent/gate/attention.py` (`Session.__init__`, `check_can_show`); [APPROVAL.md §6](APPROVAL.md#6-my-attention-budget) | The session is keyed only by a caller-chosen string. APPROVAL.md never defines what a session is (a day? one sitting?), so the code cannot enforce it. | Genuine |
| P2 | **The prompt invites copying the wrong 64-hex value.** The screen prints the persona, build, filter, normalizer and gate hashes, a text sha256 per posting and the output hashes before the fingerprint line. The live entry was the Stripe source hash. | `agent/gate/prompt.py` (`render`); [evidence/live-run/LIVE-RUN.md](evidence/live-run/LIVE-RUN.md#what-f724adeb-is) | The exact-match rule failed safe (recorded later). The cost lands on the review budget and the human, not on safety. | Genuine (usability); not a safety defect |
| P3 | **Seam: the data boundary says live records stay in ignored `out/`, but `evidence/live-run/` holds full copies outside it, and committing is a publish the action map leaves to me.** | [REGISTER.md](REGISTER.md#data) "New live approval records" row vs `evidence/live-run/` and [packet/03-action-surface-map.md](packet/03-action-surface-map.md) | Two documents that each look fine alone disagree. The register's own rule says "only a redacted excerpt in shared evidence". | Genuine until REGISTER.md is amended or the folder is excluded |
| P4 | **"Every gate command blocks sockets" is broader than the code.** `_block_network()` runs only in `python -m agent.gate`. The evaluation and recovery entry points do not call it. | `agent/gate/__main__.py`, `agent/gate/evaluate.py` `main`, `agent/gate/recovery.py` `main`; [BUILD-NOTES item 18](BUILD-NOTES.md#choices-where-the-contracts-are-silent) | Those runs read local files only, so no network was used. But the stated control did not apply to the runs that produced the evidence. | Genuine (wording); low risk |
| P5 | **The "independent" check shares the normalizer and the author with G5.** | `checks/sponsorship_check.py` line 36 imports `agent.postings` (the frozen normalizer, which BUILD-NOTES says uses `agent/text.py`); [BUILD-NOTES item 4](BUILD-NOTES.md#choices-where-the-contracts-are-silent) | A normalizer bug would hit both the same way. Both were written by Claude Code. The frozen labels are the only check by a different hand. | Already disclosed. Expect the reviewer to raise it; judge whether the disclosure is enough |
| P6 | **The recovery scores are on the rows used to make the fix.** 10/10 and 50/50 come from a development set. The G5 200-character, single-sentence window and the `U.S.` uppercase split are untested beyond it. | `agent/filter.py` (G5), `checks/sponsorship_check.py`; [RECOVERY-REVIEW.md](RECOVERY-REVIEW.md#not-checked-for-sign-off) | No held-out sponsorship text exists in JS5. | Genuine; already in Not checked |
| P7 | **The output field `status.value: "live"` reads as a current claim.** The file opens with the dated-snapshot sentence, but each posting carries `"value": "live"` with a 2026-12-04 time. | `agent/gate/proposal.py` (output fields); `output_text` in the live packet; [APPROVAL.md §1](APPROVAL.md#evidence-dates-and-approval-expiry) | APPROVAL.md says "I cannot call those observations current". A reader skimming one row could miss the date. | Possibly a false positive: the time sits next to the value. Tushar to judge |
| P8 | **All five live picks were evaluation fixtures, and some were altered in other cases.** 6042172 is C01 and also C12 (Toronto text inserted) and C24. 8128744 is C16, C07 (synthetic 404) and the missing-office fixture. ca74504a is C04 and C20. 297b4ece is C13 and C23. e32799d2 is C14. | `evaluation/manifest.json`; [RECOVERY-REVIEW.md](RECOVERY-REVIEW.md#not-checked-for-sign-off) | The allows in the fixtures were chosen with the live picks in view, so they are not independent evidence for the live packet. | Genuine; partly disclosed (RECOVERY-REVIEW lists only the allow cases) |

## Findings

**Reviewer:** a fresh Claude Code session (displayed model: Claude Opus 5.5, `claude-opus-5-5`). Run on 2026-12-09, read-only, after the predictions above were committed (`90f7d1f2`). It was told not to read this file's Predictions section until it had finished. Its 17 findings, with file, line, evidence and severity, are in **[evidence/review/REVIEW-2026-12-09.md](evidence/review/REVIEW-2026-12-09.md)**: 2 high, 9 medium, 6 low. The findings are model output.

## My verdicts

Claude chat proposed the genuine/false-positive verdicts and the Narrow decision on 2026-12-09; I reviewed and confirmed each.

| Finding | Reviewer severity | My verdict | Action taken (2026-12-09) |
|---|---|---|---|
| F01 No keyword-only case; 8243617 scored a correct allow | high | Genuine | Ran 8243617 and 8089353 post-freeze: **the gate was fooled by a keyword-only posting** (8243617 allow) ([post-review §1](evidence/post-review/RESULTS.md#1-f01-keyword-only-postings-through-the-gate)). Premortem row added. A reason for Narrow |
| F02 Required human-owned deliverables missing or blank | high | **False positive (timing)** | The review ran before the due date (2026-12-13) and before I had written them. Written by me, 2026-12-10: FRICTIONAL.md and the sign-off signature. Drafted by Claude Code from my statements and accepted by me, 2026-12-10: the Gap Account entries, the transfer reflection and the final DECISION.md wording |
| F03 The failure was observed before the check was written | medium | Genuine | Timeline added to [CONTROLLED-FAILURE.md](evidence/controlled-failure/CONTROLLED-FAILURE.md#post-review-note-2026-12-09-after-review-2026-12-09-f03-and-f16); CLAIM-EVIDENCE row 9 |
| F04 Check independent in code, not in ground truth, fix or comparison | medium | Genuine | CLAIM-EVIDENCE row 31 and SIGNOFF "Not checked" list the shared label source, the joint fix, the "agree" rule and the citizenship gap. No code changed |
| F05 Tamper, mismatch, URL-scope and execute-path expiry untested | medium | Genuine | 12 tests added, 12 pass, no code changed ([post-review §3](evidence/post-review/RESULTS.md#3-f05-new-tests-for-unexercised-gate-paths)) |
| F06 Claim graph said REGISTER.md was unchanged; second orphan | medium | Genuine | CLAIM-EVIDENCE corrected; the "recon" sentence removed from REGISTER.md |
| F07 Approval and authorship claims had no record | medium | Genuine | SOURCES.md now states what I wrote and what I reviewed, and when; CLAIM-EVIDENCE row 21 rescoped. Files I had not approved kept their draft banners until 2026-12-10, when I reviewed them and replaced each banner with a dated acceptance line |
| F08 REGISTER.md contradicted itself on the live records | medium | Genuine | REGISTER.md row and Changelog corrected: personal, published by my choice, no home paths |
| F09 Labels not "by the real policy" | medium | Genuine | Labels mapped to the brief's "Privacy and boundaries" and the course AI policy; I state that no university policy was consulted |
| F10 Skip rate constructed; the real proposal skipped 0/5 | medium | Genuine | All 955 live day-2 postings assessed: 941/955 skipped, 940 of those by the JS3 filter ([post-review §2](evidence/post-review/RESULTS.md#2-f10-every-live-posting-in-js4-day-2-memory-v3)) |
| F11 Brief recovery review; the full rerun never completed | medium | **Partly genuine** | The 24 cases were rerun in a fresh workspace with fresh IDs: 24/24, 0 errors ([post-review §4](evidence/post-review/RESULTS.md#4-f11-all-24-controlled-cases-fresh-workspace-fresh-ids)). RECOVERY-REVIEW.md is unchanged |
| F12 Deferral not shown as a stop-and-ask | low | **Partly false positive** | REGISTER.md "stop and ask" now points to C11/C12 and 7292520 as well as 7981587 |
| F13 Attention budget is per session ID and counts wall-clock time | low | Genuine | No code change; stays in SIGNOFF "Not checked" |
| F14 Stale and contradictory packet statements; one false link pass | low | Genuine | Fixed in packet 02–10, FRICTIONAL-FACTS and DECISION; the link check was re-run ([packet/LINK-CHECK.md](packet/LINK-CHECK.md)) |
| F15 Sign-off "How" in the wrong categories | low | Genuine | SIGNOFF.md "How" rewritten |
| F16 Low-risk prediction | low | Genuine | Note added to CONTROLLED-FAILURE.md |
| F17 Live launch commands not recorded | low | Genuine | [LIVE-RUN.md, Commands](evidence/live-run/LIVE-RUN.md#commands): reconstructed from the packet; I pasted `propose` and `review` together in my Terminal |

## Gap Account

The reviewer was a Claude Code session reading files on my machine. It could check the code, re-run the tests and compare documents with git. These things are out of its reach:

1. **What I saw and intended at the terminal.** The decision record shows the screen as rendered and the exact text entered (`APPROVE f724adeb…`). It cannot show what I was looking at, whether I meant to approve, or how the Stripe source-file hash got into the line. My account: I meant to approve; I copied the wrong 64-hex value (the Stripe source hash) from the screen.
2. **Whether I read the packet.** The session records 466 s between the packet being shown and my entry. Elapsed time is not reading. Whether I checked the five rows, the dates and the sponsorship labels is not in any file. My account: I read the packet before deciding.
3. **The employers' real policy.** Every allowed posting is silent on sponsorship, and the evidence is dated 2026-12-04. Whether Stripe or Notion would sponsor Cole for these roles today can only come from the employer. The never-list forbids the agent from asking.
4. **Which ideas came from me and which from Claude.** Claude chat reviewed my APPROVAL.md drafts and the amendment, and wrote the Claude Code prompts. No transcript is in the repository, so the reviewer cannot verify this split. My account:
   - **Mine:** allowing sponsorship-silent postings with a label; no fixed data-age limit; freezing the labels; the recovery decisions; rejecting the location exception; the live picks; and switching to documents drafted by Claude Code.
   - **Claude chat:** the review points on my drafts, all the Claude Code prompts, the verdict proposals and the Narrow suggestion.
   - **Claude Code:** the audit predictions, all the code and the document drafts.
5. **A blind reading.** Before reading the predictions, the reviewer had already seen the topics of P1, P3, P4, P5 and P8 in other documents. It is also the same kind of model that drafted most of the record. What a blind reviewer, or a human reviewer, would find is outside this review.

## Prediction scorecard

| Prediction | Result |
|---|---|
| P1 New session ID resets the attention budget | Confirmed (F13) |
| P2 The prompt invites copying the wrong 64-hex value | Missed |
| P3 Live records vs the data boundary and the action map | Confirmed (F08) |
| P4 Socket block broader in the docs than in the code | Partly (F14: leftover wording only) |
| P5 The check shares the normalizer and author with G5 | Confirmed, and extended (F04) |
| P6 Recovery scores are on the development rows | Partly (F04, inside another finding) |
| P7 `status.value: "live"` reads as a current claim | Missed |
| P8 All five live picks were evaluation fixtures | Partly (F10, inside another finding) |

The reviewer read P1, P3, P4, P5 and P8 non-blind, so those confirmations are weaker. Not predicted: F01, F03, F05, F06, F07, F09, F10, F11, F12 and F14–F17. F02 I judge a false positive.

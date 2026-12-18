# Frictional

The student's entries, in their own words, each placed as they sent it, with the time it was received. Claude Code adds only the headings and the notes in italics, and writes no entry. Claude Code's own work is recorded in the commits, the evidence logs and `approvals/APPROVALS.md`.

## Entry 1

*Received on 2026-12-13. The first paragraph and the last line came at 13:21:43 EST, as section 4 of the student's answers to the Sunday tasks. The second paragraph came by 14:16 EST and replaces the one first sent with it, which gave details from the student's résumé; that paragraph stays on the student's machine. By 15:23 EST the student replaced the second paragraph's first sentence, which read “I gave Alex 24 months of full-time experience and a 12-month co-op.”, and asked for the two sources in the last line to be made clickable. Claude Code added the links: the November film's appendix, section 4 (the nine boards), at commit `74da159c`, and JS5's filter log of 11 December (30 of 1,547 kept, 28 of them Anthropic's) at commit `41098bdf`.*

I asked to bring the November film back into the discussion when we were deciding which boards to use. It already named nine, so I’d keep that list. The 11 December run also showed why the number of boards alone doesn’t tell me much. The filter kept 30 out of 1,547 postings, and 28 came from Anthropic. I still need to see how many genuinely unseen postings pass the full filter before I use the fallback.

I asked for a fictional background for Alex. The profile uses 24 months of full-time experience and a 12-month co-op. The first case I want to check is a posting that asks for three years. If it asks for full-time experience, Alex falls a year short. If it explicitly counts relevant co-op work, Alex meets the minimum. I’ll check that wording before I decide how to label the role.

[November film appendix](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/74da159cf3f157d6f205bc64d2b01b55ce7ad5fd/fall-2026/suketh-p/final-project-film-2/APPENDIX.md#4-data) · [11 December filter results](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/41098bdfd5a5b753fa2d41f9b0010b7e46e67e6f/fall-2026/suketh-p/js5-gate-register-run/evidence/filter/2026-12-11-screen-live-1-v0.2.txt)

## Entry 2. The quote was right, but the decision was wrong

*Received by 18:35:36 EST on 2026-12-17, with entries 3 to 5, in one message. The student introduced them: “These are drafts based on the recorded decisions and results. The dates distinguish when the work happened from when the entry was written.”*

Written 17 December about 13–14 December.

I agreed to move the five-year production ML requirement under “Nice to have”. Rule 3 already covered “Preferred qualifications”, so the original heading would have skipped the failure I wanted to see. In cf-1, Fine Print found the exact quote, treated it as mandatory and ruled Alex out. The frozen CF1 label said “worth a look”.

I accepted the fix after checking both outcomes. The same planted reply under “Nice to have” was flagged and Alex stayed in. Under “Minimum qualifications”, the same five years still ruled Alex out. That control mattered because I wanted to fix how the system read the heading without weakening a genuine minimum. CF1 was an assisted label. The experiment tells me how the code handles this planted mistake. Its frequency in live readings is still open.

Record in eval/controlled-failure/README.md and commits 2cbaf6ce, 04a5928e, 56840d58 and 21763988.

## Entry 3. I froze the prompt and kept the failed result

*Received in the same message as entry 2.*

Written 17 December about 14–15 December.

With fp-1, Fine Print agreed on 13 of 18 scored development rows and incorrectly cleared three postings against the reference labels. I approved the prompt change and the code check for requirements marked preferred without the wording in Rule 3. With fp-2, agreement went up to 16 of 18. The bar was 17, so I asked for another fix.

I approved fp-3 because asking for a kind of experience is different from asking for an amount. A posting can ask for backend experience without specifying a number of years. After fp-3 reached 17 of 18 on development, I froze it. On the held-out run, it got 17 of 19 against the assisted labels, one short of the bar. L01 and L53 both went to a person. I kept that result as a fail. Sending a difficult case to a person can be the right operational choice and still count as a miss under the scoring rule I set.

Record in eval/PROMPT-LOG.md, eval/REPORT.md and commits 428c76e9, 948c7d9b and 216d4e85.

## Entry 4. I withdrew L01 and kept the receipt

*Received in the same message as entry 2.*

Written 17 December about the 15 and 17 December gate sessions.

On 15 December, a separate assistant chose verdicts and ran the gate in a writable copy with my name as the approver argument. Those receipts showed what the software accepted. I excluded that batch from my human approval record.

On 17 December, I chose the 14 verdicts and ran the page commands in my terminal. I had sent the verdicts before the new pages were created. That timing matters because a matching fingerprint confirms the page attached to the submitted verdict, while what I read needs its own account. I approved L01 and later withdrew it. The posting asked for an immediate start, and Alex could start on 15 January. The open-status check answered whether the job was open. It gave me no basis to assume the employer could wait. I kept the original receipt and recorded the withdrawal against the working shortlist, which went from nine to eight.

Record in approvals/APPROVALS.md under L2, eval/LIMITS.md point 11 and shortlist/README.md under Audit correction.

## Entry 5. The evidence behind replay also creates a release problem

*Received in the same message as entry 2.*

Written 17 December.

The saved posting text and replies let me reproduce the decisions without another live model call. I decided to keep full posting text out of the public release, including copies inside the labelling page and saved prompts. That decision affects the README because replay currently rebuilds its inputs from those files.

I’m keeping the internal reconstruction and the public release decision separate. The older public commits still carry the captured material, and I need to settle how that history is handled before approving another push. This is also a documentation change. The public README has to say exactly which checks a grader can run with the files they receive.

Record in packet/data-boundary.md under Retention and deletion, SOURCES.md §4 and the review’s finding 2.

## Entry 6. What my labels measure

*Received by 13:31 EST on 2026-12-18, with entries 7 and 8, in one message.*

Written 18 December 2026 about 14–17 December.

I asked a separate desktop assistant to fill the 60 reference labels and CF1 using my contract and Alex’s background. The files were committed before the first model call in 8d8d0366 and bfbf4076. During the audit, I found that the report still referred to rows “the student labelled”. I accepted the wording fix in f1056d9f. The regression test_the_report_does_not_say_who_labelled_the_rows checks that the old attribution stays out of new reports. The 17 out of 19 result measures agreement with the assisted labels. Independent human validation remains open.

## Entry 7. I changed the demo credit

*Received in the same message as entry 6.*

Written 18 December 2026.

I chose Kokoro am_eric, the same synthesised voice I used for the film. The first card draft said “Narration written by” followed by my name. I asked to change both cards to credit Fine Print under my name and state that a synthesised voice reads the narration. The approved cut in cdc24285 runs 3:19. In the gate segment, test_fingerprint_differs shows the rejection of a mismatched fingerprint, and the saved receipts show my four accepted decisions. The disclosure and the terminal evidence are both visible in the recording.

## Entry 8. I tried the README from a fresh clone

*Received in the same message as entry 6.*

Written 18 December 2026.

With my classmate’s account still pending, I cloned 5712b865 from GitHub and ran the checks myself. All 454 tests passed. The public simulation reproduced three decisions, and the replay with the local bundle reproduced all 30 held-out decisions. test_the_replay_gives_the_same_decisions_with_no_model_call covers the public replay behaviour. I asked to narrow the summary because my log covered four of the six README checks. That wording is in d0a3b05a. The replay also reproduced the expected FAIL of 17 out of 19, with 18 needed.

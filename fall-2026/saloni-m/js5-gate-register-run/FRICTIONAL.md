# FRICTIONAL — Job-Search Agent 5

Written by me, in my own words. Dated entries, connected to commits, files and tests.
(This page holds only the course's entry prompts. No wording below them is Claude's.)

Entry prompts: date and what I was working on · I tried / expected · what happened · what I did ·
what Claude or another person contributed (accepted / changed / rejected) · what I understand now /
still do not · evidence (commit, file, test) and next step.

---


## December 13, 2026 — 7:32 PM ET: Escalating an uncertain sponsorship question

1. What I was working on: I was reviewing a proposal that included the Anthropic Fellows Program posting.
2. I tried / expected: I wanted to determine whether the posting was a realistic opportunity for Priya, including whether its sponsorship policy was compatible with her F-1 OPT situation.
3. What happened: The posting described sponsorship as being considered on a case-by-case basis. That did not establish whether the employer could sponsor someone in Priya's circumstances.
4. What I did: I escalated the posting instead of approving it or treating the unclear policy as a positive signal.
5. What Claude or another person contributed: Claude helped surface and organize the posting information. I made the escalation decision myself.
6. What I understand now, and what I still don't: I understand that an unclear sponsorship statement is not confirmation of sponsorship. I still need an authoritative answer about whether this specific opportunity can accommodate Priya's work authorization.
7. Evidence and next step: The escalation record is `out/approvals/P-20261213T151540Z-live2-1--escalate--20261214T003235Z.json`. The next step would be clarification from an international-student advisor and the employer.

## December 13, 2026 — 7:43 PM ET: Correcting the basis for evaluating fit

1. What I was working on: I was reviewing the proposed job shortlist and the reasons for retaining or rejecting postings.
2. I tried / expected: I wanted to use the available job descriptions and requirements to identify roles that genuinely matched Priya's experience.
3. What happened: Claude flagged that some of the review material relied on third-party mirror sites and that the fit assessment was being framed against my own professional background rather than Priya's candidate profile.
4. What I did: I asked for the assessment to be grounded in Priya's actual experience and criteria. I also revised the refusal wording to make clear that the decision concerned Priya's job-search criteria.
5. What Claude or another person contributed: Claude flagged the source-quality and candidate-profile issues and helped review the postings. I changed the framing, asked for the assessment to be grounded in Priya's actual experience, and made the final decisions about which roles to retain.
6. What I understand now, and what I still don't: I understand that a role's title or general technical relevance is not enough. The candidate profile must be the reference point throughout the process. I still need to verify individual requirements and sponsorship policies from authoritative sources.
7. Evidence and next step: The two refusal records for `P-20261214T003444Z-after-escalation-clean-1` and audit-note §4b document the revised wording. The next step was to apply the same candidate-centered reasoning to subsequent batches.

## December 13, 2026 — 7:51 PM ET: Choosing a controlled shortlist instead of repeating the full batch

1. What I was working on: I was reviewing a second batch of eight postings after refusing the previous batch.
2. I tried / expected: I wanted to retain only the postings that had the strongest engineering overlap with Priya's experience, rather than continuing to review roles that were poor fits.
3. What happened: Four postings appeared worth reviewing further, while the others had specialized requirements, a customer-facing focus, or experience expectations that made them less suitable.
4. What I did: I refused the batch and chose Option B: re-propose only the four selected postings through the normal pipeline, with fresh checks and a new proposal fingerprint.
5. What Claude or another person contributed: Claude implemented the `--only` option, including the normal filtering, eligibility, liveness, fingerprint, and gate checks. I chose which four postings to retain.
6. What I understand now, and what I still don't: I understand that narrowing a shortlist should not mean bypassing the safeguards used for a new proposal. I still cannot know from an automated match alone whether a role is worth Priya's time.
7. Evidence and next step: The refusal is recorded in `P-20261214T004544Z-after-refusal-1--refuse--20261214T005108Z.json`. The implementation is documented in APPROVAL §10 G4 and commit `d197071a`. The next step was to review the new four-posting proposal.

## December 13, 2026 — 7:54–7:57 PM ET: Testing the approval against a controlled failure

1. What I was working on: I was reviewing the four-posting proposal and preparing for the controlled-failure exercise.
2. I tried / expected: I expected the ordinary export path might rely on the earlier approval and liveness records, while A9 would independently check whether the postings were still available before export.
3. What happened: The controlled failure simulated a 404 for one approved posting. The naive path would have treated all four as available, but A9 stopped the entire export.
4. What I did: I approved the four-posting proposal, wrote my prediction before the failure exercise, and then reviewed the result. I agreed with the all-or-nothing refusal rather than allowing the other three postings to be exported from the same batch.
5. What Claude or another person contributed: Claude implemented and ran the controlled-failure exercise and recorded its result. I wrote the prediction and judged whether the outcome matched what I expected.
6. What I understand now, and what I still don't: I understand why approval should not replace a fresh availability check at the moment of export. I also understand that the simulated failure demonstrates the behavior of this test, not that every possible real-world failure has been covered.
7. Evidence and next step: My prediction is tied to commit `183f5348`; the result is in `out/failure/casebook-P-20261214T005210Z-reviewed-four-1--approve--20261214T005419Z--20261214T005718Z.json` and CONTROLLED-FAILURE §2. The next step was to create a fresh recovery proposal for the three remaining OpenAI postings.

## December 13, 2026 — 8:08–8:30 PM ET: Reviewing the audit and fixing a missing safeguard

1. What I was working on: I was reviewing the audit findings and checking whether the documented safeguards matched the actual implementation.
2. I tried / expected: I wanted to predict the reviewer's concerns before seeing the review and then assess the findings against the evidence instead of accepting them automatically.
3. What happened: I committed three predictions before the review. The review returned 12 findings. I judged nine as requiring revision and three as findings to acknowledge. My prediction about duplicate refusal records was missed by the reviewer. During remediation, another gap emerged: the code did not enforce the documented rule that a refused proposal could not later be approved.
4. What I did: I reviewed the findings, requested corrections where the evidence supported them, acknowledged limitations where the findings were valid, and asked Claude to implement the refused-proposal safeguard with regression tests.
5. What Claude or another person contributed: Claude produced the review, implemented documentation corrections, and fixed the gate logic. I assessed the findings and asked for the additional enforcement fix rather than treating the documentation as proof that the code already enforced the rule.
6. What I understand now, and what I still don't: I understand that a documented rule is not sufficient unless the implementation enforces it and a test checks the behavior. I also understand that a separate review from the same model family is useful but does not eliminate correlated blind spots. I still cannot claim that every possible bypass or failure has been tested.
7. Evidence and next step: The predictions are in commit `3dde4497`; the review is `review/claude-review-20261214T010958Z.json`; my judgments are in audit-note §2–§3. The refused-proposal safeguard is G7, commit `de139613`, with regression tests in `TestRefusedStaysRefused`. The next step is to keep the implementation, evidence, and documentation synchronized.

## December 13, 2026 — 8:45 PM ET: Making the ownership decisions explicit

1. What I was working on: I was completing the owner decisions in the brief, APPROVAL §8, and REGISTER.
2. I tried / expected: I wanted to state clearly what I authorize the agent to do, what decisions remain mine, and which defaults I am accepting.
3. What happened: I kept all six configured defaults. I also recognized that I had not personally reviewed all 14 synthetic evaluation cases one by one, despite an earlier promise saying I would check each case before using the evaluation.
4. What I did: I wrote the owner statements and kept the defaults unchanged. For the synthetic cases, I stated honestly that I had not independently inspected every expected outcome rather than claiming that I had.
5. What Claude or another person contributed: Claude identified the mismatch between my earlier promise and my revised statement, and added a note explaining that the review had not been completed. I supplied the owner decisions and wording.
6. What I understand now, and what I still don't: I understand that ownership includes being honest about what I have and have not personally verified. Passing unit tests does not mean I have reviewed every evaluation case. I still need to decide what additional evaluation review is appropriate before relying on the agent more broadly.
7. Evidence and next step: The owner decisions are in APPROVAL §8 and REGISTER §2/§5, committed in `2e3d0383`. The next step is to retain human review of the shortlist and address the evaluation limitations before expanding the agent's use.

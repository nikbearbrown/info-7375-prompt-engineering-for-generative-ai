# Frictional

Arundhati K · INFO 7375 · Final Project. The experiences, decisions, and reflections in each entry are mine. I used ChatGPT for wording suggestions and help organizing some entries; I reviewed and finalized the text.
*(Header sentence: my text, pasted verbatim by Claude Code 2026-12-19, replacing "Every entry in my own words, written on the day, with a commit hash.")*
(Format: the course Frictional tool's `Label: value` lines.)

## Dated entry

*My entry, sent in chat 2026-12-19, before 19:23 EST (commit 9ac6300d) and pasted verbatim by Claude Code (format-only sample for an invented
library agent; Claude listed dated facts from my files).*

Date (mark retrospective entries): 2026-12-13 (retrospective, written 2026-12-19)

What I tried and expected: I started planning my final project around the hybrid approach I had already chosen. I wanted to build on my JS5 work rather than start everything from scratch. I also wanted to test whether the sponsor matcher could identify employers correctly without automatically treating every name match as reliable.

What happened / what I found difficult or checked: The difficult part was deciding how to evaluate the matcher fairly. I decided I could manually label five companies for the holdout instead of reusing the 25 companies from development. I also worked on defining five synthetic failure cases, D1–D5, and explaining what the project could and could not demonstrate.

What I did next: I wrote the project brief and defined the holdout and synthetic cases. I wanted the expected outcomes to be decided independently before using them to evaluate the matcher.

What Claude or another person contributed: I wrote the brief sections 1–7, selected the five holdout companies, and defined D1–D5 and the can/cannot-show paragraph. Claude Code created the packet skeleton and templates and copied my existing JS5 code and sponsor matcher without changing them.

What I understand now / still do not understand: I understand why the holdout companies need to stay separate from the development companies. I was still unsure how to handle employers with similar names or multiple possible legal entities, especially when the dataset did not provide enough information to confirm their relationship.

Evidence, commit, and next step: The work from this date was later included in commit `f7e979c2` on 2026-12-19. There was no commit on December 13. Next: finish the independent reference sheet and verify the expected outcomes before the evaluation.

## Dated entry

*My entry, sent in chat 2026-12-19, before 19:24 EST (commit 46ca8d22) and pasted verbatim by Claude Code (format-only sample for an invented
library agent; Claude listed facts from our 12-18 conversation).*

Date (mark retrospective entries): 2026-12-18 (retrospective, written 2026-12-19)

What I tried and expected: I restarted working on my final project and reviewed the remaining requirements. I wanted to make sure I addressed the earlier feedback before submitting. I also checked whether the stranger run was compulsory and learned that I needed someone outside my own development work to test the project.

What happened / what I found difficult or checked: A classmate from INFO 7375 agreed to do the independent run. I needed to understand exactly what they were expected to do, so I asked for the commands and steps they would follow. Since everyone was using a Mac, I also wanted to make sure the project would work with the older Python version available on macOS. I clarified that the independent run should happen only after I had pushed the complete project, rather than using my local folder.

What I did next: I reviewed the remaining steps, prepared the stranger-run instructions, and checked compatibility with Python 3.9.6. I kept the actual independent run for after the complete project was pushed.

What Claude or another person contributed: Claude helped prepare the stranger-run command summary and check compatibility with Python 3.9.6. My classmate agreed to perform the independent run. The decision to wait until the complete project was pushed before asking them to run it was mine.

What I understand now / still do not understand: I understand that an independent run should test the pushed project rather than my local working copy. I was still working out how to make the instructions simple enough for someone who had not worked on the project.

Evidence, commit, and next step: No commit was made on December 18. `STRANGER-RUN.md` was included later in commit `f7e979c2` on December 19. Next: push the complete project and arrange the independent run.

## Dated entry

*My entry, sent in chat 2026-12-19, before 19:21 EST (commit 7a15aff6) and pasted verbatim by Claude Code (Claude gave a format-only sample for an
invented library agent; no wording from it).*

Date (mark retrospective entries): 2026-12-19 (written same day)

What I tried and expected: I ran the sponsor matcher against my five frozen holdout companies. I expected two correct automatic matches, two cases sent to a person, one unknown result, and no wrong automatic matches. My confidence was 60%.

What happened / what I found difficult or checked: The result was one correct automatic match, one sent to a person, and three unknown. Apple Hospitality and Akamai were not found in the 80 Days dataset. Apple's candidate records were unrelated smaller companies, not Apple Inc. This showed me that I had assumed the dataset contained companies just because they were well known.

What I did next: I reviewed the controlled-failure tests separately. D1 and D2 returned `record found` when my independent reference sheet expected `needs a person`. I used those results to review the related-record rule and kept the frozen holdout unchanged.

What Claude or another person contributed: Claude Code helped with the test and code workflow and provided suggestions for organizing the results. I reviewed the evidence and chose the stricter related-record rule. 

What I understand now / still do not understand: I understand that `unknown` means the employer was not matched in the dataset; it does not mean the company does not sponsor international students. I also understand that the dataset only contains company names, so it cannot confirm parent-company relationships.

Evidence, commit, and next step: `evidence/eval/sponsor-eval-2026-12-19-scored.md` (`31db7cab`); recovery run `99085d7d`. Next: document the dataset limitations and keep the holdout separate from development tests.

## Dated entry

*My entry, sent in chat 2026-12-19, before 20:36 EST, and pasted verbatim by Claude Code (Claude gave a format-only sample for an
invented library agent and a table of dated commits from git log; no wording from it).*

Date (mark retrospective entries): 2026-12-19 (retrospective entry, written after the review and follow-up work)

What I tried and expected: After pushing the project, I used an independent reviewer to critique it. Before the review, I recorded my third prediction. I expected it to identify the related-record volume and small holdout limitations, and possibly question the order in which I prepared the evaluation evidence.

What happened / what I found difficult or checked: The reviewer reported eight findings, including two HIGH findings: forgeable approvals (#1) and the permission policy not being consulted by the execution path (#2). It also raised my concerns about the evaluation process (#4 and #6). I reproduced finding #2 using grep. The biggest surprise was that I had not predicted the approval-security and policy-enforcement issues.

What I did next: I chose to address finding #1 first. I asked for tests to fail before the change, then checked the signed-approval implementation and the passing tests afterwards. I documented the other findings rather than claiming they were fixed. I also updated the action map, audit note, sign-off, and Prediction 3 after the review.

What Claude or another person contributed: Claude Code helped run the review workflow, implement the approval-gate change, write tests, and update documentation. ChatGPT helped me compare my predictions with the reviewer findings and draft wording for the reflection. I chose which issue to fix, reproduced finding #2 myself, reviewed the findings, and made the final decisions.

What I understand now / still do not understand: I understand that having an approval step is not enough if the approval record can be forged, and that a permission policy is not effective unless the execution path actually checks it. I also understand that passing tests and a small holdout do not establish broad sponsor-matching accuracy. I still need to verify the remaining unresolved findings and see how the project works for another person.

Evidence, commit, and next step: Prediction 3 `f36683f6`; reviewer critique `evidence/review/critique-2026-12-19.md`; approval-gate change `41f008c1`; grep reproduction `2f26521c`; audit note `4b475c51`; sign-off `a2cd9bd7`; Prediction 3 after the run `05d1eb99`. Next: complete the stranger run, record the demo, and finish the submission.

## Dated entry

*My entry, sent in chat 2026-12-20, before 14:34 EST, and pasted verbatim by Claude Code (Claude gave a format sample
for an invented library agent and pointed out four slips in my first draft — attribution of checks, which "sync",
a pronoun, missing labels; no wording from it).*

### Date (mark retrospective entries):
2026-12-20

### What I tried and expected:
I wanted to complete the stranger run, record the final demo, and prepare the project for submission. I expected the classmate's independent run to confirm that the project worked outside my own environment.

### What happened / what I found difficult or checked:
My classmate cloned the pushed project on his own Mac and got the same 104 passing tests and evaluation results.

I recorded the demo twice before settling on the final version. I also noticed a screen-and-voice synchronization problem. Claude Code helped fix it. There was also a separate Git merge involving 112 new commits, which I reviewed as part of the final sync.

### What I did next:
I requested a title card for the demo and changed the synthetic voice to `af_heart`. I kept the synthetic voice and disclosed that it was a synthetic reading of my own script.

I reviewed the README structure and decided not to include the long "how it was made" section. I preferred to keep the README focused on the project, its evidence, and how to navigate the packet.

### What Claude or another person contributed:
My classmate performed the independent clone and test run and shared his results.

Claude Code helped resolve the demo synchronization issue. It also checked the ZIP contents, checked for private keys and other sensitive files, and compared Git status and commit history. I reviewed the results rather than claiming those checks as my own manual work.

### What I understand now / still do not understand:
The stranger run gave me additional evidence that the project works in another environment. I also learned that final submission work needs the same care as the implementation: the recording, documentation, Git history, and packaged files all need to agree.

The assignment does not explicitly require us to use our own recorded voice. I wrote the demo script myself and used a synthetic voice to narrate the demo video.

### Evidence, commit, and next step:
Commits: `8107cb10` and `6a0c3ec1`.

The final demo is 4:54. The MP4 is included in the ZIP but not in GitHub. Claude Code checked the ZIP contents and README evidence, and I reviewed the results.

Next: finish the README and SOURCES.md updates, rebuild the ZIP, and update the Canvas submission with the new SHA-256 hash.

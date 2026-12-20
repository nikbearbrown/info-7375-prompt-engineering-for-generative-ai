# Frictional

Arundhati K · INFO 7375 · Final Project. Every entry in my own words, written on the day, with a commit hash.
(Format: the course Frictional tool's `Label: value` lines.)

## Dated entry

*My entry, sent in chat 2026-12-19 ~17:30 EST and pasted verbatim by Claude Code (format-only sample for an invented
library agent; Claude listed dated facts from my files).*

Date (mark retrospective entries): 2026-12-13 (retrospective, written 2026-12-19)

What I tried and expected: I started planning my final project around the hybrid approach I had already chosen. I wanted to build on my JS5 work rather than start everything from scratch. I also wanted to test whether the sponsor matcher could identify employers correctly without automatically treating every name match as reliable.

What happened / what I found difficult or checked: The difficult part was deciding how to evaluate the matcher fairly. I decided I could manually label five companies for the holdout instead of reusing the 25 companies from development. I also worked on defining five synthetic failure cases, D1–D5, and explaining what the project could and could not demonstrate.

What I did next: I wrote the project brief and defined the holdout and synthetic cases. I wanted the expected outcomes to be decided independently before using them to evaluate the matcher.

What Claude or another person contributed: I wrote the brief sections 1–7, selected the five holdout companies, and defined D1–D5 and the can/cannot-show paragraph. Claude Code created the packet skeleton and templates and copied my existing JS5 code and sponsor matcher without changing them.

What I understand now / still do not understand: I understand why the holdout companies need to stay separate from the development companies. I was still unsure how to handle employers with similar names or multiple possible legal entities, especially when the dataset did not provide enough information to confirm their relationship.

Evidence, commit, and next step: The work from this date was later included in commit `f7e979c2` on 2026-12-19. There was no commit on December 13. Next: finish the independent reference sheet and verify the expected outcomes before the evaluation.

## Dated entry

*My entry, sent in chat 2026-12-19 ~17:10 EST and pasted verbatim by Claude Code (Claude gave a format-only sample for an
invented library agent; no wording from it).*

Date (mark retrospective entries): 2026-12-19 (written same day)

What I tried and expected: I ran the sponsor matcher against my five frozen holdout companies. I expected two correct automatic matches, two cases sent to a person, one unknown result, and no wrong automatic matches. My confidence was 60%.

What happened / what I found difficult or checked: The result was one correct automatic match, one sent to a person, and three unknown. Apple Hospitality and Akamai were not found in the 80 Days dataset. Apple's candidate records were unrelated smaller companies, not Apple Inc. This showed me that I had assumed the dataset contained companies just because they were well known.

What I did next: I reviewed the controlled-failure tests separately. D1 and D2 returned `record found` when my independent reference sheet expected `needs a person`. I used those results to review the related-record rule and kept the frozen holdout unchanged.

What Claude or another person contributed: Claude Code helped with the test and code workflow and provided suggestions for organizing the results. I reviewed the evidence and chose the stricter related-record rule. 

What I understand now / still do not understand: I understand that `unknown` means the employer was not matched in the dataset; it does not mean the company does not sponsor international students. I also understand that the dataset only contains company names, so it cannot confirm parent-company relationships.

Evidence, commit, and next step: `evidence/eval/sponsor-eval-2026-12-19-scored.md` (`31db7cab`); recovery run `99085d7d`. Next: document the dataset limitations and keep the holdout separate from development tests.

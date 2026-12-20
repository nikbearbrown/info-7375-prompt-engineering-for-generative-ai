# Frictional

Arundhati K · INFO 7375 · Final Project. Every entry in my own words, written on the day, with a commit hash.
(Format: the course Frictional tool's `Label: value` lines.)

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

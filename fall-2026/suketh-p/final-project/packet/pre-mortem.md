# Fine Print · the student's premortem

The student's failure prediction: section 6 of their answers to the Sunday tasks, received on 2026-12-13 at 13:21:43 EST, before any Phase 2 code existed. The words are the student's, curly quotes included, except for the two changes the student approved (below). Claude Code added only this header, the heading, and the link on "Original journal entry", which goes to the entry it names.

**Changes the student approved (Claude Code, 2026-12-13).**
- Point 2: "Under Preferred qualifications" became "Under Nice to have". Rule 3 says that a line under a heading with the word "preferred" can never rule Alex out, so under "Preferred qualifications" a build that follows rule 3 would not fail as predicted. The student's reply, received by 15:23 EST: "Yes. Change the heading to “Nice to have” and keep the five-year line as it is."
- Point 4: "Alex has 30 months" became "Alex has 24 months", for the made-up background in `persona/alex_background.json`. Approved with "Yes, change them", received by 14:06 EST.

The same reply sets the recovery: "Once we record the failure, add “nice to have” to rule 3 and rerun the same case." Point 1 keeps the prediction in the student's Frictional entry for the November film, logged on 2026-11-21 at 19:04 EST, before the first reader commit (`9dd1ef76`, 2026-11-24 17:59 EST).

## Failure prediction

1. Prediction. I’m keeping my 21 November prediction. Fine Print can copy a line about five years of experience word for word and still wrongly rule Alex out by reading it as a minimum. [Original journal entry](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/74da159cf3f157d6f205bc64d2b01b55ce7ad5fd/fall-2026/suketh-p/final-project-film-2/FRICTIONAL.md)
2. Trigger. I’ll use a labelled synthetic posting that otherwise fits Alex. Under Nice to have, it will say “5 years of production ML experience.” I’ll feed the reader a planted reply that quotes the line exactly and records it as required. The literal quote check should pass.
3. Independent check. Before seeing the reader’s verdict, I’ll read the full posting and record preferred and worth a look. I’ll compare that label with the reader’s interpretation. My label comes directly from the posting and its heading, so it can catch an error even when the quote check passes.
4. Fix I’ll accept. Replaying the same planted reply must leave the posting worth a look. As a control, I’ll move the identical line under Minimum qualifications. That version must rule Alex out because Alex has 24 months of full-time production ML experience. I’ll review the trace for both results.

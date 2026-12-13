# FRICTIONAL.md: Job-Search Agent 5

Deepak Kumaran T S · INFO 7375 · fall 2026

Entries are collected at each phase with AskUserQuestion, with the real time, and written verbatim from my answers. Where I picked an option Claude Code drafted, the entry says so.

## Entries

### Phase 0: setup and the JS4 import (2026-12-13, answers given at 15:15 ET)
Context, written by Claude Code from the record:
- Starter files: commit 4988f95.
- JS4 import of code, tests and the files its tests read: commit 8d93248 (201 files, cmp identical, 797 passed; see evidence/import/js4_import_0c.txt).
- Day-1 dataset and day-2 run import: commit 52c5396 (38 files; see evidence/import/js4_import_0d.txt).
- Fact-check fixes: commit 918d079.
- The Phase 0 decisions (same six boards; Madison not used; failure = a posting closed after approval) were chosen from options drafted by Claude Code.
- These four questions were asked three times. The first two rounds came back as bare topic hints, which the own-words rule does not accept.

- Tried or expected: "I expected the Phase 0 setup and JS4 import to complete smoothly, with the existing tests providing a clear indication that the project was ready for the next phase." (my words)
- Unexpected: "I realized that completing the setup was only one part of the process, and I still needed to understand the grading requirements, controlled failure selection, and decisions involved in moving forward." (my words)
- Accepted, changed or rejected from Claude: "Claude Code provided options for recording my Phase 0 experience, and I needed to distinguish between documenting an actual observation and including a statement that did not reflect something I personally experienced." (my words)
- Understand now: "I now understand that Frictional is intended to document my own reasoning, expectations, decisions, and learning throughout the project rather than simply summarize what the AI completed." (my words)

### Phase 1: APPROVAL, REGISTER and the failure prediction (2026-12-13, answers given at 15:43 ET)
Context, written by Claude Code from the record:
- Phase 1 evidence: commit 3f76a22.
- The documents were committed before any gate code: commit be66970.
- Every decision was chosen from options drafted by Claude Code.
- Each section's sentence is in my words.
- Three of my sentences were asked again because they conflicted with an earlier decision, a rule or a committed fact:
  - the expiry wording;
  - "never contacted without my explicit approval" against the Never rule;
  - the consent sentence against evidence/phase1/raw_email_count.txt.
- The prediction was confirmed with a status line saying its trigger evidence is not yet captured.

- Tried or expected: "I expected to define clear approval rules, data-handling restrictions, and safety boundaries before building the agent, and I wanted the controlled-failure prediction to test whether the system could detect a job posting that became unavailable after my initial approval." (my words)
- Unexpected: "I did not expect the policy pages to lack clear data labels, the search to find only two role mailboxes instead of recruiter email addresses, or the clearance-related posting to contain no role keyword; I also realized that three of my earlier statements needed to be asked again because they contained conflicting information." (my words)
- Accepted, changed or rejected from Claude: "I accepted Claude Code's proposed approval, registration, and safety boundaries, but I clarified the statements that contained conflicting information and kept the rule that sensitive authorization-related language must be escalated to a human rather than automatically accepted or rejected by the agent." (my words)
- Understand now: "I now understand that building a reliable job-search agent is not just about finding matching job postings; it also requires clear human approval, careful handling of personal information, up-to-date evidence, and strict safety rules so that the agent never makes unauthorized decisions on my behalf." (my words)

### Phase 2: building the gate (2026-12-13, answers given at 15:58 ET)
Context, written by Claude Code from the record:
- The gate interface spec, GATE_API.md, came before any gate code (530b4f2).
- My test: I described it in words, and Claude Code wrote the code, committed red (1774de8) before jobwatch/gate.py. I first chose to save it myself, then changed my mind.
- The gate and its tests: 52dbb42.
- The visa false positive: red 81e0860, green afe6335.
- The commands: 240b79c.
- The mutation check, rerun in 3db53e8: all 9 wrong versions caught. My test is among those that catch "old approval accepted after one posting changes" (evidence/mutants/mutation_check.txt).
- Claude Code wrote all the code, the other tests and the scripts.

- Tried or expected: "I expected to describe the behavior I wanted to test in plain language, then have Claude Code translate that description into a test before implementing the gate; I wanted the test to define the expected safety behavior rather than simply confirm that the code worked." (my words)
- Unexpected: "I did not expect the test to catch one of the nine incorrect versions, particularly the case where an old approval was accepted after a job posting changed. I also found it useful to see the visa fix test committed in a failing state first (81e0860) and then passing after the correction (afe6335). The email scan finding zero addresses in the derived files was another unexpected but reassuring result." (my words)
- Accepted, changed or rejected from Claude: "I accepted Claude Code's implementation of the gate, additional tests, and supporting scripts, but I did not rely on the generated code alone. I checked the behavior against my requirements, paid particular attention to stale approvals and visa-related validation, and kept the failing-to-passing test evidence as proof that the fixes addressed the issues. I accepted the implementation only after the relevant checks passed." (my words)
- Understand now: "I now understand that reliable automation requires more than writing code: tests must define the expected safety behavior first, approvals must become invalid when the underlying information changes, and every fix must be verified through repeatable checks rather than simply trusting that the implementation works." (my words)

### Phases 3 to 6: the day-3 run, the gate, the controlled failure, the audit, the decision and the TA reviews (2026-12-13, answers given at 17:14 ET)
Context, written by Claude Code from the record:
- This is one combined entry, not one per phase. Partway through Phase 3 I told Claude Code to stop asking questions continuously, so the four questions were asked once, at the end.
- Day-3 run: e7553a9. Proposal and lookups: 2a3c9c2. My approval: e5c2f71. Fingerprint demo: 85925c6. Evaluation: 6cb5e92. Controlled failure: cdead45 and ed87ef8.
- Audit: predictions 28f6a02, review 2fbf2b7, fixes 9f91651 to 5edc895. Decision: 5a60a6c.
- TA review 1: the gate fix, red 0e8628c then green 8b294ca; the real pre-action check d6f6edc.

- Tried or expected: "I expected the gate to catch unsupported assumptions before approval, the controlled failure to demonstrate whether the system could recognize and recover from a known failure, and the independent reviewer to identify gaps that were not visible from the documentation alone. I also expected the audit to distinguish what was actually verified from what was merely assumed." (my words)
- Unexpected: "I was surprised by how many gaps the reviewer identified despite the documentation appearing complete. The TA's finding that any approval made other proposals a fingerprint mismatch exposed a weakness in the approval process. I also did not expect the 21:02 gate run to reuse pre-approval lookups, or to have to provide my recovery answer again because the earlier response was insufficiently captured. These findings showed me that documented approval and successful execution are not the same as independently verified results." (my words)
  - Claude Code note: the recovery question was asked again because my first reason ("I would revise the recovery rather than accept it as-is") contradicted my verdict ("Accept"); see CONTROLLED_FAILURE.md, Reviewed by.
- Accepted, changed or rejected from Claude: "I accepted Claude's suggested narrow-use decision but provided my own explanations for the audit and transfer questions. I kept my approval reason verbatim where it accurately reflected my judgment. I withdrew the earlier recovery approval when the evidence was insufficient. I also changed my instructions to Claude Code to stop repeatedly asking questions and instead follow the agreed instructions, report results, and clearly identify anything requiring my decision." (my words)
  - Claude Code note: my answer ended with the text "AdAd optionsLearn more", which looks like web-page ad text pasted by accident. It is left out above. The exact text is in my private decision log.
- Understand now: "I now understand that a fingerprint-bound approval proves agreement with a specific version of a proposal, not that the implementation is correct, safe, or independently verified. A SEEDED failure demonstrates that the system can detect a deliberately introduced failure, but it does not prove that it can detect genuine failures in live conditions. I still do not have independent confirmation of individual Ashby postings, validation using my actual job-search preferences and locations, or confirmation that role-related mailboxes have been removed from Git history. These remain unresolved and require further verification." (my words)
  - Claude Code note: the role mailboxes are in git history; they are inside the committed raw board bodies (REGISTER.md, Errata).


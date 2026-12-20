# FRICTIONAL: Final Project (OPT Countdown v1.0)

Written by me, in my own words. Dated entries, connected to commits, files and tests.
(This page holds only the course's entry prompts. No wording below them is Claude's.)

Entry prompts: date and what I was working on · I tried / expected · what happened · what I did ·
what Claude or another person contributed (accepted / changed / rejected) · what I understand now /
still do not · evidence (commit, file, test) and next step.

---

## Frictional Log

### December 20, 2026 — 3:15 PM: Choosing Python

I chose Python for the project because it allowed me to build and test the agent workflow using a relatively small standard-library-based implementation. I wanted the focus to remain on the agent's decision process, tool boundaries, state, evaluation, and human approval rather than on framework setup.

### December 20, 2026 — Labels and review

The initial labels needed more scrutiny than I expected. I reviewed the CSV, checked postings, and corrected disagreements rather than treating the first draft as ground truth. This made me realize that evaluation quality depends as much on the quality and provenance of labels as on the agent's implementation.

### December 20, 2026 — PathAI availability check

The PathAI job pages exposed a mismatch between the earlier availability labels and what I could actually see in the browser. Clicking Apply Now allowed me to access the job descriptions. I corrected the development labels based on that direct check, which reinforced that an API response alone is not always sufficient evidence that a posting is closed or open.

### December 20, 2026 — Held-out evaluation

The held-out evaluation failed the required agreement thresholds. I had expected availability detection to be a weakness, but the result also exposed refusal-label disagreements. The fact that the labels were visible to Claude meant the evaluation was not fully blind. I decided that the FAIL and this limitation needed to remain visible rather than changing the result to make the project look better.

### December 20, 2026 — Controlled failure and gate refusal

I deliberately attempted to approve a proposal after disabling the experience rule. The independent check caught an I3 seniority violation and refused the approval. However, the refusal was not initially persisted in the audit log. The later fix added refusal logging and a regression test. My prediction about the refusal being recorded was wrong, which showed me why safeguards must be tested rather than assumed.

### December 20, 2026 — Reviewer findings

The reviewer identified weaknesses I had not anticipated, including shared dependencies in the checker, held-out isolation, label provenance, and the ability to delete the once-only ledger. This changed how I viewed the project: a successful implementation and a passing test suite do not automatically make its evidence or evaluation trustworthy.

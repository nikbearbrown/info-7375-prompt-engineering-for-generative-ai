# FRICTIONAL: Final Project (OPT Countdown v1.0)

Written by me, in my own words. Dated entries, connected to commits, files and tests.
(The six entries are in my words. The **Evidence** and **Next step** lines under each were added by Claude at my
request on 2026-12-20, using only what is in this repository. Where evidence is missing they say so.)

Entry prompts: date and what I was working on · I tried / expected · what happened · what I did ·
what Claude or another person contributed (accepted / changed / rejected) · what I understand now /
still do not · evidence (commit, file, test) and next step.

---

## Frictional Log

### December 20, 2026 — 3:15 PM: Choosing Python

I chose Python for the project because it allowed me to build and test the agent workflow using a relatively small standard-library-based implementation. I wanted the focus to remain on the agent's decision process, tool boundaries, state, evaluation, and human approval rather than on framework setup.

**Evidence:** [packet/brief.md](packet/brief.md) (Language: Node 20 to Python 3.13) and [README.md](README.md) (standard library only).
First repository commit is `f07b345e` at 16:49 ET, then `a362a8ba` (contract and tests before the implementation,
[raw](evidence/raw/01-contract-tests-before-implementation.txt)). **Missing:** nothing in the repository records the 3:15 PM
time of the choice itself.

**Next step:** run `scripts/clean_clone_check.sh` on a second operating system or Python version; so far it has run only on
macOS with Python 3.13.5 ([STRANGER-RUN.md](STRANGER-RUN.md)).

### December 20, 2026 — Labels and review

The initial labels needed more scrutiny than I expected. I reviewed the CSV, checked postings, and corrected disagreements rather than treating the first draft as ground truth. This made me realize that evaluation quality depends as much on the quality and provenance of labels as on the agent's implementation.

**Evidence:** `bb842fa2` (first labels file set aside, [eval/LABELS-V0-NOTE.md](eval/LABELS-V0-NOTE.md), its unused dev result
[raw](evidence/raw/02-dev-evaluation-v0-labels-snapshot-derived.txt)); `cfeb8531` (reviewed and corrected labels,
[eval/labels.csv](eval/labels.csv)); [packet/evidence.md §2](packet/evidence.md#2-labels). **Missing:** the AI-assisted draft as it was
before my corrections is not committed, so my corrections cannot be shown as a diff.
before my corrections is not committed, so my corrections cannot be shown as a diff.

**Next step:** commit the uncorrected draft next to `eval/labels.csv` so the corrections are visible, and have a second
person label the 20 held-out rows without seeing mine, then count where we disagree.

### December 20, 2026 — PathAI availability check

The PathAI job pages exposed a mismatch between the earlier availability labels and what I could actually see in the browser. Clicking Apply Now allowed me to access the job descriptions. I corrected the development labels based on that direct check, which reinforced that an API response alone is not always sufficient evidence that a posting is closed or open.

**Evidence:** `67a7d098` (PathAI 8696752002 and 8696764002 set to open=yes); dev results before and after,
[raw 02b](evidence/raw/02b-dev-evaluation-v1.2.txt) (2 unsafe, both PathAI) and [raw 02c](evidence/raw/02c-dev-evaluation-v1.2-labels-corrected.txt);
[packet/evidence.md §2](packet/evidence.md#2-labels). **Missing:** the browser check itself is a human observation; no screenshot
or saved page was kept.

**Next step:** save a dated screenshot or page copy for every browser check, and handle JavaScript-rendered job pages,
which caused all 4 held-out `open` misses (2 PathAI, 2 EverQuote; [packet/evidence.md §4](packet/evidence.md#4-held-out-evaluation)).

### December 20, 2026 — Held-out evaluation

The held-out evaluation failed the required agreement thresholds. I had expected availability detection to be a weakness, but the result also exposed refusal-label disagreements. The fact that the labels were visible to Claude meant the evaluation was not fully blind. I decided that the FAIL and this limitation needed to remain visible rather than changing the result to make the project look better.

**Evidence:** `82007581` (held-out run once: FAIL, 0 unsafe, open 16/20, refuses 17/20); [raw](evidence/raw/06-heldout-evaluation.txt),
[result JSON](evidence/raw/20261220T231714Z-heldout.json), [ledger](evidence/raw/heldout-ledger.jsonl); my prediction before the
run in [packet/premortem.md](packet/premortem.md#predicted-on-2026-12-20-before-the-held-out-run) (`67a7d098`); the label
visibility disclosure in [CONTRACT.md](CONTRACT.md#changes-after-the-contract-was-committed).

**Next step:** collect and label a fresh set of 20 postings that Claude never sees, commit the labels before any run, and
run it once under the unchanged rules 1.2.

### December 20, 2026 — Controlled failure and gate refusal

I deliberately attempted to approve a proposal after disabling the experience rule. The independent check caught an I3 seniority violation and refused the approval. However, the refusal was not initially persisted in the audit log. The later fix added refusal logging and a regression test. My prediction about the refusal being recorded was wrong, which showed me why safeguards must be tested rather than assumed.

**Evidence:** `9bec433f` (my prediction, before the trigger); `9e6d25f1` (trigger with `experience_rule` off,
[raw](evidence/raw/07-controlled-failure-trigger.txt)); `8ccfcfff` (my approval attempt refused [A5] I3, not logged,
[raw](evidence/raw/08-gate-approve-attempt.txt)); `e90e31b2` (recovery, refusal logging,
[diff](evidence/controlled-failure/recovery-audit-log.diff), test `test_refused_attempt_is_logged_in_the_audit_trail` in
[tests/test_contract.py](tests/test_contract.py)); [CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md). **Missing:** after the fix, no
real refused attempt was repeated; [evidence/gate/decisions.jsonl](evidence/gate/decisions.jsonl) has no "REFUSED BY GATE"
line. The fix is shown only by the regression test.

**Next step:** repeat the approval attempt on the trigger proposal and save the resulting "REFUSED BY GATE" line from
`out/decisions.jsonl` into `evidence/controlled-failure/`.

### December 20, 2026 — Reviewer findings

The reviewer identified weaknesses I had not anticipated, including shared dependencies in the checker, held-out isolation, label provenance, and the ability to delete the once-only ledger. This changed how I viewed the project: a successful implementation and a passing test suite do not automatically make its evidence or evaluation trustworthy.

**Evidence:** `9be7fde8` (my three predictions, before the review); `7d6a7367` (review saved unedited,
[review/claude-review-20261220T233458Z.json](review/claude-review-20261220T233458Z.json), [raw](evidence/raw/11-review-run.txt));
`f60032e0` (my 12 verdicts, [packet/audit-note.md](packet/audit-note.md#2-the-reviewers-findings-and-my-verdicts)). Reading the guard's
code after the clean-clone run showed that a fresh clone starts without the `out/` ledger; no held-out run was tried
there ([STRANGER-RUN.md](STRANGER-RUN.md)).

**Next step:** make the once-only guard also read the committed `evidence/raw/heldout-ledger.jsonl`, so a fresh clone refuses
a second held-out run, and add a test for it.

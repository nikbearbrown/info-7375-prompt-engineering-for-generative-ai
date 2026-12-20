# Audit note

*Packet document 9 of 10 (Chapter 15). The structure and the review method were drafted by Claude Code on 2026-12-19. **My predictions, my verdict on each finding and the Gap Account are mine.** My predictions are written and committed before the review runs: [review/run_review.py](../review/run_review.py) refuses to run until this file holds them, withholds this file from the reviewer, and stops if any prediction sentence appears in the reviewer's copy.*

## 1. Predictions, before the review

### My audit predictions

**P1.** Which part of the project do I expect the reviewer to judge weakest, and why?

**My prediction:** I expect the reviewer to identify the evaluation and authorization classification as the weakest parts of my project. Although the agent agreed with all 10 development labels, it agreed with only 21 of 30 held-out labels. The authorization rewording results were even weaker, with only 3 of 10 held-out variants handled correctly after development tuning. This suggests that the rules are too dependent on specific wording and do not reliably recognize equivalent authorization restrictions. I also expect concerns about the evaluation sample because none of the new development or held-out postings was labeled keep, making it impossible to measure misses on new data.

**P2.** Which claim in the README or the packet do I expect the reviewer to challenge?

**My prediction:** I expect the reviewer to challenge how strongly the project claims that the agent can identify suitable jobs and protect against incorrect decisions. The README reports strong development results, including 10 of 10 agreement and 53 of 53 JS5 regression agreement, but the held-out results are considerably weaker. I expect the reviewer to question whether the evaluation provides enough evidence of general reliability, especially since the held-out sample is deliberately enriched and contains no keep labels. The reviewer may also challenge the strength of the human-gate safety claims because GAP15 remains untested and the project has not completed a supervised live run against the current boards.

**P3.** How many findings do I expect, and how many of them will I judge genuine?

**My prediction:** I expect approximately 5–8 findings from the independent reviewer. I anticipate that around 4–6 will identify genuine weaknesses or limitations, particularly in authorization detection, evaluation coverage, suitability judgments involving implied seniority, and the difference between offline tests and live behavior. I expect some findings may be documentation concerns or false positives caused by the reviewer having read-only access and incomplete runtime context. I will judge each finding using its specific evidence rather than accepting or rejecting it simply because the reviewer reported it.

**P4.** What do I expect the reviewer will not be able to check with read-only access?

**My prediction:** I expect the reviewer to verify code structure, documented requirements, saved test results, commit history and recorded evidence, but not independently confirm every runtime behavior. With read-only access, the reviewer cannot operate the live approval gate, reproduce the controlled failure through an interactive browser, submit new decisions, or confirm how the system behaves against current live job boards. The reviewer also cannot independently verify my personal judgment when labeling postings, reviewing the restored card or deciding whether a result is acceptable. The reviewer can inspect the evidence of these actions, but that is different from observing or performing them independently.

## 2. The review method

One fresh Claude Code session, run once, reviews a read-only copy of the committed work. The method is JS5's, adapted ([run_review.py](../review/run_review.py)):

- **The copy** holds only committed files, each checked against its git blob: the brief, my JS1–JS5 folders and this folder. It leaves out this note, FRICTIONAL.md and the runner, and lists them in the copy's `WITHHELD.md`.
- **The session** runs with read-only tools only (Read, Grep, Glob), no MCP servers, no CLAUDE.md, skills or hooks, no saved session, a budget cap and an explicit model.
- **The prompt** is [independent-review-prompt.md](../review/independent-review-prompt.md). It asks for findings with severity, location and evidence; the brief's requirements found met; and what could not be checked.
- **Saved:** the response, byte for byte, and its metadata (model, cost, files read and the independence checks) in [review/](../review/). The raw session log stays in git-ignored `review/local-only/`.

The review ran once, on 2026-12-19 (§3).


## 3. The findings and my verdicts

The independent review ran once on 2026-12-19 using Claude Opus 5.5, with Read, Grep and Glob only, over a separate copy of 737 committed files. It completed successfully, cost $4.23 against a $10 cap, and passed the recorded independence checks.

The original findings are preserved unchanged in [independent-review-2026-12-19.response.md](../review/independent-review-2026-12-19.response.md), with the execution metadata in [independent-review-2026-12-19.meta.json](../review/independent-review-2026-12-19.meta.json).

The reviewer reported 11 findings. I reviewed them against the project's implementation, saved evaluation results, contract and known limitations.

**My verdicts:** 8 genuine, 2 partially genuine and 1 false positive. These are my judgments of the findings, not changes to the reviewer's original report.

### F1. Required deliverables are missing or incomplete

**Reviewer severity:** High

**Location:** `STRANGER-RUN.md` (missing); `packet/data-boundary.md:24`; `packet/transfer-reflection.md:17–21`; `SIGNOFF.md:70–76`.

**My verdict: GENUINE.**

The reviewer correctly identified incomplete submission requirements. The stranger run and demonstration were not completed at the time of the audit. The transfer reflection and sign-off also contain sections reserved for my final decisions.

These are outstanding deliverables, not failures of the implemented agent, but they still matter for meeting the assignment requirements.

**Action:** Complete the stranger run, final reflection, sign-off and narrated demonstration before submission. Preserve the evidence and distinguish completed work from unfinished work.

### F2. README and packet documentation contradict completed work

**Reviewer severity:** High

**Location:** `README.md:16–18, 57–60, 113–114, 141, 180`; `packet/artifact.md:23`; `packet/gates.md:14`; `packet/data-boundary.md:30,33`; `packet/evidence.md:11`; `SIGNOFF.md:44–53`.

**My verdict: GENUINE.**

Several statements describe earlier project states even though later commits and saved records show that the work was completed. For example, the README says the controlled failure was not triggered and the rewording tool had not run, while the repository contains their results.

The sparse-clone explanation also needs clarification because some tests depend on the historical JS2–JS5 folders and are skipped when those folders are absent.

The privacy-check documentation and the sign-off's list of unchecked items are not fully aligned.

**Action:** Update README.md and the affected packet documents to distinguish dated historical statements from the current state. Include completed evaluations, the controlled failure, D5 judgment and independent review. Correct the sparse-clone explanation and missing evidence references. Do not rewrite historical predictions or change evaluation results.

### F3. Held-out evaluation measures less than the documentation suggests

**Reviewer severity:** Medium

**Location:** `evaluation/EVALUATION-DESIGN.md:107,164`; `README.md:113`; `evaluation/results/heldout.json`; held-out labels.

**My verdict: FALSE POSITIVE.**

I do not agree that the documented evaluation limitations amount to an undisclosed or misleading claim.

The project already states that the held-out sample was deliberately enriched using earlier JS5 outcomes and does not represent the natural distribution of job-board postings. The README and evaluation evidence disclose that the agent agreed with 21 of 30 held-out labels, that no new development or held-out posting was labeled keep, and that misses on new data therefore could not be measured.

The project also discloses that the initial labels involved AI assistance and that I personally reviewed and finalized the labels. The evaluation measures agreement with those finalized labels, not independent ground truth.

The reviewer's observations about the sample composition and the seven needs_advice labels are valid facts. However, I reject the broader implication that the project presents this evaluation as a representative or independent measurement of overall performance.

**Action:** Retain the existing evaluation results and limitations. No post-held-out tuning or relabeling. I may improve explanatory wording for clarity, but I do not accept F3 as a new methodological defect established by the audit.

### F4. The independent checker confirms a changed file but relies on the gate log for the refusal

**Reviewer severity:** Medium

**Location:** `independent_check.py:116,128,171`; `packet/pre-mortem.md:52`.

**My verdict: GENUINE.**

The independent checker compares the raw posting file against the hash stored in the review card. Its exit status establishes whether the raw evidence matches the card, but it does not independently prove every property of the gate's decision.

The checker reads refusal events from the gate log. It also checks that shortlist files remain unchanged, although the controlled-failure scenario began with no shortlist file. The check does not independently verify the absence of every possible decision record.

The experiment still demonstrates that a changed posting was detected, the approval was refused with `card_changed`, and the original file was restored. The limitation concerns the strength and independence of the verification evidence.

**Action:** Describe the checker as independent evidence-integrity verification, with the refusal supported by the gate log and browser observation. Avoid claiming that the checker independently proves the complete gate behavior. Additional independent assertions may be added without altering the original experiment records.

### F5. The records cannot prove whether the submitter was human

**Reviewer severity:** Medium

**Location:** `gate.py:238,346–349,366`; `tests/test_agent.py:289`; `simulated/logs/gate-log.jsonl`.

**My verdict: GENUINE.**

The review page checks the request Host, Origin and session token, and the gate checks the submitted approver name. These controls restrict how decisions are submitted, but they do not authenticate a real human identity.

The controlled-failure approval was submitted through headless Chrome by Claude Code at my instruction. Its refused gate-log entry used my approver name. That demonstrates why an approver field alone cannot establish who operated the browser.

The final recovery decision was submitted by me through the review page, but the record itself cannot independently prove that fact.

**Action:** State explicitly that this is a local human-review workflow, not an identity-authentication system. Preserve the distinction between a decision associated with an approver name and proof of the actual submitter. Do not claim stronger guarantees than the implementation provides.

### F6. Important test evidence was printed rather than saved

**Reviewer severity:** Medium

**Location:** `packet/evidence.md`; `README.md:157`; test and planted-wrong-version results.

**My verdict: GENUINE.**

Several important checks were observed in the terminal but were not saved as committed output artifacts. These include the full automated test suite, planted wrong-version tests, strict reuse checks and some browser verification.

The 107 planted wrong versions were caught during the earlier full run. After the authorization display fix, the eight wrong versions targeting `pages.py` were checked again, but the complete set of 107 was not rerun. The project documentation must distinguish these runs.

The sparse-clone result of 205 tests run and eight skipped was also printed rather than preserved as a standalone result file.

**Action:** Save reproducible evidence for important final checks where practical. Record commands, dates, versions, counts and limitations. Do not imply that the complete wrong-version suite was rerun after every subsequent change.

### F7. The filesystem portion of the permission policy is not enforced

**Reviewer severity:** Medium/Low

**Location:** `policy.py:61–124`; `CONTRACT.md:139–148`; references to policy enforcement.

**My verdict: PARTIALLY GENUINE.**

The reviewer correctly found that the `Policy` class is not instantiated by the running agent. Therefore, any filesystem controls defined only in that class cannot be claimed as runtime-enforced through that class.

However, this does not mean that the agent has no enforced permission boundaries. Its network requests are restricted by the implemented request path, including the allow-listed board hosts, HTTPS-only access, bounded retries and refusal of disallowed network behavior.

The finding is valid for the unused filesystem-policy component, but too broad if interpreted as a failure of the entire permission model.

**Action:** Verify and document which restrictions are enforced in the actual runtime path. Either connect the filesystem policy to the relevant operations or narrow the documentation to accurately describe the implemented controls. Do not claim that an unused policy object provides runtime protection.

### F8. Deliberate failure cases are weaker than reported

**Reviewer severity:** Low/Medium

**Location:** `evaluation/EVALUATION-DESIGN.md:126`; `evaluation/evaluate.py:212–216`; `evaluation/results/failure-cases-20261218T070659Z.json`; `evaluation/d5-evidence.md`.

**My verdict: GENUINE.**

The D5 cases correctly produced skip outcomes with recorded reasons and evidence. However, my review found that H16 and H17 did not fully explain why AI-related keyword overlap was insufficient. H18 did not demonstrate the keyword-only condition because the rules found no matching topics or skills.

I previously recorded D5 as partially satisfied. Under the complete pre-registered D5 criterion, the case is not fully met. The partial judgment describes the successful subconditions, not a full pass.

The reviewer also correctly identified that part of D2 uses saved historical liveness outcomes rather than executing the complete current agent path. The saved deliberate-failure report predates the later authorization-pattern tuning.

**Action:** Report D1–D4 as meeting their saved checks, but distinguish the limits of D2 and the incomplete D5 criterion. Keep the historical report unchanged. Do not present D5 as a fully successful deliberate failure.

### F9. The rule-of-three bound for misses uses an unhelpful denominator

**Reviewer severity:** Low/Medium

**Location:** `evaluation/evaluate.py:269–271`; `evaluation/results/heldout.json`, including the S1 and overall miss-rate displays.

**My verdict: GENUINE.**

The held-out results contain no postings labeled keep. Consequently, the evaluation does not provide an empirical measurement of missed relevant postings on new data.

A zero-miss count divided by all 30 cases, with a rule-of-three upper bound, can suggest a degree of confidence that the sample does not support for false negatives among genuinely relevant postings.

The reported counts may be arithmetically consistent with the program's definitions, but they do not provide a meaningful estimate of the probability that a genuinely relevant job is missed.

**Action:** Clarify that recall and false-negative rates on the new held-out sample are not measurable because the sample has zero keep labels. Preserve the original held-out results as historical evidence. If a separate corrected presentation or analysis is added, label it clearly rather than overwriting the one-time result.

### F10. GAP15 testability and the sign-off description

**Reviewer severity:** Low

**Location:** `gate.py:409`; `wrong_versions.py:352–355`; `SIGNOFF.md:50`.

**My verdict: PARTIALLY GENUINE.**

The reviewer correctly identified a documentation error. The current gate code executes the second conditions check at the moment of adding. The skipped check appears in the planted GAP15 wrong version, not in the actual implementation.

The reviewer also suggested that a controlled clock change could make the planted defect observable. This is a plausible test design, but it was not implemented or demonstrated in the independent review.

Therefore, the sign-off wording is incorrect, while the claim that GAP15 is definitely testable remains a hypothesis requiring an actual test.

**Action:** Correct SIGNOFF.md to say that the real code performs the second check, while the planted version removes it and the existing tests do not detect that removal. Consider the proposed clock-based regression test without describing it as successful before it has been implemented and run.

### F11. The 14-request budget cannot be reached with the current retry configuration

**Reviewer severity:** Low

**Location:** `agent.py:55–57,146–148`.

**My verdict: GENUINE.**

The agent supports two job boards and permits at most three attempts per board. That gives a maximum of six listing requests in the current configuration, below the separate 14-request global budget.

The global cap is still a defensive limit, but it does not provide an additional reachable stop condition for the current two-board configuration.

**Action:** Document the distinction between the configured global request cap and the maximum number of requests currently possible. I do not consider this a reason to expand the agent's scope or add unnecessary requests.

### My overall assessment

The independent audit found genuine documentation, evidence-quality and implementation-boundary issues. It also highlighted limitations already present in the evaluation.

I accepted eight findings as genuine, two as partially genuine and rejected one as a false positive.

The highest-priority corrections are completing the missing submission deliverables, updating outdated documentation, accurately reporting the evaluation limits, and distinguishing demonstrated safety checks from claims based on logs or code inspection.

I will preserve the original independent review, the committed pre-review predictions, the held-out evaluation results and the controlled-failure evidence. Corrections after this review will be separately recorded rather than presented as if they existed before the audit.

## 4. Failed cases

Recorded before the review, from the evidence ([evidence.md](evidence.md)):

- **The held-out evaluation, S1:** 0 of 8 agree. The agent proposed all eight; I labeled six needs_advice and two drop (B-19, B-29, the two wrong keeps). Its reason for each was "experience unknown: no mandatory year count".
- **B-28:** labeled needs_advice and skipped by the JS3 rules ("no matching role"), so it never reached my review.
- **My held-out rewording variants:** 3 of 10 agree after the tuning (RH01–RH04, RH06, RH07 and RH09 still wrong). The tuning fitted the development wording.
- **What the sample cannot show:** no held-out or new development posting is labeled keep, so misses on new data were not measured. The held-out sample is enriched, so its counts describe this sample, not the boards.
- **GAP15**, the one known gap that no test catches ([wrong_versions.py](../wrong_versions.py)): the second check of every condition at the moment of adding is skipped. It cannot matter today, because adding runs in the same request right after the checks.
  *Correction, 2026-12-19, after the review (F10): that sentence describes the planted wrong version, not the real code, which does run the second check (`gate.py`, `_add`). Since the audit, a test that simulates a delayed add catches the planted version, now WV108.*


## 5. Gap Account

The independent reviewer had read-only access to a separate copy of committed files. It could inspect code, documents, tests, saved results and historical evidence. It could not execute the project, submit decisions, access the live boards or observe me using the system.

This created a real boundary between what the review could establish directly and what it could only infer from recorded evidence.

### What the reviewer could not independently verify

**1. Runtime behavior and real browser interaction**

The reviewer could inspect the gate's implementation and the controlled-failure records, but it could not interact with the review page or repeat the browser submission. It therefore could not independently reproduce the `card_changed` refusal or my later `needs_advice` recovery decision.

Those events are supported by the saved gate log, decision record, browser observation and independent file-integrity check.

**2. Live operation against the current job boards**

The review could inspect the network restrictions, retry rules and offline fixtures, but it could not confirm how the agent responds to the current Anthropic and OpenAI endpoints.

No supervised live run had been completed at the time of the audit. Saved historical postings and synthetic fixtures do not establish present-day availability or behavior.

**3. The actual execution of earlier tests**

The reviewer could read test implementations, saved reports and documentation of terminal results. It could not rerun the automated tests, planted wrong versions, strict reuse check or sparse-clone procedure.

It could also not independently establish the complete history of which checks ran before or after each code change. Some results were printed rather than committed.

**4. My human judgments and authorship**

The reviewer could read the finalized evaluation labels and their recorded explanations, but it could not independently determine how I evaluated each posting or distinguish my reasoning from earlier AI assistance solely from the labels.

The same limitation applies to my contract decisions, D5 judgment, recovery decision and final sign-off. The records describe these actions, but the reviewer cannot establish my personal involvement from the files alone.

**5. The full provenance and chronology of the project**

The review copy intentionally excluded `.git`, so the reviewer could not independently check every commit-order claim, including the prediction-before-review ordering, held-out sealing before tuning, and subsequent unsealing.

The audit runner checked that the files copied matched their committed Git blobs and that my audit predictions were withheld. Those isolation checks are separate evidence, not actions independently performed by the reviewer.

**6. The independent review's withheld materials**

The review method withheld `packet/audit-note.md`, `FRICTIONAL.md` and `review/run_review.py`.

This protected the independence of the reviewer by preventing access to my predictions and work log, but it also meant that the reviewer could not evaluate those documents directly.

The reviewer could not compare my P1–P4 predictions against its findings, or verify some historical disclosures recorded only in FRICTIONAL.md.

**7. Security properties outside the tested threat model**

The reviewer could inspect the request-validation code and identify limitations such as typed-name approval and the unused filesystem-policy class.

It could not prove resistance to every local attacker, authenticate the human operator, or establish that all possible filesystem operations were contained.

The project is a local approval workflow with defined safeguards, not a general-purpose authenticated multi-user security system.

**8. Evaluation performance beyond the observed sample**

The reviewer could inspect the sample design and calculate agreement from saved records. It could not establish representative performance on the complete distribution of current postings.

In particular, no new held-out posting was labeled keep, so the reviewer could not derive a meaningful false-negative rate for relevant new jobs. The authorization rewording failures also demonstrate that the tested variants do not support a claim of reliable performance on unseen wording.

### What the independent audit did establish

The reviewer inspected 737 committed files with read-only tools and reported 11 findings, with source locations and explanations.

The saved metadata records 47 Read calls, 22 Grep calls and four Glob calls, with no tool errors, no MCP servers and no accesses outside the isolated copy. The session cost $4.23 and completed successfully.

The review provided an additional perspective on the implementation and documentation, but it was not a substitute for executing the system, testing live behavior or making the human decisions required by the project.

### What I will do about these gaps

I will address problems that are practical and important before submission, including inaccurate status statements, incomplete deliverables, missing evidence references and misleading descriptions of what the tests demonstrate.

I will retain clearly documented limitations that cannot be resolved responsibly within the project scope, especially human identity authentication, unknown live-board behavior, evaluation sample coverage and the boundaries of the independent checker.

I will not use the independent review to revise sealed labels, retune authorization rules against held-out examples, rerun the one-time held-out evaluation or change my pre-review predictions.

**My conclusion:** The audit adds useful evidence, but its findings must be read alongside the contract, runtime checks, historical results and my own recorded judgments. Read-only review can identify inconsistencies and plausible defects. It cannot, by itself, prove that every runtime safeguard works or that the agent performs reliably on unseen jobs.

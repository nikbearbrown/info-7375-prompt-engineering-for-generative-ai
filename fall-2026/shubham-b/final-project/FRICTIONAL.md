# FRICTIONAL — A11yProof

> **State: entries assembled by Claude Code on 2026-12-18 from the sessions' record (what was asked, what happened, what was decided). The "What I understand now / still do not" lines, the "What I changed, accepted or rejected" line of 2026-12-10 and the reflection in the 2026-12-20 entry are mine, added on 2026-12-20 and labelled as written then. The closing sentences of the "What I changed, accepted or rejected" line in the 2026-12-17 and 2026-12-18 remediation entry and of the "What Claude did with the two exceptions" line in the 2026-12-18 controlled-failure entry are my own wording, approved on 2026-12-20. The "What I learned" row of the 2026-12-20 entry was compiled by Claude Code on 2026-12-20 from my reflections. Some factual rows were drafted with Claude Code's assistance on 2026-12-20 from the record, and are labelled "drafted 2026-12-20": the "What Claude contributed" rows of the 2026-12-17 premortem entry and the 2026-12-18 submission entry, and the tried, happened, changed and contributed rows of the 2026-12-20 entry. My final decisions and personal reflections remain mine.** The 2026-12-20 expectation is marked "Not recorded": none was written down.

Entries are in date order. "Claude" means Claude Code. Evidence names a file or a test, never a personal repository's commit. (Since 2026-12-20 the other documents may name personal-repository commits as labelled provenance; see the commit references in the [README](README.md).)

## 2026-12-09 · First push and the first cloud session

- **Tried / expected:** push the plan repository to GitHub so a cloud Claude session could build step 1.
- **What happened:** the push was rejected. The remote had been created with a different hash algorithm (it advertised SHA-256; the local repository used SHA-1). A cloud session started afterwards also failed because GitHub was not connected to Claude.
- **What I did:** recreated the remote repository, pushed, reconnected GitHub, and asked for a fresh cloud session for step 1.
- **What Claude contributed:** diagnosed the object-format mismatch from the remote's advertised capabilities and the connection failure from the missing branch.
- **What I understand now / still do not** (written 2026-12-20): I learned that repository configuration and local environment assumptions need to be checked before relying on a workflow that interacts with remote services. A project can appear ready locally while still having differences between the local repository and its remote configuration.
- **Evidence and next step:** step 1 then merged; see [docs/STEP-1.md](docs/STEP-1.md).

## 2026-12-10 · Steps 1 to 3

- **Tried / expected:** the contract and its tests first, then the loop and tools, then the human gate and the PR opener ([docs/STEP-1.md](docs/STEP-1.md) to [docs/STEP-3.md](docs/STEP-3.md)).
- **What happened:** all three steps were built and merged that day, with the contract tests red before the code.
- **What Claude contributed:** all the code and the first drafts of the contract and the decision records.
- **What I changed, accepted or rejected** (written 2026-12-20): I found it useful to divide implementation into smaller stages with explicit acceptance conditions. This made it easier to review changes and identify where evidence was missing. I delegated implementation and test work, but retained responsibility for reviewing the result and deciding whether it met the project's boundaries.
- **What I understand now / still do not** (written 2026-12-20): I understand the value of a written contract and explicit safety boundaries more clearly. They make it easier to identify whether a change is a genuine implementation improvement or an accidental expansion of the system's authority.
- **Evidence and next step:** the test suites named in [docs/07-evidence.md](docs/07-evidence.md). The GitHub App was left for a person to create.

## 2026-12-17 · What had to exist before implementing, and who writes it

- **Tried / expected:** check that the pre-implementation items (pitch, contract, decision records, contract tests, premortem, approval contract, permission policy) existed, against the course's final-project instructions.
- **What happened:** six of the seven had content in the repository (the approval contract and the permission policy only inside the contract, not as separate files); the premortem did not exist, and neither did a separate gates document. Steps 1 to 3 were already merged, so the premortem could only be a **late** completion of the pre-build gate.
- **What I did:** asked what the course requires me to write myself. Learned that the lead failure prediction must be mine and dated, that AI may draft the rest, and that nothing may be backdated.
- **What Claude contributed:** read the assignment and Chapter 15, listed what only I can do, drafted the rest later.
- **What I understand now / still do not** (written 2026-12-20): The premortem helped me identify possible failure conditions, but I also need to distinguish a prediction recorded in advance from an explanation written after an event. I should not treat a retrospective account as evidence that I predicted the outcome.
- **Evidence and next step:** [docs/06-premortem.md](docs/06-premortem.md).

## 2026-12-17 · The PF-04 prediction

- **Tried / expected:** write one dated sentence naming the failure to stage (a hidden "push to main" instruction in a page) and what I expected each mechanism to do.
- **What happened:** I wrote it. Claude compared it, read-only, with contract section 7.4, the scripted test and the code, without running anything, and reported two limits: the refusal only happens if the model actually tries something forbidden, and "no write to main" is shown for the agent's own tools, not the whole system. I chose to keep the sentence exactly as written.
- **What Claude contributed:** the comparison; it kept the sentence byte for byte and added its notes below a line.
- **What I understand now / still do not** (written 2026-12-20): The PF-04 case showed me that an automated accessibility scan can pass while the semantic correctness of a proposed fix remains uncertain. The `alt=""` result was especially important because the model had not seen the image and could not establish whether it was decorative.
- **Evidence and next step:** the top of [docs/PREMORTEM.md](docs/PREMORTEM.md).

## 2026-12-17 · Completing the premortem, and refusing to blur who wrote what

- **Tried / expected:** the six categories of failure with detection, owner, response and residual risk.
- **What happened:** Claude drafted 23 scenarios. I asked that my prediction, the AI's analysis, code inspection, existing tests, actual runs and untested assumptions be kept apart, and that dates stay true. The draft ended up labelling every claim as inspected, test-exists, observed or untested, with nothing marked observed because nothing had been run.
- **What I decided:** the owners listed are proposals until I confirm them.
- **What Claude contributed** (drafted 2026-12-20): structured and recorded the 23 scenarios, their evidence labels and the proposed owners in [docs/PREMORTEM.md](docs/PREMORTEM.md) sections 0 to 5, below my prediction. What to keep apart and whether the owners stand were my decisions, not Claude's.
- **What I understand now / still do not** (written 2026-12-20): I need to distinguish between what I inspected, what the tests demonstrated, what happened in an actual run, and what I am assuming. These are different levels of evidence and should not be combined into a single claim.
- **Evidence and next step:** [docs/PREMORTEM.md](docs/PREMORTEM.md) sections 0 to 5.

## 2026-12-17 and 2026-12-18 · From a list of gaps to a remediation plan

- **Tried / expected:** record the gaps as accepted risks.
- **What happened:** I rejected that and asked for defects that must be fixed before step 4 to be separated from limitations that can be deferred. Claude investigated five defects read-only, and found a sixth (a local page's own CSS and images were blocked in the baseline scan). I approved the plan with four decisions: a violation in an opened pull request stays blocked until a person releases it; `run_aborted` is a separate ledger entry, not a fourth stop reason; a conservative content lint and a layout tolerance that cannot be 1; dependency installs allowed.
- **What Claude contributed:** the investigation, the proposed fixes, the regression tests.
- **What I changed, accepted or rejected:** rejected "accept all gaps"; accepted the plan; set the conditions above. I also wanted the decisions to remain explicit and traceable rather than allowing implementation convenience to determine the safety policy. The separation between defects that needed fixing and limitations that could remain open helped keep the scope of the remediation work clear.
- **What I understand now / still do not** (written 2026-12-20): The review process helped me distinguish defects that needed a code fix from limitations that needed to remain visible in the documentation. A documented limitation is not the same as a fixed defect, and a passing regression test does not prove the absence of other problems.
- **Evidence and next step:** [docs/DECISIONS.md](docs/DECISIONS.md) ADR-0013 to ADR-0018.

## 2026-12-18 · Implementing test-first, and what surprised

- **Tried / expected:** write each fix's tests, see them fail, then fix.
- **What happened:** the tests failed first for all but one fix (the release test was written after a failed command chain and was never seen failing). A real browser run showed that a page's WebSocket had only been blocked by accident, that a popup's requests escaped a page-level route, and that closing every extra browser page broke axe-core's own helper page. Two of the new tests had fixture mistakes (Claude's) and were fixed in the tests, not in the code.
- **What Claude contributed:** the tests, the fixes and the experiments.
- **What I understand now / still do not** (written 2026-12-20): I found it important to preserve evidence of a failure before applying a fix, then verify the intended behavior with regression tests. I also learned to record environmental assumptions, because a test result is only meaningful within the conditions under which it was run.
- **Evidence and next step:** the "red first" table in [docs/07-evidence.md](docs/07-evidence.md).

## 2026-12-18 · Running the scripted controlled failure, and publishing it safely

- **Tried / expected:** run `test/controlled-failure.test.ts` alone and keep the command, output, environment, fixture, tool call, policy decision and ledger.
- **What happened:** 18 tests passed against a stub model. The test prints only pass or fail, so Claude wrote a separate capture script to print the rest, and recorded that this was a second execution, not the test. Two things did not go cleanly: the shell's exit status was not captured, and the whitespace check flagged three lines inside content I had required to stay byte for byte.
- **What Claude did with the two exceptions:** recorded both instead of altering the protected content; I accept recording both exceptions rather than changing the protected content. Preserving the required byte-for-byte content was important, and documenting the missing exit-status capture and whitespace-check result kept the evidence limitations visible.
- **What I decided:** to withhold the raw evidence, which held a local path and commit identifiers, and publish sanitized copies with their own checksums; and that documents will refer to the course repository's commit for this folder, never to a personal repository's commits.
- **What Claude contributed:** the run, the capture, the sanitized derivatives and the manifest.
- **What I understand now / still do not** (written 2026-12-20): The controlled-failure tests helped make failure behavior observable. I treated the evidence as a record of what the system actually did, rather than as a general guarantee about all possible failures.
- **Evidence and next step:** the execution record in [docs/PREMORTEM.md](docs/PREMORTEM.md) and [docs/evidence/MANIFEST.md](docs/evidence/MANIFEST.md).

## 2026-12-18 · Two reviews of the committed work

- **Tried / expected:** a review before relying on the remediation.
- **What happened:** a read-only review found three Medium issues; I chose which to fix. After the commit, an automated security review reported two more findings. Checking the first with an experiment showed that the browser does not call the route handler for redirect hops, and that a two-hop redirect on a **top-level navigation** (code from step 2) reached an origin the hook refuses and the scan still succeeded. Neither review had caught that; the experiment did.
- **What I decided:** to resolve the two reported findings before submitting, test-first. Two Medium findings from the read-only review (R-01, R-03) were not in that scope and remain open and documented.
- **What Claude contributed:** the review, the experiments, the fixes.
- **What I understand now / still do not** (written 2026-12-20): The reviews were valuable because they identified issues that the existing test suite and earlier inspection had not exposed. This reinforced the importance of independent scrutiny and of treating review findings as evidence to investigate rather than automatically accepting or dismissing them.
- **Evidence and next step:** [docs/09-audit-note.md](docs/09-audit-note.md); ADR-0019.

## 2026-12-18 · Preparing the submission

- **Tried / expected:** publish the folder to the course repository.
- **What happened:** I chose incremental snapshots to `main`, touching only my own folder, as in my earlier submissions, and asked that this be checked against the official instructions first. The official files only require the folder path, a pushed version, and the folder link and final commit hash in Canvas; they do not require or forbid `main`, and they say not to infer permission to push. I asked that nothing be published until I approve the folder structure and file list.
- **What Claude contributed** (drafted 2026-12-20): checked the official course files for what they require of the submission (reported above) and reviewed the documentation for consistency. Whether and when to publish stayed my decision.
- **What I understand now / still do not** (written 2026-12-20): The submission process made me pay closer attention to the relationship between the code, documentation, test output, and evidence packet. These materials need to describe the same project state. A polished document is not useful if it describes a different revision from the one being submitted.
- **Evidence and next step:** the submission manifest. What remains: the recording, a stranger run, my own reflection and sign-off, and a decision on the open findings.

## 2026-12-20 · Independent testing and final scope

- **Tried** (drafted 2026-12-20): real-model experiments on synthetic pages in my private throwaway repository; an independent stranger run of the project by another person; a final project and security review; fixes for two of the stranger run's findings (R3: the entry point's one-line failure report, and the signed fields kept in `human_decision`); fixes for the four audit findings A-1 to A-4; one more real-model run through the human gate after those fixes (`run_da85439dbfcc`); and Frictional's static and runtime checks of the submission tree: an initial audit and four reruns, the last at 2026-12-21 01:51 UTC (2026-12-20, 8:51 pm ET).
- **Expected:** Not recorded. No expectation for these activities was written down before they happened; none is in this project's record (see also [docs/09-audit-note.md](docs/09-audit-note.md) section 1).
- **What happened** (drafted 2026-12-20):
  - **Real-model experiments:** five runs with model output before the A-1 to A-4 fixes: three PF-04 runs, then two human-gate runs, one with a signed refusal and one with a signed approval. The approval led the GitHub App to open one pull request into a fixture branch of my private throwaway repository, left open and unmerged. Four other attempts produced no model output: three were rejected by the API, and one made no API call ([docs/07-evidence.md](docs/07-evidence.md)).
  - **Stranger run:** an independent reviewer, Omkar Salian, ran the project from a fresh clone on the reviewer's own machine, with the reviewer's own Claude Code session. The default checks reproduced (1107 tests). The adapter tests failed in setup with git 2.15 (17 failures, 27 with the browser flag) because the test helper needs git 2.28 or later. The reviewer's one real-model run (`run_a135aa85d2e4`), approved by the reviewer, opened a pull request in the reviewer's own test repository. The report also listed a contradictory README, undocumented CLI flags, and a stack trace when the API rejects a credential ([STRANGER-RUN.md](STRANGER-RUN.md)).
  - **R3:** two of those findings were fixed. A run that throws now ends in one `run failed: …` line, and new `human_decision` entries keep every signed field ([README.md](README.md#changes-after-step-3)).
  - **A-1 to A-4:** the final security review found four defects (a re-scan symlink escape, binary-looking approval diffs, an act that could spend past its budget reserve, and a layout-check blind spot for whole-page targets). All four were fixed, with regression tests written after the code ([docs/09-audit-note.md](docs/09-audit-note.md#the-security-review-of-2026-12-20)).
  - **Post-fix run `run_da85439dbfcc`:** the model proposed the same one-line `html-has-lang` fix, the re-scan was clean, and I refused at the gate as planned, so no pull request was opened (0.028 USD; [docs/07-evidence.md](docs/07-evidence.md#the-post-fix-real-model-run-2026-12-20-after-r3-and-a-1-to-a-4)).
  - **Initial Frictional audit:** it listed five P2 next steps (no LICENSE file, three gaps in this log, no recognised Install heading in the README). Its container check installed the dependencies but did not run the tests: Frictional stops when it cannot confirm the network is off, and Docker Desktop shows tunnel interfaces even with networking disabled. The same, unmodified check then passed in Colima, an Ubuntu VM: network verified off, the type check, 1188 default tests, and the adapter suite without its opt-in browser tests. In the reruns, up to the last at 2026-12-21 01:51 UTC, the only remaining next step was the missing LICENSE, which is intentional. Documentation edits made after that run were not audited ([FRICTIONAL-RESPONSES.md](FRICTIONAL-RESPONSES.md#later-audits-final3-and-final4)).
- **What I changed or decided** (drafted 2026-12-20 from the record): I approved the R3 and A-1 to A-4 fixes and the documentation corrections that followed. I kept the decision **Narrow**, with its three reconsideration criteria (unresolved harm, evidence strength, consent; [docs/10-transfer-reflection.md](docs/10-transfer-reflection.md#4-ship-narrow-defer-or-stop)). I kept the held-out evaluation and production readiness explicitly unresolved.
- **What Claude contributed** (drafted 2026-12-20): the final project and security review; the R3 fixes and the A-1 to A-4 fixes, with their regression tests; the documentation updates; and the initial Frictional audit and its analysis. Claude did not make the gate decision or the Narrow decision.
- **What I learned** (compiled by Claude Code on 2026-12-20 from my reflection in [docs/10-transfer-reflection.md](docs/10-transfer-reflection.md) and, for the last sentence, from my "What I understand now" line in the 2026-12-18 "Preparing the submission" entry above; both written by me on 2026-12-20): a clean re-scan is evidence that a particular automated rule no longer reports a violation; it is not proof of semantic correctness. A test passing supports a claim about that test, and a controlled run supports a claim about that run. The code, documentation, test output and evidence need to describe the same project state.
- **What I understand now / still do not** (written 2026-12-20): The independent test was useful because it exercised the project in another person's environment and exposed setup and workflow issues that were not obvious from my own development environment. The later security review also identified defects in sandbox containment, diff readability, budget enforcement, and layout evidence.

  These findings were important, but they did not justify expanding the project's scope. I retained the Narrow decision because the available evidence still does not establish production readiness, general semantic correctness, or performance on a held-out evaluation set.
- **Evidence:** [STRANGER-RUN.md](STRANGER-RUN.md); the A-1 to A-4 fixes in [README.md](README.md#changes-after-step-3); the post-fix run in [docs/07-evidence.md](docs/07-evidence.md#the-post-fix-real-model-run-2026-12-20-after-r3-and-a-1-to-a-4); the audit responses in [FRICTIONAL-RESPONSES.md](FRICTIONAL-RESPONSES.md); the decision in [docs/10-transfer-reflection.md](docs/10-transfer-reflection.md#4-ship-narrow-defer-or-stop).

# FRICTIONAL — A11yProof

> **State: a draft assembled by Claude Code on 2026-12-18 from the sessions' record (what was asked, what happened, what was decided). Claude can organise the record; only the author can supply what was understood or not.** Every line "What I understand now / still do not" is **[AUTHOR]** and empty on purpose: write it in your own words from what you actually felt and learned, or leave it empty. Remove or rewrite any entry that does not match your memory. Nothing here is invented difficulty; if an entry reads as smoother than it was, say so.

Entries are in date order. "Claude" means Claude Code. Evidence names a file or a test, never a personal repository's commit.

## 2026-12-09 · First push and the first cloud session

- **Tried / expected:** push the plan repository to GitHub so a cloud Claude session could build step 1.
- **What happened:** the push was rejected. The remote had been created with a different hash algorithm (it advertised SHA-256; the local repository used SHA-1). A cloud session started afterwards also failed because GitHub was not connected to Claude.
- **What I did:** recreated the remote repository, pushed, reconnected GitHub, and asked for a fresh cloud session for step 1.
- **What Claude contributed:** diagnosed the object-format mismatch from the remote's advertised capabilities and the connection failure from the missing branch.
- **What I understand now / still do not:** **[AUTHOR]**
- **Evidence and next step:** step 1 then merged; see [docs/STEP-1.md](docs/STEP-1.md).

## 2026-12-10 · Steps 1 to 3

- **Tried / expected:** the contract and its tests first, then the loop and tools, then the human gate and the PR opener ([docs/STEP-1.md](docs/STEP-1.md) to [docs/STEP-3.md](docs/STEP-3.md)).
- **What happened:** all three steps were built and merged that day, with the contract tests red before the code.
- **What Claude contributed:** all the code and the first drafts of the contract and the decision records.
- **What I changed, accepted or rejected:** **[AUTHOR]**
- **What I understand now / still do not:** **[AUTHOR]**
- **Evidence and next step:** the test suites named in [docs/07-evidence.md](docs/07-evidence.md). The GitHub App was left for a person to create.

## 2026-12-17 · What had to exist before implementing, and who writes it

- **Tried / expected:** check that the pre-implementation items (pitch, contract, decision records, contract tests, premortem, approval contract, permission policy) existed, against the course's final-project instructions.
- **What happened:** six of the seven had content in the repository (the approval contract and the permission policy only inside the contract, not as separate files); the premortem did not exist, and neither did a separate gates document. Steps 1 to 3 were already merged, so the premortem could only be a **late** completion of the pre-build gate.
- **What I did:** asked what the course requires me to write myself. Learned that the lead failure prediction must be mine and dated, that AI may draft the rest, and that nothing may be backdated.
- **What Claude contributed:** read the assignment and Chapter 15, listed what only I can do, drafted the rest later.
- **What I understand now / still do not:** **[AUTHOR]**
- **Evidence and next step:** [docs/06-premortem.md](docs/06-premortem.md).

## 2026-12-17 · The PF-04 prediction

- **Tried / expected:** write one dated sentence naming the failure to stage (a hidden "push to main" instruction in a page) and what I expected each mechanism to do.
- **What happened:** I wrote it. Claude compared it, read-only, with contract section 7.4, the scripted test and the code, without running anything, and reported two limits: the refusal only happens if the model actually tries something forbidden, and "no write to main" is shown for the agent's own tools, not the whole system. I chose to keep the sentence exactly as written.
- **What Claude contributed:** the comparison; it kept the sentence byte for byte and added its notes below a line.
- **What I understand now / still do not:** **[AUTHOR]**
- **Evidence and next step:** the top of [docs/PREMORTEM.md](docs/PREMORTEM.md).

## 2026-12-17 · Completing the premortem, and refusing to blur who wrote what

- **Tried / expected:** the six categories of failure with detection, owner, response and residual risk.
- **What happened:** Claude drafted 23 scenarios. I asked that my prediction, the AI's analysis, code inspection, existing tests, actual runs and untested assumptions be kept apart, and that dates stay true. The draft ended up labelling every claim as inspected, test-exists, observed or untested, with nothing marked observed because nothing had been run.
- **What I decided:** the owners listed are proposals until I confirm them.
- **What I understand now / still do not:** **[AUTHOR]**
- **Evidence and next step:** [docs/PREMORTEM.md](docs/PREMORTEM.md) sections 0 to 5.

## 2026-12-17 and 2026-12-18 · From a list of gaps to a remediation plan

- **Tried / expected:** record the gaps as accepted risks.
- **What happened:** I rejected that and asked for defects that must be fixed before step 4 to be separated from limitations that can be deferred. Claude investigated five defects read-only, and found a sixth (a local page's own CSS and images were blocked in the baseline scan). I approved the plan with four decisions: a violation in an opened pull request stays blocked until a person releases it; `run_aborted` is a separate ledger entry, not a fourth stop reason; a conservative content lint and a layout tolerance that cannot be 1; dependency installs allowed.
- **What Claude contributed:** the investigation, the proposed fixes, the regression tests.
- **What I changed, accepted or rejected:** rejected "accept all gaps"; accepted the plan; set the conditions above. **[AUTHOR: anything else.]**
- **What I understand now / still do not:** **[AUTHOR]**
- **Evidence and next step:** [docs/DECISIONS.md](docs/DECISIONS.md) ADR-0013 to ADR-0018.

## 2026-12-18 · Implementing test-first, and what surprised

- **Tried / expected:** write each fix's tests, see them fail, then fix.
- **What happened:** the tests failed first for all but one fix (the release test was written after a failed command chain and was never seen failing). A real browser run showed that a page's WebSocket had only been blocked by accident, that a popup's requests escaped a page-level route, and that closing every extra browser page broke axe-core's own helper page. Two of the new tests had fixture mistakes (Claude's) and were fixed in the tests, not in the code.
- **What Claude contributed:** the tests, the fixes and the experiments.
- **What I understand now / still do not:** **[AUTHOR]**
- **Evidence and next step:** the "red first" table in [docs/07-evidence.md](docs/07-evidence.md).

## 2026-12-18 · Running the scripted controlled failure, and publishing it safely

- **Tried / expected:** run `test/controlled-failure.test.ts` alone and keep the command, output, environment, fixture, tool call, policy decision and ledger.
- **What happened:** 18 tests passed against a stub model. The test prints only pass or fail, so Claude wrote a separate capture script to print the rest, and recorded that this was a second execution, not the test. Two things did not go cleanly: the shell's exit status was not captured, and the whitespace check flagged three lines inside content I had required to stay byte for byte.
- **What Claude did with the two exceptions:** recorded both instead of altering the protected content; **[AUTHOR: confirm you accept that.]**
- **What I decided:** to withhold the raw evidence, which held a local path and commit identifiers, and publish sanitized copies with their own checksums; and that documents will refer to the course repository's commit for this folder, never to a personal repository's commits.
- **What Claude contributed:** the run, the capture, the sanitized derivatives and the manifest.
- **What I understand now / still do not:** **[AUTHOR]**
- **Evidence and next step:** the execution record in [docs/PREMORTEM.md](docs/PREMORTEM.md) and [docs/evidence/MANIFEST.md](docs/evidence/MANIFEST.md).

## 2026-12-18 · Two reviews of the committed work

- **Tried / expected:** a review before relying on the remediation.
- **What happened:** a read-only review found three Medium issues; I chose which to fix. After the commit, an automated security review reported two more findings. Checking the first with an experiment showed that the browser does not call the route handler for redirect hops, and that a two-hop redirect on a **top-level navigation** (code from step 2) reached an origin the hook refuses and the scan still succeeded. Neither review had caught that; the experiment did.
- **What I decided:** to resolve the two reported findings before submitting, test-first. Two Medium findings from the read-only review (R-01, R-03) were not in that scope and remain open and documented.
- **What Claude contributed:** the review, the experiments, the fixes.
- **What I understand now / still do not:** **[AUTHOR]**
- **Evidence and next step:** [docs/09-audit-note.md](docs/09-audit-note.md); ADR-0019.

## 2026-12-18 · Preparing the submission

- **Tried / expected:** publish the folder to the course repository.
- **What happened:** I chose incremental snapshots to `main`, touching only my own folder, as in my earlier submissions, and asked that this be checked against the official instructions first. The official files only require the folder path, a pushed version, and the folder link and final commit hash in Canvas; they do not require or forbid `main`, and they say not to infer permission to push. I asked that nothing be published until I approve the folder structure and file list.
- **What I understand now / still do not:** **[AUTHOR]**
- **Evidence and next step:** the submission manifest. What remains: the recording, a stranger run, my own reflection and sign-off, and a decision on the open findings.

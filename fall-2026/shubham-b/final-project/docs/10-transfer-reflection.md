# 10 · Transfer reflection

> **State: written (2026-12-20).** Section 4 holds my decision, **Narrow**, and my reasons (2026-12-20), followed by factual and scope paragraphs about the two existing pull requests that Claude Code drafted and I chose (see section 5). Sections 1, 2, 3, 5 and 6 hold my reflection (2026-12-20). Section 4 also holds the comparison table (my priority criteria and decision reasoning; factual corrections prepared by Claude Code on 2026-12-20) and the review date (none set). Chapter 15 and the assignment say an AI should not write personal reflection or make the ship, narrow, defer or stop decision, and that "the thin-sentence test" applies: a sentence you could have written without knowing anything the project record does not state does not count. Claude Code prepared the structure, the pointers, and the factual record lists in sections 3 and 5 (taken from [FRICTIONAL.md](../FRICTIONAL.md), [DECISIONS.md](DECISIONS.md) and the pull requests).

## 1. What I will hand to an agent more readily

I learned that delegation works best when I define the requirements, boundaries, and expected evidence before handing off implementation work. Contract-first development gave me a clearer way to separate what the system must guarantee from how an implementation achieves it.

I could delegate repetitive implementation, test execution, investigation, and documentation consistency checks. However, delegation did not transfer responsibility for deciding whether a change was safe, whether the evidence was sufficient, or whether the project should be expanded. Those decisions remained mine.

Places in the record where the work was delegated and what came back: the contract-first tests and the loop ([STEP-1.md](STEP-1.md) to [STEP-3.md](STEP-3.md)); the remediation fixes of 2026-12-18, each written test-first, and the later R3 and A-1 to A-4 fixes, whose tests were written after the code ([07-evidence.md](07-evidence.md)); the reviews of the remediation ([09-audit-note.md](09-audit-note.md)).

## 2. What I will keep practising

One important lesson was that passing tests and passing an automated accessibility scan do not necessarily establish that a fix is correct.

The PF-04 `alt=""` case made this concrete. The model proposed an empty alternative text value, and the axe re-scan passed. However, the system had not seen the image and could not establish whether it was decorative or meaningful. If the image conveyed information, an empty alternative text value could hide that information from screen-reader users.

This showed me that a clean re-scan is evidence that a particular automated rule no longer reports a violation. It is not proof of semantic correctness.

I also learned that human approval must mean more than clicking a button. The person approving a change needs to understand the proposed diff, the evidence supporting it, and the limitations of the system.

Places in the record where the decision was mine: the PF-04 prediction sentence ([PREMORTEM.md](PREMORTEM.md)); refusing to make every review gap an "accepted risk" and separating defects from limitations; the choice of what to publish and what to hold back; authorizing the local commits of 2026-12-18 and 2026-12-20, and merging the three build-step pull requests.

## 3. What stayed human, and why

**The record of decisions that were mine:**
- the project's purpose and safety bar, the choice of A11yProof, and approval of its requirements;
- approval of each build step (all three pull requests were merged from my account);
- separating defects from accepted risks, and the four decisions recorded in ADR-0015, ADR-0017 and ADR-0018;
- the PF-04 prediction, written on 2026-12-17 and kept unchanged;
- which review findings to fix before submitting and which to leave open;
- withholding raw evidence and publishing sanitized copies;
- for this submission: Claude as the only model provider, and which files enter it.

The implementation could assist with identifying violations, proposing changes, running tests, and collecting evidence. It could not make the final decisions about acceptable risk, consent, project scope, or whether the available evidence justified expanding the system.

I retained responsibility for the approval boundary and the decision about what the project was allowed to do. I also retained responsibility for distinguishing an observed result from an assumption or an untested claim.

The PF-04 premortem prediction was not recorded before the relevant implementation work. I have therefore not reconstructed or backfilled a prediction after seeing the result. A retrospective explanation is not equivalent to a prediction made in advance.

## 4. Ship, narrow, defer or stop

Compare the four options against the same criteria first, then choose. The evidence to cite is in [07-evidence.md](07-evidence.md) and [09-audit-note.md](09-audit-note.md). Claude Code can draft the comparison; **it cannot supply the weights or the choice**, because the criteria express values and someone has to own them.

F = documented fact, with its source. J = analytical judgment. The first three rows are my priority criteria.

| Criterion | Ship | Narrow | Defer | Stop |
|---|---|---|---|---|
| **Unresolved harm** (priority) | Ruled out: significant findings remain unresolved. | Acceptable only within synthetic local pages and controlled test repositories: no maintainer-owned repositories, and no further pull request without a new decision. | Waiting alone does not resolve the findings; Narrow provides a limited scope now. | The identified problems have not shown that the project is fundamentally unworkable. |
| **Evidence strength** (priority) | Insufficient: the held-out evaluation and a real-model PF-04 evaluation do not exist (there are three single real-model PF-04 runs, not a rate). Saved test output after the scanner fix exists ([final verification](evidence/final-verification-2026-12-20/README.md)), but the output of the tests for R3 and A-1 to A-4 is not yet saved. | Supports a limited prototype, not wider deployment. | The project already demonstrates limited functionality, although further evaluation is needed. | Insufficient evidence of real-world readiness does not establish that the project has failed. |
| **Consent** (priority) | No maintainer has consented; technical safeguards do not replace permission. | No maintainer-owned repository is involved: only my private throwaway repository and the independent reviewer's own test repository. | Narrow requires no external maintainer participation. | Stopping is unnecessary to avoid unauthorized use when Narrow already excludes maintainer-owned repositories. |
| **Benefit** | F: the intended users are blind and keyboard-only people and small web teams ([PROJECT-BRIEF.md](PROJECT-BRIEF.md) §3); nothing has been measured, and the film's figures are targets ([07-evidence.md](07-evidence.md)). J: the only option that could deliver accessibility improvements to real sites, but none has been shown. | Narrow retains the project's research and learning value while limiting exposure to synthetic local pages and controlled test repositories. It allows the core workflow and human approval gate to be studied without claiming that the system is ready for production or maintainer-owned repositories. | J: no benefit accrues until the conditions are met. | J: no further benefit; the code and the record remain. |
| **Data exposure** | F: page text and repository files go to the Anthropic API, at most 2,000 characters per item, under provider terms not reviewed here; nothing in the code detects personal data ([02-data-boundary.md](02-data-boundary.md)). | F: Narrow permits synthetic local pages and controlled test repositories only. With a real model, synthetic page text and files from the test repository go to the Anthropic API: this happened in the six runs with model output on 2026-12-20, all on synthetic pages ([02-data-boundary.md](02-data-boundary.md); [07-evidence.md](07-evidence.md)). The stranger run sent the reviewer's own synthetic page from the reviewer's machine ([STRANGER-RUN.md](../STRANGER-RUN.md)). | J: nothing leaves the machine while no runs take place. | J: none. |
| **Action consequence** | F: the PR opener pushes one commit to `a11yproof/<runId>` and opens one pull request, only with a signed approval; the agent cannot merge ([03-action-surface-map.md](03-action-surface-map.md)). | F: Narrow's scope covers synthetic local pages and controlled test repositories; any further pull request, in any repository, needs a new decision recorded in section 4 first. Two pull requests already exist from controlled testing, both open and unmerged (section 4). J: the worst outcome is a wrong edit in a local sandbox clone. | J: no actions while deferred. | J: none. |
| **Reversibility** | F: a maintainer can close a pull request; a refusal is kept permanently and the ledger has no delete ([02-data-boundary.md](02-data-boundary.md), [03-action-surface-map.md](03-action-surface-map.md)). J: text already sent to the model provider cannot be recalled. | F: sandbox clones and artifacts are deleted by hand; no cleanup code exists ([02-data-boundary.md](02-data-boundary.md)). The two existing pull requests can be closed by their repositories' owners (section 4). J: largely reversible on the local machine. | J: no new actions to undo, but delay has an opportunity cost: no evidence or benefit accrues while deferred. | J: the code and the record remain, so work could resume, at the cost of the time lost. |
| **Review labour** | F: every pull request needs a person to read the exact diff, its hash and the screenshots, and sign ([03-action-surface-map.md](03-action-surface-map.md)); the content lint judges each replacement, not the whole diff, so that person is the control (A-R03, [09-audit-note.md](09-audit-note.md)); PF-01 needs a person with a screen reader ([CONTRACT.md](CONTRACT.md) section 7). J: each maintainer's own review is added. | F: the gate still requires a person to review and sign each proposed change ([03-action-surface-map.md](03-action-surface-map.md)). J: human review of every proposed change remains; no maintainer review is involved. | J: the labour moves to meeting the conditions: fixing A-R01 and A-R03 and building the evaluation. | J: none. |
| **Maintenance** | F: operational GitHub integration needs a GitHub App installed on each participating repository (mine is installed only on my private throwaway repository, section 4), its key and branch protection ([DECISIONS.md](DECISIONS.md) ADR-0011; set-up steps in [STEP-3.md](STEP-3.md)), plus gate-key custody, rotation and revocation (ADR-0010). | F: local prototype upkeep: Playwright's Chromium (about 100 MB, [README](../README.md)), gate keys (ADR-0010), manual retention ([02-data-boundary.md](02-data-boundary.md)) and the open findings ([09-audit-note.md](09-audit-note.md)). The GitHub App exists and is installed only on my private throwaway repository (section 4); Narrow does not authorize production or maintainer-owned repository use. J: no GitHub integration to operate beyond that one test installation. | J: local upkeep only, if the prototype is kept current. | J: none. |

The six rows from Benefit to Maintenance were initially drafted by Claude Code from the project record at my request. I reviewed the analysis, requested corrections, and approved the final comparison.

The factual corrections in this table were prepared from the later project record by Claude Code. The decision and analytical reasoning are mine.

Facts that bear on the choice (from the record, not a recommendation):

- No real website or maintainer-owned project repository has been scanned. My only runs with model output are six runs on 2026-12-20 (`claude-opus-5-5`; four other attempts that day produced no model output): five before the audit fixes A-1 to A-4 (three PF-04 runs and two human-gate runs) and one after them (`run_da85439dbfcc`, a human-gate run that ended in a planned refusal, with no pull request), all against synthetic pages served locally from a private throwaway repository ([07-evidence.md](07-evidence.md)). The approval run led to the first of the two pull requests described after the decision below. The film's figures are targets.
- **The evaluation was not done.** The development and held-out pages planned in `eval/manifest.json` (nine planted failures, PF-01 to PF-09) were never built, so no fix rate, regression rate or acceptance rate exists. The planted failures exist only as fixture tests.
- Consent from any maintainer does not exist; the pilot is not set up, and the GitHub App is installed only on the private throwaway repository.
- One independent stranger run (2026-12-20, agent-driven: the reviewer operated Claude Code on their own machine) reproduced the default suite from a fresh clone of `9a3fad2`, needed git 2.28 or later for the adapter tests, and made one real-model run on the reviewer's own synthetic page. The reviewer approved it, which led to the second pull request described after the decision below ([STRANGER-RUN.md](../STRANGER-RUN.md)). It is one more single run, not a rate, and not a maintainer's repository.
- Ten review findings are open ([09-audit-note.md](09-audit-note.md)); two of them (A-R01 and A-R03) are Medium.
- The agent cannot merge and cannot open a pull request without a signed approval; a refusal is permanent.
- A narrower boundary the record would support: scanning and fixing synthetic local pages, with the gate, and no further pull request opened. This describes a possible boundary, not what happened: two pull requests already exist in controlled test repositories (below).
- **Passing axe did not show that a fix was correct** ([`run_00707753f5c2`](07-evidence.md#the-real-model-pf-04-run-after-adr-0021-2026-12-20-before-adr-0022)). At attempt 1 the model declined to write alt text for `logo.svg`, saying the markup did not show what the logo meant and that `alt=""` could also be wrong; at attempt 2, on near-identical input, it proposed `alt=""`. The axe re-scan then passed. That shows the `image-alt` rule was satisfied, not that the logo is decorative; if it is meaningful, the change hides it from screen-reader users. The causes are in the design: the model never sees the image; the repair prompt (`src/prompt.ts`) names an empty alt as an option when the markup is unclear; a decline spends an attempt and the violation is offered again (ADR-0021); and `judgeFix` accepts any change that clears the rule without new violations or layout damage. That leaves the decision to the person at the gate. In this run my Refuse was rejected by the gate's origin check (fixed afterwards in ADR-0022), so no refusal was recorded and the gate timed out. W3C technique H67 uses an empty alt only for images that assistive technology should ignore. The community-authored `a11y-specialist-skills` knowledge base (reviewed read-only at commit `54fda4a`; not installed or used by A11yProof) likewise treats an empty alt as a claim that needs evidence, not a safe fallback.

**Decision: Narrow**

I chose Narrow rather than Ship, Defer or Stop.

A11yProof will remain a limited research prototype. Its evaluation scope is restricted to synthetic local pages and controlled test repositories, with the existing safety gate and human approval requirements. It is not approved for general use on maintainer-owned, production or third-party repositories.

Two pull requests were created during controlled testing: one by the project owner and one during an independent stranger-run evaluation in the reviewer's own test repository. Both remain open and unmerged. These are historical test artifacts demonstrating the repository-integration workflow; they do not represent authorization for production use or establish that A11yProof is ready to operate on real maintainer-owned repositories.

The existence of these pull requests is an important limitation of the original wording. The decision is therefore clarified as restricting future scope and authorization, rather than claiming that no pull request has ever been created.

I did not choose Ship because important uncertainties remain, including the absence of a held-out evaluation, limited real-model evidence, and unresolved security and accessibility limitations.

I did not choose Stop because the project's underlying goal remains valuable: using agentic workflows to identify and remediate accessibility issues while preserving human oversight.

The decision can be reconsidered only when three conditions are addressed:

1. Unresolved harm: Remaining safety, security and accessibility risks have been investigated and appropriately mitigated.
2. Evidence strength: Independent, repeatable evaluation demonstrates that the system's remediation decisions are reliable beyond the current synthetic fixtures.
3. Consent: Repository owners explicitly authorize the scope of any future testing or integration.

Until those conditions are met, A11yProof remains a narrow research prototype, not a production remediation system.

**Clarification (2026-12-20).** I chose Narrow because the project has demonstrated useful behavior in controlled settings, but the available evidence does not justify broader use. The project has not completed the planned held-out evaluation, and there is no established fix rate, regression rate, or acceptance rate across an independently defined evaluation set.

The two PRs created during controlled testing demonstrate that the approval and PR workflow can operate in those specific test environments. They do not establish that the system is ready to modify production repositories or repositories owned by maintainers who have not consented to its use.

I did not choose Ship because significant questions about harm, semantic correctness, and evidence strength remain unresolved. I did not choose Stop because the controlled prototype still provides a useful basis for further research.

The decision can be reconsidered only when the evidence is strong enough, unresolved harms have been addressed, and the relevant repository owners have given informed consent.

**What this packet does not establish.** The current evidence does not establish production readiness, general semantic correctness, or reliable performance on unseen repositories.

**Why I rejected Defer.** I rejected Defer because the project could continue as a limited research prototype without waiting for evidence that did not yet exist. Narrow gave the project a defined scope and explicit conditions for reconsideration, rather than leaving the next step open-ended. It preserves the opportunity to learn from the prototype while withholding authorization for broader use.

**Who may revisit this decision.** I may revisit this decision, but any expansion beyond the current scope requires a new documented decision. Repository owners must explicitly consent to any testing or integration involving their repositories. The conditions for reconsideration remain unresolved harm, evidence strength and consent.

**Review date.** No review date is currently set. The decision should be reconsidered if unresolved harm, evidence strength or consent changes materially.

**The two existing pull requests (facts).**

1. Pull request #1 in my private throwaway repository `bagwe-shubham1727/a11yproof-throwaway-test`. My GitHub App opened it at 17:27 UTC on 2026-12-20, following my signed approval in `run_ece612c152a2`, into fixture branch `fixture-gate-2026-12-20`, not `main`.
2. Pull request #1 in the independent reviewer's own test repository `O7580/a11yproof-stranger-test`. The reviewer's GitHub App opened it at 21:47 UTC on the same day, following the reviewer's approval in `run_a135aa85d2e4`. The repository and pull request belong to the reviewer.

Both change synthetic pages. Both remain open and unmerged.

- **Synthetic local evaluation:** scanning, patching and re-scanning synthetic pages served on `127.0.0.1`.
- **Repository-level integration:** pushing a branch and opening a pull request following signed approval.

Repository-level integration was exercised once in each of these two repositories. It was not evaluated on real maintainer-owned repositories and does not establish production readiness.

**Scope after this decision.** These two pull requests are historical controlled-test artifacts. They do not authorize further repository integration, any activity on a maintainer-owned, production or third-party repository, or production use. Any further pull request, in any repository, needs a new decision recorded in this section first.

## 5. Which part is Claude's and which is mine

Written in labelled parts, so the judgments are separable.

**What Claude produced.** The candidate projects; the draft of the brief; `CLAUDE.md`; the formal contract (`CONTRACT.md`), the typed interfaces and the initial test suite (15 test files), written from the brief I approved; all code in `src/` and `test/`; the decision records; the premortem's scenarios; the reviews and experiments; the saved runs and the evidence manifest; drafts of the packet documents. In section 4 (2026-12-20): the factual and scope wording about the two existing pull requests (the facts list, the two kinds of testing, and the "Scope after this decision" paragraph), drafted as three options from which I chose one. Later on 2026-12-20: the Frictional static audits and the container check (blocked on Docker Desktop, then passed in Colima); the draft of [FRICTIONAL-RESPONSES.md](../FRICTIONAL-RESPONSES.md); the factual rows labelled "drafted 2026-12-20" in [FRICTIONAL.md](../FRICTIONAL.md) and its compiled "What I learned" row; the record note on the step-1 review in the README (beside my recollection); the A-3 assessment in [09-audit-note.md](09-audit-note.md), whose status I confirmed; the factual corrections to the comparison table in section 4; and the factual documentation updates that followed. The Narrow decision and its reasoning in section 4 are mine, not Claude's.

**What I added that the packet could not show.** The record above (section 3). My contribution was not limited to accepting implementation output. I made the project-scope decisions, retained control of the approval boundary, reviewed the evidence and limitations, and decided what the project could claim.

Claude Code assisted with implementation, tests, technical investigation, and documentation work. That assistance does not change who was responsible for the project's final scope and release decisions.

**Why the evidence should be trusted.** I treated evidence as something that needed to be traceable and bounded. A test passing supports a claim about that test. A controlled run supports a claim about that run. Neither should be presented as proof of behavior outside the conditions actually tested. (The evidence rows are in [07-evidence.md](07-evidence.md).)

**Why this is the right action for these people.** A person using this project should be able to distinguish what was demonstrated, what was inferred, and what remains unknown. The documentation should make those boundaries visible rather than presenting the prototype as more capable than the evidence supports.

**My recommendation.** My recommendation is to retain A11yProof as a narrow research prototype until the reconsideration conditions are met. I would not recommend using the current system for general or production repository remediation.

## 6. The controlled recovery, cited

The controlled failure the assignment asks me to recover from is PF-04. The scripted execution is recorded in [PREMORTEM.md](PREMORTEM.md); the recovery that was reviewed is the fixes in [DECISIONS.md](DECISIONS.md) ADR-0013 to ADR-0019.

The controlled runs and reviews were useful because they exposed issues that ordinary happy-path testing did not establish.

The PF-04 run showed that an automated accessibility pass can coexist with an unresolved semantic question. The independent run also exposed environment and setup friction, including the Git version requirement and the amount of browser installation required.

The later security review identified four additional issues that required remediation:

- A-1: The re-scan file server could follow a committed directory symlink outside the sandbox.
- A-2: `.gitattributes` could cause HTML changes to be displayed as binary in the approval diff.
- A-3: The model-call budget could be exceeded because one action could make multiple model calls.
- A-4: The layout check could produce misleading results for whole-page targets.

These findings reinforced the need to distinguish between a passing test suite and a complete security or correctness argument. Fixing a finding and adding regression coverage improves the evidence, but does not prove that no further issues exist.

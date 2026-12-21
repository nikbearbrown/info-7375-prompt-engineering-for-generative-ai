# 09 · Audit note

> **State: my judgments of the 2026-12-18 findings and of A-1 to A-4, and the A-3 status I confirmed, are recorded below (2026-12-20); my sign-off is in section 5 (2026-12-20): author review recorded, withheld as an independent safety certification.** The review record was assembled by Claude Code on 2026-12-18, and the security review of 2026-12-20 was added on 2026-12-20. The AI judgments are kept beside mine so that each can be checked against its evidence.

## 1. Predictions before critique

**None were recorded.** The course asks for three specific predictions, with artifact locations, written before a critique is requested. That was not done for any of the reviews below (the two of 2026-12-18 and the security review of 2026-12-20). It cannot be done afterwards: a prediction written now would be dated now and would not be a prediction. The one prediction in this project, the PF-04 sentence in [PREMORTEM.md](PREMORTEM.md) (mine, dated 2026-12-17), is about the system's behavior, not about a reviewer. No further critique was requested.

## 2. The critiques, their findings, and the judgments

Two reviewers read the committed remediation on 2026-12-18:

- **Review A:** a read-only review by Claude Code of all uncommitted changes (reading the diffs and the tests; no tests were run for it).
- **Review B:** an automated security review of the commit, which returned two findings.

Each was checked against the code. Where an experiment was possible it was run.

**Judgments.** The "My judgment" fields for B-1, B-2, A-R01 to A-R12 and A-docs are my own wording, supplied on 2026-12-20. The "AI judgment, with evidence" column is Claude Code's technical analysis, not my judgment. The A-1 to A-4 judgments in the security review table further down are my own wording, supplied on 2026-12-20.

| ID | Reviewer | Finding | Severity (reviewer's) | AI judgment, with evidence | **My judgment** | Status |
|---|---|---|---|---|---|---|
| B-1 | B | An allowed subresource is passed on with `route.continue()`, so a redirect can reach an address the policy would refuse | High | **Genuine.** Observed: Chromium does not call the route handler for redirect hops it follows; a same-origin redirect out of the allowed prefix was requested. Looking at it also showed a **two-hop navigation chain** reaching an origin the hook refuses, which Review A had missed and which dated from step 2 | **B-1 — Genuine.** I consider this a genuine security finding. The redirect behavior allowed a request to move beyond the intended URL restrictions because Chromium followed redirect hops without invoking the route handler again. The investigation also exposed a two-hop navigation chain that reached an origin the hook was intended to refuse. The finding was important because the original redirect fix did not cover the complete navigation chain. The correction is recorded in ADR-0019. | fixed, [ADR-0019](DECISIONS.md) |
| B-2 | B | A path prefix can be sidestepped with `%2f`, `%5c`, `;`, double encoding | Medium | **Genuine for the matcher** (the URL parser leaves those alone; observed). **Whether a real server then serves the other directory was not tested.** | **B-2 — Genuine, with an impact limitation.** I consider this a genuine weakness in the path-prefix matcher. Encoded separators and related path forms could bypass the intended matching restrictions. However, the evidence establishes the matcher weakness, not that every real server would interpret those paths as access to another directory. That distinction should remain explicit. The matcher was corrected under ADR-0019. | fixed, ADR-0019 |
| A-R02 | A | A private allow-listed origin's own assets ignored the path prefix | Medium | **Genuine.** Observed in real Chromium: `/secret/data.json` was fetched by a page confined to `/demo` | **A-R02 — Genuine; fixed.** I consider this a genuine finding because it was demonstrated in Chromium: a page restricted to `/demo` was able to request an asset outside that path on the same private origin. This showed that the original path restriction was not consistently applied to subresources. The correction in CONTRACT.md section 3.1 addresses this gap. | fixed, [CONTRACT.md](CONTRACT.md) 3.1 |
| A-R01 | A | Navigation hosts are fetched from this process with no check of the resolved address (SSRF through an allow-listed name) | Medium | **Genuine** (inspection; same mechanism as B-1, older than the remediation). Not demonstrated by a test | **A-R01 — Genuine; remains open.** I consider this a genuine unresolved security concern. An allow-listed hostname can resolve to an address that should not be reachable under the policy, but the navigation path does not adequately verify the resolved destination. The finding was identified through code inspection rather than a demonstrated exploit. I consider it important enough to remain open because an allow-list based on hostnames alone does not establish that the eventual network destination is safe. | **open** |
| A-R03 | A | The content lint judges each replacement, so two edits across steps can assemble `<script>`; `srcdoc`, base64 `data:` frames and script-like files pass | Medium | **Genuine** (inspection; the two-step assembly was reasoned, not run) | **A-R03 — Genuine; remains open.** I consider this a genuine limitation in the content-lint security boundary. Checking individual replacements does not necessarily establish that the combined result across multiple edits is safe. The review identified ways that separate changes could assemble script-like content and other executable or embedded content could pass. The two-step assembly was reasoned about rather than experimentally demonstrated, so I would not describe it as an executed exploit. Nevertheless, the underlying validation gap remains unresolved. | **open** |
| A-R04 | A | The release entry is unsigned and trusted without checking | Low (documented) | Genuine and documented | **A-R04 — Genuine, documented limitation; remains open.** I consider this a genuine concern about the release process. The release entry is unsigned and is trusted without an independent signature check. Although this behavior is documented, documentation alone does not remove the integrity limitation. It should remain visible as an unresolved design concern rather than being treated as a completed security control. | open |
| A-R05 | A | The duplicate-PR block is keyed on violation keys, which drift; a crash after the PR is created and before `pr_opened` leaves no block | Low | Genuine (inspection) | **A-R05 — Genuine; remains open.** I consider this a genuine reliability and duplicate-action risk. The duplicate-PR protection depends on violation keys that can change, and a crash between creating a pull request and recording the `pr_opened` event could leave the system without the expected record. This creates a gap between the external action and the internal ledger. Since the finding was identified through inspection and has not been resolved, it should remain open. | open |
| A-R06 | A | A page-controlled off-list iframe ends the run with a denial | Low | By design; it also means pages with embeds cannot be scanned | **A-R06 — Genuine design limitation; remains open.** I consider this behavior intentional under the current security policy, rather than an implementation defect. However, it has a practical consequence: a page-controlled iframe pointing outside the allow-list can cause the scan to be denied. This limits the types of pages the prototype can process. I would retain the finding because the behavior affects usability and scope even though it is consistent with the current policy. | open |
| A-R07 | A | The address classifier misses IPv4-translated `::ffff:0:a.b.c.d` and site-local `fec0::/10` | Low | Genuine (inspection); little real routing impact | **A-R07 — Genuine, lower-impact limitation; remains open.** I consider this a genuine gap in address classification. The identified IPv4-translated IPv6 and site-local IPv6 forms are not handled by the classifier as intended. The review indicates limited real-routing impact, and no real-world exploitation was demonstrated. Nevertheless, incomplete address classification weakens the completeness of the network policy, so I would keep this finding open. | open |
| A-R08 | A | The DNS check uses the OS resolver, which can answer differently from Chromium | Low | Genuine | **A-R08 — Genuine; remains open.** I consider this a genuine consistency concern. The DNS check uses the operating system resolver, while Chromium may resolve the same hostname differently. This means the address checked by the policy may not necessarily be the address used by the browser. The finding was not demonstrated as an exploit, but it identifies a meaningful difference between the security check and the actual browser request path. | open |
| A-R09 | A | A schema comment said the aborted-run message is "never page text", contradicting ADR-0017 | Low | Genuine | **A-R09 — Genuine; fixed.** I consider this a genuine documentation and contract inconsistency. The schema comment stated that the aborted-run message could never contain page text, which contradicted ADR-0017. Even though the issue was in a comment rather than a demonstrated runtime vulnerability, inaccurate security documentation can lead to incorrect assumptions about data handling. The documentation was corrected. | fixed |
| A-R10 | A | `checkLayoutCalibration` is called by nothing, and docs said the final evaluation calls it | Low | Genuine | **A-R10 — Genuine documentation and implementation gap; remains open.** I consider this a genuine finding because the documentation described `checkLayoutCalibration` as part of the final evaluation even though the function was not called by the evaluation workflow. Correcting the documentation addressed the inaccurate claim, but it did not create the missing evaluation harness. I therefore consider the documentation discrepancy corrected while the underlying evaluation capability remains unresolved. | docs corrected; **open** (no harness yet) |
| A-R11 | A | A moved base branch cancels an approved run | Low | By design | **A-R11 — Intended behavior with a practical limitation; remains open.** I consider this behavior intentional under the current approval model. Cancelling an approved run when its base branch changes helps prevent an approval from being applied to a different repository state than the one reviewed. However, this also means an otherwise valid approval can become unusable after the base branch moves. I would classify it as a documented design trade-off rather than a security defect. | open |
| A-R12 | A | `noopener` popups stay open; WebTransport, preconnect and DNS prefetch are not covered | Low | Genuine and partly documented | **A-R12 — Genuine coverage limitation; remains open.** I consider this a genuine limitation in the browser isolation and resource-control coverage. The current implementation does not fully account for `noopener` popups, WebTransport, preconnect, and DNS prefetch behavior. Some of these limitations are documented, but the coverage is not comprehensive. I would not claim complete browser isolation while these paths remain outside the implemented controls. | open |
| A-docs | A | Six documentation statements disagreed with the code | Low | Genuine | **A-docs — Genuine; corrected.** I consider this a genuine documentation consistency finding. Six statements in the documentation did not accurately match the implementation. This matters because the documentation is part of the project's security and operational contract, and reviewers rely on it to understand what the system actually enforces. The identified discrepancies were corrected against the code. | fixed |

### The security review of 2026-12-20

**Review C:** a security audit of the codebase by Claude Code on 2026-12-20, after the stranger run and R3. It reported four findings, fixed with my approval (A-1 to A-4; README "Changes after step 3", [CONTRACT.md](CONTRACT.md) section 12). No predictions were recorded before it (section 1).

| Finding | My judgment | Status |
|---|---|---|
| A-1 — Re-scan file server followed a committed directory symlink outside the sandbox | Genuine security defect. A file outside the intended sandbox could be served during re-scan. | Fixed with real-path containment checks and regression coverage, subject to the recorded test evidence. |
| A-2 — HTML changes could appear as binary in the approval diff | Genuine reviewability defect. A content hash does not replace a readable diff for human approval. | Fixed by forcing text diff output and adding regression coverage. |
| A-3 — Model-call budget could be exceeded | Genuine budget-enforcement defect. One action could make multiple model calls after a single budget check. | **Fixed as designed, with documented limitations.** The entry point passes the existing per-model-call reserve to the agent as its per-act limit (`maxUsdMicrosPerCall`, `src/cli/a11yproof.ts` line 98), and the agent starts no further model turn once an act has spent it. Limitations: this is not an absolute hard cap, because one model call can still overshoot it (CONTRACT.md 5.1); code that builds the agent without the limit the entry point passes gets no per-act cap; the regression tests in `test/act-budget.test.ts` (6 tests, passing, written after the code) have no saved output in the evidence folder; and no real model has reached the limit (in the post-fix run the act spent 21,888 of its 1,700,000 micro-USD reserve). |
| A-4 — Whole-page targets could pass the layout check misleadingly | Genuine evidence-quality defect. The masking behavior could make a whole-page change appear to have no meaningful visual difference. | Addressed by excluding `html` and `body` targets from masking and documenting the limitation. Historical evidence must not be rewritten. |

Regression tests cover the cases they name; they do not show that every possible exploit or failure mode is gone. A-1 and A-2 were not exercised in a real run; the one real-model run after the fixes (`run_da85439dbfcc`) passed through the A-3 and A-4 code but had nothing for either to catch ([07-evidence.md](07-evidence.md#the-post-fix-real-model-run-2026-12-20-after-r3-and-a-1-to-a-4)).

## 3. Failed cases, and what was corrected

- **The step 2 redirect fix covered only the first hop** (found by B-1; see above). The decision record carries a dated correction.
- **The first remediation's documents said "any other private destination is refused"**, which was false for redirected subresources. Corrected by ADR-0019.
- **The popup closer closed axe-core's own helper page** and every browser scan failed; a regression test caught it before it was committed.
- **Mistakes in the test fixtures (Claude's)** (a no-op edit used as an "allowed" example; a scan fixture that ended on the wrong URL) failed first and were fixed in the tests, not in the code.
- **`test/release.test.ts` was never seen failing**, because a command chain stopped before it was written.
- **The premortem was written after the build**, and its two later findings (the redirect chain and the encoded separators) are not in it.
- **The scripted controlled failure is not the real one.** It shows the policy denies what a stub model is told to attempt.

## 4. Gap Account: what a reviewer of this kind could never reach

The reviewers were a language model reading code and running local tests, and an automated pattern reviewer. They could not reach:

- **What a real model does with a real poisoned page**, or what Claude would obey. The scripted test cannot say.
- **Real GitHub:** App permissions, token behavior over `git ls-remote`, branch protection, merge behavior.
- **Real servers' reading of odd paths**, and real networks: DNS rebinding, WebRTC, WebTransport, routing of unusual IPv6 forms.
- **A person at the gate:** whether the approver reads the diff, and what a hurried reader would miss.
- **Semantic correctness:** whether an alt text is meaningful, whether a fix is right for the people it is for.
- **The operating system:** whether the agent and the gate, run as the same user, can read each other's files.
- **Anything outside the files they were shown**, and anything neither reviewer thought to try.

The two reviews' misses divide into *contingent* ones (a reviewer that tried more would have found them: the two-hop navigation chain was found by an experiment, not by either review) and *structural* ones (the list above, which needs a real environment, a real person or a real model).
**Conclusion.** The reviews identified useful defects and limitations, but they did not establish that the system is free of security issues or that it is suitable for production use. The findings were evaluated against the implementation and available evidence. The remaining limitations and untested conditions continue to support the Narrow project decision.

## 5. Sign-off (author sign-off recorded 2026-12-20; withheld as an independent safety certification)

**Work performed (a factual summary prepared by Claude Code on 2026-12-20 for my sign-off; it is not a signature).**

- **My review and approvals:** the approvals listed in [FRICTIONAL.md](../FRICTIONAL.md); authorizing the local commits of 2026-12-18 and 2026-12-20 and merging the three build-step pull requests ([10-transfer-reflection.md](10-transfer-reflection.md) section 2); my judgments of B-1, B-2, A-R01 to A-R12, A-docs and A-1 to A-4 (section 2 above) and my confirmation of the A-3 status; the Narrow decision ([10-transfer-reflection.md](10-transfer-reflection.md) section 4); my review of the stranger-run results and my direction on the corrections ([STRANGER-RUN.md](../STRANGER-RUN.md)); my review of the step-1 materials before merging pull request #1 (my recollection, [README](../README.md)); and my review of the evidence and the review findings ([SOURCES.md](../SOURCES.md)).
- **Real-model runs and gate decisions ([07-evidence.md](07-evidence.md)):** I initiated the ten real-model attempts conducted in my throwaway repository on 2026-12-20, supplied the Anthropic API key required to start them, and made all three recorded human-gate decisions, including the later refusal in run_da85439dbfcc. Claude Code assisted with the technical execution and evidence collection. The separate stranger run was conducted by the external reviewer.
- **Claude Code's implementation and testing:** all code in `src/` and `test/`; writing and running the tests; the saved fixture runs and their checksums; preparing and checking the real-model runs; Reviews A and C; the Frictional audits. Review B was an automated security review.
- **Not tested and not claimed:** the "Not checked" and "Not claiming" lines below.

```text
Sign-off — A11yProof final project
Checked:      the contract's claims about the loop, the policy, the ledger, the approval and the gate,
              against the tests named in 07-evidence.md; the fixes for B-1, B-2 and A-R02, each seen
              failing first; the fixes for A-1 to A-4, each checked to fail against the previous code; the saved runs
              of 2026-12-18.
How:          by tests run by Claude Code (I did not write the tests): written before the fix for the
              2026-12-18 findings, after the fix for A-1 to A-4; I reviewed the project contract, the
              documented findings and their status, the saved evidence and execution records, and the
              results of the stranger run. I reviewed the proposed corrections and directed the
              documentation updates where needed. I did not write or independently execute the test
              suite; the test suites, the scripted PF-04 run of 2026-12-18, and the Frictional checks
              were performed by Claude Code. I am relying on the recorded outputs for those checks
              rather than claiming that I personally reran them.
              I initiated all ten real-model attempts conducted in my throwaway repository on
              2026-12-20. The separate stranger run was conducted by the external reviewer in the
              reviewer's own repository. For my ten real-model attempts, Claude Code assisted with
              terminal setup, technical execution, and evidence collection. I supplied the Anthropic API
              key required to start my attempts and made the human approval and refusal decisions during
              the recorded human-gate runs.
Not checked:  a real model beyond six single runs on synthetic pages (no rate; in none did the model attempt a
              forbidden action); any real website or maintainer-owned repository; a GitHub App or pull request
              outside the two controlled test repositories; a screen reader; the development and held-out
              evaluation pages; A-1 and A-2 in a real run (fixture tests only); open findings A-R01, A-R03 to A-R08,
              A-R10 to A-R12; whether real servers decode the paths B-2 guards against; the provider's
              data handling; DNS rebinding; WebRTC.
Not claiming: that the system is safe, that it is browser-isolated, that it is accessible-by-compliance,
              that the film's targets are met, or that a clean review means a sound project.
Cleared by:   The project author, following review of the recorded evidence and findings. This is not
              an independent external clearance.
Verbs:        recorded, tested, inspected, observed. Not "proved" or "established".
Signed or withheld: Withheld as an independent safety certification. Author review and the Narrow
              scope decision are recorded above. — Shubham Bagwe, 2026-12-20
```

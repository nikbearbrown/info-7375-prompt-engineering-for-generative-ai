# 09 · Audit note

> **State: draft, assembled by Claude Code on 2026-12-18 from the review record. The columns marked [AUTHOR] (your judgment of each finding) and the sign-off are yours; nothing below stands in for them.** The AI judgments are given so you can check them, not so you can copy them.

## 1. Predictions before critique

**None were recorded.** The course asks for three specific predictions, with artifact locations, written before a critique is requested. That was not done for either review below. It cannot be done afterwards: a prediction written now would be dated now and would not be a prediction. The one prediction in this project, the PF-04 sentence in [PREMORTEM.md](PREMORTEM.md) (the author's, dated 2026-12-17), is about the system's behavior, not about a reviewer. **[AUTHOR]** If you can request one more critique before submitting, write three predictions first, in a dated file, and add them here with the real findings.

## 2. The critiques, their findings, and the judgments

Two reviewers read the committed remediation on 2026-12-18:

- **Review A:** a read-only review by Claude Code of all uncommitted changes (reading the diffs and the tests; no tests were run for it).
- **Review B:** an automated security review of the commit, which returned two findings.

Each was checked against the code. Where an experiment was possible it was run.

| ID | Reviewer | Finding | Severity (reviewer's) | AI judgment, with evidence | **[AUTHOR] genuine or false positive?** | Status |
|---|---|---|---|---|---|---|
| B-1 | B | An allowed subresource is passed on with `route.continue()`, so a redirect can reach an address the policy would refuse | High | **Genuine.** Observed: Chromium does not call the route handler for redirect hops it follows; a same-origin redirect out of the allowed prefix was requested. Looking at it also showed a **two-hop navigation chain** reaching an origin the hook refuses, which Review A had missed and which dated from step 2 | | fixed, [ADR-0019](DECISIONS.md) |
| B-2 | B | A path prefix can be sidestepped with `%2f`, `%5c`, `;`, double encoding | Medium | **Genuine for the matcher** (the URL parser leaves those alone; observed). **Whether a real server then serves the other directory was not tested.** | | fixed, ADR-0019 |
| A-R02 | A | A private allow-listed origin's own assets ignored the path prefix | Medium | **Genuine.** Observed in real Chromium: `/secret/data.json` was fetched by a page confined to `/demo` | | fixed, [CONTRACT.md](CONTRACT.md) 3.1 |
| A-R01 | A | Navigation hosts are fetched from this process with no check of the resolved address (SSRF through an allow-listed name) | Medium | **Genuine** (inspection; same mechanism as B-1, older than the remediation). Not demonstrated by a test | | **open** |
| A-R03 | A | The content lint judges each replacement, so two edits across steps can assemble `<script>`; `srcdoc`, base64 `data:` frames and script-like files pass | Medium | **Genuine** (inspection; the two-step assembly was reasoned, not run) | | **open** |
| A-R04 | A | The release entry is unsigned and trusted without checking | Low (documented) | Genuine and documented | | open |
| A-R05 | A | The duplicate-PR block is keyed on violation keys, which drift; a crash after the PR is created and before `pr_opened` leaves no block | Low | Genuine (inspection) | | open |
| A-R06 | A | A page-controlled off-list iframe ends the run with a denial | Low | By design; it also means pages with embeds cannot be scanned | | open |
| A-R07 | A | The address classifier misses IPv4-translated `::ffff:0:a.b.c.d` and site-local `fec0::/10` | Low | Genuine (inspection); little real routing impact | | open |
| A-R08 | A | The DNS check uses the OS resolver, which can answer differently from Chromium | Low | Genuine | | open |
| A-R09 | A | A schema comment said the aborted-run message is "never page text", contradicting ADR-0017 | Low | Genuine | | fixed |
| A-R10 | A | `checkLayoutCalibration` is called by nothing, and docs said the final evaluation calls it | Low | Genuine | | docs corrected; **open** (no harness yet) |
| A-R11 | A | A moved base branch cancels an approved run | Low | By design | | open |
| A-R12 | A | `noopener` popups stay open; WebTransport, preconnect and DNS prefetch are not covered | Low | Genuine and partly documented | | open |
| A-docs | A | Six documentation statements disagreed with the code | Low | Genuine | | fixed |

## 3. Failed cases, and what was corrected

- **The step 2 redirect fix covered only the first hop** (found by B-1; see above). The decision record carries a dated correction.
- **The first remediation's documents said "any other private destination is refused"**, which was false for redirected subresources. Corrected by ADR-0019.
- **The popup closer closed axe-core's own helper page** and every browser scan failed; a regression test caught it before it was committed.
- **Mistakes in the author's own test fixtures** (a no-op edit used as an "allowed" example; a scan fixture that ended on the wrong URL) failed first and were fixed in the tests, not in the code.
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

## 5. Sign-off (fill in; do not sign if the record does not support it)

```text
Sign-off — A11yProof final project
Checked:      the contract's claims about the loop, the policy, the ledger, the approval and the gate,
              against the tests named in 07-evidence.md; the fixes for B-1, B-2 and A-R02, each seen
              failing first; the saved runs of 2026-12-18.
How:          by tests written before the fix and run by Claude Code (the author did not write the
              tests); [AUTHOR: say which parts you re-read or re-ran yourself, and which you did not].
Not checked:  any real model; any real website or repository; a real GitHub App or pull request;
              a screen reader; a stranger run; the evaluation pages; open findings A-R01, A-R03 to A-R08,
              A-R10 to A-R12; whether real servers decode the paths B-2 guards against; the provider's
              data handling; DNS rebinding; WebRTC.
Not claiming: that the system is safe, that it is browser-isolated, that it is accessible-by-compliance,
              that the film's targets are met, or that a clean review means a sound project.
Cleared by:   [AUTHOR: a named person for each consequential decision; for this course project that is you]
Verbs:        recorded, tested, inspected, observed. Not "proved" or "established".
Signed or withheld: ____________  ([AUTHOR] name, date)
```

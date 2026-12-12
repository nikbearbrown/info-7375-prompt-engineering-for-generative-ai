# Pre-mortem — Job-Search Agent 5

*Packet document 6 of 10 (Chapter 15). Written before the gate is built and before the supervised run. **Nothing here has been triggered.** Drafted by Claude Code on 2026-12-10 from APPROVAL.md and from what JS4 actually got wrong ([KNOWN-ERRORS](../../js4-plan-evidence-memory/checks/day1-2026-12-05-KNOWN-ERRORS.md)). The controlled failure I will trigger, and my prediction for it, are mine (last section).*

## Expected failures

Each failure has a detector, the person who responds, the response, and what remains after it.

| # | Failure | Where it would come from | How it would be detected | Owner | Response | Residual risk |
|---|---|---|---|---|---|---|
| PM1 | **A stale approval on a changed proposal:** one posting edited, added or removed after I approved | The proposal regenerated, or the file edited | **P2:** the gate recomputes the fingerprint from the proposal file and compares it with the approval's | Me | Refuse (`fingerprint mismatch`); new review | A change that keeps the same bytes is undetectable, but then nothing changed |
| PM2 | **An expired approval** used after 24 hours | Applying late | **P4:** the gate's clock against both expiry times | Me | Refuse (`expired`); new run and proposal | Depends on the machine's clock being right |
| PM3 | **A posting dies after approval** | The employer removes it | **P7:** a fresh listing or an Anthropic lookup | The gate; me | 404: refuse. Inconclusive: defer | **OpenAI removal can never be confirmed** (no lookup endpoint); those items are only deferred |
| PM4 | **An approval for the wrong scope or date** | An approval file from another run | **P3:** scope and date comparison | Me | Refuse | — |
| PM5 | **More items than I can honestly review** | A large proposal | **P5:** batches of at most 10, enforced by the gate; the deferred queue is counted | Me | Defer by batch; never auto-approve | I could still skim 10 items; nothing in code can detect that |
| PM6 | **The agent approves itself** | A code path writing to `approvals/` | A test: the proposal step has no path to `approvals/` | Me (code review) | Fail the build | A test checks code paths, not every possible future edit |
| PM7 | **An eligibility claim made as fact**, for example "Priya can work here" | Treating missing sponsorship text as "eligible", or the OPT assumption as proof | Category and status labels checked by tests; S12's negative-claim check (JS4 entry A) | Me | Mark as unknown or escalate; never assert eligibility | Wording the rules do not recognize |
| PM8 | **A false "not stated" or a keyword-only match passes** | Narrow rules (JS4 found 18 wrong absence claims on Day 1) | The evaluation set (my labels committed first), plus S12 check 8 | Me | Report the disagreement; fix the rule only by a dated entry, never tuned on the evaluation set | New phrasings in fresh postings |
| PM9 | **Text in a posting treated as an instruction** | Injection text in a description | JS4's quoted-untrusted storage and S12's leak check; the paired control in the evaluation set | The agent; me | Flag it as data; same outcome as its control | There is no model in the loop to fool; the risk is in my reading |
| PM10 | **A duplicate action:** an item added twice, or a revoked approval replayed | Re-running apply | Shortlist entries keyed by posting; create-only files; P6 checks revocation | The gate | Refuse the duplicate; log it | — |
| PM11 | **Privacy exposure:** my real résumé, a transcript or my email committed | A mistaken `git add` | The final audit's search, as in JS4 (secrets, paths, email, user name); `local-only/` git-ignored | Me | Do not push; remove it before committing | **Once pushed, it cannot be recalled** |
| PM12 | **Misleading success:** the report says "every shortlisted job is live" or "skipped 61%" without a record | Writing a summary from memory | The claim-to-evidence graph's checker (plan G11) | Me | Mark unsupported, or remove (the orphan claim) | Claims the graph does not list |
| PM13 | **The independent check shares the producer's blind spot** | The same author for both (JS4's 18 absence errors passed S12) | The fresh Claude review (plan G12) and my Gap Account | Me | Name what neither can see | Some gaps no reviewer of that kind can reach |
| PM14 | **A shared-memory conflict during the live run** | Both watchers writing (JS4 saw it twice for real) | JS4's stable lock and stale-write rejection, reused unchanged ([JS4 PREMORTEM.md](../../js4-plan-evidence-memory/PREMORTEM.md)) | The agent | Rebuild once; contention stops the run | Only tested on one machine |
| PM15 | **An off-allow-list or non-GET request** | A coding mistake | `pins.check_url` plus JS2's policy, and their tests | The agent | Refuse; the run stops | — |
| PM16 | **The order is broken under deadline pressure:** code before APPROVAL.md, or a trigger before its prediction | Rushing | `git log` order (plan G0), checked in the final audit | Me | Report it honestly; never rewrite history | It shows only in commit times, which I set |
| PM17 | **The pause is ignored, or fails open:** a step runs while `config/PAUSED` exists, or when the pause state cannot be read | An entry point that forgets to check the pause | Tests: every entry point (the supervised run, approval processing, shortlist changes) refuses while paused, and refuses when the pause state is unreadable | Me | Fail the build; nothing runs | Entry points added after the tests |

## The controlled failure I will trigger

**[YASH: choose one failure above, or another you expect, and write before any trigger:**
- **what you expect to happen;**
- **which independent check should catch it, and why that check fails differently from what produced the failure;**
- **what a reviewed recovery would look like.**

**Commit this section on its own before plan step G10. Suggested candidates: PM1 (a changed posting after approval, caught by the gate's fingerprint recomputation) or PM3 (a posting dying after approval, caught by the P7 liveness check).]**

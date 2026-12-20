# 10 — Transfer reflection and decision

*Sections 1–3 were drafted by Claude Code from the records of 2026-12-20. Sections 4–6 and "Why that part stays
Varnika's" are Varnika's own words, written in chat on 2026-12-20 at about 16:50 Eastern and entered by Claude Code word
for word (one typo fixed: "he decisions" → "The decisions"). Claude Code's recommendation in section 2 is a
recommendation; section 4 is her decision.*

## 1. What the record says, before the decision

| For relying on it | Against relying on it |
|---|---|
| It skipped 1,015 of 1,072 postings today (94.7%), each with the rule that failed, and still skips all 25 of JS5's real must-skip items ([../eval/RESULTS.md](../eval/RESULTS.md); claims C4, C7) | The labels behind the held-out result are **one Claude judge's**, not a person's. On the held-out set, H1 (authorization and location cases) is **not tested**: none was drawn. H2 **cannot fail** with its one FIT posting. 9 of the 11 postings were already in an earlier fetch (C16) ([../eval/PLAN.md](../eval/PLAN.md), Amendments 2 and 3) |
| The controlled failure happened as predicted: JS5's gate wrote a list from a forged decision, the independent trail audit failed it on T3, and the final gate refused the same file (A1a, A1b) ([../controlled-failure/README.md](../controlled-failure/README.md); C10) | **No real decision has gone through the final gate.** Proposal `b34b48a4…` is pending, so the trail audit has never passed a real list. On JS5's genuine list it can only say "cannot confirm" (FINDINGS F6). And the gate's terminal check does not stop code that runs as the same user: the agent could import the gate, or open a pseudo-terminal (review finding 2) |
| The plain `decide` and `apply` commands refused Claude Code's shell; nothing was written ([../evidence/claude-shell-cli-decide-apply-refused.txt](../evidence/claude-shell-cli-decide-apply-refused.txt)). The trail audit now also fails a list edited after a genuine apply (review finding 3) | Today's shortlist is 45 postings, **all from Palantir**, and 31 carry an escalation flag (C15). Mostly it hands the candidate questions only she can answer |
| The packet's main numbers are recomputed from the records ([../CLAIMS.md](../CLAIMS.md), 16 claims), and the README ran from a clean clone on Python 3.9.6 and 3.12.14 ([../STRANGER-RUN.md](../STRANGER-RUN.md)) | Three constructed postings get through on purpose (a Toronto "CA" read as California, years written in words, an injection that reaches review as an ordinary item; posting text cannot make a decision), and the flag over-cautiously blocked one FIT (FINDINGS F4) |
| | The clean-clone run found a bug that would have broken every fetch on Python 3.12 (F9). It is fixed, but no live fetch has run on 3.12. Today's fetch ran without the per-fetch yes APPROVAL.md v1.2 asks for ([05-gates.md](05-gates.md), G3). The persona is fictional: nothing here shows the agent is right for a real candidate |

## 2. The four options (Claude Code's comparison)

| Option | What it would mean here | What the record says |
|---|---|---|
| **Ship** | rely on it to choose the postings to apply to | not supported: the held-out H1 is untested, the labels are a model's, and no real decision has been audited |
| **Narrow** | use it as a first filter and a proposal maker; every list still goes through the gate; the candidate reads every flagged posting herself | supported by the skip rate, the 25 must-skip items, the gate's refusals and the trail audit catching the forged list |
| **Defer** | wait for a real decision through the final gate and a passing trail audit, and for human labels on a held-out set | reasonable for the gate itself, which is tested on seeded and constructed cases only |
| **Stop** | stop using it | not indicated: nothing in the record shows harm, and nothing is written or sent without the gate |

**Claude Code's recommendation: NARROW**, with the final gate counted as **deferred** until Varnika makes one real
decision with `decide` and `apply` at her terminal and `python3 -m final.trail` passes it. This is the same decision as
JS5's (NARROW), and the record gives no reason to widen it.

## 3. The driver's seat

| Part | What Claude Code did | What Varnika did |
|---|---|---|
| The project and its rules | — | chose the job-search agent (2026-11-23); in JS1–JS5 chose the boards, the fictional persona, the rule R1–R5, the labeling rule, 53 of the 62 JS3 audit labels, the pass lines, budget 10 and expiry 24 hours |
| Today's scope | asked four questions with options | answered them: local commits only, close JS5's gaps, a live run today, no stranger. Then delegated the rest ("please do everything on your own") |
| The gate contract and tests | wrote CONTRACT.md, the eval plan, the 10 deliberate cases and the prediction before any code; wrote 17 tests failing first, then the code; later 1 regression test (F3), 2 for F9 and 8 for the review findings, each failing first | the rules it carries are hers from JS5 (only Varnika M decides; budget 10; 24 hours). **She did not review today's contract, tests or code** |
| Running it | the live fetch, the proposal, the held-out draw, 17 judge calls, the controlled failure, the evaluation, the clean-clone runs, the review | none of today's runs |
| Deciding | nothing: its `decide` and `apply` were refused | **pending**: the gate decision on proposal `b34b48a4…` is hers alone |
| Judging the review | checked each finding against the files and proposed a judgment ([../review/JUDGMENTS.md](../review/JUDGMENTS.md)) | read each finding and the checks, and judged all 10 genuine, with one part of finding 5 not supported (about 16:35) |
| Signing | does not sign | **withheld** ([09-audit-note.md](09-audit-note.md), section 6) |

**Why that part stays Varnika's.** *(Her words.)*

> The decisions stay mine because I am responsible for the outcome. An agent can organize information and suggest
> options, but it cannot replace my judgment or take responsibility for decisions made in my name.

## 4. Varnika's decision: ship, narrow, defer or stop

> My decision is NARROW. I would use this agent as a first filter and proposal maker, but I would not let it
> automatically decide which jobs to apply to. The results show that it can skip many unsuitable postings and catch
> the must-skip cases, but the held-out evaluation has limitations and the candidate is fictional. A person should
> review every flagged posting and make the final decision.

## 5. One task Varnika will hand to an agent more readily after this work

> I would let an agent collect job postings, organize them, and apply my written filtering rules, as long as I can
> inspect the results and it cannot make application decisions or take actions without my approval.

## 6. One task Varnika will keep practicing herself

> I will keep practicing reviewing job descriptions and deciding whether a role matches the actual requirements,
> because a model can miss important details and cannot understand all of a person's priorities.

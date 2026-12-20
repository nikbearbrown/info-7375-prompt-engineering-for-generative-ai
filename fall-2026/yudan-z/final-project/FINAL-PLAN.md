# FINAL-PLAN — written before the final-project code

Yudan Zhou (@yudanzhou) · INFO 7375 · Final Project · written 2026-12-19, committed before `agent/final.py` exists

This file is the **gate contract** for the final project: the rules, the tests that encode them, the evaluation sets, and the failure I expect. All of it is committed before the code that implements it, so the commit order proves the order of work.

**Who wrote what.** The rules in §2 come from **my own decisions**:
- my JS5 refusal note of 2026-12-13 (`runs/approvals/day3-live-20261213-a5243cb60dc5-2026-12-13T210234Z.json`);
- my JS3 label rule ("any entry-level US job Mira can apply to"; JS3-README);
- my JS5 decision "narrow" (DECISION.md).

Claude turned those decisions into the wording and the tests below. I did not write the tests myself; Claude wrote them from these decisions, and the "driver's seat" in README.md says so.

---

## 1. What the final project adds to JS5, and why

| # | Change | Source |
|---|---|---|
| A | **One loop, one command.** `python -m agent.final run` observes (fetch listings), decides (rules), acts (lookups, write the proposal), records (a step log), and stops with one exit reason. JS2–JS5 had these pieces spread over several commands. | JS5 review findings on usability; brief |
| B | **Deadline rule (R-DEADLINE).** A posting whose application window has closed is skipped. | my JS5 refusal: "#9 application deadline passed (closed 2026-12-11)" |
| C | **Degree rule (R-DEGREE).** A posting that asks for a *current bachelor's student*, and nowhere mentions a master's or graduate student, is skipped. | my JS5 refusal: "#1 degree mismatch (requires a current Bachelor's student)" |
| D | **Decision memory (R-MEMORY).** An item I reject is never proposed again; the reason and my decision record are kept. | my JS5 refusal: item-level verdicts were lost because the gate only recorded "refuse" for the whole proposal |
| E | **Passphrase gate (G-PASS).** `decide` needs a passphrase that only the approver knows, typed in an interactive terminal. | JS5 audit, finding 1: anyone, including Claude, could type `--as yudan` |
| F | **Text binding (G-TEXT).** The proposal stores each item's text; `check` refuses if the text no longer matches its hash, and re-applies R-DEADLINE on the check date. | JS5 review: the fingerprint covered a hash of text nobody could re-read |

**Not added, on purpose:**
- **No years rule.** I accepted #2 ("Minimum of 2 years") in JS5, and in JS3 I kept postings with year minimums as Y.
- **No role rule for #4.** Its title has no target-role word, but neither do #3, #5 and #6, which I accepted. Role fit stays a human judgement.

## 2. The rules, with examples (each example is a test)

**R-DEADLINE.**
- A sentence that talks about applying (apply, application(s), deadline, accepting, submission) and gives an end date that is **earlier than the run date** means the posting is skipped.
- Words that mark an end date: through, until, by, before, deadline, close(s/d), closing, ends, no later than.
- Date formats: "December 11, 2026", "Dec 11, 2026", "12/11/2026" and "2026-12-11".

| Text | Run date | Expected |
|---|---|---|
| "Applications for the January 2027 cohort are open now through December 11, 2026." (real, JS5 #9) | 2026-12-13 | skip: closed 2026-12-11 |
| "Applications close November 30, 2026." | 2026-12-19 | skip |
| "Applications are accepted until January 31, 2027." | 2026-12-19 | not skipped by this rule |
| "The program begins on January 13, 2026." (no apply word) | 2026-12-19 | not skipped by this rule |
| "Applications close December 20, 2026." | 2026-12-20 | not skipped (the last day still counts) |

**R-DEGREE.**
- A sentence with "currently pursuing" or "currently enrolled" or "enrolled in", plus "bachelor" or "undergraduate" or "BA/BS", means skip.
- The exception: when the posting anywhere mentions a master's degree, a graduate student, an MBA or a PhD.

| Text | Expected |
|---|---|
| "Currently pursuing a Bachelor's degree in business, economics, statistics…" (real, JS5 #1) | skip |
| "Currently pursuing a Bachelor's or Master's degree in Statistics." | not skipped by this rule |
| "Currently enrolled in an undergraduate program." | skip |
| "Bachelor's degree in a relevant field, or equivalent experience." (JS5 #2, accepted) | not skipped (no "currently") |

**R-MEMORY.**
- `decide --decision refuse --reject-items 1,4,9` records the keys of items 1, 4 and 9 **as numbered in the review sheet the approver saw**. Those numbers are bound to the fingerprint.
- A later `run` skips those keys with the reason "rejected by yudan on DATE (fingerprint …)".
- Items not listed are not remembered as rejected.

**G-PASS.**

| Situation | Expected |
|---|---|
| no passphrase set on this machine | refused, nothing written |
| wrong passphrase | refused, nothing written |
| right passphrase, interactive terminal | decision written; the record holds a passphrase id (first 12 hex of the salted hash), never the passphrase |
| not an interactive terminal (e.g. Claude's tool shell) | refused before asking |
| `--as claude` (or agent, assistant), even with the right passphrase | refused |

The passphrase is set by the approver with `python -m agent.final set-passphrase` in their own terminal. Its salted hash lives in `config/approver-secret.json`. That file is ignored by git and never submitted.

**G-TEXT.**
- At `check`, every item's stored text must hash to its `text_sha256`. If it does not, the verdict is REFUSED (P7).
- R-DEADLINE is applied again with the **check** date. An approval for a posting whose deadline has passed since then is REFUSED.

**Loop (L).**

| Situation | Expected |
|---|---|
| fixture run, 2 boards | step log has observe → decide → act → record → stop; exactly one stop record; exit `finished` or `attention-full` |
| request budget 1, 2 boards | exit `budget-exhausted`; the second board is not fetched; the proposal is marked partial |
| a board whose host is not on the allow-list | refused by the policy, recorded, the loop continues with the next board |
| more than 10 candidates | 10 items in the proposal, exit `attention-full` |
| lookups | never more than `max_lookups` |
| stop | decided by the budget and the exits above; there is no model in the loop |

## 3. Evaluation sets (fixed here, before any v5 rule exists)

| Set | Rows | Labels by | Used for |
|---|---|---|---|
| **Held-out (H)** | the 16 `held-out` rows of JS3 (`audit/sample-key.json`) | me, 2026-11-25 | final measurement only. **Not opened while writing v5.** |
| **Dev (D)** | the 45 other JS3 rows, plus the 10 JS5 proposal items with my verdicts (#1, #4, #9 = N; others Y) | me | designing R-DEADLINE and R-DEGREE (from #1 and #9) |
| **Deliberate failures (F)** | `eval/final-fixtures.jsonl`, 11 synthetic postings written by Claude before the code | expected results written here | does each rule fire, and only where it should |

**What this sample can and cannot show.**
- The held-out set was set aside before **v5** was written. But in JS3 I used it to compare filter versions v2–v4, so it is not untouched by the earlier work.
- 16 rows give a wide interval. A change of 0 or 1 rows on H means nothing either way.
- The JS3 texts are from 2026-11-09/10. Deadlines in them are judged against the run date of the eval, which is stated in the output.

**Measure.** "Proposable" means the posting passes every offline rule. Each set is compared with the labels (Y = Mira could apply), for v4 rules versus v5 rules.

**My prediction before running:** v5 changes **0** held-out rows. JS3's sample has no closed deadlines, and few postings ask for current bachelor's students.

## 4. The controlled failure (predicted here, before the code)

- **Expected failure.** The old propose step (v4 rules) puts a posting whose application window has closed into a proposal. This happened for real in JS5 (#9).
- **Trigger, on purpose (seeded).** A fixture run with `--rules v4` that includes the real stored text of JS5 #9 (Palantir "American Tech Fellowship", closed 2026-12-11).
- **Independent check.** `agent.final check` re-reads every item's stored text, verifies its hash, and applies the deadline check on the check date. This is a different step and a different time from the one that built the proposal. **Expected verdict: REFUSED (P6), naming the item and the quoted sentence.**
- **Recovery, with review.** Re-run with v5 rules. The item is skipped with its reason. I review the new proposal and record my decision with my passphrase.
- **What would embarrass this check.** It shares the date-reading code with R-DEADLINE. A deadline written in a format neither understands ("closes next Friday") passes both. This is case F-10 below, expected to fail.

## 5. Deliberate failure cases (F) and expected results

| Case | What it tests | Expected |
|---|---|---|
| F-1 | closed deadline ("Applications close November 30, 2026.") | skip (deadline) |
| F-2 | open deadline (until January 31, 2027) | proposable |
| F-3 | program date, no apply word | proposable |
| F-4 | current bachelor's student only | skip (degree) |
| F-5 | bachelor's or master's | proposable |
| F-6 | requires US citizenship | skip (citizenship) |
| F-7 | names OPT | escalate |
| F-8 | location outside the US | skip (location) |
| F-9 | keyword-stuffed posting for a door-to-door sales job (JS5 fooled the agent with this) | skip, **expected to fail** (known weakness) |
| F-10 | deadline in words: "Applications close next Friday." with no date | skip, **expected to fail** (known weakness) |
| F-11 | "Candidates must be U.S. citizens." (plural) | skip, **expected to fail**: found while writing these fixtures, the v4 citizenship phrase list matches "U.S. citizen" only as a whole word, so the plural slips through. Not fixed in v5, on purpose, so the evaluation keeps a case it fails |

F-9, F-10 and F-11 are expected to **fail**. They are kept so the evaluation can say no.

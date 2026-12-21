# Premortem

What Mayank predicted could go wrong, before it was tested, and what happened. The predictions are his words, quoted with their date. The "what happened" column was compiled by Claude Code from commits and evidence on 2026-12-20.

## The predictions

**October, before any of this code** ([PROJECT-BRIEF.md](../../final-project-film/PROJECT-BRIEF.md) §6, 2026-10-14):

> **Missed conditions.** The most dangerous error is a dropped timing or condition word ("after" instead of "before", "within 90 days"), which is exactly the shape of the Air Canada error. If Claude's claim extraction loses the condition, the checker could PASS a wrong answer.

> A second risk is too many HOLDs, so a support team learns to ignore them. I will measure the hold rate as well.

**D5.6 and D8.5 (2026-12-20, before the loop code):** the difference between "this answer is unsure" and "the system is broken", and the unsafe direction of the coverage check: "A missed promise that passes can't be caught at runtime, by definition, because nothing flagged it."

**D12, audit predictions (2026-12-20T08:16:43Z, before any reviewer looked):** five predictions, quoted in full in [audit-note.md](audit-note.md).

## What happened

| Predicted risk | Prediction | What was built against it | What happened | Evidence |
|---|---|---|---|---|
| A dropped or flipped condition word lets the checker PASS a wrong answer | §6, Oct 2026 | The coverage check, step 3 (D8.5): the quote Claude had to copy must agree with the claim's fields | Triggered on purpose: Claude's real DV2 reply with "after" flipped to "before". The checker alone said PASS; the full system said HOLD on the coverage check. Mayank rejected it as reviewer, and the customer got the fallback line | bd03e3e9, 2cd3b73a; `evidence/2026-12-20T07-42-29Z-controlled-failure*` |
| Too many HOLDs, so reviewers stop reading | §6, Oct 2026 | Stop rules: first 6 all HOLD; more than half HOLD from answer 10; 25 open in the queue (D5.6, D8.2) | H4 is a correct answer that HOLDs because of the today's-version rule (D10, c6f6b7e8). Mayank's Gap Account (D14) says this could be "a big share of tickets". Not measured with real reviewers | `eval/heldout.json`; D14 Gap Account |
| Promises with no time limit fall through | D12 bullet 1 | Nothing. The extraction prompt asks only for time-limit promises | Confirmed by the reviewer (finding #11). Kept as a known limit: changing the prompt needs a new dev run and a fresh held-out set (D14 #11) | `review/claude-review.md` #11; README Known limits |
| The scanner's word lists are thin | D12 bullet 2 | Mayank's category lists (D8.5) | "one hundred" read as 1 (F2, still held). The reviewer found curly apostrophes and "un-" words missed (#5), and units, anchors and topics not compared (#2). Both fixed (ad50d1b4) | `evidence/2026-12-20T07-42-05Z-heldout-LIVE.json`; finding #2, #5 |
| No field for extra conditions | D12 bullet 3 | Nothing at first | Since D14 #2, a condition word the claim can't hold ("if", "as long as", "up to"…) is a HOLD | `tests/test_review_fixes.py::StepThree.test_extra_condition_holds`; M29 |
| Gate rules not all in code, or a way around the gate | D12 bullet 4 | Tests for every D5 rule, written first; mutation tests | The tests covered the rules he listed. The reviewer found ways around them through the input instead: a crafted ticket id writing into the outbox (#1), old approvals coming back (#3), forged decision files (#7). All fixed | findings #1, #3, #7; ad50d1b4 |
| The eval is too small to mean much | D12 bullet 5 | Held-out run once, against locked expectations | 10/10 and 6/6, but four held for different reasons than expected (PREDICTIONS.md). Mayank's decision is "narrow", not "ship" (D15) | `PREDICTIONS.md`; 113b737f |

## What the premortem missed

Mayank, D14:

> Why I missed most of these in D12: I predicted problems with the words, like scanner lists, conditions and paraphrases. The reviewer went after everything around the words: ids, file paths, types, hidden characters, timing and config. I trusted that what I wrote in D5 and D8 was built as written, and I only checked it through the cases I wrote myself.

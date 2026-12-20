# Audit note

Three records side by side:
- Mayank's audit predictions, made before any reviewer looked (D12).
- The independent reviewer's 14 findings ([review/claude-review.md](../review/claude-review.md)).
- Mayank's verdict on each finding (D14), and what was done.

The verdict quotes are his. The "done" column was compiled by Claude Code on 2026-12-20 from commits and tests.

## 1. Predictions before the review (D12, 2026-12-20T08:16:43Z)

> - Non-time promises fall through. The extraction prompt only asks for time-limit promises, which is why H7 held under the "no claims" rule. In a draft like "Refunds can be requested within 90 days of purchase, and your second bag is free", Claude extracts the refund claim. "free" isn't on any scanner list, so I expect the bag promise to PASS without being checked. That's an unsafe miss, not just a weak spot.
> - The scanner lists are thin and buggy. "one hundred" reads as 1, the "No" in "No problem" gets flagged, and paraphrases with no keyword depend completely on Claude reading them right, like F1 did. I expect a reviewer to find more holes like "from purchase" vs "of purchase", "months", or "a couple of days".
> - No field for extra conditions. The contract has no other_conditions, so F6 only held because Claude happened to split it into two claims. If Claude puts both conditions in one claim with one amount, the second condition could vanish. Whether the coverage check would still catch it depends on the quote.
> - The gate rules from D5 may not all be in code. I've only seen reject run. I expect a reviewer to find that some of the rules I wrote aren't actually enforced: approval expiring after an hour or on a policy change, single-use approvals, the restart note, the queue cap, writing the log before the action. They might also find a way around the gate, like writing straight into the outbox or editing files in the runs folder.
> - The eval numbers are too small to mean much. 10 held-out and 6 failure cases can't support a miss rate. H4 is a known false HOLD from the today's-version rule on refunds. The cost also needs explaining: 16 calls at $2.79 is about $0.17 a call, which is more than I'd expect for short drafts, so the budget cap should be checked against that.

## 2. The review

- **Reviewer:** a separate Claude Code subagent. It was given the code, the README and the decisions, but not D12.
- **Re-checked:** Claude Code re-ran the reproductions of the three high findings, and all three reproduced (7d8ce83b).
- **Who:** the reviewer is a model, not a person. Mayank's Gap Account names this: "the people and models checking the system aren't fully independent of the ones who built it. The stranger run is the only check here that comes from someone outside."

## 3. Verdicts and what was done

His rule (D14): "anything where a wrong promise can reach a customer gets fixed, and anything that crashes or blocks the run gets fixed. Each fix starts with a test written from the finding, then the code. The held-out set doesn't get re-run."

The tests were committed first (d9dbe71c); 43 of 45 failed before the fix. The fixes followed (ad50d1b4), and then 146 tests passed with 53 of 53 mutations caught. Evidence: `evidence/2026-12-20T09-1*-review-fix*`, `evidence/2026-12-20T09-27-12Z-*`.

| # | Sev. | Finding (short) | Predicted in D12? (his words, D14) | Verdict | Test (tests/test_review_fixes.py unless noted) | Mutations |
|---|---|---|---|---|---|---|
| 1 | high | A crafted ticket id writes into the outbox | "I half predicted it in D12 … but I was thinking about someone editing files, not the input itself" | Fixed | `TicketIds` | M22, M23, M24 |
| 2 | high | Step 3 compares too little (unit, anchor, topic, second promise) | "I missed it … I assumed the comparison was built the way I wrote it" | Fixed | `StepThree` | M25–M31 |
| 3 | high | Old approvals come back after a defer or a policy revert | "Partly predicted in D12 (expiry on policy change)" | Fixed | `OldApprovals` | M37, M38, M39 |
| 4 | med | Two actions on one ticket at the same moment | "Not predicted" | Known limit: "the gate assumes one operator at a time" | README Known limits | — |
| 5 | med | Curly apostrophes and "un-" words missed | "Not predicted, since I only tested straight apostrophes" | Fixed | `Negation` | M32, M33 |
| 6 | med | A hidden `\r` hides part of the draft on screen | — | Fixed | `HiddenCharacters` | M34, M35, M36 |
| 7 | med | A forged decision file is accepted | — | Fixed. Known limit: "someone who can edit both the log and the state files can still forge one" | `ForgedDecisions` | M40, M41 |
| 8 | med | Bad input crashes the run | "I didn't predict it because I thought 'broken output' meant broken JSON" | Fixed | `BadInput` | M42–M45, M47 |
| 9 | med-low | "2026-9-01" hides a newer policy version | "Not predicted, because I trusted the policy files" | Fixed | `PolicyDates` | M46, M47 |
| 10 | med-low | An edit escapes the 24-hour limit | — | Fixed | `EditKeepsHoldTime` | M48, M49 |
| 11 | low | A promise with no keyword passes | "I predicted it in D12 #1" | Known limit, the first thing after submission | README Known limits | — |
| 12 | low | Caps write STOPPED; dollar cap unset | — | Fixed. Cap $10 in D14, corrected to $15 in D15 (8b46a414) | `Caps` | M50, M51 |
| 13 | low | A string allowlist lets in single letters | — | Fixed | `Allowlists` | M52 |
| 14 | low | Three tests don't test what they claim | — | Fixed | `scripts/test_targets.py`: the old versions pass on broken code, the new ones fail | M19, M20, M21 |

"—" means his D14 verdict does not say whether he predicted it.

**Found by Claude Code while fixing, not by the reviewer (EXTENSION):**
- Two decisions on one screen in the same second shared an id, so the second overwrote the first. A test for the defer rule was passing only because of this. Fixed (`OldApprovals.test_EXTENSION_two_decisions_in_one_second_keep_separate_ids`, M53).
- After the fix, mutation M38 survived. One test was then added after the code, and its docstring says so.

**What the fixes did not touch:** the held-out result. It stays the result for the code at 113b737f. The fixes came after it and were not checked against the held-out set (D14).

## 4. What the review could not check

Mayank's Gap Account (D14) lists what no code review can see: whether the today's-version rule is right for refunds, whether anyone follows up after the fallback line, untested thresholds, whether supervisors read the screen, how real drafts differ from his 24, speed and cost, whether the policy records are right, why the system leans toward HOLD, and shared blind spots. It is quoted in full in [notes/decisions-mayank.md](../notes/decisions-mayank.md) D14.

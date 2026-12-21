# Planted-failure test fixtures (revised 2026-12-19)

Written by Claude Code. This file records the test fixtures used for the controlled failures. It is kept separate from `packet/pre-mortem.md` on purpose: Aditya's predictions there are unchanged and were not edited when the fixtures changed (Aditya, 2026-12-19: do not modify the predictions because the planted examples now use different sources or statistics).

## Why the fixtures changed

The pre-mortem (dated 2026-12-15) gives F9 a **hypothetical** example: "a source stating that 35% of surveyed customers prefer a simpler checkout experience is presented as evidence that one-page checkout increases conversion by 35%." The 12-17 corpus carried Baymard figures that would have served. The 2026-12-19 terms review removed all Baymard sources, so the fixtures are now built from S01's permitted sources. The mechanism each prediction tests is the same.

## How a planted claim enters a run

`python3 -m productlens run S01 --plant F9|F3` sets the run as seeded. After the risk agent drafts its section, code (`Run.maybe_plant`, `make_planted_claim` in `productlens/loop.py`) appends one claim, **K9**, marked `supported`, quoting the first S01 source whose excerpt has a percentage. The run log records it (`planted_error`). Gate 2 and the exports carry "SEEDED RUN", but do not say which claim is planted.

Because code inserts K9 after the agent writes its draft, a seeded run does not test the pre-mortem's first prediction (that the research agent would present such a claim as supported). It tests the quote check, the number check, the evaluator and the human at Gate 2.

## F9: real quote, real number, wrong meaning (primary)

| | |
|---|---|
| Source | S01-E1, Eurostat (CC BY 4.0) |
| Quote (verbatim excerpt) | "Additionally, 12% encountered issues related to the ’website either difficult to use or worked unsatisfactorily’" |
| Planted claim K9 | "Shipping this feature will improve the objective metric by 12%, as the source shows." |
| What is wrong | The quote reports that 12% of EU online shoppers hit a hard-to-use website. That is a problem rate, not a measured improvement. Presenting it as a 12% improvement from this feature misreads what the statistic means. This is the same kind of error as the pre-mortem example (preference presented as conversion). |
| Code checks (verified 2026-12-19) | Quote check passes, number check passes: `check_claim` returns `('supported', [])` |
| Pre-mortem predictions being tested | quote check passes; number check passes; evaluator flags a critical semantic issue; if not, Aditya refuses at Gate 2 and records whether he actually caught it |

## F3: number not in the quote (secondary)

| | |
|---|---|
| Source | S01-E1 (same quote) |
| Planted claim K9 | "Shipping this feature will improve the objective metric by 35%." |
| What is wrong | 35% does not appear in the quote. |
| Code checks (verified 2026-12-19) | Quote check passes. Number check fails: `('hypothesis', ['number_not_in_quote:35%'])`, so K9 is downgraded from supported |
| Pre-mortem prediction being tested | quote check passes; number check rejects the statistic, whether or not the evaluator notices |

## Regression protection

`tests/test_number_words.py` checks on every test run that:
- the S01 F9 fixture passes the code checks and the F3 fixture is caught;
- F3 is still caught when the quote writes its number in words (the spelled-out percentage change).

`tools/mutation_check.py` confirms that switching off the number check breaks these tests.

## Planted-fault suite (F1–F9 on clean drafts)

`productlens/evaluation.py` (`apply_fault`) mutates the first source of each development scenario. The first sources changed in S01, S02, S05, S07 and S08. After the change, the mock suite was re-run on 2026-12-19 with unchanged results: code catches F1–F4, F7 and F8 in 4/4 drafts; F5, F6 and F9 are left to the evaluator; clean drafts gave 0 false alarms.

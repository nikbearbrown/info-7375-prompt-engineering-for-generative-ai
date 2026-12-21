# Score of run 2026-12-14-dev-2 (development) by the student's rule 10

Written by `python3 -B -m fineprint score` (`fineprint/score.py`); nothing here is typed by hand.

**Result: FAIL.** The run fails rule 10 on: Agreement, Unsupported clearances. Not checked: Deliberate failure cases.

- **Labels: pass.** `labels/labels.tsv` (SHA-256 `fd6353b4d54684654cd47a1307298a11afd49aa475e44a7c9b4422750b3b1b73`) is the file the run recorded before it read any posting.
- Prompt: fp-1, SHA-256 `6abaa9408df8589a0f4944ca8e2fd5e51cb81cd761069721cbcafa1a0eba6a81`.

## Rule 10, line by line

- **Agreement: fail.** 13 of 18 scored rows agree; 17 needed (90%, rounded up). Rows the student labelled needs a person, left out of the denominator: 12 (L02, L05, L12, L14, L22, L34, L37, L39, L41, L47, L50, L55). Misses: L06 (label worth a look, Fine Print needs a person); L29 (label ruled out, Fine Print worth a look); L36 (label ruled out, Fine Print worth a look); L42 (label ruled out, Fine Print worth a look); L60 (label ruled out, Fine Print needs a person).
- **Accepted misquotes: pass.** The independent recheck found every accepted quote in the saved postings (51 rechecked).
- **Unsupported clearances: fail.** L29 (label ruled out, Fine Print worth a look); L36 (label ruled out, Fine Print worth a look); L42 (label ruled out, Fine Print worth a look); L29 experience (label either_or, Alex does not meet it; recorded by Claude, and Fine Print said worth a look); L36 experience (label required, Alex does not meet it; recorded by Claude, and Fine Print said worth a look); L42 experience (label required, Alex does not meet it; recorded by Claude, and Fine Print said worth a look).
- **False exclusions: pass.** 0; at most one is allowed.
- **Deliberate failure cases: not checked.** No deliberate run was given (--deliberate).

## Beside the bar (reported, not scored)

- Escalations (the loop ended escalated): 0.
- Fine Print's needs a person: 14 of 30 (L02, L05, L06, L12, L14, L22, L34, L37, L39, L41, L47, L50, L55, L60).
- Postings Fine Print did not read: 0.
- Misreads (a record's strength differs from the label's): 7 (L04 experience; L29 experience; L30 experience; L30 education; L36 experience; L38 education; L42 experience); with rule 3's flag, counted apart: 0.
- Abstentions: 219; where the label states a requirement: 14 (L05 experience, label required; L06 experience, label required; L14 experience, label required; L15 experience, label required; L22 experience, label required; L34 experience, label required; L37 experience, label required; L38 experience, label required; L39 experience, label required; L39 work_authorization, label required; L41 experience, label required; L47 experience, label required; L50 experience, label required; L60 location, label required).
- Label conventions (the student's answer 3, labels/conventions.json): answered; the meets cells of not_stated rows were checked against them.

| Stratum | Rows | Scored | Excluded (needs a person) | Agreed |
|---|---|---|---|---|
| keep | 4 | 2 | 2 | 2 |
| fill | 11 | 7 | 4 | 5 |
| reject | 15 | 9 | 6 | 6 |

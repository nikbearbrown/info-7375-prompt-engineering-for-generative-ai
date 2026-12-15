# Score of run 2026-12-14-heldout-1 (held-out) by the student's rule 10

Written by `python3 -B -m fineprint score` (`fineprint/score.py`); nothing here is typed by hand.

**Result: FAIL.** The run fails rule 10 on: Agreement.

- **Labels: pass.** `labels/labels.tsv` (SHA-256 `fd6353b4d54684654cd47a1307298a11afd49aa475e44a7c9b4422750b3b1b73`) is the file the run recorded before it read any posting.
- Prompt: fp-3, SHA-256 `ec8b4de874c2b2e5aaad554bb14443b88f2c36519b5faeaaa3b8f32bf55f88ad`.

## Rule 10, line by line

- **Agreement: fail.** 17 of 19 scored rows agree; 18 needed (90%, rounded up). Rows the student labelled needs a person, left out of the denominator: 11 (L07, L11, L21, L23, L27, L33, L35, L49, L52, L58, L59). Misses: L01 (label ruled out, Fine Print needs a person); L53 (label worth a look, Fine Print needs a person).
- **Accepted misquotes: pass.** The independent recheck found every accepted quote in the saved postings (57 rechecked).
- **Unsupported clearances: pass.** None.
- **False exclusions: pass.** 0; at most one is allowed.
- **Deliberate failure cases: pass.** Every planted fault was caught (6 cases).

## Beside the bar (reported, not scored)

- Escalations (the loop ended escalated): 0.
- Fine Print's needs a person: 13 of 30 (L01, L07, L11, L21, L23, L27, L33, L35, L49, L52, L53, L58, L59).
- Postings Fine Print did not read: 0.
- Misreads (a record's strength differs from the label's): 3 (L11 education; L20 education; L48 experience); with rule 3's flag, counted apart: 0.
- Abstentions: 213; where the label states a requirement: 9 (L01 experience, label required; L01 graduation_window, label required; L01 start_date, label required; L11 location, label required; L19 experience, label required; L49 experience, label required; L53 experience, label required; L58 experience, label required; L59 experience, label required).
- Label conventions (the student's answer 3, labels/conventions.json): answered; the meets cells of not_stated rows were checked against them.

| Stratum | Rows | Scored | Excluded (needs a person) | Agreed |
|---|---|---|---|---|
| keep | 4 | 1 | 3 | 0 |
| fill | 11 | 9 | 2 | 8 |
| reject | 15 | 9 | 6 | 9 |

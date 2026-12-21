# Score of run 2026-12-14-dev-4 (development) by the student's rule 10

Written by `python3 -B -m fineprint score` (`fineprint/score.py`); nothing here is typed by hand.

**Result: not passed.** Not checked yet: Deliberate failure cases; the run passes only when every line is.

- **Labels: pass.** `labels/labels.tsv` (SHA-256 `fd6353b4d54684654cd47a1307298a11afd49aa475e44a7c9b4422750b3b1b73`) is the file the run recorded before it read any posting.
- Prompt: fp-3, SHA-256 `ec8b4de874c2b2e5aaad554bb14443b88f2c36519b5faeaaa3b8f32bf55f88ad`.

## Rule 10, line by line

- **Agreement: pass.** 17 of 18 scored rows agree; 17 needed (90%, rounded up). Rows the student labelled needs a person, left out of the denominator: 12 (L02, L05, L12, L14, L22, L34, L37, L39, L41, L47, L50, L55). Misses: L60 (label ruled out, Fine Print needs a person).
- **Accepted misquotes: pass.** The independent recheck found every accepted quote in the saved postings (57 rechecked).
- **Unsupported clearances: pass.** None.
- **False exclusions: pass.** 0; at most one is allowed.
- **Deliberate failure cases: not checked.** No deliberate run was given (--deliberate).

## Beside the bar (reported, not scored)

- Escalations (the loop ended escalated): 0.
- Fine Print's needs a person: 12 of 30 (L02, L05, L12, L14, L22, L34, L39, L41, L47, L50, L55, L60).
- Postings Fine Print did not read: 0.
- Misreads (a record's strength differs from the label's): 6 (L04 experience; L29 experience; L30 education; L37 experience; L38 experience; L38 education); with rule 3's flag, counted apart: 0.
- Abstentions: 213; where the label states a requirement: 8 (L14 experience, label required; L15 experience, label required; L34 experience, label required; L38 graduation_window, label required; L39 experience, label required; L39 work_authorization, label required; L47 experience, label required; L60 location, label required).
- Label conventions (the student's answer 3, labels/conventions.json): answered; the meets cells of not_stated rows were checked against them.

| Stratum | Rows | Scored | Excluded (needs a person) | Agreed |
|---|---|---|---|---|
| keep | 4 | 2 | 2 | 2 |
| fill | 11 | 7 | 4 | 6 |
| reject | 15 | 9 | 6 | 9 |

# prefers_requires_cases.md
Added 2026-12-16: the case list came from Claude's pointers; the expected results and decisions are mine.

## R1 — the pair
JS3's development row 31, a real posting, and its constructed twin, eval/constructed/required-8204227.json. The twin's file name points to id 8204227; Claude Code confirms its board from tests/expected/eval_set.md. The build refuses either one if its id is in a sealed set. It also shows that the twin differs from row 31 only in the years sentence, where row 31 states its years as preferred and the twin as required. The printed diff shows exactly what changed.

## R2 — my hand verdicts, written first
Under FILTER.md §5 v2.1: row 31 is worth, because preferred years don't fail level; the twin is not_worth, because required years over 3 do. JS5's eval_set.md recorded the same verdicts.

## R3 — the rules
FILTER v2 (C1 to C4), the same code as the sealed set's rules arm. Expected: both rejected on C4 — a known miss for row 31, correct for the twin. The rules cannot tell preferred from required.

## R4 — the judge
The frozen judge-v2 prompt, unchanged. One fresh incognito chat per posting, separately, so neither reply sees the other. The same model as the sealed run. Replies saved byte for byte and checked with the judge-v2 checker, including D6's rule. One retry, then abstain (E7). Expected: row 31 relevant, the twin not relevant.

## R5 — what the judge sees
The twin's text carries no "constructed" marker the judge can read: it is a matched pair, so the twin must read exactly like a real posting apart from the one word. The constructed label lives in the file name, the saved records and the report, not in the text the judge reads. Row 31's text is built with the same cleaning I labeled with.

## R6 — the report
One small table: posting, my verdict, the rules' verdict and failed condition, the judge's verdict, the full verdict. It says plainly: two development postings, one matched case, not a rate, not held-out evidence. The sealed set could not show the judge rescuing a fit; this pair can show it on development data, and nothing more.

Every case checks one example that works and one that must refuse or be caught.
Added 2026-12-16: Build 5 enforces this in code, with my approval. check refuses if the twin's title, location or text contains "construct" more often than row 31's, and prep re-runs the whole R1 comparison on the exact text it is about to copy, copying nothing if it fails. The count comparison avoids false alarms from a real posting that happens to say "construction".
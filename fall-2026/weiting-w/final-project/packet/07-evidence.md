# 07 — Evidence

Every number here comes from a file in this folder. Four kinds of evidence are kept
apart, because they prove different things.

## Commit order (code inspection: `git log`)

| commit | what | why the order matters |
|---|---|---|
| `884d7f91` | 37 cases, the dev/held-out split, my own held-out cases | the tests exist before any code |
| `c67ef993` | `CONTRACT.md`, `packet/06-premortem.md` | the contract and the predicted failure exist before any code |
| `e0a2862d` | `stringwatch/`, `tests/`, demo fixture | code enters the repository third |

Limit: git shows when files entered the repository, not when they were written. See
[`FRICTIONAL.md`](../FRICTIONAL.md).

## Fixture output (deterministic; anyone can re-run)

**Tests.** `python3 -m pytest -q` → `57 passed` at `e0a2862d` (Linux, Python 3.13; and on my Mac, below). After amendment A1 (the Claude driver, CONTRACT.md §11): `64 passed`.

**Evaluation, rule suggester** (`python3 eval/run_eval.py <split>`, run on commit `e0a2862d`):

| split | cases | passed | deliberate failure cases passed | expected findings matched | false positives on clean cases |
|---|---|---|---|---|---|
| dev | 22 | 22 | 5/5 | 14/14 | 0 of 8 clean cases |
| held-out | 15 | 15 | 3/3 | 11/11 | 0 of 5 clean cases |
| my own held-out | 8 | 8 | (none marked) | 7/7 | 0 of 2 clean cases |

Raw: [`eval/results/dev-rule.json`](../eval/results/dev-rule.json),
[`eval/results/heldout-rule.json`](../eval/results/heldout-rule.json),
[`eval/results/heldout_mine-rule.json`](../eval/results/heldout_mine-rule.json).
Held-out and my own held-out were run once, after the code commit, and not changed after.

**Can the evaluation say no?** A perfect score means little if a wrong checker would also
get it, so `python3 eval/wrong_versions.py` runs the same 37 cases against six
deliberately wrong checkers ([`evidence/wrong-versions.txt`](../evidence/wrong-versions.txt)):

| version | passed of 37 |
|---|---|
| real checker | 37 |
| W1 comments scanned as code | 36 |
| W2 no Unity built-in tags | 36 |
| W3 always suggests the closest name | 31 |
| W4 names compared without case | 33 |
| W5 a concatenation read as its first string | 36 |
| W6 verifier off, suggester invents names when unsure | 31 |
| control: same inventing suggester, verifier on | 37 |

Every wrong version fails at least one case. W1, W2 and W5 are each caught by exactly one
case: remove that case and the evaluation could no longer see that mistake.

**Controlled failure** ([`evidence/controlled-failure.txt`](../evidence/controlled-failure.txt)):
predicted in [`06-premortem.md`](06-premortem.md) before any code; triggered with a saved
answer that maps `Hut` to `Hurting`; the verifier rejected it, the report shows `Hut` with
"(no single answer)" and lists the rejected suggestion. Prediction held.

## Model output (live Claude)

> **[pending: `python3 eval/run_eval.py heldout --suggester claude`, after G1. Raw answer
> will be in `eval/results/heldout-claude-raw.txt`.]**

## Human observation

- [`evidence/macos-first-run.txt`](../evidence/macos-first-run.txt): my own run on macOS,
  Python 3.14: 57 tests passed; the demo report matched the one Claude produced on Linux.
- > **[pending: my G2 review of the controlled-failure report, with the decision record.]**

## What this sample can and cannot show

- 37 + 8 short, synthetic cases on one fixture I control. They show the checker handles
  these patterns. They cannot show it works on real Unity projects, where names live in
  files version 1 does not read.
- All three splits passed 100%. With 15 and 8 held-out cases, one more failure would move
  the score by 7 and 12 points; the result is "no failure seen in these cases", not a rate.
- My own 8 cases were written after reading the format guide and the list of defined names,
  so they test the same kinds of mistake the other cases do.

## Links out of this document

- `../evidence/wrong-versions.txt` -- contains `W6 verifier off, suggester invents names when unsure`
- `../evidence/controlled-failure.txt` -- contains `Rejected: suggested fix`
- `../evidence/macos-first-run.txt` -- contains `57 passed, 1 warning`

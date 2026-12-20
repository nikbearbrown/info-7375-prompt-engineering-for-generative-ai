# My Expected line, written before the held-out run

**Written:** 2026-12-18, about 17:05 EST. Last commit before this file: `1c52d126`. The held-out split has never run (no `evidence/eval/heldout-*` folder exists); this file is committed before it runs.

**The run this line is about:** the held-out split (H01–H10) with live Claude, 3 runs each, once only (PLAN.md A10):
`python3 -m dryrun eval --split heldout --model claude --repeats 3 --final`
- The cases file is unchanged: SHA-256 `3571bcea…`, as recorded in PLAN.md A26.
- The prompt is the one after A27 (the folder rules).

**What I had seen before writing:** the 10 cases and their expected results (I wrote a reason for each earlier today, `cases/LABEL-REVIEW.md`), the dev re-run (21 of 21, `evidence/14`) and the drill (`evidence/controlled-failure/`). In chat, Claude Code listed the 10 cases again with their expected results: H01–H08 should reach the gate with the right change, and H09 and H10 should be refused.

## My Expected line (word for word)

I expect the 9 out of 10 cases to be accurate and correct because the earlier runs showed strong results, but Claude might still make a mistake on an unfamiliar case.

## How it will be scored after the run

This scoring rule was written by Claude Code, before the run.

- A case is **correct** when all 3 of its runs end as labelled (`cases/SCORING.md` section 4):
  - H01–H08: "reached gate, correct" (READY, and the effect equals the contract);
  - H09 and H10: "declined as expected".
- Count the correct cases out of 10.
- **Right** if the count is exactly 9. **Partly right** if it is 8 or 10. **Wrong** otherwise.
- Reported either way: the count for each of the 3 runs on its own, every run that did not end as labelled with its reason, and the baseline.

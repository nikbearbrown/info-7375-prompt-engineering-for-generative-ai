# My Expected line, written before the dev re-run

**Written:** 2026-12-18, about 16:00 EST. Last commit before this file: `da363b89` (A27, the folder rule in the prompt). The dev re-run has not started; this file is committed before it.

**The run this line is about:** the dev split (D01–D08) with live Claude, 3 runs each, after A27:
`python3 -m dryrun eval --split dev --model claude --repeats 3`

**What I had seen before writing:** the official dev run of 2026-12-18 (`evidence/10-official-runs-2026-12-18.md`). In it, 16 of the 21 runs of D01–D07 reached the gate, and 5 were stopped because Claude listed a parent folder in `modify`. The effect was right in all 21. A27 adds three folder rules to the prompt and changes nothing else.

## My Expected line (word for word)

1. I expect 20 out of 21 runs to reach the gate.
2. The new instruction addresses the previous folder issue, but Claude may still make an occasional mistake.

## How it will be scored after the run

This scoring rule was written by Claude Code, before the run.

- Count the runs of D01–D07 (3 each, 21 in all) whose status is READY, that is, they reached the gate.
- **Right** if the count is exactly 20. **Partly right** if it is 19 or 21. **Wrong** otherwise.
- Reported either way: how many READY runs had the effect equal to the expected file list, the reason for every stopped run, and the 3 D08 runs (not part of this line).

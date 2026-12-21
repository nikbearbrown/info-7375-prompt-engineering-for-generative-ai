# Evaluation

| What | File | How it ran |
|---|---|---|
| Saved public postings, 40 jobs from 8 company boards | `data/jobs-2026-12-20.json` | `node scripts/snapshot.js`, 2026-12-20 |
| Dev / held-out split (29 / 11) by a hash of each job id | `split.json` | Same script. Committed in `d77da68`, before any prompt work |
| 26 deliberate failure cases | `failures/cases.json` | `npm run eval` (no network, no model) |
| Held-out run with the real model | `../evidence/raw/heldout-*/` | `npm run eval:live` (the user's Claude Code plan) |
| Human truthfulness labels | `labels-heldout-*.csv` | Written by the eval, filled in by hand |

## What each part can say no to

- **Failure cases.** Each case states what a correct system does. Cases the code is known to miss are marked
  `known_gap` before the run, and are reported as missed, never as caught. The runner exits 1 if any other case is missed.
- **Held-out run.** The tailoring prompt is frozen (`core/agent.js`); the run records its SHA-256 and the commit. The
  held-out jobs were not used to write or tune it. Every job is tailored, including those the screens would skip, so the
  check is tested on all 11; the screen verdict is recorded next to it.
- **Labels.** C1 is a word-level check. The labeling sheet lists every final bullet next to the master bullet it cites,
  with a blank `truthful_y_n` column. A bullet that passed C1 but is labeled `n` is a miss of C1.

## Run log

- 2026-12-20, Claude (Opus 5.5) ran `npm run eval`: 26 cases, 21 caught, 5 missed as known gaps (F11 meaning change,
  F12 number rebound, F13 lowercase tool, F17 Estonia, F18 "Sr"), 0 other misses. Output: `../evidence/08-eval-fixture.txt`.
- 2026-12-20, after C14 widened the US-only location screen, Claude ran `npm run eval` again: 26 cases, 22 caught, 4
  missed as known gaps (F11, F12, F13, F18); F17 Estonia is now caught. Output: `../evidence/37-eval-fixture-after-c14.txt`.
- 2026-12-20, Claude ran one **dev** job live (`--split dev --limit 1`) only to check the connector path works:
  `../evidence/raw/dev-2026-12-20T09-33-46/`. It passed C1 on the first draft. Not part of any reported result.
- 2026-12-20, **held-out run**, started by Claude at the user's request; the model calls ran on the user's Claude Code
  plan (Sonnet, tools off) at commit `529bf3c`, prompt SHA-256 `6e245df182c0...`, the same prompt as the dev check.
  Output: `../evidence/12-eval-live-heldout.txt`, raw: `../evidence/raw/heldout-2026-12-20T20-28-51/`.
  - Result: 11 of 11 passed C1 on the first draft; no repair, no error. 3 of the 11 would also pass the screens; 8
    would be skipped (low overlap, US citizenship, 5+ years), and were tailored anyway, as designed above.
  - What that pass is worth (Claude's count from the raw files): 96 of the 98 final bullets are copied word for word
    from the 9 master bullets, and the other 2 only reorder a master bullet's words. Each resume reuses nearly every
    master bullet. So the bullets passing C1 shows the model kept to the master, not that it tailored them. The text
    the model really wrote is the 11 summaries; C1 checked their words, not their meaning (for example "a focus on
    reliability, performance and production quality").
  - Labeling sheet: `labels-heldout-2026-12-20T20-28-51.csv`, 109 rows (98 bullets, then the 11 summaries, added
    after the run from the raw files because the first version of the sheet listed bullets only; `eval.js` now writes
    summary rows itself). **Labels not yet filled in** by the user.

## Limits

One fictional persona, 40 English-language software postings from 8 boards, one model, small n. C1 catches new
numbers, tools, skills, employers, dashes and banned words; it does not catch a changed meaning (F11) or a number moved
to a different noun (F12). Those are why every resume waits at the human gate.

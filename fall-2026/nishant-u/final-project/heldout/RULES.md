# Held-out rules — frozen 2026-12-17, before any capture

Decided by Nishant U on 2026-12-17 (sizes and label mapping). Written into this file and `rules.json` by Claude Code the same day, before any held-out request was sent or any held-out posting was seen. `rules.json` is the machine-readable copy that the code reads. If the two ever differ, that is a defect to fix in the open, not a reason to change the draw. The label rubric was committed earlier (`RUBRIC.md`, commit `48bb4f5e`).

Any change after this commit is a dated amendment below, and it makes the affected group development data, not held-out.

## Purpose

To test whether the agent's keep / skip / defer verdicts agree with Nishant U's labels on postings that were never used to build, tune or review it. Group A, two boards the agent has never read, is the transfer test.

## Captures (raw lists only)

| Capture | Boards | Policy | Budget |
|---|---|---|---|
| C1 | Greenhouse faire, Greenhouse instacart, Ashby poshmark | default | `config/budgets.json`, unchanged: W-GH 2 lists and 1 retry, W-ASHBY 1 list and no retry, 10 requests, 60 seconds |
| C2 | Greenhouse stitchfix, Greenhouse renttherunway | `heldout-transfer` (PLAN.md amendment 2026-12-17) | Same file. Both boards on W-GH: 2 lists, 1 retry |

- Lists only: Greenhouse `?content=true`, the Ashby job board with no query. No per-job requests.
- No filter, no evaluation, and no write to `memory/` or `notes/`.
- Retries: one retry only for a 5xx or a timeout, where the worker's budget allows. 3xx, 403 and 429 are recorded, never retried. Redirects are never followed.
- **One capture only.** A board that fails is recorded as failed, and its group is drawn from whatever did parse. Capturing again would need a dated amendment here.
- **Email addresses** in a captured body are replaced by `[email removed]` before it is saved (the TA's ruling, `REDACTION.md`). Each meta file records the sha256 of the fetched bytes, the sha256 of the saved bytes, and how many addresses were replaced.

## Groups

The baseline memory is `memory/memory.json`, sha256 `6ce9b673…3f2b`, version 8. Its latest `first_seen` is 2026-12-12T15:31:07Z (the r7 run). So "not in memory" means "new since 2026-12-12".

| Group | Pool | Size |
|---|---|---|
| A | Every job listed by C2, stitchfix and renttherunway combined | 20, or all of them if fewer |
| B | Listed by C1, and not a key in the baseline memory (any status) | 10, drawn only if there are more than 10; otherwise all |
| C | Listed by C1, and in `heldout/pool_c.json` | 5, or all of them if fewer |

`heldout/pool_c.json` (sha256 `f073895e…289a`, 9 keys) was computed before this commit from committed files only. It holds every `greenhouse:instacart` key in the baseline memory that `heldout/touched.py` marks as never touched and whose memory title matches `DATA_TITLE`, copied from `experiment/make_split.py`:

```text
(?<!\w)(data|analytics|analyst|scientist|machine learning|ML)(?!\w)   (case-insensitive)
```

`touched.py` is the rule behind the 2026-12-17 count (223 of 299 saved postings never touched). Its docstring lists what counts as touched. Every posting in group C already has the filter verdict "reject" in memory. That is a known leak, stated in the evaluation.

## The draw (seed 20261217)

```python
rng = random.Random(20261217)
A = rng.sample(sorted(pool_A), min(20, len(pool_A)))
B = sorted(pool_B) if len(pool_B) <= 10 else rng.sample(sorted(pool_B), 10)
C = rng.sample(sorted(pool_C), min(5, len(pool_C)))
kit = A + B + C
rng.shuffle(kit)            # kit ids K01, K02, ... in this order
```

Keys look like `greenhouse:stitchfix:1234567`. Pools are sorted as strings before drawing.

## The kit

- **Shown** for each posting: kit id, title, company, location, and the posting text as readable text. Company is a fixed display name (Faire, Instacart, Poshmark, Stitch Fix, Rent the Runway), so it shows which company a posting comes from.
- **Hidden:** job ids, URLs, board keys, groups, memory status, dates, and all agent output. No filter or evaluation runs on the sample before the labels are committed.
- **Sealed:** the kit-id → posting-key mapping is written to `heldout/sealed/`, which is git-ignored. Only its sha256 is committed with the kit. It is opened after the labels are committed.

## Labels and verdicts

Labels follow `RUBRIC.md`. Each label maps to one agent verdict:

| Nishant U's label | Agent verdict |
|---|---|
| fit | keep |
| fit, sponsorship not stated | keep |
| not fit | skip |
| unknown | defer |

## Amendments

- **Amendment 2026-12-17 (Nishant U, to cut labeling time; written after the capture, before any labeling).**
  - **New sizes:** 20 postings in all. Group A: 10, seeded draw. Group B: up to 6, seeded draw only if more than 6. Group C: 4, seeded draw.
  - **No top-ups:** a short group is not filled from another group. Any shortfall is recorded.
  - **Unchanged:** the seed (20261217), pools, eligibility rules, the shuffle, the label-to-verdict mapping, and the captures.
  - **Answer sheet:** three columns, `kit_id`, `label` (`fit` / `fit-sponsorship-not-stated` / `not-fit` / `unknown`) and `note`.
  - **New kit locations:** `heldout/kit-20/`, with the sealed mapping at `heldout/sealed/mapping-20.json`.
  - **Order of events, stated plainly:**
    - Captures C1 and C2 had already run under the original rules: 5 GETs at 23:46:51–53 UTC, commit `90cbaef2`.
    - A 35-posting kit had been built from them, in `heldout/kit/`.
    - Claude Code built that kit and scanned it for leaks, printing only counts, one skill phrase and link domains. Nishant U had not seen it.
    - These sizes were therefore fixed after the capture, not before it. They leave no choice in the draw: the same seed, the same pools and the same procedure, with smaller sizes.
    - The 35-posting kit is superseded and will never be labeled (`heldout/kit/SUPERSEDED.md`). Its sealed mapping, `heldout/sealed/mapping.json`, stays local and unopened.
    - Nothing was fetched again.
  - **Recorded at Nishant U's request, 2026-12-17, before the 20-posting draw:**
    - **Claude Code had already seen the 35-posting kit.** It wrote that kit's text itself when it built it. In the conversation it printed only counts, one skill phrase and link domains.
    - **The 20 were drawn by rule only.** `heldout/kit.py` applied the seed 20261217, the pools above and the sizes 10/6/4. No posting was looked at, and no posting was chosen, kept out or swapped by hand. The draw is not a hand-picked subset of the 35-posting kit; it is a new run of the same procedure with smaller sizes. Anyone can repeat it from the committed captures, `pool_c.json`, `rules.json` and the code, and check the sealed mapping's hash.

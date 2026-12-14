# F1 prediction: the controlled failure (locked at JS5-CP1, 2026-12-10; never edited after)

Chosen by Mayank (F1 ★A, `all★`). Drafted by Claude Code. Written before any JS5 run and before any gate code.

**Prediction.** Mayank approves a shortlist that the proposal builder made from **saved** 2026-11-30 data: JS4 day-2 LIVE run `runs/2026-11-30T10-28-55Z-day2-live-p1`, replayed. At least one posting on that list is **dead or changed** today. The builder reads the cache, so its proposal reports every item as live.

**Independent check that should catch it.**
- At the effect boundary (`js5.py execute`), separate gate code fetches each listed posting fresh: the per-posting Greenhouse URL, or a fresh Ashby board list. It rebuilds each item and recomputes the fingerprint. A mismatch makes the gate refuse the old approval and print the changed fields.
- How it fails differently from what it checks:
  - the builder reads a cached board list; the check reads the live per-posting endpoint;
  - the builder parses with `src/jsa/boards.py`; the check uses its own parser (`src/js5/fresh.py`).
- **Assumptions they still share** (Ch15 exercise 7):
  - the text normalization used before hashing;
  - the canonical JSON function;
  - the belief that the board API tells the truth about liveness.

  Mayank checks the last one by opening one changed posting's URL in a browser.

**What would count as the prediction failing.** All listed postings are unchanged today, and the old approval is accepted. That would be reported as the result. We would not plant a change to rescue the prediction.

**Recovery, which is reviewed, not repeated.** Rebuild the proposal from a fresh LIVE fetch. Mayank reviews the new review sheet and approves or refuses it. That new decision goes through the same gate.

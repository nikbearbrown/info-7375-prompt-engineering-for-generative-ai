# Prediction for the day-3 live run (PLAN v1.3 §12.7), committed alone BEFORE the run
**Written 2026-11-30 by Claude Code at my request, from the state of this folder at commit `593e57d`. Nothing below has been run yet.**

## What the run starts from
- **Memory:** `state/seen.json` v2 (written 2026-11-27 21:22 ET), 1,756 postings:

  | Board | Live | Gone |
  |---|---|---|
  | Stripe | 771 | 14 |
  | Datadog | 390 | 5 |
  | Klaviyo | 124 | 3 |
  | Lyft | 143 | 1 |
  | Palantir | 305 | 0 |

- **Notes:** `state/notes.json` v3. Nothing is in `state/pending/`.
- **Budgets** (`budgets.json`, unchanged): 5 board requests, 40 liveness GETs (35 for missing postings, 5 controls), 8 Claude calls, $1.00.
- **The gap:** 3 days (Thanksgiving weekend), against 2 days between day 1 and day 2.

## Predictions (each will be marked held / failed in `RESULT_day3.md`)
1. **P1, boards:** 5/5 boards `ok`, none `suspect`, 5 board requests.
2. **P2, pending:** "pending deltas replayed first: none".
3. **P3, the diff:**
   - `new` is between 5 and 80 (day 2: 22 in 2 days; a holiday weekend should post fewer).
   - `missing_from_list` = (the 23 already gone, still absent) + newly missing; the newly missing are between 5 and 80.
   - `not_compared` = 0.
4. **P4, the edge check** (new in v1.3) holds.
5. **P5, liveness:**
   - Every newly missing posting that is checked returns **404**, so it is gone, as all 23 did on day 2.
   - The 5 controls return 200 with the same id.
   - If more than 35 are newly missing, the rest are reported `unchecked (budget)` and stay `live` in memory.
   - The 23 postings already `gone` are not re-checked, because `select` takes only live or unknown ones.
6. **P6, memory:** v2 → **v3**, written by `js4.run day3`.
7. **P7, workers:** worker B gets a StaleWrite on the notes file and then writes after a re-read, as on day 2. Notes go v3 → v5.
8. **P8, the recount from files** (new in v1.3): 0 mismatches on the real digest. The planted `new = 99` is caught.
9. **P9, filter v1.2:** keeps 0–2 of the new postings (JS3: 5 of 1,734; day 2: 0 of 22).
10. **P10, claims** (`python3 -m js4.claims_run --run day3`: the top 8 new postings, ≤ 8 calls, ≤ $1.00):
    - total cost under $0.25;
    - every reply parses;
    - no quote is `unsupported` (Claude copies quotes correctly);
    - at least one pay claim is `supported`;
    - work authorization is mostly `not-stated`.
    - This is the **first fresh test of the v1.3 rules** (§12.5): a rule that misfires here counts against v1.3, not as noise.

## What would be a surprise (each would be written up, not explained away)
- **A board `suspect` or `failed`.** The gate would then keep its postings unchanged (`not_compared`). That would be correct behaviour, but it is not what I expect.
- **A checked missing posting that is not 404:** a 200 with the same id (the list lags the posting), a redirect, or an error.
- **A day-2 `gone` posting listed again,** which should flip it back to `live`.
- **Any recount mismatch on the real digest,** which would mean a real bug in the diff, the memory write or the recount.
- **A claim verdict that is clearly wrong when read by hand.**

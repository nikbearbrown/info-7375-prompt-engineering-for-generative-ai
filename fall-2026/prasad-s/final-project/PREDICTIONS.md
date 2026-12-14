# PREDICTIONS.md
Added 2026-12-13: base rates from Claude's notes of 2026-12-12; the expectations and confidences are mine.

## Before: fits among the 20 sealed postings (2026-12-12)
Base rates: the 20 are 15 "product" and 5 "other" (SEAL.md §4). JS3's held-out set, drawn the same way, had 3 worth labels of 30 as sealed, 1 after the re-check (SEAL.md §10). FILTER v2 kept 2 of 1,298 corpus postings in JS3. 20 × (1/30) ≈ 0.7 expected fits.
- Expected: 1 fit among the 20.
- Confidence: 55%
- I'm wrong if: the count is not 1.

## Before: full system vs rules alone on missed fits (2026-12-12)
The judge sees every posting the rules kept and every posting in the up-to-15 rejection sample (FINAL_CONTRACT §5), so catching a rules-miss is possible. With ~1 fit expected in the pool, there is little room to miss fewer.
- Expected: the full system misses the same number of fits as rules alone.
- Confidence: 60%
- I'm wrong if: the judge catches a fit the rules rejected, or rejects a fit the rules kept.

## Before: the next live run (2026-12-12)
Base rates: Run 3 found 91 new postings in the 7 days since Run 2 and kept 0. Run 1 found 127 new and kept 0.
- Expected: 80–90 new postings, 0 kept.
- Confidence: 60%
- I'm wrong if: new postings land outside 80–90, or any posting is kept.

## Before: tests after each build (2026-12-12)
693 today, all passing.
- Expected: more than 693 tests after the final's builds, all passing.
- Confidence: 85%
- I'm wrong if: the count stays at 693, or any build ends with a failing test.
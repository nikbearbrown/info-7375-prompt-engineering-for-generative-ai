# Findings log

Each finding: what was found, how, by whom, and what changed. Nothing is deleted from this file.

| # | Date | Found by | Finding | What changed |
|---|---|---|---|---|
| F1 | 2026-12-16 | plain-Python recompute (eval/recompute.py) | CONTRACT.md §5 (case D3) and my film both say the Q02 tie is "at the cut-off". It is not: Brazil and France tie at 5 customers at **ranks 3 and 4**; rank 5 (Germany, 4) and rank 6 (UK, 3) differ. A cut-off-only tie rule would have marked a correct Brazil/France order wrong. | Grading rule widened: for ordered questions, rows with equal values in the ordering column may appear in any order (field `tie` + `order_col` in eval/*.json). CONTRACT.md is not edited; this row is the correction. |

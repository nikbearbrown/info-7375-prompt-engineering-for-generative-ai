# Run 2 diff

**Run 2 is SEEDED.** It reuses run_1's saved liveness results (output/liveness_results.json). No new HTTP requests were made, so this is not a second day of data. It shows the memory version and diff code working on real postings.

- Old memory: version 1 (run_1, written 2026-11-30T20:11:25+00:00)
- New memory: version 2 (run_2, written 2026-11-30T20:46:21+00:00), saved to output/memory.json and output/memory_v2.json

## Diff 1: version 1 vs version 2 (same data)

| Bucket | Count |
|---|---|
| newly_live | 0 |
| newly_gone | 0 |
| unchanged | 47 |
| other_changes | 0 |
| new_postings | 0 |
| removed_postings | 0 |

All 47 of 47 postings are unchanged, as expected for identical data.

## Diff 2: version 1 vs a PLANTED copy of version 2

One artificial change was made in a copy that was never written to memory.json: databricks 7647369002 (Senior Software Engineer (Data Platform)) changed from gone to live.

| Bucket | Count |
|---|---|
| newly_live | 1 |
| newly_gone | 0 |
| unchanged | 46 |
| other_changes | 0 |
| new_postings | 0 |
| removed_postings | 0 |

newly_live: databricks 7647369002 (Senior Software Engineer (Data Platform), was gone)

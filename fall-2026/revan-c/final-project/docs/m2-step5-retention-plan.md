# M2 step 5: retention plan

Status: done. Owner decision on 2026-12-16 (see §5).

## 1. Baseline (2026-12-16 19:17 UTC, read-only)

- Database `reminx`: 12 MB (12,506,815 bytes). 9 runs (first at 18:26 UTC).
- `quote_observations` rows: 2,710 in hour 18 (triggered runs), 1,517 in hour 19 (first scheduled hour).

| Table | Rows | Heap | Indexes | Total | Bytes per row |
|---|---|---|---|---|---|
| `quote_observations` | 4,227 | 2.0 MB | 1.2 MB | 3.3 MB | 781 |
| `ingestion_errors` | 411 | 112 KB | 48 KB | 192 KB | 478 |
| All other tables | < 40 each | — | — | < 120 KB each | — |

- Backup dump (19:09 UTC): 162 KB. The dump has no indexes and is compressed (about 7% of the heap).

## 2. First projection (from 1 scheduled hour; not confirmed)

| Item | Per hour | Per day | Per 30 days |
|---|---|---|---|
| `quote_observations` (1,517 rows × 781 B) | 1.2 MB | 28 MB | 850 MB |
| `ingestion_errors` (about 205 rows × 478 B; Wise "method disabled") | 0.1 MB | 2.4 MB | 70 MB |
| Other tables | < 0.05 MB | < 1 MB | < 30 MB |
| **Total** | **about 1.3 MB** | **about 31 MB** | **about 0.95 GB** |

- The volume is 5 GB. Keep about 1 GB free for WAL and maintenance. Then the volume is full in about 4 months (about mid-April 2027).
- ADR 0003 §4 said 1 GB/month. The first data agrees. There are fewer rows than the estimate (1,560, not 2,800), but each row is larger.
- Backups: the dump grows about 1.3 MB per day. After 4 months, one dump is about 160 MB, and 14 copies are about 2.2 GB. Bucket cost is about $0.03 per month. This is not a problem.

Limits of this projection: 1 hour of data only. Bytes per row in small tables include empty page space. The second measurement must confirm the rate.

## 3. Options (numbers from the first projection)

| Option | What changes | Growth | Volume full | Cost | Work |
|---|---|---|---|---|---|
| A. Do nothing | — | about 0.95 GB/month | about April 2027 | $0 | none |
| B. Keep fewer rows | 9 → 5 amounts per corridor; do not store repeated Wise "method disabled" rows | about 0.5 GB/month | about August 2027 | $0 | small code change; less data for the product |
| C. Archive | A monthly job writes rows older than 30 days to the bucket (compressed), then deletes them from Postgres | Postgres stays at about 1–1.5 GB | not full | about $0.01–0.05/month (bucket) | new job; deletes in production (approval) |
| D. Upgrade to Pro | Volume limit is much larger; Railway backups become available | about 0.95 GB/month | not a concern | $20/month (now $5) | none |

## 4. Recommendation

- **Option C (archive).** It keeps all data, costs almost nothing, and stays on Hobby.
- There is no hurry. Decide before **2027-02-15** (the volume is then about 40% full).

## 5. Owner decision (2026-12-16)

- No second measurement. The first projection is enough.
- No action now. Build the archive job (option C) in about the second month (about February 2027), or earlier if the volume grows faster.
- Check the database size each month. Act before the volume is 50% full (2.5 GB).

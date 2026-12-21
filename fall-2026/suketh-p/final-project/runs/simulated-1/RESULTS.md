# Run simulated-1 (development, live)

Written by `python3 -B -m fineprint run` (`fineprint/run.py`); nothing here is typed by hand. Counts only: each posting's result is in `results.json` and `results/`.

- Exit: **finished**: every posting of the split has a result.
- Approval: `simulated-1:4` (run ID and model-call limit); lookups approved: 0. Day cap 150 calls (UTC), 60 postings, 60 minutes.
- Started 2000-01-01T00:00:01Z, ended 2000-01-01T00:00:01Z: 4 model calls, 0 lookups, 0 s.
- Prompt fp-3, SHA-256 `ec8b4de874c2b2e5aaad554bb14443b88f2c36519b5faeaaa3b8f32bf55f88ad`.
- Labels `examples/simulated/labels.tsv`, SHA-256 `d7fe1549ba9569ba80675269dd8995a79ef8a0953d4818fb6de41639484f6c8b`; capture `examples/simulated/capture`, trace SHA-256 `64ae21e14511e1485f098f1edc5df6f41b03c47abfe5bc9754c0b473d62b8ae7`.

| Postings in the split | read | carried | replayed | stopped | not read |
|---|---|---|---|---|---|
| 3 | 3 | 0 | 0 | 0 | 0 |

| Decision | Postings |
|---|---|
| worth a look | 1 |
| ruled out | 1 |
| needs a person | 1 |

| How a posting's loop ended | Postings |
|---|---|
| resolved | 3 |

# Run 2026-12-14-dev-2 (development, live)

Written by `python3 -B -m fineprint run` (`fineprint/run.py`); nothing here is typed by hand. Counts only: each posting's result is in `results.json` and `results/`.

- Exit: **finished**: every posting of the split has a result.
- Approval: `2026-12-14-dev-2:119` (run ID and model-call limit); lookups approved: 0. Day cap 150 calls (UTC), 60 postings, 60 minutes.
- Started 2026-12-14T19:21:29Z, ended 2026-12-14T19:24:43Z: 30 model calls, 0 lookups, 193.584 s.
- Prompt fp-1, SHA-256 `6abaa9408df8589a0f4944ca8e2fd5e51cb81cd761069721cbcafa1a0eba6a81`.
- Labels `labels/labels.tsv`, SHA-256 `fd6353b4d54684654cd47a1307298a11afd49aa475e44a7c9b4422750b3b1b73`; capture `runs/2026-12-13-capture-1`, trace SHA-256 `69ec4b4cecc2fa8c75b4ad67a62b021d743b68dc27feb3742d15ab8894bde123`.

| Postings in the split | read | carried | replayed | stopped | not read |
|---|---|---|---|---|---|
| 30 | 30 | 0 | 0 | 0 | 0 |

| Decision | Postings |
|---|---|
| worth a look | 3 |
| ruled out | 13 |
| needs a person | 14 |

| How a posting's loop ended | Postings |
|---|---|
| resolved | 30 |

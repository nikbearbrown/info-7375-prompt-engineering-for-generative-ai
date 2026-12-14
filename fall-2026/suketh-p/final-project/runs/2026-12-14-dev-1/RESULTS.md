# Run 2026-12-14-dev-1 (development, live)

Written by `python3 -B -m fineprint run` (`fineprint/run.py`); nothing here is typed by hand. Counts only: each posting's result is in `results.json` and `results/`.

- Exit: **error**: L02: turn 1: the call to Claude failed: claude -p exited with code 1: {"duration_api_ms":0,"stop_reason":"stop_sequence","session_id":"2050d453-7dd7-49f0-b6e0-99ffd6b9ec1a","total_cost_usd":0,"usage":{"output_tokens_details":{"thinking_tokens":0},"input_tokens":0,"cache; a failed call is not the model's answer, so the run stops, and a resumed run reads L02 again.
- Approval: `2026-12-14-dev-1:120` (run ID and model-call limit); lookups approved: 0. Day cap 150 calls (UTC), 60 postings, 60 minutes.
- Started 2026-12-14T15:49:07Z, ended 2026-12-14T15:49:08Z: 1 model calls, 0 lookups, 0.996 s.
- Prompt fp-1, SHA-256 `6abaa9408df8589a0f4944ca8e2fd5e51cb81cd761069721cbcafa1a0eba6a81`.
- Labels `labels/labels.tsv`, SHA-256 `fd6353b4d54684654cd47a1307298a11afd49aa475e44a7c9b4422750b3b1b73`; capture `runs/2026-12-13-capture-1`, trace SHA-256 `69ec4b4cecc2fa8c75b4ad67a62b021d743b68dc27feb3742d15ab8894bde123`.

| Postings in the split | read | carried | replayed | stopped | not read |
|---|---|---|---|---|---|
| 30 | 0 | 0 | 0 | 1 | 29 |

| Decision | Postings |
|---|---|
| worth a look | 0 |
| ruled out | 0 |
| needs a person | 0 |

| How a posting's loop ended | Postings |
|---|---|
| call-failed | 1 |

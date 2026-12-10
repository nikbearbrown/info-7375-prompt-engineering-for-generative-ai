# PLANTED fixture: "42 in the trace, 99 in the claim"

Written by Claude Code on 2026-12-06, from the 42/99 error the assignment specified (relabeled 2026-12-06: an earlier label said "written by hand", which was wrong). It is not a run: no request was sent and no agent step produced it.

- `trace.jsonl`: one `listing` event for `gh-stripe` with 42 posting ids (synthetic, 7000001–7000042).
- `summary.json`: the same run's summary, with `counts.listed` set to **99**. Every other count matches the trace (0).

The summary-vs-trace check (`src/verify/summary-trace.mjs`) must report exactly one mismatch, `{field: "counts.listed", trace: 42, summary: 99}`. It is used by `test/verify-summary.test.mjs` and by the Phase 2 check run (`tools/run-checks.mjs`).

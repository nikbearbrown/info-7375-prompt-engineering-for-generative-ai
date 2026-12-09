# Run 20261209T032620Z-premortem-fetch-fail (premortem-fetch-fail)

Mode: live; W2 board GET SIMULATED to fail. Started 2026-12-09T03:26:20+00:00, finished 2026-12-09T03:26:28+00:00. Memory v4 -> v6.

| metric | value |
|---|---|
| W1.claims.contradicted | 0 |
| W1.claims.insufficient | 0 |
| W1.claims.supported | 0 |
| W1.claude_calls | 0 |
| W1.greenhouse:anthropic.postings | 681 |
| W1.greenhouse:anthropic.seen | 1 |
| W1.greenhouse:figma.postings | 142 |
| W1.greenhouse:figma.seen | 1 |
| W1.kept | 31 |
| W1.liveness.gone | 0 |
| W1.liveness.live | 31 |
| W1.liveness.unknown | 0 |
| W2.ashby:openai.postings | 0 |
| W2.ashby:openai.seen | 0 |
| W2.claims.contradicted | 0 |
| W2.claims.insufficient | 0 |
| W2.claims.supported | 0 |
| W2.claude_calls | 0 |
| W2.kept | 0 |
| W2.liveness.gone | 0 |
| W2.liveness.live | 0 |
| W2.liveness.unknown | 52 |
| diff.added | 0 |
| diff.came_back | 0 |
| diff.now_gone | 0 |
| stale_writes_rejected | 0 |
| state.postings_remembered | 1896 |
| state.version_at_end | 6 |
| state.version_at_start | 4 |

| board | added | now gone | came back | still live |
|---|---|---|---|---|
| ashby:openai | 0 | 0 | 0 | 881 |
| greenhouse:anthropic | 0 | 0 | 0 | 681 |
| greenhouse:figma | 0 | 0 | 0 | 142 |

Trace check: 29/29 numbers match the trace on disk.

# evidence

Chapter 15: reproducible commands and observed results, keeping apart code inspection, deterministic fixture output, model output, human observation and external product behavior.

| Kind | What | Where | How to reproduce |
|---|---|---|---|
| Deterministic fixture output | One test per case in the three answer keys: [gate_cases.md](../tests/expected/gate_cases.md), [harness_cases.md](../tests/expected/harness_cases.md) and [claims_cases.md](../tests/expected/claims_cases.md) | tests/ | `python3.13 -B -m unittest discover -s tests` |
| External product behavior | Run 3's live board responses and lookups, and the evaluation run's live lookups | [Run 3's results](../tests/expected/run3_2026-12-06.md#6-results-logged-2026-12-06-after-the-run); [the evaluation's results](../tests/expected/eval_set.md#6-results-logged-2026-12-06-after-the-run) | Re-running asks today's boards, not 2026-12-06's; the sidecars' SHA-256s fix what was seen then |
| Human observation | My typed approvals, refusals and readings; the timed review | [approvals.tsv](../approvals.tsv); [the supervised run's results](../tests/expected/supervised_run_2026-12-07.md#9-results-logged-2026-12-07-after-the-runs) | The record is append-only; the log is review/supervised_run_2026-12-07.txt |
| Code inspection | What each build decided, accepted by reference to Claude Code's saved reports | [CONTRACT.md v0.21](../CONTRACT.md#v021--2026-12-05-js5-after-the-gates-builds-1-and-2), [v0.23](../CONTRACT.md#v023--2026-12-06-js5-after-the-evaluation-harnesss-build) | Read the reports in review/ |
| Model output | None: the agent calls no model ([REGISTER.md §3](../REGISTER.md#3-never)). Claude's drafting of documents is credited in each changelog; it is not evidence | — | — |

Seeded and constructed runs are labeled in their own files, and every claim the packet makes is traced in the claim-to-evidence graph, [CLAIMS.md](../CLAIMS.md). The [brief](brief.md)'s success condition maps to the second and third rows. JS4's evidence matrix stands for the checks it ran ([EVIDENCE_MATRIX.md §5](../EVIDENCE_MATRIX.md#5-results)).

## Changelog
- **v1 — 2026-12-08.** Drafted by Claude (Claude.ai) in the review chat at my request, from the record it links; every link is checked by tools/check_claims.py; the decisions are mine.

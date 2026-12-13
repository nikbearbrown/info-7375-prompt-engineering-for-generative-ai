# 7. Evidence

Previous: [pre-mortem](pre-mortem.md). Next: [artifact](artifact.md).

Every command that ran for JS5, what it produced, and what **kind** of evidence it is. Times are UTC,
2026-12-13. The claims these support are traced in [CLAIMS.md](../CLAIMS.md). JS4's evidence matrix
is [JS4 EVIDENCE.md](../../js4-plan-evidence-memory/EVIDENCE.md). The Ashby row there, "does not fail
differently: same endpoint as discovery", is what A9's job-page check now addresses.

Kinds: **code** (inspection of the code), **fixture** (deterministic offline output), **external**
(a live response from a board), **model** (a Claude reply), **human** (my observation or decision).

| time | command | result | record | kind |
|---|---|---|---|---|
| before code | APPROVAL.md committed alone | — | commit `7e87c7f1` | code |
| 15:13–15:20 | `python3 -m unittest discover -s tests -t . -v` | 42 tests OK (39 before the v1.1 changes, +3 for them) | `tests/test_js5.py` | fixture |
| 15:19:37 | `python3 scripts/wrong_versions.py` | 6 of 6 deliberately wrong gates caught by at least one test | `out/demo/wrong-versions-20261213T151937Z.json` | fixture |
| 15:14:09 | `python3 -m js5.evaluate` (rules 1.0/1.0) | 111 cases, skip rate 75.68%, 13 leaks, 14 misses, 1 held; 10/10 dead postings 404 on a fresh GET | `out/eval/results-20261213T151409Z.json` | external + fixture |
| 15:14:16 | `python3 -m js5.propose --label live` | 1,769 evaluated, 97.40% skipped, 46 candidates, 8 proposed (all OpenAI), 1 item "São Paulo: location not recognised" | `out/runs/20261213T151416Z-live/`, `out/proposals/P-20261213T151416Z-live-1.json` | external |
| after it | review of that sheet (by Claude Code, before Saloni) | two defects: accents, and tie order hiding Greenhouse; eligibility v1.1 + round-robin ties; A8 now refuses proposals made under older rules | [APPROVAL §10](../APPROVAL.md) | code |
| 15:15:40 | `python3 -m js5.evaluate` (rules 1.0/1.1) | skip rate 76.58% (one more skip: the São Paulo posting, which my JS3 label had marked worth_time because labels ignored location) | `out/eval/results-20261213T151540Z.json` | external + fixture |
| 15:15:40 | `python3 -m js5.propose --label live2` | 1,769 evaluated, 97.46% skipped, 45 candidates, 8 proposed (4 Anthropic, 4 OpenAI), gate before anyone looked: **escalate** (1 item, "case-by-case") | `out/runs/20261213T151540Z-live2/`, `out/proposals/P-20261213T151540Z-live2-1.json` | external |
| — | `python3 -m js5.gate show` on the v1.0 proposal | **refuse**: "proposal was made with rules 1.0/1.0, current rules are 1.0/1.1" | command output | fixture |
| 15:18:00 | `python3 scripts/fingerprint_demo.py …live2-1.json` | title +" II" → A3; one text hex digit → A3; one removed → A3, A6; score change → still counts | `out/demo/fingerprint-demo-20261213T151800Z.json` | fixture (DEMO approver) |
| 15:18:21 | `python3 scripts/draft_report.py …` (1 Claude call) | a 7-sentence draft; one orphan claim removed | `out/claims/claude-draft-report-20261213T151821Z.json`, [CLAIMS §3](../CLAIMS.md) | model |
| — | `python3 -m js5.claims_check` | 14 supported, 3 unsupported (C15–C17), 1 removed | `out/claims/graph.json` | fixture |
| 15:26:27 | `python3 -m js5.propose --seeded …20261126T162725Z --label seeded-offline` (the offline path in [artifact](artifact.md)) | SEEDED from 2026-11-26: 1,651 evaluated, 97.03% skipped; gate: **refuse** (expired 2026-11-27), plus liveness not established, plus the same escalation | `out/runs/20261213T152627Z-seeded-offline/`, `out/proposals/P-20261213T152627Z-seeded-offline-1.json` | fixture (SEEDED) |
| (spot check) | A9 fresh check on 3 Ashby items of the v1.0 proposal | all live; title, location **and description sha256** equal to the API's | command output (not saved) | external |
| pending | Saloni's decisions, the controlled failure, the export, the review | — | [plan](plan.md) P5–P10 | human |

## The skip rate and the attempt to fool the agent

The live run skipped 1,724 of 1,769 (97.46%). The evaluation set skipped 85 of 111 (76.58%). Both
are above half. The evaluation shows what the live rate cannot: what the agent kept that it should
not have. The detail is in [APPROVAL §11](../APPROVAL.md).

## What this evidence does not show

- Run-to-run variation of the board lists: one live proposal run per rule version.
- That the Ashby job page and the Ashby API can never be wrong together (same company, same system).
- Any human decision: none is recorded yet (C16).

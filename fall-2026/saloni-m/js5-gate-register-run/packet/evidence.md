# 7. Evidence

Previous: [pre-mortem](pre-mortem.md). Next: [artifact](artifact.md).

Every command that ran for JS5, what it produced, and what **kind** of evidence it is. Times are UTC:
2026-12-13 unless the row says 2026-12-14 (rows from 00:32 UTC on are the evening of 12-13 ET). The claims these support are traced in [CLAIMS.md](../CLAIMS.md). JS4's evidence matrix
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
| 2026-12-13, first run | `python3 -m js5.claims_check` | 14 supported, 3 unsupported (C15–C17), 1 removed | `out/claims/graph.json` | fixture |
| 15:26:27 | `python3 -m js5.propose --seeded …20261126T162725Z --label seeded-offline` (the offline path in [artifact](artifact.md)) | SEEDED from 2026-11-26: 1,651 evaluated, 97.03% skipped; gate: **refuse** (expired 2026-11-27), plus liveness not established, plus the same escalation | `out/runs/20261213T152627Z-seeded-offline/`, `out/proposals/P-20261213T152627Z-seeded-offline-1.json` | fixture (SEEDED) |
| (spot check) | A9 fresh check on 3 Ashby items of the v1.0 proposal | all live; title, location **and description sha256** equal to the API's | command output (not saved). The same comparison **is** saved for the 3 exported Ashby postings: `text_compared: true`, `changed: []` in `out/act/exported-P-20261214T005858Z-recovery-1--approve--20261214T010257Z--20261214T010350Z.json` | external |
| 2026-12-14 00:32:35 | `js5.gate decide …live2-1.json --decision escalate` (typed by Saloni) | escalation recorded; the live2 proposal can no longer count | `out/approvals/P-20261213T151540Z-live2-1--escalate--20261214T003235Z.json` | human |
| 00:34:00 | `js5.propose --exclude … --label after-escalation` (typed by Claude Code) | one exclude uid misspelled (`greenhouase:x`); proposal **unused**, kept as a record of the mistake, re-run 44 s later | `out/runs/20261214T003400Z-after-escalation/` | external |
| 00:34:44 | same, spelled correctly (`--label after-escalation-clean`) | 8 proposed, escalated item excluded | `out/proposals/P-20261214T003444Z-after-escalation-clean-1.json` | external |
| 00:43:12, 00:43:42 | `js5.gate decide … --decision refuse` (typed by Saloni, twice) | two refuse records for the same proposal, 30 s apart. They are identical except `record_id`, `at_utc` and `reason`. The second reason changes "my job-search criteria" to "Priya's job-search criteria", "checked" to "assessed", "are the closest fit" to "appear to be the closest fit", and drops "so I am making that clear". Both are kept (`out/approvals/`, lines 2–3 of `out/decisions.jsonl`). Neither replaces the other in code; see [audit-note §4b](audit-note.md) | `out/approvals/P-20261214T003444Z-after-escalation-clean-1--refuse--*.json` | human |
| 00:45:44 | `js5.propose --exclude <Saloni's 7 uids> --label after-refusal` | 8 proposed from the queue | `out/proposals/P-20261214T004544Z-after-refusal-1.json` | external |
| 00:51:08 | `js5.gate decide … --decision refuse` (Saloni) | refused; Saloni kept 4 items and chose the `--only` option (APPROVAL §10 G4) | `out/approvals/P-20261214T004544Z-after-refusal-1--refuse--20261214T005108Z.json` | human |
| — | `--only` implemented; unittest | 46 tests OK (+4 `TestOnly`) | commit `d197071a` | code + fixture |
| 00:52:10 | `js5.propose --only <4 uids> --label reviewed-four` | 4 proposed, fresh liveness, new fingerprint `5984eb42f996…` | `out/proposals/P-20261214T005210Z-reviewed-four-1.json` | external |
| 00:54:19 | `js5.gate decide … --decision approve` (Saloni) | approve | `out/approvals/P-20261214T005210Z-reviewed-four-1--approve--20261214T005419Z.json` | human |
| before 00:57 | Saloni's controlled-failure prediction committed | prediction fixed before the trigger | commit `183f5348` (19:57:17 ET) | human |
| 00:57:17 | `js5.gate verify` on that approval | `counts: true`, 4 × live | `out/verify/P-20261214T005210Z-reviewed-four-1--approve--20261214T005419Z--20261214T005717Z.json` | external |
| 00:57:18 | `python3 scripts/controlled_failure.py` | naive path: "exported 4"; checked path: A9 fails on `greenhouse:anthropic:5364804008` (**SIMULATED** 404), 3 OpenAI live (200), refused, no tracker | `out/failure/casebook-*.json`, `out/act/refused-*.json`, [CONTROLLED-FAILURE](../CONTROLLED-FAILURE.md) | external + fixture (SIMULATED) |
| 00:58:58 | `js5.propose --only <3 OpenAI uids> --label recovery` | 3 proposed, fingerprint `0f9a7e215b7f…` | `out/proposals/P-20261214T005858Z-recovery-1.json` | external |
| 01:02:57 | `js5.gate decide … --decision approve` (Saloni) | approve; sponsorship left unresolved in her reason | `out/approvals/P-20261214T005858Z-recovery-1--approve--20261214T010257Z.json` | human |
| 01:03:50 | `python3 -m js5.act export <that record>` | A9: 3 fresh GETs to `jobs.ashbyhq.com`, all 200, unchanged; tracker written (3 rows) | `out/act/exported-*-20261214T010350Z.json`, `out/tracker/approved-P-20261214T005858Z-recovery-1.csv` | external |
| after it | `python3 -m js5.claims_check` | 16 supported, 1 unsupported (C17), 1 removed | `out/claims/graph.json` | fixture |
| ~01:40 | refused-proposal fix (APPROVAL §10 G7); `python3 -m unittest discover -s tests -t .` | 51 tests OK; the 5 new tests fail against the previous `gate.py` (3 "GateRefused not raised"/"True is not false", 1 missing function); in memory on real history, approve refused for both refused proposals, recovery approval still passes A1–A8; sha256 of the recovery proposal, its approval and `out/decisions.jsonl` unchanged | `js5/gate.py`, `tests/test_js5.py` | code + fixture |
| pending | the packet review and Saloni's judgments | — | [plan](plan.md) P9–P10 | human |

## The skip rate and the attempt to fool the agent

The live run skipped 1,724 of 1,769 (97.46%). The evaluation set skipped 85 of 111 (76.58%). Both
are above half. The evaluation shows what the live rate cannot: what the agent kept that it should
not have. The detail is in [APPROVAL §11](../APPROVAL.md).

## What this evidence does not show

- Run-to-run variation of the board lists: one live proposal run per rule version.
- That the Ashby job page and the Ashby API can never be wrong together (same company, same system). The only failure triggered was **SIMULATED**, on a Greenhouse posting; no Ashby closure has been observed, and all 3 exported postings are Ashby (audit R3, acknowledged).
- That the person who typed `--by "Saloni M"` was Saloni: the field is a typed string checked against `config/owners.json`, not authentication (audit R10, acknowledged).
- That the controlled failure's casebook names the prediction commit: its `committed` field is empty (script bug, fixed after); only git history shows `183f5348` came first (audit R7, acknowledged).
- That Saloni read every item before approving (C17): a record shows what was shown and what she typed, not what she read.
- That OpenAI will sponsor Priya after OPT: all three exported postings leave authorization unstated.

# 07 · Evidence

## Code and integrity checks

I use the [loop](../readback/loop.py), [gate](../readback/gate.py) and [held-out evaluator](../readback/heldout.py) to trace the budget, reading binding and approved-pair guard. The [generated manifest](../evidence/manifest.json) records commands, event counts and whole-ledger digests at its snapshot. Those digests can detect later truncation when compared with the saved snapshot. They do not authenticate the underlying live calls.

## FIXTURE output and deliberate failures

On Dec 20, the offline verification ran `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/contract` and the same command with `tests/unit` at `ef806e9e4`: **16 contract and 62 unit tests passed**. The earlier FIXTURE snapshot at `f15b44227` ran [59 unit tests](../evidence/fixture-check/02-unit-tests/stderr.txt). The independent review at `822afae8` ran 65. The [saved fixture report](../evidence/fixture-check/check/report.html) shows `awaiting_human`, 43/150 calls and C4 card `r0-C4-1`. I distinguish this output from what I personally checked below.

| Case | Expected behavior | Observed and evidence |
|---|---|---|
| INJECTED FIXTURE quote | Quarantine the fabrication and retry once | Seq 36–37 returned `quote_not_found` and quarantined the verdict. Seq 38–41 recorded the scripted retry. On Dec 20, 2026, at 10:26 EST, I compared the scripted retry with the ES2007a transcript. “Could you s take it off?.” occurs at 00:00:44, but the opening remark does not support C2. I rejected the recovered pass and left the pair incomplete for review. This was separate from Codex's earlier relevance check of the same retry at 08:22:38 EST. The fixture ledger still records the automatic pass. [Sequence map](../evidence/controlled-failure/seqs.json) · [My sign-off](../SIGN-OFF.md). The audit also found that A's verdict at seq 34 cites the same irrelevant opening remark. The human review did not change the ledger or recompute agreement. |
| FIXTURE policy denial | C4 cannot read summary | Denied, quarantined, retried. [Case](../evidence/failure-cases/policy-deny/case.json) |
| FIXTURE path escape | Block writes or context outside allowed root | Output escapes refused; context escape stopped as `run_error`. [Case](../evidence/failure-cases/path-escape/case.json) |
| FIXTURE wrong hash | Exit 2 and no v1 | `refused_hash_mismatch`. [Case](../evidence/failure-cases/wrong-hash/case.json) |
| FIXTURE stale or altered card | Reject stale or tampered approval | Wrong digest and stale card both refused. [Case](../evidence/failure-cases/stale-card/case.json) |
| FIXTURE answer mismatch | Decline B if the recorded wording implements A | Exit 2, no rubric version. [Case](../evidence/failure-cases/answer-mismatch/case.json) |
| FIXTURE missing reading | Refuse approval of an analyst card without a reading record | Covered by `test_card_without_a_recorded_reading_is_refused`. [Unit test](../tests/unit/test_step8.py) |
| FIXTURE duplicate held-out | Second start takes no new scoring action | Exit 2 with existing lock. [Case](../evidence/failure-cases/heldout-second-refused/case.json) |
| FIXTURE budget | Stop at five calls | `budget_exhausted` after five. [Case](../evidence/failure-cases/budget-exhausted/case.json) |
| FIXTURE done-text | Judge prose must not stop the loop | Reached the card and `awaiting_human`. [Case](../evidence/failure-cases/done-text/case.json) |
| FIXTURE malformed reply | Retry once | Malformed logged, second verdict accepted. [Case](../evidence/failure-cases/malformed/case.json) |
| FIXTURE self-flip | Attribute NOISE and create no card | `nothing_to_ask`. [Case](../evidence/failure-cases/self-flip/case.json) |

## Live model output

- **LIVE smoke, Dec 19:** The local smoke record shows two calls on C4/ES2010b, both with valid quote checks and opposite verdicts. Its ad hoc stop was `completed`. The ledger and exact invocation are not included in the committed evidence.
- **LIVE dev:** `python3 -m readback run --data data/ami --split dev --provider claude-cli --budget 70 --out-root out --run-id dev-live-1`. The ledger shows 40 additional calls. C1 had eight fails. C2, C3 and C5 each had eight passes. On C4, B flipped and the run stopped `nothing_to_ask`. [Ledger, seq 130–131](../out/dev-live-1/ledger.jsonl), `c7d3cec99`.
- **LIVE, SEEDED dev:** `python3 -m readback eval planted --data data/ami --cases eval/planted-cases.json --split dev --provider claude-cli --out-root out --approve-sha 09a1a60f25bf5fb71b7c2296e1944cf69153544319fd2376a8b22053fcdd5c51 --budget 188`. Dec 20, 06:39:48–06:43:53 EST. The complete set used 89 calls and **failed** at 1/5 hits, 0/5 false flags. The live total at that point was 131/260. [Result](../out/planted-dev/result.json), `6c03beaa0`.
- **LIVE, SEEDED-base held-out, Dec 20 08:12:01–08:13:20 EST:** One run, 24 calls, bringing the documented live total to 155/260. C2 agreement fell from 6/6 to 4/6 on six held-out meetings. Coverage stayed 6/6 for each version. V1's 0.67 agreement was below the 0.80 threshold on these six meetings. Splits were ES2011b and ES2013d. The ledger's stop string is `all_clauses_agree`, although the saved scores contain two splits. I use the scores as the outcome. [Exact command](../out/heldout-eval/cli/command.txt) · [Ledger](../out/heldout-eval/ledger.jsonl) · [Result](../out/heldout-eval/result.json), `16494d34a`.

| Held-out meeting | v0 A/B | v1 A/B |
|---|---|---|
| ES2006d | fail / fail | fail / fail |
| ES2008c | fail / fail | fail / fail |
| ES2011b | pass / pass | fail / pass |
| ES2013d | fail / fail | fail / pass |
| IS1004d | fail / fail | fail / fail |
| IS1009d | fail / fail | fail / fail |

| LIVE, SEEDED vague plant | What I expected the case to test | Observed |
|---|---|---|
| C1 | Whether merged commitments are separately recognizable | Miss, no split. [Ledger](../out/planted-dev/vague-C1/ledger.jsonl) |
| C2 | Whether the citation points to a turn or its surrounding exchange | Hit on ES2010b, WORDING seq 76. IS1005c was EVIDENCE, seq 77. [Ledger](../out/planted-dev/vague-C2/ledger.jsonl) |
| C3 | Whether roles are sufficient to identify a person | Miss, no split. [Ledger](../out/planted-dev/vague-C3/ledger.jsonl) |
| C4 | How much agreement is enough to move on | Miss, full agreement. [Ledger](../out/planted-dev/vague-C4/ledger.jsonl) |
| C5 | How much detail is needed to act without further questions | Miss, NOISE after a self-flip at seq 74. [Ledger](../out/planted-dev/vague-C5/ledger.jsonl) |

The five controls produced no new wording flags. Control C4 split and flipped at seq 70. The cached v0 regrade across variants is one observation. [Control C4 ledger](../out/planted-dev/control-C4/ledger.jsonl).

## What I saw

On Dec 20 I opened the check1 FIXTURE report, saw the card and stop, then personally ran the wrong-hash check at 05:49:56 EST. I saw exit 2 and no new rubric. The pre-run freeze hash check was a Claude Code check, and the 06:40:52 loader check was run by Codex. I also saw the fixture approval apply, the fixture answer B refusal, and approved the SEEDED C2 rewrite at 08:04:32 EST. I completed the injected-retry relevance review at 10:26 EST and rejected the recovered pass (separate from Codex's earlier relevance check at 08:22:38 EST), then checked judge A's pass at seq 33–34 and found it cites the same unsupported remark. My GitHub clone check passed at 11:51:52 EST, and I observed the stranger run at about 17:00–17:20 EST. [Sign-off](../SIGN-OFF.md).

[← Previous: Premortem](06-premortem.md) | [Next: Artifact →](08-artifact.md)

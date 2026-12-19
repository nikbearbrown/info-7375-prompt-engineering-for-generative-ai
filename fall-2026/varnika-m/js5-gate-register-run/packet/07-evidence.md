# 07 · Evidence

Packet: [01 brief](01-brief.md) · [02 data-boundary](02-data-boundary.md) · [03 action-surface map](03-action-surface-map.md) · [04 plan](04-plan.md) · [05 gates](05-gates.md) · [06 premortem](06-premortem.md) · **07 evidence** · [08 artifact](08-artifact.md) · [09 audit-note](09-audit-note.md) · [10 transfer-reflection](10-transfer-reflection.md)

Every result below is labeled by **what kind of evidence it is**. Commands are run from `js5-gate-register-run/`, with
Python 3.9.6 standard library only, on macOS. The claims they support, and whether each is supported, are in
[../CLAIMS.md](../CLAIMS.md) (`python3 -m js5.claims_check`: 17 of 17 supported, after the review fixes).

| Result | Kind of evidence | Command or source | Record |
|---|---|---|---|
| 1,057 postings evaluated; 56 kept; **skip rate 94.7%** | deterministic output on live data | `python3 -m js5.propose 2026-12-14T004551Z` | [../runs/2026-12-14T004551Z/numbers.json](../runs/2026-12-14T004551Z/numbers.json) |
| 25/25 real must-skip skipped; 7 of them only by the flag (the dead posting's re-check is circular: review finding 3) | deterministic output on live data | `python3 -m js5.evalset 2026-12-14T004551Z` | [../eval/RESULTS.md](../eval/RESULTS.md) |
| 5 of 7 CONSTRUCTED fool attempts got through, all as Claude Code predicted from reading the code | deterministic output on **constructed** data | same | [../eval/constructed.json](../eval/constructed.json), [../eval/results.json](../eval/results.json) |
| 3 approve, 7 escalate; then 2 approve, 7 escalate on the recovery | **human observation and decision** (mine, at my terminal) | `python3 -m js5.gate decide …` | [decision](../runs/2026-12-14T004551Z/decision-f7fa1cc0f5c7.json), [recovery decision](../controlled-failure/recovery/decision-dcf10c20d9b4.json) |
| all 10 batch postings unchanged 28 minutes later; the 3 approved unchanged at fetch 3 | **external product behavior** (the boards' answers), checked by independent code | `python3 -m js5.recheck …` | `../runs/…/recheck-2026-12-14T011339Z.json`, C9 |
| controlled failure caught on A7 | deterministic output on **SEEDED** data | [../controlled-failure/README.md](../controlled-failure/README.md) | `2-apply-old-yes-REFUSED.txt` |
| A2 (one posting changed), A9 (replay), A1 (Claude's shell), A4 (a SEEDED proposal, after the review fix) refusals | deterministic output | [../gate-evidence/](../gate-evidence/) | the five `.txt` files |
| 16 gate tests OK | deterministic fixtures (**constructed** world in a temp folder) | `python3 -m unittest tests.test_gate -v` | [../tests/test_gate.py](../tests/test_gate.py) |
| the flag's two bugs (F1, F2), the overwritten record (F6) | **code inspection** and reading postings | — | [../FINDINGS.md](../FINDINGS.md) |
| the reviewer's findings | **model output** (Claude, read-only), judged by me | see 09 | [09-audit-note.md](09-audit-note.md) |

**Reused from earlier layers, with their dates:**
- JS3's reject audit: 0 of 30 random rejects fit, by my hand labels, on 2026-11-10's postings
  ([../../js3-filter-tool-score/AUDIT.md](../../js3-filter-tool-score/AUDIT.md)).
- JS4's 225 claims, all supported by separate code on 2026-12-06. "Live" there means "in that day's list". **One of those 45
  jobs is gone on 2026-12-13**, so JS4's "45 live" is not carried forward ([../CLAIMS.md](../CLAIMS.md), orphans;
  [../../js4-plan-evidence-memory/EVIDENCE.md](../../js4-plan-evidence-memory/EVIDENCE.md)).

**What failed, and stays visible:**
- The flag misses plain "Active TS" (F4, open).
- Five fool attempts pass the filter.
- The real apply's own record file was overwritten (F6).
- My first decision attempt was aborted by arrow keys (F5).

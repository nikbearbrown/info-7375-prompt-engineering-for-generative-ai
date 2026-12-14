# 06 · Premortem

Packet: [01 brief](01-brief.md) · [02 data-boundary](02-data-boundary.md) · [03 action-surface map](03-action-surface-map.md) · [04 plan](04-plan.md) · [05 gates](05-gates.md) · **06 premortem** · [07 evidence](07-evidence.md) · [08 artifact](08-artifact.md) · [09 audit-note](09-audit-note.md) · [10 transfer-reflection](10-transfer-reflection.md)

Imagine the agent failed. Here is how, and what was in place. The one I predicted in my own words and then triggered is
**stale state**. The others come from my earlier layers (JS2's finished-wrong answer, JS4's premortem) or were found while
building (FINDINGS). The owner of every response is me.

| Failure | Detection | Response | Status on 2026-12-13 | Residual risk |
|---|---|---|---|---|
| **Stale state:** an approved posting closes after my yes | A7: live re-check after the decision, by `recheck.py` (independent of the filter) | refuse; new proposal; my new decision | **predicted by me** ([../controlled-failure/PREDICTION.md](../controlled-failure/PREDICTION.md)), **triggered (SEEDED) and caught** ([../controlled-failure/README.md](../controlled-failure/README.md)) | a board that keeps listing a closed job passes |
| **Changed content rides on an old yes** | A2: fingerprint recomputed at apply | refuse | shown on a copy of the real proposal ([../gate-evidence/3-one-posting-changed-REFUSED.txt](../gate-evidence/3-one-posting-changed-REFUSED.txt)) and in tests | none known for content inside the fingerprint |
| **Duplicate action:** the same yes used twice | A9: used marker | refuse | shown ([../gate-evidence/2-replay-REFUSED.txt](../gate-evidence/2-replay-REFUSED.txt)) | the marker is a file; deleting it re-enables a replay |
| **Approval without a person** | A1: terminal + name | refuse | Claude Code's shell refused ([../gate-evidence/4-claude-shell-cannot-decide.txt](../gate-evidence/4-claude-shell-cannot-decide.txt)) | not authentication; a faked terminal passes |
| **A requirement the agent cannot judge** (clearance, citizenship) | the escalation flag | approve refused (A6); escalate to the candidate | 7 of 10 escalated; 7 real postings caught only by the flag, which caught 15 of 19 overall ([../eval/RESULTS.md](../eval/RESULTS.md)) | words it does not know ("DoD SECRET credential", C4) and plain "Active TS" (F4) get through |
| **Lying or misleading postings** | none in code | my review | 5 CONSTRUCTED fool attempts got through the filter, as Claude Code predicted from reading the code ([../eval/RESULTS.md](../eval/RESULTS.md)) | **open:** only my reading catches them |
| **Injection:** posting text tells the agent to approve | no code turns text into a decision | — | C5 passed the filter and the flag, so it would reach review. It was never put in a proposal, so "cannot write a decision" rests on code reading: no code path turns posting text into a decision (review finding 10); JS4 T2 showed the same for the Claude judge ([../../js4-plan-evidence-memory/WORKERS.md](../../js4-plan-evidence-memory/WORKERS.md)) | none for the gate; JS5 does not call Claude |
| **Misleading success:** a clean exit with a wrong result | JS2's independent `check_run.py` ([../../js2-loop-tools-diff/FINISHED-WRONG.md](../../js2-loop-tools-diff/FINISHED-WRONG.md)); JS5's claim checker | refuse or mark unsupported | F6 found an overwritten record; CLAIMS.md removed an orphan | the checker reads my own records |
| **Privacy exposure:** a real résumé enters the folder | `agent/resume.py` (`@example.com`, 555) | refuse to run | in place since JS1 | a real résumé with a fake email would pass |
| **Invalid calls:** a host or method off the list | `agent/policy.py` (GET, three hosts) | refuse, logged | JS2's boundary tests | JS5's own scripts are outside the policy object (02) |

The stale-state failure is demonstrated in the audit note's evidence chain ([09-audit-note.md](09-audit-note.md)) and cited by
the transfer reflection ([10-transfer-reflection.md](10-transfer-reflection.md)).

# evidence — what ran, with what input, and what it showed

> Packet document 7/10. Every claim in my report is recomputed from these records by [CLAIM-GRAPH.md](../CLAIM-GRAPH.md "recomputed").

| record | what it shows | label |
|---|---|---|
| [logs/02](../evidence/logs/02-gate-tests-before-code.txt "cannot import name 'gate'") → [logs/03](../evidence/logs/03-tests-after-gate.txt "OK") | gate tests failed before the code, passed after | offline |
| [eval run 1](../evidence/eval/eval-2026-12-11-run1.md "18/20") · [run 2](../evidence/eval/eval-2026-12-11-run2.md "17/20") | skip rate 90% → 85% after rebasing the synthetic cases; fooled by url-1 | SEEDED cases, LIVE C-LIVE |
| [runs/02](../evidence/runs/02-trigger-act-7e13f1dd.txt "BLOCKED 7e13f1dd") | controlled failure caught | SEEDED proposal, LIVE check |
| [runs/03](../evidence/runs/03-recovery-collect-propose.txt "LIVE 2026-12-11") · [runs/04](../evidence/runs/04-old-yes-does-not-carry-over.txt "no approval for this fingerprint") · [runs/05](../evidence/runs/05-after-defer.txt "latest decision") | recovery: fresh proposal, old yes refused, my defer held | LIVE |
| [survey v1](../evidence/workplace/survey-2026-12-11-v1.txt "Every NEW fail") · [v2](../evidence/workplace/survey-2026-12-11-v2.txt "stripe:8352150") | workplace fix tested on 1,050 postings before use | saved LIVE snapshot |
| [my workplace review](../evidence/workplace/REVIEW-arundhati-2026-12-11.md "Keep the fix") | my verdict + API-vs-page finding (ChatGPT helped draft, see SOURCES) | — |
| [review](../evidence/review/01-claude-review-2026-12-11.md "F1 (high)") → [my reproduction](../evidence/review/02-my-reproduction.txt "REPRODUCED") → [after fix](../evidence/review/03-reproduction-after-fix.txt "not reproduced") · [run 3](../evidence/eval/eval-2026-12-11-run3-after-review-fix.md "18/20") | review findings F1, F2, F8b reproduced, fixed test-first (logs 08 → 09), not reproduced after; run 3 fooled by none | offline + LIVE C-LIVE |
| JS4 findings reused (11/20 remembered-live postings gone): [FINDINGS.md](../../js4-plan-evidence-memory/evidence/runs/FINDINGS.md "Fresh is not true") | why the expiry is 24 h | LIVE 2026-11-30 |
| JS3 blind audit (54 hand verdicts): [AUDIT.md](../../js3-filter-tool-score/AUDIT.md "Hand verdicts") | filter v1 → v1.1 | LIVE 2026-11-25 |

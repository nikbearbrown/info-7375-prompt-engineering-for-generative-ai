# 04 Plan

Packet document 4 of 10. Builds on my JS4 plan ([../../js4-plan-evidence-memory/PLAN.md](../../js4-plan-evidence-memory/PLAN.md))
and JS3 filter v1.1 ([../../js3-filter-tool-score/FILTER.md](../../js3-filter-tool-score/FILTER.md)).

| Step | Produces (evidence) | Depends on | Stop condition |
|---|---|---|---|
| P1 Gate written ([APPROVAL.md](../APPROVAL.md)) | commit `0dd8c67` | my answers | none: before code |
| P2 Eval set built, then my blind labels frozen | `52c6d18`, labels `06bbfad` (sha256 in `evalset/labels.sha256`) | P1 | labels must exist before the eval or live run |
| P3 Gate code + tests | `14a635d` (after the labels) | P1, P2 | any wrong version not caught → stop (`tools/check_wrong_versions.py`) |
| P4 Eval run | `evalset/RESULTS.md` | P2, P3 | refuses if labels.json ≠ labels.sha256 |
| P5 Live fetch (me) | `runs/20261213T215356Z-live/fetch.json` | P3 | any board not HTTP 200 → stop |
| P6 Propose (freeze) | `proposal.json` + fingerprint, review sheet | P5 | refuses to rewrite a frozen proposal |
| P7 My review | decision record in `state/decisions/` | P6, within 24 h | over budget → defer the rest |
| P8 Live re-check + gate apply | `recheck-*.json`, `state/gate-log.jsonl` | P7 | any §3 rule fails → refuse, write nothing |
| P9 Controlled failure + recovery | [06-premortem.md](06-premortem.md) §2 | P8 | — |
| P10 Review of packet, audit, decision, sign-off | [09-audit-note.md](09-audit-note.md), [10-transfer-reflection.md](10-transfer-reflection.md) | all | — |

**Budget:** 4 GETs per fetch, 4 per live re-check (one board list each). **Replanning triggers:** a changed posting
after approval (re-review only that item), expiry (new proposal), a failed eval case (logged in
[FINDINGS.md](../FINDINGS.md), fixed only as a logged amendment). **Slip:** P5 was planned for 2026-12-12 morning
and ran 2026-12-13 21:53 UTC ([FINDINGS.md F1](../FINDINGS.md)).

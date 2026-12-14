> Drafted by Claude Code on 2026-12-09; reviewed and accepted by Tushar Patel on 2026-12-10.

# 02 Data boundary

The authoritative inventory is [REGISTER.md, Data](../REGISTER.md#data). This page does not copy it. It adds only the pointers and the open gaps.

| Source | Label | Where | Provenance |
|---|---|---|---|
| Stripe (Greenhouse) and Notion (Ashby) listings, 2026-12-04 | public | `../js4-plan-evidence-memory/evidence/runs/live-day2/run-20261204T175113Z-77684b/raw/` | sha256 in [JS4 live-day2 MANIFEST.json](../../js4-plan-evidence-memory/evidence/runs/live-day2/MANIFEST.json) |
| Same boards, 2026-11-22 | public | `../js3-filter-tool-score/evidence/runs/live-text-1/raw/` | [JS3 README run table](../../js3-filter-tool-score/README.md) |
| Posting status (live / gone / unknown) | public-source, derived | `../js4-plan-evidence-memory/evidence/runs/live-day2/memory.json` | [config/gate.json](../config/gate.json) `status_store` |
| Cole Palmer persona; evaluation fixtures; synthetic approvals | synthetic | `../js1-contract-and-watch/persona/`, [evaluation/fixtures/](../evaluation/fixtures/), `out/synthetic-test/` (ignored) | Persona sha256 pinned in `config/gate.json` |
| Frozen sponsorship labels | public-source + my judgment | [labels/sponsorship-labels.csv](../labels/sponsorship-labels.csv) | Commit `b3da3ac6` |
| Live review records (packet, decision, session) | personal: my decision, its time and the text I typed; no home path or contact details; published by my choice 2026-12-09 (REGISTER.md row and the corrected [Changelog](../REGISTER.md#changelog)) | `out/` (ignored); copy in [evidence/live-run/](../evidence/live-run/) | [MANIFEST.json](../evidence/live-run/MANIFEST.json) |

**Retention and deletion.** The rule is to delete 30 days after final grading and any appeal ([REGISTER.md](../REGISTER.md#data)). No deletion has run yet.

**Exclusions.** The data excludes my real résumé, contacts, credentials and staff names ([REGISTER.md, Never](../REGISTER.md#what-the-agent-may-never-do)).

**Gaps found on 2026-12-09** ([REGISTER-REVIEW.md](../REGISTER-REVIEW.md)), and how REGISTER.md now handles them ([Changelog](../REGISTER.md#changelog)):

- The labels are Tushar's own classification, mapped to the brief's "Privacy and boundaries" and the course AI policy; no university policy was consulted (G1; after review, F09).
- `evidence/live-run/` is committed as course evidence (G2). After review F08, REGISTER.md classes it as personal, published by choice.
- 28 tracked JS2/JS3/JS4 files contain a home path and stay unedited, because those assignments are already submitted (G3).
- The deletion tooling covers `out/` only, so the other files are listed by hand at cleanup (G4).

**Constraint on the action map.** Everything above is read-only to the agent except `out/`. See [03 Action-surface map](03-action-surface-map.md).

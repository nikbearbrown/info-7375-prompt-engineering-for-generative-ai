# 02 · Data boundary

*Drafted by Claude; Atharva to confirm the labels.*

Labels follow the course policy: **public**, **synthetic**, **internal**, **personal**, **unknown**.

| Source / file | Label | Notes | Retention / deletion |
| :--- | :--- | :--- | :--- |
| `data/dev_clean.parquet`, `heldout_clean.parquet`, `reserve_clean.parquet` | public | NYC TLC trip records, Jan 2024, 5,000 rows each ([data/DATA.md](../data/DATA.md)) | kept in the repo |
| `~/Projects/seeded-faults-sandbox/yellow_2024_01.parquet` (source) | public | downloaded 2026-10-09; not committed | Atharva may delete it; only needed by `data/make_data.py` |
| `faults/catalogue.json` | synthetic | 16 planted faults written by Claude for this project | kept |
| `evalset/failcases/*.json` | synthetic | 11 deliberate failure cases | kept |
| `out/**` | derived from public | run traces, scorecards, evaluations | kept as evidence; may be deleted and regenerated |
| `out/<run>/model/*.json` (claude mode only; none exist yet) | derived from public | prompt = dev column statistics and suite; reply = model text. **Sent to Anthropic** through the `claude` CLI | kept as evidence of what the model was sent and what it said |
| `approvals/approvals.jsonl` (2 rows: Atharva's reject of v2 and approve of the recovery suite, 2026-12-14) | internal | approver name, decision, time, reviewed test ids | kept; it is the audit log of the gate |
| MCP tool results (`sf/mcp_server.py`) | public (derived) | dev-slice counts, one dev row before and after a fault, proposal summaries, returned to whichever MCP client calls them; never held-out or reserve data | not stored by the server; `propose_suite` writes `out/mcp-<name>/` |
| `owners.json`, `budget.json` | internal | configuration | kept |
| Atharva's résumé, contacts, transcripts | personal | **not used, not in this folder** | — |

**Whose data, consent, contest.** The trip records are published by the NYC TLC for public use. They contain no passenger or driver names; locations are zone ids, not addresses. No one in them is judged by this system. The only person whose data appears is the approver, by name in `approvals/`, and that is Atharva by choice. Data with personal information would need a new data boundary and a way for affected people to contest results, and the project does not have one.

**Terms of use.** The data comes from the TLC's public trip-record page. The system makes no web requests. The `claude` CLI is used under Atharva's own account.

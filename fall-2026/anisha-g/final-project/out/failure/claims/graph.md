# Claim-to-evidence graph (`out/failure/report_stale.json`)

| Claim | Verdict | Record | Recomputed from the record |
|---|---|---|---|
| **F1** All 2 of 2 shortlisted jobs are live (STALE writer: from memory v4, not re-checked). | **CONTRADICTED** | `out/failure/live_records.json` | NOT live in the records: [('greenhouse:lyft:8767715002', 'gone', 404)] |

```mermaid
graph LR
  F1["F1: All 2 of 2 shortlisted jobs are live (ST…"] -->|CONTRADICTED| RF1["out/failure/live_records.json"]
```

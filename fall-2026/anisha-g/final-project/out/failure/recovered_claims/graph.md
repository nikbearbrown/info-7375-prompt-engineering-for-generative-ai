# Claim-to-evidence graph (`out/failure/recovered_report.json`)

| Claim | Verdict | Record | Recomputed from the record |
|---|---|---|---|
| **F1** All 1 of 1 shortlisted jobs were live as of 2026-12-21T06:27:33+05:30 (direct GET at my approval). | **SUPPORTED** | `out/failure/live_records.json` | every shortlisted id has a live record; oldest 2026-12-21T06:27:33+05:30, within 2 h at 2026-12-21T06:29:22+05:30 |

```mermaid
graph LR
  F1["F1: All 1 of 1 shortlisted jobs were live as…"] -->|SUPPORTED| RF1["out/failure/live_records.json"]
```

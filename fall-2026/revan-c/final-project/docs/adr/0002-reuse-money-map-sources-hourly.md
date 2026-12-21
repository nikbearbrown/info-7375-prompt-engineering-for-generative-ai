# ADR 0002: Use all Money Map sources, hourly collection, PostgreSQL

- Status: **Accepted by owner** (2026-12-15). The implementation plan is waiting for approval.
- Replaces: ADR 0001 decisions 1 and 2 (source and slice). ADR 0001 decisions 3–6 (stack, dependencies, migrations, local database) do not change.

## Context
- The owner wrote Money Map (`mit-dci/payments-dashboard`). The owner says that permission to reuse its code and sources is not an issue. The owner accepts responsibility for any employer or IP question.
- Money Map collects data from Wise, Western Union, interbank FX APIs, exchange order books and chain RPCs. It keeps the data as JSON files in git. It has no database.
- The owner wants **all** of these sources, with remittance quotes **every hour**, not weekly.

## Decision
1. **Sources:** Use all the Money Map sources (see `docs/source-register.md`, sources 1–12). This includes the Wise and Western Union website endpoints.
2. **Code reuse:** Port the Money Map adapters into `ingestion/src/adapters/`. Fix these items during the port:
   - money values: decimal strings, not `number`
   - a missing fee: NULL, not `0`
   - a failed arithmetic check: reject the row or flag it, do not only log a warning
   - every row gets `parser_version`, `source_type` and the run ID
3. **Storage:** PostgreSQL. Each type of observation gets its own table: remittance quotes, interbank rates, exchange bids, network fees. The git JSON files go away.
4. **Cadence:** All three jobs run every hour: remittance, FX + exchange bids, and network fees. Each job is a separate process, so a slow job does not block the others. The interval is a setting.
5. **Milestones:** M1 builds the full pipeline locally with manual runs. M2 adds the hourly schedule on Railway. The hourly schedule starts only after you approve the Railway resources (they cost money).

## Risks the owner accepts, and the controls
| Risk | Control |
|---|---|
| The website endpoints have no documentation. They can change or break without notice. | Strict response validation. Each failure is recorded with a category. The last good data stays, and the stale state is visible. |
| Hourly calls increase the chance of a block (Wise: about 270 requests/hour, WU: about 90). | One request at a time per provider, with a delay between requests. Honour `Retry-After`. On HTTP 403, a CAPTCHA, or an HTML response, **stop that provider for the run** and record `blocked`. Never try to get around a block (no browser user-agent spoofing, no proxies). |
| Provider terms of use | The rows are labelled `source_type = 'website_endpoint'`, so the data can be filtered out before anything is published. |
| Old Money Map history has mixed meanings | Do not import it in M1. An optional import can come later, with a `parser_version = 'moneymap-legacy'` label. |

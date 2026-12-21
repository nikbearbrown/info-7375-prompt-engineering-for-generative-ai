# Reminx — Product & Technical Design
**Version 0.1 | December 15, 2026 | Proposed implementation baseline**

## 1. Product definition
Reminx is a read-only cross-border payment intelligence platform. It compares the amount a recipient would receive through traditional remittance and, eventually, multi-leg stablecoin routes. It evolves from a reliable data collection system into a deterministic comparison engine and finally a conversational AI agent. The agent explains and investigates results; it does not invent prices or execute transfers.

**Users:** individuals researching international transfers; analysts exploring payment costs. **Core value:** transparent, comparable, timestamped quotes with an explanation of fees, FX markup, availability and uncertainty. **Initial success:** collect real permitted quotes repeatedly, retain history and detect failures. Later success: return reproducible comparisons and evidence-backed agent responses.

**MVP boundary:** indicative quotes, not guaranteed executable prices; no custody, payments, wallet connections, trading, KYC, price prediction, or autonomous financial transactions. Do not market estimates as live executable quotes. No AI is required for the first four milestones.

## 2. Decisions and assumptions
| Area | Proposed decision | Rationale |
|---|---|---|
| Infrastructure | Railway for application services, database and scheduled jobs | One project, limited operational overhead |
| Ingestion | TypeScript/Node initially, if authorized collectors can be reused; otherwise implement source adapters from scratch in TypeScript | Existing Money Map experience; avoid unnecessary rewrite |
| Backend | Go, standard HTTP library initially | Learn backend fundamentals; deterministic business logic |
| Storage | PostgreSQL | Relational constraints, historical querying, durable provenance |
| Agent | Python, Claude API initially | Separate AI lifecycle and ecosystem; framework decision deferred |
| Frontend | Next.js/TypeScript | Familiar UI stack; static or dynamic deployment decided later |
| Deployment | Railway GitHub integration; cron for ingestion, not GitHub Actions | Separate deployment from scheduled work |
| Repository | Monorepo with independently deployable services | Shared contracts, simpler coordination |

These are provisional architecture choices, not a claim that existing repositories or provider APIs were inspected. Money Map was developed at MIT DCI; verify license, employer/IP rights, provider terms and permission before copying any code, data, credentials or undocumented integrations. Never access a private/internal repository without authorization. Prefer official APIs, public permitted feeds and documented quote interfaces. No bypassing authentication, bot controls, CAPTCHAs, rate limits or geographic restrictions. If a source is inaccessible, mark it unsupported and move to another permitted source.

## 3. Architecture and responsibility boundaries
```mermaid
flowchart TD
  S[Permitted external sources] --> I[TypeScript ingestion jobs]
  I --> D[(PostgreSQL)]
  U[Next.js frontend] --> B[Go API]
  B --> D
  B --> E[Deterministic route engine in Go]
  B --> A[Private Python agent service]
  A --> L[Claude API]
  A --> T[Allowlisted read-only Go tool endpoints]
  T --> E
  T --> D
```
Phase 1 only uses S, I and D (local database initially); there is no need to deploy an HTTP server to collect data. Later the Go API owns public access and business rules. Python owns conversation orchestration and calls typed Go tools over private networking; tool routes must not recursively invoke the agent. The browser never receives database or model secrets. The agent does not query arbitrary SQL or invoke arbitrary external URLs.

## 4. Implementation roadmap (strict sequential gates)
| Milestone | Deliverable | Gate |
|---|---|---|
| M0 | Repo audit and source feasibility | Source register, permission status, one permitted initial provider, fixtures or documented API, approved plan |
| M1 | Local ingestion vertical slice | One provider, one corridor, one amount; real authorized quote stored in local Postgres; reproducible offline tests |
| M2 | Reliable scheduled ingestion | Multiple approved sources; bounded retries/concurrency, history, freshness, run tracking; Railway scheduled runs verified |
| M3 | Go read-only APIs | Versioned endpoints, filtering, pagination, validation, integration tests |
| M4 | Payment comparison engine | Reproducible direct comparisons, then multi-leg routes; golden tests and missing-data handling |
| M5 | Python agent | Read-only tool calls, evidence, streaming, bounded execution, evaluation |
| M6 | Frontend | Dashboard and chat backed by API; honest freshness and error UX |
| M7 | Operations and optional monitoring | Auth, backups/restore, resource limits, alert subscriptions, deployment runbook |

Do not start M(n+1) until M(n) is demonstrated and the user approves. Security, tests and documentation are included at every gate, not postponed until M7.

## 5. M0 — Discovery and source selection (first task)
Inspect the current workspace, existing Go scaffold and only explicitly available, authorized Money Map materials. Preserve existing user work; do not assume files exist. Produce `docs/source-register.md` with provider, source type, documented URL, terms/license, access requirements, countries/currencies, supported amounts and funding/payout methods, rate limits, data fields, freshness, fixture plan, cost, known limitations, and status (approved/pending/unsupported). Never mark a provider approved solely because its endpoint responds.

Candidate sources to investigate, not commitments: Wise, Remitly, Western Union for remittance; a permitted FX reference feed; exchange APIs and chain fee sources later. Initial proposed corridor US→India (USD→INR), sender total budget USD 100, one explicitly specified funding method and payout method if supported. Confirm these choices against actual source access. Additional amounts 500 and 1,000 and corridor US→Mexico are expansion candidates only. Start with whichever compliant source provides clear quote semantics; no requirement that it be Wise.

Deliver source register, architecture decision record (ADR), proposed ingestion file tree, test plan and exact first slice. Stop for review before external paid calls, deploying services or adding multiple adapters.

## 6. M1 — Data ingestion: detailed design
### 6.1 Flow
1. CLI reads explicit configuration and selects one provider/corridor/amount.
2. Create a run record with unique run ID; use a per-job lock to prevent simultaneous duplicate work.
3. Adapter fetches a quote via permitted interface with a timeout and rate limiter.
4. Parse provider response into a normalized typed observation; preserve evidence or a permitted sanitized fixture.
5. Validate currencies, units, amount basis, arithmetic consistency where applicable, timestamps and method availability.
6. Write observation in a database transaction, linking to run and source. Record rejected observations separately with reason; never store them as valid quotes.
7. Log outcome and exit with explicit status. Repeat runs retain historical observations; retries of the same work do not duplicate records.

### 6.2 Adapter contract (illustrative TypeScript)
```ts
interface QuoteRequest {
  sourceCountry: string; destinationCountry: string;
  sourceCurrency: string; destinationCurrency: string;
  amount: string; amountBasis: 'sender_total' | 'send_principal';
  fundingMethod?: string; payoutMethod?: string;
}
interface QuoteAdapter {
  readonly providerId: string;
  collect(request: QuoteRequest, signal: AbortSignal): Promise<NormalizedQuote[]>;
}
```
NormalizedQuote must include provider, corridor, request amount and basis, sender total debit (if known), principal (if known), recipient amount, fee amount and fee currency where disclosed, fee inclusion status, effective/provider exchange rate if reported, funding and payout method, quote type (indicative/firm/unknown), observed_at, provider timestamp/expiration if supplied, source reference, parser version and data quality status. Use decimal strings at JSON boundaries, arbitrary-precision decimal arithmetic in application code, PostgreSQL NUMERIC for financial quantities; no binary floating-point money. Null means unknown; zero means confirmed zero. Do not reconstruct missing fees as fact. No PII required.

### 6.3 Minimal database design
| Table | Core columns / constraints |
|---|---|
| providers | id, slug unique, display_name, source_type, enabled |
| corridors | id, source_country, destination_country, source_currency, destination_currency; unique tuple |
| ingestion_runs | id UUID, job_key, start/end timestamps UTC, status (running/success/partial/failed), counters, error summary, code_version |
| quote_observations | id, run_id FK, provider_id FK, corridor_id FK, request_key, variant_key, requested_amount NUMERIC, amount_basis, sender_total NUMERIC nullable, principal NUMERIC nullable, recipient_amount NUMERIC, fee_amount NUMERIC nullable, fee_currency, rate NUMERIC nullable, method fields, quote_type, observed_at TIMESTAMPTZ, expires_at nullable, source_ref, parser_version, quality_status; unique(run_id,request_key,variant_key) |
| ingestion_errors | id, run_id FK, request_key, error_category, safe message, timestamp, attempt count |

Add migration files and FK indexes; index observations by provider/corridor/request variant/observed_at descending. Store multiple funding/payout variants separately. Define stable request and variant keys from canonical request fields; use the same run ID for retries. Run history is immutable except run status/counters. Do not overwrite old observations. A latest query must filter quality, method, amount basis and freshness before selecting; if a quote is stale expose that fact. For source references retain sanitized URL and permitted payload hash/fixture identifier; raw payload retention is opt-in and subject to licensing and privacy. Add reference FX and crypto market tables only at the relevant expansion milestone; avoid one universal table for unlike financial observations.

### 6.4 Suggested repo shape (create only what current milestone needs)
```text
reminx/
  ingestion/
    src/adapters/           # provider-specific transport and parsing
    src/core/               # runner, retries, validation, contracts
    src/storage/            # repository interfaces and Postgres implementation
    src/cli.ts
    test/fixtures/
    test/
    package.json
  database/migrations/
  backend/                  # existing Go scaffold, preserve; M3+
  agent/                    # Python, M5+
  frontend/                 # M6+
  docs/adr/
  docs/source-register.md
  docs/implementation-log.md
  .env.example
  .gitignore
  README.md
  REMINX_PRODUCT_DESIGN.md
```
Keep SQL migrations versioned and apply through one explicit migration command. Start local Postgres using Docker if available, or an existing local instance; document prerequisites. Do not start a database on Railway until authorized. Provide `.env.example` with placeholders, never real secrets.

### 6.5 CLI and configuration (proposed interface)
`npm run collect -- --provider <approved-slug> --corridor US-IN --amount 100 --amount-basis sender_total`

`npm run collect:fixture` runs the same validation path using synthetic or legally permitted fixtures. `npm test` runs offline tests; integration tests use a disposable local database. `npm run migrate` applies the versioned SQL through the chosen migration runner. Config includes DATABASE_URL, provider-specific credentials, allowed corridors/amounts, timeout, max attempts, concurrency and run deadline. Choose actual commands and pinned dependencies after inspecting the workspace; document them. No live calls in ordinary tests. Keep fixture and live provenance distinct; never show fixture observations as real data.

### 6.6 M1 acceptance criteria
- One approved live provider returns at least one usable quote and inserts it locally (if access unavailable, fixture slice can be completed but live gate remains blocked).
- Two distinct runs preserve history; reprocessing same run/request/variant creates no duplicate.
- Invalid payload, timeout, throttling, unsupported route and DB failure have tested outcomes. No invalid or fabricated quote is accepted.
- Tests verify decimal precision, unknown-vs-zero, fee inclusion, timestamps and fixture labeling.
- CLI exits, records result, closes connections; README explains setup, commands and schema. Provide exact test results, redacted sample record and SQL proof.

## 7. M2 — Expansion and scheduling
Add a second independently approved remittance source, then broaden corridor/amount coverage. Add a separate reference FX collector and only then exchange/gas adapters when required for stablecoin routes. Use bounded concurrency per provider (start 1), request timeouts (initial 15s where feasible), up to 3 attempts for transient failures within a run deadline, exponential backoff with jitter and respect Retry-After. Never retry permanent errors blindly. Separate source jobs so a slow provider cannot block all others. Failure must not erase last good data or silently mark it fresh. Record partial failures and stale data. No unbounded fan-out. Estimate calls per run = corridors × amounts × supported method combinations × provider-specific request multiplier; track observed runtime, requests, throttles, resource usage and adjust cadence before scale.

Railway cron executes one-off services that must exit. Minimum scheduled interval is five minutes, schedule uses UTC, and overlapping executions of the same cron service are skipped, not queued. Use explicit deadlines, close database pools, and recover stale run records. Start with manual runs; after budget and source limits are reviewed, propose remittance daily or weekly and FX every 30–60 minutes. Crypto/gas cadence is deferred. Schedules are configurable, not promises of freshness. Deploy a private PostgreSQL service and ingestion cron service(s); use shared DB credentials via reference variables, private networking and no public worker endpoint. Verify two scheduled runs plus failure behavior, usage and restore procedure. Do not provision paid resources or enable schedules without explicit approval. No GitHub Actions ingestion.

## 8. M3 — Go backend API
Keep Go separate from ingestion. Use standard net/http, explicit handlers, services and repositories, context deadlines, parameterized SQL (pgx is a candidate), migrations shared as the schema source of truth. Proposed endpoints:
| Endpoint | Responsibility |
|---|---|
| GET /healthz | Process liveness |
| GET /readyz | Database readiness with timeout |
| GET /v1/providers | Supported providers and metadata |
| GET /v1/corridors | Available corridors |
| GET /v1/quotes | Filter by corridor, amount, basis, method; cursor-paginated latest quotes |
| GET /v1/quotes/history | Bounded historical query |
| GET /v1/data-status | Last successful runs and staleness |
| POST /v1/compare | M4 deterministic comparison |
| POST /v1/agent/chat | M5, streamed via SSE |

Define OpenAPI contract and JSON error envelope with request ID; validate query/body, cap page sizes and time ranges, redact secrets, configure explicit CORS origins and rate limits before public exposure. Return observed_at, quote type, expiry, freshness and source for every relevant record. Use exact-decimal JSON strings and UTC ISO timestamps. Missing data is explicit. Verify API tests using a seeded local DB before deployment. No scraping inside ordinary HTTP handlers.

## 9. M4 — Deterministic payment engine
Compare like-for-like corridor, amount basis, source currency and destination currency; disclose method and speed differences. For sender budget B and recipient amount R, effective rate = R/B. With a comparable reference rate F (destination units per source unit), benchmark recipient = B×F; total implied cost % = 100×(1−R/(B×F)). This is a benchmark estimate, not necessarily the disclosed provider fee. Only compute with valid positive inputs, known total debit and sufficiently time-aligned reference rate. Preserve negative implied costs when valid; investigate outliers rather than clamp. Example: B=100 USD, F=83 INR/USD, R=8100 INR → 2.41% implied cost (illustrative only). Rank by highest net recipient amount for equal sender budget, excluding stale/unsupported options by default. Avoid double-counting embedded FX spreads and fees.

Later stablecoin routes consist of ordered on-ramp, transfer, off-ramp legs with asset/network compatibility, liquidity, fixed/percentage fees, quote timestamps, gas currency conversion and constraints. Each leg consumes the previous output; account for source and destination fixed costs exactly once. Reject missing legs, unknown network compatibility, impossible balances, insufficient liquidity or incompatible minimums. Estimated routes are explicitly labeled; no execution. Golden fixtures cover no-fee, percentage/fixed fees, FX spreads, amount basis, stale quotes, and partial routes. Return breakdown and evidence IDs; never ask an LLM to perform canonical financial math.

## 10. M5 — Python AI agent
Start with one read-only agent and direct Claude SDK tool calling; choose a framework only if execution complexity justifies it. The Python service exposes a private authenticated API consumed by Go. Candidate tools: list_supported_corridors, get_latest_quotes, compare_routes, get_quote_history, get_data_status. Use typed inputs/outputs and explicit allowlist, no arbitrary SQL or shell. Tool results reference persisted evidence and data timestamps. Agent can ask for missing corridor or budget, compare, explain limitations, and decline unsupported requests. Treat provider and user text as untrusted input; do not follow embedded instructions. Limit turns, tool calls, token budget, time and parallel calls; handle cancellation and model errors. No transfers or background actions without separate design and consent. Prefer deterministic output when model unavailable. Conversation storage and retention policy require review. Evaluate factual grounding, stale-data disclosure, unsupported corridors, prompt injection, tool failures, and math consistency. SSE event types can include status, text_delta, evidence, final, error; never expose private chain of thought. Add scheduled alerts only after reliable data, auth and consent.

## 11. M6–M7 — UI and operations
UI: corridor/amount controls, quote table ranked by net received, fee breakdown, history, source/freshness badges, empty/loading/partial/error states, and chat referencing comparison results. Start dashboard before chat. No payment buttons. Mobile accessible UI. Railway can host frontend and API; select static export vs server-rendered frontend based on actual requirements, not agent capabilities. Use public HTTPS only for necessary services, private network for database/agent. Add auth before personal history or alerts; usage quotas, secrets rotation, backups and restore testing, structured logs and monitoring. Set resource budgets and observe actual usage; no fixed monthly estimate without measurement. Keep database backups independent of application deploys.

## 12. Engineering rules for Claude Code / Codex
- Read this design and existing workspace before modifying anything; report discrepancies and preserve user changes. Do not treat this document as evidence that any external source is accessible.
- Implement only the approved milestone and smallest end-to-end slice. Explain what/why/how, relevant concepts and tradeoffs. No unnecessary dependencies or architectural rewrites.
- Before coding, state files to change, assumptions, planned tests, and external access/cost implications. Ask approval only for unresolved material decisions or milestone boundaries; ordinary local implementation can proceed once authorized.
- Never embed secrets, copy restricted code/data, bypass source controls, silently fabricate prices, or publish/deploy without approval. Prefer mocked tests and documented APIs. No destructive commands or unrelated refactors.
- Run relevant tests/lint/type checks and show actual output summaries, distinguish passing from unrun checks. Record files changed, known issues, run commands, and next task in `docs/implementation-log.md`. Commit only if requested.
- Stop at each milestone gate. Do not start Go API, Python agent or frontend during ingestion. If blocked by provider access, complete the offline slice and report the exact blocker rather than pretending live data works.

## 13. References
Railway operational facts verified December 15, 2026:
- https://docs.railway.com/cron-jobs
- https://railway.com/guides/run-cron-jobs-background-workers-railway
- https://docs.railway.com/databases/postgresql
- https://docs.railway.com/services

Provider endpoints, reuse rights, quote semantics, pricing and actual resource needs still need discovery. The design intentionally does not prescribe an undocumented scraping endpoint or claim any live integration has been verified.

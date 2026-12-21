# M1 and M2 plan (revision 2, waiting for approval)

Revision 2 follows ADR 0002. It uses all the Money Map sources, PostgreSQL, and an hourly schedule in M2.

## Scope

| Milestone | Content | External effect |
|---|---|---|
| **M1** | Pipeline for all sources. Manual runs from the CLI. Data goes into Railway PostgreSQL (`reminx_dev` for trials, `reminx` for real runs). Offline tests use PGlite. | Live calls only when you run them (or approve my test runs) |
| **M2** | Hourly schedule on Railway: PostgreSQL + 3 cron services. Freshness and stale-run recovery. | Paid Railway resources. **Needs your approval first.** |

Not in M1 or M2: Go API, Python agent, frontend.

## 1. Jobs

| Job key | Sources | Requests per run | Expected time |
|---|---|---|---|
| `remittance:wise` | Wise v3 quotes + v4 comparisons | about 270 | about 3–5 min (serial, 400 ms delay) |
| `remittance:western_union` | WU catalog | about 90 | about 1–2 min |
| `fx` | exchangerate.fun (+ fallback), exchange order books | about 17 | < 30 s |
| `network-fees` | EVM RPCs, Solana RPC, TronGrid, mempool.space | about 9 | < 30 s |

Each job:
- is a separate CLI command and a separate process
- takes its own lock
- has its own deadline (remittance 20 min, others 3 min)

Wise and WU are separate jobs, so a Wise block does not stop WU.

## 2. Components

| Component | Function |
|---|---|
| `cli.ts` | `collect <job>`. Exit codes: 0 success, 2 partial, 1 failed, 64 bad usage. |
| `config.ts` | Settings: corridors, amounts, timeouts, max attempts, delay, deadline, `DATABASE_URL` |
| `core/runner.ts` | Lock → run row → collect → validate → write → finish the run |
| `core/http.ts` | `fetch` with timeout and deadline. Classifies errors: `timeout`, `throttled`, `blocked` (403, CAPTCHA, HTML), `http_transient`, `http_permanent`, `invalid_payload`. |
| `core/retry.ts` | Max 3 attempts for transient errors. Exponential backoff with jitter. Honours `Retry-After`. After `blocked`, the provider stops for this run. |
| `core/validate.ts` | One validator per observation type. A rejected row goes to `ingestion_errors` with the reason. |
| `core/decimal.ts` | Converts provider numbers to decimal strings. Uses `decimal.js` for checks. |
| `adapters/wise/` | Ported from Money Map: v3 parse, v4 ACH with the cross-check |
| `adapters/western-union/` | Ported: status handling, fund-in/fund-out mapping, speed codes |
| `adapters/interbank/` | Primary source + fallback. Records the provider timestamp. |
| `adapters/exchanges/` | One parser per exchange. Best bid, depth, timestamp. |
| `adapters/network-fees/` | Ported gas logic for each chain. Fee in native units (no USD price). |
| `storage/` | Migration runner and repository (parameterized SQL) |

## 3. Database schema (`database/migrations/`)

### `0001_core.sql`: shared tables
- `providers` (slug unique, display_name, source_type `website_endpoint|documented_api|public_api|rpc`, enabled)
- `corridors` (unique country/currency tuple; seed: the 10 Money Map corridors)
- `ingestion_runs` (UUID, job_key, status `running|success|partial|failed`, started/finished, counters, error_summary, code_version, `data_origin live|fixture`)
- `ingestion_errors` (run_id, provider, request_key, variant_key, category incl. `blocked`, safe_message, attempt, occurred_at)

### `0002_remittance.sql`: `quote_observations`
The columns are the same as in revision 1, plus:
- `pay_in_code`, `pay_in_category`, `pay_out_code`, `pay_out_category` (raw provider code + a normalized category)
- `fee_provider`, `fee_pay_in`, `fee_discount` (NULL when unknown)
- `delivery_min_minutes`, `delivery_max_minutes`, `speed_label`
- `source_endpoint` (`wise_v3`, `wise_v4_comparison`, `wu_catalog`)

`UNIQUE (run_id, request_key, variant_key)`. Index on (provider, corridor, amount, variant, observed_at DESC).

### `0003_fx.sql`
- `fx_reference_rates`: run_id, source, base `USD`, quote currency, rate `NUMERIC`, provider_timestamp, observed_at. `UNIQUE (run_id, source, quote_currency)`.
- `exchange_bids`: run_id, exchange, asset (`USDC|USDT`), currency, best_bid, bid_depth_base, provider_timestamp, observed_at. `UNIQUE (run_id, exchange, asset, currency)`.

### `0004_network_fees.sql`
- `network_fee_observations` (as built): run_id, chain, `transfer_kind` (`token_transfer|native_transfer`), native_symbol, fee_base_units, fee_native, unit_price + unit, units_used, is_complete, method, observed_at. `UNIQUE (run_id, chain, transfer_kind)`. No USD columns (no CoinGecko, owner decision 2026-12-16).

Rules for all tables:
- History is append-only.
- `NUMERIC` for all money and rates.
- NULL = unknown.
- Benchmark pairing (quote ↔ interbank, max age 2 h) is a **query** in M4. It is not a copied column.

## 4. File tree (M1)
```text
reminx/
  README.md  .gitignore  .env.example
  database/migrations/0001_core.sql … 0004_network_fees.sql
  ingestion/
    package.json  tsconfig.json
    src/cli.ts  src/config.ts
    src/core/{runner,http,retry,validate,decimal,keys,contracts,errors}.ts
    src/adapters/wise/{v3,v4,parse,index}.ts
    src/adapters/western-union/{client,parse,index}.ts
    src/adapters/interbank/index.ts
    src/adapters/exchanges/{index,bitso,mercado-bitcoin,coindcx,coinspro,indodax,btcturk,luno,quidax}.ts
    src/adapters/network-fees/{index,evm,solana,tron,bitcoin,prices}.ts
    src/storage/{db,migrate,repository}.ts
    test/fixtures/<source>/*.json        (live-captured or synthetic, labelled)
    test/*.test.ts
```

## 5. Tests (offline, `npm test`)

| Area | Cases |
|---|---|
| Wise | v3 parse. `BANK_TRANSFER` stays labelled wire. ACH is accepted only when the v4 wire agrees with the v3 wire. The fee identity holds. A missing fee gives NULL. A disabled option is rejected. |
| WU | status 0, 1 with data, 1 without data, >1. Speed codes. Fund-in filter. |
| Interbank | Primary OK. Primary 403 → fallback used. Both fail → run `failed`, last good data kept. |
| Exchanges | One parser test per exchange. An empty book is rejected. |
| Network fees | Calculation per chain, in native units. A missing L2 L1-fee part → row flagged `is_complete = false`. |
| HTTP/retry | Timeout, 429 + `Retry-After`, 5xx retry, 400 no retry, 403/HTML → `blocked` and the provider stops |
| DB (PGlite) | Migrations apply. The same run ID writes no duplicates. Two runs keep history. A DB error rolls back. A second run cannot start while the lock is held. |
| CLI | Exit codes. Connections close on all paths. |

## 6. Steps

| Step | Work | Live calls? |
|---|---|---|
| 1 | Scaffold `ingestion/`, migrations, migration runner, PGlite tests | No |
| 2 | Core: http, retry, keys, decimal, runner, repository + tests | No |
| 3 | Wise adapter (port) + tests | No |
| 4 | Western Union adapter (port) + tests | No |
| 5 | **Live check, remittance:** 1 corridor (US-IN) × 1 amount (100) per provider. Save the live fixtures. Then one full run per provider into local PostgreSQL. | **Yes, needs your OK** |
| 6 | Interbank + exchange bids adapters + tests, then a live check | Yes, at the end |
| 7 | Network fees adapter + tests, then a live check | Yes, at the end |
| 8 | README, SQL proof (2 runs, history, no duplicates), M1 demo | No |
| M2 | Railway: PostgreSQL + 3 cron services, hourly `0 * * * *`. Stale-run recovery. Verify 2 scheduled runs. | **Paid resources, needs your OK** |

## 7. Prerequisites for you
- Railway (ADR 0003, option B): Hobby plan, Railway CLI, `railway login`. The PostgreSQL service has 2 databases: `reminx` (production) and `reminx_dev` (development).
- Local `psql` (already installed through Homebrew) is used as the client for `railway connect`.

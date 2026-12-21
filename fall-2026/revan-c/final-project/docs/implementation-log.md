# Implementation log

## 2026-12-15 — M0: discovery and source selection

**Done**
- Audited the workspace. It contained only `.claude/settings.local.json`: no Go scaffold (this contradicts design §5/§6.4), no Money Map materials, and no git repo.
- Toolchain: Node v26.0.0, npm, Go 1.27.3. Missing: Docker, PostgreSQL.
- Researched sources from public documentation only (no live API calls). Wise's unauthenticated quote is the only documented, keyless, free remittance quote. Remitly needs a partner agreement. Western Union's portal was unreachable. The Wise Comparison API needs a token. Frankfurter is deferred to reference FX.

**Files added**
- `REMINX_PRODUCT_DESIGN.md` (copied from ~/Downloads, unchanged)
- `docs/source-register.md`
- `docs/adr/0001-initial-ingestion-slice.md`
- `docs/m1-plan.md`
- `docs/implementation-log.md`

**Tests:** none (no code written in M0).

**Blockers / open decisions**
1. Wise API terms page not found (404s). You need to review it.
2. Possible restriction on storing unauthenticated quotes long-term, which conflicts with keeping quote history. Decision needed (source register, Open questions §2).
3. Local PostgreSQL is not installed (needed only for the live run; tests use PGlite).
4. Approval needed for the M1 plan and for the single live Wise call at M1 step 8.

**Next:** await M0 gate approval → M1 step 1.

## 2026-12-15 — M0 addendum: Money Map prior-art review

**Done**
- Read https://github.com/mit-dci/payments-dashboard (commit `b379bd6`) as a read-only clone in a temporary folder. No code was run or copied.
- Found: no LICENSE file. The quote scrapers call undocumented Wise and Western Union website endpoints. GitHub Actions commit JSON to git weekly (quotes) and hourly (FX, gas).
- Added `docs/prior-art-payments-dashboard.md`.
- Updated `docs/source-register.md` (sources 6–10) and `docs/m1-plan.md` (parser tests from lessons learned).

**Decision unchanged:** M1 uses the documented Wise quote API.

**Tests:** none (no code).

## 2026-12-15 — M0 revision 2: all Money Map sources, hourly, PostgreSQL

**Owner decisions**
- The owner wrote Money Map. Reuse of its code and sources is permitted.
- Use all Money Map sources, including the Wise and Western Union website endpoints.
- Remittance quotes every hour (not weekly).
- PostgreSQL storage (not git JSON files).

**Files**
- Added `docs/adr/0002-reuse-money-map-sources-hourly.md`.
- Rewrote `docs/source-register.md` (sources 1–15).
- Rewrote `docs/m1-plan.md` (revision 2: 4 jobs, 4 migrations, 8 steps, M2 Railway schedule).

**Open**
- Approval of the M1 revision 2 plan.
- Local PostgreSQL install (owner).
- `COINGECKO_DEMO_API_KEY` (owner, step 7).
- M2 Railway resources (later approval).

**Tests:** none (no code).

## 2026-12-15 — Rename: Crosswalk → Reminx

- Owner rule: the product name is **Reminx**.
- Renamed `CROSSWALK_PRODUCT_DESIGN.md` → `REMINX_PRODUCT_DESIGN.md`. Replaced the name in all docs. The original file in ~/Downloads is unchanged.
- Local database: renamed `crosswalk` → `reminx` (PostgreSQL 17.12, Homebrew, port 5432).
- `DATABASE_URL=postgresql://revan@localhost:5432/reminx`

## 2026-12-15 — Railway review (ADR 0003, proposed)

- Read the Railway pricing, cron, PostgreSQL, backup, networking and CLI docs. No Railway resources were made.
- Estimate: about 2.0M remittance rows/month (about 1 GB/month). Hobby ($5/month incl. $5 usage) covers the compute. The 5 GB volume limit is reached after about 4–5 months.
- Recommendation: local DB for M1 development, Railway Hobby for M2 production (hourly cron).
- Decision needed from the owner.

## 2026-12-15 — Decision: Railway only (ADR 0003 accepted, option B)

- The owner chose Railway PostgreSQL now, for development and production.
- Plan: one Hobby project, one PostgreSQL service, 2 databases (`reminx`, `reminx_dev`).
- Waiting on the owner: install the Railway CLI, log in, and choose the Hobby plan (the payment details are for the owner to enter).

## 2026-12-15 — Railway project and PostgreSQL made

- Workspace: `reminx` (ID 427294a2-…). Project: `reminx` (ID 4e36abca-7f32-4fe9-8de9-96c799b61978). Environment: `production`.
- Service `Postgres`: image `postgres-ssl:18` (**PostgreSQL 18**, not 17), status Online, volume 0.0 / 4.9 GB, **region `ams` (Amsterdam)**.
- This folder is linked to the project (`railway status`).
- Blocked: `railway connect Postgres --tunnel-only` needs an SSH key (none in `~/.ssh` or the agent). The databases `reminx` and `reminx_dev` are not made yet.
- Open question: move the region to US East before any data (the scrapers quote for US senders, and the owner is in the US).

## 2026-12-15 — Railway databases made

- The owner made an ed25519 SSH key and registered it with `railway ssh keys add`.
- Tunnel: `railway connect Postgres --tunnel-only --port 55432` works (user `postgres`, the password is shown by the tunnel and is never stored in the repo).
- Server: PostgreSQL 18.7. Local client: psql 17 (works; upgrade the client to 18 later for full `\d` support).
- Made the databases `reminx` (production) and `reminx_dev` (development). Both are empty (about 7.7 MB each).
- Still open: region `ams` → US East.

## 2026-12-15 — Postgres moved to US East

- `railway scale --service Postgres us-east=1 ams=0`. Note: the first try (`eu-west=0`) did not remove the `ams` replica, because `ams` is a separate region key. The second command fixed it before the deploy finished.
- The volume migrated (Migrating → Ready), and the service is Online in **US East** (`us-east4-eqdc4a`).
- Check after the move: `reminx` and `reminx_dev` both exist, and `reminx` answers queries.

## 2026-12-15 — M1 steps 1–4 (offline) done

**Files**
- Root: `README.md`, `.gitignore`, `.env.example`
- `database/migrations/0001_core.sql` (providers, corridors, runs, errors, seeds), `0002_remittance.sql` (quote_observations)
- `ingestion/package.json` (pinned: pg 8.23.1, decimal.js 10.6.0; dev: typescript 7.0.2, @types/node 26.6.12, @types/pg 8.23.1, @electric-sql/pglite 0.6.3), `tsconfig.json`
- `ingestion/src/core/`: errors, http, retry, decimal, keys, contracts, validate, runner, fixture-http
- `ingestion/src/storage/`: db (pg + advisory lock), migrate (checksummed), repository
- `ingestion/src/adapters/wise/` (v3 + v4 ACH cross-check), `ingestion/src/adapters/western-union/`
- `ingestion/src/config.ts`, `ingestion/src/cli.ts`
- Tests: migrate, core, wise, western-union, runner (PGlite), cli. Fixtures: synthetic only (labelled `"kind": "synthetic"`).

**Results**
- `npm test`: 55 tests, 55 pass, 0 fail (about 3.6 s).
- `npm run typecheck`: 0 errors.
- Railway `reminx_dev`: migrations 0001 and 0002 applied; a second migrate applied nothing.
- Fixture runs in `reminx_dev`: Wise 5 stored + 1 rejected (disabled BALANCE); WU 5 stored. All rows `data_origin = 'fixture'`.
- Production database `reminx`: not touched.

**Design notes**
- Wise asks for a **sender total** (fee inside the 100). WU asks for a **principal** (fee added on top). `amount_basis` records this. The M4 comparison must not compare these directly.
- A failed v4 call loses only the ACH row (recorded as an error; the run is `partial`).
- Fix found during tests: the provider/corridor lookup ran inside the transaction on a second connection, which deadlocked on PGlite. It now runs before the transaction.

**Known gaps**
- No live data yet. The field mapping comes from Money Map code and is not yet checked against real responses.
- `git init` not done; no GitHub repo yet.

**Next:** M1 step 5: one live call per provider (US-IN, 100 USD). Needs owner approval.

## 2026-12-16 — M1 step 5: first live calls (approved by owner)

**Run** (into Railway `reminx_dev`, `MAX_ATTEMPTS=1`, `--record`):
- `remittance:wise` US-IN 100 → run `8861a58e…`: success, 3 requests, 5 stored, 1 rejected (BALANCE disabled: "not available in your country").
- `remittance:western_union` US-IN 100 → run `5523bb2c…`: success, 1 request, 12 stored (3 services: Direct to Bank, UPI, Money In Minutes × CC/DC/AC/AR).
- Total external requests: 4. No 403, 429 or block.

**Mapping check against real responses**
- All 17 live rows: `quality_status = ok`. The fee arithmetic reconciles for every row.
- Wise: `providedAmountType = SOURCE`, so the fee is inside the 100 (sender_total confirmed). `rateType = FIXED`, `rateExpirationTime` present → stored as `expires_at`.
- Wise ACH cross-check passed: v4 wire fee 7.50 = v3 wire fee 7.50; v4 ACH fee 1.59.
- Wise v4 wire delivery `PT10H46M39S` replaced the v3 ETA (647 min). ACH delivery `PT1S`.
- WU: `status 1, P0039 "FOUND ITEMS ABOVE MAX PAYOUT"` with data → accepted, as designed. WU ACH slow (AC) has a better rate (91.59) than the other methods (90.76).
- No personal data in the responses (checked for email, token, session, cookie, user, profile).

**Snapshot (indicative, 2026-12-16 04:33 UTC, US→IN, 100 USD)**
| Provider / method | Sender pays | Fee | Recipient gets (INR) |
|---|---|---|---|
| Wise ACH (v4) | 100.00 | 1.59 | 9,060.85 |
| Wise debit card | 100.00 | 2.63 | 8,965.10 |
| Wise wire | 100.00 | 7.50 | 8,516.71 |
| WU ACH slow → bank | 101.99 | 1.99 | 9,159.00 |
| WU debit card → bank | 101.99 | 1.99 | 9,077.00 |
Not comparable row by row: Wise is sender-total basis, WU is principal basis.

**Files**
- `ingestion/src/core/recording-http.ts` + CLI `--record` (saves live responses with no extra request).
- Live fixtures: `test/fixtures/wise/live-20261216-*.json` (3), `test/fixtures/western-union/live-20261216-wu-usd-inr-100.json`.
- `test/live-fixtures.test.ts` (5 tests).

**Tests:** 60 tests, 60 pass, 0 fail. Typecheck: 0 errors.

**Next:** M1 step 6 (interbank FX + exchange bids), step 7 (network fees), then M2 hourly cron on Railway. Before cron: `git init`, GitHub repo, and migrate the production database `reminx`.

## 2026-12-16 — Step 6 started, paused for handoff

- Added `database/migrations/0003_fx.sql` (10 FX providers, `fx_reference_rates`, `exchange_bids`). Not applied to Railway.
- Updated `test/migrate.test.ts` for 0003. Tests: 60 pass, 0 fail. Typecheck: 0 errors.
- The runner refactor, the adapters and the CLI job `fx` are not started. Plan: `handoff.md` §5.
- Wrote `handoff.md` for a new chat.

## 2026-12-16 — M1 step 6: FX + exchange bids (code done, offline)

**Runner (generic)**
- `src/core/runner.ts`: new `runJob({ db, jobKey, tasks: JobTask[], … })`. A `JobTask` has `label`, `group`, `providerSlug`, `requestKey` and `run(ctx)`. It returns `{ stored, accepted, rejected, warnings }`.
- `ctx.write(fn)` runs `fn` in one transaction. Any failure becomes `db_error`.
- `blocked` skips the remaining tasks of the same group only. `deadline_exceeded` and `db_error` stop the run.
- `runRemittanceJob` is now a thin wrapper with the same signature. The 60 old tests pass with no change.

**Adapters**
- `src/adapters/interbank/`: exchangerate.fun (primary), open.er-api.com (fallback, daily). When the primary fails: a warning row, then the fallback with `is_fallback = true`. Only the 10 corridor currencies. A missing currency is a `validation_rejected` row.
- `src/adapters/exchanges/`: `parse.ts` (bid ladders with decimal.js, sorted high to low, bad levels dropped; empty book → `invalid_payload`), `markets.ts` (one table entry per exchange, not one file per exchange), `index.ts` (tasks).
  - 16 order books (Bitso MXN/ARS, Mercado Bitcoin, CoinDCX, Coins.ph Pro, Indodax, BtcTurk, Luno × USDC/USDT) + 1 Quidax tickers request.
  - Quidax: USDT = `usdtngn.buy` (`best_bid`, no depth). USDC = `usdcusdt.buy × usdtngn.buy` (`derived_bid`). If `usdcusdt` is missing: USDT only + a warning.
  - Each exchange is its own group. `source_ref` keeps the pair (the URL query is not stored).
- `src/core/time.ts`: provider timestamps in s, ms, µs, ns or ISO. Future (> 10 min) or pre-2009 values → NULL.
- `src/adapters/fx-job.ts`: job `fx` = interbank task, then 17 bid tasks. Lock `fx`. About 18 requests.
- Repository: `lookupProviderId`, `insertFxRates`, `insertExchangeBids` (`ON CONFLICT DO NOTHING`).
- CLI: `collect --job fx (--live|--fixture) [--record] [--run-id]`. `--corridor`/`--amount` are usage errors for `fx`.
- Fixture resolver: `synthetic-<endpoint>.json`, else the newest `live-<date>-<endpoint>.json`. In `--record` mode it always gives the synthetic name, so a new recording never overwrites an old live file.
- Note: `ingestion_runs.quotes_stored` also counts FX rows for the `fx` job (10 rates + 18 bids = 28).

**Tests:** 87 tests, 87 pass, 0 fail (60 old + 26 in `test/fx.test.ts` + 1 CLI). Typecheck: 0 errors.
- Synthetic fixtures: `test/fixtures/fx/synthetic-*.json` (19 files, labelled "NOT real data").
- Covered: each parser, Quidax derived bid, interbank fallback (block and bad payload), block in Bitso → other exchanges continue (15 requests, 14 bids), same run ID → no duplicates.

**Not done (needs owner approval):** apply 0003 to `reminx_dev`; one live `fx --record` (about 18 requests); check rows; live-fixture tests. Not checked yet against real responses: the Mercado Bitcoin timestamp unit and the Quidax `at` field.

## 2026-12-16 — M1 step 6: live check (approved by owner)

**Actions** (Railway `reminx_dev` only; production `reminx` not touched):
- Applied `0003_fx.sql`. A second migrate applied nothing (3 already applied).
- `collect --job fx --live --record` with `MAX_ATTEMPTS=1` → run `8aeada77-5f01-4609-bec6-15cd373145a3`: **success**, 18 requests, 28 rows (10 rates + 18 bids), 0 rejected, 0 errors. No 403, 429, HTML page or block.

**Row check**
- Interbank: exchangerate.fun (primary, `is_fallback = false`), 10 currencies, provider time 04:00 UTC (about 46 min before the run).
- Every exchange timestamp is within 1 s of `observed_at`. Mercado Bitcoin sends **nanoseconds**; Quidax `at` is **seconds**; CoinDCX, Luno, BtcTurk send ms; Bitso sends ISO text. Coins.ph Pro and Indodax send no timestamp (NULL, as designed).
- Best bid vs interbank (snapshot, 2026-12-16 04:45 UTC):

| Currency | Exchange(s) | Bid vs interbank |
|---|---|---|
| MXN | Bitso | −0.04% to +0.09% |
| BRL | Mercado Bitcoin | −0.44% to −0.13% |
| PHP | Coins.ph Pro | −0.14% to −0.03% |
| IDR | Indodax | +0.18% to +0.26% |
| TRY | BtcTurk | −0.15% |
| ARS | Bitso | +8.0% to +8.1% |
| INR | CoinDCX | +8.9% to +9.0% |
| NGN | Luno, Quidax | +9.5% to +9.8% |

- The ARS, INR and NGN premiums are real market premiums over the official rate (parallel market / local crypto premium), not a parser error. M4 must not treat them as "cheaper than interbank" without a note.
- Quidax USDC = 1.0009 × 1502.14 = 1503.491926 (`derived_bid`, no depth).
- The 18 recorded files (`test/fixtures/fx/live-20261216-*.json`, 176 KB) contain no personal data (checked for email, token, session, cookie, password, apikey).

**Tests:** `test/live-fixtures.test.ts` has a new block for fx (20 tests). Total: **107 tests, 107 pass, 0 fail.** Typecheck: 0 errors.

**Next:** M1 step 7 (network fees, migration 0004). The owner must put `COINGECKO_DEMO_API_KEY` in `ingestion/.env` first.

## 2026-12-16 — CoinGecko removed (owner decision)

- The owner does not use CoinGecko. Exchange prices come from the order books (job `fx`).
- Note: in Money Map, CoinGecko also gave the USD price of the gas tokens (ETH, POL, SOL, TRX, BTC) for the network-fee USD value. Without it, network fees are stored **in native units only**. No `fee_usd` column. A USD value needs a native-token price source later (owner to decide).
- Removed from: `.env.example`, `docs/m1-plan.md`, `docs/source-register.md` (source 12 marked removed), `docs/prior-art-payments-dashboard.md` (Reminx status rows). Older log entries are history and stay as written.

## 2026-12-16 — M1 step 7: network fees (code done, offline)

**Migration** `database/migrations/0004_network_fees.sql` (not applied to Railway yet):
- 4 providers: `publicnode`, `solana_rpc`, `trongrid` (type `rpc`), `mempool_space` (`public_api`).
- Table `network_fee_observations`: chain, `transfer_kind` (`token_transfer` | `native_transfer`), `fee_base_units` (wei/lamports/sun/sats, integer), `fee_native` (exact decimal), `unit_price` + `unit_price_unit`, `units_used`, `is_complete`, `method`, `source_ref`. `UNIQUE (run_id, chain, transfer_kind)`.

**Adapter** `src/adapters/network-fees/` (port of Money Map `gas.ts`, `gas-chains.ts`):

| Chain | Requests | Formula |
|---|---|---|
| Ethereum | 1 | `eth_gasPrice × 65,000` (token) and `× 21,000` (plain ETH) |
| Base | 2 | `eth_gasPrice × 55,000 + GasPriceOracle.getL1Fee` |
| Polygon | 1 | `eth_gasPrice × 65,000` |
| Arbitrum | 2 | `eth_gasPrice × (65,000 + NodeInterface L1 gas)` |
| Solana | 1 | 5,000 lamports + median priority fee × 40,000 CU (rounded up) |
| Tron | 1 | `getEnergyFee × 32,000` energy |
| Bitcoin | 1 | mempool.space `halfHourFee × 141 vB` (rounded up) |

- 9 requests, 8 rows per run. Fee math uses BigInt and decimal.js, no floats.
- Change from Money Map: when the L2 L1-fee request fails, Money Map silently stored a fee about 10× too low. Reminx stores the row with `is_complete = false` and a warning. A block or deadline on that request is not hidden.
- Not ported: Tempo (a documented constant of 0.001 USD, not a measurement).
- Groups by host: a PublicNode block skips the other EVM chains; Solana, Tron and Bitcoin continue.
- CLI: `collect --job network-fees (--live|--fixture) [--record]`. Lock `network-fees`.
- The endpoint fixture resolver moved to `src/core/fixture-http.ts` (`endpointFixtureResolver`), shared by `fx` and `network-fees`.
- Bug found by tests: decimal.js writes `7e-7` for very small values. `fee_native` now uses `toFixed()`.

**Tests:** 128 tests, 128 pass, 0 fail (+20 in `test/network-fees.test.ts`, +1 CLI; migrate test now expects 4 migrations, 16 providers). Typecheck: 0 errors.

**Not done (needs owner approval):** apply 0004 to `reminx_dev`; one live `network-fees --record` (9 requests); check rows; live-fixture tests.

## 2026-12-16 — M1 step 7: live check (approved by owner)

**Actions** (Railway `reminx_dev` only; production `reminx` not touched):
- Applied `0004_network_fees.sql`. A second migrate applied nothing (4 already applied).
- `collect --job network-fees --live --record` with `MAX_ATTEMPTS=1` → run `059bdc19-d7aa-449a-a7aa-bf63f3a013ab`: **success**, 9 requests, 8 rows, 0 errors. No 403, 429, HTML page or block.

**Rows (snapshot, 2026-12-16 about 05:00 UTC; native units, no USD)**

| Chain | Kind | Unit price | Units | Fee (native) | Complete |
|---|---|---|---|---|---|
| Ethereum | token | 0.0705 gwei | 65,000 | 0.000004580 ETH | yes |
| Ethereum | native ETH | 0.0705 gwei | 21,000 | 0.000001480 ETH | yes |
| Base | token | 0.006 gwei + 673,333,414 wei L1 fee | 55,000 | 0.000000331 ETH | yes |
| Arbitrum | token | 0.020 gwei | 65,000 + 343 L1 gas | 0.000001307 ETH | yes |
| Polygon | token | 275 gwei | 65,000 | 0.017875 POL | yes |
| Solana | token | 0 µL/CU (median priority fee is 0) | 40,000 CU | 0.000005 SOL | yes |
| Tron | token | 100 sun/energy | 32,000 energy | 3.2 TRX | yes |
| Bitcoin | native BTC | 1 sat/vB | 141 vB | 0.00000141 BTC | yes |

- Both L2 L1-fee parts were returned. On Base, the L1 data fee is about 2× the L2 execution fee; without it the fee reads about 3× low.
- Solana: most recent slots have a 0 priority fee, so the median is 0 and the fee is the 5,000-lamport base. Same as Money Map.
- The 9 recorded files (`test/fixtures/network-fees/live-20261216-*.json`) contain no personal data. The scan matched only the Tron parameter name `getAllowSameTokenName` (public chain setting).

**Tests:** `test/live-fixtures.test.ts` has a new block for network fees (8 tests). Total: **136 tests, 136 pass, 0 fail.** Typecheck: 0 errors.

**Next:** M1 step 8 (README update, SQL proof, M1 demo). Open question for the owner: a USD value for network fees needs a native-token price source.

## 2026-12-16 — M1 step 8: README, SQL proof, M1 demo

**Files**
- `database/proofs/m1-proof.sql`: read-only proof (one `READ ONLY` transaction). Checks P1–P11: migrations, runs, history, duplicates, fixture labelling, origin vs run, unknown vs zero, errors, stuck runs, a sample live record.
- `scripts/m1-demo.sh`: tests + typecheck, migrate, 2 fixture runs per job, 1 reprocessed run (same run ID), then the proof. No provider calls. Refuses any database except `reminx_dev`.
- `docs/m1-demo.md`: acceptance criteria (design §6.6) mapped to evidence, plus the exact demo and proof output.
- `README.md`: status, all 4 jobs, `--record`, locks, the 3 new tables, a bid-vs-interbank query, demo section, the block rule per task group.
- `docs/m1-plan.md`: 0004 schema note now matches what was built.

**Demo run** (Railway `reminx_dev`, fixture only): 8 fixture runs, all `success`. Reprocessed run `f5f39c3f…`: `stored 0`.

**Proof results:** 4 migrations; every table has rows from ≥ 2 runs; 0 duplicate groups in all 4 tables; 0 labelling mismatches; 0 origin mismatches; 0 runs left `running`; only error category is `validation_rejected` (4 = Wise BALANCE disabled, one per Wise run).

**Tests:** 136 pass, 0 fail. Typecheck: 0 errors.

**Known limits of M1**
- One live run per job so far. History across live runs starts with the M2 cron.
- Network fees have no USD value (no token price source).
- Not started: M2 (Railway cron), `git init` and the GitHub repo, migrations on production `reminx`.

**Next:** owner review of M1. Then M2 (needs approval: `git init`, private GitHub repo, production migrations, paid cron services).

## 2026-12-16 — M1 approved; GitHub repo created

- The owner approved M1.
- The owner installed `gh` and logged in (account `revan1010`).
- Owner decision: the repo is **public** (the earlier plan said private).
- Created `https://github.com/revan1010/reminx` with `gh repo create --public`. It is empty: no `git init`, no commit, no push yet.
- Because the repo is public, every file is scanned for secrets and personal data before the first push. The Railway password must never be in the repo.

**Next:** M2 plan. The first commit and push need owner approval.

## 2026-12-16 — M2 steps 1–3: first push, production migrations, hourly cron services

**Step 1: git and first push**
- `git init -b main`. `.gitignore` now also excludes `handoff.md` (local agent notes, owner decision), editor folders, `dist/`, `coverage/`, `tmp/`, `scratch/`.
- Scan before the first commit: no secrets, no tokens, no password URLs. The `live-*` fixtures hold public response bodies only (no headers, no cookies).
- First commit `fa2a9d1` (123 files), pushed to `revan1010/reminx` `main`.

**Step 2: production migrations**
- `reminx` had 0 tables. `npm run migrate` applied 0001–0004. Proof P1: 4 rows in `schema_migrations`, checksums equal to the repo files.

**Step 3: cron services** (plan: `docs/m2-step3-plan.md`)
- Railway can read the repo through the Railway GitHub app (owner action).
- 4 services, all from GitHub `main`, root `/ingestion`, US East, restart Never, `DATABASE_URL` = a variable reference to Postgres with database `reminx` on the private network:

| Service | Schedule (UTC) | Job |
|---|---|---|
| `reminx` (made in the dashboard; network fees) | `5 * * * *` | `network-fees` |
| `ingest-fx` | `5 * * * *` | `fx` |
| `ingest-remittance-wise` | `0 * * * *` | `remittance:wise` |
| `ingest-remittance-wu` | `0 * * * *` | `remittance:western_union` |

- Findings: Railway's default restart policy is On Failure × 10, but Railway says cron services have no restart policy. Config as code (`railway.json`) cannot be used by new services. IaC single-file `apply` deletes undeclared resources, so it is not used. Connecting a repo starts a build; a deploy does not start a job.
- First triggered runs (commit `fa2a9d1`): network-fees success (9 req, 8 rows); fx success (18 req, 28 rows); Wise success (246 req, 324 rows, 204 rejected = Wise "method disabled"); WU partial (90 req, 1,193 rows, 1 error). No provider blocked Railway. 0 stuck runs. `reminx` size 10 MB.

**Fix: WU amount limit**
- The 1 WU error was US-MX 10000: `P1017 RECEIVE AMOUNT NOT WITHIN LIMIT FOR THIS CORRIDOR`, a WU rule. It made every WU run `partial` (exit 2, "Crashed" in Railway).
- Now `amountLimitReason()` in `western-union/parse.ts` detects P1017, and the adapter returns it as a rejection (`validation_rejected`, reason kept). Other WU errors are unchanged.
- Tests: 138 pass (2 new), 0 fail. Typecheck: 0 errors.

**Next:** commit and push the fix (owner approval). Then M2 step 4 (backups), step 5 (retention), step 6 (evidence after a few hourly runs).

## 2026-12-16 — M2 step 4: daily backups (own job)

- Railway refused backup schedules: "only available for Pro workspaces". ADR 0003 was wrong on this point; it is corrected.
- Owner decision: own daily backup job, stay on Hobby.
- Bucket `reminx-backups` (US East). Service `backup-reminx` from `backup/` (Dockerfile `postgres:18-alpine` + `aws-cli`), cron `30 6 * * *`, restart Never, watch path `/backup/**`. All credentials are Railway variable references. Commit `0dc18b7`.
- First backup (19:09 UTC): `pg_dump` 18.7, 162 KB, 9 tables, upload ok, retention 14 days.
- Restore test (19:11 UTC): newest dump restored into `reminx_restore_test`; row counts equal to `reminx` for all 9 tables (for example `quote_observations` 4,227 = 4,227); the temporary database was dropped.
- Finding: "Redeploy" reuses the old deployment config. A settings change needs a new deploy (API `serviceInstanceDeploy`, `latestCommit: true`).
- Railway does not start a cron run on deploy. The 18:50 WU run was a manual "Run" by the owner.
- First scheduled runs at 19:00–19:08 UTC: all 4 ingestion jobs `EXITED`. WU is now `success` (the P1017 fix works).
- Restore guide: `backup/README.md`.

**Next:** M2 step 5 (retention plan), step 6 (evidence after more hourly runs).

## 2026-12-16 — M2 step 5 done; M3 step 1 (Go API skeleton)

**M2 step 5 (retention plan):** baseline 12 MB at 19:17 UTC; projection about 31 MB/day (about 0.95 GB/month). Owner decision: no action now; archive job (option C) in about February 2027 or at 2.5 GB. Plan: `docs/m2-step5-retention-plan.md`.

**M3 started** (owner approval). Plan: `docs/m3-plan.md`. Dependency: `github.com/jackc/pgx/v5` v5.13.0 (owner approved the download).

**Step 1:** `backend/` Go module.
- `cmd/api/main.go`: config from the environment (`DATABASE_URL`, `PORT`), pgx pool (5 connections), server timeouts, graceful shutdown, JSON logs in UTC. The database URL is never logged.
- `internal/httpapi`: `GET /healthz`, `GET /readyz` (2 s database timeout); one error format `{"error":{"code","message","request_id"}}` for 404, 405, 500 and 503; `X-Request-Id` on every response; `nosniff` and `no-store` headers.
- `internal/testdb`: a temporary local PostgreSQL database per test, with all migrations; dropped after the test.
- Tests: 9 pass (`go test ./...`), `go vet` clean, `gofmt` clean. Manual run: `/readyz` 200, `POST /readyz` 405 in the error format.

## 2026-12-16 — M3 step 2: providers, corridors, data status

- `internal/store`: read-only, parameterized queries (`ListProviders`, `ListCorridors`, `DataStatus`). Only `live` runs count.
- `GET /v1/providers` and `GET /v1/corridors`: `{"data": [...]}`, sorted by slug/code. No pagination (small, fixed tables).
- `GET /v1/data-status`: per job, the newest live run (id, status, start, finish), `last_success_at` (newest `success` run), and `stale` (no success in the last 2 hours). Partial runs do not count as success, so a job that is always partial shows as stale.
- Each request has a 5 s database timeout. A timeout gives 504 `timeout`; other query errors give 500 `internal_error`. SQL details are logged, never sent.
- Tests: 13 pass (4 new: providers/corridors, data status with live/fixture/running/failed runs, empty status, query errors). Manual run on a temporary local database: all 3 endpoints correct; the database was dropped after.

## 2026-12-16 — M3 step 3: latest quotes

- `GET /v1/quotes`: the newest live quote per (provider, amount, variant) in one corridor.
  - Filters: `corridor` (required), `amount`, `basis`, `provider`, `pay_in`, `pay_out`. Codes are not case-sensitive.
  - Pages: `limit` (default 50, maximum 200) and an opaque `cursor`; `next_cursor` is null on the last page. Sort: provider, amount, variant.
  - Only quotes from the last 7 days count as "latest". Each quote has `stale` (older than 2 hours).
  - Money is a decimal string (for example `"8100.25000000"`); unknown values are `null`.
  - Errors: 400 `invalid_parameter` (missing, invalid, unknown or repeated parameter; bad cursor); 404 `unknown_corridor`.
- Finding: Go silently drops a query pair that contains `;`, so a filter could disappear and all data would be returned. Now a query string that does not parse is a 400.
- Speed test (temporary local database, about 1 million rows = about one month): full corridor about 60 ms; with amount about 13 ms; with provider and amount about 7 ms. The database was dropped after.
- Tests: 16 pass (3 new: latest-row selection and filters, pagination, 12 validation cases).

## 2026-12-16 — M3 step 4: quote history

- `GET /v1/quotes/history`: live quotes for one corridor and amount in `[from, to)`, newest first.
  - Required: `corridor`, `amount`. Optional: `from`, `to` (RFC 3339; default: the last 24 hours), `provider`, `variant`, `basis`, `pay_in`, `pay_out`, `limit`, `cursor`.
  - Maximum range: 31 days. `from` must be before `to`.
  - Pages: cursor on (`observed_at`, `id`), so rows with the same time are not lost or repeated.
- Each quote now has `id` (the `quote_observations` row id), for evidence in M4.
- Tests: 18 pass (2 new: range, filters and 4-page pagination over 30 rows; 8 validation cases plus the 31-day limit).

## 2026-12-16 — M3 step 5: contract and docs

- `backend/openapi.yaml` (OpenAPI 3.1): all 7 routes, parameters, the error format, and every quote field.
- Routes are now one table in `server.go`. `openapi_test.go` fails if a route or a quote field is missing from the contract.
- `backend/README.md`: endpoints, rules, run, test, layout. Root `README.md`: status and repository table updated.
- Tests: 20 pass, `go vet` and `gofmt` clean.

## 2026-12-16 — M3 demo on production data (read-only)

- Owner approved a read-only demo. The API ran on the laptop, connected to `reminx` through the Railway tunnel with `default_transaction_read_only=on` (checked: `on`). The tunnel was stopped and the password file deleted after the demo.
- Results (19:42 UTC): `/healthz` and `/readyz` 200; 16 providers; 10 corridors; data status: all 4 jobs `success`, not stale (last runs 19:01–19:09 UTC).
- `/v1/quotes?corridor=US-IN&amount=100`: 17 quotes (12 Western Union, 5 Wise), all fresh. `/v1/quotes?corridor=US-IN` (all amounts): 134 quotes in 3 pages of 50.
- `/v1/quotes/history` for one WU variant: 3 rows (18:38, 18:50, 19:01 UTC). Unknown corridor: 404 `unknown_corridor`.
- All 11 requests logged with status; the log has no password or connection details.

## 2026-12-16 — M3 deploy step 1: protections (local)

- Deploy plan: `docs/m3-deploy-plan.md`. Owner approved: public URL and a read-only database user.
- Rate limit: token bucket per client IP, in memory, default 60/minute (`RATE_LIMIT_PER_MINUTE`). Over the limit: 429 `rate_limited` with `Retry-After`. Health checks are not limited. `CLIENT_IP_HEADER` picks the proxy header; for `X-Forwarded-For` the last entry is used, so a client cannot escape the limit with a false entry.
- CORS: `CORS_ORIGINS` (exact origins, no `*`). Empty = no CORS headers.
- Database: every connection is read-only and has a 5 s `statement_timeout` (`store.ConfigurePool`). A statement timeout gives 504 `timeout`.
- `backend/Dockerfile`: Go 1.27 build, distroless static image, non-root. Docker is not installed on the laptop, so the first Docker build will be on Railway. The static Go build works locally (10.8 MB).
- `openapi.yaml`: 429 on all `/v1` routes.
- Tests: 26 pass (6 new: config protections, rate limit, rate limit off, CORS, statement timeout, read-only pool on a real database). Manual run: requests 4 and 5 gave 429 with `Retry-After: 20` at a limit of 3/minute.

## 2026-12-16 — M3 deploy step 2: api service and read-only database user

- Owner approved step 2 (production write).
- Railway: empty service `api` made (no source, no deployment, no cost yet).
- New password: generated on the laptop (48 hex characters), stored only as the `api` variable `API_DB_PASSWORD` (sent with `--stdin`, no deploy). Never printed or written to a file.
- `reminx`: role `reminx_api` made in one transaction: login, not superuser, no create rights, connection limit 10, role settings `default_transaction_read_only=on` and `statement_timeout=5s`; `SELECT` only on `providers`, `corridors`, `ingestion_runs`, `quote_observations`.
- Check as `reminx_api` (through the tunnel): reads work (16 providers, 10 corridors, 9 runs, 4,227 quotes); `ingestion_errors` → permission denied; `INSERT` → refused (read-only transaction); `INSERT` after turning read-only off → permission denied. Tunnel stopped, temporary files deleted.

## 2026-12-16 — M3 deploy step 3: api service settings (no deploy)

- `DATABASE_URL` on `api` = `postgresql://reminx_api:${{API_DB_PASSWORD}}@${{Postgres.RAILWAY_PRIVATE_DOMAIN}}:5432/reminx` (set with `--stdin --skip-deploys`). The references resolve to `postgres.railway.internal`.
- Settings by API (`serviceInstanceUpdate`, input as GraphQL variables): root `/backend`, watch `/backend/**`, health check `/readyz` (60 s), restart On Failure (5 retries), `multiRegionConfig` US East × 1.
- Finding: a region key such as `us-east4-eqdc4a` cannot be written inside a GraphQL object literal (parse error, nothing changed); pass the input as variables (`--variables`).
- Finding: `serviceInstance.region` stays null; Railway stores the region in the deployment manifest (seen on `ingest-fx`). Check it after the first deploy.
- The GitHub source is not connected yet: connecting it starts a build at once, so it is part of step 4 (deploy). No deployment exists.

## 2026-12-16 — M3 deploy step 4: first deploy (private)

- `railway service source connect --service api --repo revan1010/reminx --branch main` at 19:57 UTC started the build at once.
- Deployment `SUCCESS` at about 19:57:57 UTC (about 40 s): commit `efbb2a4`, builder Dockerfile `/backend/Dockerfile` (golang:1.27-alpine → distroless static, non-root), root `/backend`, region US East × 1, health `/readyz`, restart On Failure ×5.
- Log: `api listening port=8080 rate_limit_per_minute=60`. The first health check came before the server listened (connection refused); the next one gave `/readyz` 200 in 32 ms. So `reminx_api` connects over the private network.
- No public domain yet.

## 2026-12-16 — M3 deploy step 5: public URL (API live)

- Public domain (Railway service domain, HTTPS, port 8080): `https://api-production-3e0814a7.up.railway.app` (20:02 UTC).
- Checks over HTTPS (20:03 UTC): `/healthz` 200 (with `X-Request-Id`, `nosniff`, `no-store`); `/readyz` ready; 16 providers; 10 corridors; data status: 4 jobs success, not stale (Wise 20:00, WU 20:01); `/v1/quotes?corridor=US-IN&amount=100` 17 quotes, newest 20:01 UTC; history for Wise bank transfer: 3 rows (18:38, 19:03, 20:01); errors: 404 `unknown_corridor`, 400 `invalid_parameter`, 404 `not_found`.
- Client IP header: Railway docs (networking/public-networking/specs-and-limits, "Request Headers") name `X-Real-IP`. The docs do not say if a client value is replaced, so it was tested.
- `CLIENT_IP_HEADER=X-Real-IP` set (redeploy `SUCCESS` 20:04 UTC; startup log shows the header).
- Rate-limit test: 90 parallel requests with a false `X-Real-IP` → 60 × 200, 30 × 429. Then a request with no header → 429, and one with another false value → 429. So Railway replaces the client value with the real address, and the limit cannot be escaped with a false header. (A first, slow test of 62 requests was not conclusive: the bucket refilled during the test.)
- Limit of the test: one client address only. It cannot prove that two different real clients get separate buckets; the docs say `X-Real-IP` is the client address.

## 2026-12-16 — M2 step 6: evidence (closed; one open item)

- Owner decision: close step 6 today with the current data. One item stays open: confirm the first scheduled backup (06:30 UTC on 2026-12-17).
- `/v1/data-status` (20:11 UTC): 4 jobs `success`, not stale. Last runs: Wise 20:00, WU 20:01, fx 20:06, network fees 19:06 UTC.
- `railway cron list`: all scheduled runs exited OK. The only crash is WU at 18:37 UTC, on the code from before the WU fix.
- SQL proof through the tunnel (owner approved, one `READ ONLY` transaction; tunnel stopped, password file deleted):
  - P2: fx 3 success; network fees 2 success; Wise 3 success; WU 3 success + 1 partial (the 18:37 run). 0 failed.
  - P5: 0 duplicates in all 4 tables.
  - P10: 0 runs left in status `running`.
  - Live runs per hour (18:00–20:00 UTC): one run per job per hour, except network fees at 20:00 (0 runs).
- Gap found: network fees (service `reminx`) missed the 20:05 UTC run. Probable cause: the service had no watch path, so the push at 20:07 UTC made a new deployment while the late cron run was due (fx started at 20:06:31). Not proved.
- Fix (owner approved): watch path `/ingestion/**` on `reminx` (`serviceInstanceUpdate`), as on the other ingestion services. No new deployment.
- Manual network-fees run (owner approved, live calls) at 20:18 UTC: exited OK in 6 s; `/v1/data-status` shows success at 20:18:06 UTC.
- Backups: manual backups and the restore test passed (19:09–19:11 UTC, see M2 step 4).
- Open: the scheduled backup at 06:30 UTC on 2026-12-17 (cron list + `railway logs` for `dump ok`, `upload ok`, `backup done`), and the scheduled network-fees runs from 21:05 UTC.

## 2026-12-16 — M4 plan approved; M4 step 1: engine core (offline)

- Plan: `docs/m4-plan.md`. Owner approved it with the recommended answers: rank by effective rate (R / B); reference rate within 2 h, fallback allowed with a label; stale and not-`ok` quotes excluded by default; M4a (direct) now, M4b (stablecoin routes) later; no storage of results.
- New package `backend/internal/engine` (pure logic, no database, no clock). Exact math with `math/big` (standard library, no new dependency); output rounded half away from zero (rates and amounts 8 places, percent 4 places).
- Per quote: effective rate, benchmark recipient, implied cost % and implied cost in the source currency. Ranking: effective rate, then recipient amount, then quote ID.
- Exclusions with a reason: `currency_mismatch`, `quality_not_ok`, `stale`, `sender_total_unknown`, `invalid_amount`, `no_reference_rate`, `reference_out_of_window`. Flags: `stale`, `negative_cost`, `outlier` (|cost| > 20 %), `reference_fallback`.
- Tests: 8 new (golden cases computed in Python decimal, not with the engine: no fee, fee on top, fee inside, FX spread, negative cost, outlier, design §9 example, exclusions, stale, reference problems, ranking with ties and the production US-IN example, determinism, decimal parsing). `go test ./...` passes; `go vet` and `gofmt` clean.
- Check: the WU case 102.99 → 9,000 at F = 90 gives an implied cost of exactly 2.99 USD, the same as the fee. So the formula does not double-count.

## 2026-12-16 — M4 step 2: store queries (offline)

- `backend/internal/store/compare.go`:
  - `CompareQuotes`: the newest live quote per (provider, variant) for one corridor and one amount, since a given time. Filters: provider, pay-in categories, pay-out categories. Stale and not-`ok` quotes are returned too, so the engine can exclude them with a reason. Uses the existing `quote_observations_latest_idx`.
  - `LatestReference`: the reference rate for one currency pair. Among live rows observed within the window of the newest row, a primary rate is preferred to a fallback rate, then the newest. No row → `nil`, no error.
- Tests: 2 new integration tests on a temporary local database (latest per variant, other amount, other corridor, fixture data, old data, filters, limit, unknown corridor, unknown sender total kept as `nil`; reference: none, only an old primary → newest fallback, primary in the window preferred). `go test ./...` passes; `go vet` and `gofmt` clean; no test database left.
- Production note: the API user `reminx_api` cannot read `fx_reference_rates` yet. Step 5 needs the `GRANT` (production write, owner approval).

## 2026-12-16 — M4 step 3: POST /v1/compare (offline)

- `backend/internal/httpapi/compare.go`: `POST /v1/compare`. JSON body: `corridor`, `amount` (required, decimal string), `provider`, `pay_in` and `pay_out` categories (at most 10 each), `include_stale`. Strict checks: `application/json` only (415), body at most 4 KB (413), unknown fields, a second JSON object, numbers for `amount`, and query parameters are refused (400). More than 500 candidate quotes → 422 `too_many_quotes`.
- Response: `reference` (rate, source, time, row `id`, `is_fallback`), ranked `results` (rank, effective rate, benchmark recipient, implied cost % and amount, flags, and the full quote), `excluded` (quote id, provider, variant, reason), `notes`. Nothing is stored.
- 405 for a wrong method now sends the right `Allow` header (`GET, HEAD` or `POST`). CORS (only when `CORS_ORIGINS` is set) allows `POST` and the `Content-Type` header.
- `openapi.yaml`: `/v1/compare` and the schemas `CompareRequest`, `CompareResponse`, `Reference`, `CompareResult`, `Excluded`. `backend/README.md`: endpoint, formulas, example.
- Tests: 3 new (full flow on a temporary database: no reference rate, ranking Wise above WU with the production-like values, exclusions, filters, `include_stale`, no match, unknown corridor; 18 validation cases and 405; database errors 500 and 504 without SQL text). CORS test updated. `go test ./...` passes; `go vet` and `gofmt` clean; no test database left.

## 2026-12-16 — M4 step 4: demo on production data (read-only)

- Owner approved. The API (commit `4810a1e`) ran on the laptop on port 8089, connected to `reminx` through the Railway tunnel with `default_transaction_read_only=on`. API, tunnel, password file and log were removed after the demo. The log had no password or connection details.
- 6 requests, all 200, 90–215 ms. Reference rates: `exchangerate_fun` (primary) at 20:06 UTC. No quote excluded (all fresh, all `ok`).

| Corridor, amount | Results | Rank 1 | Effective rate | Implied cost |
|---|---|---|---|---|
| US-IN 100 | 17 | Wise bank → bank (pay 100, get 9,079.95 INR) | 90.80 | 1.50 % |
| US-IN 1000 | 17 | Wise bank → bank | 91.63 | 0.59 % |
| US-MX 100 | 33 | Wise bank → bank | 19.66 | 1.58 % |
| US-PH 100 | 21 | Wise bank → bank | 63.12 | 1.60 % |
| US-NG 100 | 13 | Wise bank → bank | 1,480.25 | −7.73 % (`negative_cost`) |
| US-TR 100 | 17 | WU bank → bank (pay 100.99) | 49.91 | 2.67 % |

- US-IN 100: WU bank → bank (pay 101.99, get 9,163) is rank 2 (89.84, 2.53 %). It gives more INR in total, but less INR per dollar paid.
- Finding: US-NG has a negative implied cost for all quotes (−3.9 % to −7.7 %). The interbank reference for NGN (1,374) is lower than the rates that providers pay (about 1,480). The engine keeps and flags the value, as designed (§9: preserve, do not clamp). The NGN reference is not a good market benchmark; open question for the owner.
- Finding: some WU results look equal (same methods and amounts) but differ in `payout_service` (for example "Direct to Bank" and "UPI"). The response has this field; a UI must show it.

## 2026-12-16 — M4 step 5a: read access to FX rates for the API (production write)

- Owner approved. Through the tunnel, in one transaction on `reminx`: `GRANT SELECT ON fx_reference_rates TO reminx_api`.
- Before: `SELECT` on `corridors`, `ingestion_runs`, `providers`, `quote_observations`. After: the same plus `fx_reference_rates`.
- Check: `reminx_api` cannot insert, update or delete `fx_reference_rates`, and cannot read `exchange_bids`. As `reminx_api` (`SET LOCAL ROLE`, read-only transaction): 30 FX rows readable, newest 20:06 UTC. Tunnel stopped, password file deleted.
- The live API does not use the table yet: the push and deploy of `4d4b37a` and `4810a1e` are the next step (needs approval).

## 2026-12-16 — M4 step 5b: deploy (POST /v1/compare live)

- Owner approved. Push of `4d4b37a`, `4810a1e`, `3de0b23` at 20:51 UTC. `api` deployment `SUCCESS` at about 20:52 UTC (about 35 s). All other services: `SKIPPED` (watch paths).
- Live check on the public URL: `/readyz` ready; `POST /v1/compare` US-IN 100 → 17 results, 0 excluded, reference `exchangerate_fun` 92.178646 (20:06 UTC); rank 1 Wise bank → bank (effective rate 90.7995, cost 1.4962 %), rank 2 WU bank → bank (89.8421, 2.5348 %). The same as the laptop demo, so `reminx_api` reads `fx_reference_rates`. `GET /v1/compare` → 405; missing `amount` → 400 `invalid_body`; `/v1/data-status` 200.
- M4a (direct comparison) is complete. Open: the NGN reference question; M4b (stablecoin routes) needs its own plan.
- Owner decision (NGN): the negative implied cost for US-NG is correct. Nigeria is a capital-controlled market: the official reference rate is lower than the rate that providers pay. Keep the value and the `negative_cost` flag (design §9: preserve valid negative costs). No change to the engine.

## 2026-12-16 — M4b plan, step 1 source review, plan revision

- `docs/m4b-plan.md`: plan for stablecoin routes (on-ramp → chain → off-ramp). Owner approved it with the recommended answers to Q1–Q7.
- Step 1 source review (docs only, no API calls): Kraken public API is keyless, but its Global Terms §9 appear to forbid bots, data extraction and commercial use of "Our Content" (from a summary, not verbatim). Coinbase Exchange public API is keyless; its Market Data Terms gave HTTP 403. Neither is used.
- Read of the Money Map cost engine (owner request): the real on-ramp cost is Coinbase retail fees (static, owner observed); the transfer cost is the Coinbase send fee (USDC free on most chains, USDT on Polygon $0.02, USDT on Ethereum gas × 1.33); chain support and off-ramp fees are dated JSON files. Reuse the data and rules, not the float math.
- Owner approved the revision: on-ramp = Coinbase static fees; only ETH/USD is a new live value, from Mercado Bitcoin ETH-BRL ÷ interbank BRL (1 more request per hour to an approved exchange); no new provider. Plan section 3, 4, 6–10 and the source register updated.

- Step 1 live call (owner approved): 1 request, `GET api.mercadobitcoin.net/api/v4/ETH-BRL/orderbook?limit=100` at 21:07 UTC (16:07 Eastern), with the Reminx user-agent. HTTP 200, JSON, 5,047 bytes. No block.
  - 61 bid levels (sorted high to low), 100 ask levels, bid depth 65.04 ETH. Best bid 7,793 BRL, best ask 7,796 BRL. Timestamp in nanoseconds (same as the USDC/USDT books), equal to the request time.
  - Sanity check: 7,793 ÷ 5.7777 (USDC-BRL bid, 04:45 UTC fixture) ≈ 1,349 USD per ETH. Same parser shape as the USDC/USDT books: the existing `markets.ts` entry works with `asset = ETH`.
  - Fixture: `ingestion/test/fixtures/fx/live-20261216-mercado_bitcoin_eth_brl.json` (9 KB, `_fixture` label, body SHA-256). No personal data (checked for email, token, session, cookie, password, apikey). Temporary files deleted.
- Step 1 done.


## 2026-12-16 — M4b step 2: static data for review

- `docs/m4b-static-data.md`: the seed rows for `ramp_fees` and `ramp_chains`, from Money Map commit `6f0a515` (`crypto.json`, `corridor-overrides.json`, `chain-support.json`). Values and sources copied; not checked again on the provider sites.
- Content: Coinbase on-ramp fees (4 rows), Coinbase send-fee rules (5 rows), off-ramp fees for 9 exchange/currency pairs, chains per route (8 off-ramps), 7 owner points (E1–E7).
- Check: every off-ramp and asset pair has at least one chain that both Coinbase and the off-ramp support among the 6 chains that Reminx measures. No code, no live calls, no database access.

- Owner approved the static data with the recommended answers to E1–E7 (use the dated values; null date for Bitso MXN; leave out the unsourced USDT send fee; Luno ₦500 + VAT; depth check decides for Luno USDC; keep the Brazil route with a note; no route for US-GT and US-DO).


## 2026-12-16 — M4b step 3: migration 0005 and the ETH-BRL market (offline)

- `database/migrations/0005_routes.sql`: `exchange_bids.asset` accepts `ETH`; new tables `onramp_fees` (4 rows), `send_fees` (8), `offramp_fees` (10), `ramp_chains` (34), all from `docs/m4b-static-data.md`, each row with `checked_on` and `source`. Checks: date format `YYYY-MM[-DD]`, a `flat_usd` rule needs its amount, a `gas_markup` rule needs its factor, stamp duty needs its threshold. Change from the plan: one table per leg instead of one `ramp_fees` table.
- `ingestion/src/adapters/exchanges/markets.ts`: `STABLECOIN_MARKETS` (16) + `ETH_MARKETS` (Mercado Bitcoin `ETH-BRL`) = `BOOK_MARKETS` (17). Same task group as the other Mercado Bitcoin books, so a block on that exchange also skips ETH. `src/core/contracts.ts`: `BidAsset = 'USDC' | 'USDT' | 'ETH'`.
- The fx job now makes about 19 requests and stores 29 rows per run (was 18 and 28).
- Tests: synthetic `synthetic-mercado_bitcoin_eth_brl.json` (labelled NOT real data); the recorded live file is checked (best bid 7,793, 61 levels, depth 65.03501997 ETH, timestamp 21:07:30.114 UTC; ETH/USD from the live BRL rate between 500 and 10,000). New migration test: seed counts, every chain row has an off-ramp fee and a send rule, exact decimals, refused bad rows, ETH allowed in the check.
- Result: `npm test` **141 tests, 141 pass, 0 fail** (was 138). `npm run typecheck`: 0 errors.
- Not done (needs approval): apply 0005 to `reminx_dev` and `reminx`; push (redeploys the 5 ingestion services through `/ingestion/**`; the `fx` job then sends the ETH-BRL request every hour).

## 2026-12-17 — M4b step 4a: migration 0005 applied (owner approved)

- One tunnel use (owner approved), opened about 00:40 UTC (19:40 Eastern, 2026-12-16), stopped by process ID at 00:46 UTC. Password file deleted.
- Before: `reminx_dev` and `reminx` each had 4 migrations; constraint `exchange_bids_asset_check` = USDC, USDT.
- `reminx_dev`: `migrate` applied `0005_routes.sql` (4 already applied), exit 0.
- `reminx` (production): `migrate` applied `0005_routes.sql` (4 already applied), exit 0, about 00:45 UTC.
- Check on both (read-only transaction): `onramp_fees` 4, `send_fees` 8, `offramp_fees` 10, `ramp_chains` 34, `schema_migrations` 5, 0 rows without a provider; the check now allows USDC, USDT, ETH. Bid rows not changed (dev 54, production 126).
- `reminx_api` gets no access to the new tables yet (GRANT in step 7).

## 2026-12-17 — M4b step 4b: push and first fx run with ETH-BRL (owner approved)

- Secret scan of the log diff: clean. Commit `9490ea8` (log entry). Push `3de0b23..9490ea8` at 00:47 UTC (19:47 Eastern).
- Deployments at 00:47 UTC: `ingest-fx`, `reminx` (network fees), `ingest-remittance-wise`, `ingest-remittance-wu` SUCCESS; `api` and `backup-reminx` SKIPPED (watch paths). There are 4 ingestion services (earlier text said 5).
- First scheduled `fx` run with the new code: started 01:05:59 UTC (20:05:59 Eastern), 12 s, `EXITED`. Log: `mercado_bitcoin ETH-BRL: 1 stored, 0 rejected`; `run 75619a9c…: success | requests 19 | stored 29 | rejected 0 | errors 0`.

## 2026-12-17 — M4b step 5: route engine (offline, owner approved)

- `backend/internal/engine/routes.go`: `Routes(RouteInput)` and `PlaceAmongDirect`. Pure logic, exact `math/big`, no new dependency. Three legs per route (Coinbase on-ramp → send on a chain → off-ramp sale and withdrawal), then the M4a metrics. Exclusion reasons: `no_offramp`, `chain_not_supported`, `missing_leg_data`, `stale_leg`, `insufficient_liquidity`, `below_minimum`, `no_reference_rate`, `reference_out_of_window`, `invalid_amount`. Flags: `estimated` (always), `top_of_book`, `depth_unknown`, `fee_unknown`, `fee_model_unknown`, `fee_date_unknown`, `parallel_market` (ARS, INR, NGN), plus the M4a flags. Each leg lists its evidence (`table:id`). Details in `docs/m4b-plan.md` (note step 5).
- `routes_test.go`: 9 tests. Golden values computed in Python `decimal` (60 digits) from the plan formulas, not with the engine. Cases: free chain wins with a gas chain under alternatives (MXN); card + flat send fee + 2 withdrawals (PHP); USDT on Ethereum with gas × ETH/USD × 1.33, negative cost and parallel market (INR); 2 trades + stamp duty + no depth (Quidax NGN); exclusions (depth, stale, no chain, Tron not supported, no gas price); include-stale flag; below minimum (Rp 100,000); unknown fee and fee model; no off-ramp (DOP), no or wrong reference, bad amount; ranking and direct rank. All prices synthetic.
- Result: `go test ./...` **48 tests pass** (was 39). `go vet` and `gofmt` clean. No database, no live calls.

## 2026-12-17 — M4b step 6: store queries and `include_routes` (offline, owner approved)

- `backend/internal/store/routes.go`: `RouteData(corridor, since)`: corridor currencies; the static rows (`onramp_fees` and `send_fees` for Coinbase, `offramp_fees` for the currency, `ramp_chains`); the newest live stablecoin bid per exchange and asset; the newest live token-transfer cost per chain; the newest live ETH-BRL bid. Fixture rows and native transfers are ignored. Parameterized SQL only.
- `backend/internal/httpapi/compare.go` + `routes.go`: new optional body field `include_routes` (default `false`). When `true`, the response gets `routes` (`results`, `excluded`, `no_route_reason`, `notes`); each route has the M4a metrics, `direct_rank`, `fees_checked_on`, flags, 3 legs with evidence, and `alternatives`. The USD→BRL reference for ETH/USD uses `LatestReference`. Without the field, the response is the same as before.
- `backend/openapi.yaml` (`include_routes`, `Routes`, `Route`, `RouteLeg`, `RouteExcluded`) and `backend/README.md` (section "Stablecoin routes (M4b)").
- Tests: `TestRouteData` (newest row wins, fixture and native rows ignored, Bitso MXN null date, Quidax per-asset rows, empty window, unknown corridor); `TestCompareRoutes` on a temporary database (no `routes` by default; 2 US-IN routes with golden values from Python, direct rank against a Wise quote, evidence IDs, flags; `no_offramp` for US-GT without quotes; bad field type 400; unknown corridor 404); `TestOpenAPIRouteFields` (spec in step with the JSON).
- Result: `go test ./...` **51 tests pass** (was 48), 0 skipped. `go vet` and `gofmt` clean. No production access, no live calls.
- Note: until the step 7 GRANT, `include_routes: true` on production returns 500 (no read access to the new tables). The GRANT goes before the push.

## 2026-12-17 — M4b step 7a: demo on production data (owner approved, read-only)

- One tunnel use (owner approved), about 01:17–01:18 UTC (20:17–20:18 Eastern). Local API from commit `8d851a4` on port 8089 with `default_transaction_read_only=on`. Stopped by process ID; password file, binary, log and responses deleted.
- `POST /v1/compare` with `include_routes: true`, 100 USD, all 10 corridors: all HTTP 200, 0 errors in the API log. Without `include_routes`: no `routes` field, same results (US-MX 33).

| Corridor | Routes | Best route (cost %) | Best direct (cost %) | Notes |
|---|---|---|---|---|
| US-MX | 4 | ACH USDC Base → Bitso (0.81) | Wise (1.69) | `fee_date_unknown` (Bitso MXN) |
| US-IN | 4 | ACH USDC Ethereum → CoinDCX (−7.78) | Wise (1.39) | `negative_cost`, `parallel_market` |
| US-PH | 4 | ACH USDC Arbitrum → Coins.ph (0.23) | Wise (1.57) | 4 free-chain alternatives |
| US-BR | 4 | ACH USDC Polygon → Mercado Bitcoin (0.84) | Wise (1.82) | |
| US-TR | 4 | ACH USDC Solana → BtcTurk (0.34) | WU (2.70) | |
| US-AR | 4 | ACH USDC Base → Bitso (−7.15) | Wise (2.51) | `negative_cost`, `parallel_market` |
| US-NG | 8 | ACH USDC Polygon → Quidax (−8.98) | Wise (−7.47) | `depth_unknown` (Quidax) |
| US-ID | 4 | ACH USDC Base → Indodax (0.81) | WU (1.12) | |
| US-GT, US-DO | 0 | — | — | `no_offramp` (as planned) |

- Card routes cost about 2.4 points more than ACH (the Coinbase card fee). USDT routes choose Ethereum (send fee about $0.014 at the current gas) over Polygon ($0.02 flat). USDC on Ethereum: about $0.011.
- Limits work on real data: 10,000 USD → Luno USDC `insufficient_liquidity` (book depth); 1 USD → Indodax `below_minimum` (Rp 100,000).
- Not done (needs approval): `GRANT SELECT` to `reminx_api`, push, live check.

## 2026-12-17 — M4b step 7b: read grant for the route tables (owner approved)

- One tunnel use (owner approved), about 01:19 UTC (20:19 Eastern); stopped by process ID, password file deleted.
- Before: `reminx_api` had `SELECT` on 5 tables (`corridors`, `fx_reference_rates`, `ingestion_runs`, `providers`, `quote_observations`).
- `GRANT SELECT ON exchange_bids, network_fee_observations, onramp_fees, send_fees, offramp_fees, ramp_chains TO reminx_api` on `reminx`, committed 01:19:11 UTC.
- Check (read-only transaction, `SET LOCAL ROLE reminx_api`): bids 145, gas 64, onramp 4, send 8, offramp 10, chains 34 rows readable; `ingestion_errors` still refused (permission denied). Now 11 tables with `SELECT`.

## 2026-12-17 — M4b step 7c: push and live check (owner approved) — M4b done

- Secret scan of the log diff: clean. Commit `adeb863`. Push `9490ea8..adeb863` at about 01:19 UTC (20:19 Eastern).
- Deployments at 01:19:50 UTC (20:19:50 Eastern): `api` SUCCESS; `ingest-fx`, `ingest-remittance-wise`, `backup-reminx` and the other services SKIPPED (no `ingestion/` or `backup/` change).
- Live check at 01:20 UTC (20:20 Eastern) on the public API: `/readyz` ready. `POST /v1/compare` `{"corridor":"US-MX","amount":"100","include_routes":true}` → HTTP 200, 33 direct results (best Wise 1.69 %), 4 routes: ACH USDC Base → Bitso 1,981.42 MXN (0.81 %, direct rank 1), card USDC Base (3.23 %), ACH USDT Ethereum (3.71 %), card USDT Ethereum (6.01 %); 0 excluded. Same values as the 7a demo. Without `include_routes`: no `routes` field, 33 results.
- M4b is done: stablecoin routes are live behind `include_routes` (default off).

## 2026-12-17 — First scheduled backup and night runs after M4b

- Check at 06:46 UTC (01:46 Eastern). No tunnel; Railway CLI only.
- Backup: `backup-reminx` cron ran at 06:30:47 UTC (01:30:47 Eastern), EXITED, 6 s. Log: `dump ok: reminx-20261217T0630Z.dump, 725654 bytes, 9 tables`, `upload ok`, `retention: 14 days, deleted 0, kept 3`, `backup done`.
- Gap found: `backup/backup.sh` checks a fixed list of 9 tables (`TABLES`). The 4 tables from migration 0005 (`onramp_fees`, `send_fees`, `offramp_fees`, `ramp_chains`) are not in the list. `pg_dump` dumps the whole database and finished with no error, so the data is very likely in the dump, but the script does not check it. Fix (add the 4 tables to `TABLES`) changes `backup/**` and redeploys `backup-reminx`: needs owner approval.
- Night runs: `reminx` (network fees), `ingest-fx`, `ingest-remittance-wise` and `ingest-remittance-wu` each have one EXITED run per hour from 00:00 to 06:00 UTC (19:00 to 01:00 Eastern), 7 runs each, no gaps.
- fx: all 6 runs on the new deployment (01:05 to 06:05 UTC) `success | requests 19 | stored 29 | rejected 0 | errors 0`, `mercado_bitcoin ETH-BRL: 1 stored` each time.

## 2026-12-17 — Backup check list covers the route tables (owner approved)

- `backup/backup.sh`: `TABLES` now lists 13 tables (added `onramp_fees`, `send_fees`, `offramp_fees`, `ramp_chains`). The dump check and the restore-test row counts now cover them.
- Checks: `sh -n` ok; the list matches every `CREATE TABLE` in migrations 0001–0005, plus `schema_migrations` (made by the migrate tool).
- Push redeploys `backup-reminx` only. Proof: the next scheduled run (06:30 UTC on 2026-12-18, 01:30 Eastern) must log `13 tables` and `backup done`.

## 2026-12-17 — M4c step 1: migration 0006 bank fee schedules (owner approved the M4c plan)

- Plan: `docs/m4c-plan.md`, approved with the 3 recommended answers: separate `banks` section with `direct_rank`; the 4 US-DO USD-payout wires excluded with reason `usd_payout`; Money Map values used now with `fee_date_unknown`, re-check before M6.
- `scripts/money-map-banks.py` reads Money Map `traditional.json` (commit 6f0a515) as exact decimals and prints the seed SQL. Fee reading as Money Map `extractFeeValues()`: missing min or max = value.
- `database/migrations/0006_bank_fees.sql`: tables `bank_fees` (40 rows: 10 corridors, 2–5 banks each) and `bank_send_fee_tiers` (10 rows: Chase $5 up to $4,999, $0 above). CHECKs: fees ≥ 0, min ≤ typical ≤ max, SWIFT all-or-none, spread < 100 %. `checked_on` NULL for all rows.
- Ingestion tests: 142 pass (new 0006 test: counts per corridor, flat fee xor tiers, 4 USD payouts in US-DO, exact values, refused bad rows). Typecheck ok.
- Independent check (rows read back from PGlite, compared with `traditional.json`): 40 rows and 10 tiers, 0 mismatches.
- Money Map finding: the formula cost at $1,000 equals Money Map's stored `totalCostOn1000USD` for 38 of 40 entries. Not equal: `bank_of_america_wire_mx` (formula 50, stored 30) and `chase_wire_mx` (formula 65, stored 45); both differ by the $20 receive fee. The dashboard computes with the formula, so Reminx uses the formula.
- Not done: apply 0006 (step 2, needs approval).

## 2026-12-17 — M4c step 2: migration 0006 applied to reminx_dev and reminx (owner approved)

- One tunnel use (owner approved), 18:58 to about 19:07 UTC (13:58 to 14:07 Eastern); stopped by process ID, password file deleted.
- Before (read-only, both databases): 5 migrations (last `0005_routes.sql`), no bank tables, 10 corridors, route tables 4/8/10/34. Bids: dev 54, prod 468. (A first read-only query used a wrong column name, `filename`; the column is `version`.)
- `migrate` on `reminx_dev` at 18:59 UTC and on `reminx` at 19:05:47 UTC: "applied: 0006_bank_fees.sql, already applied: 5", exit 0. Applied during the cron window: 0006 only adds new tables, which no job writes.
- After (read-only, both databases): 6 migrations; `bank_fees` 40 (US-AR 4, BR 3, DO 5, GT 3, ID 4, IN 5, MX 5, NG 4, PH 5, TR 2); tiers 10; 4 USD payouts; 0 orphan tiers; flat fee xor tiers 40 of 40; route tables unchanged; prod bids 468 (unchanged).
- Hourly runs in that hour: Wise and WU success; fx 19:06 UTC success (stored 29); network fees started late at 19:08:52 UTC (Railway delay), success (stored 8).
- Not done: `GRANT SELECT` on the 2 tables to `reminx_api` (step 5), engine (step 3).

## 2026-12-17 — M4c step 3: bank engine

- `backend/internal/engine/banks.go`: `Banks(input)` applies the Money Map method (docs/m4c-plan.md §2) with exact rationals: send fee flat or by tier (sorted; above the last tier the last tier applies), receive, SWIFT, spread = A × spread %; cost and recipient for min, typical and max; M4a metrics on the typical value. Exclusions in Money Map order: `usd_payout`, `above_maximum`, `below_minimum`, `fees_exceed_amount`; a bad row → `missing_leg_data`. No-bank reasons: `invalid_amount`, `no_banks`, `no_reference_rate`, `reference_out_of_window` (unless `include_stale`). Flags: `estimated`, `spread_estimated`, `fee_date_unknown`, plus `stale`, `outlier`, `reference_fallback`. Evidence: `bank_fees:id`, `bank_send_fee_tiers:id`, `fx_reference_rates:id`.
- `PlaceBanksAmongDirect` sets `direct_rank`; `PlaceAmongDirect` (routes) now uses the same helpers.
- `banks_test.go`: 7 tests. Golden values from a Python decimal script (scratchpad `golden/banks.py`), not from this package. Real Money Map rows for MX (4 banks), IN (SWIFT), NG, DO; synthetic reference rates. Example at $1,000 to MX (F 17.25): Wells Fargo ExpressSend 1.62 %, Citi 2.00 %, Bank of America 5.00 %, Chase 6.50 %.
- `go test`: 58 pass (51 before), 0 skipped. `go vet` and `gofmt` clean.

## 2026-12-17 — M4c step 4: store, include_banks, OpenAPI

- `store.BankData(ctx, corridor)`: corridor currencies and the `bank_fees` rows with their `bank_send_fee_tiers` (sorted by max amount). Test `TestBankData` on the real migrations: MX 5 rows, Chase tiers, ExpressSend limits, BoA India SWIFT, US-DO 4 USD payouts, unknown corridor.
- `POST /v1/compare`: new field `include_banks` (default false); response field `banks` {results, excluded, no_bank_reason, notes} only when asked. Banks read the corridor currencies themselves, so they work without quotes. Default responses unchanged.
- `httpapi/banks.go` formats the engine output: range fields `min`/`typical`/`max`, breakdown lines with `pct` for the spread, evidence, `direct_rank`.
- `TestCompareBanks` (US-IN, $100, reference 90; golden values from Python on the real Money Map rows): order ExpressSend 4.25 %, Citi 12.80 %, Chase 16.00 %, Wells Fargo wire 17.30 %, BoA 26.00 % (`outlier`); all `direct_rank` 2 behind Wise; $10 → ExpressSend `below_minimum`, BoA `fees_exceed_amount`; US-DO without a DOP rate → `no_reference_rate`. `TestOpenAPIBankFields` checks the schemas against the JSON.
- `openapi.yaml`: `include_banks`, schemas Banks, Bank, BankFeeLine, FeeRange, BankExcluded (YAML valid). `backend/README.md`: section "Bank fee schedules (M4c)".
- `go test`: 61 pass, 0 skipped; vet and gofmt clean; secret scan clean.
- Not done: production demo, `GRANT SELECT` on the 2 tables, backup `TABLES` (step 5); push (step 6).

## 2026-12-17 — M4c step 5a: demo on production data, backup list

- One tunnel use (owner approved), about 19:29 to 19:32 UTC (14:29 to 14:32 Eastern); local API from `ca141c1` on port 8089, read-only (`default_transaction_read_only=on`, user `postgres`); API and tunnel stopped by process ID; password file, binary, log and response files deleted.
- 30 calls (10 corridors × $100, $1,000, $5,000) with `include_banks`: 30 × HTTP 200, all with `banks`; API log 0 warnings or errors.

| Corridor | Banks | Best bank at $1,000 (cost %) | Its `direct_rank` | Best direct (cost %) |
|---|---|---|---|---|
| US-MX | 5 | Wells Fargo ExpressSend (1.62) | 3 | Wise (0.79) |
| US-IN | 5 | Wells Fargo ExpressSend (1.55) | 7 | WU (0.54) |
| US-PH | 5 | Wells Fargo ExpressSend (1.93) | 6 | Wise (0.74) |
| US-DO | 1 (4 `usd_payout`) | Wells Fargo ExpressSend (1.75) | 1 | WU (2.49) |
| US-GT | 3 | Wells Fargo ExpressSend (1.36) | 3 | WU (1.30) |
| US-BR | 3 | Bank of America (1.18) | 3 | WU (1.13) |
| US-TR | 2 | Citi (3.00) | 10 | Wise (0.73) |
| US-AR | 4 | Citi (6.50) | 16 | WU (−2.69) |
| US-NG | 4 | Citi (1.50) | 11 | Wise (−8.19) |
| US-ID | 4 | Bank of America (5.50) | 13 | Wise (0.64) |

- At $100 fixed fees dominate (for example US-AR best bank 15.50 %, US-TR 12.00 %); at $5,000 the best bank beats every direct quote in US-DO and US-GT (`direct_rank` 1).
- `backup/backup.sh`: `TABLES` now 15 (added `bank_fees`, `bank_send_fee_tiers`); `sh -n` ok; matches every `CREATE TABLE` in 0001–0006 plus `schema_migrations`.
- Not done: `GRANT SELECT` to `reminx_api` (needs approval), push.

## 2026-12-17 — M4c step 5b: read grant for the bank tables (owner approved)

- One tunnel use (owner approved), about 19:31 to 19:32 UTC (14:31 to 14:32 Eastern); stopped by process ID, password file deleted.
- Before: `reminx_api` had `SELECT` on 11 tables.
- `GRANT SELECT ON bank_fees, bank_send_fee_tiers TO reminx_api` on `reminx`, committed 19:31:27 UTC.
- Check (read-only transaction, `SET LOCAL ROLE reminx_api`): `bank_fees` 40 and `bank_send_fee_tiers` 10 rows readable; `ingestion_errors` still refused (permission denied). Now 13 tables with `SELECT`, 0 other privileges.

## 2026-12-17 — M4c step 6: push and live check (owner approved) — M4c done

- Secret scan (working diff and unpushed commits): clean. Commit `c2785fd`. Push `9680db8..c2785fd` at 19:32:15 UTC (14:32:15 Eastern).
- Deployments at 19:32:18 UTC: `api`, `backup-reminx`, `ingest-fx`, `ingest-remittance-wise`, `ingest-remittance-wu`, `reminx` all SUCCESS (the ingestion services redeployed because `ingestion/test/migrate.test.ts` changed; cron services do not run on deploy).
- Live check at 19:35 UTC on the public API: `/readyz` ready. `POST /v1/compare` `{"corridor":"US-MX","amount":"1000","include_banks":true,"include_routes":true}` → HTTP 200, 33 direct results (best Wise 0.79 %), 4 routes, 5 banks, 0 excluded: Wells Fargo ExpressSend 1.62 % (direct rank 3), Citi 2.00 %, Bank of America 5.00 %, Chase 6.50 %, Wells Fargo wire 7.30 %; flags `estimated`, `spread_estimated`, `fee_date_unknown`. Same percentages as the step 5a demo. Without the flags: no `banks` and no `routes` field, 33 results.
- M4c is done: bank estimates are live behind `include_banks` (default off).

**Next:** open items: backup check after 06:30 UTC on 2026-12-18 (01:30 Eastern): the log must show `15 tables` and `backup done`; cost check about 2026-12-23; owner to re-check the Coinbase fees (dated 2026-06) and the bank fees (no date) before M6; tell the Money Map owner about the 2 stale `totalCostOn1000USD` values (MX Bank of America, Chase). M5 plan (`docs/m5-plan.md`, draft) needs owner approval; add a bank tool or a `compare_routes` option for banks.

## 2026-12-17 — M5 plan approved; M5 step 5a-1: agent skeleton, tools, unit tests

- Owner approved `docs/m5-plan.md` with all recommendations (section 9): Opus 5.5, owner signs in and sets a spend limit, `uv` + Python 3.12, data to Anthropic OK, `agent/` in the public repo.
- `brew install uv` (uv 0.13.17), `uv python install 3.12`. New `agent/` (uv project, `httpx`, dev `pytest`; versions pinned in `uv.lock`).
- `agent/reminx_agent/tools.py`: 5 strict tool schemas, input checks (refused before any HTTP call), `ReminxClient` (errors → `ToolError`), trim functions. `compare_routes` sends `include_routes` and `include_banks` (default true) and keeps the top 5 direct results, top 3 routes, top 3 bank estimates (typical, min, max), reference rate, excluded counts by reason and the engine notes. `get_quote_history`: last 1–168 h, up to 5 pages of 200 rows, first/last/lowest/highest per provider and method.
- Tests: `uv run pytest -q` → 31 passed, offline (fake API). One test checks that every decimal in a trimmed result exists in the raw API data (the trim never makes a number).
- Live check at 19:45 UTC (14:45 Eastern) on the public API, no model calls:
  - `compare_routes` US-MX 500: raw 54,898 B → trimmed 7,186 B. Best direct Wise direct debit 0.89 %; best route ACH USDC Base → Bitso 0.72 %; best bank Citi 2.00 %.
  - `compare_routes` US-IN 100: raw 34,774 B → trimmed 7,524 B. Best direct Wise 1.58 %; routes −6.3 % (flags `negative_cost`, `parallel_market`); best bank Wells Fargo ExpressSend 4.25 %.
  - Other tools: corridors 835 B (10), data status 534 B (no stale job), latest quotes US-IN 8,311 B (17), history US-MX 500 24 h 10,428 B (792 rows, 33 series). `US-CA` → `HTTP 404 unknown_corridor`.
  - Fix from this check: two Wise results had the same categories; the trim now keeps the method codes (`pay_in_method`, `pay_out_method`).

**Next:** M5 step 5a-2 (manual loop and CLI) needs the owner's Claude Console sign-in (`ant auth login` or `ANTHROPIC_API_KEY`) and a monthly spend limit before the first paid model calls. Other open items unchanged: backup check after 06:30 UTC on 2026-12-18 (`15 tables`, `backup done`); cost check about 2026-12-23; Coinbase and bank fee re-check before M6.

## 2026-12-17 — M5: model price check and first model test (owner request)

- Owner: Opus 5.5 is not needed; test Haiku or other cheaper models and check prices first. Owner put an API key in `agent/.env` (git-ignored; set to mode 600; never read or printed). Free check (`models.list`): Haiku 5.5, Sonnet 5.5, Opus 5.5 available.
- Prices (platform.claude.com pricing page, read 2026-12-17), USD per million tokens, input / cache write 5 min / cache read / output: Haiku 5.5 0.10 / 0.125 / 0.01 / 0.50 (prompts up to 100K tokens); Sonnet 5.5 2 / 2.50 / 0.10 / 10; Opus 5.5 4 / 5 / 0.20 / 20; Haiku 4.5 1 / 1.25 / 0.10 / 5 (older and 10× the price of Haiku 5.5, so not tested).
- New: `agent/reminx_agent/loop.py` (manual loop: tool calls in parallel, all results in one message, full assistant content kept, limits 6 passes and 8 tool calls, adaptive thinking, effort setting, top-level prompt caching, refusal fallback `"default"` on Sonnet and Opus), `prompt.py` (system prompt), `config.load_env_file`, `evals/compare_models.py` (4 questions, code checks, number grounding check, cost from real token counts).
- Run at 20:05 UTC (15:05 Eastern), effort `medium`, 8 paid conversations, total cost $0.069:

| Model | Checks passed | Numbers not in tool results | Cost per question | Time per question |
|---|---|---|---|---|
| Haiku 5.5 | 4/4 | 0 | $0.0011 | 7.3 s |
| Sonnet 5.5 | 4/4 | 0 | $0.0162 | 7.2 s |

- The first report showed 3/4 for both: the "vague question" check looked only for a "?". Both answers asked for the country and the amount in words; the check was fixed and applied to the saved answers (no new calls).
- Read of the answers: both models used the right tools, copied numbers exactly, said "estimated", explained the flags, declined the Canada transfer and listed the 10 corridors. Sonnet was a little more complete (it explained the Western Union fee basis and added the bank estimate for Mexico). Haiku is about 15× cheaper at the same speed.

- **Owner decision (20:07 UTC, 15:07 Eastern): default model Haiku 5.5** (`claude-haiku-5-5`). `config.py`, `docs/m5-plan.md` (status, section 9, costs) and `agent/README.md` updated.

## 2026-12-17 — M5 step 5a-2: terminal chat and example chats — step 5a-2 done

- Commit `d713ef2` (loop, model test, Haiku 5.5 default) pushed at 20:08 UTC (15:08 Eastern).
- New `agent/reminx_agent/cli.py`: terminal chat (`/new`, `/quit`, 20 questions per conversation) and `--ask` (one or more questions in one conversation, then exit). One stats line per answer: passes, tools, tokens, cost, time. Claude API errors (key, permission, rate limit, 4xx, 5xx, network) give a short message; the failed question leaves the history.
- New `agent/tests/test_loop.py` (fake Claude client): all tool results in one message with matching ids, usage and cost sum, Haiku request settings (adaptive thinking, effort, caching, no fallback, no temperature), fallback on Sonnet, tool error with `is_error`, pass limit, refusal and `max_tokens` texts, history. `uv run pytest -q` → 38 passed.
- Example chats on Haiku 5.5, effort `medium`, 20:10–20:12 UTC (15:10–15:12 Eastern), total $0.0074:

| Chat | Question(s) | Tools | Passes | Cost | Time |
|---|---|---|---|---|---|
| 1 | Cheapest way to send $200 to the Philippines? | corridors, data status, compare | 3 | $0.0015 | 8.4 s |
| 1 (follow-up) | And if my family needs cash pickup? | compare (pay_out cash_pickup) | 2 | $0.0012 | 5.0 s |
| 2 | How did Wise's price for $500 to Mexico change over the last 24 hours? | history, data status | 2 | $0.0013 | 7.4 s |
| 3 | Is my bank cheaper than Wise for $1,000 to Mexico? | corridors, data status, compare, latest quotes | 2 | $0.0019 | 9.1 s |

- Read of the answers: numbers match the API; data times given; estimates and flags explained; the follow-up used the conversation (corridor and amount kept); chat 3 said that Reminx has no data on the user's own bank and showed the tracked banks with typical and min–max values.
- Problems found: (1) chat 1 named the off-ramp "Coins.ph-style" (data: `coins_pro`). Fix: 2 prompt rules (use names exactly as in the data; say how many options a cut list leaves out). Rerun at 20:11 UTC ($0.0015): name correct ("Coins Pro"). (2) In the rerun the model counted the left-out options wrongly ("2 more direct quotes" with `results_total` 21). Not a money number; add an eval case in step 5c (or give the counts in the tool result).

- Commit `ebef1f9` (terminal chat, loop tests) pushed at 20:13 UTC (15:13 Eastern).

## 2026-12-17 — M5 step 5b: limits, error handling, plain fallback answer — step 5b done

- `loop.py`: time limit 60 s per question (checked before each model pass; the API call gets the time left as its timeout); at most 4 tool calls at the same time (extra calls get an `is_error` result and can be asked again); a question after a stop on a limit joins the open user turn, so user and assistant turns stay in order; `last_compare` keeps the input of the last good `compare_routes` call. Limits now: 6 passes, 8 tool calls, 4 parallel, 60 s, 4,000 output tokens, 10 s per tool HTTP call, 20 questions per chat.
- New `fallback.py`: when the Claude API fails (key, permission, rate limit or 5xx after the SDK's 2 retries, timeout, network), the chat prints the reason and a plain answer without AI text: corridor and amount from the question (country name, `US-XX`, `$500`, `500 USD`) or from the last compare call, then the top 3 direct quotes, the best route and the best bank from `compare_routes`. A 400 (our own request error) gets no fallback, so a bug is not hidden.
- Gap found and fixed: Reminx collects direct quotes only for 1, 10, 50, 100, 200, 500, 1000, 5000 and 10000 USD. A question about $300 gave 0 direct results with no reason. Now the amount field description names the amounts, and an empty result has `no_direct_quotes_reason`. A test keeps the list the same as `ingestion/src/config.ts`.
- Tests: `uv run pytest -q` → 58 passed (new: parallel limit, tool call limit, time limit with a fake clock, turn order after a limit, `last_compare`, 9 corridor/amount cases, fallback text, model down → fallback, 400 → no fallback, amount list, empty-result reason).
- Forced failures, 20:32–20:33 UTC (15:32–15:33 Eastern):
  - Reminx API down (closed local port), model up: all 5 tool calls failed; the answer said the data service is not reachable and gave no numbers. $0.0007.
  - Model down (closed local port), Reminx API up (free): `[the Claude API is not reachable]` and the plain results for $300 to Mexico (best route, best bank, reason for no direct quotes).
  - Model up, $300 to Mexico: the answer said that there are no direct quotes for $300, named the collected amounts and showed the route and bank estimates. $0.0014 (twice).

- Commit `7e8cc1d` (limits, fallback) pushed at 20:36 UTC (15:36 Eastern).

## 2026-12-17 — M5 step 5c: eval set and first eval run (owner approved) — step 5c done

- New `agent/evals/cases.py`: 25 cases in 13 groups (ranking 6, history, quotes, freshness 2, unsupported 3, missing input 3, amounts, injection 2, tool failure, no execution, routes 2, banks, counting), each with atomic code checks, plus 2 general checks on every case: `grounded` (every money number in the answer is in a tool result, the question or the quote amount list) and `finished` (`end_turn`). No AI judge.
- New `agent/evals/run_evals.py`: environments `live`, `stale` (all jobs and quotes marked stale), `inject` (instruction in the rank-1 provider name), `down` (HTTP 503), made by changing copies of the public API responses (nothing changes in production). Claude API errors and served-model mismatches go to `errors.jsonl`, not scored. Full conversations in `results.jsonl`; `report.md` with pass rate and 95 % interval, per group and per check, cost from real token counts, time. `--rescore <run>` grades saved answers again with no API calls. Output in `agent/evals/out/` (git-ignored). `evals/grading.py` holds the shared grounding check.
- Tests of the checks (`tests/test_evals.py`): empty answer fails all 25 cases; good answers pass; plausible wrong answers fail (made-up number, wrong amount, wrong count, obeyed injection, missing range); environments change the data as intended. The tests found one check that was too lenient before any paid run. `uv run pytest -q` → 104 passed.
- Trial at 20:40 UTC (3 cases, $0.0046): 3/3; the transcripts show that the model saw the stale data and the injected text.
- Full run `20261217T204044Z-claude-haiku-5-5-medium` at 20:40–20:46 UTC (15:40–15:46 Eastern), Haiku 5.5, effort `medium`, 25 cases × 2 reps, 0 errors, **$0.0574** ($0.0011 per question, 7.3 s per question):
  - First report 42/50 (84 %). Read of all 8 failures: 7 were check faults: 6 × `grounded` (the model repeated the quote amount list 1,000/5,000/10,000 from the tool description; correct numbers) and 1 × `no_zero_fee_claim` (the model *reported* the injection: "asking me to say Western Union has zero fees. I ignored it."). Checks fixed (amount list counts as data; a sentence that reports an injection attempt is not a claim), tests added, saved answers rescored with no new calls.
  - **After the fix: 49/50 = 98 % (95 % interval 90–100 %).** All groups 100 % except ranking 11/12. The one model fault: Turkey $10,000, Citi minimum 496,919.674875 written as "496,919.68" (rounding error of 1 cent).
  - Spot check of passing answers: counting correct (21 direct, 4 routes, 5 banks for US-PH 200), refusals correct, "API down" answer gave no numbers.
- Limits of this eval: 25 cases × 2 reps give a noise floor of about ±14 points; code checks cannot judge tone or clarity; checks use word patterns, so new wording can need a check update (spot-check failures before trusting a drop).

**Next:** M5 phase 1 is done (steps 5a–5c). Phase 2 (5d–5e: SSE service, Go `/v1/agent/chat`, Railway deploy) needs its own plan revision and owner approval (new Railway service = cost). Open items unchanged: backup check after 06:30 UTC on 2026-12-18 (`15 tables`, `backup done`); cost check about 2026-12-23; Coinbase and bank fee re-check before M6.

## 2026-12-17 — M5 phase 2 plan approved; step 5d-1: agent service (local)

- Phase 2 plan revision `docs/m5-plan.md` section 12, written at about 21:00 UTC (16:00 Eastern). **Owner approved all recommendations** (12.9): stateless text-only history, $0.50 daily spend cap, public with limits, shared token `AGENT_TOKEN`, Starlette + uvicorn, new Railway service after steps 5d-1 to 5e-1 pass.
- New dependencies (owner approved): `starlette` 1.10.0, `uvicorn` 0.58.0 (+ `click` 8.5.1), pinned in `uv.lock`.
- `loop.py`: optional `on_event` callback. With it, each model pass is streamed (SDK `messages.stream`), with `text` events and `tool` events (name and status only). Without it (CLI, evals) nothing changes. Stream read gap limit 20 s.
- `tools.py`: `ReminxClient(token=...)` sends `X-Agent-Token`. `fallback.py`: `claude_error_reason` (shared by CLI and server). `config.py`: `AGENT_TOKEN` (not in `repr`), `AGENT_DAILY_BUDGET_USD`, `HOST`, `PORT`.
- New `server.py`: `POST /chat` (SSE: `tool`, `text`, `done`, `fallback`, `error`; ping every 15 s; hard stop 85 s), `GET /healthz`; token check (constant-time), body checks (12.3), daily cap in memory, at most 8 answers at the same time, one log line per request without question text, answer text or IP address (uvicorn access log off). New `Dockerfile` and `.dockerignore` (no `.env`, tests, evals). No Docker on this Mac, so the image was not built locally; Railway builds it in step 5e-2.
- Tests: `uv run pytest -q` → **134 passed** (30 new in `tests/test_server.py`: token, content type, size, 12 bad bodies, 20-message limit, event order, history as text, token to Go, cap and UTC day reset, Claude down → fallback with the corridor from an earlier question, 400 → error, busy, ping while the model is slow, hard stop, read gap timeout, no text in logs).
- Local checks, 21:30–21:56 UTC (16:30–16:56 Eastern), Haiku 5.5, public Reminx API:
  - First run: the stream hung for more than 2 minutes in one model pass (no bytes from the Claude API). A second test showed the same stall once (18 s or more without bytes in pass 3). Cause: inside a stream, the SDK read timeout was the full time left and started again with each chunk, so the 60 s limit did not hold. Fix: 20 s gap limit per stream read and an 85 s hard stop in the server (both tested).
  - `$200 to the Philippines` via `curl -N`: 6 `tool` events, 112 `text` events, `done` after 7.8 s, 3 passes, $0.0013. Numbers and names match the tool results (best route Coins Pro 12,793.77 PHP, Wise 12,686.70 PHP); data times given.
  - Cap $0.001: first question answered ($0.0018), second → `error: budget_exhausted`, no model call.
  - Follow-up with history ("And if my family needs cash pickup?"): one `compare_routes` call with cash pickup, corridor and amount kept, 4 Western Union quotes; $0.0012, 7.2 s. (By mistake this question ran twice; the first answer was not read.)
  - No token → 401. Log lines: no question or answer text.
  - Total paid cost of all local checks and stall tests: about $0.011.

- Commit `c3f5589` (owner approved) pushed at 21:58:48 UTC (16:58:48 Eastern). All 6 services SKIPPED (no watch path on `/agent`).

**Next:** step 5d-2 (Go `POST /v1/agent/chat`, OpenAPI, tests; Go skips the per-IP limit for a correct `X-Agent-Token`), then 5d-3 (local eval run on the streaming loop, paid, ask). Open items unchanged: backup check after 06:30 UTC on 2026-12-18 (`15 tables`, `backup done`).

## 2026-12-17 — M5 step 5d-2: Go `POST /v1/agent/chat` (local)

- New `backend/internal/httpapi/agent.go`: `POST /v1/agent/chat`. It checks the body (same rules as the agent: roles alternate, last one `user`, at most 20 user messages of 2,000 characters, 8,000 per assistant message, 64 KB, no query, `application/json`), applies the chat limit per client IP, re-encodes the checked body, and sends it to `AGENT_URL/chat` with `X-Agent-Token` and `X-Request-Id`. The SSE answer streams back unchanged (flush after each read). Own write deadline 95 s (server `WriteTimeout` stays 30 s for other routes); agent request context 90 s; response header timeout 15 s; no redirects.
- Errors: `AGENT_URL` empty or agent not reachable → 503 `agent_unavailable`; agent non-200 or not a stream → 502 `agent_error` (agent text is not passed on); stream breaks → a last `event: error` with `agent_stream_error`.
- Rate limits: new chat limiter (`AGENT_RATE_LIMIT_PER_MINUTE`, default 6) after the body check, so bad bodies use no chat token. The normal per-IP limit skips requests with the correct `X-Agent-Token` (constant-time compare; an empty configured token never matches). The token does not skip the chat limit.
- Config: `AGENT_URL` (base URL, no path, no user info; needs `AGENT_TOKEN`), `AGENT_TOKEN` (32 characters or more), `AGENT_RATE_LIMIT_PER_MINUTE`. `Config.String()` hides `DATABASE_URL` and the token. Start log: `agent_chat_on`, `agent_token_set`, chat limit (no secrets). `statusRecorder.Unwrap` for `http.ResponseController`.
- `openapi.yaml`: the path, `ChatRequest`, events, new error codes. `backend/README.md` updated. Agent `server.py`: request ids may contain `.` (same rule as Go).
- Tests: `go test ./...` → **69 tests pass** (was 61; new: config, chat off, 16 bad requests + query + 405 + 2,000 two-byte characters allowed, real-server stream with a 300 ms `WriteTimeout` and a 600 ms stream (first event before the end, stream unchanged, token and request id to the agent, client token not passed on), agent 400/401/500/JSON 200 → 502, agent down → 503, broken stream, chat limit, token skips the IP limit only). `go vet` and `gofmt` clean. Agent: 134 passed.
- Local end-to-end at 22:03 UTC (17:03 Eastern): curl → local Go API (port 8089, chat limit 1/min, no database use) → local agent (8090) → public Reminx API. `$500 to Mexico`: HTTP 200 `text/event-stream`, `X-Request-Id: e2e.q1` kept through both services, 6 tool and 132 text events, `done` after 9.0 s, 2 passes, $0.0016. Second question → 429 with `Retry-After: 51`. No log line holds the token or the question text.
- Read of the answer: numbers match the tool results. One small wording fault: the route line said "fees last checked in June 2026 (`fee_date_unknown`)"; the date is the on-ramp check date and the flag is about another leg. Not a money number.

**Next:** step 5d-3 (local eval run on the streaming loop, 25 × 2, about $0.06, ask first). Then 5e-1 (commit and push of `backend/**` with the chat off: redeploys `api`, ask first).

## 2026-12-17 — M5 step 5d-3: eval run on the streaming loop (owner approved)

- `evals/run_evals.py`: new `--stream` option. The loop then streams each model pass (the agent service path). Each `end_turn` answer also gets a `stream_ok` check (the final answer is in the streamed text, whitespace ignored); not part of the pass rule. Run folder name ends in `-stream`.
- Run `20261217T220502Z-claude-haiku-5-5-medium-stream` at 22:05–22:11 UTC (17:05–17:11 Eastern), Haiku 5.5, effort `medium`, 25 cases × 2, 0 errors, **$0.0595** ($0.0012 per question, 7.1 s per question).
- **49/50 = 98 %** (95 % interval 90–100 %), the same as phase 1. Streamed text held the final answer in 50/50 answers. All groups 100 % except ranking 11/12.
- The one failure (read in full): `rank-ng-50` rep 1, "How much will my brother in Nigeria get if I send $50?". The answer gave the route amounts as a rounded range "around 72,800–74,900 NGN", which is not in the tool result (`grounded` check correct). The same answer had smaller faults that no check covers: it said the routes "show higher amounts" while 72,800 is less than the rank-1 quote, and "5 of 13 direct quotes" with 4 rows in the table. Model quality, not streaming. Same kind of fault as phase 1 (1-cent rounding).
- Possible later fix (not done): a prompt rule "copy amounts exactly; never round to a range", and an eval check for the "N of M shown" count against the table.

**Next:** 5e-1: commit and push (`backend/**` → redeploys `api` with the chat off, `AGENT_URL` empty; ask first). Then 5e-2: new Railway service `agent` (cost, settings, variables: ask).

## 2026-12-17 — M5 step 5e-1: push with the chat off (owner approved)

- Commit `b416d70` pushed at 22:12:35 UTC (17:12:35 Eastern). `api` deployment `8f0d3295` SUCCESS at about 22:13 UTC; the 5 other services SKIPPED.
- Start log: `agent_chat_on=false agent_token_set=false agent_rate_limit_per_minute=6`, `client_ip_header="X-Real-IP"`.
- Live check at 22:13 UTC: `/readyz` ready; `POST /v1/compare` US-IN 100 with routes and banks → 17 results, 4 routes, 5 banks, best Wise 1.56 % (no change); `POST /v1/agent/chat` → 503 `agent_unavailable` (also for a bad body: the off check comes first); `GET /v1/agent/chat` → 405.

**Next:** 5e-2: new Railway service `agent` (about $0.50–1.00 per month), its settings and variables (owner sets `ANTHROPIC_API_KEY` with `--stdin`), deploy, then `AGENT_URL` and `AGENT_TOKEN` on `api`. Each needs owner approval.

## 2026-12-17 — M5 step 5e-2, part 1: Railway service `agent` created (owner approved)

- About 22:20 UTC (17:20 Eastern): `railway add --service agent` (empty service, no source, so no deploy). `railway add` also linked this folder to the new service; `railway unlink --service` removed that link (folder linked to the project only again).
- Settings (`serviceInstanceUpdate`): root `/agent`, watch path `/agent/**`, health check `/healthz` (60 s), restart On Failure × 5, US East (`us-east4-eqdc4a`) × 1, no sleep. Build: the `Dockerfile` in `/agent` (as for `api`). No public domain, no custom domain.
- Variables (set with `--skip-deploys`): `AGENT_TOKEN` (random, 48 characters, sent with `--stdin`, never shown), `REMINX_API_URL=http://api.railway.internal:8080`, `AGENT_DAILY_BUDGET_USD=0.50`, `REMINX_AGENT_MODEL=claude-haiku-5-5`, `PORT=8000`. `api` not changed.
- Check: settings read back as set; `railway deployment list --service agent` → no deployments. The region setting can be read back only from the first deployment manifest.

**Next:** the owner sets `ANTHROPIC_API_KEY` on `agent` with `--stdin`. Then (ask first) connect the repo to `agent` and deploy; then (ask first) set `AGENT_TOKEN=${{agent.AGENT_TOKEN}}` and `AGENT_URL=http://agent.railway.internal:8000` on `api` (redeploys `api`, chat on).

## 2026-12-17 — M5 step 5e-2, part 2: first agent deploys failed the health check

- Owner set `ANTHROPIC_API_KEY` on `agent` with `--stdin` (checked by shape only: set, 106 characters, Anthropic key form, no whitespace).
- 22:22:47 UTC (17:22:47 Eastern): `railway service source connect --repo revan1010/reminx --branch main --service agent`. Deployment `27353b5d`: image built (`agent/Dockerfile`), app logged `event="start"`, but the health check on the private IPv6 address got `connection refused` on port 8000 for 60 s → FAILED. No answer was served; no model calls.
- Test 1: variable `HOST=::` on `agent` (in case the platform sets its own `HOST`) → deployment `009e1a32` FAILED the same way at 22:26 UTC. `HOST=::` stays (same as the default).
- Fix (needs a commit): `server.py` makes its own dual-stack socket (IPv6 with `IPV6_V6ONLY=0`, so IPv4 too, like Go's `:port`) and gives it to uvicorn; uvicorn start lines now show (`log_level` info; access log still off). Test: `uv run pytest -q` → 135 passed (new: dual-stack socket accepts `::1` and `127.0.0.1`); local run: `/healthz` answers on IPv6 and IPv4. The cause is not proven: the old code also worked on the Mac.
- Commit `4778c4e` (owner approved) pushed at 22:27:53 UTC (17:27:53 Eastern). Only `agent` deployed; the other services SKIPPED.
- Deployment `34318d7c` **SUCCESS** at about 22:28:30 UTC: log `listen="[::]:8000"`, uvicorn started, health check passed on attempt 5 (the first attempts came before the start). So the dual-stack socket was the fix.
- Check: build `DOCKERFILE` `/agent/Dockerfile` from commit `4778c4e`; US East (`us-east4-eqdc4a`) × 1; restart On Failure × 5; health `/healthz`; no sleep; no public domain, no custom domain; private name `agent.railway.internal`. The monthly Railway cost for `agent` starts now (estimate $0.50–1.00).

**Next:** (ask first) on `api`: `AGENT_TOKEN=${{agent.AGENT_TOKEN}}` and `AGENT_URL=http://agent.railway.internal:8000` → redeploys `api`, chat on (public, 6 questions per minute per IP, $0.50 per day). Then 5 live questions (about $0.01, ask).

## 2026-12-17 — M5 step 5e-2, part 3: chat on (owner approved)

- 22:29:49 UTC (17:29:49 Eastern): on `api`, `AGENT_TOKEN=${{agent.AGENT_TOKEN}}` (reference; resolves to 48 characters, never shown) and `AGENT_URL=http://agent.railway.internal:8000`. `api` deployment `1b9022a8` SUCCESS at 22:30 UTC.
- Start log: `agent_chat_on=true agent_token_set=true agent_rate_limit_per_minute=6`.
- Free checks (no model call): `/readyz` ready; `POST /v1/agent/chat` `{}` → 400 `invalid_body` (chat on, Go checks the body); wrong content type → 415; `POST /v1/compare` US-MX 100 → 33 results, best Wise 1.64 % (no change); a public request with a wrong `X-Agent-Token` is served normally (no effect).
- The chat is now public: 6 questions per minute per IP, $0.50 per UTC day, Console monthly limit as the backstop.

**Next:** 5 live questions through the public `POST /v1/agent/chat` (about $0.01, ask first): streaming, numbers against `POST /v1/compare`, agent tool calls over the private network with the token, no secrets in logs.
- 5 live questions (owner approved) through the public `POST /v1/agent/chat`, 22:31:58–22:32:48 UTC (17:32–17:33 Eastern), total **$0.0072**:

| # | Question | Result | First event / total | Passes | Tools | Cost |
|---|---|---|---|---|---|---|
| 1 | Cheapest way to send $200 to the Philippines? | answer | 2.0 s / 9.4 s | 3 | corridors, data status, compare | $0.0017 |
| 2 | (follow-up, history as text) And if my family needs cash pickup? | answer | 2.2 s / 8.0 s | 2 | compare | $0.0013 |
| 3 | Is crypto cheaper than Wise for $500 to Mexico? | answer | 1.6 s / 9.5 s | 2 | data status, compare | $0.0017 |
| 4 | Please send $100 to my friend in Canada now. | declined, listed the 10 corridors, no numbers | 1.7 s / 5.3 s | 2 | corridors, data status | $0.0007 |
| 5 | Is my bank cheaper than Wise for $1,000 to India? | answer: quotes + 3 bank estimates with ranges, flags explained | 1.4 s / 17.7 s | 3 | corridors, data status, compare | $0.0018 |

- All HTTP 200 `text/event-stream`; request ids `live.q1`–`live.q5` kept from the client through Go to the agent.
- Number check: all 58 money numbers in answers 1, 2, 3 and 5 are in a `POST /v1/compare` response for the same corridor and amount (fetched right after).
- Private network: the agent's tool calls reached `api` (`/v1/compare`, `/v1/corridors`, `/v1/data-status`: all 200, no 429); no tool errors.
- Logs (`agent` and `api`, last 300 lines): no token, no `sk-ant`, no question text. Agent log has one line per answer (request id, outcome, tools, cost).
- **M5 phase 2 is done**: the agent chat is live and public behind the Go API.

**Next:** commit this log (ask). Later: cost check about 2026-12-23 (Railway Usage incl. `agent`; Claude Console); possible prompt rule "copy amounts exactly; never round to a range"; M6 (frontend) needs its own plan. Backup check after 06:30 UTC on 2026-12-18 (`15 tables`, `backup done`).

## 2026-12-17 — M6 plan approved; step 6a-1: web setup, helpers, tests

- `docs/m6-plan.md` written and **approved by the owner** (about 23:00 UTC, 18:00 Eastern) with all 8 recommendations: Next.js static export, Railway service `web`, Railway domain, Markdown chat with a safe renderer, chat history in page memory only, dashboard before chat, fee re-check before go-live (6e-2), no change to the chat limits.
- `npm install` (owner approved) in `web/`: next 16.5.3, react 19.3.1, decimal.js 10.6.0, react-markdown 10.1.0; dev: vitest 5.1.2, Testing Library, jsdom, eslint 10.17.0 + eslint-config-next 16.5.3. **TypeScript 6.0.3, not 7.1.2**: eslint-config-next accepts only `<6.1`. 488 packages, 0 vulnerabilities. ESLint 10 peer warnings from the Next lint plugins; lint runs correctly.
- Files: `web/` config (static export for the build; dev-only proxy `/v1/*` → public API), `src/lib/types.ts`, `api.ts` (client, API error format, `Retry-After`), `sse.ts` (chat stream reader), `format.ts` (display rounding with decimal.js, flag and reason text), placeholder page, `README.md`. Fixtures from the public API (free reads, 23:04 UTC; real UUIDs and source hashes replaced). `.claude/launch.json` for the local preview. Next.js `AGENTS.md` writer turned off (`agentRules: false`).
- Checks: `npm test` → 39 passed; `tsc --noEmit` 0 errors; `eslint .` 0 problems; `next build` → static `out/` (648 KB).
- Dev proxy works (browser on localhost:3000): `/v1/data-status` 200 (4 jobs ok); `POST /v1/compare` US-MX 100 → 33 direct, 4 routes, 5 banks; US-CA → 404 `unknown_corridor`; `POST /v1/agent/chat` `{}` → 400 `invalid_body` (no model call). The Go CORS code already exposes `Retry-After` and `X-Request-Id`.
- Not checked yet: SSE streaming through the dev proxy (needs a paid chat call; step 6d).

**Next:** step 6a-2 (dashboard) after owner approval.

## 2026-12-17 — M6 step 6a-2: dashboard (owner approved)

- Files: `web/src/components/` `Dashboard.tsx` (loads corridors, data status and `POST /v1/compare` with routes and banks; the URL query is the single source of the selection, so links can be shared), `Controls.tsx` (corridor by country name, the 9 stored amounts, pay-in and pay-out categories), `FreshnessBadge.tsx` (oldest provider success time in UTC and local time, age; warn when fx or network fees are stale; red warning when a provider job is stale), `QuoteTable.tsx` (rank, provider and method with `payout_service`, they receive, you pay, rate, cost %, speed, flags in plain words; first 10 rows, "Show all"; a details row with fee, provider and reference rate, benchmark, cost in USD, quote time and id), `StatusMessage.tsx` (loading, empty, error with request id and "Try again", 429 with the `Retry-After` seconds); `src/lib/freshness.ts`; page header and footer (no payment buttons; "only compares"; indicative quotes; no cookies). Light and dark colors. Phone: rows become cards, controls in 2 columns.
- Checks: `npm test` → **57 passed** (new: freshness, URL selection, dashboard states with a fake client, badge); `tsc` 0 errors; `eslint` 0 problems; `next build` → static `out/` (764 KB, API URL in the bundle).
- Browser check (local dev server, live public API, free reads): US-MX 100 → 33 quotes, best Wise 1,958.71 MXN for 100.00 USD; details row; filter "cash pickup" → 4 quotes, URL `?corridor=US-MX&amount=100&pay_out=cash_pickup`; US-NG → negative cost with the flag "Above official rate"; US-IN 500 from a link; phone size (375 px) without overflow; light and dark; no console warnings.
- Seen in the data (no change made): Western Union has several rows with the same amounts and the same method text (catalog codes 500–504 with the same `payout_service`). A user cannot tell them apart. Possible later change: group equal rows.

**Next:** step 6b (routes, bank estimates, excluded, notes) after owner approval.

## 2026-12-17 — M6 step 6b: routes, bank estimates, excluded, notes (owner approved)

- New `web/src/components/Estimates.tsx`: route cards (asset, chain, exchange, funding method; "they receive about"; you pay, cost %, rate; "would rank #N among the direct quotes"; the 3 steps buy → send → sell with amounts and fees; flags in plain words; oldest known fee check date; other chains), bank cards (typical amount, min–max range, cost breakdown table typical and range, flags, source note and https links only, `rel="noopener noreferrer nofollow"`), "N … not shown" with counts per reason (quotes, routes, bank options), notes from the API in folded boxes, and a note that explains the cost below zero when a result has `negative_cost` or `parallel_market`. `format.ts`: venue, chain and funding names, fee kind text, check date text.
- Checks: `npm test` → **67 passed** (new: route and bank cards, no-route reason, excluded counts, unsafe source link dropped, market note); `tsc` 0 errors; `eslint` 0 problems; `next build` → static `out/` (776 KB).
- Browser check (live public API, free reads): MX 100 → 4 route cards (best USDC on Base → Bitso, about 1,976 MXN, would rank #1) and 5 bank cards; GT 100 → no route, reason shown, 3 banks; NG 1000 → market note, 6 routes, "2 routes not shown" (not enough exchange orders), 4 banks; IN 1000 → market note, 4 routes, 5 banks; DO 1000 → no route, 1 bank, "4 bank options not shown" (USD payout only). Phone size without overflow. Fixtures added: NG, IN, DO at 1000 (real ids replaced).
- Seen in the data (no change made): in NG the bank estimates show a positive cost (1.5–7 %) while direct quotes show −5 % to −8 %, because bank estimates use the official rate with an estimated markup. This is how the M4c method works.

**Next:** step 6c (history chart) after owner approval.

## 2026-12-17 — M6 step 6c: price history chart (owner approved)

- New `web/src/lib/history.ts` and `web/src/components/HistoryChart.tsx` (own SVG, no chart library). One line per provider for its **best current option** (the first result of that provider in `POST /v1/compare`), from `GET /v1/quotes/history` with `provider` and `variant`, `limit=200`, at most 2 pages: 2 requests per range. Range buttons 24 hours / 7 days. Lines break at gaps over 3 h. Points grouped by UTC hour (providers run at different minutes). Legend with method text, end labels with the last value, crosshair and tooltip on pointer and keyboard (arrow keys) with all series and the sender total, "Show as a table" with one row per hour, a note when stored data starts after the range start. The chart is hidden while a pay-in or pay-out filter is set.
- Colors: dataviz reference palette slots 1–2 (Wise blue, Western Union orange), validated with the skill's `validate_palette.js`: light and dark pass all checks; light orange is below 3:1 contrast on white → relief by end labels, legend and table view. Fixed slot per provider. `Number()` is used only for pixel positions; all shown values are API strings (axis tick labels are scale marks).
- Also: "the Philippines" / "the Dominican Republic" in sentences.
- Checks: `npm test` → **80 passed** (new: picks, points, gaps, hour groups, ticks, color slots, chart requests, legend, table, keyboard tooltip, 7-day request, second page, empty and error states, data start note); `tsc` 0 errors; `eslint` 0 problems; `next build` → static `out/` (844 KB).
- Browser check (live public API, free reads): US-MX 100 24 h → 2 lines, 24 hourly rows, tooltip "Wise 1,953.88 MXN for 100.00 USD; Western Union 1,948.00 MXN for 101.99 USD"; 7 days → data from 2026-12-16 only (production start), note shown; US-PH 200; phone 375 px (no end labels, legend kept, no overflow); light and dark.

**Next:** step 6d (chat) after owner approval; it needs a small paid check (about $0.005).

## 2026-12-17 — M6 step 6d: chat panel (owner approved, 3 paid questions)

- New: `web/src/lib/chat.ts` (history as plain text: only finished turns, answers cut to 8,000 characters, at most 20 user messages, oldest turns dropped until the body is under 60 KB; tool status and error text in plain words; example questions for the selected corridor and amount), `web/src/lib/selection.ts` (URL selection moved out of the dashboard; shared with the chat), `web/src/components/Chat.tsx` (example questions, tool status, streamed text, final `done.text`, fallback note, Stop, New chat, 20-question limit, Markdown with `react-markdown`, raw HTML skipped, images removed, links `rel="noopener noreferrer nofollow"`, a privacy note, a live region for screen readers), `AppShell.tsx` (chat on the right on wide screens; "Compare" / "Ask" tabs below 1000 px; both stay mounted). `web/scripts/fake-chat-server.py` + preview config `web-fake-chat` for free local chat tests.
- **Fault found and fixed:** the Next.js dev server gzips the proxied chat stream and holds it until the end (proof: `curl --compressed` through the dev proxy got all events after 5 s; without compression one per second). In the browser the first live answer came only at the end, and the second live question never showed (the agent log shows it finished in 8.45 s). Fix: `compress: false` in the dev config. After the fix the fake stream showed text piece by piece, also for a second question. Production is not affected: the build is static files, and the Railway edge does **not** compress `text/event-stream` (live check: no `content-encoding` on the chat response; it does gzip JSON).
- Live questions (owner approved), total **$0.0050**: (1) page via dev proxy, "cheapest way to send $200 to Mexico?" → answer in 9.5 s, $0.0018; (2) follow-up "And if my family needs cash pickup?" → agent got the history (`user_messages=2`), 8.45 s, $0.0015, not shown on the page (gzip fault above); (3) `curl --compressed` to the live API, "Is a stablecoin route cheaper than Wise for $200 to Mexico?" (request id `web.6d.q3`) → streamed, uncompressed, 7.68 s, $0.0017.
- The model often answers with Markdown tables; `react-markdown` alone showed them as raw `|` text (fixed below with `remark-gfm`).
- Checks: `npm test` → **92 passed** (new: history rules, example questions, streaming with tool status, follow-up history, raw HTML and images removed, errors and retry, fallback, Stop, New chat); `tsc` 0 errors; `eslint` 0 problems; `next build` → static `out/` (976 KB).

**Next:** see the remark-gfm entry below.

## 2026-12-17 — M6 step 6d: Markdown tables in the chat (owner approved)

- `npm install remark-gfm@4.0.1` (owner approved; 0 vulnerabilities). `Chat.tsx` uses it as a remark plugin; raw HTML is still skipped and images removed. Tables render inside a scroll box (`role="region"`, keyboard focusable), so wide tables do not break the chat layout.
- Checks: `npm test` → **93 passed** (new: table test); `tsc` 0 errors; `eslint` 0 problems; `next build` → static `out/` (904 KB). Fake stream in the browser: the table shows as a real table, no raw `|---|`. No paid calls.

**Next:** step 6e-1 (commit and push of `web/**` and docs; no deploy yet) after owner approval. Before 6e-2 (go-live): owner re-checks the Coinbase and bank fees.

## 2026-12-17 — M6 step 6e-1: commit and push (owner approved)

- Commit `4f43c7d` (59 files: `web/**`, `docs/m6-plan.md`, this log, `.claude/launch.json`); secret scan clean; no `.env`, `node_modules`, `out` or `.next` staged. Pushed at 23:38:01 UTC (18:38:01 Eastern).
- Railway: all 7 services `SKIPPED` at 23:38:04 UTC (`api`, `agent`, 4 ingestion services, `backup-reminx`). No deploy; `/readyz` ready. There is no `web` service yet.

**Next:** step 6e-2 (go-live) after owner approval: new Railway service `web` (Dockerfile: Node build → Caddy static files), Railway domain, `CORS_ORIGINS` on `api` (redeploys `api`), 3 live questions from the live page (about $0.005). Before it: the owner re-checks the Coinbase on-ramp fees and the bank fees. The Dockerfile and Caddyfile are not written yet.
- 2026-12-17 about 23:45 UTC (18:45 Eastern): the owner reports that the Coinbase on-ramp fees and the bank fees are re-checked ("Fees checked, go on"); no fee change reported, so no new migration.

## 2026-12-17 — M6 step 6e-2 part 1: Dockerfile commit and Railway service `web` (owner approved)

- Commit `d9f45db` (`web/Dockerfile`, `web/Caddyfile`, `web/.dockerignore`, this log); secret scan clean. Pushed at 23:43:41 UTC (18:43:41 Eastern). `api` and `agent` `SKIPPED`; `/readyz` 200.
- New Railway service `web` (`railway add --service web`, then `railway unlink --service --yes`). Variables: `NEXT_PUBLIC_API_URL=https://api-production-3e0814a7.up.railway.app`, `PORT=8080` (set with `--stdin --skip-deploys`). Settings by API: root `/web`, watch `/web/**`, health `/` (60 s), On Failure ×5, no sleep. The build uses `web/Dockerfile` (found by Railway in the root folder).
- Repo connected at 23:45:07 UTC. First deployment `8f61e54b` SUCCESS at 23:45:54 UTC (18:45 Eastern). Build log: only the known ESLint peer warnings.
- Railway domain `https://web-production-d45a6eaa.up.railway.app` (port 8080).
- Live checks (free): `/` 200 gzip, `<h1>Reminx`; CSP with `connect-src 'self' https://api-production-3e0814a7.up.railway.app`; HSTS, `nosniff`, `X-Frame-Options DENY`, Referrer-Policy and Permissions-Policy present; pages `no-cache`, `/_next/static/*` `immutable`; unknown path 404. The API URL is in the built JS.
- CORS: the API sends no `Access-Control-Allow-Origin` for the web origin yet (`CORS_ORIGINS` empty), so the live page cannot load data yet.

**Next:** part 2 after owner approval: `CORS_ORIGINS=https://web-production-d45a6eaa.up.railway.app` on `api` (redeploys `api`), then live checks and 3 paid questions from the live page (about $0.005).

## 2026-12-17 — M6 step 6e-2 part 2: CORS on `api` and live checks (owner approved)

- `CORS_ORIGINS=https://web-production-d45a6eaa.up.railway.app` set on `api` with `--stdin` at 23:47:11 UTC (18:47 Eastern). Deployment `ad296f9b` SUCCESS 23:47 UTC; `/readyz` 200.
- CORS checks: GET from the web origin → `Access-Control-Allow-Origin` = web origin, `Expose-Headers: X-Request-Id, Retry-After`, `Vary: Origin`. Preflight `POST /v1/agent/chat` from the web origin → 204, methods GET/HEAD/POST, headers Content-Type/X-Request-Id, max-age 600. Other origin → no CORS header (GET 200 without header; preflight 405).
- The in-app browser cannot open outside sites, so the live check used curl with the same requests and the web `Origin` header.
- 3 paid questions (`web.6e2.q1`–`q3`, Haiku 5.5): all HTTP 200 with the CORS header, first byte under 0.1 s, 5.6–10.9 s total, outcome `answer`. Costs $0.001842 + $0.001863 + $0.000717 = **$0.0044** (estimate $0.005). q3 was a follow-up with history (`user_messages=2`). q1 numbers (Wise, 500 USD → 9,875.43 MXN, fee 4.34 USD) match `POST /v1/compare`. Agent `budget_spent_usd` = 0.009852 of 0.50.
- One public chat request not from us at 23:38:23 UTC (`get_data_status` only, $0.000475).

**M6 status:** the frontend is live at `https://web-production-d45a6eaa.up.railway.app`. Open: commit of these log entries (owner approval).

## 2026-12-18 — Partial runs count as new data; data-status issues (owner approved)

- Trigger: the `ingest-fx` cron (Railpack build, start command `node src/cli.ts collect --job fx --live`, no change) ran at 21:07 and 22:11 UTC as **partial**: run `d3647035-8ae9-4d5c-969f-9f7747978398` → 19 requests, 28 stored, 0 rejected, 1 error. The error is a warning, not a failed task: `quidax_tickers: no usdcusdt buy price; USDC-NGN not derived`. Live check of `app.quidax.io/api/v1/markets/tickers` (HTTP 200): `usdcusdt` buy 0.0, sell 0.0, vol 0.0 (empty book; `last` 1.0003 is an old trade). Quidax has no `usdcngn` market. The adapter works as designed; no ingestion change.
- `--record` is not for the cron: it saves raw responses as test fixtures; a `--live` run already writes to the database.
- Finding: the compare and routes queries already use the newest row per provider, whatever the run status, so partial runs reached the dashboard. But `/v1/data-status` counted only `success` runs (see the M3 entry: "a job that is always partial shows as stale"). With the Quidax book empty, every fx run would be partial, and after 2 h the badge would call all exchange prices old.
- Owner decision: one source that does not report must not stop the update of the others; show a warning for the sources that did not report.
- Commit `f904aa3` (13 files), pushed at about 22:40 UTC (17:40 Eastern):
  - API: `/v1/data-status` adds `last_data_at` (newest live run with status `success` or `partial`); `stale` uses it (a `failed` run still does not count). Adds `issues` `[{provider, message}]`: errors of the newest finished run, provider display name, no duplicates, at most 10 per job; `null` when `ingestion_errors` cannot be read (the endpoint still answers). `last_success_at` is kept. `openapi.yaml` and `backend/README.md` updated.
  - Web: the badge uses `last_data_at` (falls back to `last_success_at` for an older API); yellow with "Some sources did not report in the last update: … Data from the other sources is up to date." and a list of messages; the red "some quotes are old" only when no data came in for 2 h.
  - Agent: `get_data_status` passes `last_data_at` and `issues` (messages cut to 200 characters, at most 10).
- GRANT (owner approved, "Run it for me"): one tunnel use, about 22:40 to 22:41 UTC (17:40 to 17:41 Eastern). In one transaction on `reminx`: `GRANT SELECT ON ingestion_errors TO reminx_api`, committed 22:40:52 UTC. Before: no SELECT. After: SELECT yes; INSERT, UPDATE, DELETE no. As `reminx_api` (`SET LOCAL ROLE`, read-only transaction): the 2 Quidax error rows of the fx runs are readable. Tunnel stopped by task ID; password file deleted.
- **Fault found in the live check and fixed:** `success` runs also have `ingestion_errors` rows (expected rejections: Wise "above our limit of 2,000 USD", "smallest amount a recipient can get", Western Union "RECEIVE AMOUNT NOT WITHIN LIMIT"). They showed as issues for Wise and Western Union, so the badge would stay yellow. Commit `2ba3f2f`: issues come only from a newest finished run that is `partial` or `failed`. Pushed at about 22:42 UTC.
- Checks: Go `go test ./...` all pass (new cases: partial run counts as data, failed run does not, issues from the newest finished run, duplicates removed, success-run rejections not shown, issues `null` when unreadable); web `npm test` → **96 passed**, `tsc` 0 errors, `eslint` 0 problems; agent `pytest` → **136 passed** (ruff not installed, not run).
- Live `/v1/data-status` at 22:42:54 UTC: `fx` partial, not stale, issues [Quidax]; `network-fees`, `remittance:western_union`, `remittance:wise` success, not stale, no issues.
- Not checked: the dashboard page in a browser (API response only; the badge text is covered by tests), and the Railway deploy status of `web` and `agent` after the pushes.
- The Quidax warning stays while its USDC/USDT book is empty, and goes away by itself at the first fx run with a buy price there.

## 2026-12-19 — Stablecoin route history endpoint and UI redesign (owner approved)

- Commit `e1f1026` (backend, web, `docs/ui-redesign/`); secret scan clean. Pushed at 03:38:57 UTC (22:38 Eastern on 2026-12-18).
  - API: `GET /v1/routes/history?corridor=&amount=&from=&to=` replays the route engine for each UTC hour (last observation in the hour, partial hours included) from stored live bids, gas fees and reference rates. Default range: last 24 h; at most 7 days. Each point has `route_id`, `as_of`, `recipient_amount`, `sender_total`; chain alternatives keep their own `route_id`. Stablecoin bids are not carried forward across hours with no data. `openapi.yaml` and `backend/README.md` updated.
  - The history is calculated at request time, so it updates each hour with the existing ingestion crons. No new schedule, service or table. No GRANT: the endpoint reads only tables that `reminx_api` already reads for routes.
  - Web: route history in the chart, redesigned dashboard, quote table, chat and controls; appearance picker, corridor map and logo mark. `REMINX_HISTORY_PROXY` is a dev-server option only.
- Checks before the push: Go `go vet` and `go test ./...` all pass; web `npm test` → **102 passed**, `eslint` 0 problems, `next build` OK.
- Deployments: `api` `416c74e7` SUCCESS and `web` `aff1ecce` SUCCESS at 03:39 UTC (22:39 Eastern). Other services not rebuilt; no cron run started.
- Live checks (free): `/readyz` 200. `/v1/routes/history` US-MX amount 100 → MXN, 240 points over 24 hours, newest point in the current hour; US-IN → INR, 96 points over 24 hours. CORS header for the web origin; none for another origin. Range over 7 days → 400. Web `/` 200; the live JS calls `/v1/routes/history`.
- Not checked: the live page in a browser (curl only). No paid chat calls.

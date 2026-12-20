# M4b plan: stablecoin routes

Status: approved by the owner (2026-12-16). Revised the same day after the step 1 source review and a read of the Money Map cost engine (owner approved the revision): the on-ramp is Coinbase retail with static fees, and the only live price that is new is ETH/USD from an approved exchange. See section 10.

## 1. Goal

Add estimated multi-leg stablecoin routes to the comparison (design §9). A route sends USD to a recipient in local currency in three legs:

```text
USD ──(1) on-ramp──▶ USDC/USDT ──(2) transfer on a chain──▶ USDC/USDT ──(3) off-ramp──▶ local currency
```

Each route result shows the same values as a direct quote (B, R, effective rate R / B, implied cost against the same reference rate F), a breakdown per leg, and the evidence IDs of each leg. The engine ranks routes next to the M4a direct quotes.

Limits (design §1, §9):
- Routes are **estimates**, labelled `estimated: true`. They are not executable prices. No execution, no wallets, no custody.
- No AI in the math. Exact decimals (`math/big`), as in M4a.

## 2. Data that exists now

| Leg | Table | What it has | Gaps |
|---|---|---|---|
| (3) off-ramp | `exchange_bids` | Hourly best bid (local currency per 1 USDC/USDT), total visible bid depth, provider time. 8 exchanges, 8 currencies: MXN, ARS (Bitso), BRL (Mercado Bitcoin), INR (CoinDCX), PHP (Coins.ph Pro), IDR (Indodax), TRY (BtcTurk), NGN (Luno, Quidax). | No DOP, no GTQ (no exchange). No trading fee, no fiat withdrawal fee. Quidax has no depth. Best bid only: no price for a large order (slippage). |
| (2) transfer | `network_fee_observations` | Hourly cost of one token transfer per chain, in **native units** (ETH, POL, SOL, TRX). Chains: Ethereum, Base, Polygon, Arbitrum, Solana, Tron (Bitcoin is not a stablecoin chain). | **No USD price** of ETH (no CoinGecko). No Coinbase send-fee model. No data on which chains each exchange accepts. |
| (1) on-ramp | — | Nothing. | No Coinbase on-ramp fees (ACH, card) or spread. |
| Reference | `fx_reference_rates` | F for USD → local currency (same as M4a). | — |

Coverage result: routes are possible for **8 of 10 corridors**. US-DO and US-GT get no routes (reason `no_offramp`).

## 3. Missing data and source choices

### 3.1 On-ramp (USD → USDC/USDT): Coinbase retail, static fees

A US sender buys the stablecoin in the Coinbase app. The real cost is the Coinbase fee and spread, not an exchange order-book price. Money Map `crypto.json` has these values, seen by the owner in the Coinbase app (Jun 2026, Boston):

| Asset | ACH | Debit card |
|---|---|---|
| USDC | 0 % fee, price $1.0000 | 2.44 % fee, price $1.0000 |
| USDT | 1.84 % fee + 1.00 % spread | 4.19 % fee + 1.00 % spread |

These go to `ramp_fees` with source and `checked_on`. No new live source. Only the owner can check them again (the app needs an account).

### 3.2 Transfer cost: the Coinbase send fee

The sender pays what Coinbase bills, not the raw gas. Money Map `chain-support.json` → `sendFees` (observed 2026-10-05):

| Asset, chain | Coinbase charge | Live data needed |
|---|---|---|
| USDC on Base, Solana, Polygon, Arbitrum and other chains | Free | None |
| USDT on Polygon | $0.02 flat | None |
| USDT on Ethereum | protocol gas × 1.33 | Ethereum gas (`network_fee_observations`) **and ETH/USD** |

Coinbase does not send USDT on Tron. A chain without a model falls back to the raw gas, with the flag `fee_model_unknown`.

### 3.3 ETH/USD without CoinGecko or a new provider

ETH/USD = Mercado Bitcoin **ETH-BRL** best bid ÷ interbank USD→BRL (`fx_reference_rates`). Mercado Bitcoin is already approved and in the `fx` job. Cost: 1 more request per hour. The row goes to `exchange_bids` (the `asset` check gets `ETH`). The engine labels the value `derived`. The error is small: the BRL stablecoin bid was within 0.5 % of interbank in M1, and the gas is a small part of the route.

### 3.4 Other static data

From Money Map, reuse permitted (ADR 0002):
- `chain-support.json`: chains that Coinbase can send and chains that each of the 8 off-ramps accepts, per asset, with source and date. A route is possible only on a chain in both lists. → table `ramp_chains`.
- `corridor-overrides.json`: off-ramp trading fees, fiat withdrawal fees, minimums, special cases (CoinDCX 0.5 % + 18 % GST + 1 % TDS; Coins.ph ₱5 per ₱50,000 InstaPay cash-out; minimums ₹100, Rp100,000, ₦1,500; Quidax USDC → USDT → NGN = two trades). → table `ramp_fees`.

Each row has a `source_url` and a `checked_on` date. The response shows `checked_on`. An unknown fee is `null`, and the route gets the flag `fee_unknown` (not a silent zero). Special cases are data rows, not code branches.

## 4. Route math

Inputs per route: funding method (ACH or card), asset (USDC or USDT), chain, off-ramp exchange. B = sender budget in USD.

| Step | Formula | Source |
|---|---|---|
| (1) Coinbase fee | `fee1 = B × pct1` | `ramp_fees` |
| (1) Stablecoin bought | `Q1 = (B − fee1) / price1`, with `price1 = 1.0000 × (1 + spread1)` | `ramp_fees` |
| (2) Send fee (USD) | free, flat, or `gas_native × ETH_USD × markup` | `ramp_fees`; `network_fee_observations`; ETH/USD (3.3) |
| (2) Stablecoin after transfer | `Q2 = Q1 − send_fee_usd / 1.0000` | — |
| (3) Local currency sold | `L = Q2 × best_bid × (1 − trade3)` | `exchange_bids`, `ramp_fees` |
| (3) Recipient gets | `R = L − fiat_wd_fee` | `ramp_fees` |

Then the M4a formulas, unchanged: effective rate = R / B, benchmark = B × F, implied cost % = 100 × (1 − R / (B × F)).

Rules (design §9):
- Each leg uses the output of the leg before it. Each fixed fee counts once.
- Exclude a route (with a reason, in `excluded`): `no_offramp`, `chain_not_supported` (the off-ramp does not accept the asset on that chain), `missing_leg_data`, `stale_leg` (a leg is older than 2 h), `insufficient_liquidity` (Q2 > bid depth), `below_minimum` (Q2 ≤ 0 or below an exchange minimum), `no_reference_rate`.
- Flags: `estimated` (always), `fee_unknown`, `fee_model_unknown`, `fees_checked_on` (date of the oldest static fee), `depth_unknown` (Quidax), `top_of_book` (best bid used; a large order can get a worse price), `parallel_market` (ARS, INR, NGN: the local crypto price is above the official rate; see the M1 step 6 log), plus the M4a flags.
- Choose for each (asset, off-ramp exchange) the cheapest chain, and show the other chains under `alternatives`. This keeps the list short.

Worked example (illustrative only, not real data): B = 100 USD, USDC by ACH (fee1 = 0, price1 = 1.0000) → Q1 = 100 USDC. Base send fee free → Q2 = 100. Best bid 18.50 MXN, trade3 = 0.5 % → L = 1,840.75 MXN. Golden values in the tests will be computed in Python, not with the engine (same as M4a).

## 5. API

Extend `POST /v1/compare` with one new optional field `include_routes` (default `false` in M4b, so M4a clients see no change). When `true`, the response gets a new list `routes` (same value names as `results`, plus `legs[]` with each leg's input, output, fees and evidence ID). Direct quotes and routes are ranked separately, and each route also shows the rank it would have among the direct results.

The `reminx_api` role needs `SELECT` on `exchange_bids`, `network_fee_observations`, `onramp_fees`, `send_fees`, `offramp_fees`, `ramp_chains` (**production write, ask first**).

## 6. Files

```text
docs/source-register.md                       # ETH-BRL market, static fee sources, Kraken/Coinbase review
database/migrations/0005_routes.sql           # onramp_fees, send_fees, offramp_fees, ramp_chains + seed rows; exchange_bids.asset allows ETH
ingestion/src/adapters/exchanges/markets.ts   # one more market: Mercado Bitcoin ETH-BRL
backend/internal/engine/routes.go             # pure route math, golden tests
backend/internal/store/routes.go              # leg queries
backend/internal/httpapi/, backend/openapi.yaml, backend/README.md, docs/implementation-log.md
```

## 7. Steps (I show the evidence after each one)

1. **Source review:** done offline (section 10). Remaining: one recorded live call to Mercado Bitcoin `ETH-BRL/orderbook` for a fixture (**needs approval**: live call, 1 request).
2. **Static fee data:** read Money Map `corridor-overrides.json` and `chain-support.json`; write the seed rows with source and date. Show the table to the owner.
3. **Migration 0005 and the ingestion adapter** (offline, PGlite tests, synthetic and recorded fixtures).
4. **Apply 0005 to `reminx_dev`, then to `reminx`, and deploy the `fx` job change** (**needs approval**: production write, push redeploys the ingestion services).
5. **Route engine** (`internal/engine`, offline golden tests): no fee, fixed and percentage fees, gas conversion, missing leg, stale leg, insufficient depth, unsupported chain, below minimum, parallel-market flag.
6. **Store queries and `include_routes`** in `POST /v1/compare` (local temporary database tests, OpenAPI).
7. **Demo on production data** through the tunnel (**needs approval**: tunnel), then `GRANT SELECT` (**needs approval**), commit, push and deploy (**needs approval**), live check.

## 8. Questions for the owner

| # | Question | My recommendation |
|---|---|---|
| Q1 | On-ramp: Coinbase retail fees as static data (3.1)? | Yes (approved in the revision) |
| Q2 | Only ETH/USD is needed (3.2); get it from Mercado Bitcoin ETH-BRL ÷ interbank BRL (3.3)? | Yes (approved in the revision) |
| Q3 | New live provider? | None (approved in the revision) |
| Q4 | Static fees and chain support from the Money Map files, with source and date per row, `null` when not known? | Yes |
| Q5 | Use best bid with a depth check and a `top_of_book` flag (simple), and not a full order-book walk for large amounts (needs new stored data)? | Yes for M4b; order-book walk later if needed |
| Q6 | Routes in `POST /v1/compare` behind `include_routes` (default off), not a new endpoint? | Yes |
| Q7 | Only the cheapest chain per asset and off-ramp in the main list, other chains under `alternatives`? | Yes |

## 9. Cost and access

- Steps 2, 3, 5, 6: no cost, no production access, no live calls.
- New hourly requests after step 4: 1 per hour to Mercado Bitcoin (already approved), inside the `fx` job. No new provider, no new Railway service. Database growth: 1 row per hour.
- Steps 1 (live call), 4, 7 need approval as stated. No commit without approval.

## 10. Step 1 source review (2026-12-16, docs and Money Map only, no API calls)

| Source | Finding | Decision |
|---|---|---|
| Kraken public API | Keyless order book and ticker; about 1 request per second per IP. Global Terms §9 (read from a summary, not verbatim) appear to forbid bots, scripts, data extraction and commercial use of "Our Content", with no exception for the API. Pairs not confirmed from the docs. | Not used. |
| Coinbase Exchange public API | Keyless book and ticker; 10 requests per second per IP. Use is under the "Market Data Terms of Use" (`coinbase.com/legal/market_data`), which gave HTTP 403 to the fetch tool. | Not used. The owner can read the terms in a browser if a live Coinbase source is wanted later. |
| Money Map cost engine | On-ramp = Coinbase retail fees (static, owner observed); network fee = Coinbase send-fee model; chain support and off-ramp fees as dated JSON. Floats, fee % of the sent amount (not chained legs), special cases in code, CoinGecko off-ramp price. | Reuse the data and the rules (depth ≥ amount, ±20 % sanity, signed premium, unavailable reasons). Do not copy the math. |

Note (step 3): the planned `ramp_fees` table is three narrow tables (`onramp_fees`, `send_fees`, `offramp_fees`), one per leg, so that each column has one meaning and no column is empty for most rows.

Note (step 5): `internal/engine/routes.go` follows section 4 with these details:
- The off-ramp leg uses the formula in the `offramp_fees` comment: trade fee per trade (`trade_count`), extra taxes, one withdrawal fee per `withdrawal_max_each` (rounded up), stamp duty when the sold amount reaches `stamp_duty_from`. `min_withdrawal` is checked against the sold amount.
- A route group is funding method + asset + off-ramp (ACH and card are different sender choices). The cheapest chain is the result; the others are `alternatives`.
- A missing send rule uses the raw gas with `fee_model_unknown`, only on ETH-native chains (Ethereum, Base, Arbitrum); other chains have no USD price, so the route is excluded with `missing_leg_data`. A missing off-ramp fee row gives the flag `fee_unknown` (fees counted as 0).
- `fees_checked_on` is a field (the oldest known date of the fee rows used). A fee row without a date adds the flag `fee_date_unknown` (Bitso MXN).
- `PlaceAmongDirect` gives each route the rank it would have among the direct results; a route comes after a direct result with the same rate.

Note (step 6): `routes` in the response is an object: `results`, `excluded`, `no_route_reason` (for example `no_offramp` for US-GT and US-DO), `notes`. Without `include_routes` the field is not sent. With `include_routes`, the API reads the corridor currencies itself, so routes come back even when no direct quote exists. Until the step 7 GRANT, `include_routes: true` on production gives a 500 (the `reminx_api` role cannot read the new tables); the default request does not change. So step 7 does the GRANT before the push.

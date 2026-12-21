# Source register

Last review: 2026-12-15. Decision: ADR 0002 (the owner approved all Money Map sources).

Status values:
- **approved**: the owner approved the source.
- **pending**: not yet approved.
- **unsupported**: no access.

No source has been called by Reminx yet. The request counts below are for one hourly run.

## Remittance quotes (job: `remittance`, every hour)

| # | Source | Endpoint | Type | Data | Requests per run | Status |
|---|---|---|---|---|---|---|
| 1 | Wise quotes | `POST https://wise.com/gateway/v3/quotes/` | Website endpoint, no key | All pay-in/pay-out options: `sourceAmount`, `targetAmount`, `rate`, `fee.{transferwise,payIn,discount,total}`, `estimatedDelivery`, `disabled` | 10 corridors × 9 amounts = 90 | approved |
| 2 | Wise comparisons (ACH rail) | `GET https://wise.com/gateway/v4/comparisons` | Website endpoint, no key | One quote per pay-in: `fee`, `rate`, `receivedAmount`, `deliveryEstimation` | 2 per corridor × amount = 180 | approved |
| 3 | Western Union price catalog | `POST https://www.westernunion.com/wuconnect/prices/catalog` | Website endpoint, no key | Per payout service and fund-in: `fx_rate`, `send_amount`, `receive_amount`, `gross_fee`, `gross_amount`, speeds | 90 | approved |
| 4 | Wise documented quote API | `POST https://api.wise.com/2026Q4/quotes` | Documented API, no key | Same as source 1 | 0 (backup only) | approved, standby |

## Reference FX (job: `fx`, every hour)

| # | Source | Endpoint | Data | Requests | Status |
|---|---|---|---|---|---|
| 5 | exchangerate.fun (primary) | `https://api.exchangerate.fun/latest?base=USD` | USD→all, `timestamp` | 1 | approved |
| 6 | open.er-api.com (fallback, updates daily) | `https://open.er-api.com/v6/latest/USD` | USD→all, `time_last_update_unix` | 0–1 | approved |

## Stablecoin bids (job: `fx`, every hour)

| # | Exchange | Market | Endpoint | Status |
|---|---|---|---|---|
| 7a | Bitso | USDC/USDT → MXN, ARS | `api.bitso.com/v3/order_book` | approved |
| 7b | Mercado Bitcoin | → BRL | `api.mercadobitcoin.net/api/v4/{pair}/orderbook` | approved |
| 7c | CoinDCX | → INR | `api.coindcx.com/market_data/orderbook` | approved |
| 7d | Coins.ph Pro | → PHP | `api.pro.coins.ph/openapi/quote/v1/depth` | approved |
| 7e | Indodax | → IDR | `indodax.com/api/depth/{pair}` | approved |
| 7f | BtcTurk | → TRY | `api.btcturk.com/api/v2/orderbook` | approved |
| 7g | Luno, Quidax | (in the code; corridor use to confirm) | `api.luno.com/api/1/orderbook_top`, `app.quidax.io/api/v1/markets/usdtngn/depth?limit=100` | approved |
| 7h | Mercado Bitcoin | ETH → BRL (for ETH/USD = ETH-BRL bid ÷ interbank BRL; M4b) | `api.mercadobitcoin.net/api/v4/ETH-BRL/orderbook` | approved exchange; one recorded call 2026-12-16 21:07 UTC; in the code (M4b step 3), hourly after deploy (step 4) |

About 14–16 requests per run (2 assets × 7 markets). Data: best bid, bid depth, timestamp.

## Network fees (job: `network-fees`, every hour)

| # | Source | Endpoint | Status |
|---|---|---|---|
| 8 | EVM RPCs (Ethereum, Base, Polygon, Arbitrum) | `*-rpc.publicnode.com` | approved |
| 9 | Solana RPC | `api.mainnet-beta.solana.com` | approved |
| 10 | Tron | `api.trongrid.io` | approved |
| 11 | Bitcoin fees | `mempool.space/api/v1/fees/recommended` | approved |
| 12 | ~~CoinGecko~~ | — | **removed** (owner decision, 2026-12-16). Exchange prices come from the order books (job `fx`). Network fees are stored in native units only; no USD conversion in M1. |

## Static reference data (hand-maintained in Money Map)

| # | File | Content | Plan |
|---|---|---|---|
| 13 | `corridor-overrides.json` | World Bank prices, off-ramp trading and withdrawal fees, minimums | Off-ramp fees → `offramp_fees` (migration 0005) |
| 14 | `chain-support.json` | Which chains Coinbase sends and each off-ramp accepts; Coinbase send-fee model | → `ramp_chains`, `send_fees` (migration 0005) |
| 15 | `traditional.json`, `crypto.json`, `remittance.json`, `digital_wallets.json` | Method catalogs; `crypto.json` has the Coinbase on-ramp fees (owner observed, Jun 2026) | Coinbase fees → `onramp_fees` (migration 0005) |

## Reviewed, not used (M4b step 1, 2026-12-16)

| Source | Reason |
|---|---|
| Kraken public API (`api.kraken.com/0/public/Depth`, `Ticker`) | Global Terms §9 appear to forbid bots, scripts and data extraction from "Our Content" and commercial use; no API exception found (read from a summary). |
| Coinbase Exchange public API (`/products/{id}/book`, `/ticker`) | Use is under the Market Data Terms of Use, which could not be read (HTTP 403). The owner may read them in a browser later. |

## Unsupported
- Remitly: partner agreement only. No source in Money Map.

## Known source behavior (from Money Map)
- Wise v3 `BANK_TRANSFER` is the **wire** fee. ACH (`DIRECT_DEBIT`) comes only from v4 comparisons.
- Use v4 ACH only if v4 `BANK_TRANSFER` agrees with the v3 wire fee. v4 silently sends a default price for pay-in values it does not know.
- Wise: `targetAmount ≈ (sourceAmount − fee.total) × rate`. The fee is inside the sent amount.
- WU needs a US sender state (Money Map uses `MA`). `response_status.status`: 0 = OK, 1 = some options filtered, >1 = error.
- exchangerate.fun sometimes sends HTTP 403. Use the fallback. Do not spoof the user-agent.

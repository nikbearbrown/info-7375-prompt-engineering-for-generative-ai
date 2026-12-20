# M4b static data: seed rows for review (step 2)

Status: approved by the owner (2026-12-16), with the recommended answers to E1–E7. Step 3 turns these tables into `database/migrations/0005_routes.sql`.

Source: Money Map (`github.com/mit-dci/payments-dashboard`, commit `6f0a515`, files `public/data/crypto.json`, `corridor-overrides.json`, `chain-support.json`). Reuse permitted (ADR 0002). I copied the values and their sources. I did not check them again on the provider sites. Each row keeps a `checked_on` date, and the API shows it.

## A. On-ramp: Coinbase retail (`ramp_fees`, leg 1)

| Asset | Funding | Fee % | Spread % | Price per coin | Checked | Source |
|---|---|---|---|---|---|---|
| USDC | ACH | 0 | 0 | 1.0000 USD | 2026-06 | Coinbase Simple Trade preview, owner observed (Boston) |
| USDC | Debit card | 2.44 | 0 | 1.0000 USD | 2026-06 | same, verified for $100–$1,000 |
| USDT | ACH | 1.84 | 1.00 | 1.0000 × 1.01 | 2026-06 | same, on a $200 buy |
| USDT | Debit card | 4.19 | 1.00 | 1.0000 × 1.01 | 2026-06 | same, on a $200 buy |

## B. Transfer: Coinbase send fee (`ramp_fees`, leg 2)

Only the 6 chains that Reminx measures (`network_fee_observations`) are used. Every route below has at least one of them.

| Asset | Chain | Rule | Live data | Checked | Basis |
|---|---|---|---|---|---|
| USDC | Base, Polygon, Arbitrum, Solana | free | none | 2026-10-05 | Coinbase network picker: "Free" |
| USDC | Ethereum | protocol gas × 1.00 | Ethereum gas + ETH/USD | 2026-10-05 | one observation: $0.333 when raw gas was about $0.346 |
| USDT | Polygon | $0.02 flat | none | 2026-10-05 | send review, $9 send |
| USDT | Ethereum | protocol gas × 1.33 | Ethereum gas + ETH/USD | 2026-10-05 | send review: $0.46 when raw gas was $0.346 |
| USDT | Tron | not possible | — | 2026-10-05 | Coinbase does not send USDT on Tron |

## C. Off-ramp fees (`ramp_fees`, leg 3)

"Trade %" is the taker fee (a market sell). "Other %" is tax or extra cost on the sale. Fixed fees are in the local currency.

| Exchange | Currency | Trade % | Other % | Fiat withdrawal | Minimum | Checked | Source |
|---|---|---|---|---|---|---|---|
| Bitso | MXN | 0.78 | 0 | 0 (SPEI) | — | **unknown** | bitso.com/fees/transactions |
| Bitso | ARS | 0.60 | 0 | 0 (CBU/CVU) | — | 2026-10-01 | bitso.com/ar/fees |
| Mercado Bitcoin | BRL | 0.70 | 0 | 0 (PIX) | — | 2026-10-01 | mercadobitcoin.com.br "Conta, taxas e limites" |
| Coins.ph Pro | PHP | 0.15 | 0 | ₱5 per InstaPay cash-out, max ₱50,000 each | — | 2026-09-29 | support.coins.ph 11620285112217, 201919230 |
| Indodax | IDR | 0.20 | 0.21 PPh + 0.00555 CFX | Rp 10,000 (+Rp 1,000 SMS OTP) | Rp 100,000 | 2026-10-01 | help.indodax.com 4416646599705, 35434337431577 |
| CoinDCX | INR | 0.50 | 0.09 GST (18 % of the fee) + 1.00 TDS | 0 | ₹100 | **2026-03-03** (Wayback) | coindcx.com/vip, api.coindcx.com/api/v1/currencies |
| BtcTurk | TRY | 0.24 | 0 | 0 (FAST/EFT) | — | 2026-10-01 | kripto.btcturk.com/yardim/komisyonlar |
| Luno | NGN | 0.10 | 0 | ₦537.50 (₦500 + 7.5 % VAT) | ₦1,500 | 2026-09-29 | guide.luno.com 14962563616157 |
| Quidax | NGN | 0.10 (USDT only, one trade) | 0 | ₦200, + ₦50 stamp duty at ₦10,000 or more | — | 2026-10-02 | support.quidax.io 360016166012 |

## D. Chains per route (`ramp_chains`)

A chain is listed only if Coinbase can send the asset on it **and** the off-ramp accepts it. Limited to the 6 measured chains.

| Off-ramp | Corridors | USDC chains | USDT chains | Checked |
|---|---|---|---|---|
| Bitso | US-MX, US-AR | Ethereum, Solana, Base | Ethereum, Polygon | 2026-08-14 |
| Mercado Bitcoin | US-BR | Ethereum, Polygon, Solana | Ethereum, Polygon | 2026-10-01 |
| Coins.ph Pro | US-PH | Ethereum, Polygon, Arbitrum, Solana, Base | Ethereum, Polygon | 2026-08-14 |
| Indodax | US-ID | Ethereum, Polygon, Base, Solana | Ethereum, Polygon | 2026-10-01 |
| CoinDCX | US-IN | Ethereum | Ethereum | 2026-10-01 |
| BtcTurk | US-TR | Ethereum, Solana | Ethereum | 2026-10-01 |
| Luno | US-NG | Ethereum | Ethereum | 2026-10-01 |
| Quidax | US-NG | No direct USDC market | Polygon (from `crypto.json`) | 2026-10-05 (medium confidence) |

Effect: USDC is free to send for every off-ramp except CoinDCX (US-IN) and Luno (US-NG), which take only Ethereum. Luno is the only US-NG off-ramp for USDC. Quidax supplies direct USDT/NGN bids and visible depth. USDT costs $0.02 (Polygon) where the off-ramp accepts Polygon. USDT pays Ethereum gas in US-IN, US-TR and Luno (US-NG).

## E. Points for the owner

| # | Point | My recommendation |
|---|---|---|
| E1 | Coinbase fees are from Jun 2026. Coinbase send fees are from 2026-10-05. Only you can check them again (the app needs an account). | Use them now, with their dates. Check them again before M6 (frontend). |
| E2 | Bitso MXN fee has no check date. CoinDCX fee is from a Wayback copy of 2026-03-03. | Use them, with `checked_on` = null (MXN) and 2026-03-03 (INR). The route gets the flag `fee_unknown_date` or an old date. |
| E3 | `crypto.json` also gives USDT a "send fee" of 0.01 % (max $20) without a source. | Leave it out (no source). |
| E4 | Luno shows ₦300 in its table and ₦500 in its text. | Use ₦500 + VAT (the higher value). |
| E5 | Money Map marks Luno USDC as "not available" (thin book), and uses Quidax for USDC. | Check Luno depth on each request. Quidax USDC cross rates were retired on 2026-12-20. Historical fee and chain rows remain in the database. |
| E6 | Brazil: a central bank rule (Res. BCB 589) can stop banks from serving exchanges that are not authorized, from 2026-11-06. PIX access for Mercado Bitcoin is not checked after that date. | Keep the route, with a note. Check it before M6. |
| E7 | US-GT and US-DO: no off-ramp. Money Map shows a "recipient holds USDC" route there. | No route (reason `no_offramp`). A "hold USDC" result is not comparable with a local-currency amount. |

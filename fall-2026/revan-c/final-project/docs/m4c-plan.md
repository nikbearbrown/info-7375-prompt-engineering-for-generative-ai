# M4c plan: bank fee schedules (Money Map method)

Status: **approved by the owner (2026-12-17)** with the 3 recommended answers in section 8. Owner request: use the same bank method as the Money Map dashboard. Source: Money Map `public/data/traditional.json` and `src/utils/costCalculator.ts` (approved under ADR 0002, source register #15). M5 waits until M4c is done.

## 1. Goal

Add estimated bank transfer costs to `POST /v1/compare`, so a user sees "your bank would cost about X" next to Wise, Western Union and the stablecoin routes.

- No new provider calls. The bank fees are static, from the published fee schedules that Money Map collected.
- The estimate changes every hour because the reference rate F is live (`fx_reference_rates`).
- Bank results are **estimates** (`estimated: true`), like routes. They are not quotes from the bank.
- Exact decimals in Go (`math/big`), as in M4a and M4b. No AI in the math.

## 2. The Money Map method (copied exactly)

For each bank entry, amount A in USD (A = B, the sender total):

| Part | Money Map rule |
|---|---|
| Send fee | `sendFeeUSD`: min, value (typical), max. When it has `tiers`, take the first tier with A ≤ `maxAmount`, else the last tier |
| Receive fee | `receiveFeeUSD`: min, value, max (charged by the receiving bank, in USD) |
| SWIFT fee | `swiftFeeUSD`: min, value, max, when present |
| FX spread | A × `fxSpreadPercent` / 100, for min, value and max |
| Total cost (USD) | send + receive + SWIFT + spread, for each of min, typical, max |
| Net received (USD) | min = A − cost max; typical = A − cost typical; max = A − cost min |
| Local amount | net received × mid-market rate F |
| Not available | A > `maxAmountUSD` ("caps transfers at"), A < `minAmountUSD` ("minimum"), or net received ≤ 0 ("fees more than the amount sent") |

In Reminx terms: R = (B − cost) × F. Then the M4a metrics hold: effective_rate = R / B, and implied_cost_pct = 100 × cost / B. The typical value ranks the result; min and max show the range.

## 3. Data

40 corridor entries (the 4 generic entries are not used: domestic wire, generic international wire, ACH, Zelle):

| Corridor | Entries | Banks |
|---|---|---|
| US-MX | 5 | Bank of America wire, Chase wire, Wells Fargo wire, Wells Fargo ExpressSend, Citi |
| US-IN, US-PH | 5 each | same as US-MX |
| US-DO | 5 | Bank of America, Chase, Wells Fargo wire, Wells Fargo ExpressSend, Citi |
| US-AR, US-ID, US-NG | 4 each | Bank of America, Chase, Wells Fargo wire, Citi |
| US-BR | 3 | Bank of America, Wells Fargo wire, Citi |
| US-GT | 3 | Wells Fargo wire, Wells Fargo ExpressSend, Citi |
| US-TR | 2 | Wells Fargo wire, Citi |

Special cases:
- **Tiers:** 5 Chase entries (MX, ID, AR, IN, PH): send fee $5 up to $4,999, $0 from $5,000.
- **SWIFT:** 1 entry (Bank of America to India): $10–$25, typical $15.
- **Limits:** 5 Wells Fargo ExpressSend entries: min $25, max $5,000.
- **USD payout:** 4 US-DO wire entries pay the recipient in **USD**, not DOP. Money Map shows their cost but no local amount. See question 2.

Source quality (shown in each result):
- Fees come from the banks' published fee pages (URL kept per entry).
- **Banks do not publish their FX spread.** The spread comes from World Bank Remittance Prices data, bestexchangerates.com, or a range in the bank text. It is the biggest part of the cost. Flag: `spread_estimated`.
- The entries have no check date. Flag: `fee_date_unknown` (as with the M4b off-ramp fees). Only the owner can check the fees again.

## 4. Database (migration 0006, plain SQL)

| Table | Rows | Columns (main) |
|---|---|---|
| `bank_fees` | 40 | id (Money Map id), bank name, product (wire, expresssend, citi_standard), corridor, payout_currency, send_fee min/typ/max, receive_fee min/typ/max, swift_fee min/typ/max (null when none), spread_pct min/typ/max, min_amount, max_amount, speed, source_url, notes |
| `bank_send_fee_tiers` | 10 | bank_fee_id, max_amount, fee min/typ/max |

- CHECKs: fees ≥ 0, min ≤ typ ≤ max, corridor exists.
- Data loaded by the migration itself (as in 0005), generated from `traditional.json` by a script, with the numbers checked against the file.
- Then: `GRANT SELECT` on the 2 tables to `reminx_api`, and the 2 tables added to `TABLES` in `backup/backup.sh` (learned from M4b).

## 5. Engine and API

- `backend/internal/engine/banks.go`: `Banks(input)` applies section 2. Results: id, bank, product, B, R (typical), R min and max, effective rate, implied cost and percent, breakdown (send, receive, SWIFT, spread, each with min/typ/max), speed, source URL, flags, evidence (`bank_fees:id`, reference rate id), and `direct_rank` (the rank among direct results, as for routes).
- Excluded entries with reasons: `above_maximum`, `below_minimum`, `fees_exceed_amount`, `no_reference_rate`, and maybe `usd_payout` (question 2).
- `POST /v1/compare`: new field `include_banks` (default false). Response: new `banks` section, only when asked. Default responses do not change.
- `openapi.yaml` and `backend/README.md` updated.

## 6. Tests

- Golden values from a small Python decimal script that copies the Money Map formula (`golden/banks.py`), checked against Money Map's `totalCostOn1000USD` for each entry at $1,000.
- Cases: tier switch at $4,999 / $5,000, SWIFT range, ExpressSend min and max, fees larger than the amount, no reference rate, USD payout.
- Store test (PGlite / test DB) and HTTP test, as in M4b.

## 7. Steps (I show the evidence after each one, then ask)

| Step | Work | Evidence | Needs approval for |
|---|---|---|---|
| 1 | Migration 0006 and data script; ingestion migration test | Row counts (40, 10); each row equals `traditional.json`; tests pass | Local commit |
| 2 | Apply 0006 to `reminx_dev`, then to `reminx` | Before and after counts | Each tunnel use; the write to `reminx` |
| 3 | Engine (`banks.go`) and golden tests | `go test` pass; table of $1,000 costs equal to Money Map | — |
| 4 | Store, API field, OpenAPI, README | `go test`, vet, gofmt | Local commit |
| 5 | Demo on production data (local API, read-only), GRANT, backup `TABLES` | Bank costs for all 10 corridors at $100, $1,000 and $5,000 | Tunnel; GRANT on `reminx` |
| 6 | Push and live check | Deploy result; live `include_banks` call | Push (redeploys `api` and `backup-reminx`) |

## 8. Questions for the owner

| # | Question | My recommendation |
|---|---|---|
| 1 | Ranking: put banks in the same ranked list as Wise and WU, or in a separate `banks` section with `direct_rank`? | **Separate section**, like routes. The bank numbers are estimates, and a mixed list would look as exact as a live quote. |
| 2 | The 4 US-DO wire entries pay out USD. Show them? | **Show them as excluded with reason `usd_payout`** and the USD cost in the breakdown. The corridor compares DOP received, so a USD result does not rank fairly. |
| 3 | Use the Money Map values as they are (no check date), or check the bank pages again first? | **Use them now** with `fee_date_unknown`, and check them again before M6, together with the Coinbase fees. |

## 9. Cost and access

- No new provider calls. No paid resources. No Railway service change.
- Production writes: migration 0006 and one GRANT, each after approval.
- Push redeploys `api` (backend) and `backup-reminx` (backup list) and the 4 ingestion services only if migration files under `ingestion/` change.

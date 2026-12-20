# Prior art review: mit-dci/payments-dashboard ("Money Map")

> **Update (2026-12-15):** The owner wrote Money Map and permits reuse of its code and sources. ADR 0002 replaces sections 1, 4 and 7 below. The lessons in sections 5 and 6 still apply.

- Date: 2026-12-15
- Source: https://github.com/mit-dci/payments-dashboard (public), commit `b379bd6` (2026-12-16 02:08 UTC)
- Method: shallow clone to a temporary folder. Read only. No code was run. No code was copied into Reminx.

## 1. Rights and license

- The repo has **no LICENSE file**. `package.json` has `"private": true` and no `license` field.
- Without a license, the default is "all rights reserved". Public visibility does not give the right to copy code.
- **Rule for Reminx:** Do not copy code or data from this repo. You can learn from its design and its findings. You can write new code from public API documentation.
- To reuse code, get written permission from MIT DCI, or ask them to add a license.

## 2. What the repo is

The repo is a Next.js static dashboard. GitHub Pages serves it. GitHub Actions collect data, write JSON and JSONL files into the repo, commit them to `main`, and start a new deploy. There is no database.

## 3. Data workflow

| Job | Schedule | Script | Sources | Output |
|---|---|---|---|---|
| Remittance quotes | Weekly, Monday 08:00 UTC | `scripts/build-quotes.ts` | Wise website gateway, Western Union website price catalog, interbank rate | `remittance-current/{wise,western_union}.json` (overwritten), `remittance-history.jsonl` (appended) |
| FX rates | Hourly | `scripts/fetch-fx-rates.ts` | Exchange public order books (Bitso, Mercado Bitcoin, CoinDCX, Coins.pro, Indodax, BtcTurk), exchangerate.fun, open.er-api.com | `fx-current.json`, `fx-history.jsonl` |
| Network fees | Hourly (same job) | `scripts/fetch-network-fees.ts` | Public chain RPCs, mempool fee API, CoinGecko (demo key) | `network-fees-current.json`, `network-fees-history.jsonl` |
| Data stats | After each job | `scripts/build-data-stats.ts` | History files | `data-stats.json` |
| Deploy | On dispatch | `nextjs.yml` | — | GitHub Pages |

Scale: 10 corridors (US→MX, IN, PH, BR, TR, GT, DO, AR, NG, ID) × 9 amounts (1 to 10,000 USD) × 2 providers. History has about 61k remittance rows, from 2026-07-27 to 2026-12-14. About 4.7k rows are US-IN.

## 4. Source endpoints and their status for Reminx

| Endpoint in Money Map | Type | Reminx status | Reason |
|---|---|---|---|
| `https://wise.com/gateway/v3/quotes/` | Wise **website** internal gateway | **unsupported** | Not documented. The design (§2) does not permit undocumented integrations. The documented `api.wise.com/2026Q4/quotes` gives the same quote type. |
| `https://wise.com/gateway/v4/comparisons` | Wise website gateway, no key | **unsupported** | Not documented as keyless. The documented `api.wise.com/.../comparisons` needs a token. |
| `https://www.westernunion.com/wuconnect/prices/catalog` | Western Union **website** price catalog | **unsupported** | Not documented. It sends `client: WUCOM`, `channel: WWEB`, which copies the website client. No developer terms permit it. |
| `api.exchangerate.fun`, `open.er-api.com` | Free FX APIs | pending | Review the terms. The code sends a browser-like `User-Agent` because one source "403s some clients". Reminx must not do this. |
| Exchange order books | Public market-data APIs | pending (M2+ stablecoin work) | Most exchanges document public market data. Review each one. |
| Public RPCs, mempool | Chain data | used in M1 step 7 | Native-unit fees only. |
| CoinGecko | Token prices | **not used** | Owner decision 2026-12-16: exchange prices come from order books. |

## 5. Engineering lessons to keep (ideas only, not code)

1. **Wise `BANK_TRANSFER` in the quote response is the wire fee, not ACH.** The author found that the v3 quote does not return the US ACH rail. Reminx must not label `BANK_TRANSFER` as "ACH". Record the raw method code and a separate label.
2. **Wise fee convention:** `targetAmount ≈ (sourceAmount − fee.total) × rate`. The fee comes out of the sent amount. This agrees with our plan for `amount_basis = sender_total`. Our M1 arithmetic check confirms it on real data.
3. **Do not derive the FX rate from target/source.** That puts the fee into the rate.
4. **Pair each quote with a benchmark rate from the same time.** Money Map rejects an interbank snapshot older than 2 hours. Reminx M4 must apply the same idea (design §9 "time-aligned").
5. **Filter duplicate methods.** Wise returns about 18–19 options. Many are card sub-codes. Western Union returns about 7 fund-in codes. Store all of them, but mark a "canonical" set for comparison.
6. **Western Union needs a US sender state.** It also has status codes: 0 = OK, 1 = some options filtered, >1 = error.
7. **The comparison endpoint silently returns a default price for unknown pay-in values.** If a source behaves like this, check a known value before you trust the response.

## 6. Problems in the Money Map design that Reminx fixes

| Problem | Effect | Reminx design |
|---|---|---|
| Undocumented website endpoints | Terms risk. The endpoints can break without notice. | Documented APIs only (source register) |
| No license | Code cannot be reused | Write new code |
| Money as JavaScript `number` | Floating-point errors | Decimal strings, `NUMERIC` |
| Missing fee becomes `0` (`opt.fee?.payIn ?? 0`) | Unknown looks the same as zero | NULL = unknown |
| Convention mismatch only logs a warning | Bad rows still go into history | Reject or flag `quality_status` |
| History semantics changed over time | Example: an early row has `sendAmount 10`, `totalChargedUSD 17.14`. The current code sets both from the same field. Old and new rows do not mean the same thing. | `parser_version` on each row |
| One failure per corridor×amount, no run record | You cannot see partial runs | `ingestion_runs`, `ingestion_errors` |
| Git as the database, commit/rebase loops | Merge races, a large repo (47 MB data) | PostgreSQL |
| GitHub Actions for ingestion | The design says do not use it | Railway cron (M2) |
| `raw` payload kept in current files | Licensing and size risk | Payload hash only, raw is opt-in |

## 7. Effect on the M0 / M1 plan

- The M1 source stays the same: the **documented** Wise quote API.
- Add lesson 1 and lesson 2 to the Wise parser tests.
- Do not import Money Map history into Reminx. The semantics are mixed, there is no license, and the data came from undocumented endpoints.
- Western Union stays unsupported until a documented API or written permission exists.

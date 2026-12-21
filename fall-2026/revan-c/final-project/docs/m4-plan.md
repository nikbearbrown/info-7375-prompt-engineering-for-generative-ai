# M4 plan: comparison engine

Status: approved by the owner (2026-12-16), with the recommended answers to Q1–Q5.

## 1. Goal

A deterministic engine in Go that compares remittance quotes for one corridor and one amount, and ranks them. Each result shows the cost breakdown and the evidence IDs (quote `id`, FX rate `id`, run IDs). No AI. No storage of results: the engine computes on each request.

M4 has two parts (design §9):

| Part | What | Status |
|---|---|---|
| M4a | Direct comparison: Wise and Western Union quotes | This plan |
| M4b | Multi-leg stablecoin routes (on-ramp → transfer → off-ramp) | Not possible yet: no on-ramp data (USD → USDC) and no USD price for network fees. Separate plan later. |

## 2. Data that M4a uses

| Table | Use |
|---|---|
| `quote_observations` | The quotes: sender total, recipient amount, fee, methods, speed, `observed_at`. |
| `fx_reference_rates` | The reference rate F (USD → destination). Primary source `exchangerate_fun`; fallback `open_er_api` (updates once a day, `is_fallback = true`). |
| `providers`, `corridors`, `ingestion_runs` | Names, currencies, freshness. |

Production now: 10 corridors (all from USD), amounts 1, 10, 50, 100, 200, 500, 1000, 5000, 10000.

## 3. Calculation (design §9)

For each quote:

| Value | Formula |
|---|---|
| B (you pay) | `sender_total` (the total debit, fee included) |
| R (recipient gets) | `recipient_amount` |
| Effective rate | R / B |
| Benchmark recipient | B × F |
| Implied cost % | 100 × (1 − R / (B × F)) |
| Implied cost (USD) | B − R / F |

Rules:
- Compute only with positive B, R and F. If B is unknown (`null`), the quote is "not comparable", with a reason. It is not dropped silently.
- Keep a negative cost when the inputs are valid. Flag outliers (for example |cost| > 20 %); do not clamp them.
- Use exact decimal math (Go `math/big`, standard library). No new dependency. Results are decimal strings, rounded only for output.
- The implied cost is a benchmark estimate. It is not the fee that the provider shows. The response says this.

Example from production (2026-12-16 20:01 UTC, US-IN, 100 USD): Wise direct debit B = 100.00, R = 9,079.95 → effective rate 90.80. WU bank → UPI B = 101.99, R = 9,163.00 → effective rate 89.84. Wise gives more INR for each dollar paid, but WU gives more INR in total, because you pay more.

## 4. Ranking

- Default order: highest effective rate (R / B) first. This is the same as "highest recipient amount for an equal budget" (design §9), and it is fair when the providers count the amount in different ways (Wise: fee inside 100; WU: fee on top of 100).
- Each result also shows B and R, so the user sees the real totals.
- Excluded by default (shown in a separate `excluded` list with the reason): stale quotes (older than 2 h), `quality_status` not `ok`, quotes without a reference rate in the time window.
- Methods and speed are shown, not used for the rank. Filters: `pay_in`, `pay_out` categories, `provider`.

## 5. Reference rate (F)

- The latest live rate for USD → destination currency, with `observed_at` within 2 h of the quote.
- Prefer the primary source. A fallback rate is allowed, but the result shows `reference.is_fallback = true`.
- The response gives the rate, its source, its time and its row `id`.

## 6. API

`POST /v1/compare` (design §8). Read-only.

Request:

```json
{ "corridor": "US-IN", "amount": "100", "pay_in": ["bank_account"], "pay_out": ["bank_deposit"], "include_stale": false }
```

Response (short):

```json
{
  "checked_at": "…",
  "corridor": "US-IN", "amount": "100",
  "reference": { "id": 123, "rate": "…", "source": "exchangerate_fun", "observed_at": "…", "is_fallback": false },
  "results": [
    { "rank": 1, "quote_id": 4276, "provider": "wise", "pay_in": "…", "pay_out": "…",
      "sender_total": "100.00", "recipient_amount": "9079.95", "effective_rate": "90.7995",
      "benchmark_recipient": "…", "implied_cost_pct": "…", "implied_cost_usd": "…",
      "delivery": { … }, "observed_at": "…", "run_id": "…", "flags": [] }
  ],
  "excluded": [ { "quote_id": 4630, "reason": "stale" } ],
  "notes": ["Implied cost is a benchmark estimate, not the provider fee."]
}
```

Same rules as M3: strict validation, one error format with `request_id`, rate limit, decimal strings, UTC.

## 7. Files

```text
backend/internal/engine/       # pure comparison logic (no database), golden tests
backend/internal/store/        # new queries: candidate quotes, reference rate
backend/internal/httpapi/      # POST /v1/compare handler
backend/openapi.yaml           # contract for /v1/compare
backend/README.md, docs/implementation-log.md
```

## 8. Steps (I show results after each one)

1. Engine core and golden tests (offline): no fee, fixed fee, fee on top vs fee inside, FX spread, missing sender total, negative cost, outlier, stale, fallback reference, ranking ties.
2. Store queries and integration tests on the local temporary database.
3. `POST /v1/compare`: handler, validation, OpenAPI, tests.
4. Demo on production data: the API on the laptop, read-only, through the tunnel. **Needs approval** (tunnel).
5. Production: `GRANT SELECT ON fx_reference_rates TO reminx_api` (**production write, needs approval**), then commit, push and deploy (**needs approval**), then a live check.

## 9. Questions for the owner

| # | Question | My recommendation |
|---|---|---|
| Q1 | Rank by effective rate (R / B), so that "fee inside" and "fee on top" quotes are fair? | Yes |
| Q2 | Reference rate window 2 h; fallback rate allowed with a label? | Yes |
| Q3 | Exclude stale and not-`ok` quotes by default (shown in `excluded`)? | Yes |
| Q4 | M4a now (direct only); M4b (stablecoin routes) later, with its own plan? | Yes |
| Q5 | No storage of comparison results (compute on each request)? | Yes |

## 10. Cost and access

Steps 1–3: no cost, no production access, no live calls, no new dependency. Steps 4–5 need approval as stated. No commit without approval.

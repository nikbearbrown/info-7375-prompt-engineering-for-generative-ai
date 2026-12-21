# M6 plan: frontend

Status: **approved by the owner on 2026-12-17** with all 8 recommendations in section 10. Each step still needs the approvals in section 9.

## 1. Goal

A public web page for Reminx (design §4, §11): a dashboard and a chat, both on the live Go API.

The page lets a user:
- select a corridor and an amount,
- see the ranked quotes (best amount received first), with fees, FX cost and data time,
- see the estimated stablecoin routes and bank estimates, clearly labelled "estimated",
- see the price history for the last 24 hours or 7 days,
- ask the Reminx agent a question.

Fixed rules (design §1, §11):
- **No payment buttons.** No links that start a transfer. No accounts, no logins.
- **The page does no money math.** All numbers come from the API. The page only formats them for display (section 6).
- Quotes are indicative. The page says so. Estimates have the "estimated" label and their flags in plain words.
- The page always shows the data time and a freshness badge. Stale data shows a warning first.
- The browser gets no secrets. The page only calls the public API.
- No analytics, no cookies, no tracking, no stored data. The chat history is in page memory only.
- Mobile and keyboard use work. Screen readers can read the tables.

## 2. Owner learning goals

| Step | You learn |
|---|---|
| 6a | How a static web app is built: components, state, and calls to an API |
| 6b | How to show complex data simply: flags, estimates, empty and error states |
| 6c | How to draw a small chart from time data |
| 6d | How the browser reads a server-sent event (SSE) stream |
| 6e | CORS, static hosting, and a deploy of a third kind of service |

I explain each step in simple words before I write code.

## 3. Shape

```text
Browser ──HTTPS──▶ web (static files: HTML, JS, CSS)        Railway service `web`, public domain
   │
   └──HTTPS──▶ Go api (already live)                         CORS_ORIGINS = the web domain
                 GET  /v1/corridors, /v1/data-status, /v1/quotes/history
                 POST /v1/compare  (include_routes, include_banks)
                 POST /v1/agent/chat  (SSE)
```

- **Static export**: the build makes plain files. No Node server runs in production. So: no server code, no secrets, low cost.
- The browser calls the Go API directly. The API URL goes into the build (`NEXT_PUBLIC_API_URL`).
- The Go API already has CORS (`CORS_ORIGINS`), rate limits and the chat limits. No Go change is needed.
- Local development: the dev server sends `/v1/*` to the public API through a dev-only proxy. So local work needs no CORS change on `api`. I check in step 6a-1 that this works with static export; if not, I tell you and propose a choice.

## 4. Screens

One page, two parts. On a wide screen the chat is on the right. On a phone the chat is a tab.

### 4.1 Dashboard (first)

| Part | Content | API |
|---|---|---|
| Controls | Corridor (10, from the API, with country names), amount (the 9 stored amounts: 1 to 10,000 USD), optional pay-in and pay-out filters | `/v1/corridors` |
| Freshness badge | "Data from 14:05 UTC (12 minutes ago)". Yellow or red when a job is stale | `/v1/data-status` |
| Direct quotes table | Rank, provider, pay-in → pay-out, they receive, you pay, effective rate, cost % (benchmark), data time, flags. Best first. A row opens a breakdown: fee, FX rate, reference rate and its time, quote id | `POST /v1/compare` |
| Excluded | "5 quotes not shown" with the reasons in plain words, folded by default | same |
| Stablecoin routes | Card per route: "estimated", 3 legs (buy → send → sell), they receive, cost %, "would rank #2 among direct quotes", flags in plain words, fee check date. Or the reason when there is no route (GT, DO) | same, `include_routes` |
| Bank estimates | Card per bank: "estimated", typical amount and min–max range, cost breakdown (send, receive, SWIFT, FX spread), flags | same, `include_banks` |
| Notes | Indicative quotes; estimates are not prices; negative cost in capital-controlled markets (NGN, INR, ARS) is correct and explained | — |

States for each part: loading (skeleton), empty ("no quotes for this amount"), partial (some parts failed), error (message + request id + "try again"), rate limit (429: "wait N seconds" from `Retry-After`).

The selection goes into the URL (`?corridor=US-MX&amount=500`), so a user can share a link.

### 4.2 History (step 6c)

- A small line chart: amount received per provider over 24 h or 7 days, for the selected corridor and amount.
- Data: `GET /v1/quotes/history` (one page per provider, limit pages to keep within the rate limit).
- Own small SVG chart (no chart library). A table view of the same points for screen readers.

### 4.3 Chat (step 6d, after the dashboard)

- A text box and a send button. Example questions as buttons ("Cheapest way to send $200 to Mexico?").
- While the answer comes: tool status in plain words ("Checking data freshness…", "Comparing providers…"), then the answer text as it streams.
- At the end: replace the streamed text with `done.text` (the API says to show this one). Show a small line: time and "answer by Claude Haiku".
- History: the page sends the earlier questions and answers as text (the API is stateless). At most 20 questions; then "start a new chat". Reload = empty chat.
- Errors in plain words: `budget_exhausted` ("The chat has reached its daily limit. Try tomorrow. The dashboard still works."), `busy`, `timeout`, 429 (chat limit, 6 per minute), 503 (chat off), `fallback` (show the plain results with a note).
- A note under the box: "Questions go to Anthropic (Claude). Do not type personal data."
- The answer text is Markdown. It is shown with a safe Markdown renderer with raw HTML off (question 4).

## 5. Stack and files

| Item | Choice |
|---|---|
| Framework | Next.js (design §2) with static export, React, TypeScript, on Node 26 (installed) |
| Styling | Plain CSS modules. No UI library |
| Decimal display | `decimal.js` (already used in `ingestion/`, ADR 0001) for display rounding only |
| Markdown (chat) | `react-markdown` without raw HTML (question 4) |
| Tests | Vitest and React Testing Library. Free, offline, fake API |
| Versions | Current stable releases, pinned in `package-lock.json` |

```text
web/
  package.json, package-lock.json, next.config.ts, tsconfig.json
  README.md                 # how to run, build, test; env; deploy
  Dockerfile                # build static files, serve with Caddy (step 6e)
  Caddyfile                 # static files, cache headers, security headers
  src/app/                  # page, layout, global CSS
  src/components/           # Controls, FreshnessBadge, QuoteTable, RouteCard, BankCard, HistoryChart, Chat
  src/lib/api.ts            # typed client for the 5 endpoints used, error format, Retry-After
  src/lib/sse.ts            # SSE reader for POST /v1/agent/chat (fetch + stream, not EventSource: it needs POST)
  src/lib/format.ts         # money, rate, percent, time ago, flag text
  tests/
docs/m6-plan.md             # this file
```

The types in `api.ts` cover only the fields the page uses. A test checks them against example responses saved from the live API (fixtures in `web/tests/fixtures/`, no secrets in them).

## 6. Number rules

- Money comes from the API as decimal strings. The page never adds, divides or converts them.
- Display rounding only: money 2 decimals, rates 4, percent 2, with `decimal.js` (half-up). Unit tests with long decimals and negatives.
- `null` shows as "unknown", never as 0.
- The currency always shows next to the amount (USD, MXN, …).
- Times show in UTC and in the user's local time.

## 7. Railway (step 6e)

| Item | Value |
|---|---|
| New service | `web`, root `/web`, watch path `/web/**`, Dockerfile build (Node build stage → Caddy static image), US East, 1 replica, restart On Failure, health `/` |
| Public domain | Railway domain `web-production-….up.railway.app` (free). A custom domain is possible later |
| `web` variables | `NEXT_PUBLIC_API_URL=https://api-production-3e0814a7.up.railway.app` (used at build time; not a secret) |
| `api` variable | `CORS_ORIGINS=https://<web domain>` (redeploys `api`) |
| Monthly cost (estimate) | About **$0.20–0.50** (Caddy at rest uses about 20 MB RAM, almost no CPU). Check in Workspace → Usage after one week |
| Chat cost | No change: the same limits (6 per minute per IP, $0.50 per UTC day). More users can hit the daily cap sooner; then the chat says so and the dashboard still works |

Push effects: a push of `web/**` rebuilds only `web`. A push of only `docs/**` rebuilds nothing.

## 8. Tests and checks

- Local, free: Vitest (format, SSE reader with split chunks and pings, API client errors, components with fake data); `next build` passes; TypeScript and lint with 0 errors.
- Local, free: run the dev server against the public API (read-only GET and compare calls, well under 60 per minute). I check the page in the browser pane on desktop and phone sizes, and with the keyboard.
- Local, paid (ask first, about $0.005): 3 chat questions through the public chat.
- After deploy, free: page loads, CORS works from the web domain, a request from another origin gets no CORS header, security headers present.
- After deploy, paid (ask first, about $0.005): 3 chat questions from the live page.

## 9. Steps (I show the evidence after each one, then ask)

| Step | Work | Evidence | Needs approval for |
|---|---|---|---|
| 6a-1 | `web/` skeleton, API client, format and SSE helpers, tests | Tests pass; `next build` makes static files; dev proxy works | npm packages (download) |
| 6a-2 | Dashboard: controls, freshness badge, direct table, breakdown, all states | Screenshots (desktop, phone) with live data | — |
| 6b | Routes, bank estimates, excluded, flags in plain words, notes | Screenshots for MX (routes), GT (no route), NG (negative cost), IN (banks) | — |
| 6c | History chart and table | Screenshot, test with fixture data | — |
| 6d | Chat panel | Tests with a fake stream; 3 live questions | Small paid check (about $0.005) |
| 6e-1 | Commit and push (`web/**` and docs; nothing deploys yet: no `web` service) | Secret scan, commit message | Commit and push |
| 6e-2 | New `web` service, domain, deploy; `CORS_ORIGINS` on `api` | Deploy SUCCESS, live page, CORS check, 3 live questions | New Railway service (cost), domain, service settings, `api` variable (redeploys `api`), paid check |

Before 6e-2 (go-live): you re-check the Coinbase on-ramp fees (dated 2026-06) and the bank fees (no date) (handoff open item). A change needs a new migration. Local work in 6a–6d does not wait for this.

## 10. Questions for the owner

| # | Question | My recommendation |
|---|---|---|
| 1 | Framework | **Next.js with static export** (as in the design). Simple to host, no server. |
| 2 | Hosting | **New Railway service `web`** (Caddy, about $0.20–0.50 per month), so all of Reminx stays on Railway (ADR 0003). Other choice: GitHub Pages (free, the repo is public), but a second platform. |
| 3 | Domain | **Railway domain** now (free). A custom domain later, if you want one. |
| 4 | Chat answer format | **Markdown with a safe renderer** (`react-markdown`, raw HTML off). Other choice: plain text (lists and tables from the model then show as raw `-` and `|`). |
| 5 | Chat history | **Page memory only** (lost on reload, nothing stored). |
| 6 | Order | **Dashboard first (6a–6c), then chat (6d)**, as in the design. |
| 7 | Fee re-check | **Before go-live (6e-2)**, not before local work. |
| 8 | Chat limits for the public page | **No change** (6 per minute per IP, $0.50 per day). Review after the cost check on about 2026-12-23. |

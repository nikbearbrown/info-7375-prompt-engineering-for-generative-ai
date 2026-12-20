# Reminx web (M6)

The public web page for Reminx: a dashboard and a chat on the Go API. Plan: `docs/m6-plan.md`.

Use HTTPS or localhost for browser SHA-256. Run the matching Go API for the approval endpoint
and route timing. An older API will reject chat requests. For local development with the updated API,
run `REMINX_API_PROXY=http://localhost:8080 npm run dev` in `web/`.

The chat shows a [local review](../docs/final-project/comparison-gate.md). Approve sends the exact
reviewed messages. Refuse cancels the question. Defer keeps the question in this tab until you
review it, start a new chat or reload. When you resume, check the included conversation again.
The dashboard still reads public prices independently of the chat.

## Rules

- No payment buttons. No accounts. No cookies, analytics or stored data.
- The page does no money math. It only rounds API decimal strings for display (`src/lib/format.ts`).
- The browser gets no secrets. It only calls the public API.

## Run

Node 26. From `web/`:

```bash
npm ci
```
```bash
npm run dev
```

The dev server (http://localhost:3000) sends `/v1/*` to the public API through a dev-only proxy, so no CORS change is needed. Set `REMINX_API_PROXY` to use another API.

For local testing, `REMINX_HISTORY_PROXY` can point only `/v1/routes/history` to a separate local API. Leave it unset to use the same API for all routes. The chart defaults to the top three comparison rows. Mixed keeps the best direct and best calculated option, then fills the third slot by effective rate. A failed replay request leaves the current estimate visible as a single labeled point.

## Free chat test (no Claude calls)

```bash
python3 -I web/scripts/fake-chat-server.py
```

In a second terminal, run `cd web && REMINX_API_PROXY=http://127.0.0.1:8099 npm run dev -- --port 3002` from the root.
Open http://localhost:3002 and review a question. This simulation checks the ticket and returns a
scripted answer. Dashboard requests fail by design.

The dev server has `compress: false`: with gzip, Next.js holds back the chat stream until the end. Production is not affected (static files; the browser calls the Go API directly, and the Railway edge does not compress `text/event-stream`).

## Test and build

```bash
npm test
```
```bash
npm run typecheck && npm run lint
```
```bash
NEXT_PUBLIC_API_URL=https://api-production-3e0814a7.up.railway.app npm run build
```

The build writes static files to `out/` (no Node server in production). `NEXT_PUBLIC_API_URL` is read at build time; it is not a secret.

## Files

| Path | Content |
|---|---|
| `src/lib/types.ts` | Types for the API fields the page uses (source: `backend/openapi.yaml`) |
| `src/lib/api.ts` | Client for `/v1/corridors`, `/v1/data-status`, `/v1/compare`, `/v1/quotes/history`, `/v1/routes/history`; API error format; `Retry-After` |
| `src/lib/sse.ts` | Chat stream reader for `POST /v1/agent/chat` (fetch + stream, because the request is a POST) |
| `src/lib/format.ts` | Money, rate, percent, time and flag text |
| `src/lib/history.ts` | History chart data: ranked payment methods, reconstructed route estimates, gaps, UTC hour groups and axis ticks |
| `src/lib/chat.ts` | Chat rules: history as text (failed turns left out, 20 questions, 60 KB body), tool and error text |
| `src/lib/selection.ts` | Selection in the URL query (shared by the dashboard and the chat) |
| `src/lib/freshness.ts` | Freshness level for the badge (ok, warn, stale, unknown) |
| `src/components/` | `AppShell` (chat on the right; tabs below 1000 px), `Chat`, `Dashboard` (data loading), `Controls`, `FreshnessBadge`, `QuoteTable`, `HistoryChart` (24 h or 7 days, own SVG, table view), `Estimates` (routes, banks, excluded, notes), `StatusMessage` |
| `tests/fixtures/` | Responses saved from the public API on 2026-12-17 (real ids replaced) |

## Versions

Pinned in `package-lock.json`. TypeScript is 6.0.3, because `eslint-config-next` 16.5.3 does not accept TypeScript 7. ESLint 10 gives peer warnings from the Next lint plugins at install; lint runs correctly.

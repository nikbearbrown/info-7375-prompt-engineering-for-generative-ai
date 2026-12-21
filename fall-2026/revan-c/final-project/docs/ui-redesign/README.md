# Reminx frontend redesign | Next chat handoff

**Start here when the user asks to build.** Open [the final desktop mockup](desktop.png) with the image viewer before editing. This is the selected direction after several rounds of design. Use it as the visual reference for the existing web app. This chat produced mockups and context only. No implementation yet. Repo HEAD at handoff was `9f3cfdd`. Check current changes and local project instructions before working.

![Final desktop design for Reminx](desktop.png)

## User intent

Help a sender answer “What will I pay in total, what will they get, how soon, and what steps are involved?” Show direct quotes and calculated stablecoin routes together, with equally prominent results and clear pricing labels. Explain the actual inputs and uncertainty behind estimates. Reminx compares transfers only.

The user chose the polished financial terminal look, a dual payout summary, detailed directions, and specifically a **horizontal five-stage route**. Keep map, historical chart, network switching, ranked table and an active agent visible together on desktop. Earlier branching network graphs and map-first layouts were discarded. No need for another design round unless requested.

## Layout and behavior

- Dark graphite with restrained mint highlights, ice blue chart, fine dividers, crisp sans type and tabular figures. No neon, decorative gradients, oversized marketing cards or AI sparkle motifs.
- Slim masthead with Reminx, Compare, Markets, Sources and real freshness. Give navigation meaningful targets such as chart and source details. Avoid dead controls.
- Left two thirds, right one third. Keep the Ask Reminx panel sticky and the composer visible at normal laptop heights. Reproduce the reference hierarchy and spacing. Use actual components, never the screenshot as a background.
- Labeled controls for amount, destination, payment and receipt method. Source is currently the US. Preserve URL selection and supported choices. Show the highest comparable calculated payout and best direct quote side by side with providers, times and unknowns.
- Dotted US-to-destination map with a single arc. Adjacent chart clearly names the provider, payout currency and range. Keep 24h and 7d, accessible values, keyboard controls, gaps and empty states. Never imply a Wise series is stablecoin history.
- Selected USDC example reads left to right **Pay-in (ACH) → On-ramp (Coinbase) → Network (Base) → Off-ramp (Bitso) → Payout (SPEI)**. Show amounts, fees and assumptions at each step. Switch networks below the strip with payout figures and a visible selected state. Use data appropriate to each route and country. Direct selections should show their actual steps.
- One comparison table with selected row, route/funding, pricing type, arrival, cost, recipient amount and View all routes. Preserve sender total, details, other bank estimates, warnings, exclusions and provenance. Allow selection to update relevant details without losing the comparison.
- Active agent example shows follow-ups, inline fee breakdown, net payout and sources. This is a target interaction. Start real sessions with helpful contextual examples. Never seed the example discussion or make a paid request on page load.
- Mobile design was not specified. Suggested adaptation: keep Compare/Ask tabs mounted while streaming, use compact responsive rows and a readable step sequence. Preserve focus, contrast, keyboard access and reduced motion.

## Integrate real data

Read paths below relative to the repo root. The screenshot shows a saved 17 Dec 2026 snapshot and illustrative chart. Never hardcode it. Use `web/tests/fixtures/compare-us-mx-100.json` as a check.

- $100 USD to Mexico. ACH USDC on Base and Solana tie at 1,976.76 MXN estimated, cost 0.74%. Ethereum 1,976.54 MXN. Wise bank 1,958.78 MXN, cost 1.64%, about 1 minute. Wise debit 1,938.06 MXN, about 30 minutes. USDC advantage over Wise bank is 17.98 MXN for these inputs. Stablecoin timing unknown.
- Bitso example: 100 USDC at 19.923 gives 1,992.30 MXN gross, 15.54 MXN fee, 1,976.76 MXN net. The model assumes free SPEI withdrawal, fee check undated. Surface the assumption. See `docs/m4b-static-data.md`.
- Check `backend/openapi.yaml` and `web/src/lib/types.ts`. The API ranks by effective rate. Use server ranks including `direct_rank` and respect ties. A requested $100 can cost $101.99 with fees. Only label a number “Total budget” if the result respects that cap. Otherwise show actual sender totals and distinguish over-budget quotes. Check method filter semantics before claiming a route matches. Do not infer guaranteed bank delivery.
- Routes have three priced legs. Pay-in and payout add context, not extra invented fees. Alternative networks only include ID, chain, payout and rate. Do not reuse a primary route's fee details for another chain. If needed, show a limited preview or extend the API for verified details. Keep financial math in the engine and use decimal-string display helpers. Verify what data is available for differences, sources and fee breakdowns.
- Current chat sends message history only. SSE includes tool status, text and final metadata. It does not carry structured quote results or automatically sync the dashboard. Use explicit current context and verified response data for rich cards. Do not extract financial facts from generated prose. Identify API work separately if needed.

## Code map and checks

- `web/` is Next.js 16 static export, React 19, TypeScript, CSS Modules, Node 26. No UI library chosen. Start with `web/README.md`, `docs/m6-plan.md` and current tests.
- `web/src/app/page.tsx`, `globals.css` and `web/src/components/AppShell.tsx` handle the shell. Dashboard, Controls, FreshnessBadge, QuoteTable, Estimates, HistoryChart and Chat live in that components folder. Inspect matching CSS modules. Shared state/data helpers live in `web/src/lib/` including selection, api, types, format, history, chat and sse.
- Preserve freshness warnings for partial provider updates, fallback results, abort/retry and chat privacy. No payment actions, accounts, analytics or stored conversations. Follow local `handoff.md` for project-specific workflow. Keep that private file out of commits.
- Validate locally with saved responses, including no-route, filtered, missing history, stale/partial and unavailable agent cases. The fake chat server in `web/scripts/` only covers chat. Use fixtures for dashboard requests. Avoid live provider or paid agent tests without authorization.
- From `web/` run `npm test`, `npm run typecheck`, `npm run lint` and the static build per web README. Inspect desktop and phone screenshots against the design. Verify controls, table selection, network switching, chart, source details, chat streaming and small screens. Report any gaps. No commit, push or deployment was requested in this design chat.

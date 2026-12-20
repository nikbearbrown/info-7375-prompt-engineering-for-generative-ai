# ADR 0001: Initial ingestion slice, stack and storage

- Status: **Proposed** (awaiting owner approval at the M0 gate)
- Date: 2026-12-15

## Context
- The workspace (`reminx/`) was empty apart from `.claude/` settings. There is **no existing Go scaffold**, which contradicts design §5 and §6.4, and no Money Map material. It is not a git repository.
- Tools available: Node v26.0.0, npm, Go 1.27.3. **Not installed: Docker, PostgreSQL (`psql`/`pg_ctl`).**
- Of the candidate sources, only Wise's unauthenticated quote is documented, free and keyless (see `docs/source-register.md`).

## Decision
1. **Source:** Wise unauthenticated quote, `POST /2026Q4/quotes`, with no auth token (standard public pricing).
2. **Slice:** USD→INR, labelled corridor `US-IN`, `sourceAmount = 100`, amount basis `sender_total`, but only once the arithmetic check on a real response confirms the fee is deducted from the 100. Variant: payIn `BANK_TRANSFER` (or the closest US equivalent seen in the live response) → payOut `BANK_TRANSFER`. All returned variants are stored as separate rows, and the configured variant is the one the slice must contain.
3. **Language and runtime:** TypeScript on Node 26, run through Node's built-in type stripping, so there is no build step for M1. `tsc --noEmit` is used for type checks only.
4. **Dependencies (minimal, pinned):** `pg` (Postgres driver), `decimal.js` (exact decimals), `typescript` + `@types/node` + `@types/pg` (dev), `@electric-sql/pglite` (dev, for in-process Postgres in tests). Tests use the built-in `node:test`, and `node:util.parseArgs` handles the CLI. No ORM and no HTTP library (we use the global `fetch` with `AbortSignal`).
5. **Migrations:** plain versioned `.sql` files in `database/migrations/`, applied by a ~50-line runner that tracks a `schema_migrations` table, each file in its own transaction.
6. **Local database:** Homebrew `postgresql@17` for real runs, which you install yourself. Tests use PGlite, a real Postgres engine compiled to WASM, so `npm test` needs no server and stays offline.

## Rationale and tradeoffs
| Choice | Why | Cost / alternative |
|---|---|---|
| Wise unauthenticated quote | Documented, keyless, free, clear amount semantics, and several methods per response | Illustrative pricing only. The terms and retention questions are still open. |
| Native TS type stripping | No bundler or `tsx`, so fewer moving parts to learn | Type-only TS features (enums, namespaces) are not allowed. That is fine, we use unions. |
| `pg` + raw SQL | You see exactly what hits the DB, and the same SQL is reused by the Go API later | More boilerplate than an ORM |
| Custom migration runner | You learn what a migration tool does, and there is one dependency fewer | Missing extras like down-migrations. We could swap to `node-pg-migrate` later. |
| PGlite in tests | Real Postgres semantics (NUMERIC, constraints, `ON CONFLICT`) without Docker | Not identical to a server (single connection). One manual smoke run against real Postgres covers the gap. |
| `decimal.js` | No binary-float money (design §6.2) | Slightly clunkier API than `number` |

## Consequences
- Fixture and live data stay separate through a `data_origin` column (`live` | `fixture`) on both runs and observations, enforced by a CHECK constraint.
- If Wise access or terms fail review, M1 can still be finished on fixtures, but the live gate stays blocked.

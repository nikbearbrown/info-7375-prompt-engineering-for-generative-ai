// All SQL for ingestion runs, quotes and errors. Parameterized only.

import type { DataOrigin, ExchangeBid, FxSnapshot, NetworkFeeObservation, NormalizedQuote } from '../core/contracts.ts';
import type { ErrorCategory } from '../core/errors.ts';
import type { Db, Queryable } from './db.ts';

export interface RunCounters {
  requestsMade: number;
  quotesStored: number;
  quotesRejected: number;
  errorsCount: number;
}

export type RunStatus = 'running' | 'success' | 'partial' | 'failed';

export interface ErrorRecord {
  providerSlug: string | null;
  requestKey: string | null;
  variantKey: string | null;
  category: ErrorCategory;
  message: string;
  attempt: number;
}

export function createRepository(db: Db) {
  return {
    /** Starts a run, or re-opens it when a retry reuses the same run ID. */
    async startRun(input: { runId: string; jobKey: string; dataOrigin: DataOrigin; codeVersion: string }): Promise<void> {
      const res = await db.query<{ job_key: string; data_origin: string }>(
        `INSERT INTO ingestion_runs (id, job_key, data_origin, status, code_version)
         VALUES ($1, $2, $3, 'running', $4)
         ON CONFLICT (id) DO UPDATE SET status = 'running', finished_at = NULL
         RETURNING job_key, data_origin`,
        [input.runId, input.jobKey, input.dataOrigin, input.codeVersion],
      );
      const row = res.rows[0];
      if (row && (row.job_key !== input.jobKey || row.data_origin !== input.dataOrigin)) {
        throw new Error(`Run ${input.runId} belongs to ${row.job_key}/${row.data_origin}; refusing to reuse it`);
      }
    },

    async finishRun(runId: string, status: RunStatus, c: RunCounters, errorSummary: string | null): Promise<void> {
      // Counters add up across retries of the same run ID.
      await db.query(
        `UPDATE ingestion_runs
            SET status = $2, finished_at = now(),
                requests_made = requests_made + $3, quotes_stored = quotes_stored + $4,
                quotes_rejected = quotes_rejected + $5, errors_count = errors_count + $6,
                error_summary = $7
          WHERE id = $1`,
        [runId, status, c.requestsMade, c.quotesStored, c.quotesRejected, c.errorsCount, errorSummary],
      );
    },

    async lookupIds(providerSlug: string, corridorCode: string): Promise<{ providerId: string; corridorId: string }> {
      const res = await db.query<{ provider_id: string; corridor_id: string }>(
        `SELECT p.id::text AS provider_id, c.id::text AS corridor_id
           FROM providers p, corridors c
          WHERE p.slug = $1 AND c.code = $2`,
        [providerSlug, corridorCode],
      );
      const row = res.rows[0];
      if (!row) throw new Error(`Unknown provider ${providerSlug} or corridor ${corridorCode}`);
      return { providerId: row.provider_id, corridorId: row.corridor_id };
    },

    /** Inserts quotes; returns how many were new (duplicates are ignored). */
    async insertQuotes(
      tx: Queryable,
      ctx: { runId: string; providerId: string; corridorId: string; dataOrigin: DataOrigin; requestKey: string; parserVersion: string },
      quotes: Array<{ quote: NormalizedQuote; quality: 'ok' | 'unverified_arithmetic' }>,
    ): Promise<number> {
      let inserted = 0;
      for (const { quote: q, quality } of quotes) {
        const res = await tx.query(
          `INSERT INTO quote_observations (
             run_id, provider_id, corridor_id, data_origin, source_endpoint, request_key, variant_key,
             requested_amount, amount_basis, send_currency, receive_currency,
             sender_total, principal, recipient_amount, rate,
             fee_amount, fee_currency, fee_provider, fee_pay_in, fee_discount, fee_inclusion,
             pay_in_code, pay_in_category, pay_out_code, pay_out_category, payout_service,
             delivery_min_minutes, delivery_max_minutes, speed_label,
             quote_type, observed_at, provider_created_at, expires_at, source_ref, parser_version, quality_status)
           VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17,$18,$19,$20,$21,
                   $22,$23,$24,$25,$26,$27,$28,$29,$30,$31,$32,$33,$34,$35,$36)
           ON CONFLICT (run_id, request_key, variant_key) DO NOTHING
           RETURNING id`,
          [
            ctx.runId, ctx.providerId, ctx.corridorId, ctx.dataOrigin, q.sourceEndpoint, ctx.requestKey, q.variantKey,
            q.requestedAmount, q.amountBasis, q.sendCurrency, q.receiveCurrency,
            q.senderTotal, q.principal, q.recipientAmount, q.rate,
            q.feeAmount, q.feeCurrency, q.feeProvider, q.feePayIn, q.feeDiscount, q.feeInclusion,
            q.payInCode, q.payInCategory, q.payOutCode, q.payOutCategory, q.payoutService,
            q.deliveryMinMinutes, q.deliveryMaxMinutes, q.speedLabel,
            q.quoteType, q.observedAt.toISOString(), q.providerCreatedAt?.toISOString() ?? null,
            q.expiresAt?.toISOString() ?? null, q.sourceRef, ctx.parserVersion, quality,
          ],
        );
        inserted += res.rows.length;
      }
      return inserted;
    },

    async lookupProviderId(providerSlug: string): Promise<string> {
      const res = await db.query<{ id: string }>('SELECT id::text AS id FROM providers WHERE slug = $1', [providerSlug]);
      const row = res.rows[0];
      if (!row) throw new Error(`Unknown provider ${providerSlug} (is migration 0003 applied?)`);
      return row.id;
    },

    /** Inserts one snapshot's rates; returns how many were new (duplicates are ignored). */
    async insertFxRates(tx: Queryable, ctx: { runId: string; providerId: string; dataOrigin: DataOrigin }, s: FxSnapshot): Promise<number> {
      let inserted = 0;
      for (const r of s.rates) {
        const res = await tx.query(
          `INSERT INTO fx_reference_rates (
             run_id, provider_id, data_origin, base_currency, quote_currency, rate, is_fallback,
             provider_timestamp, observed_at, source_ref, parser_version)
           VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11)
           ON CONFLICT (run_id, provider_id, base_currency, quote_currency) DO NOTHING
           RETURNING id`,
          [
            ctx.runId, ctx.providerId, ctx.dataOrigin, s.baseCurrency, r.quoteCurrency, r.rate, s.isFallback,
            s.providerTimestamp?.toISOString() ?? null, s.observedAt.toISOString(), s.sourceRef, s.parserVersion,
          ],
        );
        inserted += res.rows.length;
      }
      return inserted;
    },

    /** Inserts exchange bids of one provider; returns how many were new (duplicates are ignored). */
    async insertExchangeBids(tx: Queryable, ctx: { runId: string; providerId: string; dataOrigin: DataOrigin }, bids: ExchangeBid[]): Promise<number> {
      let inserted = 0;
      for (const b of bids) {
        const res = await tx.query(
          `INSERT INTO exchange_bids (
             run_id, provider_id, data_origin, asset, quote_currency, market_symbol, price_type,
             best_bid, bid_depth_base, bid_levels, provider_timestamp, observed_at, source_ref, parser_version)
           VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14)
           ON CONFLICT (run_id, provider_id, asset, quote_currency) DO NOTHING
           RETURNING id`,
          [
            ctx.runId, ctx.providerId, ctx.dataOrigin, b.asset, b.quoteCurrency, b.marketSymbol, b.priceType,
            b.bestBid, b.bidDepthBase, b.bidLevels, b.providerTimestamp?.toISOString() ?? null,
            b.observedAt.toISOString(), b.sourceRef, b.parserVersion,
          ],
        );
        inserted += res.rows.length;
      }
      return inserted;
    },

    /** Inserts network fee rows; returns how many were new (duplicates are ignored). */
    async insertNetworkFees(tx: Queryable, ctx: { runId: string; providerId: string; dataOrigin: DataOrigin }, rows: NetworkFeeObservation[]): Promise<number> {
      let inserted = 0;
      for (const f of rows) {
        const res = await tx.query(
          `INSERT INTO network_fee_observations (
             run_id, provider_id, data_origin, chain, transfer_kind, native_symbol, fee_base_units, fee_native,
             unit_price, unit_price_unit, units_used, is_complete, method, observed_at, source_ref, parser_version)
           VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16)
           ON CONFLICT (run_id, chain, transfer_kind) DO NOTHING
           RETURNING id`,
          [
            ctx.runId, ctx.providerId, ctx.dataOrigin, f.chain, f.transferKind, f.nativeSymbol, f.feeBaseUnits, f.feeNative,
            f.unitPrice, f.unitPriceUnit, f.unitsUsed, f.isComplete, f.method, f.observedAt.toISOString(), f.sourceRef, f.parserVersion,
          ],
        );
        inserted += res.rows.length;
      }
      return inserted;
    },

    async insertError(runId: string, e: ErrorRecord, tx: Queryable = db): Promise<void> {
      await tx.query(
        `INSERT INTO ingestion_errors (run_id, provider_slug, request_key, variant_key, error_category, safe_message, attempt)
         VALUES ($1, $2, $3, $4, $5, $6, $7)`,
        [runId, e.providerSlug, e.requestKey, e.variantKey, e.category, e.message, e.attempt],
      );
    },
  };
}

export type Repository = ReturnType<typeof createRepository>;

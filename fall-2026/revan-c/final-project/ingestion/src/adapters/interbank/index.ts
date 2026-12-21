// Interbank reference rates (USD base). Primary: api.exchangerate.fun.
// Fallback: open.er-api.com, which updates once a day. When the primary fails
// we record a warning, use the fallback and set is_fallback = true, so a
// daily rate is never mistaken for a fresh one.

import type { FxRate, FxSnapshot } from '../../core/contracts.ts';
import { Decimal, toDecimalString } from '../../core/decimal.ts';
import { IngestError, toIngestError } from '../../core/errors.ts';
import type { HttpRequest } from '../../core/http.ts';
import { jobRequestKey } from '../../core/keys.ts';
import type { JobTask, TaskContext } from '../../core/runner.ts';
import { parseProviderTime } from '../../core/time.ts';

export const INTERBANK_PARSER_VERSION = 'interbank-1';
export const PRIMARY_URL = 'https://api.exchangerate.fun/latest?base=USD';
export const FALLBACK_URL = 'https://open.er-api.com/v6/latest/USD';

type Picked = { rates: FxRate[]; missing: string[] };

function record(v: unknown): Record<string, unknown> {
  return v !== null && typeof v === 'object' && !Array.isArray(v) ? (v as Record<string, unknown>) : {};
}

/** Keeps the wanted currencies with a positive decimal rate. Throws when none is usable. */
export function pickRates(rates: unknown, currencies: readonly string[], source: string): Picked {
  const all = record(rates);
  const picked: FxRate[] = [];
  const missing: string[] = [];
  for (const code of currencies) {
    let rate: string | null = null;
    try {
      rate = toDecimalString(all[code], `${source} rates.${code}`);
    } catch {
      rate = null;
    }
    if (rate !== null && new Decimal(rate).gt(0)) picked.push({ quoteCurrency: code, rate });
    else missing.push(code);
  }
  if (picked.length === 0) throw new IngestError('invalid_payload', `${source}: no usable rate for ${currencies.join(',')}`);
  return { rates: picked, missing };
}

export function parsePrimary(json: unknown, currencies: readonly string[], now: Date): Picked & { providerTimestamp: Date | null } {
  const j = record(json);
  return { ...pickRates(j.rates, currencies, 'exchangerate_fun'), providerTimestamp: parseProviderTime(j.timestamp, now) };
}

export function parseFallback(json: unknown, currencies: readonly string[], now: Date): Picked & { providerTimestamp: Date | null } {
  const j = record(json);
  if (j.result !== 'success') throw new IngestError('provider_error', `open_er_api: result=${String(j.result ?? 'missing')}`);
  return { ...pickRates(j.rates, currencies, 'open_er_api'), providerTimestamp: parseProviderTime(j.time_last_update_unix, now) };
}

/** Gets one snapshot. Returns it with the warnings that did not stop the task. */
export async function collectInterbank(ctx: Pick<TaskContext, 'http' | 'signal' | 'now' | 'retry'>, currencies: readonly string[]): Promise<{ snapshot: FxSnapshot; missing: string[]; warnings: IngestError[] }> {
  const warnings: IngestError[] = [];
  const observedAt = ctx.now();
  const get = (req: HttpRequest) => ctx.retry(() => ctx.http.request(req, ctx.signal));

  try {
    const r = await get({ method: 'GET', url: PRIMARY_URL, endpoint: 'interbank_exchangerate_fun' });
    const p = parsePrimary(r.json, currencies, observedAt);
    return {
      snapshot: {
        providerSlug: 'exchangerate_fun', baseCurrency: 'USD', rates: p.rates, isFallback: false,
        providerTimestamp: p.providerTimestamp, observedAt, sourceRef: `${r.sanitizedUrl}#sha256=${r.bodySha256}`, parserVersion: INTERBANK_PARSER_VERSION,
      },
      missing: p.missing,
      warnings,
    };
  } catch (raw) {
    const err = toIngestError(raw, 'invalid_payload');
    if (err.category === 'deadline_exceeded') throw err;
    const w = new IngestError(err.category, `primary failed, using fallback: ${err.message}`);
    w.attempts = err.attempts;
    warnings.push(w);
  }

  const r = await get({ method: 'GET', url: FALLBACK_URL, endpoint: 'interbank_open_er_api' });
  const p = parseFallback(r.json, currencies, observedAt);
  return {
    snapshot: {
      providerSlug: 'open_er_api', baseCurrency: 'USD', rates: p.rates, isFallback: true,
      providerTimestamp: p.providerTimestamp, observedAt, sourceRef: `${r.sanitizedUrl}#sha256=${r.bodySha256}`, parserVersion: INTERBANK_PARSER_VERSION,
    },
    missing: p.missing,
    warnings,
  };
}

/** The one interbank task of the fx job. Group 'interbank'. */
export function interbankTask(currencies: readonly string[]): JobTask {
  const rKey = jobRequestKey('fx:interbank', 'USD', ...currencies);
  return {
    label: 'interbank USD',
    group: 'interbank',
    providerSlug: 'exchangerate_fun',
    requestKey: rKey,
    async run(ctx) {
      const { snapshot, missing, warnings } = await collectInterbank(ctx, currencies);
      const providerId = await ctx.repo.lookupProviderId(snapshot.providerSlug);
      const stored = await ctx.write(async (tx) => {
        const n = await ctx.repo.insertFxRates(tx, { runId: ctx.runId, providerId, dataOrigin: ctx.dataOrigin }, snapshot);
        for (const code of missing) {
          await ctx.repo.insertError(
            ctx.runId,
            { providerSlug: snapshot.providerSlug, requestKey: rKey, variantKey: `USD-${code}`, category: 'validation_rejected', message: `no usable USD-${code} rate`, attempt: 1 },
            tx,
          );
        }
        return n;
      });
      return { stored, accepted: snapshot.rates.length, rejected: missing.length, warnings };
    },
  };
}

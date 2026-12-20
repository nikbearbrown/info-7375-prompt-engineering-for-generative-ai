// Wise adapter: v3 quote for all rails, plus two v4 comparison calls for the
// US ACH rail, accepted only when the cross-check passes.

import type { AdapterContext, CollectResult, QuoteTask, RemittanceAdapter } from '../../core/contracts.ts';
import { IngestError, toIngestError } from '../../core/errors.ts';
import type { HttpResponse } from '../../core/http.ts';
import { variantKey } from '../../core/keys.ts';
import {
  WISE_PARSER_VERSION, achQuote, buildV3Body, buildV4Url, crossCheckAch, parseV3, parseV4, type V4Quote,
} from './parse.ts';

export const WISE_V3_URL = 'https://wise.com/gateway/v3/quotes/';

const ref = (r: HttpResponse) => `${r.sanitizedUrl}#sha256=${r.bodySha256}`;

export function createWiseAdapter(): RemittanceAdapter {
  return {
    providerSlug: 'wise',
    parserVersion: WISE_PARSER_VERSION,
    amountBasis: 'sender_total',

    async collect(task: QuoteTask, ctx: AdapterContext): Promise<CollectResult> {
      const observedAt = ctx.now();
      const v3 = await ctx.retry(() =>
        ctx.http.request({ method: 'POST', url: WISE_V3_URL, body: buildV3Body(task), endpoint: 'wise_v3' }, ctx.signal),
      );
      const { quotes, rejections } = parseV3(v3.json, task, observedAt, { sourceRef: ref(v3) });
      const result: CollectResult = { quotes, rejections, warnings: [] };

      const v3Wire = quotes.find((q) => q.payInCode === 'BANK_TRANSFER');
      if (!v3Wire) return result; // no wire on this corridor, so ACH cannot be cross-checked

      const fetchV4 = async (payIn: 'DIRECT_DEBIT' | 'BANK_TRANSFER'): Promise<{ q: V4Quote; r: HttpResponse } | null> => {
        try {
          const r = await ctx.retry(() =>
            ctx.http.request({ method: 'GET', url: buildV4Url(task, payIn), endpoint: 'wise_v4_comparison' }, ctx.signal),
          );
          return { q: parseV4(r.json), r };
        } catch (raw) {
          const err = toIngestError(raw);
          // The run deadline stops the whole provider; other v4 failures only cost the ACH row.
          if (err.category === 'deadline_exceeded') throw err;
          result.warnings.push(new IngestError(err.category, `ACH (v4 ${payIn}) skipped: ${err.message}`));
          return null;
        }
      };

      const wireV4 = await fetchV4('BANK_TRANSFER');
      const achV4 = wireV4 ? await fetchV4('DIRECT_DEBIT') : null;
      if (!wireV4 || !achV4) return result;

      const problem = crossCheckAch(v3Wire, wireV4.q, achV4.q);
      if (problem) {
        result.rejections.push({ variantKey: variantKey('wise_v4_comparison', 'DIRECT_DEBIT>BANK_TRANSFER'), reason: `ACH not corroborated: ${problem}` });
        return result;
      }

      quotes.push(achQuote(task, achV4.q, observedAt, { sourceRef: ref(achV4.r) }));
      // v3 attaches an ACH-like ETA to the wire price; v4 has the wire's real speed.
      if (wireV4.q.deliveryMaxMinutes !== null) {
        v3Wire.deliveryMinMinutes = wireV4.q.deliveryMinMinutes ?? v3Wire.deliveryMinMinutes;
        v3Wire.deliveryMaxMinutes = wireV4.q.deliveryMaxMinutes;
        if (v3Wire.deliveryMinMinutes !== null && v3Wire.deliveryMinMinutes > v3Wire.deliveryMaxMinutes) {
          v3Wire.deliveryMinMinutes = v3Wire.deliveryMaxMinutes;
        }
        v3Wire.speedLabel = 'per v4 comparison';
      }
      return result;
    },
  };
}

/** Fixture names for `collect --fixture`: synthetic-v3-usd-inr-100.json, synthetic-v4-usd-inr-100-direct_debit.json */
export function wiseFixtureFile(req: { url: string; body?: unknown; endpoint: string }): string | null {
  if (req.endpoint === 'wise_v3' && req.body && typeof req.body === 'object') {
    const b = req.body as { sourceCurrency: string; targetCurrency: string; sourceAmount: number };
    return `synthetic-v3-${b.sourceCurrency}-${b.targetCurrency}-${b.sourceAmount}.json`.toLowerCase();
  }
  if (req.endpoint === 'wise_v4_comparison') {
    const u = new URL(req.url);
    const p = (k: string) => u.searchParams.get(k) ?? '';
    return `synthetic-v4-${p('sourceCurrency')}-${p('targetCurrency')}-${p('sendAmount')}-${p('payInMethod')}.json`.toLowerCase();
  }
  return null;
}

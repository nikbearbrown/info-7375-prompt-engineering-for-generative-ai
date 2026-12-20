// Western Union adapter: one catalog request per corridor × amount returns
// every payout service × fund-in combination.

import type { AdapterContext, CollectResult, QuoteTask, RemittanceAdapter } from '../../core/contracts.ts';
import { WU_PARSER_VERSION, amountLimitReason, buildCatalogBody, parseCatalog } from './parse.ts';

export const WU_CATALOG_URL = 'https://www.westernunion.com/wuconnect/prices/catalog';

export function createWesternUnionAdapter(options: { senderState: string }): RemittanceAdapter {
  return {
    providerSlug: 'western_union',
    parserVersion: WU_PARSER_VERSION,
    amountBasis: 'send_principal',

    async collect(task: QuoteTask, ctx: AdapterContext): Promise<CollectResult> {
      const observedAt = ctx.now();
      const r = await ctx.retry(() =>
        ctx.http.request(
          { method: 'POST', url: WU_CATALOG_URL, body: buildCatalogBody(task, options.senderState), endpoint: 'wu_catalog' },
          ctx.signal,
        ),
      );
      const limit = amountLimitReason(r.json);
      if (limit) return { quotes: [], rejections: [{ variantKey: null, reason: limit }], warnings: [] };
      const quotes = parseCatalog(r.json, task, observedAt, { sourceRef: `${r.sanitizedUrl}#sha256=${r.bodySha256}` });
      return { quotes, rejections: [], warnings: [] };
    },
  };
}

/** Fixture names for `collect --fixture`: synthetic-wu-usd-inr-100.json */
export function wuFixtureFile(req: { body?: unknown; endpoint: string }): string | null {
  if (req.endpoint !== 'wu_catalog' || !req.body || typeof req.body !== 'object') return null;
  const b = req.body as { sender: { curr_iso3: string; send_amount: number }; receiver: { curr_iso3: string } };
  return `synthetic-wu-${b.sender.curr_iso3}-${b.receiver.curr_iso3}-${b.sender.send_amount}.json`.toLowerCase();
}

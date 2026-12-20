// Exchange-bid tasks of the fx job. Each exchange is its own task group, so a
// block on one exchange does not stop the others.

import type { ExchangeBid } from '../../core/contracts.ts';
import type { HttpResponse } from '../../core/http.ts';
import { jobRequestKey } from '../../core/keys.ts';
import type { JobTask, TaskContext, TaskOutcome } from '../../core/runner.ts';
import { parseProviderTime } from '../../core/time.ts';
import { BOOK_MARKETS, type BookMarket } from './markets.ts';
import { EXCHANGE_PARSER_VERSION, summarizeBook } from './parse.ts';

const ref = (r: HttpResponse) => `${r.sanitizedUrl}#sha256=${r.bodySha256}`;

/** Reads one public book into one best-bid row. */
export async function collectBook(m: BookMarket, ctx: Pick<TaskContext, 'http' | 'signal' | 'now' | 'retry'>): Promise<ExchangeBid> {
  const observedAt = ctx.now();
  const r = await ctx.retry(() => ctx.http.request({ method: 'GET', url: m.url, endpoint: m.endpoint }, ctx.signal));
  const book = m.read(r.json);
  const s = summarizeBook(book.bids, m.endpoint);
  return {
    providerSlug: m.exchange, asset: m.asset, quoteCurrency: m.currency, marketSymbol: m.marketSymbol, priceType: 'best_bid',
    bestBid: s.bestBid, bidDepthBase: s.depth, bidLevels: s.levels,
    providerTimestamp: parseProviderTime(book.timestamp, observedAt), observedAt,
    // The query string holds the pair, and sanitizedUrl drops it; keep it in the ref.
    sourceRef: `${ref(r)}#${m.marketSymbol}`, parserVersion: EXCHANGE_PARSER_VERSION,
  };
}

async function store(ctx: TaskContext, providerSlug: string, bids: ExchangeBid[]): Promise<TaskOutcome> {
  // Look up the ID first: a second connection inside the transaction deadlocks on PGlite.
  const providerId = await ctx.repo.lookupProviderId(providerSlug);
  const stored = await ctx.write((tx) => ctx.repo.insertExchangeBids(tx, { runId: ctx.runId, providerId, dataOrigin: ctx.dataOrigin }, bids));
  return { stored, accepted: bids.length, rejected: 0, warnings: [] };
}

/** One task per public order book. */
export function exchangeBidTasks(markets: readonly BookMarket[] = BOOK_MARKETS): JobTask[] {
  return markets.map((m) => ({
    label: `${m.exchange} ${m.asset}-${m.currency}`,
    group: m.exchange,
    providerSlug: m.exchange,
    requestKey: jobRequestKey('fx:bid', m.exchange, m.asset, m.currency),
    run: async (ctx) => store(ctx, m.exchange, [await collectBook(m, ctx)]),
  }));
}

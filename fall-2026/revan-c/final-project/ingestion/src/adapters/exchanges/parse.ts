// Bid ladders from public order books (logic from Money Map
// scripts/lib/exchange-bids.ts), with decimal.js instead of float math.
// A level needs a positive price and a positive amount; bad levels are
// dropped. Bids are sorted by price, highest first.

import { Decimal } from '../../core/decimal.ts';
import { IngestError } from '../../core/errors.ts';

export const EXCHANGE_PARSER_VERSION = 'exchanges-1';

export interface BidLevel {
  price: Decimal;
  amount: Decimal;
}

export interface BookSummary {
  bestBid: string;
  /** Sum of the visible bid amounts, in asset units. */
  depth: string;
  levels: number;
}

export function record(v: unknown): Record<string, unknown> {
  return v !== null && typeof v === 'object' && !Array.isArray(v) ? (v as Record<string, unknown>) : {};
}

/** A positive finite decimal, or null. Accepts numbers and plain numeric strings only. */
export function positiveDecimal(v: unknown): Decimal | null {
  if (typeof v === 'number' && !Number.isFinite(v)) return null;
  if (typeof v !== 'number' && !(typeof v === 'string' && /^\s*\d+(\.\d+)?([eE][-+]?\d+)?\s*$/.test(v))) return null;
  const d = new Decimal(typeof v === 'number' ? String(v) : v.trim());
  return d.isFinite() && d.gt(0) ? d : null;
}

/**
 * tuple:  [[price, amount], …]
 * object: [{ price, <amountField> }, …]
 * map:    { "<price>": amount, … }
 */
export function parseBidLevels(value: unknown, shape: 'tuple' | 'object' | 'map', amountField = 'amount'): BidLevel[] {
  let raw: Array<[unknown, unknown]> = [];
  if (shape === 'tuple' && Array.isArray(value)) {
    raw = value.map((row) => (Array.isArray(row) ? [row[0], row[1]] : [null, null]));
  } else if (shape === 'object' && Array.isArray(value)) {
    raw = value.map((row) => {
      const r = record(row);
      return [r.price, r[amountField]];
    });
  } else if (shape === 'map') {
    raw = Object.entries(record(value));
  }
  const levels: BidLevel[] = [];
  for (const [p, a] of raw) {
    const price = positiveDecimal(p);
    const amount = positiveDecimal(a);
    if (price && amount) levels.push({ price, amount });
  }
  return levels.sort((x, y) => y.price.comparedTo(x.price));
}

/** Best bid, depth and level count. An empty book is rejected (invalid_payload). */
export function summarizeBook(levels: BidLevel[], source: string): BookSummary {
  const best = levels[0];
  if (!best) throw new IngestError('invalid_payload', `${source}: no valid bids in the public book`);
  const depth = levels.reduce((sum, l) => sum.plus(l.amount), new Decimal(0));
  return { bestBid: best.price.toString(), depth: depth.toString(), levels: levels.length };
}

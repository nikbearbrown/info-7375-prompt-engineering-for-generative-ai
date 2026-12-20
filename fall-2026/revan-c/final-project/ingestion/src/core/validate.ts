// Accept, flag or reject one normalized quote.
//  - reject: the row is not a usable quote (wrong currency, bad amounts…).
//    It goes to ingestion_errors and never into quote_observations.
//  - unverified_arithmetic: stored, but the numbers do not reconcile (or
//    cannot be checked), so later comparisons can exclude it.

import type { NormalizedQuote, QuoteTask } from './contracts.ts';
import { Decimal, approxEqual } from './decimal.ts';

export type Verdict =
  | { kind: 'accept'; quality: 'ok' | 'unverified_arithmetic'; note?: string }
  | { kind: 'reject'; reason: string };

/** Relative tolerance for FX arithmetic (provider rounding of rate and amounts). */
const REL_TOL = '0.001';
/** Absolute tolerance in currency units for additions (fee + principal). */
const ABS_TOL = '0.01';

export function validateQuote(q: NormalizedQuote, task: QuoteTask): Verdict {
  const c = task.corridor;
  if (q.sendCurrency !== c.sourceCurrency) return reject(`send currency ${q.sendCurrency} ≠ ${c.sourceCurrency}`);
  if (q.receiveCurrency !== c.destinationCurrency) return reject(`receive currency ${q.receiveCurrency} ≠ ${c.destinationCurrency}`);

  for (const [name, v] of [
    ['recipientAmount', q.recipientAmount],
    ['senderTotal', q.senderTotal],
    ['principal', q.principal],
    ['rate', q.rate],
  ] as const) {
    if (v !== null && !new Decimal(v).gt(0)) return reject(`${name} must be positive (got ${v})`);
  }
  for (const [name, v] of [['feeAmount', q.feeAmount]] as const) {
    if (v !== null && new Decimal(v).lt(0)) return reject(`${name} must not be negative (got ${v})`);
  }
  if (q.feeAmount !== null && !q.feeCurrency) return reject('fee amount without fee currency');
  if (Number.isNaN(q.observedAt.getTime())) return reject('observedAt is not a valid time');
  if (q.deliveryMinMinutes !== null && q.deliveryMaxMinutes !== null && q.deliveryMinMinutes > q.deliveryMaxMinutes) {
    return reject('delivery min is greater than delivery max');
  }

  // The provider must quote the amount we asked for, on the basis we asked for.
  const basisField = q.amountBasis === 'sender_total' ? q.senderTotal : q.principal;
  if (basisField !== null && !approxEqual(basisField, task.amount, '0', ABS_TOL)) {
    return reject(`quoted ${q.amountBasis} ${basisField} ≠ requested ${task.amount}`);
  }

  return { kind: 'accept', ...checkArithmetic(q) };
}

function checkArithmetic(q: NormalizedQuote): { quality: 'ok' | 'unverified_arithmetic'; note?: string } {
  const { senderTotal, principal, recipientAmount, rate, feeAmount } = q;

  if (q.feeInclusion === 'included_in_sender_total') {
    if (senderTotal === null || feeAmount === null || rate === null) return unverified('missing total, fee or rate');
    const expected = new Decimal(senderTotal).minus(feeAmount).mul(rate).toString();
    return approxEqual(recipientAmount, expected, REL_TOL, ABS_TOL)
      ? { quality: 'ok' }
      : unverified(`(total − fee) × rate = ${expected}, provider says ${recipientAmount}`);
  }

  if (q.feeInclusion === 'added_on_top') {
    if (senderTotal === null || principal === null || feeAmount === null || rate === null) {
      return unverified('missing total, principal, fee or rate');
    }
    const total = new Decimal(principal).plus(feeAmount).toString();
    if (!approxEqual(senderTotal, total, '0', ABS_TOL)) return unverified(`principal + fee = ${total}, total is ${senderTotal}`);
    const expected = new Decimal(principal).mul(rate).toString();
    return approxEqual(recipientAmount, expected, REL_TOL, ABS_TOL)
      ? { quality: 'ok' }
      : unverified(`principal × rate = ${expected}, provider says ${recipientAmount}`);
  }

  return unverified('fee inclusion unknown');
}

const reject = (reason: string): Verdict => ({ kind: 'reject', reason });
const unverified = (note: string) => ({ quality: 'unverified_arithmetic' as const, note });

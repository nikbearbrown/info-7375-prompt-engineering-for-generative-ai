// Stable keys. request_key identifies "what we asked" across runs, so history
// lines up; (run_id, request_key, variant_key) is unique, so a retry of the
// same run cannot insert the same quote twice.

import { createHash } from 'node:crypto';

import type { AmountBasis } from './contracts.ts';
import { normalizeAmount } from './decimal.ts';

export function requestKey(input: { provider: string; corridor: string; amount: string; amountBasis: AmountBasis }): string {
  const canonical = JSON.stringify([input.provider, input.corridor.toUpperCase(), normalizeAmount(input.amount), input.amountBasis]);
  return createHash('sha256').update(canonical).digest('hex').slice(0, 32);
}

export function variantKey(...parts: string[]): string {
  return parts.map((p) => p.trim()).join(':');
}

/** request_key for non-remittance jobs: a hash of the parts that define the request. */
export function jobRequestKey(...parts: string[]): string {
  return createHash('sha256').update(JSON.stringify(parts)).digest('hex').slice(0, 32);
}

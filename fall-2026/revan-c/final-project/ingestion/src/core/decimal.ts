// Money helpers. Provider JSON gives binary floats; we convert them once to
// decimal strings and do every check with decimal.js, never with number math.

import { Decimal } from 'decimal.js';

export { Decimal };

/**
 * Converts a provider number or numeric string to a decimal string.
 * Returns null for null/undefined (unknown). Throws for anything else that is
 * not a finite number, so bad data cannot pass as a price.
 */
export function toDecimalString(value: unknown, field: string): string | null {
  if (value === null || value === undefined) return null;
  if (typeof value === 'number') {
    if (!Number.isFinite(value)) throw new TypeError(`${field} is not a finite number`);
    // String(number) gives the shortest round-trip form, e.g. 0.1 → "0.1".
    return new Decimal(String(value)).toString();
  }
  if (typeof value === 'string' && /^-?\d+(\.\d+)?$/.test(value.trim())) {
    return new Decimal(value.trim()).toString();
  }
  throw new TypeError(`${field} is not a number`);
}

export function requireDecimalString(value: unknown, field: string): string {
  const d = toDecimalString(value, field);
  if (d === null) throw new TypeError(`${field} is missing`);
  return d;
}

/** Canonical amount text for keys: "100" and "100.0" give "100.00". */
export function normalizeAmount(amount: string): string {
  const d = new Decimal(amount);
  if (!d.isFinite() || d.lte(0)) throw new RangeError(`Amount must be positive: ${amount}`);
  return d.toFixed(2);
}

/** |a − b| ≤ tolerance, where tolerance = max(absTol, relTol × |b|). */
export function approxEqual(a: string, b: string, relTol: string, absTol: string): boolean {
  const da = new Decimal(a);
  const db = new Decimal(b);
  const tol = Decimal.max(new Decimal(absTol), db.abs().mul(relTol));
  return da.minus(db).abs().lte(tol);
}

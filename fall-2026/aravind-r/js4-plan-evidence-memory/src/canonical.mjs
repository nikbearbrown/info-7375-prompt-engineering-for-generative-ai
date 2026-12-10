// Canonical JSON (keys sorted at every depth, no whitespace) and its SHA-256. The memory's
// content_hash and the edge predicates both use this, so "same content" means one thing.
import { createHash } from 'node:crypto';

export function canonicalJson(v) {
  if (v === null || typeof v !== 'object') return JSON.stringify(v);
  if (Array.isArray(v)) return `[${v.map(x => (x === undefined ? 'null' : canonicalJson(x))).join(',')}]`;
  const keys = Object.keys(v).filter(k => v[k] !== undefined).sort();
  return `{${keys.map(k => `${JSON.stringify(k)}:${canonicalJson(v[k])}`).join(',')}}`;
}

export const sha256 = s => createHash('sha256').update(s).digest('hex');
export const contentHash = v => sha256(canonicalJson(v));

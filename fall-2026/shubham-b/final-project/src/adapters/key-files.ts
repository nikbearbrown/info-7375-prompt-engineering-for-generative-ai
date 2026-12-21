/**
 * The gate's key directory (ADR-0010). One directory, owner-only, outside any git work tree:
 *   <keyId>.key.pem     private key, mode 0600, created with O_EXCL (never overwrites a key)
 *   <keyId>.pub.json    the public half as a `TrustedKey`, to paste into the agent's run config
 *   <keyId>.revoked     marker. A revoked key is never loaded for signing again.
 * Nothing in this file prints a private key.
 */

import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { Ed25519Signer, KEY_ID_PATTERN, generateGateKey, toTrustedKey } from '../gate/keys';
import type { TrustedKey } from '../types';
import { assertDirOutsideGit, assertSecretFileSafe } from './secure-file';

const priv = (dir: string, id: string) => join(dir, `${id}.key.pem`);
const pub = (dir: string, id: string) => join(dir, `${id}.pub.json`);
const rev = (dir: string, id: string) => join(dir, `${id}.revoked`);

/** Creates a new key pair in `dir`. Returns the public half only. */
export function createGateKeyFiles(dir: string): TrustedKey {
  assertDirOutsideGit(dir);
  mkdirSync(dir, { recursive: true, mode: 0o700 });
  const k = generateGateKey();
  writeFileSync(priv(dir, k.keyId), k.privateKeyPem, { flag: 'wx', mode: 0o600 });
  const trusted = toTrustedKey(k);
  writeFileSync(pub(dir, k.keyId), JSON.stringify(trusted, null, 2) + '\n', { flag: 'wx', mode: 0o644 });
  return trusted;
}

/** Loads the private key for `keyId` as a signer. Refuses a revoked key, an unsafe file, or a key that does not match its id. */
export function loadGateSigner(dir: string, keyId: string): Ed25519Signer {
  if (!KEY_ID_PATTERN.test(keyId)) throw new Error('not a gate key id');
  if (existsSync(rev(dir, keyId))) throw new Error(`key ${keyId} is revoked`);
  const file = priv(dir, keyId);
  assertSecretFileSafe(file);
  const signer = new Ed25519Signer(readFileSync(file, 'utf8'));
  if (signer.keyId !== keyId) throw new Error(`key file ${keyId} holds a different key (${signer.keyId})`);
  return signer;
}

/** Marks a key revoked on the gate side. The private file is left in place for the owner to destroy. */
export function revokeGateKey(dir: string, keyId: string): void {
  if (!KEY_ID_PATTERN.test(keyId)) throw new Error('not a gate key id');
  if (!existsSync(priv(dir, keyId)) && !existsSync(pub(dir, keyId))) throw new Error(`no such key in ${dir}`);
  writeFileSync(rev(dir, keyId), `revoked\n`, { flag: 'w', mode: 0o644 });
}

export interface ListedKey {
  readonly keyId: string;
  readonly revoked: boolean;
  readonly trusted: TrustedKey | null;
}

export function listGateKeys(dir: string): ListedKey[] {
  if (!existsSync(dir)) return [];
  const ids = new Set<string>();
  for (const f of readdirSync(dir)) {
    const m = /^(gk_[0-9a-f]{16})\.(key\.pem|pub\.json|revoked)$/.exec(f);
    if (m) ids.add(m[1]!);
  }
  return [...ids].sort().map((keyId) => ({
    keyId,
    revoked: existsSync(rev(dir, keyId)),
    trusted: existsSync(pub(dir, keyId)) ? (JSON.parse(readFileSync(pub(dir, keyId), 'utf8')) as TrustedKey) : null,
  }));
}

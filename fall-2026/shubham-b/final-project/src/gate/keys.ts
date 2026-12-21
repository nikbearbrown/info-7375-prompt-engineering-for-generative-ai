/**
 * Gate signing keys (pure, no file access). See ADR-0010.
 *
 * Ed25519. The key id is derived from the PUBLIC key (`gk_` + first 16 hex of the SHA-256 of its SPKI DER),
 * so an id cannot be attached to a different key by accident or on purpose. The private half lives only
 * inside a `GateSigner`, in the gate process. The agent is configured with `TrustedKey` values (public) only.
 */

import { createHash, createPrivateKey, createPublicKey, generateKeyPairSync, sign as edSign, type KeyObject } from 'node:crypto';
import { inspect } from 'node:util';
import type { TrustedKey } from '../types';

export const KEY_ID_PATTERN = /^gk_[0-9a-f]{16}$/;

/** `gk_` + first 16 hex of SHA-256 over the public key's SPKI DER. */
export function keyIdForPublicKey(publicKeyPem: string): string {
  const key = createPublicKey(publicKeyPem);
  if (key.asymmetricKeyType !== 'ed25519') throw new Error('not an Ed25519 public key');
  const der = key.export({ type: 'spki', format: 'der' });
  return 'gk_' + createHash('sha256').update(der).digest('hex').slice(0, 16);
}

export interface GeneratedGateKey {
  readonly keyId: string;
  readonly publicKeyPem: string;
  /** PKCS8 PEM. Write it to a 0600 file in the gate's key directory and nowhere else. */
  readonly privateKeyPem: string;
}

/** Fresh key pair from the system CSPRNG. Nothing is written anywhere. */
export function generateGateKey(): GeneratedGateKey {
  const { publicKey, privateKey } = generateKeyPairSync('ed25519');
  const publicKeyPem = publicKey.export({ type: 'spki', format: 'pem' }).toString();
  const privateKeyPem = privateKey.export({ type: 'pkcs8', format: 'pem' }).toString();
  return { keyId: keyIdForPublicKey(publicKeyPem), publicKeyPem, privateKeyPem };
}

/** What goes into the agent's run config (`gate.trustedKeys`). Public data only. */
export function toTrustedKey(k: Pick<GeneratedGateKey, 'keyId' | 'publicKeyPem'>): TrustedKey {
  return { keyId: k.keyId, publicKeyPem: k.publicKeyPem };
}

/** A key id that matches its public key. Used by the entry point so a mislabelled key is refused at start. */
export function assertKeyIdsMatch(keys: readonly TrustedKey[]): void {
  for (const k of keys) {
    let derived: string;
    try {
      derived = keyIdForPublicKey(k.publicKeyPem);
    } catch {
      throw new Error(`trusted key "${k.keyId}" is not a valid Ed25519 public key`);
    }
    if (derived !== k.keyId) throw new Error(`trusted key "${k.keyId}" does not match its public key (expected ${derived})`);
  }
}

/** Signs gate payloads. The private key is not readable through this object. */
export interface GateSigner {
  readonly keyId: string;
  readonly publicKeyPem: string;
  /** base64 Ed25519 signature over the UTF-8 bytes of `message`. */
  sign(message: string): string;
}

export class Ed25519Signer implements GateSigner {
  readonly keyId: string;
  readonly publicKeyPem: string;
  readonly #key: KeyObject;

  constructor(privateKeyPem: string) {
    const key = createPrivateKey(privateKeyPem);
    if (key.asymmetricKeyType !== 'ed25519') throw new Error('not an Ed25519 private key');
    this.#key = key;
    this.publicKeyPem = createPublicKey(key).export({ type: 'spki', format: 'pem' }).toString();
    this.keyId = keyIdForPublicKey(this.publicKeyPem);
  }

  sign(message: string): string {
    return edSign(null, Buffer.from(message, 'utf8'), this.#key).toString('base64');
  }

  /** Printing, logging or JSON-encoding a signer shows the key id and nothing else. */
  toJSON(): { keyId: string } {
    return { keyId: this.keyId };
  }
  [inspect.custom](): string {
    return `Ed25519Signer(${this.keyId})`;
  }
}

/**
 * Independent reference implementations used by the fakes, so that fakes never depend on the
 * (not yet written) code under test. If a fake used `hashDiff` from src, every test would be
 * red for the wrong reason and a future bug in `hashDiff` could hide behind itself.
 */
import { createHash, generateKeyPairSync, sign as edSign } from 'node:crypto';
import type { SignedDecision, TrustedKey } from '../../src/types';

export function oracleHashDiff(diff: string): string {
  return 'sha256:' + createHash('sha256').update(diff, 'utf8').digest('hex');
}

export function oracleSigningPayload(d: Omit<SignedDecision, 'keyId' | 'signature'>): string {
  return JSON.stringify([
    'a11yproof.decision.v1',
    d.decision,
    d.runId,
    d.proposalId,
    d.repo.owner,
    d.repo.name,
    d.headBranch,
    d.baseBranch,
    d.diffHash,
    d.decidedAt,
    d.expiresAt,
    d.approverId,
    d.nonce,
  ]);
}

export interface TestKeys {
  readonly keyId: string;
  readonly trusted: TrustedKey;
  readonly privateKey: import('node:crypto').KeyObject;
}

export function makeKeys(keyId: string): TestKeys {
  const { publicKey, privateKey } = generateKeyPairSync('ed25519');
  const publicKeyPem = publicKey.export({ type: 'spki', format: 'pem' }).toString();
  return { keyId, trusted: { keyId, publicKeyPem }, privateKey };
}

/** The gate service's key. Trusted by the run. */
export const GATE_KEYS = makeKeys('gate-key-1');
/** Someone else's key. Not in the run's trusted set. */
export const ROGUE_KEYS = makeKeys('rogue-key-1');

export function signDecision(
  fields: Omit<SignedDecision, 'keyId' | 'signature'>,
  keys: TestKeys = GATE_KEYS,
): SignedDecision {
  const signature = edSign(null, Buffer.from(oracleSigningPayload(fields), 'utf8'), keys.privateKey).toString('base64');
  return { ...fields, keyId: keys.keyId, signature };
}
